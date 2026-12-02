# {{NOMBRE_PROYECTO}}

Proyecto de automatización E2E con **Playwright + Python (pytest)** y patrón **Page Object Model**, generado a
partir de los casos de prueba aprobados. Cada test lleva el código del caso (por ejemplo `CP1.1`) para
mantener la trazabilidad con la matriz de casos.

> El código es un **borrador** generado con IA: revísalo y complétalo antes de usarlo en un pipeline.

## Requisitos

- Python 3.10 o superior (`python --version`)

## Instalación

```bash
python -m venv venv
# Windows:      venv\Scripts\activate
# Linux / Mac:  source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env     # en Windows: copy .env.example .env
```

Edita `.env` con la URL de la aplicación y las credenciales de prueba. El archivo `.env` no se sube a Git.

## Completar los selectores (paso obligatorio)

El asistente no conoce el HTML de tu aplicación, así que los Page Objects (`src/pages`) tienen
selectores **pendientes**:

```python
@property
def campo_usuario(self) -> Locator:
    return self.loc(pendiente("Campo usuario", "#username"))   # <- reemplázalo
```

Reemplaza `pendiente("Campo usuario", "#username")` por el selector original, por ejemplo `"#user-name"`.
Los tests que usen un selector pendiente fallan con un mensaje que indica cuál falta.

- `python scripts/selectores_pendientes.py` lista los selectores que faltan (revisa también `SELECTORES_PENDIENTES.md`).
- `playwright codegen <url>` abre el grabador de Playwright, que te muestra los selectores al interactuar con la app.

## Ejecutar

```bash
pytest                          # todos los tests (sin ventana)
pytest --headed                 # con el navegador visible
pytest -k cp1_1                 # solo un caso
pytest --headed --slowmo 500    # más lento, para ver cada paso
```

Al terminar, el reporte queda en `reports/reporte.html`. Si un test falla, `test-results/` guarda la captura,
el video y el trace (ábrelo con `playwright show-trace test-results/<carpeta>/trace.zip`).

## Estructura

```
├── pytest.ini                    # navegador, reportes y evidencia al fallar
├── conftest.py                   # lee .env y define la URL base
├── requirements.txt              # dependencias con versión fija
├── src/
│   ├── pages/                    # Page Objects (una clase por pantalla)
│   │   └── base_page.py          # acciones comunes
│   └── utils/selector.py         # marcador de selectores pendientes
├── tests/
│   ├── test_smoke.py             # pruebas de humo del entorno
│   └── <historia>/test_<cp>.py   # un archivo por caso de prueba
├── scripts/selectores_pendientes.py
├── SELECTORES_PENDIENTES.md      # lista de selectores por completar
└── .env.example
```

## Buenas prácticas del proyecto

- Los selectores viven **solo** en los Page Objects; los tests no usan selectores directamente.
- Las credenciales y URLs van en `.env` (variables `ENV:` del caso), nunca en el código.
- Un test = un caso de prueba. Mantén el código `cpx_y` en el nombre del test.
