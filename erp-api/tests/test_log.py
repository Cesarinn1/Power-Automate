from tests.conftest import CLIENTE_BASE


def test_log_registra_llamadas(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    r = client.get("/log", headers=headers)
    assert r.status_code == 200
    entradas = r.json()
    assert len(entradas) >= 1
    assert entradas[0]["endpoint"] == "/clientes"


def test_log_filtra_por_resultado(client, headers):
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)
    client.post("/clientes", json=CLIENTE_BASE, headers=headers)

    r = client.get("/log?resultado=ok", headers=headers)
    for entrada in r.json():
        assert entrada["resultado"] == "ok"

    r = client.get("/log?resultado=conflicto", headers=headers)
    assert any(e["resultado"] == "conflicto" for e in r.json())


def test_log_sin_api_key(client):
    r = client.get("/log")
    assert r.status_code == 422
