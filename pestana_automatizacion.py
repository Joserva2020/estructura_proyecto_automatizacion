"""Pantalla de automatización: Excel aprobado -> proyecto Playwright (TypeScript o Python, Page Object Model)."""

import math
from dataclasses import dataclass
from typing import Callable

import streamlit as st

from qa_core.automatizacion.casos import PRESET_POR_DEFECTO, PRESETS, marcar_automatizables
from qa_core.automatizacion.empaquetado import a_zip, guardar_en_carpeta, nombre_carpeta
from qa_core.automatizacion.generador import CASOS_POR_LLAMADA, generar_automatizacion
from qa_core.automatizacion import playwright_py, playwright_ts
from qa_core.automatizacion.comun import OPCIONES_CI, OpcionesProyecto, contar_selectores_pendientes, url_valida
from qa_core.config import MAX_MB_ARCHIVO
from qa_core.matriz import MatrizError, leer_matriz



@dataclass(frozen=True)
class Framework:
    construir: Callable           # (proyecto, casos, opciones) -> {ruta: contenido}
    selectores: str               # cómo listar y encontrar los selectores pendientes
    instalacion: str              # primeros comandos del README


FRAMEWORKS = {
    "Playwright · TypeScript": Framework(
        playwright_ts.construir_proyecto,
        "`npm run pendientes` los lista y `npm run codegen` ayuda a encontrarlos",
        "`npm ci`, `npx playwright install chromium`",
    ),
    "Playwright · Python": Framework(
        playwright_py.construir_proyecto,
        "`python scripts/selectores_pendientes.py` los lista y `playwright codegen` ayuda a encontrarlos",
        "crear un `venv`, `pip install -r requirements.txt`, `playwright install chromium`",
    ),
}
LENGUAJE_POR_EXTENSION = {"ts": "typescript", "json": "json", "md": "markdown", "yml": "yaml", "mjs": "javascript",
                          "py": "python", "ini": "ini"}
COLUMNAS_SELECCION = ["Automatizar", "Título", "HU", "Tipo de Prueba", "Importancia", "Crítico", "Enfoque"]


def _lenguaje(ruta: str) -> str | None:
    return LENGUAJE_POR_EXTENSION.get(ruta.rsplit(".", 1)[-1])


