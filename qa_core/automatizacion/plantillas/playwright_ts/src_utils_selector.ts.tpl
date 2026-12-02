/**
 * Selectores pendientes.
 *
 * Los Page Objects se generan con `pendiente('descripción', 'ejemplo')` en lugar de un selector real,
 * porque el asistente no conoce el HTML de tu aplicación. Mientras un selector siga pendiente, el test que
 * lo use falla con un mensaje claro. Reemplázalo por el selector original, por ejemplo:
 *
 *   antes:   this.loc(pendiente('Campo usuario', '#username'))
 *   después: this.loc('#user-name')
 *
 * Ejecuta `npm run pendientes` para listar los que faltan. `npm run codegen` ayuda a encontrarlos.
 */
const PREFIJO = '__SELECTOR_PENDIENTE__';

export function pendiente(descripcion: string, ejemplo: string): string {
  return PREFIJO + JSON.stringify({ descripcion, ejemplo });
}

export function esPendiente(selector: string): boolean {
  return selector.startsWith(PREFIJO);
}

export function errorSelectorPendiente(selector: string): Error {
  const { descripcion, ejemplo } = JSON.parse(selector.slice(PREFIJO.length)) as {
    descripcion: string;
    ejemplo: string;
  };
  return new Error(
    `Falta el selector original de "${descripcion}". Reemplaza pendiente(...) en src/pages por el ` +
      `selector real de la aplicación (ejemplo: ${ejemplo}). Lista los pendientes con: npm run pendientes`,
  );
}

export function escaparRegExp(texto: string): string {
  return texto.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}
