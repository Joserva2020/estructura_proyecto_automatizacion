"""Pruebas de humo: confirman que el entorno quedó bien instalado. No dependen de tu aplicación."""

from playwright.sync_api import Page, expect

from src.utils.selector import error_selector_pendiente, es_pendiente, pendiente


def test_humo_el_navegador_abre_y_renderiza(page: Page):
    page.set_content('<h1 id="titulo">Entorno listo</h1>')
    expect(page.locator("#titulo")).to_have_text("Entorno listo")


def test_humo_un_selector_pendiente_falla_con_mensaje_claro():
    marcador = pendiente("Campo usuario", "#username")
    assert es_pendiente(marcador)
    assert not es_pendiente("#username")
    mensaje = str(error_selector_pendiente(marcador))
    assert "Campo usuario" in mensaje and "#username" in mensaje
