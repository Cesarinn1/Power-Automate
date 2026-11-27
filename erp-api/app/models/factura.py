from datetime import datetime

from sqlalchemy import DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Factura(Base):
    __tablename__ = "facturas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    folio: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    pedido_folio: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    cliente_rfc: Mapped[str] = mapped_column(String(13), nullable=False)
    monto: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    moneda: Mapped[str] = mapped_column(String(3), nullable=False, default="MXN")
    estatus: Mapped[str] = mapped_column(String(20), nullable=False, default="borrador")
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
