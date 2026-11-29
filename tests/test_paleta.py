"""La paleta de las figuras se distingue con daltonismo: la cifra de docs/metodo.md, «Figuras», sale de acá.

Se simula protanopia y deuteranopia con las matrices de Machado, Oliveira y Fernandes (2009) a
severidad 1 (en RGB lineal, recortando a [0, 1]) y se mide la distancia entre colores vecinos en
OKLab (Ottosson, 2020), por 100. Por debajo de 8 dos series vecinas se confunden.
"""

from __future__ import annotations

import itertools
import math

from inmobiliario.reporte import SERIE

Matriz = tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]

MACHADO: dict[str, Matriz] = {
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
}
MINIMO = 8.0
PEOR_PAR = 11.8  # la cifra de docs/metodo.md


def _lineal(color: str) -> tuple[float, float, float]:
    """«#257de0» -> RGB lineal (sRGB sin la curva de gamma)."""
    canales = [int(color[k : k + 2], 16) / 255 for k in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canales)
    return r, g, b


def _oklab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = rgb
    l_ = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def _simular(color: str, matriz: Matriz) -> tuple[float, float, float]:
    rgb = _lineal(color)
    r, g, b = (min(1.0, max(0.0, sum(fila[k] * rgb[k] for k in range(3)))) for fila in matriz)
    return r, g, b


def peor_par() -> tuple[float, str, str, str]:
    """La menor distancia entre colores vecinos de la paleta, con el tipo de daltonismo y el par."""
    return min(
        (100 * math.dist(_oklab(_simular(a, m)), _oklab(_simular(b, m))), tipo, a, b)
        for a, b in itertools.pairwise(SERIE)
        for tipo, m in MACHADO.items()
    )


def test_los_vecinos_se_distinguen_con_daltonismo() -> None:
    distancia, tipo, a, b = peor_par()
    assert distancia >= MINIMO, f"{a} y {b} se confunden con {tipo}: ΔE {distancia:.1f}"


def test_la_cifra_del_metodo_es_la_que_se_mide() -> None:
    assert round(peor_par()[0], 1) == PEOR_PAR


def test_sin_daltonismo_tambien_se_distinguen() -> None:
    distancias = [100 * math.dist(_oklab(_lineal(a)), _oklab(_lineal(b))) for a, b in itertools.pairwise(SERIE)]
    assert min(distancias) >= 15
