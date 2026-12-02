"""Asistente de automatización: Excel de casos de prueba -> proyecto Playwright + TypeScript."""

import os

import streamlit as st

import pestana_automatizacion
from qa_core.config import AGENTE_POR_DEFECTO, AGENTES, VARIABLE_API_KEY
from qa_core.modelos import claves_faltantes, crear_modelo

st.set_page_config(page_title="Asistente de Automatización", page_icon="🤖", layout="wide")
st.title("🤖 Asistente de Automatización de Pruebas")
st.caption("Convierte el Excel de casos de prueba en un proyecto de automatización listo para instalar")

# Claves: primero variables de entorno; si no existen, .streamlit/secrets.toml (o Secrets en la nube)
for _variable in VARIABLE_API_KEY.values():
    if not os.environ.get(_variable):
        try:
            if _variable in st.secrets:
                os.environ[_variable] = st.secrets[_variable]
        except Exception:  # no hay secrets.toml: se usan solo variables de entorno
            pass


def mostrar_error(e: Exception):
    st.error(f"Error al llamar al modelo: {e}")
    st.info("Verifica que la API key del agente elegido esté configurada y que la cuenta tenga saldo.")


# ---------------------------------------------------------------- Barra lateral: agentes
with st.sidebar:
    st.header("🧠 Agentes")
    _agentes = list(AGENTES)
    agente = st.selectbox("Agente que genera el proyecto", _agentes, index=_agentes.index(AGENTE_POR_DEFECTO),
                          format_func=lambda a: f"{a} · {AGENTES[a][1]}",
                          help="Bajo: rápido y económico. Alto: más capaz, lento y costoso.")
    proveedor, nombre_modelo = AGENTES[agente]
    faltan = claves_faltantes([proveedor])
    if faltan:
        st.warning(f"Falta la clave `{faltan[0]}` para usar este agente.")

llm = None if faltan else crear_modelo(proveedor, nombre_modelo)

estado = st.session_state
estado.setdefault("automatizacion", None)  # último proyecto generado

pestana_automatizacion.mostrar(llm, nombre_modelo, mostrar_error, estado)
