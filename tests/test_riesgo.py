"""Monte Carlo: el sorteo (hipercubo latino, cópula, triangulares), el precio máximo cerrado y los resúmenes."""

from __future__ import annotations

import math
import random
from dataclasses import replace

import pytest

from inmobiliario.config import ESCENARIOS, Escenario, Incierta, Parametros, SupuestosRiesgo
from inmobiliario.flujos import flujos, precio_maximo_terreno
from inmobiliario.riesgo import (
    Riesgo,
    cholesky,
    con_cambios,
    cuantil,
    hipercubo_latino,
    matriz_correlaciones,
    precio_maximo_por_tramos,
    simular,
    sortear,
    triangular_acumulada,
    triangular_inversa,
)
from inmobiliario.sensibilidad import aplicar

# Una simulación chica para las pruebas: las cifras del README salen de la grande (SupuestosRiesgo()).
CHICA = SupuestosRiesgo(replicas=4, replicas_variantes=2, por_replica=250)


@pytest.fixture(scope="module")
def chica(parametros: Parametros) -> Riesgo:
    return simular(parametros, CHICA, ESCENARIOS)


def _rangos(valores: list[float]) -> list[float]:
    orden = sorted(range(len(valores)), key=lambda k: valores[k])
    rangos = [0.0] * len(valores)
    for r, k in enumerate(orden):
        rangos[k] = float(r)
    return rangos


def _pearson(x: list[float], y: list[float]) -> float:
    mx, my = sum(x) / len(x), sum(y) / len(y)
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    return cov / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def test_cholesky_reconstruye_la_matriz() -> None:
    matriz = matriz_correlaciones(SupuestosRiesgo())
    ele = cholesky(matriz)
    n = len(matriz)
    for i in range(n):
        for j in range(n):
            assert math.fsum(ele[i][k] * ele[j][k] for k in range(n)) == pytest.approx(matriz[i][j], abs=1e-12)
    with pytest.raises(ValueError, match="definida positiva"):
        cholesky([[1.0, 0.9, 0.9], [0.9, 1.0, -0.9], [0.9, -0.9, 1.0]])


@pytest.mark.parametrize(("minimo", "maximo"), [(-0.2, 0.2), (-0.15, 0.10), (-2.0, 10.0)])
def test_triangular_inversa_y_acumulada_son_inversas(minimo: float, maximo: float) -> None:
    for k in range(1, 100):
        u = k / 100
        assert triangular_acumulada(triangular_inversa(u, minimo, maximo), minimo, maximo) == pytest.approx(u)
    assert triangular_inversa(0.0, minimo, maximo) == pytest.approx(minimo)
    assert triangular_inversa(1.0, minimo, maximo) == pytest.approx(maximo)
    # La moda (el caso base) deja abajo la fracción (moda − mínimo) / (máximo − mínimo).
    assert triangular_acumulada(0.0, minimo, maximo) == pytest.approx(-minimo / (maximo - minimo))


def test_hipercubo_latino_un_punto_por_estrato() -> None:
    n, k = 200, 5
    puntos = hipercubo_latino(n, k, random.Random(1))
    for d in range(k):
        assert sorted(math.floor(x[d] * n) for x in puntos) == list(range(n))


def test_sin_correlaciones_cada_variable_es_su_triangular() -> None:
    """Sin cópula, el hipercubo deja exactamente un sorteo por estrato de la triangular."""
    s = SupuestosRiesgo()
    n = 400
    sorteos = sortear(s, n, random.Random(7), correlacionadas=False)
    for k, v in enumerate(s.inciertas):
        if v.entera:
            continue
        valores = sorted(x[k] for x in sorteos)
        for i, x in enumerate(valores):
            assert i / n - 1e-6 <= triangular_acumulada(x, v.minimo, v.maximo) <= (i + 1) / n + 1e-6


def test_la_copula_da_las_correlaciones_pedidas() -> None:
    """Correlación de rangos de una cópula gaussiana con correlación r: (6/π)·asin(r/2)."""
    s = SupuestosRiesgo()
    claves = [v.clave for v in s.inciertas]
    sorteos = sortear(s, 4_000, random.Random(3))
    columnas = [_rangos([x[k] for x in sorteos]) for k in range(len(claves))]
    pares = {(a, b): r for a, b, r in s.correlaciones}
    for i in range(len(claves)):
        for j in range(i + 1, len(claves)):
            if claves[i] == "meses_obra" or claves[j] == "meses_obra":
                continue  # en meses enteros hay empates: la correlación de rangos se achica
            r = pares.get((claves[i], claves[j]), pares.get((claves[j], claves[i]), 0.0))
            esperada = 6 / math.pi * math.asin(r / 2)
            assert _pearson(columnas[i], columnas[j]) == pytest.approx(esperada, abs=0.04), (claves[i], claves[j])


