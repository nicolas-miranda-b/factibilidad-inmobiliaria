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
from inmobiliario.linea_base import LineaBase, Paso, costos_agregados, linea_base
from inmobiliario.riesgo import Riesgo, prob_conviene, simular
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

# La confianza que se le exige a la compra para leer la recomendación: la fracción de simulaciones en
# que el capital llega a la tasa exigida. Es una vara de lectura (una de las de SupuestosRiesgo.confianzas),
# no un supuesto del modelo: no cambia ninguna cifra, solo cuál se destaca.
CONFIANZA_EXIGIDA = 0.8


@dataclass(frozen=True)
class Escalon:
    """Un precio del terreno y la probabilidad de que el capital llegue a la tasa exigida pagándolo."""

    clave: str  # "equilibrio" (el precio máximo del caso base), "pedido" o "confianza"
    precio: float
    prob: float  # P(VAN ≥ 0) con los rangos principales (simétricos, con correlaciones)
    prob_asimetrica: float  # la misma, con los rangos asimétricos


@dataclass(frozen=True)
class Veredicto:
    """La recomendación en tres escalones: el equilibrio del caso base, el precio pedido y el de la confianza."""

    conviene_caso_base: bool  # VAN del capital ≥ 0 al precio pedido, con los supuestos del caso base
    confianza_exigida: float
    escalones: tuple[Escalon, ...]  # equilibrio, pedido y confianza, en ese orden

    def escalon(self, clave: str) -> Escalon:
        return next(e for e in self.escalones if e.clave == clave)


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
    costos_agregados: tuple[Paso, ...]  # el precio máximo sin imprevistos, supervisión ni gastos de compra, y con ellos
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

    @property
    def veredicto(self) -> Veredicto:
        """Los tres precios de la recomendación con su probabilidad de llegar a la tasa exigida."""
        r = self.riesgo
        confianza = next(x for c, x in r.confianza if abs(c - CONFIANZA_EXIGIDA) < 1e-9)
        precios = (
            ("equilibrio", self.precio_maximo.precio),
            ("pedido", self.caso.parametros.precio_terreno),
            ("confianza", confianza),
        )
        return Veredicto(
            conviene_caso_base=self.conviene,
            confianza_exigida=CONFIANZA_EXIGIDA,
            escalones=tuple(
                Escalon(
                    clave,
                    precio,
                    prob_conviene(r.precio_maximo.ordenados, precio),
                    prob_conviene(r.asimetrica.precio_maximo.ordenados, precio),
                )
                for clave, precio in precios
            ),
        )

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
        costos_agregados=costos_agregados(p),
        riesgo=riesgo,
        sensibilidad_global=sensibilidad_global(p, a.riesgo),
        mapa=mapa_decision(p, a.riesgo),
        capital=estructura_capital(p, a.riesgo, riesgo),
        cascada=cascada(p, pm.precio),
    )
