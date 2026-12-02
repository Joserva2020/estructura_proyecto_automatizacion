# Asistente de Automatización de Pruebas

App en Streamlit que convierte el **Excel de casos de prueba** en un **proyecto de automatización**
**Playwright con TypeScript o con Python (pytest)**, con Page Object Model, dependencias y CI, listo para instalar.

## Contenido

- [Requisitos](#requisitos)
- [Instalación](#instalación-una-sola-vez)
- [API keys](#api-keys)
- [Ejecutar en local](#ejecutar-en-local)
- [Cómo se usa](#cómo-se-usa)
- [Agentes](#agentes)
- [Publicar en Streamlit Community Cloud](#publicar-en-streamlit-community-cloud)
- [Seguridad](#seguridad)
- [Problemas comunes](#problemas-comunes)
- [Estructura](#estructura)
- [Pruebas](#pruebas)
- [Limitaciones](#limitaciones)

## Requisitos

- Python 3.12
- La API key del proveedor del agente que vayas a usar (**OpenAI** o **Google Gemini**).

## Instalación (una sola vez)

Desde la carpeta del proyecto:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## API keys

**Opción A: variables de entorno** (recomendada en local). Después, cierra y vuelve a abrir la terminal y VS Code:

```powershell
setx OPENAI_API_KEY "sk-..."
setx GOOGLE_API_KEY "..."
```

**Opción B: archivo de secretos.** Copia `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml`
y completa las claves. Este archivo está en `.gitignore`: nunca lo subas a GitHub.

La app lee primero las variables de entorno y, si no existen, `st.secrets` (el panel *Secrets* de Streamlit Cloud).

## Ejecutar en local

```powershell
.\venv\Scripts\python.exe -m streamlit run app.py
```

Se abre en `http://localhost:8501`. Para detenerla, `Ctrl + C` en la terminal.

> Usa siempre el Python de **este** `venv`. Así funciona sin activar el entorno y no se mezcla con otros proyectos.

## Cómo se usa

En la **barra lateral** (🧠 Agentes) eliges el agente que genera el proyecto. Si falta su API key, la app lo avisa
y el botón *Generar proyecto* queda deshabilitado.

Conviene usar el Excel con los casos ya **aprobados**: automatizar un borrador implica retrabajo si luego cambia.

1. Sube el Excel de casos de prueba.
2. **Casos a automatizar**: la tabla muestra *Importancia*, **Crítico** (importancia Crítica, Muy alta o Alta) y **Enfoque**
   (Positivo/Negativo). El enfoque es una estimación por palabras clave del título (error, inválido, vacío,
   denegado...), porque el Excel no lo trae. Una **selección rápida** marca los casos por criterio:
   - *Solo críticos*: importancia Crítica o Alta, positivos y negativos (regresión de lo importante).
   - *Humo (críticos positivos)*, la selección por defecto: el camino feliz de lo más importante (suite rápida).
   - *Todos los positivos*: todos los flujos correctos, sin importar la importancia.

   Las tres consideran solo los casos funcionales o, si el Excel trae la columna opcional *Automatizable*
   (`Sí`/`No`), los marcados con `Sí`. Después ajusta casilla por casilla para agregar o quitar casos, por ejemplo
   un negativo puntual. Deja manuales las validaciones visuales.
3. **Proyecto**: elige framework y lenguaje (*Playwright · TypeScript* o *Playwright · Python*), pipeline de CI
   (ninguno, GitHub Actions o Jenkins), nombre del proyecto y URL base de la aplicación. Si cambias el lenguaje
   después de generar, el proyecto se rearma al instante **sin volver a llamar al agente** (no gasta tokens).
4. **Generar proyecto**: el agente trabaja en lotes de 10 casos. Revisa el código generado.
5. **Descargar el ZIP**, o guardarlo directamente en una carpeta si la app corre en tu PC
   (nunca sobrescribe: crea una carpeta nueva y falla si ya existe y no está vacía).

**Formato del Excel.** Se lee la hoja **"Casos de prueba"** (o la primera hoja si no existe). La fila de
encabezados es la que contiene *Título* y debe tener también *Pasos de Prueba* y *Resultado Esperado*. Las columnas
*HU*, *Precondición*, *Datos de Prueba*, *Tipo de Prueba*, *Importancia* y *Automatizable* son opcionales. Si
antes de los encabezados hay filas *PROYECTO*, *OBJETIVO* o *PRODUCTO*, el proyecto se usa como nombre por defecto.

**Cómo está armado.** La estructura (carpetas, `BasePage`, configuración, dependencias con versiones fijas, README,
`.env.example`, CI) sale de **plantillas fijas** en `qa_core/automatizacion/plantillas/` (una carpeta por
lenguaje), así siempre es la misma y está probada. El modelo no escribe código: devuelve páginas (Page Objects),
elementos y pasos con un vocabulario cerrado de acciones (`ir_a`, `clic`, `escribir`, `verificar_visible`,
`verificar_texto`...), y el generador los convierte en TypeScript o en Python. Los valores con `ENV:NOMBRE` se leen
de `.env` (`process.env.NOMBRE` en TypeScript, `os.environ.get("NOMBRE")` en Python); las credenciales nunca quedan
en el código.

**Selectores pendientes.** El asistente no conoce el HTML de tu aplicación, así que cada elemento sale como
`pendiente('Campo usuario', '#username')`. El ejemplo es ilustrativo: se reemplaza por el selector original.
Mientras siga pendiente, el test que lo use falla con *"Falta el selector original de 'Campo usuario'..."*.
`SELECTORES_PENDIENTES.md` indica qué caso usa cada uno, y un comando los lista (ver abajo).

**Proyecto generado: Playwright · TypeScript** (requiere Node.js 20 o superior):

```
npm ci
npx playwright install chromium
copy .env.example .env      # completa BASE_URL y credenciales
npm test                    # npm run pendientes lista los selectores que faltan
```

**Proyecto generado: Playwright · Python** (requiere Python 3.10 o superior). Usa pytest + pytest-playwright,
nombres al estilo Python (`login_page.py`, `campo_usuario`) y reporte HTML con pytest-html:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
copy .env.example .env      # completa BASE_URL y credenciales
pytest                      # python scripts/selectores_pendientes.py lista los que faltan
```

El reporte queda en `reports/reporte.html`; si un test falla, `test-results/` guarda captura, video y trace.

Cada test lleva el código del caso (`CP1.1` en TypeScript, `test_cp1_1_...` en Python) para mantener la
trazabilidad con el Excel. Más frameworks (Selenium, Cypress, API, Appium) se sumarán como plantillas nuevas.

## Agentes

Los agentes de la barra lateral se definen en `AGENTES` (`qa_core/config.py`): nombre visible → (proveedor, modelo).
El que aparece seleccionado al abrir la app es `AGENTE_POR_DEFECTO`.

| Agente         | Modelo                   | Uso                                    |
|----------------|--------------------------|----------------------------------------|
| OpenAI · Bajo  | `gpt-4o-mini`            | Rápido y económico                     |
| OpenAI · Medio | `gpt-5.4-mini`           | Equilibrio calidad/costo (por defecto) |
| OpenAI · Alto  | `gpt-5.5`                | Más capaz, lento y costoso             |
| Google · Bajo  | `gemini-3.5-flash-lite`  | Rápido y económico                     |
| Google · Medio | `gemini-3.8-flash`       | Equilibrio calidad/costo               |
| Google · Alto  | `gemini-3.1-pro-preview` | Más capaz, lento y costoso             |

Para quitar un agente, borra su línea en `AGENTES`. Para sumar otro proveedor (por ejemplo, Anthropic), agrégalo
en `AGENTES`, su clave en `VARIABLE_API_KEY` y su rama en `qa_core/modelos.py` (con su paquete en
`requirements.txt`). Los modelos tienen versión fija, nunca alias como "latest". Los GPT-5 no admiten temperatura:
se usan con el razonamiento `ESFUERZO_RAZONAMIENTO_OPENAI`. Pon un límite de gasto mensual en cada proveedor.

## Publicar en Streamlit Community Cloud

La app se publica gratis desde GitHub y obtiene una URL pública (`https://<nombre>.streamlit.app`),
sin ejecutarla desde VS Code. Cada `git push` a `main` la redespliega sola.

### 1. Subir el proyecto a GitHub

1. En GitHub: **+ → Nuevo repositorio**. Visibilidad **Privado** y **sin** README, `.gitignore` ni licencia
   (ya existen en el proyecto).
2. En la terminal, dentro del proyecto:

   ```powershell
   git status                 # revisa que NO aparezcan venv/, .env ni secrets.toml
   git add .
   git commit -m "Descripción del cambio"
   git branch -M main
   git remote add origin https://github.com/<usuario>/<repositorio>.git
   git push -u origin main
   ```

3. La primera vez se abre el navegador para autorizar a Git con tu cuenta de GitHub.
4. En GitHub, verifica que existan los archivos y que **no** exista `.streamlit/secrets.toml`.

### 2. Desplegar en Streamlit

1. Entra a <https://share.streamlit.io> con **Continue with GitHub**. Autoriza el acceso, **incluido el de
   repositorios privados** (si no, Streamlit dirá "This repository does not exist").
2. **Create app** → *Deploy a public app from GitHub* y completa:
   - **Repository**: `<usuario>/<repositorio>`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL**: solo minúsculas, números y guiones; no puede contener la palabra `qa`.
3. **Advanced settings**:
   - **Python version**: `3.12`.
   - **Secrets** (formato TOML, con comillas):

     ```toml
     OPENAI_API_KEY = "tu-clave"
     GOOGLE_API_KEY = "tu-clave"
     ```

4. Pulsa **Deploy**. Tarda unos minutos instalando dependencias; verás el log en vivo.
5. Para cambiar claves después: menú **⋮ → Settings → Secrets** y luego **Reboot app**.

### 3. Proteger la app

Mientras sea pública, cualquiera con el enlace puede usarla **gastando el saldo de tu API**:

- **⋮ → Settings → Sharing** → *Only specific people can view this app* y añade los correos autorizados.
- Pon un **límite de gasto mensual** en OpenAI y en Google AI Studio.
- En el plan gratuito la app se duerme tras unos días sin visitas: ábrela unos minutos antes de una demo.

## Seguridad

- **Nunca subas** claves, `.env` ni `.streamlit/secrets.toml`. Están en `.gitignore`; solo se versiona
  `secrets.toml.example`, que contiene placeholders.
- Si una clave llega a subirse, **revócala y genera otra de inmediato**: borrar el commit no basta,
  queda en el historial.
- Los casos de prueba se envían al proveedor del agente: no subas información confidencial sin autorización.
- `.gitignore` también excluye `*.xlsx`, `*.zip` y `salidas/` para no subir datos reales por accidente.

## Problemas comunes

| Síntoma | Causa | Solución |
|---------|-------|----------|
| `ModuleNotFoundError: No module named 'streamlit'` (u otro) | Se está usando otro Python u otro `venv` | Ejecuta con `.\venv\Scripts\python.exe -m streamlit run app.py` desde la carpeta del proyecto |
| `la ejecución de scripts está deshabilitada en este sistema` al activar el venv | Política de PowerShell | No hace falta activarlo. Si quieres: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `python app.py` no abre nada | Las apps de Streamlit se ejecutan con `streamlit run` | Usa el comando de *Ejecutar en local* |
| Aviso "Falta la clave..." o error 401 | No hay API key del agente elegido o es incorrecta | Revisa *API keys* (local) o *Settings → Secrets* (Streamlit Cloud) |
| Error 429 / `insufficient_quota` | Sin saldo o con límite de uso alcanzado | Revisa la facturación o elige un agente de otro proveedor |
| "No encontré la columna 'Título'" | El Excel no tiene el formato esperado | Revisa *Formato del Excel* en [Cómo se usa](#cómo-se-usa) |
| VS Code marca los imports en rojo | El intérprete seleccionado no es el del proyecto | `Ctrl+Shift+P` → *Python: Select Interpreter* → `.\venv\Scripts\python.exe` |
| Streamlit Cloud: "This repository does not exist" | Streamlit no tiene permiso sobre repos privados | Autoriza el acceso a repos privados desde Streamlit (*Settings → Linked accounts*) o recarga tras autorizar |
| Streamlit Cloud: "Custom subdomains can't include the term 'qa'" / caracteres inválidos | Reglas del App URL | Usa solo `a-z`, `0-9` y `-`, sin la palabra `qa` |
| `git push` rechazado ("fetch first") | El repo de GitHub no estaba vacío | No uses `--force`; integra primero con `git pull --rebase` |

## Estructura

```
EstructuraProyecto/
├── app.py                     # Punto de entrada: barra lateral de agentes
├── pestana_automatizacion.py  # Pantalla: Excel -> selección de casos -> proyecto
├── qa_core/                   # Lógica, sin dependencia de la interfaz
│   ├── config.py              # Agentes, API keys y límites
│   ├── modelos.py             # Creación de los modelos OpenAI / Google
│   ├── matriz.py              # Lectura del Excel de casos de prueba
│   ├── prompts.py             # Prompt del automatizador
│   └── automatizacion/        # Proyecto de automatización a partir del Excel
│       ├── casos.py           # Selección de casos (críticos, enfoque, selección rápida)
│       ├── esquemas.py        # Lo que devuelve el modelo (páginas, elementos, pasos)
│       ├── generador.py       # Llamadas al modelo en lotes
│       ├── normalizar.py      # Une y limpia la respuesta del modelo
│       ├── nombres.py         # Identificadores y literales TypeScript y Python seguros
│       ├── comun.py           # Opciones, plantillas, variables ENV y CI comunes a los lenguajes
│       ├── playwright_ts.py   # Arma el proyecto Playwright + TypeScript
│       ├── playwright_py.py   # Arma el proyecto Playwright + Python (pytest)
│       ├── empaquetado.py     # ZIP o escritura en carpeta (con validación de rutas)
│       └── plantillas/        # Archivos fijos del proyecto generado (*.tpl)
│           ├── playwright_ts/
│           └── playwright_py/
├── tests/                     # Pruebas automáticas (no llaman a la API)
├── .streamlit/secrets.toml.example
├── pytest.ini
├── requirements.txt           # Dependencias de la app (versiones fijas)
└── requirements-dev.txt       # + pytest
```

## Pruebas

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest
```

Usan un modelo simulado, así que no consumen tokens. Cubren la lectura del Excel y la generación del proyecto de
automatización en TypeScript y en Python (estructura, selectores pendientes, escape de valores, que el código
Python generado compile, CI, ZIP y rutas seguras).

**Actualizar las plantillas de automatización.**
- *TypeScript*: las versiones de Playwright, TypeScript, dotenv y `@types/node` están en
  `qa_core/automatizacion/playwright_ts.py` (`VERSIONES`) y deben coincidir con
  `plantillas/playwright_ts/package-lock.json.tpl` (hay un test que lo comprueba). Para subirlas: genera un
  proyecto, ejecuta `npm install`, copia el `package-lock.json` resultante sobre la plantilla y verifica con
  `npx tsc --noEmit` y `npx playwright test`.
- *Python*: las versiones de playwright, pytest, pytest-playwright, pytest-html y python-dotenv están en
  `qa_core/automatizacion/playwright_py.py` (`VERSIONES`). Para subirlas: cámbialas ahí, genera un proyecto,
  instala con `pip install -r requirements.txt` en un `venv` nuevo y verifica con `pytest`.

## Limitaciones

- La automatización genera un **borrador**: los selectores hay que completarlos y el código revisarse. No ejecuta
  las pruebas: eso se hace en tu equipo o en un pipeline, porque Streamlit Cloud no tiene navegador ni acceso a
  aplicaciones internas.
- Por ahora cubre Playwright con TypeScript o con Python; los casos que dependen de validaciones visuales o de
  diseño se dejan manuales.
- En el proyecto Python, `requirements.txt` fija las dependencias directas; las indirectas pueden variar entre
  instalaciones (no hay un archivo de bloqueo como el `package-lock.json` de TypeScript).
- `gemini-3.1-pro-preview` (Google · Alto) es una versión *preview*: Google puede retirarla. Si deja de estar
  disponible, cámbiala en `AGENTES`.
- Streamlit Community Cloud no guarda archivos entre sesiones: descarga el ZIP al terminar.
