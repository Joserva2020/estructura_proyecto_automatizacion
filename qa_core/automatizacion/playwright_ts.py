"""Arma el proyecto Playwright + TypeScript (Page Object Model) como un diccionario ruta -> contenido."""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .casos import codigo_caso, titulo_sin_codigo
from .esquemas import CasoAutomatizado, PaginaPO, PasoAutomatizado, ProyectoAutomatizado
from .nombres import comentario_ts, literal_ts, slug, variable_de_pagina

CARPETA_PLANTILLAS = Path(__file__).parent / "plantillas" / "playwright_ts"

# Versiones fijas: el package-lock.json de la plantilla corresponde a estas versiones exactas.
VERSIONES = {
    "VERSION_PLAYWRIGHT": "1.65.0",
    "VERSION_TYPES_NODE": "24.19.2",
    "VERSION_DOTENV": "18.0.10",
    "VERSION_TYPESCRIPT": "7.0.2",
}

# Ruta dentro del proyecto generado -> archivo de plantilla (sin punto inicial para no activar reglas de Git)
ARCHIVOS_ESTATICOS = {
    "package.json": "package.json.tpl",
    "tsconfig.json": "tsconfig.json.tpl",
    "playwright.config.ts": "playwright.config.ts.tpl",
    ".gitignore": "gitignore.tpl",
    ".env.example": "env.example.tpl",
    "README.md": "README.md.tpl",
    "src/utils/selector.ts": "src_utils_selector.ts.tpl",
    "src/pages/BasePage.ts": "src_pages_BasePage.ts.tpl",
    "tests/smoke.spec.ts": "tests_smoke.spec.ts.tpl",
    "scripts/selectores-pendientes.mjs": "scripts_selectores-pendientes.mjs.tpl",
}
ARCHIVO_LOCK = ("package-lock.json", "package-lock.json.tpl")  # se copia tal cual, sin sustituciones

OPCIONES_CI = ["Ninguno", "GitHub Actions", "Jenkins"]
URL_POR_DEFECTO = "http://localhost:3000"
RE_ENV = re.compile(r"^ENV:([A-Z][A-Z0-9_]*)$")
VERIFICACIONES = {
    "verificar_visible": "toBeVisible()",
    "verificar_no_visible": "toBeHidden()",
    "verificar_habilitado": "toBeEnabled()",
    "verificar_deshabilitado": "toBeDisabled()",
}


@dataclass
class OpcionesProyecto:
    nombre: str = "automatizacion-pruebas"
    base_url: str = ""
    ci: str = "Ninguno"  # uno de OPCIONES_CI


def url_valida(url: str) -> str:
    """Devuelve la URL si empieza con http(s) y no tiene espacios; si no, la URL por defecto."""
    url = (url or "").strip()
    return url if re.fullmatch(r"https?://[^\s'\"\\<>]+", url) else URL_POR_DEFECTO


def _plantilla(nombre: str) -> str:
    return (CARPETA_PLANTILLAS / nombre).read_text(encoding="utf-8")


def _sustituir(texto: str, valores: dict[str, str]) -> str:
    for clave, valor in valores.items():
        texto = texto.replace("{{" + clave + "}}", valor)
    return texto


# ------------------------------------------------------------------ Page Objects
def _render_pagina(pagina: PaginaPO) -> str:
    lineas = [
        "import type { Locator } from '@playwright/test';",
        "import { BasePage } from './BasePage';",
        "import { pendiente } from '../utils/selector';",
        "",
        f"/** {comentario_ts(pagina.descripcion)} */",
        f"export class {pagina.nombre} extends BasePage {{",
    ]
    for e in pagina.elementos:
        lineas += [
            f"  /** {comentario_ts(e.descripcion)} */",
            "  // TODO(selector): reemplazar pendiente(...) por el selector original de la aplicación.",
            f"  get {e.nombre}(): Locator {{",
            f"    return this.loc(pendiente({literal_ts(e.descripcion)}, {literal_ts(e.selector_ejemplo)}));",
            "  }",
            "",
        ]
    if lineas[-1] == "":
        lineas.pop()
    lineas.append("}")
    return "\n".join(lineas) + "\n"


# ------------------------------------------------------------------ Tests
def _valor_ts(valor: str) -> str:
    """'ENV:USUARIO' -> process.env.USUARIO; cualquier otro valor, un literal de texto."""
    coincide = RE_ENV.match(valor)
    return f"(process.env.{coincide.group(1)} ?? '')" if coincide else literal_ts(valor)


def _instruccion(paso: PasoAutomatizado) -> str:
    sujeto = variable_de_pagina(paso.pagina)
    objetivo = f"{sujeto}.{paso.elemento}"
    match paso.accion:
        case "ir_a":
            return f"await {sujeto}.irA({literal_ts(paso.valor)});"
        case "verificar_url":
            return f"await {sujeto}.verificarUrlContiene({literal_ts(paso.valor)});"
        case "clic":
            return f"await {objetivo}.click();"
        case "escribir":
            return f"await {objetivo}.fill({_valor_ts(paso.valor)});"
        case "seleccionar":
            return f"await {objetivo}.selectOption({_valor_ts(paso.valor)});"
        case "subir_archivo":
            return f"await {objetivo}.setInputFiles({_valor_ts(paso.valor)});"
        case "verificar_texto":
            return f"await expect({objetivo}).toContainText({_valor_ts(paso.valor)});"
        case accion:
            return f"await expect({objetivo}).{VERIFICACIONES[accion]};"


