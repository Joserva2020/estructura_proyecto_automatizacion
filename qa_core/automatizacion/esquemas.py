"""Estructura que el modelo debe devolver para generar el proyecto de automatización.

El modelo NO escribe código TypeScript: describe páginas, elementos y pasos con un vocabulario cerrado
de acciones, y las plantillas lo convierten en código. Así la estructura del proyecto es siempre la misma.
"""

from typing import Literal

from pydantic import BaseModel, Field

Accion = Literal[
    "ir_a",
    "clic",
    "escribir",
    "seleccionar",
    "subir_archivo",
    "verificar_visible",
    "verificar_no_visible",
    "verificar_texto",
    "verificar_habilitado",
    "verificar_deshabilitado",
    "verificar_url",
]

# Acciones que operan sobre un elemento de la página (el resto usa solo la página)
ACCIONES_CON_ELEMENTO = {
    "clic", "escribir", "seleccionar", "subir_archivo", "verificar_visible", "verificar_no_visible",
    "verificar_texto", "verificar_habilitado", "verificar_deshabilitado",
}
# Acciones cuyo 'valor' es obligatorio
ACCIONES_CON_VALOR = {"ir_a", "escribir", "seleccionar", "subir_archivo", "verificar_texto", "verificar_url"}


class ElementoPagina(BaseModel):
    nombre: str = Field(description="Nombre camelCase del elemento (ej. campoUsuario, botonEntrar)")
    descripcion: str = Field(description="Qué es, en lenguaje de negocio (ej. 'Campo usuario')")
    selector_ejemplo: str = Field(
        description="Ejemplo ILUSTRATIVO de selector CSS. No sabes el HTML real: no inventes ids concretos "
        "de la aplicación; usa algo genérico como '#username' o 'button[type=submit]'"
    )


class PaginaPO(BaseModel):
    nombre: str = Field(description="Nombre PascalCase que termina en 'Page' (ej. LoginPage)")
    descripcion: str = Field(description="Pantalla o módulo que representa")
    elementos: list[ElementoPagina]


class PasoAutomatizado(BaseModel):
    descripcion: str = Field(description="Qué se hace o verifica, en una frase corta en español")
    accion: Accion
    pagina: str = Field(description="Nombre de la página (PascalCase, termina en 'Page') donde ocurre el paso")
    elemento: str = Field(
        description="Nombre camelCase del elemento de esa página. Cadena vacía en 'ir_a' y 'verificar_url'"
    )
    valor: str = Field(
        description="Ruta para ir_a, texto para escribir/seleccionar/verificar_texto, ruta del archivo para "
        "subir_archivo, fragmento de URL para verificar_url. Para credenciales o secretos usa 'ENV:NOMBRE' "
        "(ej. 'ENV:USUARIO'). Cadena vacía si no aplica"
    )


class CasoAutomatizado(BaseModel):
    codigo: str = Field(description="Código del caso tal como viene en la entrada (ej. CP1.1)")
    pasos: list[PasoAutomatizado]


class ProyectoAutomatizado(BaseModel):
    paginas: list[PaginaPO]
    casos: list[CasoAutomatizado]
