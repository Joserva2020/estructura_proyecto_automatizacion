import { expect, type Locator, type Page } from '@playwright/test';
import { errorSelectorPendiente, escaparRegExp, esPendiente } from '../utils/selector';

/** Base de todos los Page Objects: acciones comunes y resolución de selectores. */
export abstract class BasePage {
  constructor(protected readonly page: Page) {}

  /** Devuelve el Locator del selector; si el selector sigue pendiente, falla con un mensaje claro. */
  protected loc(selector: string): Locator {
    if (esPendiente(selector)) {
      throw errorSelectorPendiente(selector);
    }
    return this.page.locator(selector);
  }

  /** Navega a una ruta (relativa a BASE_URL) o a una URL completa. */
  async irA(ruta: string): Promise<void> {
    await this.page.goto(ruta);
  }

  async verificarUrlContiene(texto: string): Promise<void> {
    await expect(this.page).toHaveURL(new RegExp(escaparRegExp(texto)));
  }
}
