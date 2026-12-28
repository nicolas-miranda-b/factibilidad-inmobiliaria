"""Precio máximo del terreno: con él, el VAN del capital da 0 a la tasa exigida."""

from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import ESCENARIOS, Parametros
from inmobiliario.flujos import TOLERANCIA_VAN, flujos, precio_maximo_terreno
from inmobiliario.sensibilidad import aplicar
from inmobiliario.validacion import CASO_B, PRECIO_MAXIMO_B


def _van_con(p: Parametros, precio: float) -> float:
    return flujos(replace(p, precio_terreno=precio)).indicadores.van


def test_con_el_precio_maximo_el_van_da_cero(parametros: Parametros) -> None:
    pm = precio_maximo_terreno(parametros)
    assert pm.metodo == "cerrado"
    assert abs(_van_con(parametros, pm.precio)) <= TOLERANCIA_VAN
    tir = flujos(replace(parametros, precio_terreno=pm.precio)).indicadores.tir_capital
    assert tir == pytest.approx(parametros.tasa_exigida, abs=1e-9)
    # Un dólar más y el VAN es negativo; un dólar menos, positivo.
    assert _van_con(parametros, pm.precio + 1) < 0 < _van_con(parametros, pm.precio - 1)


@pytest.mark.parametrize("escenario", ESCENARIOS, ids=[e.clave for e in ESCENARIOS])
def test_en_cada_escenario_el_van_da_cero(parametros: Parametros, escenario: object) -> None:
    q = aplicar(parametros, escenario)  # type: ignore[arg-type]
    pm = precio_maximo_terreno(q)
    assert abs(_van_con(q, pm.precio)) <= TOLERANCIA_VAN


def test_la_biseccion_cuando_la_utilidad_cambia_de_signo(parametros: Parametros) -> None:
    pesimista = next(e for e in ESCENARIOS if e.clave == "pesimista")
    q = aplicar(parametros, pesimista)
    pm = precio_maximo_terreno(q)
    assert pm.metodo == "biseccion"
    assert abs(_van_con(q, pm.precio)) <= TOLERANCIA_VAN
    assert pm.precio < 0  # ni regalado alcanza
    # La recta de la fórmula cerrada da otro número: el VAN es lineal por tramos.
    ind = flujos(q).indicadores
    assert ind.utilidad < 0 < flujos(replace(q, precio_terreno=pm.precio)).indicadores.utilidad


def test_el_van_es_lineal_en_el_precio_del_terreno(parametros: Parametros) -> None:
    """Mientras la utilidad es positiva, la pendiente es −(1 + g)(1 − IUE · d), d = (1 + r)^−cierre."""
    ind = flujos(parametros).indicadores
    r = (1 + parametros.tasa_exigida) ** (1 / 12) - 1
    pendiente = -(1 + parametros.gastos_compra_pct) * (1 - parametros.iue * (1 + r) ** -ind.mes_cierre)
    for precio in (0.0, 300_000.0, 900_000.0):
        esperado = ind.van + pendiente * (precio - parametros.precio_terreno)
        assert _van_con(parametros, precio) == pytest.approx(esperado, abs=1e-6)


def test_el_credito_no_depende_del_terreno(parametros: Parametros) -> None:
    a, b = flujos(parametros), flujos(replace(parametros, precio_terreno=2_000_000.0))
    assert a.desembolsos == b.desembolsos
    assert a.repagos == b.repagos
    assert a.intereses == b.intereses


def test_caso_b_a_mano() -> None:
    assert precio_maximo_terreno(CASO_B).precio == pytest.approx(PRECIO_MAXIMO_B, abs=1e-9)


def test_baja_con_la_tasa_exigida(resultado: Resultado) -> None:
    curva = resultado.linea_base.curva
    for serie in ("con_credito", "sin_credito", "absorcion_lenta"):
        valores = [getattr(c, serie) for c in curva]
        assert all(b < a for a, b in itertools.pairwise(valores)), serie
    base = next(c for c in curva if c.tasa == pytest.approx(0.20))
    assert base.con_credito == pytest.approx(resultado.precio_maximo.precio)


def test_sin_credito_es_el_flujo_del_proyecto(parametros: Parametros, resultado: Resultado) -> None:
    sin = replace(parametros, credito_pct=0.0)
    f = flujos(sin)
    assert f.flujo_capital == pytest.approx(f.flujo_proyecto)
    assert resultado.precio_maximo_sin_credito.precio == pytest.approx(precio_maximo_terreno(sin).precio)


def test_la_respuesta_del_readme(resultado: Resultado, parametros: Parametros) -> None:
    """El caso base: al precio pedido no conviene, porque pasa el máximo, y la regla paga todavía más."""
    assert not resultado.conviene
    assert resultado.precio_maximo.precio < parametros.precio_terreno
    assert resultado.holgura == pytest.approx(resultado.precio_maximo.precio - parametros.precio_terreno)
    assert resultado.linea_base.precio_regla > resultado.precio_maximo.precio


def test_los_costos_agregados_dan_vuelta_el_veredicto(resultado: Resultado, parametros: Parametros) -> None:
    """La cadena va del precio sin los tres costos (el del caso anterior) al del modelo, de a uno."""
    pasos = resultado.costos_agregados
    claves = ["imprevistos_pct", "supervision_pct", "gastos_compra_pct"]
    assert [x.clave for x in pasos] == ["sin_costos_agregados", *claves]
    sin = replace(parametros, imprevistos_pct=0.0, supervision_pct=0.0, gastos_compra_pct=0.0)
    assert pasos[0].precio == precio_maximo_terreno(sin).precio == pytest.approx(820_667.27, abs=0.01)
    assert pasos[-1].precio == pytest.approx(resultado.precio_maximo.precio)
    assert all(x.cambio < 0 for x in pasos[1:])
    assert flujos(sin).indicadores.van > 0 > resultado.base.indicadores.van
