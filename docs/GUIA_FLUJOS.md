# Guía de flujos — Power Automate + Nodo Cargo Logística

Cada flujo incluye: objetivo de negocio, trigger, acciones en orden con configuración
exacta, expresiones, esquema JSON y diferencia entre Camino A (premium) y Camino B (estándar).

---

## Antes de empezar

### Conexiones que debes crear una sola vez

En Power Automate → Datos → Conexiones, crea estas antes de armar cualquier flujo:

| Conector | Para qué |
|---|---|
| Office 365 Outlook | enviar correos de notificación y alertas |
| Microsoft Teams | notificaciones opcionales al equipo |
| Aprobaciones | flujo de descuento |
| Excel Online (Business) | Camino B: leer/escribir eventos en OneDrive |
| HTTP | Camino A: llamar al ERP API (requiere plan premium) |

### Variables de entorno (úsalas en lugar de pegar URLs directo)

En Soluciones → tu solución → Agregar existente → Variable de entorno:

| Nombre | Valor de ejemplo |
|---|---|
| `erp_api_url` | `https://tu-tunel.trycloudflare.com` |
| `erp_api_key` | el valor de tu `.env` |
| `correo_sistemas` | `sistemas@nodocargo.mx` |
| `correo_gerente` | `gerente@nodocargo.mx` |

---

## Flujo 1 — Oportunidad ganada → ERP

**Objetivo:** cuando el CRM registra una oportunidad como ganada, crear el cliente
(si no existe), crear el pedido y la factura borrador en el ERP, y avisar al ejecutivo
con el folio asignado. Sin recaptura manual.

---

### Trigger

**Camino A (premium)**
- Tipo: `Cuando se recibe una solicitud HTTP`
- Método: POST
- Guarda la URL que genera Power Automate y ponla en `crm-events/.env` como
  `POWER_AUTOMATE_WEBHOOK_URL`

**Camino B (estándar)**
- Tipo: `Cuando se agrega una fila a una tabla de Excel` (Excel Online Business)
- Ubicación: OneDrive for Business
- Archivo: `nodo-cargo/crm_eventos.xlsx`
- Tabla: `Eventos`
- Intervalo de comprobación: 1 minuto

---

### Acción 1 — Analizar JSON

> Solo en Camino A. En Camino B los campos llegan directo como columnas.

- Nombre de acción: `Parsear evento CRM`
- Contenido: `triggerBody()`
- Esquema (pega esto en "Usar carga de ejemplo" → genera esquema automático,
  o pégalo directo):

```json
{
  "type": "object",
  "properties": {
    "evento_id":  { "type": "string" },
    "tipo":       { "type": "string" },
    "timestamp":  { "type": "string" },
    "origen":     { "type": "string" },
    "datos": {
      "type": "object",
      "properties": {
        "oportunidad_id":      { "type": "string" },
        "cliente_rfc":         { "type": "string" },
        "cliente_nombre":      { "type": "string" },
        "ejecutivo":           { "type": "string" },
        "monto":               { "type": "number" },
        "moneda":              { "type": "string" },
        "tipo_servicio":       { "type": "string" },
        "origen":              { "type": "string" },
        "destino":             { "type": "string" },
        "incoterm":            { "type": "string" },
        "descuento_porcentaje":{ "type": "number" }
      }
    }
  }
}
```

---

### Acción 2 — Inicializar variable: Idempotency-Key

- Nombre de acción: `Inicializar clave de idempotencia`
- Tipo: `Inicializar variable`
- Nombre de variable: `idempotencyKey`
- Tipo: Cadena
- Valor:
  - **Camino A:** `@{body('Parsear_evento_CRM')?['evento_id']}`
  - **Camino B:** `@{triggerBody()?['evento_id']}`

---

### Acción 3 — Ámbito: Proceso principal (try)

Agrega un `Ámbito` (Scope) y nómbralo `Proceso principal`. Todas las acciones
3 a 8 van dentro. Esto permite atrapar errores en bloque.

---

### Acción 4 — HTTP: Buscar cliente en ERP

- Nombre de acción: `Buscar cliente en ERP`
- Conector: HTTP
- Método: GET
- URI:
  ```
  @{variables('erp_api_url')}/clientes?rfc=@{body('Parsear_evento_CRM')?['datos']?['cliente_rfc']}
  ```
  Camino B:
  ```
  @{variables('erp_api_url')}/clientes?rfc=@{triggerBody()?['cliente_rfc']}
  ```
