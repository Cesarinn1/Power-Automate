# Integración CRM ↔ ERP — Nodo Cargo Logística

Proyecto de práctica que demuestra integración de sistemas con Power Automate.
Cuando un ejecutivo cierra una oportunidad en el CRM, el pedido y la factura
aparecen solos en el ERP, el gerente aprueba descuentos desde su correo y los
sistemas sin API se integran por RPA. Sin recaptura manual.

Construido para demostrar competencias de integración en entrevista técnica.

## Componentes

| Directorio | Qué es | Puerto |
|---|---|---|
| `erp-api/` | ERP simulado con API REST (FastAPI + SQLite) | 8000 |
| `erp-legacy/` | ERP sin API, formulario estilo años 2000 (Flask) | 8001 |
| `crm-events/` | Emisor de eventos del CRM hacia Power Automate | — |
| `docs/` | Guía de flujos, diagrama, guión de demo, preguntas | — |

## Requisitos

- Python 3.12
- Power Automate (nube) — plan estándar o de desarrollador
- Power Automate Desktop (gratis en Windows 10/11)
- cloudflared o ngrok para exponer el ERP a la nube

## Levantar en local

**Terminal 1 — ERP API**
```powershell
cd erp-api
cp .env.example .env        # edita ERP_API_KEY
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
# Swagger: http://localhost:8000/docs
```

**Terminal 2 — ERP Legacy**
```powershell
cd erp-legacy
cp .env.example .env
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python seed.py
.\.venv\Scripts\python app.py
# Login: http://localhost:8001  |  operador / Nodo2026
```

**Terminal 3 — Simular evento del CRM**
```powershell
cd crm-events
cp .env.example .env        # edita POWER_AUTOMATE_WEBHOOK_URL
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python simular_eventos.py --todos --dry-run   # solo muestra payload
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino A
```

## Exponer el ERP a Power Automate

Power Automate corre en la nube y no puede alcanzar `localhost`. Necesitas un túnel.

**Opción 1 — Cloudflare Tunnel (recomendado, sin cuenta)**
```powershell
# Descarga cloudflared desde https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
cloudflared tunnel --url http://localhost:8000
# Copia la URL https://xxxx.trycloudflare.com y ponla en erp_api_url (variable de entorno de Power Automate)
```

**Opción 2 — ngrok**
```powershell
# Requiere cuenta gratuita en ngrok.com
ngrok http 8000
# Copia la URL https://xxxx.ngrok-free.app
```

Cada vez que reinicies el túnel la URL cambia. Actualiza la variable de entorno
`erp_api_url` en tu Solución de Power Automate.

## Documentación

| Archivo | Contenido |
|---|---|
| `docs/GUIA_FLUJOS.md` | Instrucciones exactas para armar los 5 flujos en Power Automate |
| `docs/DIAGRAMA.md` | Diagrama de arquitectura en Mermaid |
| `docs/GUION_DEMO.md` | Guión de 5 minutos para la presentación |
| `docs/PREGUNTAS.md` | 10 preguntas técnicas con respuestas |

## Capturas de pantalla

<!-- Agrega tus capturas después de armar los flujos en Power Automate -->

**Flujo 1 — Oportunidad ganada ejecutándose**
_pendiente_

**Flujo 2 — Aprobación de descuento en Outlook**
_pendiente_

**Flujo 5 — RPA completando el formulario del ERP legacy**
_pendiente_

**Log del ERP tras una ejecución completa (`GET /log`)**
_pendiente_

## Tests

```powershell
cd erp-api
.\.venv\Scripts\pytest tests/ -v
# 24 tests, todos deben pasar
```
