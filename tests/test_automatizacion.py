import io
import json
import zipfile

import pandas as pd
import pytest

from qa_core.automatizacion import generador as gen_auto
from qa_core.automatizacion.casos import PRESETS, clasificar_enfoque, codigo_caso, es_critico, marcar_automatizables
from qa_core.automatizacion.empaquetado import RutaInsegura, a_zip, guardar_en_carpeta, nombre_carpeta
from qa_core.automatizacion.esquemas import (
    CasoAutomatizado,
    ElementoPagina,
    PaginaPO,
    PasoAutomatizado,
    ProyectoAutomatizado,
)
from qa_core.automatizacion.generador import generar_automatizacion
from qa_core.automatizacion.nombres import (
    comentario_ts,
    elemento_py,
    literal_py,
    literal_ts,
    nombre_elemento,
    nombre_pagina,
    slug,
    snake,
)
from qa_core.automatizacion.normalizar import normalizar
from qa_core.automatizacion import playwright_py
from qa_core.automatizacion.playwright_ts import (
    CARPETA_PLANTILLAS,
    VERSIONES,
    OpcionesProyecto,
    construir_proyecto,
    url_valida,
)


def _paso(accion="clic", pagina="LoginPage", elemento="botonEntrar", valor="", descripcion="Paso"):
    return PasoAutomatizado(descripcion=descripcion, accion=accion, pagina=pagina, elemento=elemento, valor=valor)


def _df(n=2, **extra) -> pd.DataFrame:
    return pd.DataFrame([
        {"HU": "HU001 Inicio de sesión", "Título": f"CP1.{i} Login válido {i}", "Tipo de Prueba": "Funcional",
         "Resultado Esperado": "Se muestra el inicio", "Pasos de Prueba": "1. Abrir", **extra}
        for i in range(1, n + 1)
    ])


def _proyecto(codigos=("CP1.1",)) -> ProyectoAutomatizado:
    return ProyectoAutomatizado(
        paginas=[PaginaPO(nombre="LoginPage", descripcion="Inicio de sesión", elementos=[
            ElementoPagina(nombre="campoUsuario", descripcion="Campo usuario", selector_ejemplo="#username"),
            ElementoPagina(nombre="botonEntrar", descripcion="Botón entrar", selector_ejemplo="button[type=submit]"),
        ])],
        casos=[CasoAutomatizado(codigo=c, pasos=[
            _paso("ir_a", elemento="", valor="/login", descripcion="Abrir login"),
            _paso("escribir", elemento="campoUsuario", valor="ENV:USUARIO", descripcion="Usuario"),
            _paso("clic", elemento="botonEntrar"),
            _paso("verificar_url", elemento="", valor="/inicio"),
            _paso("verificar_visible", elemento="botonEntrar"),
        ]) for c in codigos],
    )


# ------------------------------------------------------------------ nombres
def test_nombres_son_identificadores_validos():
    assert nombre_pagina("login") == "LoginPage"
    assert nombre_pagina("Pantalla de Configuración") == "PantallaDeConfiguracionPage"
    assert nombre_pagina("LoginPage") == "LoginPage"
    assert nombre_pagina("") == "AppPage" and nombre_pagina("Page") == "AppPage"
    assert nombre_pagina("1 inicio") == "P1InicioPage"
    assert nombre_elemento("Campo usuario") == "campoUsuario"
    assert nombre_elemento("campoUsuario") == "campoUsuario"
    assert nombre_elemento("page") == "pageEl" and nombre_elemento("") == "elemento"
    assert nombre_elemento("1er botón") == "el1erBoton"


def test_literales_y_comentarios_escapan_lo_peligroso():
    assert literal_ts("O'Brien \\ x") == "'O\\'Brien \\\\ x'"
    assert "\n" not in literal_ts("a\nb") and "\x00" not in literal_ts("a\x00b")
    assert "*/" not in comentario_ts("fin */ del comentario")
    assert slug("HU001 Inicio de sesión") == "hu001-inicio-de-sesion"


