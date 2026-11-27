"""
Tipos de evento que el CRM puede emitir hacia Power Automate.
Cada evento lleva un envelope estándar más un bloque 'datos' específico.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


EVENTOS_VALIDOS = {
    "oportunidad.ganada",
    "cotizacion.creada",
    "cotizacion.descuento_solicitado",
    "cliente.actualizado",
}


@dataclass
class Evento:
    tipo: str
    datos: dict[str, Any]
    evento_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    version: str = "1.0"
    origen: str = "crm-nodo-cargo"

    def __post_init__(self):
        if self.tipo not in EVENTOS_VALIDOS:
            raise ValueError(
                f"Tipo de evento inválido: '{self.tipo}'. "
                f"Válidos: {', '.join(sorted(EVENTOS_VALIDOS))}"
            )

    def to_dict(self) -> dict:
        return {
            "evento_id": self.evento_id,
            "tipo": self.tipo,
            "version": self.version,
            "origen": self.origen,
            "timestamp": self.timestamp,
            "datos": self.datos,
        }
