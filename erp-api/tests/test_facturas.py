from tests.conftest import CLIENTE_BASE

PEDIDO_BASE = {
    "cliente_rfc": CLIENTE_BASE["rfc"],
    "tipo_servicio": "aereo",
    "origen": "Ciudad de México",
    "destino": "Houston, TX",
    "incoterm": "CIF",
    "monto": 42000.00,
    "moneda": "USD",
}


def _setup(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    folio = client.post("/pedidos", json=PEDIDO_BASE, headers=headers).json()["folio"]
    return folio


def test_crear_factura_borrador_ok(client, headers):
    folio = _setup(client, headers)
    r = client.post("/facturas/borrador", json={"pedido_folio": folio}, headers=headers)
    assert r.status_code == 201
    data = r.json()
    assert data["folio"].startswith("FAC-")
    assert data["estatus"] == "borrador"
    assert data["pedido_folio"] == folio


def test_crear_factura_pedido_inexistente(client, headers):
    r = client.post("/facturas/borrador", json={"pedido_folio": "NC-9999-99999"}, headers=headers)
    assert r.status_code == 404


def test_crear_factura_duplicada(client, headers):
    folio = _setup(client, headers)
    client.post("/facturas/borrador", json={"pedido_folio": folio}, headers=headers)
    r = client.post("/facturas/borrador", json={"pedido_folio": folio}, headers=headers)
    assert r.status_code == 409
    assert r.json()["detail"]["codigo"] == "FACTURA_DUPLICADA"
