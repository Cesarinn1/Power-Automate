# Integración CRM ↔ ERP — Nodo Cargo Logística

Proyecto de práctica para demostrar integración de sistemas con Power Automate.
Cuando un ejecutivo cierra una oportunidad en el CRM, el pedido y la factura
se crean solos en el ERP, el gerente aprueba descuentos por correo y los sistemas
sin API se integran por RPA.

## Componentes

| Directorio | Qué es | Puerto |
|---|---|---|
| `erp-api/` | ERP simulado con API REST (FastAPI + SQLite) | 8000 |
| `erp-legacy/` | ERP sin API, formulario web (Flask) | 8001 |
| `crm-events/` | Emisor de eventos hacia Power Automate | — |
| `docs/` | Guía de flujos, diagrama, guión de demo, preguntas | — |

## Requisitos

- Python 3.12
- Power Automate (nube)
- Power Automate Desktop
- cloudflared o ngrok

## Inicio rápido

```powershell
.\start.ps1 -Tunel ninguno
```

O levanta cada servicio por separado:

```powershell
cd erp-api
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

```powershell
cd erp-legacy
.\.venv\Scripts\python app.py
```

Credenciales ERP legacy: `operador / Nodo2026`

## Túnel

Power Automate necesita una URL pública para llamar al ERP local.

```powershell
cloudflared tunnel --url http://localhost:8000
```

```powershell
ngrok http 8000
```

Copia la URL generada y actualiza la variable `erp_api_url` en tu Solución de Power Automate.

## Documentación

| Archivo | Contenido |
|---|---|
| `docs/GUIA_FLUJOS.md` | Instrucciones para armar los 5 flujos en Power Automate |
| `docs/DIAGRAMA.md` | Arquitectura en Mermaid |
| `docs/GUION_DEMO.md` | Guión de 5 minutos |
| `docs/PREGUNTAS.md` | 10 preguntas técnicas con respuestas |

## Capturas

**Flujo 1 — Oportunidad ganada**
_pendiente_

**Flujo 2 — Aprobación de descuento**
_pendiente_

**Flujo 5 — RPA en ERP legacy**
_pendiente_

**Monitor de integración**
_pendiente_

## Tests

```powershell
cd erp-api
.\.venv\Scripts\pytest tests/ -v
```