# ------------------------------------------------------------------ selección de casos
def test_marcar_automatizables_por_defecto_y_por_columna():
    df = pd.DataFrame({"Título": ["CP1.1 a", "CP1.2 b"], "Tipo de Prueba": ["Funcional", "No funcional"],
                       "Importancia": "Alta"})
    assert list(marcar_automatizables(df)["Automatizar"]) == [True, False]

    df["Automatizable"] = ["No", "Sí"]
    marcado = marcar_automatizables(df, "Todos los positivos")
    assert list(marcado["Automatizar"]) == [False, True]
    assert marcado.columns[0] == "Automatizar" and "Automatizar" not in df.columns
    assert codigo_caso("CP1.1 Login") == "CP1.1"


TITULOS = {
    "CP1.1 Visualización correcta de la pantalla de inicio de sesión": "Positivo",
    "CP1.2 Inicio de sesión exitoso con credenciales válidas": "Positivo",
    "CP1.3 Inicio de sesión fallido por credenciales incorrectas": "Negativo",
    "CP1.4 Validación de campo Nombre de usuario obligatorio vacío": "Negativo",
    "CP1.5 Ocultamiento y enmascaramiento de la contraseña": "Positivo",
    "CP1.6 Acceso denegado a pantallas protegidas sin sesión activa": "Negativo",
    "CP2.3 Añadir transacción exitosamente con datos válidos": "Positivo",
    "CP2.4 Validación de campos obligatorios vacíos al añadir transacción": "Negativo",
}


def test_clasificar_enfoque_positivo_y_negativo():
    for titulo, esperado in TITULOS.items():
        assert clasificar_enfoque(titulo) == esperado, titulo


def _matriz_para_presets() -> pd.DataFrame:
    importancias = ["Media", "Crítica", "Alta", "Alta", "Media", "Alta", "Alta", "Alta"]
    df = pd.DataFrame({"Título": list(TITULOS), "Importancia": importancias, "Tipo de Prueba": "Funcional"})
    df.loc[7, "Tipo de Prueba"] = "No funcional"
    return df


def _marcados(preset: str) -> list[str]:
    marcado = marcar_automatizables(_matriz_para_presets(), preset)
    return [codigo_caso(t) for t in marcado.loc[marcado["Automatizar"], "Título"]]


def test_columnas_enfoque_y_critico():
    marcado = marcar_automatizables(_matriz_para_presets())
    assert list(marcado["Crítico"]) == ["No", "Sí", "Sí", "Sí", "No", "Sí", "Sí", "Sí"]
    assert list(marcado["Enfoque"])[:3] == ["Positivo", "Positivo", "Negativo"]


def test_es_critico_reconoce_critica_y_alta():
    for importancia in ["Crítica", "CRITICA", "Crítico", "Muy alta", "Alta", " alta "]:
        assert es_critico(importancia), importancia
    for importancia in ["Media", "Baja", "", None]:
        assert not es_critico(importancia), importancia


def test_selecciones_rapidas():
    assert list(PRESETS) == ["Solo críticos", "Humo (críticos positivos)", "Todos los positivos"]
    assert _marcados("Solo críticos") == ["CP1.2", "CP1.3", "CP1.4", "CP1.6", "CP2.3"]
    assert _marcados("Humo (críticos positivos)") == ["CP1.2", "CP2.3"]
    assert _marcados("Todos los positivos") == ["CP1.1", "CP1.2", "CP1.5", "CP2.3"]
    with pytest.raises(ValueError):
        marcar_automatizables(_matriz_para_presets(), "Todos los negativos")
    with pytest.raises(ValueError):
        marcar_automatizables(_matriz_para_presets(), "inventado")


