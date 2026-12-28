"""El modelo de flujos: casos a mano, cuadre de totales, crédito y propiedades del VAN y la TIR."""

from __future__ import annotations

import itertools
import math
from dataclasses import replace
from typing import Any

import pytest

from inmobiliario.config import (
    DESCRIPCIONES,
    ESCENARIOS,
    M2_VENDIBLES,
    PRECIO_M2_PROMEDIO,
    ROTULO_TRABAJO,
    TIPOLOGIAS,
    UNIDADES,
    Escenario,
    Parametros,
)
from inmobiliario.flujos import FlujosMensuales, curva_s, flujos, tasa_mensual, tir, van
from inmobiliario.sensibilidad import aplicar
from inmobiliario.validacion import (
    CASO_A,
    CASO_B,
    COBERTURA_MINIMA_B,
    EXPOSICION_B,
    FLUJO_A,
    FLUJOS_B,
    TASA_MENSUAL_B,
    TIR_MENSUAL_A,
    VAN_B,
)

# Combinaciones que recorren otros caminos del código (para las propiedades generales).
VARIANTES: dict[str, dict[str, float | int | bool]] = {
    "base": {},
    "lenta": {"absorcion": 1.1},
    "rapida": {"absorcion": 6.0},
    "intereses_pagados": {"capitalizar_intereses": False, "tasa_credito": 0.14},
    "repago_parcial": {"repago_escrituras": 0.3, "meses_repago": 3},
    "contra_entrega": {"mes_inicio_preventa": 31},
    "sin_credito": {"credito_pct": 0.0},
    "perdida": {"precio_m2": 900.0},
    "obra_larga": {"meses_obra": 36, "meses_proyecto": 9},
}


def _caso(clave: str) -> Parametros:
    return replace(Parametros(), **VARIANTES[clave])  # type: ignore[arg-type]


def test_caso_a_tir_y_van_a_mano() -> None:
    f = flujos(CASO_A)
    assert f.flujo_capital == pytest.approx(FLUJO_A, abs=1e-9)
    assert f.indicadores.tir_capital == pytest.approx((1 + TIR_MENSUAL_A) ** 12 - 1, rel=1e-10)
    assert f.indicadores.van == pytest.approx(0.0, abs=1e-6)  # a 10 % mensual
    assert van(FLUJO_A, 0.0) == pytest.approx(331.0)


@pytest.mark.parametrize("serie", sorted(FLUJOS_B))
def test_caso_b_cada_componente_a_mano(serie: str) -> None:
    assert getattr(flujos(CASO_B), serie) == pytest.approx(FLUJOS_B[serie], abs=1e-9)


def test_caso_b_indicadores_a_mano() -> None:
    i = flujos(CASO_B).indicadores
    assert tasa_mensual(CASO_B.tasa_exigida) == pytest.approx(TASA_MENSUAL_B, abs=1e-15)
    assert i.van == pytest.approx(VAN_B, abs=1e-9)
    assert i.exposicion_capital == pytest.approx(EXPOSICION_B[0])
    assert i.mes_exposicion_capital == EXPOSICION_B[1]
    assert i.cobertura_minima == pytest.approx(COBERTURA_MINIMA_B[0])
    assert i.mes_cobertura_minima == COBERTURA_MINIMA_B[1]
    assert i.utilidad == pytest.approx(396.0 - 6.0)
    # La TIR anula el VAN del flujo escrito a mano.
    assert i.tir_capital is not None
    r = (1 + i.tir_capital) ** (1 / 12) - 1
    assert van(FLUJOS_B["flujo_capital"], r) == pytest.approx(0.0, abs=1e-7)


def test_la_mezcla_de_tipologias_da_los_parametros() -> None:
    p = Parametros()
    assert p.unidades == UNIDADES == 60
    assert p.m2_vendibles == M2_VENDIBLES == sum(t.unidades * t.m2 for t in TIPOLOGIAS)
    valor_lista = sum(t.unidades * t.m2 * t.precio_m2 for t in TIPOLOGIAS)
    assert p.precio_m2 * p.m2_vendibles == pytest.approx(valor_lista)
    assert p.precio_m2 == PRECIO_M2_PROMEDIO


