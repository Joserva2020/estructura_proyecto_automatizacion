"""Selección de los casos que se van a automatizar."""

import unicodedata

import pandas as pd

AFIRMATIVOS = {"si", "sí", "s", "yes", "y", "true", "x", "1"}

# Palabras del título que indican un caso negativo (error, rechazo, dato inválido, acceso denegado...)
PALABRAS_NEGATIVAS = (
    "fallid", "incorrect", "invalid", "vacio", "obligatori", "denegad", "rechaz", "error", "sin sesion",
    "no permit", "no autoriz", "no valid", "bloquead", "excede", "inexistent", "expirad", "duplicad",
    "sin permiso", "no se puede", "no puede",
)

# Importancias que cuentan como caso crítico (en minúsculas y sin tildes)
IMPORTANCIAS_CRITICAS = {"critica", "critico", "muy alta", "alta"}

PRESETS = {
    "Propuesta (funcionales)": "Todos los casos funcionales (o los marcados 'Sí' en el Excel).",
    "Solo críticos": "Los de importancia Crítica o Alta.",
    "Humo (críticos positivos)": "Camino feliz de lo más importante: Crítica o Alta + positivo.",
    "Todos los positivos": "Flujos correctos, sin importar la importancia.",
    "Todos los negativos": "Validaciones, errores y accesos denegados.",
    "Todos": "Todos los casos, incluidos los no funcionales.",
    "Ninguno": "Empezar en blanco y marcar a mano.",
}


def codigo_caso(titulo: str) -> str:
    """'CP1.1 Login válido' -> 'CP1.1'."""
    partes = str(titulo).split()
    return partes[0] if partes else ""


def titulo_sin_codigo(titulo: str) -> str:
    partes = str(titulo).split(maxsplit=1)
    return partes[1] if len(partes) > 1 else str(titulo)


def _sin_tildes(texto) -> str:
    return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()


def clasificar_enfoque(titulo: str) -> str:
    """'Negativo' si el título describe un error, rechazo o dato inválido; si no, 'Positivo'.

    Es una estimación por palabras clave sobre el título: sirve para orientar la selección, no es un dato
    del Excel.
    """
    texto = _sin_tildes(titulo)
    return "Negativo" if any(p in texto for p in PALABRAS_NEGATIVAS) else "Positivo"


def es_critico(importancia) -> bool:
    """'Crítica', 'Muy alta' o 'Alta' (sin importar tildes ni mayúsculas)."""
    return _sin_tildes(importancia).strip() in IMPORTANCIAS_CRITICAS


def _propuesta(df: pd.DataFrame) -> pd.Series:
    """Casos que se automatizan por defecto: los marcados en 'Automatizable' o, si no existe, los funcionales."""
    if "Automatizable" in df.columns:
        return df["Automatizable"].astype(str).str.strip().str.lower().isin(AFIRMATIVOS)
    if "Tipo de Prueba" in df.columns:
        return ~df["Tipo de Prueba"].astype(str).str.strip().str.lower().str.startswith("no")
    return pd.Series(True, index=df.index)


def marcar_automatizables(df: pd.DataFrame, preset: str = "Propuesta (funcionales)") -> pd.DataFrame:
    """Devuelve una copia con 'Automatizar' (primera columna), 'Enfoque' y 'Crítico'.

    'preset' define qué casos quedan marcados (ver PRESETS); los demás criterios parten de la propuesta
    (funcionales o marcados en el Excel), salvo 'Todos' y 'Ninguno'.
    """
    if preset not in PRESETS:
        raise ValueError(f"Selección rápida desconocida: {preset}")
    salida = df.copy()
    titulos = salida["Título"] if "Título" in salida.columns else pd.Series("", index=salida.index)
    importancia = salida["Importancia"] if "Importancia" in salida.columns else pd.Series("", index=salida.index)
    enfoque = titulos.map(clasificar_enfoque)
    critico = importancia.map(es_critico)
    base = _propuesta(salida)

    marcas = {
        "Propuesta (funcionales)": base,
        "Solo críticos": base & critico,
        "Humo (críticos positivos)": base & critico & (enfoque == "Positivo"),
        "Todos los positivos": base & (enfoque == "Positivo"),
        "Todos los negativos": base & (enfoque == "Negativo"),
        "Todos": pd.Series(True, index=salida.index),
        "Ninguno": pd.Series(False, index=salida.index),
    }[preset]

    salida["Enfoque"] = enfoque
    salida["Crítico"] = critico.map({True: "Sí", False: "No"})
    salida.insert(0, "Automatizar", marcas.astype(bool))
    return salida
