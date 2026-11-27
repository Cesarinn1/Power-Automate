from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"codigo": "ERROR_INTERNO", "mensaje": "Error interno del servidor"},
    )
