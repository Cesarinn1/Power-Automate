from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import verify_api_key
from app.database import get_db
from app.models.log import LogIntegracion
from app.schemas import LogEntry

router = APIRouter(prefix="/log", tags=["Log de integración"])


@router.get(
    "",
    response_model=list[LogEntry],
    summary="Ver log de integración",
    description=(
        "Lista las últimas llamadas al ERP registradas. "
        "Filtra por `resultado` (ok, error, idempotente, etc.) o por `origen`."
    ),
)
def listar_log(
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
    resultado: Optional[str] = Query(None, description="Filtrar por resultado: ok, error, idempotente…"),
    origen: Optional[str] = Query(None, description="Filtrar por sistema de origen"),
    limite: int = Query(50, ge=1, le=200, description="Número máximo de registros a devolver"),
):
    query = db.query(LogIntegracion)
    if resultado:
        query = query.filter(LogIntegracion.resultado == resultado)
    if origen:
        query = query.filter(LogIntegracion.origen.ilike(f"%{origen}%"))

    entradas = query.order_by(LogIntegracion.timestamp.desc()).limit(limite).all()
    return entradas
