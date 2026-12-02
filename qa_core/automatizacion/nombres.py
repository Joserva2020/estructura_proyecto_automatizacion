"""Nombres seguros (identificadores TypeScript, carpetas y archivos) a partir de texto libre."""

import re
import unicodedata

# Miembros de BasePage y palabras que un getter generado no debe pisar
RESERVADOS = {"page", "loc", "irA", "verificarUrlContiene", "constructor", "prototype"}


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