- Encabezados:
  | Clave | Valor |
  |---|---|
  | X-API-Key | `@{variables('erp_api_key')}` |
  | X-Origen | `power-automate-flujo1` |
- Reintentos: Exponencial, 3 intentos, intervalo PT5S

---

### Acción 5 — Condición: ¿El cliente existe?

- Nombre de acción: `¿Cliente existe en ERP?`
- Condición: `@{outputs('Buscar_cliente_en_ERP')['statusCode']}` **es igual a** `200`

**Rama SI (cliente existe):** no hacer nada (continúa al paso 6).

**Rama NO (cliente no existe):**

Agrega acción HTTP dentro de la rama NO:
- Nombre: `Crear cliente en ERP`
- Método: POST
- URI: `@{variables('erp_api_url')}/clientes`
- Encabezados:
  | Clave | Valor |
  |---|---|
  | Content-Type | `application/json` |
  | X-API-Key | `@{variables('erp_api_key')}` |
  | X-Origen | `power-automate-flujo1` |
- Cuerpo (Camino A):
  ```json
  {
    "rfc":            "@{body('Parsear_evento_CRM')?['datos']?['cliente_rfc']}",
    "razon_social":   "@{body('Parsear_evento_CRM')?['datos']?['cliente_nombre']}",
    "regimen_fiscal": "601 General de Ley Personas Morales",
    "email":          "pendiente@nodocargo.mx",
    "credito_dias":   30,
    "credito_limite": 0,
    "moneda":         "@{body('Parsear_evento_CRM')?['datos']?['moneda']}"
  }
  ```
  Camino B: reemplaza las expresiones por `@{triggerBody()?['cliente_rfc']}`, etc.

---

### Acción 6 — HTTP: Crear pedido en ERP

- Nombre: `Crear pedido en ERP`
- Método: POST
- URI: `@{variables('erp_api_url')}/pedidos`
- Encabezados:
  | Clave | Valor |
  |---|---|
  | Content-Type | `application/json` |
  | X-API-Key | `@{variables('erp_api_key')}` |
  | X-Origen | `power-automate-flujo1` |
  | Idempotency-Key | `@{variables('idempotencyKey')}` |
- Cuerpo (Camino A):
  ```json
  {
    "cliente_rfc":   "@{body('Parsear_evento_CRM')?['datos']?['cliente_rfc']}",
    "tipo_servicio": "@{body('Parsear_evento_CRM')?['datos']?['tipo_servicio']}",
    "origen":        "@{body('Parsear_evento_CRM')?['datos']?['origen']}",
    "destino":       "@{body('Parsear_evento_CRM')?['datos']?['destino']}",
    "incoterm":      "@{body('Parsear_evento_CRM')?['datos']?['incoterm']}",
    "monto":         @{body('Parsear_evento_CRM')?['datos']?['monto']},
    "moneda":        "@{body('Parsear_evento_CRM')?['datos']?['moneda']}",
    "notas":         "Generado automáticamente desde CRM. Oportunidad: @{body('Parsear_evento_CRM')?['datos']?['oportunidad_id']}"
  }
  ```
- Reintentos: Exponencial, 4 intentos, intervalo PT10S

---

### Acción 7 — Analizar JSON: respuesta del pedido

- Nombre: `Parsear respuesta pedido`
- Contenido: `body('Crear_pedido_en_ERP')`
- Esquema mínimo:
  ```json
  {
    "type": "object",
    "properties": {
      "folio":       { "type": "string" },
      "cliente_rfc": { "type": "string" },
      "monto":       { "type": "number" },
      "moneda":      { "type": "string" },
      "estatus":     { "type": "string" }
    }
  }
  ```

---

### Acción 8 — HTTP: Crear factura borrador

- Nombre: `Crear factura borrador`
- Método: POST
- URI: `@{variables('erp_api_url')}/facturas/borrador`
- Encabezados: igual que acción 6 (sin Idempotency-Key)
- Cuerpo:
  ```json
  {
    "pedido_folio": "@{body('Parsear_respuesta_pedido')?['folio']}"
  }
  ```

---

### Acción 9 — Enviar correo de notificación

- Nombre: `Notificar al ejecutivo`
- Conector: Office 365 Outlook → Enviar correo (V2)
- Para: `@{body('Parsear_evento_CRM')?['datos']?['ejecutivo']}@nodocargo.mx`
  (ajusta el dominio a tu caso de prueba; para demo usa tu propio correo)
