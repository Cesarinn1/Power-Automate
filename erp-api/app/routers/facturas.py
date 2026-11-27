from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import verify_api_key
from app.database import get_db
from app.log_helper import registrar
from app.models.factura import Factura
from app.models.pedido import Pedido
from app.schemas import FacturaBorradorCreate, FacturaResponse

router = APIRouter(prefix="/facturas", tags=["Facturas"])


def _generar_folio_factura(db: Session) -> str:
    total = db.query(Factura).count()
    año = datetime.now(timezone.utc).strftime("%Y")
    return f"FAC-{año}-{total + 1:05d}"


@router.post(
    "/borrador",
    response_model=FacturaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear factura borrador",
    description=(
        "Genera una factura en estatus 'borrador' ligada al pedido indicado. "
        "El pedido debe existir y no tener ya una factura activa."
    ),
)
def crear_factura_borrador(
    payload: FacturaBorradorCreate,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    pedido = db.query(Pedido).filter(Pedido.folio == payload.pedido_folio).first()
    if not pedido:
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint="/facturas/borrador",
            metodo="POST",
            codigo_http=404,
            resultado="pedido_no_encontrado",
            detalle={"pedido_folio": payload.pedido_folio},
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "codigo": "PEDIDO_NO_ENCONTRADO",
                "mensaje": f"No existe pedido con folio {payload.pedido_folio}",
            },
        )

    existente = db.query(Factura).filter(
        Factura.pedido_folio == payload.pedido_folio,
        Factura.estatus != "cancelada",
    ).first()
    if existente:
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint="/facturas/borrador",
            metodo="POST",
            codigo_http=409,
            resultado="factura_duplicada",
            detalle={"pedido_folio": payload.pedido_folio, "factura_existente": existente.folio},
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "codigo": "FACTURA_DUPLICADA",
                "mensaje": f"El pedido {payload.pedido_folio} ya tiene una factura activa: {existente.folio}",
            },
        )

    folio = _generar_folio_factura(db)
    factura = Factura(
        folio=folio,
        pedido_folio=pedido.folio,
        cliente_rfc=pedido.cliente_rfc,
        monto=pedido.monto,
        moneda=pedido.moneda,
        estatus="borrador",
    )
    db.add(factura)
    db.commit()
    db.refresh(factura)

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint="/facturas/borrador",
        metodo="POST",
        codigo_http=201,
        resultado="ok",
        detalle={"folio": folio, "pedido_folio": pedido.folio},
    )
    return factura