# ------------------------------------------------------------------ normalización
def test_normalizar_completa_lo_que_falta_y_avisa():
    crudo = ProyectoAutomatizado(
        paginas=[],
        casos=[
            CasoAutomatizado(codigo="CP1.1", pasos=[
                _paso("escribir", pagina="login", elemento="Campo usuario", valor="ana"),
                _paso("clic", pagina="login", elemento=""),            # sin elemento: se omite
                _paso("escribir", pagina="login", elemento="campoClave", valor=""),  # sin valor: se omite
                _paso("ir_a", pagina="login", elemento="", valor=""),  # ir_a sin ruta: usa "/"
            ]),
            CasoAutomatizado(codigo="CP9.9", pasos=[_paso()]),         # no estaba en la selección
        ],
    )
    proyecto, avisos = normalizar([crudo], ["CP1.1", "CP1.2"])

    assert [p.nombre for p in proyecto.paginas] == ["LoginPage"]
    assert [e.nombre for e in proyecto.paginas[0].elementos] == ["campoUsuario", "campoClave"]
    assert [p.accion for p in proyecto.casos[0].pasos] == ["escribir", "ir_a"]
    assert proyecto.casos[0].pasos[1].valor == "/"
    texto = " ".join(avisos)
    assert "CP9.9" in texto and "Sin generar: CP1.2" in texto and "sin elemento" in texto


def test_normalizar_une_paginas_de_varias_respuestas():
    a = ProyectoAutomatizado(paginas=[PaginaPO(nombre="LoginPage", descripcion="a", elementos=[
        ElementoPagina(nombre="campoUsuario", descripcion="u", selector_ejemplo="#u")])],
        casos=[CasoAutomatizado(codigo="CP1.1", pasos=[_paso(elemento="campoUsuario")])])
    b = ProyectoAutomatizado(paginas=[PaginaPO(nombre="login", descripcion="b", elementos=[
        ElementoPagina(nombre="campoClave", descripcion="c", selector_ejemplo="#c")])],
        casos=[CasoAutomatizado(codigo="CP1.2", pasos=[_paso(elemento="campoClave")])])
    proyecto, avisos = normalizar([a, b], ["CP1.1", "CP1.2"])
    assert len(proyecto.paginas) == 1 and len(proyecto.paginas[0].elementos) == 2
    assert avisos == []


# ------------------------------------------------------------------ generación con el modelo
class LLMFalso:
    def __init__(self, respuestas):
        self.respuestas, self.prompts = list(respuestas), []

    def with_structured_output(self, esquema):
        assert esquema is ProyectoAutomatizado
        return self

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return self.respuestas.pop(0)


def test_generar_automatizacion_en_lotes_reutiliza_paginas(monkeypatch):
    monkeypatch.setattr(gen_auto, "CASOS_POR_LLAMADA", 2)
    df = _df(3)
    llm = LLMFalso([_proyecto(["CP1.1", "CP1.2"]), _proyecto(["CP1.3"])])
    proyecto, avisos = generar_automatizacion(llm, df, "https://app.test")

    assert len(llm.prompts) == 2
    assert "CP1.1" in llm.prompts[0] and "CP1.3" not in llm.prompts[0]
    assert "LoginPage: campoUsuario, botonEntrar" in llm.prompts[1]   # el 2º lote conoce las páginas previas
    assert "https://app.test" in llm.prompts[0]
    assert [c.codigo for c in proyecto.casos] == ["CP1.1", "CP1.2", "CP1.3"] and avisos == []


def test_generar_automatizacion_valida_entrada_y_respuesta():
    with pytest.raises(ValueError, match="No hay casos"):
        generar_automatizacion(LLMFalso([]), _df(0))
    repetidos = pd.concat([_df(1), _df(1)])
    with pytest.raises(ValueError, match="repetidos"):
        generar_automatizacion(LLMFalso([]), repetidos)
    with pytest.raises(ValueError, match="no devolvió resultado"):
        generar_automatizacion(LLMFalso([None]), _df(1))
    vacio = ProyectoAutomatizado(paginas=[], casos=[])
    with pytest.raises(ValueError, match="utilizables"):
        generar_automatizacion(LLMFalso([vacio]), _df(1))