- Asunto: `Pedido creado en ERP — @{body('Parsear_respuesta_pedido')?['folio']}`
- Cuerpo (HTML activado):
  ```html
  <p>Se registró el pedido en el ERP automáticamente.</p>
  <table>
    <tr><td><b>Folio:</b></td><td>@{body('Parsear_respuesta_pedido')?['folio']}</td></tr>
    <tr><td><b>Cliente:</b></td><td>@{body('Parsear_evento_CRM')?['datos']?['cliente_nombre']}</td></tr>
    <tr><td><b>Ruta:</b></td><td>@{body('Parsear_evento_CRM')?['datos']?['origen']} → @{body('Parsear_evento_CRM')?['datos']?['destino']}</td></tr>
    <tr><td><b>Monto:</b></td><td>@{body('Parsear_evento_CRM')?['datos']?['monto']} @{body('Parsear_evento_CRM')?['datos']?['moneda']}</td></tr>
  </table>
  ```

---

### Acción 10 — Ámbito: Manejo de error (catch)

Agrega un segundo `Ámbito` **después** del ámbito principal, nómbralo `Manejo de error`.

Configurar ejecución:
- Haz clic en `...` del ámbito → `Configurar ejecución después de`
- Desmarca `Correcto`
- Marca `Ha producido un error` y `Se ha agotado el tiempo`

Dentro del ámbito de error, agrega:

**Acción: Enviar correo de alerta a sistemas**
- Conector: Office 365 Outlook
- Para: `@{variables('correo_sistemas')}`
- Asunto: `ERROR Flujo1 — Oportunidad ganada no procesada`
- Cuerpo:
  ```
  El flujo falló al procesar el evento del CRM.

  Evento ID: @{coalesce(body('Parsear_evento_CRM')?['evento_id'], 'no disponible')}
  Error: @{actions('Proceso_principal')?['error']?['message']}
  Hora: @{formatDateTime(utcNow(), 'dd/MM/yyyy HH:mm')} UTC
  ```

---

## Flujo 2 — Aprobación de descuento

**Objetivo:** si un ejecutivo solicita un descuento mayor al 15 % en una cotización,
el gerente comercial recibe una solicitud de aprobación; su respuesta actualiza
el estatus en el CRM y avisa al ejecutivo.

---

### Trigger

**Camino A:** igual que Flujo 1 (webhook HTTP), mismo endpoint o uno separado.
Filtra por tipo de evento en la condición del paso 2.

**Camino B:** `Cuando se agrega una fila a una tabla de Excel`
- Mismo archivo `crm_eventos.xlsx`, misma tabla `Eventos`
- Puedes usar el mismo flujo que el Flujo 1 y ramificar por `tipo`,
  o crear un flujo separado que solo se active si `tipo` = `cotizacion.descuento_solicitado`

---

### Acción 1 — Analizar JSON (Camino A)

Mismo esquema que Flujo 1, con campos adicionales para descuento:

```json
{
  "type": "object",
  "properties": {
    "evento_id": { "type": "string" },
    "tipo":      { "type": "string" },
    "datos": {
      "type": "object",
      "properties": {
        "cotizacion_id":        { "type": "string" },
        "cliente_nombre":       { "type": "string" },
        "ejecutivo":            { "type": "string" },
        "monto":                { "type": "number" },
        "moneda":               { "type": "string" },
        "descuento_porcentaje": { "type": "number" },
        "requiere_aprobacion":  { "type": "boolean" },
        "motivo":               { "type": "string" }
      }
    }
  }
}
```

---

### Acción 2 — Condición: ¿Descuento mayor a 15 %?

- Condición (Camino A):
  `@{body('Parsear_evento_CRM')?['datos']?['descuento_porcentaje']}` **es mayor que** `15`
- Condición (Camino B):
  `@{triggerBody()?['descuento_porcentaje']}` **es mayor que** `15`

---

### Rama SI — Descuento requiere aprobación

**Acción: Iniciar y esperar una aprobación**
- Nombre: `Solicitar aprobación de descuento`
- Conector: Aprobaciones → `Iniciar y esperar una aprobación`
- Tipo de aprobación: `Aprobar/Rechazar — Primer en responder`
- Título:
  ```
  Descuento @{body('Parsear_evento_CRM')?['datos']?['descuento_porcentaje']}% — @{body('Parsear_evento_CRM')?['datos']?['cotizacion_id']}
  ```
