"""``export-web``: la forma del JSON, los casos de prueba del port y que todo esté documentado."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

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
