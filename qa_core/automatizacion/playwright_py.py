"""Arma el proyecto Playwright + Python (pytest, Page Object Model) como un diccionario ruta -> contenido."""

import pandas as pd

from .casos import codigo_caso, titulo_sin_codigo
from .comun import (
    CARPETA_BASE_PLANTILLAS,
    RE_ENV,
    OpcionesProyecto,
    archivo_ci,
    leer_plantilla,
    render_pendientes,
    sustituir,
    url_valida,
    valores_comunes,
)
from .esquemas import CasoAutomatizado, PaginaPO, PasoAutomatizado, ProyectoAutomatizado
from .nombres import comentario_py, elemento_py, identificador_py, literal_py, snake

CARPETA_PLANTILLAS = CARPETA_BASE_PLANTILLAS / "playwright_py"

# Versiones fijas de requirements.txt (el proyecto generado se probó con estas versiones)
VERSIONES = {
    "VERSION_PLAYWRIGHT": "1.65.3",
    "VERSION_PYTEST": "9.2.0",
    "VERSION_PYTEST_PLAYWRIGHT": "0.10.0",
    "VERSION_PYTEST_HTML": "4.2.0",
    "VERSION_DOTENV": "1.2.4",
}

# Ruta dentro del proyecto generado -> archivo de plantilla (sin punto inicial para no activar reglas de Git)
ARCHIVOS_ESTATICOS = {
    "requirements.txt": "requirements.txt.tpl",
    "pytest.ini": "pytest.ini.tpl",
    "conftest.py": "conftest.py.tpl",
    ".gitignore": "gitignore.tpl",
    ".env.example": "env.example.tpl",
    "README.md": "README.md.tpl",
    "src/utils/selector.py": "src_utils_selector.py.tpl",
    "src/pages/base_page.py": "src_pages_base_page.py.tpl",
    "tests/test_smoke.py": "tests_test_smoke.py.tpl",
    "scripts/selectores_pendientes.py": "scripts_selectores_pendientes.py.tpl",
}
PAQUETES = ["src/__init__.py", "src/pages/__init__.py", "src/utils/__init__.py"]  # vacíos

VERIFICACIONES = {
    "verificar_visible": "to_be_visible()",
    "verificar_no_visible": "to_be_hidden()",
    "verificar_habilitado": "to_be_enabled()",
    "verificar_deshabilitado": "to_be_disabled()",
}
AYUDA_PENDIENTES = (
    'Reemplaza cada `pendiente("...", "...")` de `src/pages` por el selector original de la aplicación.\n'
    "El ejemplo es solo ilustrativo. Para encontrarlos: `playwright codegen <url>`. Para listar los que faltan: "
    "`python scripts/selectores_pendientes.py`."
)


def _plantilla(nombre: str) -> str:
    return leer_plantilla(CARPETA_PLANTILLAS, nombre)


def modulo_de_pagina(clase: str) -> str:
    """'LoginPage' -> 'login_page' (módulo y variable; nunca 'page', porque la clase tiene más texto)."""
    return snake(clase)


# ------------------------------------------------------------------ Page Objects
def _render_pagina(pagina: PaginaPO) -> str:
    lineas = [
        "from playwright.sync_api import Locator",
        "",
        "from src.pages.base_page import BasePage",
        "from src.utils.selector import pendiente",
        "",
        "",
        f"# {comentario_py(pagina.descripcion)}",
        f"class {pagina.nombre}(BasePage):",
    ]
    for e in pagina.elementos:
        lineas += [
            f"    # {comentario_py(e.descripcion)}",
            "    # TODO(selector): reemplazar pendiente(...) por el selector original de la aplicación.",
            "    @property",
            f"    def {elemento_py(e.nombre)}(self) -> Locator:",
            f"        return self.loc(pendiente({literal_py(e.descripcion)}, {literal_py(e.selector_ejemplo)}))",
            "",
        ]
    if not pagina.elementos:
        lineas.append("    pass")
    if lineas[-1] == "":
        lineas.pop()
    return "\n".join(lineas) + "\n"


# ------------------------------------------------------------------ Tests
def _valor_py(valor: str) -> str:
    """'ENV:USUARIO' -> os.environ.get('USUARIO', ''); cualquier otro valor, un literal de texto."""
    coincide = RE_ENV.match(valor)
    return f"os.environ.get({literal_py(coincide.group(1))}, '')" if coincide else literal_py(valor)