def _render_test(caso: CasoAutomatizado, fila: pd.Series) -> str:
    clases = list(dict.fromkeys(p.pagina for p in caso.pasos))
    usa_expect = any(p.accion.startswith("verificar") and p.accion != "verificar_url" for p in caso.pasos)
    titulo = str(fila.get("Título", caso.codigo))
    lineas = [
        f"import {{ {'expect, ' if usa_expect else ''}test }} from '@playwright/test';",
        *[f"import {{ {c} }} from '../../src/pages/{c}';" for c in clases],
        "",
        "/**",
        f" * {comentario_ts(titulo)}",
        f" * HU: {comentario_ts(fila.get('HU', '')) or '[Dato no especificado]'}",
        f" * Resultado esperado: {comentario_ts(fila.get('Resultado Esperado', '')) or '[Dato no especificado]'}",
        " */",
        f"test({literal_ts(titulo)}, async ({{ page }}) => {{",
        *[f"  const {variable_de_pagina(c)} = new {c}(page);" for c in clases],
    ]
    for paso in caso.pasos:
        lineas += [
            "",
            f"  await test.step({literal_ts(paso.descripcion)}, async () => {{",
            f"    {_instruccion(paso)}",
            "  });",
        ]
    lineas.append("});")
    return "\n".join(lineas) + "\n"


def _ruta_test(caso: CasoAutomatizado, fila: pd.Series) -> str:
    carpeta = slug(str(fila.get("HU", ""))) or "general"
    nombre = re.sub(r"[^A-Za-z0-9._-]", "", caso.codigo) or "caso"
    resto = slug(titulo_sin_codigo(str(fila.get("Título", ""))))
    return f"tests/{carpeta}/{nombre}{'-' + resto if resto else ''}.spec.ts"


# ------------------------------------------------------------------ Documentos de apoyo
def _variables_env(proyecto: ProyectoAutomatizado) -> list[str]:
    nombres = []
    for caso in proyecto.casos:
        for paso in caso.pasos:
            coincide = RE_ENV.match(paso.valor)
            if coincide and coincide.group(1) not in nombres:
                nombres.append(coincide.group(1))
    return nombres


def _render_pendientes(proyecto: ProyectoAutomatizado) -> str:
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
            celdas = [f"`src/pages/{pagina.nombre}.ts`", f"`{e.nombre}`", e.descripcion, f"`{e.selector_ejemplo}`", casos]
            filas.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in celdas) + " |")
    cuerpo = "\n".join(filas) if filas else "| (ninguno) | | | | |"
    return (
        "# Selectores pendientes\n\n"
        "Reemplaza cada `pendiente('...', '...')` de `src/pages` por el selector original de la aplicación.\n"
        "El ejemplo es solo ilustrativo. Para encontrarlos: `npm run codegen`. Para listar los que faltan: "
        "`npm run pendientes`.\n\n"
        "| Archivo | Elemento | Descripción | Ejemplo | Casos |\n"
        "|---|---|---|---|---|\n"
        f"{cuerpo}\n"
    )


# ------------------------------------------------------------------ Proyecto completo
def construir_proyecto(proyecto: ProyectoAutomatizado, casos_df: pd.DataFrame, opciones: OpcionesProyecto) -> dict[str, str]:
    """Devuelve {ruta relativa: contenido} del proyecto listo para empaquetar."""
    base_url = url_valida(opciones.base_url)
    variables = _variables_env(proyecto)
    valores = {
        **VERSIONES,
        "BASE_URL": literal_ts(base_url),
        "BASE_URL_ENV": base_url,
        "NOMBRE_PROYECTO": opciones.nombre.strip() or "Automatización de pruebas",
        "VARIABLES_ENV": "\n".join(f"{v}=" for v in variables),
        "VARIABLES_CI": "\n".join(f"          {v}: ${{{{ secrets.{v} }}}}" for v in variables),
    }

    archivos = {ruta: _sustituir(_plantilla(plantilla), valores) for ruta, plantilla in ARCHIVOS_ESTATICOS.items()}
    ruta_lock, plantilla_lock = ARCHIVO_LOCK
    archivos[ruta_lock] = _plantilla(plantilla_lock)

    if opciones.ci == "GitHub Actions":
        archivos[".github/workflows/tests.yml"] = _sustituir(_plantilla("github-workflow.yml.tpl"), valores)
    elif opciones.ci == "Jenkins":
        archivos["Jenkinsfile"] = _sustituir(_plantilla("Jenkinsfile.tpl"), valores)

    for pagina in proyecto.paginas:
        archivos[f"src/pages/{pagina.nombre}.ts"] = _render_pagina(pagina)

    filas = {codigo_caso(f["Título"]): f for _, f in casos_df.iterrows()}
    for caso in proyecto.casos:
        fila = filas.get(caso.codigo, pd.Series(dtype=object))
        archivos[_ruta_test(caso, fila)] = _render_test(caso, fila)

    archivos["SELECTORES_PENDIENTES.md"] = _render_pendientes(proyecto)
    return archivos


def contar_selectores_pendientes(proyecto: ProyectoAutomatizado) -> int:
    return sum(len(p.elementos) for p in proyecto.paginas)
