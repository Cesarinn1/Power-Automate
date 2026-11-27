"""
Genera pedidos_rpa.xlsx con filas de prueba listas para el flujo RPA.
Uso: python generar_excel_rpa.py [--ruta RUTA_DESTINO]
"""
import argparse
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError:
    raise ImportError("Instala openpyxl: pip install openpyxl")

COLUMNAS = [
    "cliente", "rfc_cliente", "tipo_servicio", "origen",
    "destino", "incoterm", "monto", "moneda", "folio_legacy", "procesado",
]

FILAS = [
    {
        "cliente": "Exportadora del Golfo SA de CV",
        "rfc_cliente": "EGO010101AAA",
        "tipo_servicio": "Maritimo",
        "origen": "Veracruz, Ver.",
        "destino": "Houston, TX",
        "incoterm": "FOB",
        "monto": 125000.00,
        "moneda": "USD",
        "folio_legacy": "",
        "procesado": "No",
    },
    {
        "cliente": "Maquiladora Norteña SA de CV",
        "rfc_cliente": "MNO020202BBB",
        "tipo_servicio": "Terrestre",
        "origen": "Monterrey, N.L.",
        "destino": "Laredo, TX",
        "incoterm": "DAP",
        "monto": 38500.00,
        "moneda": "MXN",
        "folio_legacy": "",
        "procesado": "No",
    },
    {
        "cliente": "Logística del Pacífico SA de CV",
        "rfc_cliente": "LPA040404DDD",
        "tipo_servicio": "Aereo",
        "origen": "Ciudad de México",
        "destino": "Chicago, IL",
        "incoterm": "CIP",
        "monto": 67200.00,
        "moneda": "USD",
        "folio_legacy": "",
        "procesado": "No",
    },
]


def crear_excel(destino: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    header_fill = PatternFill("solid", fgColor="000080")
    header_font = Font(bold=True, color="FFFFFF", name="Arial", size=10)

    for col_idx, nombre in enumerate(COLUMNAS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=nombre)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for fila in FILAS:
        ws.append([fila[c] for c in COLUMNAS])

    anchos = [45, 15, 12, 25, 25, 10, 12, 8, 18, 10]
    for col_idx, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = ancho

    wb.save(destino)
    print(f"Archivo creado: {destino.resolve()}")
    print(f"  Filas de prueba: {len(FILAS)}")
    print(f"  Columnas: {', '.join(COLUMNAS)}")
    print()
    print("Mueve este archivo a tu carpeta de OneDrive y configura el flujo RPA")
    print("para leer desde esa ubicación.")


def main():
    parser = argparse.ArgumentParser(description="Genera pedidos_rpa.xlsx para el flujo RPA")
    parser.add_argument(
        "--ruta",
        default=".",
        help="Carpeta donde guardar el archivo (default: directorio actual)",
    )
    args = parser.parse_args()

    destino = Path(args.ruta) / "pedidos_rpa.xlsx"
    crear_excel(destino)


if __name__ == "__main__":
    main()
