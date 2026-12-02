"""Entrega del proyecto generado: ZIP en memoria o escritura en una carpeta del equipo."""

import io
import re
import zipfile
from pathlib import Path, PurePosixPath

from .nombres import slug

FECHA_FIJA = (2026, 1, 1, 0, 0, 0)  # ZIP reproducible: misma entrada, mismos bytes


class RutaInsegura(ValueError):
    """Una ruta del proyecto intenta salir de la carpeta destino."""


def _ruta_segura(ruta: str) -> PurePosixPath:
    p = PurePosixPath(ruta)
    if p.is_absolute() or ".." in p.parts or "\\" in ruta or not p.parts:
        raise RutaInsegura(f"Ruta no permitida en el proyecto generado: {ruta!r}")
    return p


_SIN_DATO = re.compile(r"\[\s*dato no especificado\s*\]", re.IGNORECASE)


def nombre_carpeta(nombre: str) -> str:
    """Carpeta del proyecto; la marca '[Dato no especificado]' de una cabecera vacía no cuenta como nombre."""
    return slug(_SIN_DATO.sub("", nombre or ""), maximo=60) or "automatizacion-pruebas"


def a_zip(archivos: dict[str, str], carpeta_raiz: str) -> bytes:
    """ZIP con todo el proyecto dentro de una carpeta raíz."""
    raiz = nombre_carpeta(carpeta_raiz)
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zf:
        for ruta in sorted(archivos):
            info = zipfile.ZipInfo(str(PurePosixPath(raiz) / _ruta_segura(ruta)), FECHA_FIJA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, archivos[ruta].encode("utf-8"))
    return salida.getvalue()


def guardar_en_carpeta(archivos: dict[str, str], destino: str, nombre: str) -> Path:
    """Crea <destino>/<nombre> con el proyecto. No pisa nada: la carpeta no debe existir o debe estar vacía."""
    base = Path(destino).expanduser()
    if not base.is_dir():
        raise FileNotFoundError(f"La carpeta '{destino}' no existe en este equipo.")
    raiz = (base / nombre_carpeta(nombre)).resolve()
    if raiz.exists() and (not raiz.is_dir() or any(raiz.iterdir())):
        raise FileExistsError(f"'{raiz}' ya existe y no está vacía. Elige otro nombre o carpeta.")

    for ruta, contenido in archivos.items():
        objetivo = (raiz / _ruta_segura(ruta)).resolve()
        if raiz not in objetivo.parents:
            raise RutaInsegura(f"Ruta no permitida en el proyecto generado: {ruta!r}")
        objetivo.parent.mkdir(parents=True, exist_ok=True)
        objetivo.write_text(contenido, encoding="utf-8", newline="\n")
    return raiz
