"""Índices de Sobol: el estimador contra funciones con índices conocidos, y los del modelo."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

import pytest

from inmobiliario.config import Parametros, SupuestosRiesgo
from inmobiliario.sobol import indices_sobol, sensibilidad_global

# La función de Ishigami (a = 7, b = 0,1) con x uniformes en (−π, π): índices analíticos conocidos
# (Ishigami y Homma, 1990; Saltelli y otros, 2010).
A, B = 7.0, 0.1
VARIANZA = A**2 / 8 + B * math.pi**4 / 5 + B**2 * math.pi**8 / 18 + 0.5
V1 = 0.5 * (1 + B * math.pi**4 / 5) ** 2
V2 = A**2 / 8
V13 = B**2 * math.pi**8 * (1 / 18 - 1 / 50)
PRIMER_ORDEN = (V1 / VARIANZA, V2 / VARIANZA, 0.0)
TOTAL = ((V1 + V13) / VARIANZA, V2 / VARIANZA, V13 / VARIANZA)


def ishigami(u: Sequence[float]) -> float:
    x = [math.pi * (2 * v - 1) for v in u]
    return math.sin(x[0]) + A * math.sin(x[1]) ** 2 + B * x[2] ** 4 * math.sin(x[0])


def test_ishigami() -> None:
    indices = indices_sobol(ishigami, 3, por_bloque=1_000, bloques=8, rng=random.Random(11))
    for i, indice in enumerate(indices):
        assert indice.primer_orden == pytest.approx(PRIMER_ORDEN[i], abs=0.04)
        assert indice.total == pytest.approx(TOTAL[i], abs=0.04)
        # El error informado es del orden de la diferencia con el valor exacto.
        assert abs(indice.total - TOTAL[i]) < 5 * indice.error_total + 0.01
    # x3 solo actúa en interacción con x1: primer orden ≈ 0, total ≈ 0,24.
    assert indices[2].interacciones > 0.15


def test_funcion_lineal_sin_interacciones() -> None:
    """f = Σ cᵢ uᵢ con uᵢ uniformes: Sᵢ = STᵢ = cᵢ² / Σ c²."""
    pesos = (3.0, 2.0, 1.0)
    indices = indices_sobol(
        lambda u: sum(c * x for c, x in zip(pesos, u, strict=True)), 3, por_bloque=500, bloques=4, rng=random.Random(5)
    )
    suma = sum(c * c for c in pesos)
    for c, indice in zip(pesos, indices, strict=True):
        assert indice.primer_orden == pytest.approx(c * c / suma, abs=0.03)
        assert indice.total == pytest.approx(c * c / suma, abs=0.03)


def test_sensibilidad_global_del_modelo(parametros: Parametros) -> None:
    s = SupuestosRiesgo(sobol_bloques=2, sobol_por_bloque=128)
    globales = sensibilidad_global(parametros, s)
    assert {g.variable.clave for g in globales} == {v.clave for v in s.inciertas}
    totales = [g.indice.total for g in globales]
    assert totales == sorted(totales, reverse=True)
    assert globales[0].variable.clave == "precio_m2"
    assert 0.8 < sum(g.indice.primer_orden for g in globales) < 1.2
