"""Lista los selectores que aún están marcados como pendientes en src/pages.

Uso: python scripts/selectores_pendientes.py   (termina con código 1 si falta alguno; útil en CI)
"""

import sys
from pathlib import Path

total = 0
for archivo in sorted(Path("src/pages").glob("*_page.py")):
    if archivo.name == "base_page.py":
        continue
    for numero, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), start=1):
        if "pendiente(" in linea and not linea.lstrip().startswith(("#", "from ")):
            total += 1
            print(f"{archivo.name}:{numero}  {linea.strip()}")

print(f"\n{total} selector(es) pendiente(s)." if total else "No quedan selectores pendientes.")
sys.exit(1 if total else 0)