def test_curva_s() -> None:
    assert curva_s(-1.0) == 0.0
    assert curva_s(0.5) == pytest.approx(0.5)
    assert curva_s(2.0) == 1.0
    pasos = [curva_s(k / 24) - curva_s((k - 1) / 24) for k in range(1, 25)]
    assert sum(pasos) == pytest.approx(1.0)
    assert max(pasos) == pytest.approx(pasos[11]) == pytest.approx(pasos[12])  # el ritmo máximo, a mitad de obra


@pytest.mark.parametrize("clave", sorted(VARIANTES))
def test_la_suma_de_flujos_cuadra_con_los_totales(clave: str) -> None:
    p = _caso(clave)
    f = flujos(p)
    i = f.indicadores
    costo_obra = p.m2_construidos * p.costo_obra_m2
    cobros = [a + c + e for a, c, e in zip(f.anticipos, f.cuotas, f.escrituras, strict=True)]
    preventa = sum(f.unidades_vendidas[t] for t in f.meses if t < i.mes_entrega)
    precio_unidad = p.precio_m2 * p.m2_vendibles / p.unidades
    ingresos = precio_unidad * (preventa * (1 - p.descuento_preventa) + (p.unidades - preventa))
    assert sum(f.unidades_vendidas) == pytest.approx(p.unidades)
    assert sum(cobros) == pytest.approx(ingresos) == pytest.approx(i.ingresos) == pytest.approx(sum(f.contratos))
    assert sum(f.construccion) == pytest.approx(-costo_obra)
    assert sum(f.proyecto) == pytest.approx(-p.proyecto_pct * costo_obra)
    assert sum(f.imprevistos) == pytest.approx(-p.imprevistos_pct * costo_obra)
    assert sum(f.supervision) == pytest.approx(-p.supervision_pct * costo_obra)
    assert f.gastos_compra[0] == sum(f.gastos_compra) == pytest.approx(-p.gastos_compra_pct * p.precio_terreno)
    assert sum(f.comisiones) == pytest.approx(-p.comision * ingresos)
    assert sum(f.it) == pytest.approx(-p.it * ingresos)
    meses_venta = i.mes_ultima_venta - p.mes_inicio_preventa + 1
    assert sum(f.marketing) == pytest.approx(-p.marketing_mes * meses_venta)
    assert sum(f.gastos_generales) == pytest.approx(-p.gastos_generales_mes * i.mes_cierre)
    costos = p.precio_terreno * (1 + p.gastos_compra_pct) + (p.comision + p.it) * ingresos
    costos += costo_obra * (1 + p.proyecto_pct + p.imprevistos_pct + p.supervision_pct)
    costos += p.marketing_mes * meses_venta + p.gastos_generales_mes * i.mes_cierre
    assert i.costo_total == pytest.approx(costos + i.intereses)
    utilidad_sin_deuda = ingresos - costos
    assert sum(f.flujo_proyecto) == pytest.approx(utilidad_sin_deuda - p.iue * max(0.0, utilidad_sin_deuda))
    assert sum(f.flujo_capital) == pytest.approx(i.utilidad - i.iue) == pytest.approx(i.utilidad_neta)
    assert i.iue == pytest.approx(p.iue * max(0.0, i.utilidad))


@pytest.mark.parametrize("clave", sorted(VARIANTES))
def test_la_deuda_no_pasa_el_tope_y_se_repaga_entera(clave: str) -> None:
    f = flujos(_caso(clave))
    i = f.indicadores
    assert max(f.saldo_deuda) <= i.tope_credito + 1e-9
    assert f.saldo_deuda[-1] == 0.0
    assert -sum(f.repagos) == pytest.approx(sum(f.desembolsos) + sum(f.intereses_capitalizados))
    assert sum(f.intereses_capitalizados) - sum(f.intereses_pagados) == pytest.approx(i.intereses)
    assert all(d >= 0 for d in f.desembolsos)
    assert all(r <= 0 for r in f.repagos)
    # Los desembolsos siguen el avance: nunca más que la parte financiada de la obra del mes.
    p = _caso(clave)
    assert all(d <= p.credito_pct * -c + 1e-9 for d, c in zip(f.desembolsos, f.construccion, strict=True))


