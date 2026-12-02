import { expect, test } from '@playwright/test';
import { errorSelectorPendiente, esPendiente, pendiente } from '../src/utils/selector';

// Pruebas de humo: confirman que el entorno quedó bien instalado. No dependen de tu aplicación.

test('humo: el navegador abre y renderiza una página', async ({ page }) => {
  await page.setContent('<h1 id="titulo">Entorno listo</h1>');
  await expect(page.locator('#titulo')).toHaveText('Entorno listo');
});

test('humo: un selector pendiente falla con un mensaje claro', () => {
  const marcador = pendiente('Campo usuario', '#username');
  expect(esPendiente(marcador)).toBe(true);
  expect(esPendiente('#username')).toBe(false);
  expect(errorSelectorPendiente(marcador).message).toContain('Campo usuario');
  expect(errorSelectorPendiente(marcador).message).toContain('#username');
});
