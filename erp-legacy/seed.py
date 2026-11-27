"""
Inicializa la base de datos con el usuario de prueba y pedidos de ejemplo.
Ejecutar una sola vez: python seed.py
"""
import hashlib
import os

from database import get_connection, init_db

os.environ.setdefault("DATABASE_PATH", "legacy_erp.db")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


USUARIO_PRUEBA = {
    "username": "operador",
    "password": "Nodo2026",
    "nombre": "Operador Legacy",
}

PEDIDOS_EJEMPLO = [
    {
        "folio": "LEG-2026-00001",
        "cliente": "Exportadora del Golfo SA de CV",
        "rfc_cliente": "EGO010101AAA",
        "tipo_servicio": "Maritimo",
        "origen": "Veracruz, Ver.",
        "destino": "Houston, TX",
        "incoterm": "FOB",
        "monto": 125000.00,
        "moneda": "USD",
        "estatus": "En tránsito",
        "capturado_por": "operador",
    },
    {
        "folio": "LEG-2026-00002",
        "cliente": "Maquiladora Norteña SA de CV",
        "rfc_cliente": "MNO020202BBB",
        "tipo_servicio": "Terrestre",
        "origen": "Monterrey, N.L.",
        "destino": "Laredo, TX",
        "incoterm": "DAP",
        "monto": 38500.00,
        "moneda": "MXN",
        "estatus": "Registrado",
        "capturado_por": "operador",
    },
]


def run():
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT OR IGNORE INTO usuarios (username, password, nombre) VALUES (?, ?, ?)",
        (USUARIO_PRUEBA["username"], hash_password(USUARIO_PRUEBA["password"]), USUARIO_PRUEBA["nombre"]),
    )

    for p in PEDIDOS_EJEMPLO:
        cur.execute(
            """INSERT OR IGNORE INTO pedidos
               (folio, cliente, rfc_cliente, tipo_servicio, origen, destino,
                incoterm, monto, moneda, estatus, capturado_por)
               VALUES (:folio, :cliente, :rfc_cliente, :tipo_servicio, :origen,
                       :destino, :incoterm, :monto, :moneda, :estatus, :capturado_por)""",
            p,
        )

    conn.commit()
    conn.close()

    print("Base de datos inicializada.")
    print(f"  Usuario: {USUARIO_PRUEBA['username']}")
    print(f"  Contraseña: {USUARIO_PRUEBA['password']}")
    print(f"  Pedidos de ejemplo: {len(PEDIDOS_EJEMPLO)}")


if __name__ == "__main__":
    run()