# ------------------------------------------------------------------ proyecto generado
def test_proyecto_tiene_la_estructura_pom_completa():
    archivos = construir_proyecto(_proyecto(), _df(1), OpcionesProyecto(base_url="https://app.test"))
    assert set(archivos) == {
        ".env.example", ".gitignore", "README.md", "SELECTORES_PENDIENTES.md", "package-lock.json",
        "package.json", "playwright.config.ts", "scripts/selectores-pendientes.mjs",
        "src/pages/BasePage.ts", "src/pages/LoginPage.ts", "src/utils/selector.ts",
        "tests/hu001-inicio-de-sesion/CP1.1-login-valido-1.spec.ts", "tests/smoke.spec.ts", "tsconfig.json",
    }
    assert "{{" not in "".join(v for k, v in archivos.items() if k != "package-lock.json")


def test_pagina_y_test_generados():
    archivos = construir_proyecto(_proyecto(), _df(1), OpcionesProyecto())
    pagina = archivos["src/pages/LoginPage.ts"]
    assert "export class LoginPage extends BasePage" in pagina
    assert "this.loc(pendiente('Campo usuario', '#username'))" in pagina

    test = archivos["tests/hu001-inicio-de-sesion/CP1.1-login-valido-1.spec.ts"]
    assert "import { expect, test } from '@playwright/test';" in test
    assert "import { LoginPage } from '../../src/pages/LoginPage';" in test
    assert "const loginPage = new LoginPage(page);" in test
    assert "await loginPage.irA('/login');" in test
    assert "await loginPage.campoUsuario.fill((process.env.USUARIO ?? ''));" in test
    assert "await expect(loginPage.botonEntrar).toBeVisible();" in test
    assert "await loginPage.verificarUrlContiene('/inicio');" in test
    assert "USUARIO=" in archivos[".env.example"]


def test_valores_con_comillas_no_rompen_el_codigo():
    proyecto = _proyecto()
    proyecto.casos[0].pasos[1] = _paso("escribir", elemento="campoUsuario", valor="O'Brien \\ \"x\"")
    df = _df(1)
    df.loc[0, "Título"] = "CP1.1 Texto */ con 'comillas'"
    test = construir_proyecto(proyecto, df, OpcionesProyecto())[
        "tests/hu001-inicio-de-sesion/CP1.1-texto-con-comillas.spec.ts"]
    assert "fill('O\\'Brien \\\\ \"x\"')" in test
    assert "*/ con" not in test.split("*/", 1)[0]      # el comentario no se cierra antes de tiempo


def test_selectores_pendientes_documentados():
    archivos = construir_proyecto(_proyecto(["CP1.1"]), _df(1), OpcionesProyecto())
    md = archivos["SELECTORES_PENDIENTES.md"]
    assert "`src/pages/LoginPage.ts` | `campoUsuario` | Campo usuario | `#username` | CP1.1" in md


def test_opciones_de_ci_y_url():
    base = dict(proyecto=_proyecto(), casos_df=_df(1))
    sin_ci = construir_proyecto(**base, opciones=OpcionesProyecto())
    github = construir_proyecto(**base, opciones=OpcionesProyecto(ci="GitHub Actions"))
    jenkins = construir_proyecto(**base, opciones=OpcionesProyecto(ci="Jenkins"))
    assert ".github/workflows/tests.yml" not in sin_ci and "Jenkinsfile" not in sin_ci
    assert "USUARIO: ${{ secrets.USUARIO }}" in github[".github/workflows/tests.yml"]
    assert "pipeline" in jenkins["Jenkinsfile"]

    assert url_valida("https://app.test/x") == "https://app.test/x"
    assert url_valida("javascript:alert(1)") == url_valida("") == "http://localhost:3000"
    assert url_valida("https://a.test/'; evil") == "http://localhost:3000"
    assert "'https://app.test'" in construir_proyecto(
        **base, opciones=OpcionesProyecto(base_url="https://app.test"))["playwright.config.ts"]


