"""Escenarios adversos, quiebres y tornado, siempre al precio del terreno que pide el vendedor.

* **Escenarios** (:data:`inmobiliario.config.ESCENARIOS`): precio −10 %, absorción 30 % más
  lenta, costo de obra +15 %, tasa del crédito +3 pp y las cuatro juntas. Para cada uno, el VAN,
  las TIR y el precio máximo del terreno.
* **Quiebres**: cuánto tiene que moverse cada variable, sola, para que el VAN del capital cruce
  cero. Se recorre la variable desde el caso base, en tramos, hasta el primer tramo en que el VAN
  cambia de signo, y ahí se biseca. Si el proyecto conviene, se recorre en el sentido adverso (qué lo
  haría rechazar); si ya no conviene, en el favorable (qué haría falta para que convenga). El sentido
  sale del signo del VAN del caso base (el VAN no tiene por qué ser
  lineal: la absorción y el precio mueven el calendario, el crédito y el IUE). Las variables de
  meses se recorren de a un mes.
* **Tornado**: el VAN con cada variable en su valor bajo y en su valor alto.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from inmobiliario.config import Escenario, Parametros, Variable
from inmobiliario.flujos import ITERACIONES, PrecioMaximo, flujos, precio_maximo_terreno


@dataclass(frozen=True)
class ResultadoEscenario:
    escenario: Escenario
    parametros: Parametros
    van: float
    tir_proyecto: float | None
    tir_capital: float | None
    precio_maximo: PrecioMaximo
    utilidad_sobre_costo: float
    exposicion_capital: float
    cobertura_minima: float | None
    mes_cierre: int

    @property
    def conviene(self) -> bool:
        """Al precio pedido, ¿el capital rinde al menos la tasa exigida?"""
        return self.van >= 0


def aplicar(p: Parametros, e: Escenario) -> Parametros:
    return replace(
        p,
        precio_m2=p.precio_m2 * e.precio,
        absorcion=p.absorcion * e.absorcion,
        costo_obra_m2=p.costo_obra_m2 * e.costo_obra,
        tasa_credito=p.tasa_credito + e.tasa_credito_pp,
    )


def evaluar(p: Parametros, e: Escenario) -> ResultadoEscenario:
    q = aplicar(p, e)
    ind = flujos(q).indicadores
    return ResultadoEscenario(
        escenario=e,
        parametros=q,
        van=ind.van,
        tir_proyecto=ind.tir_proyecto,
        tir_capital=ind.tir_capital,
        precio_maximo=precio_maximo_terreno(q),
        utilidad_sobre_costo=ind.utilidad_sobre_costo,
        exposicion_capital=ind.exposicion_capital,
        cobertura_minima=ind.cobertura_minima,
        mes_cierre=ind.mes_cierre,
    )


def con_valor(p: Parametros, v: Variable, valor: float) -> Parametros:
    """Los parámetros con la variable en ``valor`` (redondeado si es de meses)."""
    cambio: dict[str, Any] = {v.clave: round(valor) if v.entera else valor}
    return replace(p, **cambio)


def van_con(p: Parametros, v: Variable, valor: float) -> float:
    return flujos(con_valor(p, v, valor), calcular_tir=False).indicadores.van


@dataclass(frozen=True)
class Quiebre:
    """Dónde cruza cero el VAN del capital moviendo una sola variable."""

    variable: Variable
    base: float
    valor: float | None  # None: no cruza antes del límite de búsqueda
    van_base: float

    @property
    def favorable(self) -> bool:
        """El caso base no conviene: el quiebre es cuánto tendría que mejorar la variable."""
        return self.van_base < 0

    @property
    def limite(self) -> float:
        """Hasta dónde se buscó el cruce, en la unidad de la variable."""
        return self.variable.limite_favorable if self.favorable else self.variable.limite

    @property
    def cambio(self) -> float | None:
        """En la unidad de la variable (meses, USD por m², fracción)."""
        return None if self.valor is None else self.valor - self.base

    @property
    def cambio_relativo(self) -> float | None:
        return None if self.valor is None else (self.valor - self.base) / self.base


def quiebre(p: Parametros, v: Variable, pasos: int) -> Quiebre:
    """El primer cruce por cero desde el caso base: hacia lo adverso si conviene, hacia lo favorable si no."""
    base = float(getattr(p, v.clave))
    van_base = van_con(p, v, base)
    if van_base == 0:  # el caso base ya está en el quiebre
        return Quiebre(v, base, base, van_base)
    conviene = van_base > 0
    sentido = v.sentido if conviene else -v.sentido
    limite = v.limite if conviene else v.limite_favorable

    def cruzo(valor: float) -> bool:
        van = van_con(p, v, valor)
        return van < 0 if conviene else van >= 0

    if v.entera:
        valor = base + sentido
        while (valor - limite) * sentido <= 0:
            if cruzo(valor):
                return Quiebre(v, base, valor, van_base)
            valor += sentido
        return Quiebre(v, base, None, van_base)
    paso = (limite - base) / pasos
    anterior = base
    for k in range(1, pasos + 1):
        actual = base + k * paso
        if cruzo(actual):
            antes, despues = anterior, actual  # el VAN cambia de signo entre los dos
            for _ in range(ITERACIONES):
                medio = (antes + despues) / 2
                if cruzo(medio):
                    despues = medio
                else:
                    antes = medio
            return Quiebre(v, base, (antes + despues) / 2, van_base)
        anterior = actual
    return Quiebre(v, base, None, van_base)


def quiebres(p: Parametros, variables: tuple[Variable, ...], pasos: int) -> list[Quiebre]:
    """Los quiebres de todas las variables, del más cercano (menor cambio relativo) al más lejano."""
    salida = [quiebre(p, v, pasos) for v in variables]
    return sorted(salida, key=lambda q: (q.cambio_relativo is None, abs(q.cambio_relativo or 0.0)))


@dataclass(frozen=True)
class BarraTornado:
    variable: Variable
    base: float
    bajo: float  # valor de la variable
    alto: float
    van_bajo: float
    van_alto: float
    van_base: float

    @property
    def amplitud(self) -> float:
        return abs(self.van_alto - self.van_bajo)


def tornado(p: Parametros, variables: tuple[Variable, ...]) -> list[BarraTornado]:
    """El VAN con cada variable en su valor bajo y alto, de la barra más ancha a la más angosta."""
    van_base = flujos(p).indicadores.van
    salida = []
    for v in variables:
        base = float(getattr(p, v.clave))
        delta = base * v.rango if v.relativo else v.rango
        bajo, alto = base - delta, base + delta
        salida.append(BarraTornado(v, base, bajo, alto, van_con(p, v, bajo), van_con(p, v, alto), van_base))
    return sorted(salida, key=lambda b: -b.amplitud)