- Asignado a: `@{variables('correo_gerente')}`
- Detalles:
  ```
  Cliente: @{body('Parsear_evento_CRM')?['datos']?['cliente_nombre']}
  Monto cotización: @{body('Parsear_evento_CRM')?['datos']?['monto']} @{body('Parsear_evento_CRM')?['datos']?['moneda']}
  Descuento solicitado: @{body('Parsear_evento_CRM')?['datos']?['descuento_porcentaje']}%
  Motivo del ejecutivo: @{body('Parsear_evento_CRM')?['datos']?['motivo']}
  Solicitado por: @{body('Parsear_evento_CRM')?['datos']?['ejecutivo']}
  ```

**Acción: Condición sobre la respuesta**
- `@{body('Solicitar_aprobación_de_descuento')?['outcome']}` **es igual a** `Approve`

Rama SI (aprobado):
- Enviar correo al ejecutivo: `Descuento aprobado — @{body('Parsear_evento_CRM')?['datos']?['cotizacion_id']}`

Rama NO (rechazado):
- Enviar correo al ejecutivo: `Descuento rechazado — @{body('Parsear_evento_CRM')?['datos']?['cotizacion_id']}`
- Incluir comentario del gerente: `@{body('Solicitar_aprobación_de_descuento')?['responses'][0]?['comments']}`

---

### Rama NO — Descuento dentro del límite

- Enviar correo al ejecutivo indicando que el descuento se aprobó automáticamente
  por estar dentro del límite permitido.

---

## Flujo 3 — Seguimiento de cotizaciones

**Objetivo:** cada mañana recordar a cada ejecutivo las cotizaciones que llevan
más de 3 días sin respuesta del cliente.

---

### Trigger

- Tipo: `Periodicidad`
- Intervalo: 1 día
- Hora de inicio: `2026-01-01T09:00:00` con zona horaria `(UTC-06:00) Ciudad de México`

---

### Acción 1 — Obtener cotizaciones pendientes

**Camino B:** `Enumerar filas presentes en una tabla` (Excel Online Business)
- Archivo: `crm_eventos.xlsx`, tabla `Eventos`
- Filtrar filas (OData):
  `tipo eq 'cotizacion.creada' and procesado eq 'No'`

**Camino A:** HTTP GET al ERP o al CRM (si tienes endpoint de cotizaciones)

---

### Acción 2 — Filtrar por antigüedad mayor a 3 días

- Nombre: `Filtrar cotizaciones sin respuesta`
- Conector: `Filtrar matriz`
- Desde: salida del paso anterior (valor de las filas)
- Condición avanzada:
  ```
  @less(
    ticks(item()?['timestamp']),
    ticks(addDays(utcNow(), -3))
  )
  ```

---

### Acción 3 — Seleccionar ejecutivos únicos

- Nombre: `Obtener ejecutivos`
- Conector: `Seleccionar`
- Desde: resultado del filtro
- Mapa — clave `ejecutivo`: `@{item()?['ejecutivo']}`

Luego agrega `Unión` para deduplicar (o maneja duplicados en el bucle).

---

### Acción 4 — Para cada ejecutivo: enviar recordatorio

- Conector: `Aplicar a cada uno`
- Entrada: lista de ejecutivos
- Dentro del bucle:

  **Filtrar cotizaciones del ejecutivo actual:**
  - Conector: `Filtrar matriz`
  - Condición: `@{item()?['ejecutivo']}` **es igual a** `@{items('Aplicar_a_cada_uno')}`

  **Armar tabla HTML con sus cotizaciones:**
  - Conector: `Crear tabla HTML`
  - Desde: cotizaciones filtradas
  - Columnas: cotizacion_id, cliente_nombre, monto, moneda, timestamp

  **Enviar correo:**
  - Para: `@{items('Aplicar_a_cada_uno')}@nodocargo.mx`
  - Asunto: `Cotizaciones pendientes de seguimiento — @{formatDateTime(utcNow(), 'dd/MM/yyyy')}`
  - Cuerpo: tabla HTML generada

---

## Flujo 4 — Reporte semanal

**Objetivo:** cada lunes, enviar a dirección un resumen de cotizaciones enviadas
vs cerradas por ejecutivo, con el monto ganado de la semana.