def test_versiones_y_lock_son_consistentes():
    paquete = json.loads(construir_proyecto(_proyecto(), _df(1), OpcionesProyecto())["package.json"])
    dev = paquete["devDependencies"]
    assert dev == {
        "@playwright/test": VERSIONES["VERSION_PLAYWRIGHT"], "@types/node": VERSIONES["VERSION_TYPES_NODE"],
        "dotenv": VERSIONES["VERSION_DOTENV"], "typescript": VERSIONES["VERSION_TYPESCRIPT"],
    }
    lock = json.loads((CARPETA_PLANTILLAS / "package-lock.json.tpl").read_text(encoding="utf-8"))
    for nombre, version in dev.items():
        assert lock["packages"][f"node_modules/{nombre}"]["version"] == version


# ------------------------------------------------------------------ empaquetado
def test_zip_contiene_el_proyecto_en_una_carpeta():
    archivos = {"package.json": "{}", "src/pages/A.ts": "x"}
    with zipfile.ZipFile(io.BytesIO(a_zip(archivos, "Mi Proyecto QA"))) as zf:
        assert zf.namelist() == ["mi-proyecto-qa/package.json", "mi-proyecto-qa/src/pages/A.ts"]
        assert zf.read("mi-proyecto-qa/package.json") == b"{}"
    assert a_zip(archivos, "x") == a_zip(archivos, "x")       # reproducible


@pytest.mark.parametrize("ruta", ["../fuera.txt", "/abs.txt", "a/../../b.txt", "a\\b.txt", ""])
def test_rutas_inseguras_se_rechazan(ruta, tmp_path):
    with pytest.raises(RutaInsegura):
        a_zip({ruta: "x"}, "p")
    with pytest.raises(RutaInsegura):
        guardar_en_carpeta({ruta: "x"}, str(tmp_path), "p")


def test_guardar_en_carpeta_crea_el_proyecto_y_no_pisa_nada(tmp_path):
    destino = guardar_en_carpeta({"a/b.txt": "hola", "c.txt": "x"}, str(tmp_path), "Mi Proyecto")
    assert destino.name == "mi-proyecto"
    assert (destino / "a" / "b.txt").read_text(encoding="utf-8") == "hola"

    with pytest.raises(FileExistsError):
        guardar_en_carpeta({"z.txt": "y"}, str(tmp_path), "Mi Proyecto")
    assert not (destino / "z.txt").exists()
    with pytest.raises(FileNotFoundError):
        guardar_en_carpeta({"z.txt": "y"}, str(tmp_path / "no_existe"), "p")


def test_nombre_de_carpeta_ignora_la_cabecera_sin_datos():
    assert nombre_carpeta("[Dato no especificado]") == "automatizacion-pruebas"
    assert nombre_carpeta("[PYN2026DTI-0023] Cuadraturas") == "pyn2026dti-0023-cuadraturas"


# ------------------------------------------------------------------ proyecto Python (pytest)
RUTA_TEST_PY = "tests/hu001_inicio_de_sesion/test_cp1_1_login_valido_1.py"


def _construir_py(proyecto=None, df=None, **opciones) -> dict[str, str]:
    return playwright_py.construir_proyecto(proyecto or _proyecto(), _df(1) if df is None else df,
                                            OpcionesProyecto(**opciones))


def test_nombres_python_siguen_pep8():
    assert snake("campoUsuario") == "campo_usuario" and snake("LoginPage") == "login_page"
    assert snake("botonOK") == "boton_ok" and snake("campoXMLData") == "campo_xml_data"
    assert elemento_py("campoUsuario") == "campo_usuario"
    assert elemento_py("irA") == "ir_a_el" and elemento_py("class") == "class_el"   # BasePage y palabras clave
    assert literal_py("O'Brien \\ x\nfin") == repr("O'Brien \\ x fin")


