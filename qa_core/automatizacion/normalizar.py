"""Une y limpia lo que devolvió el modelo para que el proyecto generado sea siempre consistente."""

from .esquemas import (
    ACCIONES_CON_ELEMENTO,
    ACCIONES_CON_VALOR,
    CasoAutomatizado,
    ElementoPagina,
    PaginaPO,
    PasoAutomatizado,
    ProyectoAutomatizado,
)
from .nombres import nombre_elemento, nombre_pagina

SELECTOR_GENERICO = "[data-testid='...']"


def normalizar(
    resultados: list[ProyectoAutomatizado], codigos_validos: list[str]
) -> tuple[ProyectoAutomatizado, list[str]]:
    """Devuelve el proyecto unificado y una lista de avisos para el revisor.

    - Une las páginas de varias respuestas (mismo nombre = misma página).
    - Crea las páginas y elementos que un paso use y el modelo no haya declarado.
    - Descarta casos desconocidos o repetidos, y pasos sin elemento o sin valor obligatorio.
    - Avisa de los casos de la selección que no quedaron generados.
    """
    avisos: list[str] = []
    paginas: dict[str, PaginaPO] = {}

    def pagina(nombre: str, descripcion: str = "") -> PaginaPO:
        limpio = nombre_pagina(nombre)
        if limpio not in paginas:
            paginas[limpio] = PaginaPO(nombre=limpio, descripcion=descripcion or limpio, elementos=[])
        return paginas[limpio]

    def elemento(pag: PaginaPO, nombre: str, descripcion: str, ejemplo: str) -> str:
        limpio = nombre_elemento(nombre)
        if not any(e.nombre == limpio for e in pag.elementos):
            pag.elementos.append(ElementoPagina(
                nombre=limpio, descripcion=descripcion.strip() or limpio,
                selector_ejemplo=ejemplo.strip() or SELECTOR_GENERICO,
            ))
        return limpio

    for resultado in resultados:
        for p in resultado.paginas:
            pag = pagina(p.nombre, p.descripcion)
            for e in p.elementos:
                elemento(pag, e.nombre, e.descripcion, e.selector_ejemplo)

    validos = set(codigos_validos)
    casos: dict[str, CasoAutomatizado] = {}
    for resultado in resultados:
        for caso in resultado.casos:
            codigo = caso.codigo.strip()
            if codigo not in validos:
                avisos.append(f"El modelo devolvió el caso '{codigo}', que no estaba en la selección: se ignoró.")
                continue
            if codigo in casos:
                avisos.append(f"El caso {codigo} vino repetido: se conservó la primera versión.")
                continue

            pasos: list[PasoAutomatizado] = []
            for paso in caso.pasos:
                pag = pagina(paso.pagina or next(iter(paginas), "AppPage"))
                nombre_el = ""
                if paso.accion in ACCIONES_CON_ELEMENTO:
                    if not paso.elemento.strip():
                        avisos.append(f"{codigo}: se omitió un paso '{paso.accion}' sin elemento "
                                      f"({paso.descripcion.strip() or 'sin descripción'}).")
                        continue
                    nombre_el = elemento(pag, paso.elemento, paso.descripcion, SELECTOR_GENERICO)
                valor = paso.valor.strip()
                if paso.accion in ACCIONES_CON_VALOR and not valor:
                    if paso.accion == "ir_a":
                        valor = "/"
                    else:
                        avisos.append(f"{codigo}: se omitió un paso '{paso.accion}' sin valor "
                                      f"({paso.descripcion.strip() or 'sin descripción'}).")
                        continue
                pasos.append(PasoAutomatizado(
                    descripcion=paso.descripcion.strip() or paso.accion, accion=paso.accion,
                    pagina=pag.nombre, elemento=nombre_el, valor=valor,
                ))
            if not pasos:
                avisos.append(f"{codigo}: el modelo no devolvió pasos utilizables.")
                continue
            casos[codigo] = CasoAutomatizado(codigo=codigo, pasos=pasos)

    faltan = [c for c in codigos_validos if c not in casos]
    if faltan:
        avisos.append(f"Sin generar: {', '.join(faltan)}. Vuelve a generar o automatízalos a mano.")

    return ProyectoAutomatizado(paginas=list(paginas.values()), casos=list(casos.values())), avisos
