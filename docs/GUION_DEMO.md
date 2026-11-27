# Guión de demo — 5 minutos

Estructura: problema → solución en vivo → falla controlada → aprobación → RPA.

---

## 0:00 — El problema (45 segundos)

> "Hoy en Nodo Cargo, cuando un ejecutivo cierra una oportunidad en el CRM,
> alguien tiene que abrir el ERP y capturar el pedido a mano. Eso tarda,
> genera errores de captura y nadie sabe si ya se hizo o no.
> Este proyecto conecta los dos sistemas para que eso pase solo."

Muestra en pantalla:
- Terminal con el ERP API corriendo en el puerto 8000.
- El ERP legacy en `http://localhost:8001` — login con `operador / Nodo2026`.
- La lista de pedidos vacía o con solo los datos de seed.

---

## 0:45 — Oportunidad ganada (1 minuto 30 segundos)

> "Voy a marcar una oportunidad como ganada desde el CRM.
> En producción esto lo haría el CRM al cambiar el estatus;
> aquí lo simulo con un script."

**Ejecuta en terminal:**
```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion\crm-events
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino A
```

Mientras corre:
> "El script arma el payload JSON, calcula una firma HMAC con el secreto
> compartido y hace un POST al webhook de Power Automate."

Cambia a la pantalla de Power Automate y muestra el flujo ejecutándose
(ícono de reloj → ejecución en progreso → check verde).

> "El flujo recibió el evento, buscó el cliente por RFC, como no existía
> lo creó, luego creó el pedido con un Idempotency-Key para que si el
> flujo se reintenta no duplique el registro, y finalmente generó la
> factura borrador."

Abre `http://localhost:8000/docs` y ejecuta `GET /log`:

> "En el log del ERP veo las tres llamadas: POST a clientes, POST a pedidos,
> POST a facturas. Todo con código 201."

---

## 2:15 — Falla controlada y reintento (1 minuto)

> "Ahora voy a demostrar qué pasa si el ERP falla en el momento justo."

**Ejecuta:**
```powershell
.\.venv\Scripts\python simular_eventos.py --tipo oportunidad.ganada --camino A
```

Pero primero abre otra terminal y llama manualmente con `simular_falla=true`
para mostrar el 503:

```powershell
cd C:\Users\cguad\Projects\nodo-cargo-integracion\erp-api
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
# En otra terminal:
curl -X POST "http://localhost:8000/pedidos?simular_falla=true" -H "X-API-Key: TU_CLAVE"
```

Muestra el 503 en la respuesta.

> "El ERP devolvió 503. En Power Automate configuré una política de reintentos
> exponencial: espera 10 segundos, reintenta, espera 20, reintenta.
> Si después de 4 intentos sigue fallando, el Ámbito de error atrapa la
> excepción y manda un correo a sistemas para que intervengan."

Muestra el correo de alerta que llegó a tu bandeja o el historial del flujo
con el Ámbito de error en rojo.

---

## 3:15 — Aprobación de descuento (1 minuto)

> "Segundo caso: un ejecutivo pide un descuento del 26%, que supera el límite
> del 15%. Eso necesita visto bueno del gerente."

**Ejecuta:**
```powershell
.\.venv\Scripts\python simular_eventos.py --tipo cotizacion.descuento_solicitado --camino A
```

> "El flujo detectó que `descuento_porcentaje` es mayor a 15 y mandó una
> solicitud de aprobación al gerente por el conector de Aprobaciones."

Muestra la notificación de aprobación en Outlook o en Teams.
Aprueba o rechaza en vivo.

> "Según la respuesta, el flujo actualiza el estatus y avisa al ejecutivo.
> Todo sin que el gerente tenga que abrir el CRM."

---

## 4:15 — RPA en el ERP legacy (45 segundos)

> "Último punto: este sistema de aquí" — señala `http://localhost:8001` —
> "no tiene API. Es un sistema viejo que solo acepta capturas por formulario.
> Cuando no puedes integrar por API, usas RPA."

Ejecuta el flujo de Power Automate Desktop en vivo o muestra la grabación:
- El navegador se abre solo.
- Inicia sesión con `operador / Nodo2026`.
- Llena el formulario campo por campo.
- El folio aparece en pantalla: `LEG-2026-00003`.
- El script lo lee y lo escribe de vuelta en el Excel.

> "Power Automate Desktop lo hace igual que lo haría un operador,
> pero sin errores de tipeo y en segundos."

---

## 4:45 — Cierre (15 segundos)

> "En resumen: el CRM y el ERP se sincronizan solos, los descuentos se
> aprueban con trazabilidad, los sistemas sin API se integran por RPA,
> y todo queda registrado en el log para auditoría.
> Eso es lo que construí."

---

## Checklist antes de la demo

- [ ] ERP API corriendo en `http://localhost:8000`
- [ ] ERP Legacy corriendo en `http://localhost:8001`
- [ ] Túnel activo (cloudflared o ngrok) y URL actualizada en Power Automate
- [ ] `.env` del CRM con `POWER_AUTOMATE_WEBHOOK_URL` correcta
- [ ] Al menos un flujo de Power Automate activado y sin errores previos
- [ ] Bandeja de correo abierta para mostrar notificaciones en vivo
- [ ] Excel `crm_eventos.xlsx` en OneDrive (solo para Camino B)
- [ ] Excel `pedidos_rpa.xlsx` con al menos una fila `procesado = No`
