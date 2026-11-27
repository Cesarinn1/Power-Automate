import json

from sqlalchemy.orm import Session

from app.models.log import LogIntegracion


def registrar(
    db: Session,
    *,
    origen: str,
    endpoint: str,
    metodo: str,
    codigo_http: int,
    resultado: str,
    detalle: dict | str | None = None,
    idempotency_key: str | None = None,
):
    detalle_str = json.dumps(detalle, ensure_ascii=False) if isinstance(detalle, dict) else detalle
    entry = LogIntegracion(
        origen=origen,
        endpoint=endpoint,
        metodo=metodo,
        codigo_http=codigo_http,
        resultado=resultado,
        detalle=detalle_str,
        idempotency_key=idempotency_key,
    )
    db.add(entry)
    db.commit()
