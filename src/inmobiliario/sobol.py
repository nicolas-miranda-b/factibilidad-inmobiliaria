"""Sensibilidad global: qué parte de la varianza del VAN explica cada variable (índices de Sobol).

El tornado mueve una variable a la vez desde el caso base: es **local** (no ve qué pasa cuando
dos variables se mueven juntas). Los índices de Sobol reparten la varianza del resultado con
todas las variables moviéndose a la vez en sus rangos:

* **primer orden** ``S_i``: la parte de la varianza que explica la variable sola. Es cuánto
  bajaría la varianza, en promedio, si se conociera su valor;
* **total** ``ST_i``: lo anterior más todas sus interacciones con las demás. ``ST_i − S_i`` es lo
  que la variable solo mueve en combinación con otras, que es justo lo que el tornado no ve.

Se estiman con el diseño de Saltelli (2010): dos muestras independientes ``A`` y ``B`` de ``n``
puntos y, por cada variable, la muestra ``A`` con esa columna tomada de ``B``. Son
``n · (k + 2)`` evaluaciones. El primer orden usa el estimador de Saltelli y el total, el de
Jansen. Las variables se sortean **independientes** (los índices de Sobol reparten la varianza
solo si lo son): es la simulación de :mod:`inmobiliario.riesgo` sin correlaciones.

El error de cada índice sale de repetir la estimación en bloques independientes.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from inmobiliario.config import Incierta, Parametros, SupuestosRiesgo
from inmobiliario.flujos import flujos
from inmobiliario.riesgo import cambio, con_cambios, error_estandar, hipercubo_latino, media


@dataclass(frozen=True)
class Indice:
    """Los dos índices de una variable, con su error estándar (de la dispersión entre bloques)."""

    primer_orden: float
    total: float
    error_primer_orden: float
    error_total: float

    @property
    def interacciones(self) -> float:
        return self.total - self.primer_orden


def _bloque(
    funcion: Callable[[Sequence[float]], float], k: int, n: int, rng: random.Random
) -> tuple[list[float], list[float], list[list[float]]]:
    """Evalúa un bloque: f(A), f(B) y, por variable, f(A con esa columna de B)."""
    a = hipercubo_latino(n, k, rng)
    b = hipercubo_latino(n, k, rng)
    f_a = [funcion(x) for x in a]
    f_b = [funcion(x) for x in b]
    f_ab = [[funcion([*x[:i], y[i], *x[i + 1 :]]) for x, y in zip(a, b, strict=True)] for i in range(k)]
    return f_a, f_b, f_ab


def _indices(f_a: Sequence[float], f_b: Sequence[float], f_ab: Sequence[Sequence[float]]) -> list[tuple[float, float]]:
    n = len(f_a)
    centro = media([*f_a, *f_b])
    varianza = math.fsum((y - centro) ** 2 for y in (*f_a, *f_b)) / (2 * n - 1)
    salida = []
    for f_i in f_ab:
        # f(B) va centrada: no cambia lo que se estima (f(AB) − f(A) tiene media 0) y baja el ruido.
        primer_orden = (
            math.fsum((yb - centro) * (yi - ya) for ya, yb, yi in zip(f_a, f_b, f_i, strict=True)) / n / varianza
        )
        total = math.fsum((ya - yi) ** 2 for ya, yi in zip(f_a, f_i, strict=True)) / (2 * n) / varianza
        salida.append((primer_orden, total))
    return salida


def indices_sobol(
    funcion: Callable[[Sequence[float]], float], k: int, por_bloque: int, bloques: int, rng: random.Random
) -> list[Indice]:
    """Índices de primer orden y totales de ``funcion`` sobre (0, 1)^k, con variables independientes.

    Los índices salen de todos los puntos juntos; el error, de los índices de cada bloque.
    """
    f_a: list[float] = []
    f_b: list[float] = []
    f_ab: list[list[float]] = [[] for _ in range(k)]
    por_cada_bloque = []
    for _ in range(bloques):
        a, b, ab = _bloque(funcion, k, por_bloque, rng)
        por_cada_bloque.append(_indices(a, b, ab))
        f_a += a
        f_b += b
        for i in range(k):
            f_ab[i] += ab[i]
    return [
        Indice(
            primer_orden=primer_orden,
            total=total,
            error_primer_orden=error_estandar([bloque[i][0] for bloque in por_cada_bloque]),
            error_total=error_estandar([bloque[i][1] for bloque in por_cada_bloque]),
        )
        for i, (primer_orden, total) in enumerate(_indices(f_a, f_b, f_ab))
    ]


@dataclass(frozen=True)
class SensibilidadGlobal:
    variable: Incierta
    indice: Indice


def sensibilidad_global(p: Parametros, s: SupuestosRiesgo) -> tuple[SensibilidadGlobal, ...]:
    """Los índices de Sobol del VAN del capital al precio pedido, de la variable que más explica a la que menos."""

    def van(u: Sequence[float]) -> float:
        cambios = [cambio(v, x) for v, x in zip(s.inciertas, u, strict=True)]
        return flujos(con_cambios(p, s.inciertas, cambios), calcular_tir=False).indicadores.van

    # Otra semilla que la del Monte Carlo: son muestras distintas.
    rng = random.Random(s.semilla + 1)
    indices = indices_sobol(van, len(s.inciertas), s.sobol_por_bloque, s.sobol_bloques, rng)
    salida = [SensibilidadGlobal(v, i) for v, i in zip(s.inciertas, indices, strict=True)]
    return tuple(sorted(salida, key=lambda x: -x.indice.total))
