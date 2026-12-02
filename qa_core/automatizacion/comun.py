"""Piezas comunes a todos los frameworks: opciones del proyecto, plantillas, variables ENV y selectores."""

import re
from dataclasses import dataclass
from pathlib import Path

from .esquemas import ProyectoAutomatizado

CARPETA_BASE_PLANTILLAS = Path(__file__).parent / "plantillas"
OPCIONES_CI = ["Ninguno", "GitHub Actions", "Jenkins"]
URL_POR_DEFECTO = "http://localhost:3000"
RE_ENV = re.compile(r"^ENV:([A-Z][A-Z0-9_]*)$")


@dataclass
class OpcionesProyecto:
    nombre: str = "automatizacion-pruebas"
    base_url: str = ""
    ci: str = "Ninguno"  # uno de OPCIONES_CI


def url_valida(url: str) -> str:
    """Devuelve la URL si empieza con http(s) y no tiene espacios; si no, la URL por defecto."""
    url = (url or "").strip()
    return url if re.fullmatch(r"https?://[^\s'\"\\<>]+", url) else URL_POR_DEFECTO


def leer_plantilla(carpeta: Path, nombre: str) -> str:
    return (carpeta / nombre).read_text(encoding="utf-8")


def sustituir(texto: str, valores: dict[str, str]) -> str:
    for clave, valor in valores.items():
        texto = texto.replace("{{" + clave + "}}", valor)
    return texto


def variables_env(proyecto: ProyectoAutomatizado) -> list[str]:
    """Nombres de las variables 'ENV:NOMBRE' que usan los pasos, en orden de aparición."""
    nombres = []
    for caso in proyecto.casos:
        for paso in caso.pasos:
            coincide = RE_ENV.match(paso.valor)
            if coincide and coincide.group(1) not in nombres:
                nombres.append(coincide.group(1))
    return nombres


def valores_comunes(proyecto: ProyectoAutomatizado, opciones: OpcionesProyecto) -> dict[str, str]:
    """Valores de plantilla que no dependen del lenguaje."""
    base_url = url_valida(opciones.base_url)
    variables = variables_env(proyecto)
    return {
        "BASE_URL_ENV": base_url,
        "NOMBRE_PROYECTO": opciones.nombre.strip() or "Automatización de pruebas",
        "VARIABLES_ENV": "\n".join(f"{v}=" for v in variables),
        "VARIABLES_CI": "\n".join(f"          {v}: ${{{{ secrets.{v} }}}}" for v in variables),
    }


def archivo_ci(carpeta: Path, ci: str, valores: dict[str, str]) -> dict[str, str]:
    """Archivo del pipeline elegido (vacío si no se eligió ninguno)."""
    if ci == "GitHub Actions":
        return {".github/workflows/tests.yml": sustituir(leer_plantilla(carpeta, "github-workflow.yml.tpl"), valores)}
    if ci == "Jenkins":
        return {"Jenkinsfile": sustituir(leer_plantilla(carpeta, "Jenkinsfile.tpl"), valores)}
    return {}


def render_pendientes(proyecto: ProyectoAutomatizado, ruta_pagina, nombre_en_codigo, ayuda: str) -> str:
    """SELECTORES_PENDIENTES.md: qué selector falta, en qué archivo y qué casos lo usan.

    ruta_pagina(clase) y nombre_en_codigo(elemento) dan la ruta y el nombre tal como quedan en el código generado.
    """
    usados: dict[tuple[str, str], list[str]] = {}
    for caso in proyecto.casos:
        for paso in caso.pasos:
            if paso.elemento:
                usados.setdefault((paso.pagina, paso.elemento), [])
                if caso.codigo not in usados[(paso.pagina, paso.elemento)]:
                    usados[(paso.pagina, paso.elemento)].append(caso.codigo)

    filas = []
    for pagina in proyecto.paginas:
        for e in pagina.elementos:
            casos = ", ".join(usados.get((pagina.nombre, e.nombre), [])) or "-"
            celdas = [f"`{ruta_pagina(pagina.nombre)}`", f"`{nombre_en_codigo(e.nombre)}`", e.descripcion,
                      f"`{e.selector_ejemplo}`", casos]
            filas.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in celdas) + " |")
    cuerpo = "\n".join(filas) if filas else "| (ninguno) | | | | |"
    return (
        "# Selectores pendientes\n\n"
        f"{ayuda}\n\n"
        "| Archivo | Elemento | Descripción | Ejemplo | Casos |\n"
        "|---|---|---|---|---|\n"
        f"{cuerpo}\n"
    )


def contar_selectores_pendientes(proyecto: ProyectoAutomatizado) -> int:
    return sum(len(p.elementos) for p in proyecto.paginas)
