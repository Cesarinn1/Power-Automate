from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from app.database import Base, engine
from app.models import Cliente, Factura, IdempotencyKey, LogIntegracion, Pedido  # noqa: F401
from app.routers import clientes, facturas, log, pedidos

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ERP Nodo Cargo Logística",
    description=(
        "API del ERP simulado para la demo de integración con Power Automate. "
        "Autenticación por header `X-API-Key`. "
        "Soporta idempotencia en la creación de pedidos mediante el header `Idempotency-Key`."
    ),
    version="1.0.0",
    contact={"name": "Área de Sistemas", "email": "sistemas@nodocargo.mx"},
)

app.include_router(clientes.router)
app.include_router(pedidos.router)
app.include_router(facturas.router)
app.include_router(log.router)


@app.get("/health", tags=["Sistema"], summary="Estado del servicio")
def health():
    return {"estado": "ok", "servicio": "ERP Nodo Cargo Logística"}


@app.get("/monitor", response_class=HTMLResponse, include_in_schema=False)
def monitor():
    return HTMLResponse(content=_MONITOR_HTML)


_MONITOR_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta http-equiv="refresh" content="5">
  <title>Monitor de integración — Nodo Cargo</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', Arial, sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; }
    header { background: #1e293b; padding: 16px 24px; border-bottom: 1px solid #334155; display: flex; align-items: center; gap: 12px; }
    header h1 { font-size: 18px; font-weight: 600; color: #f8fafc; }
    header .badge { background: #22c55e; color: #fff; font-size: 11px; padding: 2px 8px; border-radius: 999px; font-weight: 600; }
    .refresh-note { margin-left: auto; font-size: 12px; color: #64748b; }
    main { padding: 24px; }
    .stats { display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; }
    .stat-card { background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 16px 20px; min-width: 160px; }
    .stat-card .label { font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: .05em; }
    .stat-card .value { font-size: 28px; font-weight: 700; margin-top: 4px; }
    .value.ok { color: #22c55e; }
    .value.error { color: #ef4444; }
    .value.total { color: #60a5fa; }
    .value.idem  { color: #f59e0b; }
    table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; border: 1px solid #334155; }
    thead tr { background: #0f172a; }
    th { padding: 10px 14px; text-align: left; font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: .05em; font-weight: 600; }
    td { padding: 10px 14px; font-size: 13px; border-top: 1px solid #1e293b; }
    tr:hover td { background: #1e3a5f22; }
    .chip { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 11px; font-weight: 600; }
    .chip-ok        { background: #14532d; color: #22c55e; }
    .chip-error     { background: #450a0a; color: #ef4444; }
    .chip-idem      { background: #451a03; color: #f59e0b; }
    .chip-conflict  { background: #3b0764; color: #c084fc; }
    .chip-default   { background: #1e293b; color: #94a3b8; }
    .method { font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 4px; }
    .m-get    { background: #1e3a8a; color: #93c5fd; }
    .m-post   { background: #14532d; color: #86efac; }
    .m-patch  { background: #451a03; color: #fdba74; }
    code { font-size: 12px; color: #94a3b8; font-family: monospace; }
    .empty { text-align: center; padding: 48px; color: #475569; }
  </style>
</head>
<body>
  <header>
    <h1>Monitor de integración — Nodo Cargo ERP</h1>
    <span class="badge">EN VIVO</span>
    <span class="refresh-note">Actualiza cada 5 segundos</span>
  </header>
  <main>
    <div class="stats" id="stats">
      <div class="stat-card"><div class="label">Total llamadas</div><div class="value total" id="s-total">...</div></div>
      <div class="stat-card"><div class="label">Exitosas</div><div class="value ok" id="s-ok">...</div></div>
      <div class="stat-card"><div class="label">Errores</div><div class="value error" id="s-error">...</div></div>
      <div class="stat-card"><div class="label">Idempotentes</div><div class="value idem" id="s-idem">...</div></div>
    </div>
    <div id="tabla-wrapper"><p class="empty">Cargando...</p></div>
  </main>

  <script>
    const CHIP = {
      ok:             '<span class="chip chip-ok">ok</span>',
      error:          '<span class="chip chip-error">error</span>',
      idempotente:    '<span class="chip chip-idem">idempotente</span>',
      conflicto:      '<span class="chip chip-conflict">conflicto</span>',
    };
    function chip(r) { return CHIP[r] || `<span class="chip chip-default">${r}</span>`; }
    function methodBadge(m) { return `<span class="method m-${m.toLowerCase()}">${m}</span>`; }
    function ts(t) {
      const d = new Date(t);
      return d.toLocaleString('es-MX', {hour12: false});
    }

    async function cargar() {
      try {
        const apiKey = new URLSearchParams(location.search).get('key') || '';
        const headers = apiKey ? {'X-API-Key': apiKey} : {};
        const r = await fetch('/log?limite=100', {headers});
        if (r.status === 401) {
          document.getElementById('tabla-wrapper').innerHTML =
            '<p class="empty">Agrega ?key=TU_API_KEY a la URL para autenticarte.</p>';
          return;
        }
        const rows = await r.json();
        document.getElementById('s-total').textContent = rows.length;
        document.getElementById('s-ok').textContent    = rows.filter(x => x.resultado === 'ok').length;
        document.getElementById('s-error').textContent = rows.filter(x => x.resultado === 'error').length;
        document.getElementById('s-idem').textContent  = rows.filter(x => x.resultado === 'idempotente').length;

        if (!rows.length) {
          document.getElementById('tabla-wrapper').innerHTML = '<p class="empty">Sin registros aún. Dispara un evento desde crm-events.</p>';
          return;
        }
        const filas = rows.map(r => `
          <tr>
            <td><code>${ts(r.timestamp)}</code></td>
            <td>${methodBadge(r.metodo)}</td>
            <td><code>${r.endpoint}</code></td>
            <td><code>${r.origen}</code></td>
            <td>${chip(r.resultado)}</td>
            <td><code style="color:${r.codigo_http < 400 ? '#22c55e' : '#ef4444'}">${r.codigo_http}</code></td>
            <td><code style="font-size:11px;color:#64748b">${r.idempotency_key || '—'}</code></td>
          </tr>`).join('');
        document.getElementById('tabla-wrapper').innerHTML = `
          <table>
            <thead><tr>
              <th>Timestamp</th><th>Método</th><th>Endpoint</th>
              <th>Origen</th><th>Resultado</th><th>HTTP</th><th>Idempotency-Key</th>
            </tr></thead>
            <tbody>${filas}</tbody>
          </table>`;
      } catch(e) {
        document.getElementById('tabla-wrapper').innerHTML = `<p class="empty">Error al cargar: ${e.message}</p>`;
      }
    }
    cargar();
    setInterval(cargar, 5000);
  </script>
</body>
</html>"""


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"codigo": "ERROR_INTERNO", "mensaje": "Error interno del servidor"},
    )
