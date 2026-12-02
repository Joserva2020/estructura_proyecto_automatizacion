"""Lee el Excel de casos de prueba (hoja "Casos de prueba")."""

import io

import pandas as pd

HOJA_CASOS = "Casos de prueba"
COLUMNAS_OBLIGATORIAS = ["Título", "Pasos de Prueba", "Resultado Esperado"]


class MatrizError(Exception):
    """El Excel no tiene el formato esperado."""


def _texto(valor) -> str:
    return "" if valor is None or (isinstance(valor, float) and pd.isna(valor)) else str(valor).strip()


def leer_matriz(datos: bytes) -> tuple[dict, pd.DataFrame]:
    """Devuelve (cabecera, casos) del Excel de casos de prueba.

    cabecera: claves proyecto, objetivo, producto (bloque superior de la hoja, si existe).
    """
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(datos), data_only=True)
    except Exception as e:  # archivo corrupto o no es un xlsx
        raise MatrizError(f"No se pudo abrir el Excel: {e}") from e

    hoja = wb[HOJA_CASOS] if HOJA_CASOS in wb.sheetnames else wb.worksheets[0]
    filas = list(hoja.iter_rows(min_row=1, max_row=min(hoja.max_row, 400), values_only=True))

    # La fila de encabezados es la que contiene "Título" (suele ser la 6)
    inicio = next((i for i, f in enumerate(filas) if "Título" in [_texto(c) for c in f]), None)
    if inicio is None:
        raise MatrizError(f"No encontré la columna 'Título'. Revisa que sea el Excel de casos de prueba "
                          f"(hoja '{HOJA_CASOS}').")

    cabecera = {}
    for fila in filas[:inicio]:
        clave = _texto(fila[0]).lower()
        if clave in ("proyecto", "objetivo", "producto") and len(fila) > 1:
            cabecera[clave] = _texto(fila[1])

    columnas = [_texto(c) for c in filas[inicio]]
    faltan = [c for c in COLUMNAS_OBLIGATORIAS if c not in columnas]
    if faltan:
        raise MatrizError(f"Faltan columnas en el Excel: {', '.join(faltan)}.")

    registros = []
    for fila in filas[inicio + 1:]:
        valores = {col: _texto(v) for col, v in zip(columnas, fila) if col}
        if valores.get("Título"):  # ignora filas vacías
            registros.append(valores)
    if not registros:
        raise MatrizError("El Excel no tiene casos de prueba.")

    return cabecera, pd.DataFrame(registros, columns=[c for c in columnas if c]).fillna("")
