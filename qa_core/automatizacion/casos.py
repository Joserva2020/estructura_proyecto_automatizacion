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

# Selecciones rápidas. Todas parten de los casos funcionales (o de los marcados 'Sí' en la columna
# 'Automatizable' del Excel); después se ajusta casilla por casilla.
PRESETS = {
    "Solo críticos": "Importancia Crítica o Alta, positivos y negativos: regresión de lo importante.",
    "Humo (críticos positivos)": "Camino feliz de lo más importante (Crítica o Alta + positivo): suite rápida.",
    "Todos los positivos": "Todos los flujos correctos, sin importar la importancia.",
}
PRESET_POR_DEFECTO = "Humo (críticos positivos)"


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
    """Casos candidatos a automatizar: los marcados en 'Automatizable' o, si no existe, los funcionales."""
    if "Automatizable" in df.columns:
        return df["Automatizable"].astype(str).str.strip().str.lower().isin(AFIRMATIVOS)
    if "Tipo de Prueba" in df.columns:
        return ~df["Tipo de Prueba"].astype(str).str.strip().str.lower().str.startswith("no")
    return pd.Series(True, index=df.index)


def marcar_automatizables(df: pd.DataFrame, preset: str = PRESET_POR_DEFECTO) -> pd.DataFrame:
    """Devuelve una copia con 'Automatizar' (primera columna), 'Enfoque' y 'Crítico'.

    'preset' define qué casos quedan marcados (ver PRESETS), siempre dentro de los candidatos
    (funcionales o marcados en el Excel).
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
        "Solo críticos": base & critico,
        "Humo (críticos positivos)": base & critico & (enfoque == "Positivo"),
        "Todos los positivos": base & (enfoque == "Positivo"),
    }[preset]

    salida["Enfoque"] = enfoque
    salida["Crítico"] = critico.map({True: "Sí", False: "No"})
    salida.insert(0, "Automatizar", marcas.astype(bool))
    return salida