def test_con_cambios_mueve_cada_variable_en_su_unidad(parametros: Parametros) -> None:
    inciertas = (
        Incierta("precio_m2", "Precio", -0.2, 0.2, True),
        Incierta("meses_obra", "Plazo", -8.0, 8.0, False, entera=True),
        Incierta("tasa_credito", "Tasa", -0.06, 0.06, False),
    )
    q = con_cambios(parametros, inciertas, (-0.1, 3.0, 0.02))
    assert q.precio_m2 == pytest.approx(parametros.precio_m2 * 0.9)
    assert q.meses_obra == parametros.meses_obra + 3
    assert isinstance(q.meses_obra, int)
    assert q.tasa_credito == pytest.approx(parametros.tasa_credito + 0.02)


@pytest.mark.parametrize("escenario", [None, *ESCENARIOS])
def test_precio_maximo_por_tramos_es_el_del_modelo(parametros: Parametros, escenario: Escenario | None) -> None:
    """La fórmula por tramos da el mismo precio que la búsqueda del modelo, también donde biseca."""
    p = parametros if escenario is None else aplicar(parametros, escenario)
    for q in (p, replace(p, precio_terreno=0.0), replace(p, precio_terreno=2_000_000.0)):
        f = flujos(q, calcular_tir=False)
        assert precio_maximo_por_tramos(q, f) == pytest.approx(precio_maximo_terreno(q).precio, abs=0.05)


def test_cuantil_interpola_como_numpy() -> None:
    assert cuantil([0.0, 10.0], 0.25) == pytest.approx(2.5)
    assert cuantil([1.0, 2.0, 3.0, 4.0, 5.0], 0.5) == 3.0
    assert cuantil([1.0, 2.0, 3.0, 4.0], 1.0) == 4.0


def test_la_simulacion_es_determinista(parametros: Parametros, chica: Riesgo) -> None:
    otra = simular(parametros, CHICA, ESCENARIOS)
    assert [c.van for c in otra.corridas] == [c.van for c in chica.corridas]
    distinta = simular(parametros, replace(CHICA, semilla=CHICA.semilla + 10), ESCENARIOS)
    assert [c.van for c in distinta.corridas] != [c.van for c in chica.corridas]


def test_resumenes_coherentes(chica: Riesgo) -> None:
    assert chica.n == CHICA.simulaciones
    # VAN ≥ 0 si y solo si el precio máximo de la corrida alcanza el precio pedido.
    assert chica.prob_conviene(chica.precio_pedido) == pytest.approx(1 - chica.prob_van_negativo)
    assert chica.van.cuantil(0.05) == chica.valor_en_riesgo
    assert chica.cola <= chica.valor_en_riesgo
    assert sum(c for _, c in chica.histograma) == chica.n
    confianzas = [precio for _, precio in chica.confianza]
    assert confianzas == sorted(confianzas, reverse=True)  # más confianza, menos se puede pagar
    for c, precio in chica.confianza:
        assert chica.prob_conviene(precio) == pytest.approx(c, abs=1.5 / chica.n)


def test_abanico_ordenado_y_desde_el_terreno(chica: Riesgo, parametros: Parametros) -> None:
    a = chica.abanico
    for t in a.meses:
        valores = [a.cuantiles[q][t] for q in sorted(a.cuantiles)]
        assert valores == sorted(valores)
    compra = parametros.precio_terreno * (1 + parametros.gastos_compra_pct)
    assert a.cuantiles[0.5][0] == pytest.approx(-compra)
    # El mínimo de la caja acumulada de cada corrida es su exposición.
    for c in chica.corridas[:50]:
        assert -min(c.caja) == pytest.approx(c.exposicion)


def test_probabilidad_exacta_de_un_escenario_contra_las_corridas(chica: Riesgo) -> None:
    """La probabilidad de la triangular coincide con la fracción de corridas igual o peor."""
    s = chica.supuestos
    posicion = {v.clave: k for k, v in enumerate(s.inciertas)}
    e = chica.escenario("precio")
    assert e.exacta
    k = posicion["precio_m2"]
    fraccion = sum(c.cambios[k] <= e.escenario.precio - 1 for c in chica.corridas) / chica.n
    assert fraccion == pytest.approx(e.probabilidad, abs=1 / chica.n + 1e-9)
    assert not chica.escenario("pesimista").exacta


def test_variantes(chica: Riesgo) -> None:
    assert not chica.independiente.correlacionadas
    assert chica.asimetrica.correlacionadas
    # Con más para perder que para ganar, la probabilidad de no llegar a la tasa exigida sube.
    assert chica.asimetrica.prob_van_negativo > chica.prob_van_negativo
    assert chica.asimetrica.n == CHICA.replicas_variantes * CHICA.por_replica


def test_supuestos_de_riesgo_validan() -> None:
    with pytest.raises(ValueError, match="réplicas"):
        SupuestosRiesgo(replicas=1)
    with pytest.raises(ValueError, match="correlación"):
        SupuestosRiesgo(correlaciones=(("precio_m2", "otra", 0.3),))
    mala = (Incierta("precio_m2", "Precio", 0.1, 0.2, True),)
    with pytest.raises(ValueError, match="más probable"):
        SupuestosRiesgo(inciertas=mala, inciertas_asimetricas=mala, correlaciones=())
