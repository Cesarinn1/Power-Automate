"""
Genera eventos realistas para la demo de Power Automate.
Uso:
    python simular_eventos.py                      # imprime en pantalla, Camino A
    python simular_eventos.py --camino B           # escribe en Excel
    python simular_eventos.py --tipo oportunidad.ganada
    python simular_eventos.py --todos              # un evento de cada tipo
"""
import argparse
import json
import random
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

from emisor import emitir
from eventos import Evento

load_dotenv()

EMPRESAS = [
    ("Exportadora del Golfo SA de CV",    "EGO010101AAA"),
    ("Maquiladora Norteña SA de CV",      "MNO020202BBB"),
    ("Distribuidora Bajío SA de CV",      "DBA030303CCC"),
    ("Logística del Pacífico SA de CV",   "LPA040404DDD"),
    ("Importaciones Centro SA de CV",     "ICS050505EEE"),
    ("Automotriz Frontera SA de CV",      "AFR060606FFF"),
    ("Comercializadora Sureste SA de CV", "CSU070707GGG"),
    ("Química del Norte SA de CV",        "QNO080808HHH"),
]

EJECUTIVOS = ["Ana García", "Carlos Mendoza", "Laura Reyes", "Roberto Sánchez"]

RUTAS = [
    ("Manzanillo, Colima",    "Monterrey, Nuevo León",   "maritimo",   "FOB"),
    ("Veracruz, Ver.",        "Houston, TX",             "maritimo",   "CIF"),
    ("Ciudad de México",      "Chicago, IL",             "aereo",      "CIP"),
    ("Lázaro Cárdenas, Mich.","Guadalajara, Jal.",       "terrestre",  "DAP"),
    ("Altamira, Tamps.",      "Rotterdam, Países Bajos", "maritimo",   "CIF"),
    ("Tijuana, B.C.",         "Los Ángeles, CA",         "terrestre",  "EXW"),
    ("Monterrey, N.L.",       "Laredo, TX",              "terrestre",  "FOB"),
    ("Ciudad Juárez, Chih.",  "El Paso, TX",             "terrestre",  "DAP"),
]


def _empresa():
    return random.choice(EMPRESAS)


def _ruta():
    return random.choice(RUTAS)


def _monto(minimo=15000, maximo=350000):
    return round(random.uniform(minimo, maximo), 2)


def _oportunidad_id():
    return f"OPP-2026-{random.randint(1, 999):03d}"


def _cotizacion_id():
    return f"COT-2026-{random.randint(1, 999):03d}"


def crear_oportunidad_ganada() -> Evento:
    nombre, rfc = _empresa()
    origen, destino, servicio, incoterm = _ruta()
    return Evento(
        tipo="oportunidad.ganada",
        datos={
            "oportunidad_id": _oportunidad_id(),
            "cliente_rfc": rfc,
            "cliente_nombre": nombre,
            "ejecutivo": random.choice(EJECUTIVOS),
            "monto": _monto(),
            "moneda": random.choice(["MXN", "USD"]),
            "tipo_servicio": servicio,
            "origen": origen,
            "destino": destino,
            "incoterm": incoterm,
            "descuento_porcentaje": 0,
        },
    )


def crear_cotizacion_creada() -> Evento:
    nombre, rfc = _empresa()
    origen, destino, servicio, incoterm = _ruta()
    return Evento(
        tipo="cotizacion.creada",
        datos={
            "cotizacion_id": _cotizacion_id(),
            "cliente_rfc": rfc,
            "cliente_nombre": nombre,
            "ejecutivo": random.choice(EJECUTIVOS),
            "monto": _monto(),
            "moneda": random.choice(["MXN", "USD"]),
            "tipo_servicio": servicio,
            "origen": origen,
            "destino": destino,
            "incoterm": incoterm,
            "descuento_porcentaje": 0,
        },
    )


def crear_descuento_solicitado() -> Evento:
    nombre, rfc = _empresa()
    descuento = round(random.uniform(5, 30), 1)
    return Evento(
        tipo="cotizacion.descuento_solicitado",
        datos={
            "cotizacion_id": _cotizacion_id(),
            "cliente_rfc": rfc,
            "cliente_nombre": nombre,
            "ejecutivo": random.choice(EJECUTIVOS),
            "monto": _monto(),
            "moneda": "MXN",
            "descuento_porcentaje": descuento,
            "requiere_aprobacion": descuento > 15,
            "motivo": random.choice([
                "Cliente solicita ajuste por volumen",
                "Negociación de contrato anual",
                "Competencia ofrece precio menor",
                "Cierre de trimestre",
            ]),
        },
    )


def crear_cliente_actualizado() -> Evento:
    nombre, rfc = _empresa()
    return Evento(
        tipo="cliente.actualizado",
        datos={
            "cliente_rfc": rfc,
            "cliente_nombre": nombre,
            "campos_modificados": random.sample(
                ["email", "telefono", "credito_limite", "regimen_fiscal"], k=2
            ),
            "modificado_por": random.choice(EJECUTIVOS),
        },
    )


FABRICAS = {
    "oportunidad.ganada":              crear_oportunidad_ganada,
    "cotizacion.creada":               crear_cotizacion_creada,
    "cotizacion.descuento_solicitado": crear_descuento_solicitado,
    "cliente.actualizado":             crear_cliente_actualizado,
}


def main():
    parser = argparse.ArgumentParser(description="Simula eventos del CRM de Nodo Cargo")
    parser.add_argument(
        "--tipo",
        choices=list(FABRICAS.keys()),
        default="oportunidad.ganada",
        help="Tipo de evento a generar",
    )
    parser.add_argument(
        "--todos",
        action="store_true",
        help="Genera un evento de cada tipo",
    )
    parser.add_argument(
        "--camino",
        choices=["A", "B"],
        default="A",
        help="A=webhook HTTP, B=Excel en OneDrive",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Solo muestra el payload, no envía ni escribe",
    )
    args = parser.parse_args()

    tipos = list(FABRICAS.keys()) if args.todos else [args.tipo]

    for tipo in tipos:
        evento = FABRICAS[tipo]()
        payload = evento.to_dict()

        print(f"\n{'='*60}")
        print(f"Evento: {tipo}")
        print(json.dumps(payload, ensure_ascii=False, indent=2))

        if args.dry_run:
            print("  [dry-run] No se envió.")
            continue

        print(f"  Enviando (Camino {args.camino})...")
        try:
            resultado = emitir(evento, camino=args.camino)
            print(f"  Resultado: {json.dumps(resultado, ensure_ascii=False)}")
        except EnvironmentError as exc:
            print(f"  ERROR de configuración: {exc}", file=sys.stderr)
            print("  Tip: configura .env o usa --dry-run para solo ver el payload.")
            sys.exit(1)


if __name__ == "__main__":
    main()