def test_el_tope_corta_los_desembolsos_cuando_se_capitalizan_intereses(parametros: Parametros) -> None:
    f = flujos(parametros)
    i = f.indicadores
    assert i.deuda_maxima == pytest.approx(i.tope_credito)  # llega al tope
    assert sum(f.desembolsos) < i.tope_credito  # porque parte del tope son intereses


# Tasas anuales de −50 % a +60 %, también negativas. Más arriba deja de valer en algún caso: con todo
# vendido contra entrega, el IUE del último mes hace que el VAN vuelva a subir pasado el 90 %.
TASAS_MONOTONIA = [r / 100 for r in range(-50, 61, 2)]


def _van_baja_con_la_tasa(f: FlujosMensuales) -> bool:
    for flujo in (f.flujo_capital, f.flujo_proyecto):
        valores = [van(flujo, tasa_mensual(r)) for r in TASAS_MONOTONIA]
        if not all(b < a for a, b in itertools.pairwise(valores)):
            return False
    return True


@pytest.mark.parametrize("clave", sorted(set(VARIANTES) - {"perdida"}))
def test_el_van_baja_si_sube_la_tasa(clave: str) -> None:
    """Para un flujo de inversión (pone primero, recibe después). Con pérdida no tiene por qué."""
    assert _van_baja_con_la_tasa(flujos(_caso(clave)))


@pytest.mark.parametrize("escenario", [e for e in ESCENARIOS if e.clave != "pesimista"], ids=lambda e: e.clave)
def test_el_van_baja_si_sube_la_tasa_en_los_escenarios(escenario: Escenario, parametros: Parametros) -> None:
    """Los escenarios adversos del README, solos (la combinación pesimista da pérdida: ahí no tiene por qué)."""
    assert _van_baja_con_la_tasa(flujos(aplicar(parametros, escenario)))


def test_van_con_la_tasa_exigida(parametros: Parametros) -> None:
    f = flujos(parametros)
    r = (1 + parametros.tasa_exigida) ** (1 / 12) - 1
    esperado = sum(x / (1 + r) ** t for t, x in enumerate(f.flujo_capital))
    assert f.indicadores.van == pytest.approx(esperado)
    mas_cara = flujos(replace(parametros, tasa_exigida=parametros.tasa_exigida + 0.05)).indicadores.van
    assert mas_cara < f.indicadores.van


def test_la_tir_anula_el_van(parametros: Parametros) -> None:
    f = flujos(parametros)
    for flujo, tasa in ((f.flujo_capital, f.indicadores.tir_capital), (f.flujo_proyecto, f.indicadores.tir_proyecto)):
        assert tasa is not None
        assert van(flujo, (1 + tasa) ** (1 / 12) - 1) == pytest.approx(0.0, abs=1e-6)


def test_tir_sin_cambio_de_signo_es_none() -> None:
    assert tir([100.0, 50.0]) is None
    assert tir([-100.0, -50.0]) is None


def test_el_credito_sube_la_tir_del_capital_si_cuesta_menos_que_el_proyecto(parametros: Parametros) -> None:
    i = flujos(parametros).indicadores
    assert i.tir_proyecto is not None
    assert i.tir_capital is not None
    assert i.tir_proyecto > parametros.tasa_credito
    assert i.tir_capital > i.tir_proyecto
    assert i.exposicion_capital < i.exposicion_proyecto


