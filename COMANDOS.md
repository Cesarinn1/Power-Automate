# Comandos de inicio — Nodo Cargo Logística

## Primera vez (solo se hacen una vez)

```powershell
# ERP API — instala dependencias y crea el .env
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-api
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
```
> Crea el entorno virtual e instala FastAPI, SQLAlchemy, etc.

```powershell
# ERP Legacy — instala dependencias, crea .env y carga datos de prueba
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-legacy
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
.\.venv\Scripts\python seed.py
```
> Crea el entorno virtual, instala Flask y genera la base de datos con el usuario operador/Nodo2026 y 2 pedidos de ejemplo.

```powershell
# CRM Events — instala dependencias y crea el .env
cd C:\Users\cguad\Projects\nodo-cargo-integracion\crm-events
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
```
> Crea el entorno virtual e instala httpx y openpyxl para enviar eventos.

---

## Cada vez que quieras levantar todo

```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion
.\start.ps1 -Tunel ninguno
```
> Abre dos ventanas: una con el ERP API (puerto 8000) y otra con el ERP Legacy (puerto 8001).
> Usa `-Tunel cloudflared` o `-Tunel ngrok` si ya tienes alguno instalado y necesitas exponer el ERP a Power Automate.

---

## Levantar cada servicio por separado (opcional)

```powershell
# ERP API
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-api
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```
> Levanta la API REST del ERP en http://localhost:8000

```powershell
# ERP Legacy
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-legacy
.\.venv\Scripts\python app.py
```
> Levanta el sistema viejo con formulario en http://localhost:8001

---

## URLs que debes tener abiertas en la demo

| URL | Para qué |
|---|---|
| `http://localhost:8000/docs` | Swagger del ERP API — para probar endpoints a mano |
| `http://localhost:8000/monitor?key=KnGumu1974` | Monitor visual del log de integración en tiempo real |
| `http://localhost:8001` | ERP Legacy — login con operador / Nodo2026 |

---

## Poblar el monitor con datos de prueba

```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-api
.\.venv\Scripts\python -c "
import httpx
BASE = 'http://localhost:8000'
H = {'X-API-Key': 'KnGumu1974', 'X-Origen': 'demo-manual', 'Content-Type': 'application/json'}

httpx.post(f'{BASE}/clientes', headers=H, json={
    'rfc': 'EGO010101AAA', 'razon_social': 'Exportadora del Golfo SA de CV',
    'regimen_fiscal': '601 General de Ley Personas Morales',
    'email': 'contacto@egolfo.mx', 'credito_dias': 30, 'credito_limite': 500000, 'moneda': 'MXN'
})
r = httpx.post(f'{BASE}/pedidos', headers={**H, 'Idempotency-Key': 'demo-001'}, json={
    'cliente_rfc': 'EGO010101AAA', 'tipo_servicio': 'maritimo',
    'origen': 'Veracruz, Ver.', 'destino': 'Houston, TX',
    'incoterm': 'FOB', 'monto': 125000, 'moneda': 'USD'
})
folio = r.json().get('folio', '')
httpx.post(f'{BASE}/pedidos', headers={**H, 'Idempotency-Key': 'demo-001'}, json={
    'cliente_rfc': 'EGO010101AAA', 'tipo_servicio': 'maritimo',
    'origen': 'Veracruz, Ver.', 'destino': 'Houston, TX',
    'incoterm': 'FOB', 'monto': 125000, 'moneda': 'USD'
})
if folio:
    httpx.post(f'{BASE}/facturas/borrador', headers=H, json={'pedido_folio': folio})
httpx.post(f'{BASE}/pedidos?simular_falla=true', headers=H, json={
    'cliente_rfc': 'EGO010101AAA', 'tipo_servicio': 'aereo',
    'origen': 'CDMX', 'destino': 'Chicago', 'incoterm': 'CIP', 'monto': 50000, 'moneda': 'MXN'
})
print('Listo. Abre el monitor.')
"
```
> Crea un cliente, un pedido, un reintento idempotente, una factura y una falla simulada.
> Abre el monitor y verás filas verdes, amarilla y roja.

---

## Simular eventos del CRM

```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion\crm-events

# Solo ver el payload, sin enviar nada
.\.venv\Scripts\python simular_eventos.py --todos --dry-run

# Enviar un evento al webhook de Power Automate (Camino A)
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino A

# Escribir evento en Excel de OneDrive (Camino B)
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino B

# Generar el Excel de pedidos para el flujo RPA
.\.venv\Scripts\python generar_excel_rpa.py
```
> `--dry-run` es útil para mostrar el JSON en la entrevista sin necesitar Power Automate activo.

---

## Correr los tests

```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-api
.\.venv\Scripts\pytest tests/ -v
```
> Debe mostrar 24 passed. Útil para demostrar que el código tiene cobertura de pruebas.
