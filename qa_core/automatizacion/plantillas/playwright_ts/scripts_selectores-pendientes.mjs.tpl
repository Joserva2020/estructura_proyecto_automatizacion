// Lista los selectores que aún están marcados como pendientes en src/pages.
// Uso: npm run pendientes   (termina con código 1 si falta alguno; útil en CI)
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const carpeta = 'src/pages';
let total = 0;

for (const archivo of readdirSync(carpeta).filter((f) => f.endsWith('Page.ts') && f !== 'BasePage.ts')) {
  readFileSync(join(carpeta, archivo), 'utf8')
    .split('\n')
    .forEach((linea, i) => {
      if (/pendiente\('/.test(linea)) {
        total += 1;
        console.log(`${archivo}:${i + 1}  ${linea.trim()}`);
      }
    });
}

console.log(total ? `\n${total} selector(es) pendiente(s).` : 'No quedan selectores pendientes.');
process.exit(total ? 1 : 0);
