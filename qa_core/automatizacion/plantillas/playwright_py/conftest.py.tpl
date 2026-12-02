"""Configuración común de pytest: variables de .env y URL base de la aplicación."""

import os

import pytest
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture(scope="session")
def base_url() -> str:
    # La URL base se toma de .env (BASE_URL); si no existe, se usa la indicada al generar el proyecto.
    return os.environ.get("BASE_URL") or {{BASE_URL}}
