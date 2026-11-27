from tests.conftest import CLIENTE_BASE


def test_crear_cliente_ok(client, headers):
    r = client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    assert r.status_code == 201
    data = r.json()
    assert data["rfc"] == CLIENTE_BASE["rfc"]
    assert data["razon_social"] == CLIENTE_BASE["razon_social"]
    assert "id" in data


def test_crear_cliente_rfc_duplicado(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    r = client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    assert r.status_code == 409
    assert r.json()["detail"]["codigo"] == "RFC_DUPLICADO"


def test_crear_cliente_rfc_invalido(client, headers):
    payload = {**CLIENTE_BASE, "rfc": "RFC-INVALIDO"}
    r = client.post("/clientes", json=payload, headers=headers)
    assert r.status_code == 422


def test_crear_cliente_sin_api_key(client):
    r = client.post("/clientes", json=CLIENTE_BASE)
    assert r.status_code == 422


def test_crear_cliente_api_key_incorrecta(client):
    r = client.post("/clientes", json=CLIENTE_BASE, headers={"X-API-Key": "incorrecta"})
    assert r.status_code == 401


def test_buscar_cliente_ok(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    r = client.get(f"/clientes?rfc={CLIENTE_BASE['rfc']}", headers=headers)
    assert r.status_code == 200
    assert r.json()["rfc"] == CLIENTE_BASE["rfc"]


def test_buscar_cliente_no_encontrado(client, headers):
    r = client.get("/clientes?rfc=NCA999999ZZZ", headers=headers)
    assert r.status_code == 404
    assert r.json()["detail"]["codigo"] == "CLIENTE_NO_ENCONTRADO"


def test_buscar_cliente_rfc_en_minusculas(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    r = client.get(f"/clientes?rfc={CLIENTE_BASE['rfc'].lower()}", headers=headers)
    assert r.status_code == 200
