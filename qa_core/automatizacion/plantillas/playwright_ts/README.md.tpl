# {{NOMBRE_PROYECTO}}

Proyecto de automatización E2E con **Playwright + TypeScript** y patrón **Page Object Model**, generado a
partir de los casos de prueba aprobados. Cada test lleva el código del caso (por ejemplo `CP1.1`) para
mantener la trazabilidad con la matriz de casos y el documento de evidencias.

> El código es un **borrador** generado con IA: revísalo y complétalo antes de usarlo en un pipeline.

## Requisitos

- Node.js 20 o superior (`node -v`)

## Instalación

```bash
npm ci
npx playwright install chromium
cp .env.example .env     # en Windows: copy .env.example .env
```

Edita `.env` con la URL de la aplicación y las credenciales de prueba. El archivo `.env` no se sube a Git.

## Completar los selectores (paso obligatorio)

El asistente no conoce el HTML de tu aplicación, así que los Page Objects (`src/pages`) tienen
selectores **pendientes**:

```ts
get campoUsuario(): Locator {
  return this.loc(pendiente('Campo usuario', '#username'));   // <- reemplázalo
}
```

Reemplaza `pendiente('Campo usuario', '#username')` por el selector original, por ejemplo `'#user-name'`.
Los tests que usen un selector pendiente fallan con un mensaje que indica cuál falta.

- `npm run pendientes` lista los selectores que faltan (revisa también `SELECTORES_PENDIENTES.md`).
- `npm run codegen` abre el grabador de Playwright, que te muestra los selectores al interactuar con la app.

## Ejecutar

```bash
npm test               # todos los tests (sin ventana)
npm run test:headed    # con el navegador visible
npm run test:ui        # modo interactivo
npm run report         # abre el último reporte HTML
npm run typecheck      # comprueba los tipos de TypeScript
```

## Estructura

```
├── playwright.config.ts          # navegador, URL base, reportes y evidencia al fallar
├── src/
│   ├── pages/                    # Page Objects (una clase por pantalla)
│   │   └── BasePage.ts           # acciones comunes
│   └── utils/selector.ts         # marcador de selectores pendientes
├── tests/
│   ├── smoke.spec.ts             # pruebas de humo del entorno
│   └── <historia>/<CP>.spec.ts   # un archivo por caso de prueba
├── scripts/selectores-pendientes.mjs
├── SELECTORES_PENDIENTES.md      # lista de selectores por completar
└── .env.example
```

## Buenas prácticas del proyecto

- Los selectores viven **solo** en los Page Objects; los tests no usan selectores directamente.
- Las credenciales y URLs van en `.env` (variables `ENV:` del caso), nunca en el código.
- Un test = un caso de prueba. Mantén el código `CPx.y` en el nombre.
