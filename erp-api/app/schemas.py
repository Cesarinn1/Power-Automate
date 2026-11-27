import re
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


RFC_MORAL = re.compile(r"^[A-Z&Ñ]{3}\d{6}[A-Z0-9]{3}$")
RFC_FISICA = re.compile(r"^[A-Z&Ñ]{4}\d{6}[A-Z0-9]{3}$")

INCOTERMINOS_VALIDOS = {
    "EXW", "FCA", "FAS", "FOB", "CFR", "CIF",
    "CPT", "CIP", "DAP", "DPU", "DDP",
}


def validar_rfc(v: str) -> str:
    v = v.strip().upper()
    if not (RFC_MORAL.match(v) or RFC_FISICA.match(v)):
        raise ValueError(
            "RFC inválido. Formato esperado: 3-4 letras + 6 dígitos AAMMDD + 3 caracteres homoclave"
        )
    return v


class TipoServicio(str, Enum):
    maritimo = "maritimo"
    aereo = "aereo"
    terrestre = "terrestre"


class Moneda(str, Enum):
    MXN = "MXN"
    USD = "USD"


class EstatusFactura(str, Enum):
    borrador = "borrador"
    emitida = "emitida"
    cancelada = "cancelada"


# --- Clientes ---

class ClienteCreate(BaseModel):
    rfc: str = Field(..., description="RFC con homoclave, personas morales (12 car.) o físicas (13 car.)")
    razon_social: str = Field(..., min_length=2, max_length=200)
    regimen_fiscal: str = Field(..., min_length=2, max_length=100, description="Ej: 601 General de Ley Personas Morales")
    email: EmailStr
    telefono: Optional[str] = Field(None, max_length=20)
    credito_dias: int = Field(30, ge=0, le=365)
    credito_limite: float = Field(0.0, ge=0)
    moneda: Moneda = Moneda.MXN

    @field_validator("rfc")
    @classmethod
    def rfc_valido(cls, v):
        return validar_rfc(v)


class ClienteResponse(BaseModel):
    id: int
    rfc: str
    razon_social: str
    regimen_fiscal: str
    email: str
    telefono: Optional[str]
    credito_dias: int
    credito_limite: float
    moneda: str
    creado_en: datetime

    model_config = {"from_attributes": True}


# --- Pedidos ---

class PedidoCreate(BaseModel):
    cliente_rfc: str = Field(..., description="RFC del cliente ya registrado en el ERP")
    tipo_servicio: TipoServicio
    origen: str = Field(..., min_length=2, max_length=200, description="Ciudad o puerto de origen")
    destino: str = Field(..., min_length=2, max_length=200, description="Ciudad o puerto de destino")
    incoterm: str = Field(..., description="Incoterm 2020 (EXW, FOB, CIF…)")
    monto: float = Field(..., gt=0, description="Monto total del servicio")
    moneda: Moneda = Moneda.MXN
    notas: Optional[str] = Field(None, max_length=500)

    @field_validator("cliente_rfc")
    @classmethod
    def rfc_valido(cls, v):
        return validar_rfc(v)

    @field_validator("incoterm")
    @classmethod
    def incoterm_valido(cls, v):
        v = v.strip().upper()
        if v not in INCOTERMINOS_VALIDOS:
            raise ValueError(f"Incoterm inválido. Valores aceptados: {', '.join(sorted(INCOTERMINOS_VALIDOS))}")
        return v


class EstatusUpdate(BaseModel):
    estatus: str = Field(
        ...,
        description="Nuevo estatus: cotizacion | confirmado | en_transito | entregado | cancelado",
    )

    @field_validator("estatus")
    @classmethod
    def estatus_valido(cls, v):
        validos = {"cotizacion", "confirmado", "en_transito", "entregado", "cancelado"}
        if v not in validos:
            raise ValueError(f"Estatus inválido. Valores aceptados: {', '.join(sorted(validos))}")
        return v


class PedidoResponse(BaseModel):
    id: int
    folio: str
    cliente_rfc: str
    tipo_servicio: str
    origen: str
    destino: str
    incoterm: str
    monto: float
    moneda: str
    estatus: str
    notas: Optional[str]
    creado_en: datetime
    actualizado_en: datetime

    model_config = {"from_attributes": True}


# --- Facturas ---

class FacturaBorradorCreate(BaseModel):
    pedido_folio: str = Field(..., description="Folio del pedido al que se liga la factura")


class FacturaResponse(BaseModel):
    id: int
    folio: str
    pedido_folio: str
    cliente_rfc: str
    monto: float
    moneda: str
    estatus: str
    creado_en: datetime

    model_config = {"from_attributes": True}


# --- Log ---

class LogEntry(BaseModel):
    id: int
    origen: str
    endpoint: str
    metodo: str
    codigo_http: int
    resultado: str
    detalle: Optional[str]
    idempotency_key: Optional[str]
    timestamp: datetime

    model_config = {"from_attributes": True}
