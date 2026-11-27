# Diagrama de arquitectura — Nodo Cargo Logística

## Flujo completo de integración

```mermaid
flowchart TD
    subgraph CRM["CRM (crm-events/)"]
        OG["Oportunidad marcada\ncomo Ganada"]
        DS["Descuento solicitado\n> 15%"]
        CE["crm-events/emisor.py"]
        OG --> CE
        DS --> CE
    end

    subgraph PA["Power Automate (nube)"]
        F1["Flujo 1\nOportunidad ganada → ERP"]
        F2["Flujo 2\nAprobación de descuento"]
        F3["Flujo 3\nSeguimiento cotizaciones\n(diario 9AM)"]
        F4["Flujo 4\nReporte semanal\n(lunes 8AM)"]
    end

    subgraph PAD["Power Automate Desktop"]
        F5["Flujo 5\nRPA: captura en ERP legacy"]
    end

    subgraph ERP["ERP API (erp-api/) :8000"]
        C["/clientes"]
        P["/pedidos"]
        FA["/facturas/borrador"]
        LOG["/log"]
    end

    subgraph LEGACY["ERP Legacy (erp-legacy/) :8001"]
        LOGIN["/login"]
        FORM["/pedidos/nuevo"]
        LISTA["/pedidos"]
    end

    subgraph NOTIF["Notificaciones"]
        OL["Outlook\ncorreo ejecutivo"]
        AP["Aprobaciones\ngerente comercial"]
    end

    subgraph DATOS["Datos (Camino B)"]
        XL["Excel en OneDrive\ncrm_eventos.xlsx"]
        XR["Excel en OneDrive\npedidos_rpa.xlsx"]
    end

    %% Camino A
    CE -- "POST + HMAC\n(Camino A)" --> F1
    CE -- "POST + HMAC\n(Camino A)" --> F2

    %% Camino B
    CE -- "fila Excel\n(Camino B)" --> XL
    XL -- "trigger nueva fila" --> F1
    XL -- "trigger nueva fila" --> F2

    F1 -- "GET /clientes" --> C
    F1 -- "POST /clientes" --> C
    F1 -- "POST /pedidos\n+ Idempotency-Key" --> P
    F1 -- "POST /facturas/borrador" --> FA
    F1 -- "correo folio" --> OL

    F2 -- "solicitud" --> AP
    AP -- "aprobado/rechazado" --> OL

    F3 -- "recordatorio" --> OL
    F4 -- "reporte" --> OL

    XR -- "trigger fila No procesada" --> F5
    F5 -- "abre navegador\nllena formulario" --> LOGIN
    LOGIN --> FORM
    FORM -- "folio generado" --> F5
    F5 -- "escribe folio" --> XR
```

## Qué sistema hace qué

| Sistema | Tecnología | Puerto | Propósito en la demo |
|---|---|---|---|
| ERP API | FastAPI + SQLite | 8000 | Sistema destino con API REST; recibe clientes, pedidos y facturas |
| ERP Legacy | Flask + SQLite | 8001 | Sistema sin API; demuestra RPA cuando no hay integración posible |
| crm-events | Python scripts | — | Simula el CRM emitiendo eventos hacia Power Automate |
| Power Automate | Nube Microsoft | — | Orquesta todo: escucha eventos, llama al ERP, manda aprobaciones y correos |
| Power Automate Desktop | Windows local | — | RPA: controla el navegador para capturar en el ERP legacy |

## Camino A vs Camino B

```mermaid
flowchart LR
    CRM["CRM emite evento"]

    CRM -- "Camino A\nplan premium\nPOST HTTP + HMAC\ntrigger inmediato" --> PA_A["Power Automate\nTrigger HTTP"]
    CRM -- "Camino B\nplan estándar gratuito\nescribe fila en Excel\nOneDrive" --> XL["Excel OneDrive"]
    XL -- "polling cada 1 min\ntrigger nueva fila" --> PA_B["Power Automate\nTrigger Excel"]

    PA_A --> ERP["ERP API"]
    PA_B --> ERP
```
