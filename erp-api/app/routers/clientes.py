import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import verify_api_key
from app.database import get_db
from app.log_helper import registrar
from app.models.cliente import Cliente
from app.schemas import ClienteCreate, ClienteResponse

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.post(
    "",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un cliente nuevo",
    description="Crea un cliente en el ERP. El RFC debe ser único; si ya existe, devuelve 409.",
)
def crear_cliente(
    payload: ClienteCreate,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    if db.query(Cliente).filter(Cliente.rfc == payload.rfc).first():
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint="/clientes",
            metodo="POST",
            codigo_http=409,
            resultado="conflicto",
            detalle={"rfc": payload.rfc},
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"codigo": "RFC_DUPLICADO", "mensaje": f"El cliente con RFC {payload.rfc} ya existe"},
        )

    cliente = Cliente(**payload.model_dump())
    db.add(cliente)
    db.commit()
    db.refresh(cliente)

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint="/clientes",
        metodo="POST",
        codigo_http=201,
        resultado="ok",
        detalle={"id": cliente.id, "rfc": cliente.rfc},
    )
    return cliente


@router.get(
    "",
    response_model=ClienteResponse,
    summary="Buscar cliente por RFC",
    description="Devuelve el cliente cuyo RFC coincida exactamente con el parámetro de consulta.",
)
def buscar_cliente(
    rfc: str,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    rfc = rfc.strip().upper()
    cliente = db.query(Cliente).filter(Cliente.rfc == rfc).first()
    if not cliente:
        registrar(
            db,
            origen=request.headers.get("X-Origen", "desconocido"),
            endpoint="/clientes",
            metodo="GET",
            codigo_http=404,
            resultado="no_encontrado",
            detalle={"rfc": rfc},
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"codigo": "CLIENTE_NO_ENCONTRADO", "mensaje": f"No existe cliente con RFC {rfc}"},
        )

    registrar(
        db,
        origen=request.headers.get("X-Origen", "desconocido"),
        endpoint="/clientes",
        metodo="GET",
        codigo_http=200,
        resultado="ok",
        detalle={"rfc": rfc},
    )
    return cliente
