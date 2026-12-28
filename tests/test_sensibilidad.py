"""Escenarios, quiebres y tornado."""

from __future__ import annotations

from dataclasses import replace

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import VARIABLES, Parametros
from inmobiliario.flujos import TOLERANCIA_VAN, flujos
from inmobiliario.sensibilidad import aplicar, con_valor, quiebres, van_con


def test_precio_y_costo_se_mueven_lo_mismo_en_el_tornado(resultado: Resultado) -> None:
    """Para que «lo que más mueve el VAN» no salga de darle a una variable un rango más ancho."""
    variables = {b.variable.clave: b.variable for b in resultado.tornado}
    precio, costo = variables["precio_m2"], variables["costo_obra_m2"]
    assert precio.relativo
    assert costo.relativo
    assert precio.rango == costo.rango


def test_los_escenarios_aplican_sus_cambios(parametros: Parametros, resultado: Resultado) -> None:
    for e in resultado.escenarios:
        q = aplicar(parametros, e.escenario)
        assert e.parametros == q
        assert q.precio_m2 == pytest.approx(parametros.precio_m2 * e.escenario.precio)
        assert q.absorcion == pytest.approx(parametros.absorcion * e.escenario.absorcion)
        assert q.costo_obra_m2 == pytest.approx(parametros.costo_obra_m2 * e.escenario.costo_obra)
        assert q.tasa_credito == pytest.approx(parametros.tasa_credito + e.escenario.tasa_credito_pp)
        assert e.van == flujos(q).indicadores.van
        assert e.conviene == (e.van >= 0)


def test_cada_escenario_adverso_baja_el_van(resultado: Resultado) -> None:
    base = resultado.base.indicadores.van
    for e in resultado.escenarios:
        assert e.van < base, e.escenario.clave
    pesimista = resultado.escenario("pesimista")
    assert pesimista.van == min(e.van for e in resultado.escenarios)


@pytest.mark.parametrize("conviene", [False, True])
def test_en_cada_quiebre_el_van_cruza_cero(conviene: bool, parametros: Parametros, resultado: Resultado) -> None:
    """Al precio pedido (no conviene: se busca lo que haría falta) y a uno menor (conviene: qué lo rechaza)."""
    if conviene:
        parametros = replace(parametros, precio_terreno=300_000.0)
        lista = quiebres(parametros, VARIABLES, resultado.caso.analisis.pasos_quiebre)
    else:
        lista = list(resultado.quiebres)
    signo = 1 if conviene else -1  # el del VAN del caso base
    assert signo * flujos(parametros).indicadores.van > 0
    for q in lista:
        v = q.variable
        assert q.valor is not None, v.clave
        assert q.favorable != conviene
        # Hacia lo adverso si conviene; hacia lo favorable si no.
        assert (q.valor - q.base) * v.sentido * signo > 0, v.clave
        if v.entera:
            assert signo * van_con(parametros, v, q.valor) <= 0
            assert signo * van_con(parametros, v, q.valor - signo * v.sentido) >= 0
        else:
            # A la escala de la variable, el VAN en el quiebre es 0 (lo que queda es la bisección).
            assert abs(van_con(parametros, v, q.valor)) < 1.0, v.clave
            paso = abs(q.base) * 1e-4
            assert (
                van_con(parametros, v, q.valor + v.sentido * paso)
                < 0
                < van_con(parametros, v, q.valor - v.sentido * paso)
            )
        # Es el primer cruce: entre la base y el quiebre el VAN no cambia de signo.
        for k in range(1, 20):
            intermedio = q.base + (q.valor - q.base) * k / 20
            if v.entera:
                intermedio = round(intermedio)
                if intermedio == q.valor:
                    continue
            assert signo * van_con(parametros, v, intermedio) >= -TOLERANCIA_VAN, (v.clave, intermedio)


def test_el_quiebre_de_la_tasa_exigida_es_la_tir(resultado: Resultado) -> None:
    q = next(q for q in resultado.quiebres if q.variable.clave == "tasa_exigida")
    assert q.valor == pytest.approx(resultado.base.indicadores.tir_capital, abs=1e-7)


def test_el_equilibrio_es_el_quiebre_del_precio(resultado: Resultado) -> None:
    q = next(q for q in resultado.quiebres if q.variable.clave == "precio_m2")
    assert resultado.equilibrio.valor == q.valor
    assert resultado.equilibrio.cambio_relativo is not None
    # Si al precio pedido no conviene, el equilibrio pide vender más caro; si conviene, aguanta una baja.
    assert (resultado.equilibrio.cambio_relativo > 0) == (not resultado.conviene)


def test_quiebres_ordenados_del_mas_cercano_al_mas_lejano(resultado: Resultado) -> None:
    cambios = [abs(q.cambio_relativo) for q in resultado.quiebres if q.cambio_relativo is not None]
    assert cambios == sorted(cambios)
    assert {q.variable.clave for q in resultado.quiebres} == {v.clave for v in resultado.caso.analisis.variables}


def test_tornado(parametros: Parametros, resultado: Resultado) -> None:
    amplitudes = [b.amplitud for b in resultado.tornado]
    assert amplitudes == sorted(amplitudes, reverse=True)
    for b in resultado.tornado:
        assert b.van_base == resultado.base.indicadores.van
        assert b.van_bajo == van_con(parametros, b.variable, b.bajo)
        # El valor adverso baja el VAN; el favorable lo sube.
        adverso, favorable = (b.van_bajo, b.van_alto) if b.variable.sentido < 0 else (b.van_alto, b.van_bajo)
        assert adverso < b.van_base < favorable, b.variable.clave


def test_las_variables_de_meses_quedan_enteras(parametros: Parametros, resultado: Resultado) -> None:
    for v in resultado.caso.analisis.variables:
        if v.entera:
            q = con_valor(parametros, v, getattr(parametros, v.clave) + 2.4)
            assert isinstance(getattr(q, v.clave), int)