---

### Trigger

- Tipo: `Periodicidad`
- Intervalo: 1 semana
- En estos días: `Lunes`
- Hora de inicio: `2026-01-05T08:00:00` con zona horaria `(UTC-06:00) Ciudad de México`

---

### Acción 1 — Calcular rango de la semana anterior

- Nombre: `Fecha inicio semana`
- Conector: `Inicializar variable`
- Valor: `@{formatDateTime(addDays(utcNow(), -7), 'yyyy-MM-dd')}`

- Nombre: `Fecha fin semana`
- Valor: `@{formatDateTime(addDays(utcNow(), -1), 'yyyy-MM-dd')}`

---

### Acción 2 — Obtener todos los eventos de la semana

**Camino B:** `Enumerar filas presentes en una tabla`
- Filtrar: `timestamp ge '@{variables('fechaInicio')}' and timestamp le '@{variables('fechaFin')}'`

---

### Acción 3 — Filtrar solo oportunidades ganadas

- Conector: `Filtrar matriz`
- Condición: `@{item()?['tipo']}` **es igual a** `oportunidad.ganada`

---

### Acción 4 — Crear tabla HTML con resultados

- Conector: `Crear tabla HTML`
- Columnas: ejecutivo, cliente_nombre, monto, moneda, oportunidad_id, timestamp

---

### Acción 5 — Agregar fila al Excel de reportes

- Conector: `Agregar una fila a una tabla` (Excel Online Business)
- Archivo: `nodo-cargo/reportes_semanales.xlsx`
- Tabla: `Reportes`
- Columnas: semana_inicio, semana_fin, total_oportunidades, monto_total

Expresión para monto total:
```
@{string(sum(body('Filtrar_oportunidades_ganadas')))}
```
> Para sumar montos en Power Automate necesitas una variable acumuladora dentro de un bucle `Aplicar a cada uno`. Inicializa `totalMonto` en 0 y en cada iteración: `@{add(variables('totalMonto'), float(item()?['monto']))}`.

---

### Acción 6 — Enviar correo a dirección

- Para: `@{variables('correo_gerente')}`
- Asunto: `Reporte semanal Nodo Cargo — @{variables('fechaInicio')} al @{variables('fechaFin')}`
- Cuerpo: tabla HTML del paso 4

---

## Flujo 5 — RPA con Power Automate Desktop

**Objetivo:** tomar pedidos de un Excel y capturarlos uno a uno en el ERP legacy
(`http://localhost:8001`) que no tiene API, usando automatización de interfaz web.

---

### Configuración previa

1. Instala Power Automate Desktop (gratis en Windows 10/11).
2. Instala la extensión de navegador que PAD solicita (Chrome o Edge).
3. Crea un Excel `pedidos_rpa.xlsx` con una tabla `Pedidos` y estas columnas:

| cliente | rfc_cliente | tipo_servicio | origen | destino | incoterm | monto | moneda | folio_legacy | procesado |
|---|---|---|---|---|---|---|---|---|---|
| Exportadora del Golfo SA de CV | EGO010101AAA | Maritimo | Veracruz, Ver. | Houston, TX | FOB | 125000 | USD | | No |

---

### Flujo de escritorio (Power Automate Desktop)

Crea un flujo nuevo en PAD. Agrega las siguientes acciones en orden:

**1. Lanzar nuevo Microsoft Edge**
- URL inicial: `http://localhost:8001/login`
- Modo: Normal
- Guardar instancia en: `Navegador`

**2. Esperar que el elemento de la página web esté disponible**
- Elemento web: `input#username`
- Tiempo de espera: 10 segundos

**3. Rellenar campo de texto en la página web**
- Elemento web: `input#username`
- Texto: `operador`

**4. Rellenar campo de texto en la página web**
- Elemento web: `input#password`
- Texto: `Nodo2026`

**5. Hacer clic en el vínculo de la página web**
- Elemento web: `input[type="submit"]`

**6. Esperar que el elemento esté disponible**
- Elemento web: `a[href="/pedidos/nuevo"]`

**7. Ir a la página web**
- URL: `http://localhost:8001/pedidos/nuevo`

**8. Esperar elemento disponible**
- Elemento web: `input#campo-cliente`

A partir de aquí repite las siguientes acciones para cada campo,
usando los datos de la fila activa del Excel:

**9–15. Rellenar campos del formulario**

