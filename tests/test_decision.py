"""Mapa de decisión, estructura de capital y cascada del precio máximo."""

from __future__ import annotations

from dataclasses import replace

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import Parametros
from inmobiliario.decision import cambio_de_precio_de_equilibrio
from inmobiliario.flujos import flujos, precio_maximo_terreno


def test_la_frontera_deja_el_van_en_cero(resultado: Resultado, parametros: Parametros) -> None:
    for costo, precio in resultado.mapa.frontera:
        assert precio is not None
        q = replace(
            parametros,
            precio_m2=parametros.precio_m2 * (1 + precio),
            costo_obra_m2=parametros.costo_obra_m2 * (1 + costo),
        )
        assert abs(flujos(q).indicadores.van) < 1.0
    # Más costo pide más precio de venta para empatar.
    precios = [x for _, x in resultado.mapa.frontera if x is not None]
    assert precios == sorted(precios)


def test_la_frontera_cruza_los_quiebres(resultado: Resultado, parametros: Parametros) -> None:
    """Con el costo del caso base, la frontera es el precio de equilibrio; con el precio base, el quiebre del costo."""
    assert resultado.mapa.precio_de_equilibrio(0.0) == pytest.approx(resultado.equilibrio.cambio_relativo, abs=1e-6)
    costo = next(q for q in resultado.quiebres if q.variable.clave == "costo_obra_m2")
    assert costo.cambio_relativo is not None
    assert cambio_de_precio_de_equilibrio(parametros, costo.cambio_relativo) == pytest.approx(0.0, abs=1e-6)


def test_el_mapa_pasa_por_el_caso_base(resultado: Resultado) -> None:
    m = resultado.mapa
    i, j = m.costos.index(0.0), m.precios.index(0.0)
    assert m.precio_maximo[i][j] == pytest.approx(resultado.precio_maximo.precio, abs=0.05)
    assert m.van[i][j] == pytest.approx(resultado.base.indicadores.van, abs=1e-6)
    # El precio máximo sube con el precio de venta y baja con el costo de obra.
    for fila in m.precio_maximo:
        assert list(fila) == sorted(fila)
    for columna in zip(*m.precio_maximo, strict=True):
        assert list(columna) == sorted(columna, reverse=True)


def test_estructura_de_capital(resultado: Resultado, parametros: Parametros) -> None:
    c = resultado.capital
    base = c.punto(parametros.tasa_credito, parametros.credito_pct)
    assert base.precio_maximo == pytest.approx(resultado.precio_maximo.precio, abs=0.05)
    sin = [x.precio_maximo for x in c.puntos if x.credito_pct == 0]
    assert sin == pytest.approx([resultado.precio_maximo_sin_credito.precio] * len(sin), abs=0.05)
    # La tasa de indiferencia: con ella, el crédito del caso deja el precio máximo igual que sin crédito.
    assert c.tasa_indiferencia is not None
    con = precio_maximo_terreno(replace(parametros, tasa_credito=c.tasa_indiferencia)).precio
    assert con == pytest.approx(resultado.precio_maximo_sin_credito.precio, abs=1.0)
    # Más barato que esa tasa, más crédito sube el precio máximo; más caro, lo baja.
    for tasa in resultado.caso.analisis.riesgo.capital_tasas:
        precios = [x.precio_maximo for x in c.puntos if x.tasa_credito == tasa]
        assert precios == (sorted(precios) if tasa < c.tasa_indiferencia else sorted(precios, reverse=True))


def test_riesgo_del_credito_repite_las_corridas(resultado: Resultado) -> None:
    """Con el crédito del caso, las corridas repetidas dan el mismo VAN que en el Monte Carlo."""
    nivel = next(x for x in resultado.capital.riesgo if x.credito_pct == resultado.caso.parametros.credito_pct)
    corridas = resultado.riesgo.corridas[: nivel.corridas]
    assert nivel.van_medio == pytest.approx(sum(c.van for c in corridas) / len(corridas))
    assert nivel.prob_van_negativo == sum(c.van < 0 for c in corridas) / len(corridas)
    # Más crédito, menos capital puesto.
    exposiciones = [x.exposicion_mediana for x in resultado.capital.riesgo]
    assert exposiciones == sorted(exposiciones, reverse=True)


def test_la_cascada_suma_el_precio_maximo(resultado: Resultado) -> None:
    tramos = resultado.cascada
    assert sum(t.valor for t in tramos) == pytest.approx(resultado.precio_maximo.precio, abs=0.05)
    assert tramos[0].valor == pytest.approx(resultado.base.indicadores.ingresos)
    assert {t.clave for t in tramos} == {
        "ventas",
        "tiempo",
        "compra",
        "obra",
        "adicionales",
        "proyecto",
        "comercial",
        "gastos",
        "it",
        "credito",
        "iue",
    }
    # El crédito suma (es más barato que el capital) y todo lo demás, salvo las ventas, resta.
    for t in tramos[1:]:
        assert (t.valor > 0) == (t.clave == "credito"), t.clave
