import io

import pytest
from openpyxl import Workbook

from qa_core.matriz import MatrizError, leer_matriz


def _excel(filas) -> bytes:
    wb = Workbook()
    wb.active.title = "Casos de prueba"
    for fila in filas:
        wb.active.append(fila)
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def test_leer_matriz_recupera_cabecera_y_casos():
    excel = _excel([
        ["PROYECTO", "[P-1] Demo"], ["OBJETIVO", "[G-1] Login"], ["PRODUCTO", "Portal"], [], [],
        ["HU", "Título", "Pasos de Prueba", "Resultado Esperado", "Importancia"],
        ["HU001", "CP1.1 Login válido", "1. Abrir login\n2. Clic en Entrar", "Se muestra el inicio", "Alta"],
        [None, None, None, None, None],                                  # fila vacía: se ignora
        ["HU001", "CP1.2 Clave inválida", "1. Abrir login", "Mensaje de error", None],
    ])
    cabecera, df = leer_matriz(excel)
    assert cabecera == {"proyecto": "[P-1] Demo", "objetivo": "[G-1] Login", "producto": "Portal"}
    assert list(df["Título"]) == ["CP1.1 Login válido", "CP1.2 Clave inválida"]
    assert df.loc[0, "Pasos de Prueba"] == "1. Abrir login\n2. Clic en Entrar"
    assert df.loc[1, "Importancia"] == ""


def test_leer_matriz_rechaza_excel_ajeno():
    with pytest.raises(MatrizError, match="Título"):
        leer_matriz(_excel([["a", "b"]]))
    with pytest.raises(MatrizError, match="Resultado Esperado"):
        leer_matriz(_excel([["Título", "Pasos de Prueba"], ["CP1.1 X", "1. Abrir"]]))
    with pytest.raises(MatrizError, match="no tiene casos"):
        leer_matriz(_excel([["Título", "Pasos de Prueba", "Resultado Esperado"]]))
    with pytest.raises(MatrizError):
        leer_matriz(b"no es un excel")
