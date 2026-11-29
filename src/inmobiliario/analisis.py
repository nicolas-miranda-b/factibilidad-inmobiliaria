"""El cálculo completo del caso, en orden: flujos, precio máximo, escenarios, quiebres y línea base.

Todo sale de :class:`inmobiliario.config.Caso` y es determinista (no hay azar): misma
configuración, mismas cifras.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from inmobiliario.config import Caso, Escenario
from inmobiliario.flujos import FlujosMensuales, PrecioMaximo, flujos, precio_maximo_terreno
from inmobiliario.linea_base import LineaBase, linea_base
from inmobiliario.sensibilidad import (
    BarraTornado,
    Quiebre,
    ResultadoEscenario,
    evaluar,
    quiebre,
    quiebres,
    tornado,
)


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
    caso = caso or Caso()
    p, a = caso.parametros, caso.analisis
    precio = next(v for v in a.variables if v.clave == "precio_m2")
    lenta = escenario_por_clave(caso, "absorcion").absorcion
    return Resultado(
        caso=caso,
        base=flujos(p),
        precio_maximo=precio_maximo_terreno(p),
        precio_maximo_sin_credito=precio_maximo_terreno(replace(p, credito_pct=0.0)),
        equilibrio=quiebre(p, precio, a.pasos_quiebre),
        escenarios=tuple(evaluar(p, e) for e in a.escenarios),
        quiebres=tuple(quiebres(p, a.variables, a.pasos_quiebre)),
        tornado=tuple(tornado(p, a.variables)),
        linea_base=linea_base(p, a.incidencia_regla, a.tasas_curva, lenta),
    )
