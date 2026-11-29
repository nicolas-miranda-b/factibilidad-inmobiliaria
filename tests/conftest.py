"""Fixtures compartidas. El análisis completo del caso base se calcula una vez por sesión."""

from __future__ import annotations

from pathlib import Path

import pytest

from inmobiliario.analisis import Resultado, analizar
from inmobiliario.config import Parametros

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def parametros() -> Parametros:
    return Parametros()


@pytest.fixture(scope="session")
def resultado() -> Resultado:
    return analizar()
