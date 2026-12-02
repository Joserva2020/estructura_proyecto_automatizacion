"""Base de todos los Page Objects: acciones comunes y resolución de selectores."""

import re

from playwright.sync_api import Locator, Page, expect

from src.utils.selector import error_selector_pendiente, es_pendiente


class BasePage:
    def __init__(self, page: Page):
        self.page = page

    def loc(self, selector: str) -> Locator:
        """Devuelve el Locator del selector; si el selector sigue pendiente, falla con un mensaje claro."""
        if es_pendiente(selector):
            raise error_selector_pendiente(selector)
        return self.page.locator(selector)

    def ir_a(self, ruta: str) -> None:
        """Navega a una ruta (relativa a BASE_URL) o a una URL completa."""
        self.page.goto(ruta)

    def verificar_url_contiene(self, texto: str) -> None:
        expect(self.page).to_have_url(re.compile(re.escape(texto)))
