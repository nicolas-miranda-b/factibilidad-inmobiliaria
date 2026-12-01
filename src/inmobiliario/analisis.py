"""El cálculo completo del caso, en orden: flujos, precio máximo, escenarios, quiebres, línea base y riesgo.

Todo sale de :class:`inmobiliario.config.Caso` y es determinista: el Monte Carlo y los índices de
Sobol sortean con semillas fijas (``SupuestosRiesgo.semilla``), así que misma configuración, mismas
cifras. El resultado se guarda por caso (``functools.cache``): los subcomandos y las pruebas que lo
piden varias veces en el mismo proceso lo calculan una sola vez (unos 30 segundos, casi todo el riesgo).
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace

from inmobiliario.config import Caso, Escenario
from inmobiliario.decision import EstructuraCapital, Mapa, Tramo, cascada, estructura_capital, mapa_decision
from inmobiliario.flujos import FlujosMensuales, PrecioMaximo, flujos, precio_maximo_terreno
from inmobiliario.linea_base import LineaBase, linea_base
from inmobiliario.riesgo import Riesgo, simular
from inmobiliario.sensibilidad import (
    BarraTornado,
    Quiebre,
    ResultadoEscenario,
    evaluar,
    quiebre,
    quiebres,
    tornado,
)
from inmobiliario.sobol import SensibilidadGlobal, sensibilidad_global


@dataclass(frozen=True)
class Resultado:
    caso: Caso
    base: FlujosMensuales
    precio_maximo: PrecioMaximo  # con el crédito: la respuesta
    precio_maximo_sin_credito: PrecioMaximo
    equilibrio: Quiebre  # el precio de venta por m² que deja el VAN en cero
    escenarios: tuple[ResultadoEscenario, ...]
    quiebres: tuple[Quiebre, ...]  # del más cercano al más lejano
    tornado: tuple[BarraTornado, ...]  # de la barra más ancha a la más angosta
    linea_base: LineaBase
    riesgo: Riesgo  # Monte Carlo al precio pedido
    sensibilidad_global: tuple[SensibilidadGlobal, ...]  # índices de Sobol, del mayor total al menor
    mapa: Mapa  # precio de venta × costo de obra
    capital: EstructuraCapital
    cascada: tuple[Tramo, ...]  # de las ventas al precio máximo, en valor presente

    @property
    def conviene(self) -> bool:
        """¿Se compra al precio que pide el vendedor?"""
        return self.base.indicadores.van >= 0

    @property
    def holgura(self) -> float:
        """Precio máximo − precio pedido (USD)."""
        return self.precio_maximo.precio - self.caso.parametros.precio_terreno

    def escenario(self, clave: str) -> ResultadoEscenario:
        return next(e for e in self.escenarios if e.escenario.clave == clave)


def escenario_por_clave(caso: Caso, clave: str) -> Escenario:
    return next(e for e in caso.analisis.escenarios if e.clave == clave)


def analizar(caso: Caso | None = None) -> Resultado:
    return _analizar(caso or Caso())


@functools.cache
def _analizar(caso: Caso) -> Resultado:
    p, a = caso.parametros, caso.analisis
    precio = next(v for v in a.variables if v.clave == "precio_m2")
    lenta = escenario_por_clave(caso, "absorcion").absorcion
    pm = precio_maximo_terreno(p)
    riesgo = simular(p, a.riesgo, a.escenarios)
    return Resultado(
        caso=caso,
        base=flujos(p),
        precio_maximo=pm,
        precio_maximo_sin_credito=precio_maximo_terreno(replace(p, credito_pct=0.0)),
        equilibrio=quiebre(p, precio, a.pasos_quiebre),
        escenarios=tuple(evaluar(p, e) for e in a.escenarios),
        quiebres=tuple(quiebres(p, a.variables, a.pasos_quiebre)),
        tornado=tuple(tornado(p, a.variables)),
        linea_base=linea_base(p, a.incidencia_regla, a.tasas_curva, lenta),
        riesgo=riesgo,
        sensibilidad_global=sensibilidad_global(p, a.riesgo),
        mapa=mapa_decision(p, a.riesgo),
        capital=estructura_capital(p, a.riesgo, riesgo),
        cascada=cascada(p, pm.precio),
    )
