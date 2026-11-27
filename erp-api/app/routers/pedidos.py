import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.auth import verify_api_key
from app.database import get_db
from app.log_helper import registrar
from app.models.cliente import Cliente
from app.models.idempotency import IdempotencyKey
from app.models.pedido import Pedido
from app.schemas import EstatusUpdate, PedidoCreate, PedidoResponse

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])


def _generar_folio(db: Session) -> str:
    total = db.query(Pedido).count()
    año = datetime.now(timezone.utc).strftime("%Y")
    return f"NC-{año}-{total + 1:05d}"


@router.post(
    "",
    response_model=PedidoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear pedido",
    description=(
        "Crea un pedido nuevo. Si se envía el header `Idempotency-Key`, "
        "un segundo intento con la misma clave devuelve la respuesta original sin duplicar el registro."
    ),
)
def crear_pedido(
    payload: PedidoCreate,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    simular_falla: bool = Query(False, description="Devuelve 503 para probar reintentos en Power Automate"),
):
    if simular_falla:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"codigo": "FALLA_SIMULADA", "mensaje": "Falla inyectada para pruebas de resiliencia"},
        )

    if idempotency_key:
        cached = db.query(IdempotencyKey).filter(
            IdempotencyKey.key == idempotency_key,
            IdempotencyKey.endpoint == "/pedidos",
        ).first()
        if cached:
            registrar(
                db,
                origen=request.headers.get("X-Origen", "desconocido"),
                endpoint="/pedidos",
                metodo="POST",
                codigo_http=cached.codigo_http,
                resultado="idempotente",
                detalle={"idempotency_key": idempotency_key},
                idempotency_key=idempotency_key,
            )
            return json.loads(cached.respuesta_json)

    cliente = db.query(Cliente).filter(Cliente.rfc == payload.cliente_rfc).first()
    if not cliente:
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint="/pedidos",
            metodo="POST",
            codigo_http=404,
            resultado="cliente_no_encontrado",
            detalle={"cliente_rfc": payload.cliente_rfc},
            idempotency_key=idempotency_key,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "codigo": "CLIENTE_NO_ENCONTRADO",
                "mensaje": f"No existe cliente con RFC {payload.cliente_rfc}. Registre al cliente primero.",
            },
        )

    folio = _generar_folio(db)
    pedido = Pedido(folio=folio, **payload.model_dump())
    db.add(pedido)
    db.commit()
    db.refresh(pedido)

    respuesta = PedidoResponse.model_validate(pedido).model_dump(mode="json")

    if idempotency_key:
        db.add(IdempotencyKey(
            key=idempotency_key,
            endpoint="/pedidos",
            respuesta_json=json.dumps(respuesta, ensure_ascii=False, default=str),
            codigo_http=201,
        ))
        db.commit()

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint="/pedidos",
        metodo="POST",
        codigo_http=201,
        resultado="ok",
        detalle={"folio": folio},
        idempotency_key=idempotency_key,
    )
    return respuesta


@router.get(
    "/{folio}",
    response_model=PedidoResponse,
    summary="Consultar pedido por folio",
)
def obtener_pedido(
    folio: str,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    pedido = db.query(Pedido).filter(Pedido.folio == folio).first()
    if not pedido:
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint=f"/pedidos/{folio}",
            metodo="GET",
            codigo_http=404,
            resultado="no_encontrado",
            detalle={"folio": folio},
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"codigo": "PEDIDO_NO_ENCONTRADO", "mensaje": f"No existe pedido con folio {folio}"},
        )

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint=f"/pedidos/{folio}",
        metodo="GET",
        codigo_http=200,
        resultado="ok",
    )
    return pedido


@router.patch(
    "/{folio}/estatus",
    response_model=PedidoResponse,
    summary="Actualizar estatus de un pedido",
    description="Estatus válidos: cotizacion, confirmado, en_transito, entregado, cancelado.",
)
def actualizar_estatus(
    folio: str,
    payload: EstatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    pedido = db.query(Pedido).filter(Pedido.folio == folio).first()
    if not pedido:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"codigo": "PEDIDO_NO_ENCONTRADO", "mensaje": f"No existe pedido con folio {folio}"},
        )

    estatus_anterior = pedido.estatus
    pedido.estatus = payload.estatus
    db.commit()
    db.refresh(pedido)

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint=f"/pedidos/{folio}/estatus",
        metodo="PATCH",
        codigo_http=200,
        resultado="ok",
        detalle={"anterior": estatus_anterior, "nuevo": payload.estatus},
    )
    return pedido
