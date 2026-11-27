from tests.conftest import CLIENTE_BASE

PEDIDO_BASE = {
    "cliente_rfc": CLIENTE_BASE["rfc"],
    "tipo_servicio": "maritimo",
    "origen": "Manzanillo, Colima",
    "destino": "Monterrey, Nuevo León",
    "incoterm": "FOB",
    "monto": 85000.00,
    "moneda": "MXN",
}


def _crear_cliente(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)


def test_crear_pedido_ok(client, headers):
    _crear_cliente(client, headers)
    r = client.post("/pedidos", json=PEDIDO_BASE, headers=headers)
    assert r.status_code == 201
    data = r.json()
    assert data["folio"].startswith("NC-")
    assert data["estatus"] == "cotizacion"
    assert data["cliente_rfc"] == PEDIDO_BASE["cliente_rfc"]


def test_crear_pedido_cliente_inexistente(client, headers):
    r = client.post("/pedidos", json=PEDIDO_BASE, headers=headers)
    assert r.status_code == 404
    assert r.json()["detail"]["codigo"] == "CLIENTE_NO_ENCONTRADO"


def test_crear_pedido_monto_invalido(client, headers):
    _crear_cliente(client, headers)
    payload = {**PEDIDO_BASE, "monto": -100}
    r = client.post("/pedidos", json=payload, headers=headers)
    assert r.status_code == 422


def test_crear_pedido_incoterm_invalido(client, headers):
    _crear_cliente(client, headers)
    payload = {**PEDIDO_BASE, "incoterm": "INVALIDO"}
    r = client.post("/pedidos", json=payload, headers=headers)
    assert r.status_code == 422


def test_idempotencia_pedido(client, headers):
    _crear_cliente(client, headers)
    idem_headers = {**headers, "Idempotency-Key": "test-idem-001"}
    r1 = client.post("/pedidos", json=PEDIDO_BASE, headers=idem_headers)
    r2 = client.post("/pedidos", json=PEDIDO_BASE, headers=idem_headers)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["folio"] == r2.json()["folio"]

    r3 = client.post("/pedidos", json=PEDIDO_BASE, headers=headers)
    assert r3.json()["folio"] != r1.json()["folio"]


def test_simular_falla(client, headers):
    _crear_cliente(client, headers)
    r = client.post("/pedidos?simular_falla=true", json=PEDIDO_BASE, headers=headers)
    assert r.status_code == 503
    assert r.json()["detail"]["codigo"] == "FALLA_SIMULADA"


def test_obtener_pedido_ok(client, headers):
    _crear_cliente(client, headers)
    folio = client.post("/pedidos", json=PEDIDO_BASE, headers=headers).json()["folio"]
    r = client.get(f"/pedidos/{folio}", headers=headers)
    assert r.status_code == 200
    assert r.json()["folio"] == folio


def test_obtener_pedido_no_encontrado(client, headers):
    r = client.get("/pedidos/NC-9999-99999", headers=headers)
    assert r.status_code == 404


def test_actualizar_estatus_ok(client, headers):
    _crear_cliente(client, headers)
    folio = client.post("/pedidos", json=PEDIDO_BASE, headers=headers).json()["folio"]
    r = client.patch(f"/pedidos/{folio}/estatus", json={"estatus": "confirmado"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["estatus"] == "confirmado"


def test_actualizar_estatus_invalido(client, headers):
    _crear_cliente(client, headers)
    folio = client.post("/pedidos", json=PEDIDO_BASE, headers=headers).json()["folio"]
    r = client.patch(f"/pedidos/{folio}/estatus", json={"estatus": "inventado"}, headers=headers)
    assert r.status_code == 422
