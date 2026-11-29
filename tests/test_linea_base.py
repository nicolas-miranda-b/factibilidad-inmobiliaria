"""Línea base: la regla de la incidencia del terreno y la cadena que explica la diferencia."""

from __future__ import annotations

from dataclasses import replace

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import Parametros
from inmobiliario.flujos import flujos, precio_maximo_terreno
from inmobiliario.linea_base import mes_medio_de_cobro, tasa_sin_ventaja_del_credito, venta_inmediata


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


def test_mes_medio_de_cobro_es_el_del_paso_del_tiempo(parametros: Parametros, resultado: Resultado) -> None:
    """La viñeta «El tiempo» explica el paso de la venta inmediata: el mes medio es el de esa variante."""
    lb = resultado.linea_base
    f = flujos(venta_inmediata(parametros))
    assert lb.mes_cobro_medio == pytest.approx(mes_medio_de_cobro(f))
    assert parametros.mes_inicio_preventa < lb.mes_cobro_medio < f.indicadores.mes_entrega
    assert lb.mes_cobro_medio < mes_medio_de_cobro(resultado.base)  # el caso base cobra más tarde
    assert lb.descuento_cobro_medio == pytest.approx((1 + parametros.tasa_exigida) ** (-lb.mes_cobro_medio / 12))


def test_el_paso_de_la_absorcion_trae_la_mezcla_de_precios(parametros: Parametros, resultado: Resultado) -> None:
    """A ritmo lento parte se firma después de la entrega, sin descuento: las ventas suben."""
    lb = resultado.linea_base
    pasos = {p.clave: p for p in lb.cadena}
    assert lb.ventas_venta_inmediata == pytest.approx(
        parametros.precio_m2 * parametros.m2_vendibles * (1 - parametros.descuento_preventa)
    )
    assert lb.ventas > lb.ventas_venta_inmediata
    # Sin descuento no hay mezcla: el paso solo mide el ritmo, y resta más.
    assert lb.absorcion_sin_descuento < pasos["absorcion"].cambio < 0
    sin_descuento = replace(parametros, descuento_preventa=0.0)
    assert flujos(replace(sin_descuento, credito_pct=0.0)).indicadores.ingresos == pytest.approx(
        flujos(venta_inmediata(sin_descuento)).indicadores.ingresos
    )


def test_tasa_sin_ventaja_del_credito(parametros: Parametros, resultado: Resultado) -> None:
    """Exigiéndole esa tasa al capital con crédito, el precio máximo es el de sin crédito a la tasa del caso."""
    tasa = resultado.linea_base.tasa_sin_ventaja_del_credito
    assert tasa is not None
    assert parametros.tasa_exigida < tasa
    con_esa_tasa = precio_maximo_terreno(replace(parametros, tasa_exigida=tasa)).precio
    assert con_esa_tasa == pytest.approx(resultado.precio_maximo_sin_credito.precio, abs=0.01)


def test_tasa_sin_ventaja_es_none_si_el_credito_no_suma(parametros: Parametros) -> None:
    """Con un crédito más caro que el capital, no hay tasa más alta que borre una ventaja que no existe."""
    assert tasa_sin_ventaja_del_credito(replace(parametros, tasa_credito=0.60)) is None
