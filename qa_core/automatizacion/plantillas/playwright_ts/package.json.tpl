{
  "name": "automatizacion-pruebas",
  "version": "1.0.0",
  "private": true,
  "description": "Automatización de pruebas E2E con Playwright, TypeScript y Page Object Model",
  "engines": {
    "node": ">=20"
  },
  "scripts": {
    "test": "playwright test",
    "test:headed": "playwright test --headed",
    "test:ui": "playwright test --ui",
    "report": "playwright show-report",
    "codegen": "playwright codegen",
    "typecheck": "tsc --noEmit",
    "pendientes": "node scripts/selectores-pendientes.mjs"
  },
  "devDependencies": {
    "@playwright/test": "{{VERSION_PLAYWRIGHT}}",
    "@types/node": "{{VERSION_TYPES_NODE}}",
    "dotenv": "{{VERSION_DOTENV}}",
    "typescript": "{{VERSION_TYPESCRIPT}}"
  }
}
