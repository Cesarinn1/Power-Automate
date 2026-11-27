"""
Emisor de eventos del CRM hacia Power Automate.

Camino A (premium):  POST al webhook HTTP de Power Automate con firma HMAC.
Camino B (estándar): escribe el evento como fila en un archivo Excel local
                     que debe estar en OneDrive para que el flujo lo detecte.
"""
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

from eventos import Evento

load_dotenv()

WEBHOOK_URL = os.getenv("POWER_AUTOMATE_WEBHOOK_URL", "")
HMAC_SECRET = os.getenv("CRM_HMAC_SECRET", "secreto-no-configurado")
EXCEL_PATH = os.getenv("EXCEL_EVENTOS_PATH", "crm_eventos.xlsx")

# Columnas del Excel — Power Automate usa estos nombres como claves en triggerBody()
COLUMNAS_EXCEL = [
    "evento_id",
    "tipo",
    "timestamp",
    "cliente_rfc",
    "cliente_nombre",
    "ejecutivo",
    "monto",
    "moneda",
    "tipo_servicio",
    "origen",
    "destino",
    "incoterm",
    "descuento_porcentaje",
    "oportunidad_id",
    "cotizacion_id",
    "procesado",
]

MAX_REINTENTOS = 3
BACKOFF_BASE = 2  # segundos; espera: 2, 4, 8


def _firma_hmac(body_bytes: bytes) -> str:
    digest = hmac.new(
        HMAC_SECRET.encode(), body_bytes, hashlib.sha256
    ).hexdigest()
    return f"sha256={digest}"


def enviar_webhook(evento: Evento) -> dict:
    """
    Camino A: POST al webhook de Power Automate con reintentos exponenciales.
    Devuelve dict con resultado, intentos y código HTTP final.
    """
    if not WEBHOOK_URL:
        raise EnvironmentError(
            "POWER_AUTOMATE_WEBHOOK_URL no está configurada en .env"
        )

    payload = evento.to_dict()
    body_bytes = json.dumps(payload, ensure_ascii=False).encode()
    firma = _firma_hmac(body_bytes)

    headers = {
        "Content-Type": "application/json",
        "X-Firma-HMAC": firma,
        "X-Origen": "crm-nodo-cargo",
        "X-Evento-ID": evento.evento_id,
    }

    ultimo_error = None
    for intento in range(1, MAX_REINTENTOS + 1):
        try:
            resp = httpx.post(WEBHOOK_URL, content=body_bytes, headers=headers, timeout=15)
            if resp.status_code < 500:
                return {
                    "resultado": "ok" if resp.status_code < 400 else "rechazado",
                    "codigo_http": resp.status_code,
                    "intentos": intento,
                    "evento_id": evento.evento_id,
                }
            ultimo_error = f"HTTP {resp.status_code}"
        except httpx.RequestError as exc:
            ultimo_error = str(exc)

        if intento < MAX_REINTENTOS:
            espera = BACKOFF_BASE ** intento
            print(f"  Intento {intento} fallido ({ultimo_error}). Reintentando en {espera}s...")
            time.sleep(espera)

    return {
        "resultado": "error",
        "codigo_http": None,
        "intentos": MAX_REINTENTOS,
        "evento_id": evento.evento_id,
        "detalle": ultimo_error,
    }


def escribir_excel(evento: Evento) -> dict:
    """
    Camino B: agrega el evento como fila al Excel en EXCEL_PATH.
    Si el archivo no existe lo crea con encabezados.
    El archivo debe estar en la carpeta de OneDrive sincronizada.
    """
    try:
        from openpyxl import load_workbook, Workbook
    except ImportError:
        raise ImportError("Instala openpyxl: pip install openpyxl")

    path = Path(EXCEL_PATH)
    datos = evento.datos

    if path.exists():
        wb = load_workbook(path)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Eventos"
        ws.append(COLUMNAS_EXCEL)

    fila = [
        evento.evento_id,
        evento.tipo,
        evento.timestamp,
        datos.get("cliente_rfc", ""),
        datos.get("cliente_nombre", ""),
        datos.get("ejecutivo", ""),
        datos.get("monto", ""),
        datos.get("moneda", ""),
        datos.get("tipo_servicio", ""),
        datos.get("origen", ""),
        datos.get("destino", ""),
        datos.get("incoterm", ""),
        datos.get("descuento_porcentaje", ""),
        datos.get("oportunidad_id", ""),
        datos.get("cotizacion_id", ""),
        "No",
    ]
    ws.append(fila)
    wb.save(path)

    return {
        "resultado": "ok",
        "archivo": str(path.resolve()),
        "evento_id": evento.evento_id,
        "fila": ws.max_row,
    }


def emitir(evento: Evento, camino: str = "A") -> dict:
    """
    Punto de entrada único. camino='A' usa webhook; camino='B' usa Excel.
    """
    if camino.upper() == "A":
        return enviar_webhook(evento)
    elif camino.upper() == "B":
        return escribir_excel(evento)
    else:
        raise ValueError("camino debe ser 'A' o 'B'")