| Elemento web | Variable del Excel |
|---|---|
| `input#campo-cliente` | `%ExcelData[IndiceFila]['cliente']%` |
| `input#campo-rfc` | `%ExcelData[IndiceFila]['rfc_cliente']%` |
| `select#campo-tipo-servicio` | Usar "Establecer valor de lista desplegable" |
| `input#campo-origen` | `%ExcelData[IndiceFila]['origen']%` |
| `input#campo-destino` | `%ExcelData[IndiceFila]['destino']%` |
| `select#campo-incoterm` | Usar "Establecer valor de lista desplegable" |
| `input#campo-monto` | `%ExcelData[IndiceFila]['monto']%` |
| `select#campo-moneda` | Usar "Establecer valor de lista desplegable" |

**16. Hacer clic en el botón Guardar**
- Elemento web: `input#btn-guardar`

**17. Esperar elemento disponible**
- Elemento web: `strong#folio-resultado`

**18. Extraer dato de la página web**
- Elemento web: `strong#folio-resultado`
- Guardar en variable: `FolioObtenido`

**19. Escribir en celda de Excel**
- Hoja de trabajo: `Pedidos`
- Columna: `folio_legacy` de la fila activa
- Valor: `%FolioObtenido%`

**20. Escribir en celda de Excel**
- Columna: `procesado` de la fila activa
- Valor: `Sí`

**21. Manejo de error (bloque En caso de error)**
Envuelve los pasos 9–20 en un bloque `En caso de error`:
- Si el elemento `input#campo-cliente` no aparece en 15 segundos,
  escribe `ERROR` en la columna `folio_legacy` y continúa con la siguiente fila.

---

### Flujo de nube que invoca al flujo de escritorio

Crea un flujo de nube con trigger manual (o recurrencia diaria):

1. `Enumerar filas presentes en una tabla` → lee `pedidos_rpa.xlsx`
2. `Filtrar matriz` → `procesado eq 'No'`
3. `Aplicar a cada uno` → para cada fila pendiente:
   - `Ejecutar un flujo de escritorio` → selecciona tu flujo PAD
   - Pasa las variables de la fila como parámetros de entrada

> Para pasar variables al flujo de escritorio: en PAD, declara variables de entrada
> (Variables → Entrada/Salida) con los mismos nombres que las columnas del Excel.

---

## Buenas prácticas aplicadas

Estos puntos los puedes mencionar en la entrevista cuando pregunten cómo armaste los flujos:

**Variables de entorno en lugar de valores hardcodeados**
La URL del ERP y la API key viven en variables de entorno de la solución, no dentro
de cada acción. Si cambias el ambiente (dev → prod) solo cambias la variable, no 20 acciones.

**Conexiones administradas dentro de soluciones**
Los flujos están en una Solución, no en "Mis flujos". Esto permite exportarlos e
importarlos entre ambientes sin romper conexiones.

**Nombres de acciones descriptivos**
Cada acción tiene un nombre que describe su intención (`Buscar cliente en ERP`,
`Crear pedido en ERP`) en lugar del nombre genérico que pone Power Automate
(`HTTP`, `HTTP 2`). Facilita la lectura del historial de ejecución.

**Idempotencia en la creación de pedidos**
El header `Idempotency-Key` lleva el `evento_id` del CRM. Si Power Automate reintenta
el flujo por una falla de red, el ERP detecta la clave repetida y devuelve la respuesta
original sin duplicar el pedido.

**Manejo de errores con Ámbitos (try/catch)**
El proceso principal vive en un Ámbito. Un segundo Ámbito configurado para ejecutar
"después de error" envía una alerta a sistemas. Así el equipo sabe inmediatamente
si un evento no se procesó.

**Política de reintentos exponencial**
Las acciones HTTP al ERP usan reintentos con backoff exponencial (PT10S base, 4 intentos).
Absorbe caídas momentáneas del túnel sin intervención manual.

**Secretos fuera del flujo**
La API key nunca se pega directamente en una acción. Va en una variable de entorno
de tipo secreto, que Power Automate almacena cifrada y no muestra en el historial de ejecución.

**Log de integración consultable**
El ERP registra cada llamada en `log_integracion`. Durante la demo puedes abrir
`GET /log` y mostrar en tiempo real que el flujo ejecutó exactamente los endpoints
correctos, en orden, con los códigos HTTP esperados.
