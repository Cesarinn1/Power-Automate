from datetime import datetime

from sqlalchemy import DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rfc: Mapped[str] = mapped_column(String(13), unique=True, nullable=False, index=True)
    razon_social: Mapped[str] = mapped_column(String(200), nullable=False)
    regimen_fiscal: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=False)
    telefono: Mapped[str] = mapped_column(String(20), nullable=True)
    credito_dias: Mapped[int] = mapped_column(Integer, default=30)
    credito_limite: Mapped[float] = mapped_column(Numeric(14, 2), default=0.0)
    moneda: Mapped[str] = mapped_column(String(3), default="MXN")
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
