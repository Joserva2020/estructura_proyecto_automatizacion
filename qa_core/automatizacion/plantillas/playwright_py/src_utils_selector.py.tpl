"""Selectores pendientes.

Los Page Objects se generan con pendiente("descripción", "ejemplo") en lugar de un selector real, porque el
asistente no conoce el HTML de tu aplicación. Mientras un selector siga pendiente, el test que lo use falla con
un mensaje claro. Reemplázalo por el selector original, por ejemplo:

    antes:   return self.loc(pendiente("Campo usuario", "#username"))
    después: return self.loc("#user-name")

Ejecuta `python scripts/selectores_pendientes.py` para listar los que faltan. `playwright codegen` ayuda a
encontrarlos.
"""

import json

PREFIJO = "__SELECTOR_PENDIENTE__"


def pendiente(descripcion: str, ejemplo: str) -> str:
    return PREFIJO + json.dumps({"descripcion": descripcion, "ejemplo": ejemplo}, ensure_ascii=False)


def es_pendiente(selector: str) -> bool:
    return selector.startswith(PREFIJO)


def error_selector_pendiente(selector: str) -> RuntimeError:
    datos = json.loads(selector[len(PREFIJO):])
    return RuntimeError(
        f'Falta el selector original de "{datos["descripcion"]}". Reemplaza pendiente(...) en src/pages por el '
        f'selector real de la aplicación (ejemplo: {datos["ejemplo"]}). Lista los pendientes con: '
        "python scripts/selectores_pendientes.py"
    )
