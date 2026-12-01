# Comandos — Nodo Cargo Logística

## Primera vez

```powershell
cd erp-api
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
```

```powershell
cd erp-legacy
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
.\.venv\Scripts\python seed.py
```

```powershell
cd crm-events
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cp .env.example .env
```

## Levantar todo

```powershell
.\start.ps1 -Tunel ninguno
.\start.ps1
.\start.ps1 -Tunel ngrok
```

## Servicios por separado

```powershell
cd erp-api
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

```powershell
cd erp-legacy
.\.venv\Scripts\python app.py
```

## URLs

| URL | |
|---|---|
| `http://localhost:8000/docs` | Swagger ERP API |
| `http://localhost:8000/monitor?key=KnGumu1974` | Monitor en tiempo real |
| `http://localhost:8001` | ERP Legacy (operador / Nodo2026) |

## Datos de prueba para el monitor

```powershell
cd erp-api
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
print('listo')
"
```

## Eventos del CRM

```powershell
cd crm-events
.\.venv\Scripts\python simular_eventos.py --todos --dry-run
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino A
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino B
.\.venv\Scripts\python generar_excel_rpa.py
```

## Tests

```powershell
cd erp-api
.\.venv\Scripts\pytest tests/ -v
```
