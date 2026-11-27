import sqlite3
import os

DATABASE_PATH = os.environ.get("DATABASE_PATH", "legacy_erp.db")


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            username  TEXT UNIQUE NOT NULL,
            password  TEXT NOT NULL,
            nombre    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pedidos (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            folio          TEXT UNIQUE NOT NULL,
            cliente        TEXT NOT NULL,
            rfc_cliente    TEXT NOT NULL,
            tipo_servicio  TEXT NOT NULL,
            origen         TEXT NOT NULL,
            destino        TEXT NOT NULL,
            incoterm       TEXT NOT NULL,
            monto          REAL NOT NULL,
            moneda         TEXT NOT NULL DEFAULT 'MXN',
            estatus        TEXT NOT NULL DEFAULT 'Registrado',
            capturado_por  TEXT NOT NULL,
            fecha_captura  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
    """)

    conn.commit()
    conn.close()


def generar_folio(conn):
    from datetime import datetime
    año = datetime.now().strftime("%Y")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM pedidos")
    total = cursor.fetchone()[0]
    return f"LEG-{año}-{total + 1:05d}"