def _instruccion(paso: PasoAutomatizado) -> str:
    sujeto = modulo_de_pagina(paso.pagina)
    objetivo = f"{sujeto}.{elemento_py(paso.elemento)}" if paso.elemento else sujeto
    match paso.accion:
        case "ir_a":
            return f"{sujeto}.ir_a({literal_py(paso.valor)})"
        case "verificar_url":
            return f"{sujeto}.verificar_url_contiene({literal_py(paso.valor)})"
        case "clic":
            return f"{objetivo}.click()"
        case "escribir":
            return f"{objetivo}.fill({_valor_py(paso.valor)})"
        case "seleccionar":
            return f"{objetivo}.select_option({_valor_py(paso.valor)})"
        case "subir_archivo":
            return f"{objetivo}.set_input_files({_valor_py(paso.valor)})"
        case "verificar_texto":
            return f"expect({objetivo}).to_contain_text({_valor_py(paso.valor)})"
        case accion:
            return f"expect({objetivo}).{VERIFICACIONES[accion]}"


def _nombre_test(caso: CasoAutomatizado, fila: pd.Series) -> str:
    """'CP1.1' + 'Login válido' -> 'test_cp1_1_login_valido' (módulo y función del test)."""
    partes = [identificador_py(caso.codigo) or "caso", identificador_py(titulo_sin_codigo(str(fila.get("Título", ""))), 40)]
    return "test_" + "_".join(p for p in partes if p)


def _render_test(caso: CasoAutomatizado, fila: pd.Series) -> str:
    clases = list(dict.fromkeys(p.pagina for p in caso.pasos))
    usa_expect = any(p.accion.startswith("verificar") and p.accion != "verificar_url" for p in caso.pasos)
    usa_env = any(RE_ENV.match(p.valor) for p in caso.pasos)
    titulo = str(fila.get("Título", caso.codigo))
    lineas = [
        *(["import os", ""] if usa_env else []),
        f"from playwright.sync_api import {'Page, expect' if usa_expect else 'Page'}",
        "",
        *[f"from src.pages.{modulo_de_pagina(c)} import {c}" for c in clases],
        "",
        "",
        f"# {comentario_py(titulo)}",
        f"# HU: {comentario_py(fila.get('HU', '')) or '[Dato no especificado]'}",
        f"# Resultado esperado: {comentario_py(fila.get('Resultado Esperado', '')) or '[Dato no especificado]'}",
        f"def {_nombre_test(caso, fila)}(page: Page):",
        *[f"    {modulo_de_pagina(c)} = {c}(page)" for c in clases],
    ]
    for paso in caso.pasos:
        lineas += [
            "",
            f"    # {comentario_py(paso.descripcion)}",
            f"    {_instruccion(paso)}",
        ]
    return "\n".join(lineas) + "\n"


def _ruta_test(caso: CasoAutomatizado, fila: pd.Series) -> str:
    carpeta = identificador_py(str(fila.get("HU", "")), 40) or "general"
    return f"tests/{carpeta}/{_nombre_test(caso, fila)}.py"


# ------------------------------------------------------------------ Proyecto completo
def construir_proyecto(proyecto: ProyectoAutomatizado, casos_df: pd.DataFrame, opciones: OpcionesProyecto) -> dict[str, str]:
    """Devuelve {ruta relativa: contenido} del proyecto listo para empaquetar."""
    valores = {
        **VERSIONES,
        **valores_comunes(proyecto, opciones),
        "BASE_URL": literal_py(url_valida(opciones.base_url)),
    }

    archivos = {ruta: sustituir(_plantilla(plantilla), valores) for ruta, plantilla in ARCHIVOS_ESTATICOS.items()}
    archivos |= {ruta: "" for ruta in PAQUETES}
    archivos |= archivo_ci(CARPETA_PLANTILLAS, opciones.ci, valores)

    for pagina in proyecto.paginas:
        archivos[f"src/pages/{modulo_de_pagina(pagina.nombre)}.py"] = _render_pagina(pagina)

    filas = {codigo_caso(f["Título"]): f for _, f in casos_df.iterrows()}
    for caso in proyecto.casos:
        fila = filas.get(caso.codigo, pd.Series(dtype=object))
        archivos[_ruta_test(caso, fila)] = _render_test(caso, fila)

    archivos["SELECTORES_PENDIENTES.md"] = render_pendientes(
        proyecto, lambda clase: f"src/pages/{modulo_de_pagina(clase)}.py", elemento_py, AYUDA_PENDIENTES)
    return archivos
