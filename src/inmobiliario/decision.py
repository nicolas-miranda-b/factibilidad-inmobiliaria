"""Tres vistas de la decisión que no dependen de una variable a la vez.

* **Mapa de decisión** (:func:`mapa_decision`): el precio máximo del terreno en una grilla de precio
  de venta × costo de obra, y la **frontera** donde el VAN del capital al precio pedido cruza cero.
  Los quiebres dicen cuánto aguanta cada variable sola; el mapa, cuánto aguantan las dos juntas.
* **Estructura de capital** (:func:`estructura_capital`): el precio máximo según cuánto crédito se
  toma y a qué tasa, la tasa con la que el crédito deja de sumar, y cuánto riesgo agrega cada nivel
  de deuda (con las corridas del Monte Carlo).
* **Cascada del precio máximo** (:func:`cascada`): de dónde sale el precio máximo, componente por
  componente, en valor presente a la tasa exigida. Suma exacta: es el VAN del capital con el
  terreno a ese precio, que da cero.

Todo es determinista y en Python puro, como el resto del modelo.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from inmobiliario.config import Parametros, SupuestosRiesgo
from inmobiliario.flujos import ITERACIONES, flujos, tasa_mensual
from inmobiliario.riesgo import COLA, Riesgo, con_cambios, cuantil, media, precio_maximo_por_tramos

# --------------------------------------------------------------------------- #
# Mapa de decisión
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Mapa:
    """Precio máximo del terreno y VAN al precio pedido en la grilla precio × costo (cambios relativos)."""

    precios: tuple[float, ...]  # cambios del precio de venta contra el caso base (columnas)
    costos: tuple[float, ...]  # cambios del costo de obra (filas)
    precio_maximo: tuple[tuple[float, ...], ...]  # [fila de costo][columna de precio], USD
    van: tuple[tuple[float, ...], ...]  # al precio pedido, USD
    # Frontera VAN = 0 al precio pedido: para cada costo de la grilla, el cambio de precio de venta que
    # deja el VAN en cero (None si no cruza entre −50 % y +50 %).
    frontera: tuple[tuple[float, float | None], ...]

    def precio_de_equilibrio(self, costo: float) -> float | None:
        return next(x for c, x in self.frontera if c == costo)


def _con_precio_y_costo(p: Parametros, precio: float, costo: float) -> Parametros:
    return replace(p, precio_m2=p.precio_m2 * (1 + precio), costo_obra_m2=p.costo_obra_m2 * (1 + costo))


def _van(p: Parametros) -> float:
    return flujos(p, calcular_tir=False).indicadores.van


def cambio_de_precio_de_equilibrio(p: Parametros, costo: float) -> float | None:
    """El cambio del precio de venta que deja el VAN en cero con el costo de obra movido ``costo``.

    El VAN sube con el precio de venta; se biseca entre −50 % y +50 % (None si no cruza ahí).
    """
    bajo, alto = -0.5, 0.5
    if _van(_con_precio_y_costo(p, bajo, costo)) > 0 or _van(_con_precio_y_costo(p, alto, costo)) < 0:
        return None
    for _ in range(ITERACIONES // 2):  # 50 bisecciones: 1e-15 de cambio relativo
        medio = (bajo + alto) / 2
        if _van(_con_precio_y_costo(p, medio, costo)) > 0:
            alto = medio
        else:
            bajo = medio
    return (bajo + alto) / 2


def mapa_decision(p: Parametros, s: SupuestosRiesgo) -> Mapa:
    precio_maximo, van = [], []
    for costo in s.mapa_costo:
        fila_pm, fila_van = [], []
        for precio in s.mapa_precio:
            q = _con_precio_y_costo(p, precio, costo)
            f = flujos(q, calcular_tir=False)
            fila_pm.append(precio_maximo_por_tramos(q, f))
            fila_van.append(f.indicadores.van)
        precio_maximo.append(tuple(fila_pm))
        van.append(tuple(fila_van))
    return Mapa(
        precios=s.mapa_precio,
        costos=s.mapa_costo,
        precio_maximo=tuple(precio_maximo),
        van=tuple(van),
        frontera=tuple((c, cambio_de_precio_de_equilibrio(p, c)) for c in s.mapa_costo),
    )


# --------------------------------------------------------------------------- #
# Estructura de capital
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class PuntoCapital:
    tasa_credito: float
    credito_pct: float
    precio_maximo: float  # USD, con la tasa exigida del caso
    van: float  # al precio pedido
    exposicion: float  # capital propio máximo puesto a la vez, al precio pedido


@dataclass(frozen=True)
class RiesgoCapital:
    """Las mismas corridas del Monte Carlo, repetidas con otro nivel de crédito."""

    credito_pct: float
    corridas: int
    van_medio: float
    prob_van_negativo: float
    valor_en_riesgo: float  # cuantil COLA del VAN
    exposicion_mediana: float


@dataclass(frozen=True)
class EstructuraCapital:
    puntos: tuple[PuntoCapital, ...]  # tasa × crédito, en el orden de los supuestos
    # La tasa del crédito con la que tomar el crédito del caso base deja el precio máximo igual que sin
    # crédito: por debajo, el crédito suma; por encima, resta (None si no cruza entre 0 % y 100 %).
    tasa_indiferencia: float | None
    riesgo: tuple[RiesgoCapital, ...]

    def punto(self, tasa: float, credito: float) -> PuntoCapital:
        return next(x for x in self.puntos if x.tasa_credito == tasa and x.credito_pct == credito)


def _precio_maximo(p: Parametros) -> float:
    return precio_maximo_por_tramos(p, flujos(p, calcular_tir=False))


def tasa_de_indiferencia(p: Parametros) -> float | None:
    """La tasa del crédito con que el crédito del caso (``credito_pct``) no cambia el precio máximo."""
    sin = _precio_maximo(replace(p, credito_pct=0.0))

    def ventaja(tasa: float) -> float:
        return _precio_maximo(replace(p, tasa_credito=tasa)) - sin

    bajo, alto = 0.0, 1.0
    if p.credito_pct == 0 or ventaja(bajo) <= 0 or ventaja(alto) >= 0:
        return None
    for _ in range(ITERACIONES // 2):
        medio = (bajo + alto) / 2
        if ventaja(medio) > 0:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


def estructura_capital(p: Parametros, s: SupuestosRiesgo, riesgo: Riesgo) -> EstructuraCapital:
    puntos = []
    for tasa in s.capital_tasas:
        for credito in s.capital_credito:
            q = replace(p, tasa_credito=tasa, credito_pct=credito)
            f = flujos(q, calcular_tir=False)
            i = f.indicadores
            puntos.append(PuntoCapital(tasa, credito, precio_maximo_por_tramos(q, f), i.van, i.exposicion_capital))
    corridas = riesgo.corridas[: s.capital_corridas]
    niveles = []
    for credito in s.capital_riesgo:
        q = replace(p, credito_pct=credito)
        indicadores = [flujos(con_cambios(q, s.inciertas, c.cambios), calcular_tir=False).indicadores for c in corridas]
        vanes = sorted(i.van for i in indicadores)
        niveles.append(
            RiesgoCapital(
                credito_pct=credito,
                corridas=len(corridas),
                van_medio=media(vanes),
                prob_van_negativo=sum(v < 0 for v in vanes) / len(vanes),
                valor_en_riesgo=cuantil(vanes, COLA),
                exposicion_mediana=cuantil(sorted(i.exposicion_capital for i in indicadores), 0.5),
            )
        )
    return EstructuraCapital(tuple(puntos), tasa_de_indiferencia(p), tuple(niveles))


# --------------------------------------------------------------------------- #
# Cascada del precio máximo
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Tramo:
    clave: str
    nombre: str
    valor: float  # USD de hoy (mes 0) a la tasa exigida; con signo


# Los componentes del flujo del capital (sin el terreno), agrupados para la cascada.
GRUPOS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("compra", "Gastos de compra del lote", ("gastos_compra",)),
    ("obra", "Obra", ("construccion",)),
    ("adicionales", "Imprevistos y supervisión", ("imprevistos", "supervision")),
    ("proyecto", "Proyecto y permisos", ("proyecto",)),
    ("comercial", "Comisiones y marketing", ("comisiones", "marketing")),
    ("gastos", "Gastos generales", ("gastos_generales",)),
    ("it", "IT", ("it",)),
    ("credito", "Crédito constructor (neto)", ("desembolsos", "intereses_pagados", "repagos")),
    ("iue", "IUE", ("iue",)),
)


def cascada(p: Parametros, precio_maximo: float) -> tuple[Tramo, ...]:
    """Del total de ventas al precio máximo del terreno, en valor presente a la tasa exigida.

    El primer tramo son las ventas sin descontar; el segundo, lo que se pierde por cobrarlas con el
    tiempo (su valor presente menos el nominal); después, cada grupo de costos en valor presente.
    Con el terreno al precio máximo el VAN del capital es cero, así que la suma da ese precio.
    """
    f = flujos(replace(p, precio_terreno=precio_maximo), calcular_tir=False)
    r = tasa_mensual(p.tasa_exigida)

    def actual(series: Sequence[str]) -> float:
        valores: list[list[float]] = [getattr(f, serie) for serie in series]
        return sum(sum(v[t] for v in valores) / (1 + r) ** t for t in f.meses)

    nominal = sum(f.anticipos) + sum(f.cuotas) + sum(f.escrituras)
    cobros = actual(("anticipos", "cuotas", "escrituras"))
    tramos = [
        Tramo("ventas", "Ventas (sin descontar)", nominal),
        Tramo("tiempo", "Cobrarlas con el tiempo", cobros - nominal),
    ]
    tramos += [Tramo(clave, nombre, actual(series)) for clave, nombre, series in GRUPOS]
    return tuple(tramos)