def test_la_preventa_cobra_anticipo_cuotas_y_saldo(parametros: Parametros) -> None:
    f = flujos(parametros)
    i = f.indicadores
    p = parametros
    fin_obra = i.mes_entrega - 1
    preventa = sum(f.contratos[t] for t in f.meses if t < i.mes_entrega)
    con_obra_por_delante = sum(f.contratos[t] for t in f.meses if t < fin_obra)  # avance < 100 %
    assert sum(f.anticipos) == pytest.approx(p.anticipo * preventa)
    assert sum(f.cuotas) == pytest.approx(p.cuotas_avance * con_obra_por_delante)
    assert all(c == 0 for t, c in enumerate(f.cuotas) if t > fin_obra)
    # En la escritura: el saldo de toda la preventa, las cuotas de lo firmado el último mes de
    # obra (ya no hay avance por delante) y lo que se vende ese mismo mes, entero.
    saldo = (1 - p.anticipo - p.cuotas_avance) * preventa + p.cuotas_avance * f.contratos[fin_obra]
    assert f.escrituras[i.mes_entrega] == pytest.approx(saldo + f.contratos[i.mes_entrega])


@pytest.mark.parametrize("clave", ["imprevistos_pct", "supervision_pct", "gastos_compra_pct"])
def test_cada_costo_agregado_baja_el_van_y_no_toca_el_credito(clave: str, parametros: Parametros) -> None:
    """Los tres son supuestos editables: en 0 desaparecen de los flujos y el crédito no cambia."""
    cambio: dict[str, Any] = {clave: 0.0}
    con, sin = flujos(parametros), flujos(replace(parametros, **cambio))
    serie = clave.removesuffix("_pct")
    assert sum(getattr(con, serie)) < 0 == sum(getattr(sin, serie))
    assert con.indicadores.van < sin.indicadores.van
    assert con.desembolsos == sin.desembolsos
    assert con.saldo_deuda == sin.saldo_deuda


def test_los_costos_agregados_van_rotulados_como_supuestos_de_trabajo() -> None:
    assert "no un dato de mercado" in ROTULO_TRABAJO
    rotulados = {clave for clave, (_, _, rotulo) in DESCRIPCIONES.items() if rotulo == ROTULO_TRABAJO}
    assert rotulados == {"imprevistos_pct", "supervision_pct", "gastos_compra_pct"}


def test_sin_preventa_todo_se_cobra_contra_entrega() -> None:
    f = flujos(_caso("contra_entrega"))
    assert sum(f.anticipos) == 0.0
    assert sum(f.cuotas) == 0.0
    assert f.escrituras == pytest.approx(f.contratos)
    assert f.indicadores.unidades_preventa == 0.0


def test_absorcion_entera_no_agrega_un_mes() -> None:
    f = flujos(replace(Parametros(), absorcion=3.0))
    assert f.indicadores.mes_ultima_venta == Parametros().mes_inicio_preventa + 19
    assert f.unidades_vendidas[f.indicadores.mes_ultima_venta] == pytest.approx(3.0)
    f = flujos(replace(Parametros(), absorcion=60 / 43))
    assert f.indicadores.mes_ultima_venta - Parametros().mes_inicio_preventa + 1 == 43


def _todo(f: FlujosMensuales) -> list[object]:
    return [getattr(f, campo) for campo in f.__dataclass_fields__]


def test_determinismo(parametros: Parametros) -> None:
    assert _todo(flujos(parametros)) == _todo(flujos(parametros))


@pytest.mark.parametrize(
    "cambio",
    [
        {"absorcion": 0.0},
        {"meses_obra": 0},
        {"mes_inicio_preventa": 0},
        {"anticipo": 0.8, "cuotas_avance": 0.3},
        {"iue": 1.2},
        {"imprevistos_pct": -0.05},
        {"supervision_pct": 1.0},
        {"gastos_compra_pct": -0.01},
        {"tasa_exigida": -1.0},
        {"unidades": 0},
    ],
)
def test_parametros_invalidos(cambio: dict[str, float]) -> None:
    with pytest.raises(ValueError, match=r"."):
        replace(Parametros(), **cambio)  # type: ignore[arg-type]


def test_el_horizonte_es_mensual_y_completo(parametros: Parametros) -> None:
    f = flujos(parametros)
    n = f.indicadores.mes_cierre + 1
    assert f.meses == list(range(n))
    for campo in f.__dataclass_fields__:
        if campo not in ("meses", "indicadores"):
            assert len(getattr(f, campo)) == n, campo
    assert not math.isnan(f.indicadores.van)
