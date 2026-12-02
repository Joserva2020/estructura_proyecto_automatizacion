"""Creacion de los modelos de chat de cada proveedor."""

import os
import warnings

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from .config import ESFUERZO_RAZONAMIENTO_OPENAI, TEMPERATURA, VARIABLE_API_KEY

# Advertencia interna e inofensiva de langchain-openai al usar salida estructurada
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")


def _es_razonamiento_openai(proveedor: str, modelo: str) -> bool:
    """Los GPT-5 (salvo los '-chat') no aceptan temperatura: LangChain la quita sin avisar."""
    return proveedor == "OpenAI" and modelo.startswith("gpt-5") and "chat" not in modelo


def crear_modelo(proveedor: str, modelo: str):
    """Devuelve el modelo de chat segun el proveedor elegido (temperatura 0 si la admite)."""
    if proveedor == "Google":
        return ChatGoogleGenerativeAI(model=modelo, temperature=TEMPERATURA, max_retries=1)
    if proveedor == "OpenAI":
        extra = {"reasoning_effort": ESFUERZO_RAZONAMIENTO_OPENAI} if _es_razonamiento_openai(proveedor, modelo) else {}
        return ChatOpenAI(model=modelo, temperature=TEMPERATURA, max_retries=1, **extra)
    raise ValueError(f"Proveedor no soportado: {proveedor}")


def claves_faltantes(proveedores) -> list[str]:
    """Variables de API key que faltan para los proveedores indicados."""
    return [v for v in dict.fromkeys(VARIABLE_API_KEY[p] for p in proveedores) if not os.environ.get(v)]