def mostrar(llm, nombre_modelo: str, mostrar_error, estado):
    st.subheader("Proyecto de automatización de pruebas")
    st.caption("Sube el Excel con los casos **aprobados**. El asistente elige los casos automatizables, "
               "arma la estructura del proyecto con plantillas fijas (Page Object Model, dependencias, "
               "configuración y CI) y el modelo solo completa los Page Objects y los tests.")
    archivo = st.file_uploader("Excel de casos de prueba (.xlsx)", type=["xlsx"], key="excel_automatizacion")
    if archivo is None:
        st.info("Sube el Excel para empezar.")
        return
    if archivo.size > MAX_MB_ARCHIVO * 1024 * 1024:
        st.error(f"'{archivo.name}' supera {MAX_MB_ARCHIVO} MB.")
        return
    try:
        cabecera, casos = leer_matriz(archivo.getvalue())
    except MatrizError as e:
        st.error(str(e))
        return

    st.markdown("**1. Casos a automatizar**")
    preset = st.radio(
        "Selección rápida", list(PRESETS), index=list(PRESETS).index(PRESET_POR_DEFECTO), horizontal=True,
        key=f"preset_{archivo.name}",
        help="\n".join(f"**{nombre}**: {detalle}" for nombre, detalle in PRESETS.items()),
    )
    st.caption("Después ajusta casilla por casilla: puedes marcar o desmarcar cualquier caso, incluidos los "
               "negativos. Cambiar la selección rápida reinicia tus ajustes manuales. "
               "**Crítico** = importancia Crítica o Alta. **Enfoque** es una estimación por el título "
               "(negativo si habla de error, dato inválido, vacío o acceso denegado). "
               "Deja manuales las validaciones visuales o de diseño.")
    marcados = marcar_automatizables(casos, preset)
    columnas = [c for c in COLUMNAS_SELECCION if c in marcados.columns]

    criticos = marcados["Crítico"] == "Sí"
    positivos = marcados["Enfoque"] == "Positivo"
    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Críticos (Crítica o Alta)", int(criticos.sum()))
    r2.metric("Críticos positivos", int((criticos & positivos).sum()))
    r3.metric("Críticos negativos", int((criticos & ~positivos).sum()))
    r4.metric("Positivos / negativos", f"{int(positivos.sum())} / {int((~positivos).sum())}")

    editado = st.data_editor(
        marcados[columnas], key=f"seleccion_{archivo.name}_{archivo.size}_{preset}", hide_index=True,
        width="stretch", disabled=[c for c in columnas if c != "Automatizar"],
        column_config={"Automatizar": st.column_config.CheckboxColumn("Automatizar", default=True)},
    )
    seleccion = casos.loc[editado.index[editado["Automatizar"]]]
    st.caption(f"{len(seleccion)} de {len(casos)} casos seleccionados · "
               f"{math.ceil(len(seleccion) / CASOS_POR_LLAMADA)} llamada(s) al modelo.")

    st.markdown("**2. Proyecto**")
    c1, c2 = st.columns(2)
    etiqueta_framework = c1.selectbox(
        "Framework y lenguaje", list(FRAMEWORKS),
        help="Playwright con TypeScript (Node.js) o con Python (pytest). Cambiarlo después de generar no vuelve a "
             "llamar al modelo: el proyecto se rearma al instante.",
    )
    framework = FRAMEWORKS[etiqueta_framework]
    ci = c2.selectbox("Pipeline de CI", OPCIONES_CI)
    c3, c4 = st.columns(2)
    nombre = c3.text_input("Nombre del proyecto", value=nombre_carpeta(cabecera.get("proyecto", "")),
                           key=f"auto_nombre_{archivo.name}")
    url = c4.text_input("URL base de la aplicación", placeholder="https://mi-aplicacion.test",
                        key=f"auto_url_{archivo.name}")
    if url.strip() and url_valida(url) != url.strip():
        st.warning("La URL debe empezar con http:// o https:// y no llevar espacios; se usará la URL por defecto.")

    if st.button("🤖 Generar proyecto", type="primary", disabled=seleccion.empty or llm is None):
        with st.spinner(f"Generando Page Objects y tests con {nombre_modelo}..."):
            try:
                proyecto, avisos = generar_automatizacion(llm, seleccion, url_valida(url) if url.strip() else "")
                # Se guarda la respuesta del modelo: los archivos se arman abajo con el framework y opciones actuales
                estado.automatizacion = {
                    "archivo": archivo.name, "proyecto": proyecto, "seleccion": seleccion, "avisos": avisos,
                }
            except Exception as e:
                mostrar_error(e)

    resultado = estado.get("automatizacion")
    if not resultado or resultado["archivo"] != archivo.name:
        return

    proyecto = resultado["proyecto"]
    archivos = framework.construir(proyecto, resultado["seleccion"], OpcionesProyecto(nombre=nombre, base_url=url, ci=ci))

    st.divider()
    st.markdown("**3. Revisar y descargar**")
    m1, m2, m3 = st.columns(3)
    m1.metric("Casos automatizados", len(proyecto.casos))
    m2.metric("Page Objects", len(proyecto.paginas))
    m3.metric("Selectores por completar", contar_selectores_pendientes(proyecto))
    for aviso in resultado["avisos"]:
        st.warning(aviso)
    st.info("Los selectores quedan como `pendiente('descripción', 'ejemplo')`: el asistente no conoce el HTML de "
            f"tu aplicación. Reemplázalos por los selectores originales ({framework.selectores}). Mientras sigan "
            "pendientes, el test falla con un mensaje claro.")
    with st.expander(f"📁 Estructura del proyecto ({len(archivos)} archivos)"):
        st.code("\n".join(sorted(archivos)), language=None)
    elegido = st.selectbox("Ver código generado", sorted(archivos), key=f"auto_ver_archivo_{etiqueta_framework}")
    st.code(archivos[elegido], language=_lenguaje(elegido))

    st.download_button(
        "📥 Descargar proyecto (.zip)", data=a_zip(archivos, nombre),
        file_name=f"{nombre_carpeta(nombre)}.zip", mime="application/zip", type="primary",
    )
    st.caption(f"Descomprímelo, entra a la carpeta y sigue el README: {framework.instalacion}, "
               "copiar `.env.example` a `.env` y completar los selectores.")

    with st.expander("💾 Guardar directamente en una carpeta de este equipo"):
        st.caption("Solo funciona si la app corre en tu PC. En Streamlit Cloud la carpeta sería la del servidor: "
                   "usa el ZIP. Se crea una carpeta nueva dentro de la ruta indicada y nunca se sobrescribe nada.")
        destino = st.text_input("Ruta de la carpeta destino", placeholder=r"C:\Users\tu-usuario\Proyectos")
        if st.button("Crear proyecto en esa carpeta", disabled=not destino.strip()):
            try:
                creada = guardar_en_carpeta(archivos, destino.strip(), nombre)
                st.success(f"Proyecto creado en: {creada}")
            except (OSError, ValueError) as e:
                st.error(str(e))
