"""``export-web``: la forma del JSON, los casos de prueba del port y que todo esté documentado."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.config import DESCRIPCIONES, Parametros
from inmobiliario.flujos import flujos, precio_maximo_terreno
from inmobiliario.salidas import SERIES
from inmobiliario.web import CLAVES, casos_prueba, esperado, exportar, inmobiliario_json, problemas

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def datos(resultado: Resultado) -> dict[str, object]:
    return inmobiliario_json(resultado)


def test_claves_y_forma(datos: dict[str, object]) -> None:
    assert tuple(datos) == CLAVES
    assert problemas(datos) == []
    base = datos["base"]
    assert isinstance(base, dict)
    assert set(base) == {"meses", "flujos", "indicadores", "precio_maximo", "equilibrio"}
    assert list(base["flujos"]) == list(SERIES)


def test_parametros_son_los_de_la_funcion(datos: dict[str, object], parametros: Parametros) -> None:
    assert datos["parametros"] == asdict(parametros)
    assert Parametros(**datos["parametros"]) == parametros
    supuestos = datos["supuestos"]
    assert isinstance(supuestos, dict)
    assert [s["clave"] for s in supuestos["parametros"]] == list(DESCRIPCIONES)


def test_base_reproduce_los_flujos(datos: dict[str, object], resultado: Resultado) -> None:
    base = datos["base"]
    assert isinstance(base, dict)
    f = resultado.base
    assert base["meses"] == f.meses
    for serie in SERIES:
        for x, y in zip(base["flujos"][serie], getattr(f, serie), strict=True):
            assert (x is None and y is None) or x == pytest.approx(y, abs=0.006)
    assert base["indicadores"]["van"] == pytest.approx(f.indicadores.van, abs=0.006)
    assert base["precio_maximo"]["precio"] == pytest.approx(resultado.precio_maximo.precio, abs=0.006)


def test_seis_casos_de_prueba_que_recorren_todos_los_caminos(datos: dict[str, object], parametros: Parametros) -> None:
    casos = datos["casos_prueba"]
    assert isinstance(casos, list)
    assert len(casos) == 6
    metodos = {c["esperado"]["metodo_precio_maximo"] for c in casos}
    assert metodos == {"cerrado", "biseccion"}
    ps = [Parametros(**c["parametros"]) for c in casos]
    assert any(not p.capitalizar_intereses for p in ps)
    assert any(p.credito_pct == 0 for p in ps)
    assert any(p.mes_inicio_preventa >= flujos(p).indicadores.mes_entrega for p in ps)
    for c, p in zip(casos, ps, strict=True):
        # Los parámetros del JSON, pasados tal cual, dan lo esperado (como lo hará el port).
        e = esperado(p)
        assert c["esperado"] == e
        assert abs(flujos(replace_precio(p, e["precio_maximo"])).indicadores.van) <= 0.01
    assert casos[0]["parametros"] == asdict(parametros)
    assert [c.clave for c in casos_prueba(parametros)] == [c["clave"] for c in casos]


def replace_precio(p: Parametros, precio: float) -> Parametros:
    return Parametros(**{**asdict(p), "precio_terreno": precio})


def test_json_valido_y_determinista(tmp_path: Path, resultado: Resultado) -> None:
    a = exportar(resultado, tmp_path / "a").read_bytes()
    b = exportar(resultado, tmp_path / "b").read_bytes()
    assert a == b
    datos = json.loads(a)
    assert "NaN" not in a.decode("utf-8")
    assert "Infinity" not in a.decode("utf-8")
    assert datos["base"]["precio_maximo"]["metodo"] == precio_maximo_terreno(resultado.caso.parametros).metodo
    assert len(a) < 400_000  # compacto para la página


def test_claves_nuevas_del_riesgo(datos: dict[str, Any], resultado: Resultado) -> None:
    """Las claves que agregó el análisis de riesgo, con la forma que documenta el README."""
    r = datos["riesgo"]
    assert r["simulaciones"] == resultado.riesgo.n
    assert sum(r["histograma"]["cuentas"]) == r["simulaciones"]
    percentiles = r["percentiles_precio_maximo"]
    assert len(percentiles) == 101
    assert percentiles == sorted(percentiles)
    # P(VAN ≥ 0) al precio pedido sale de los percentiles del precio máximo (interpolando).
    pedido = resultado.caso.parametros.precio_terreno
    debajo = sum(x < pedido for x in percentiles) / 100
    assert debajo == pytest.approx(r["prob_van_negativo"], abs=0.011)
    assert len(r["muestra"]["van"]) == len(r["muestra"]["cambios"]) == resultado.riesgo.supuestos.muestra_web
    assert all(len(c) == len(r["muestra"]["variables"]) for c in r["muestra"]["cambios"])
    abanico = r["abanico"]
    assert {len(v) for k, v in abanico.items()} == {len(abanico["meses"])}
    m = datos["mapa_decision"]
    assert len(m["precio_maximo"]) == len(m["costos"])
    assert {len(fila) for fila in m["precio_maximo"]} == {len(m["precios"])}
    c = datos["estructura_capital"]
    assert len(c["precio_maximo"]) == len(c["tasas"])
    assert {len(fila) for fila in c["precio_maximo"]} == {len(c["creditos"])}
    assert sum(t["valor"] for t in datos["cascada"]) == pytest.approx(resultado.precio_maximo.precio, abs=0.1)
    assert datos["sensibilidad_global"][0]["variable"] == "precio_m2"


def test_veredicto_en_el_json(datos: dict[str, Any], resultado: Resultado) -> None:
    """La clave nueva ``veredicto``: los tres escalones de la recomendación con sus probabilidades."""
    v = datos["veredicto"]
    assert v["conviene_caso_base"] == resultado.conviene
    assert v["confianza_exigida"] == 0.8
    escalones = {e["clave"]: e for e in v["escalones"]}
    assert [e["clave"] for e in v["escalones"]] == ["equilibrio", "pedido", "confianza"]
    assert escalones["equilibrio"]["precio"] == round(resultado.precio_maximo.precio)
    assert escalones["pedido"]["precio"] == resultado.caso.parametros.precio_terreno
    # Coincide con lo que ya traía el JSON: el precio con 80 % de confianza y P(VAN < 0) al precio pedido.
    ochenta = next(c["precio"] for c in datos["riesgo"]["confianza"] if c["confianza"] == 0.8)
    assert escalones["confianza"]["precio"] == ochenta
    assert escalones["pedido"]["prob"] == pytest.approx(1 - datos["riesgo"]["prob_van_negativo"], abs=1e-4)
    asimetrica = datos["riesgo"]["variantes"]["asimetrica"]["prob_van_negativo"]
    assert escalones["pedido"]["prob_asimetrica"] == pytest.approx(1 - asimetrica, abs=1e-4)
    assert escalones["confianza"]["prob"] == pytest.approx(0.8, abs=2e-4)


def test_costos_agregados_y_quiebres_en_el_json(datos: dict[str, Any], resultado: Resultado) -> None:
    pasos = datos["costos_agregados"]
    assert pasos[0]["clave"] == "sin_costos_agregados"
    assert pasos[-1]["precio"] == round(resultado.precio_maximo.precio)
    # El quiebre dice si es lo que haría falta (el caso base no conviene) y hasta dónde se buscó.
    for q, r in zip(datos["quiebres"], resultado.quiebres, strict=True):
        assert q["favorable"] == (not resultado.conviene)
        assert q["limite"] == r.limite


def test_el_readme_documenta_cada_clave(datos: dict[str, object]) -> None:
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    seccion = readme.split("## Para el desarrollador de la página", 1)[1].split("\n## ", 1)[0]
    palabras = set(re.findall(r"[a-z_0-9]+", seccion))

    def claves(valor: object) -> set[str]:
        if isinstance(valor, dict):
            return set(valor) | {k for v in valor.values() for k in claves(v)}
        if isinstance(valor, list) and valor:
            return claves(valor[0])
        return set()

    faltan = claves(datos) - palabras
    assert not faltan, f"claves del JSON sin documentar en el README: {sorted(faltan)}"
