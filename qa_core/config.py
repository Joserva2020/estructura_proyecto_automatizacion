"""Configuracion central: agentes (modelos) de la barra lateral y limites."""

# Agentes que se eligen en la barra lateral para generar el proyecto: nombre visible -> (proveedor, modelo).
# Se usan versiones fijas, nunca alias móviles como "latest", para saber siempre qué modelo generó el código.
# Para sumar un proveedor nuevo (ej. Anthropic) se agrega aquí, en VARIABLE_API_KEY y en qa_core/modelos.py.
AGENTES = {
    "OpenAI · Bajo": ("OpenAI", "gpt-4o-mini"),
    "OpenAI · Medio": ("OpenAI", "gpt-5.4-mini"),
    "OpenAI · Alto": ("OpenAI", "gpt-5.5"),
    "Google · Bajo": ("Google", "gemini-3.5-flash-lite"),
    "Google · Medio": ("Google", "gemini-3.8-flash"),
    "Google · Alto": ("Google", "gemini-3.1-pro-preview"),
}
AGENTE_POR_DEFECTO = "OpenAI · Medio"

VARIABLE_API_KEY = {
    "OpenAI": "OPENAI_API_KEY",
    "Google": "GOOGLE_API_KEY",
}

TEMPERATURA = 0.0
# Esfuerzo de razonamiento de los GPT-5 (no admiten temperatura); los tokens de razonamiento se cobran como salida
ESFUERZO_RAZONAMIENTO_OPENAI = "low"

MAX_MB_ARCHIVO = 10
