"""Nombres seguros (identificadores TypeScript y Python, carpetas y archivos) a partir de texto libre."""

import keyword
import re
import unicodedata

# Miembros de BasePage y palabras que un getter generado no debe pisar
RESERVADOS = {"page", "loc", "irA", "verificarUrlContiene", "constructor", "prototype"}
RESERVADOS_PY = {"page", "loc", "ir_a", "verificar_url_contiene"}


def _palabras(texto: str) -> list[str]:
    ascii_ = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.findall(r"[A-Za-z0-9]+", ascii_)


def nombre_pagina(texto: str) -> str:
    """PascalCase que termina en 'Page' (ej. 'login' -> 'LoginPage')."""
    nombre = "".join(p[:1].upper() + p[1:] for p in _palabras(texto)) or "App"
    if nombre[0].isdigit():
        nombre = "P" + nombre
    if not nombre.endswith("Page"):
        nombre += "Page"
    return "AppPage" if nombre == "Page" else nombre


def nombre_elemento(texto: str) -> str:
    """camelCase (ej. 'Campo usuario' -> 'campoUsuario')."""
    palabras = _palabras(texto)
    if not palabras:
        return "elemento"
    nombre = palabras[0][:1].lower() + palabras[0][1:] + "".join(p[:1].upper() + p[1:] for p in palabras[1:])
    if nombre[0].isdigit():
        nombre = "el" + nombre[0].upper() + nombre[1:]
    return nombre + "El" if nombre in RESERVADOS else nombre


def variable_de_pagina(clase: str) -> str:
    """'LoginPage' -> 'loginPage' (nunca 'page', porque las clases terminan en 'Page' y tienen más texto)."""
    return clase[:1].lower() + clase[1:]


def slug(texto: str, maximo: int = 40) -> str:
    """Minúsculas, sin tildes y con guiones; apto para carpetas y archivos."""
    return "-".join(_palabras(texto)).lower()[:maximo].strip("-")


def literal_ts(texto: str) -> str:
    """Cadena TypeScript entre comillas simples, sin saltos de línea ni caracteres de control."""
    limpio = re.sub(r"[\x00-\x1f  ]", " ", str(texto))
    return "'" + limpio.replace("\\", "\\\\").replace("'", "\\'") + "'"


def comentario_ts(texto: str) -> str:
    """Texto seguro para dentro de un comentario /** ... */ de una sola línea."""
    return re.sub(r"[\x00-\x1f  ]", " ", str(texto)).replace("*/", "* /").strip()


# ------------------------------------------------------------------ Python (PEP 8)
_CONTROL_PY = re.compile(r"[\x00-\x1f  ]")


def snake(nombre: str) -> str:
    """camelCase o PascalCase -> snake_case (ej. 'campoUsuario' -> 'campo_usuario', 'LoginPage' -> 'login_page')."""
    nombre = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", nombre)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", nombre).lower()


def elemento_py(nombre: str) -> str:
    """Elemento (camelCase, ya normalizado) como propiedad Python que no pisa BasePage ni palabras clave."""
    limpio = snake(nombre)
    return limpio + "_el" if limpio in RESERVADOS_PY or keyword.iskeyword(limpio) else limpio


def identificador_py(texto: str, maximo: int = 60) -> str:
    """Minúsculas, sin tildes y con guion bajo; apto para módulos, carpetas y funciones de test."""
    return "_".join(_palabras(texto)).lower()[:maximo].strip("_")


def literal_py(texto: str) -> str:
    """Cadena Python en una sola línea, sin caracteres de control (repr escapa comillas y barras)."""
    return repr(_CONTROL_PY.sub(" ", str(texto)))


def comentario_py(texto: str) -> str:
    """Texto seguro para un comentario '# ...' de una sola línea."""
    return _CONTROL_PY.sub(" ", str(texto)).strip()
