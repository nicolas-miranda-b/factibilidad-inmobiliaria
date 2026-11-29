"""Línea base: la regla de la incidencia del terreno y la cadena que explica la diferencia."""

from __future__ import annotations

from dataclasses import replace

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import Parametros
from inmobiliario.flujos import flujos


def test_la_regla_es_una_fraccion_de_las_ventas(resultado: Resultado) -> None:
    lb = resultado.linea_base
    assert lb.precio_regla == pytest.approx(lb.incidencia * resultado.base.indicadores.ingresos)
    assert lb.incidencia == resultado.caso.analisis.incidencia_regla


def test_la_cadena_termina_en_el_precio_del_modelo(resultado: Resultado) -> None:
    lb = resultado.linea_base
    assert [p.clave for p in lb.cadena] == ["sin_tiempo", "tiempo", "absorcion", "deuda"]
    assert lb.cadena[0].precio + sum(p.cambio for p in lb.cadena[1:]) == pytest.approx(lb.precio_modelo)
    assert lb.precio_modelo == pytest.approx(resultado.precio_maximo.precio)


def test_sin_costo_del_tiempo_la_utilidad_es_cero(parametros: Parametros, resultado: Resultado) -> None:
    primero = resultado.linea_base.cadena[0]
    q = replace(parametros, tasa_exigida=0.0, absorcion=float(parametros.unidades), credito_pct=0.0)
    f = flujos(replace(q, precio_terreno=primero.precio))
    assert f.indicadores.utilidad == pytest.approx(0.0, abs=0.01)
    assert sum(f.flujo_capital) == pytest.approx(0.0, abs=0.01)


def test_el_tiempo_y_la_absorcion_bajan_el_precio_y_la_deuda_lo_sube(resultado: Resultado) -> None:
    pasos = {p.clave: p for p in resultado.linea_base.cadena}
    assert pasos["tiempo"].cambio < 0
    assert pasos["absorcion"].cambio < 0
    assert pasos["deuda"].cambio > 0


def test_pagar_lo_de_la_regla_rinde_menos_que_lo_exigido(parametros: Parametros, resultado: Resultado) -> None:
    lb = resultado.linea_base
    assert lb.van_regla < 0
    assert lb.tir_capital_regla is not None
    assert lb.tir_capital_regla < parametros.tasa_exigida
    assert lb.diferencia == pytest.approx(lb.precio_regla - lb.precio_modelo)


def test_mes_medio_de_cobro(resultado: Resultado) -> None:
    f = resultado.base
    lb = resultado.linea_base
    assert resultado.caso.parametros.mes_inicio_preventa < lb.mes_cobro_medio < f.indicadores.mes_cierre
    assert 0 < lb.descuento_cobro_medio < 1