def test_proyecto_python_tiene_la_estructura_pom_completa():
    archivos = _construir_py(base_url="https://app.test")
    assert set(archivos) == {
        ".env.example", ".gitignore", "README.md", "SELECTORES_PENDIENTES.md", "conftest.py", "pytest.ini",
        "requirements.txt", "scripts/selectores_pendientes.py", "src/__init__.py", "src/pages/__init__.py",
        "src/pages/base_page.py", "src/pages/login_page.py", "src/utils/__init__.py", "src/utils/selector.py",
        RUTA_TEST_PY, "tests/test_smoke.py",
    }
    assert "{{" not in "".join(archivos.values())
    assert "os.environ.get(\"BASE_URL\") or 'https://app.test'" in archivos["conftest.py"]


def test_pagina_y_test_python_generados():
    archivos = _construir_py()
    pagina = archivos["src/pages/login_page.py"]
    assert "class LoginPage(BasePage):" in pagina
    assert "def campo_usuario(self) -> Locator:" in pagina
    assert "return self.loc(pendiente('Campo usuario', '#username'))" in pagina

    test = archivos[RUTA_TEST_PY]
    assert "import os" in test
    assert "from playwright.sync_api import Page, expect" in test
    assert "from src.pages.login_page import LoginPage" in test
    assert "def test_cp1_1_login_valido_1(page: Page):" in test
    assert "login_page = LoginPage(page)" in test
    assert "login_page.ir_a('/login')" in test
    assert "login_page.campo_usuario.fill(os.environ.get('USUARIO', ''))" in test
    assert "expect(login_page.boton_entrar).to_be_visible()" in test
    assert "login_page.verificar_url_contiene('/inicio')" in test


def test_codigo_python_generado_compila_con_valores_peligrosos():
    barra, comilla, separador = chr(92), chr(34), chr(0x2028)   # \  "  y separador de línea Unicode
    valor = f"O'Brien {barra} {comilla}x{comilla} {separador} fin"
    proyecto = _proyecto()
    proyecto.casos[0].pasos[1] = _paso("escribir", elemento="campoUsuario", valor=valor)
    proyecto.paginas[0].elementos[0].descripcion = "Campo 'usuario'" + chr(10) + "# no es código"
    df = _df(1)
    df.loc[0, "Título"] = f"CP1.1 Texto con 'comillas' y {comilla}dobles{comilla}" + chr(10) + "salto"
    archivos = _construir_py(proyecto, df)
    for ruta, contenido in archivos.items():
        if ruta.endswith(".py"):
            compile(contenido, ruta, "exec")       # SyntaxError si algún valor rompe el código
    test = next(v for k, v in archivos.items() if k.startswith("tests/hu001"))
    assert f"fill({literal_py(valor)})" in test and separador not in test


def test_selectores_pendientes_python_documentados():
    md = _construir_py()["SELECTORES_PENDIENTES.md"]
    assert "`src/pages/login_page.py` | `campo_usuario` | Campo usuario | `#username` | CP1.1" in md
    assert "python scripts/selectores_pendientes.py" in md


def test_ci_python_y_versiones():
    yaml = pytest.importorskip("yaml")
    github = _construir_py(ci="GitHub Actions")[".github/workflows/tests.yml"]
    flujo = yaml.safe_load(github)
    pasos = flujo["jobs"]["e2e"]["steps"]
    assert any(p.get("uses", "").startswith("actions/setup-python") for p in pasos)
    assert {"BASE_URL": "${{ secrets.BASE_URL }}", "USUARIO": "${{ secrets.USUARIO }}"} == next(
        p["env"] for p in pasos if p.get("run") == "pytest")
    assert ".venv/bin/pytest" in _construir_py(ci="Jenkins")["Jenkinsfile"]

    requisitos = _construir_py()["requirements.txt"]
    v = playwright_py.VERSIONES
    for linea in [f"playwright=={v['VERSION_PLAYWRIGHT']}", f"pytest=={v['VERSION_PYTEST']}",
                  f"pytest-playwright=={v['VERSION_PYTEST_PLAYWRIGHT']}", f"pytest-html=={v['VERSION_PYTEST_HTML']}",
                  f"python-dotenv=={v['VERSION_DOTENV']}"]:
        assert linea in requisitos.splitlines()
