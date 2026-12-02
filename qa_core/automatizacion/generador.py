"""Pide al modelo las páginas y pasos de automatización de los casos seleccionados."""

import pandas as pd

from ..prompts import prompt_automatizacion
from .casos import codigo_caso
from .esquemas import ProyectoAutomatizado
from .normalizar import normalizar

CASOS_POR_LLAMADA = 10  # lotes pequeños: respuestas más fiables y menos tokens por llamada
MAX_CARACTERES_CASO = 700


def _recortar(texto, maximo: int = MAX_CARACTERES_CASO) -> str:
    return " ".join(str(texto or "").split())[:maximo]


def _texto_casos(df: pd.DataFrame) -> str:
    bloques = []
    for _, fila in df.iterrows():
        bloques.append(
            f"## {codigo_caso(fila.get('Título', ''))}\n"
            f"Título: {_recortar(fila.get('Título', ''))}\n"
            f"HU: {_recortar(fila.get('HU', ''))}\n"
            f"Precondición: {_recortar(fila.get('Precondición', ''))}\n"
            f"Datos de prueba: {_recortar(fila.get('Datos de Prueba', ''))}\n"
            f"Pasos: {_recortar(fila.get('Pasos de Prueba', ''), 1500)}\n"
            f"Resultado esperado: {_recortar(fila.get('Resultado Esperado', ''))}"
        )
    return "\n\n".join(bloques)


def _resumen_paginas(resultados: list[ProyectoAutomatizado]) -> str:
    vistas: dict[str, list[str]] = {}
    for resultado in resultados:
        for p in resultado.paginas:
            vistas.setdefault(p.nombre, [])
            vistas[p.nombre] += [e.nombre for e in p.elementos if e.nombre not in vistas[p.nombre]]
    return "\n".join(f"- {nombre}: {', '.join(elementos) or '(sin elementos)'}" for nombre, elementos in vistas.items())


def generar_automatizacion(llm, df: pd.DataFrame, url_base: str = "") -> tuple[ProyectoAutomatizado, list[str]]:
    """Genera el proyecto (páginas y casos) para las filas de df; devuelve también los avisos de revisión."""
    if df.empty:
        raise ValueError("No hay casos seleccionados para automatizar.")
    codigos = [codigo_caso(t) for t in df["Título"]]
    if len(set(codigos)) != len(codigos):
        raise ValueError("Hay códigos de caso repetidos en la selección (CP1.1, CP1.2...). Corrígelos en el Excel.")

    estructurado = llm.with_structured_output(ProyectoAutomatizado)
    resultados: list[ProyectoAutomatizado] = []
    for inicio in range(0, len(df), CASOS_POR_LLAMADA):
        lote = df.iloc[inicio:inicio + CASOS_POR_LLAMADA]
        respuesta = estructurado.invoke(
            prompt_automatizacion(_texto_casos(lote), url_base, _resumen_paginas(resultados))
        )
        if respuesta is None:
            raise ValueError("El modelo no devolvió resultado. Intenta de nuevo o usa otro modelo.")
        resultados.append(respuesta)

    proyecto, avisos = normalizar(resultados, codigos)
    if not proyecto.casos:
        raise ValueError("El modelo no devolvió casos utilizables. Intenta de nuevo o usa otro modelo.")
    return proyecto, avisos
