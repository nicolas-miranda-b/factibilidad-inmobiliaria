"""La línea de comandos de punta a punta, en carpetas temporales."""

from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from inmobiliario.analisis import CONFIANZA_EXIGIDA, Resultado, analizar
from inmobiliario.cli import main
from inmobiliario.config import Caso, Parametros, SupuestosAnalisis, SupuestosRiesgo
from inmobiliario.formato import pct, usd, usd_redondo
from inmobiliario.reporte import (
    BLOQUES,
    FIGURAS,
    actualizar_readme,
    bloque_costos,
    bloque_ingles,
    bloque_recomendacion,
    bloques,
    marcas,
)
from inmobiliario.reporte_riesgo import bloque_titular

RAIZ = Path(__file__).resolve().parents[1]


def test_build_escribe_las_salidas(tmp_path: Path, resultado: Resultado) -> None:
    assert main(["build", "--salidas", str(tmp_path)]) == 0
    nombres = (
        "flujos_mensuales.csv",
        "escenarios.csv",
        "quiebres.csv",
        "tornado.csv",
        "linea_base.csv",
        "curva_tasa.csv",
        "resumen.json",
        "evaluacion.xlsx",
    )
    for nombre in nombres:
        assert (tmp_path / nombre).stat().st_size > 0, nombre
    with (tmp_path / "flujos_mensuales.csv").open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    assert len(filas) == len(resultado.base.meses)
    assert sum(float(f["flujo_capital"]) for f in filas) == pytest.approx(sum(resultado.base.flujo_capital), abs=0.5)
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["precio_maximo"]["con_credito"] == pytest.approx(resultado.precio_maximo.precio, abs=0.01)
    assert resumen["unidades"]["moneda"] == "USD"
    with (tmp_path / "quiebres.csv").open(encoding="utf-8") as archivo:
        assert [f["variable"] for f in csv.DictReader(archivo)] == [q.variable.clave for q in resultado.quiebres]


def test_build_dos_veces_da_archivos_identicos(tmp_path: Path) -> None:
    for carpeta in ("a", "b"):
        assert main(["build", "--salidas", str(tmp_path / carpeta)]) == 0
    archivos = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert "evaluacion.xlsx" in archivos
    for nombre in archivos:
        assert (tmp_path / "a" / nombre).read_bytes() == (tmp_path / "b" / nombre).read_bytes(), nombre


def test_report_escribe_figuras_y_bloques(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("".join(f"{a}\nviejo\n{b}\n" for a, b in map(marcas, BLOQUES)), encoding="utf-8")
    argumentos = ["report", "--figuras", str(tmp_path / "img"), "--salidas", str(tmp_path), "--readme", str(readme)]
    assert main(argumentos) == 0
    for nombre in FIGURAS:
        assert (tmp_path / "img" / nombre).read_bytes()[:4] == b"\x89PNG", nombre
    texto = readme.read_text(encoding="utf-8")
    assert "viejo" not in texto
    assert "Cuánto pagar, en tres escalones" in texto
    assert "Cuánto creerle" in texto
    assert "Qué haría falta para que convenga" in texto
    assert "Eso da vuelta el veredicto" in texto
    reporte = (tmp_path / "reporte.md").read_text(encoding="utf-8")
    assert "## Sensibilidad" in reporte
    assert "img/tornado.png" in reporte


def test_report_dos_veces_da_figuras_identicas(tmp_path: Path) -> None:
    for carpeta in ("a", "b"):
        readme = tmp_path / f"{carpeta}.md"
        readme.write_text("", encoding="utf-8")
        argumentos = ["report", "--figuras", str(tmp_path / carpeta), "--salidas", str(tmp_path / carpeta)]
        assert main([*argumentos, "--readme", str(readme)]) == 0
    for nombre in FIGURAS:
        assert (tmp_path / "a" / nombre).read_bytes() == (tmp_path / "b" / nombre).read_bytes(), nombre
    # El reporte solo cambia en la carpeta de las figuras.
    a = (tmp_path / "a" / "reporte.md").read_text(encoding="utf-8")
    b = (tmp_path / "b" / "reporte.md").read_text(encoding="utf-8")
    # El reporte escribe la ruta con barras «/» (as_posix) también en Windows.
    assert a.replace((tmp_path / "a").as_posix(), "") == b.replace((tmp_path / "b").as_posix(), "")


def test_actualizar_readme_sin_marcas_no_toca(tmp_path: Path, resultado: Resultado) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("# Sin marcas\n", encoding="utf-8")
    assert not actualizar_readme(readme, resultado)
    assert readme.read_text(encoding="utf-8") == "# Sin marcas\n"


def test_el_readme_versionado_tiene_las_cifras_de_esta_corrida(resultado: Resultado) -> None:
    """Los bloques del README son exactamente los que genera el código (lo mismo que mira la CI)."""
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    for nombre, contenido in bloques(resultado).items():
        inicio, fin = marcas(nombre)
        assert f"{inicio}\n{contenido}\n{fin}" in readme, nombre


def test_la_recomendacion_es_coherente_con_el_riesgo(resultado: Resultado) -> None:
    """El texto dice el equilibrio, la probabilidad al precio pedido y el precio de la confianza exigida."""
    v, r = resultado.veredicto, resultado.riesgo
    eq, ped, conf = (v.escalon(k) for k in ("equilibrio", "pedido", "confianza"))
    # Los tres escalones salen de las cifras del modelo y del Monte Carlo.
    assert eq.precio == resultado.precio_maximo.precio
    assert ped.precio == resultado.caso.parametros.precio_terreno
    assert conf.precio == next(x for c, x in r.confianza if abs(c - CONFIANZA_EXIGIDA) < 1e-9)
    assert ped.prob == pytest.approx(1 - r.prob_van_negativo)
    assert conf.prob == pytest.approx(CONFIANZA_EXIGIDA, abs=1.5 / r.n)
    assert ped.prob_asimetrica == pytest.approx(1 - r.asimetrica.prob_van_negativo)
    # Más se paga, menos confianza. El pedido queda del lado del equilibrio que dice el veredicto.
    por_precio = sorted((eq, ped, conf), key=lambda e: e.precio)
    assert [e.prob for e in por_precio] == sorted((e.prob for e in por_precio), reverse=True)
    assert v.conviene_caso_base == resultado.conviene == (ped.precio <= eq.precio)
    assert not resultado.conviene

    texto = bloque_recomendacion(resultado)
    for frase in (
        f"{usd_redondo(eq.precio)} es el precio de equilibrio del caso base",
        f"en {pct(eq.prob, 0)} de las simulaciones",
        f"{usd(ped.precio)}, no conviene en el caso base",
        f"en {pct(ped.prob, 0)} de las simulaciones",
        f"en {pct(ped.prob_asimetrica, 0)}",
        f"Quien exija {pct(CONFIANZA_EXIGIDA, 0)} de confianza no debería pagar más de unos {usd_redondo(conf.precio)}",
        usd(conf.precio),
        "**Qué hacer.** No comprar al precio pedido",
        "**Qué haría falta para que convenga.**",
        "**Cuánto creerle.**",
    ):
        assert frase in texto, frase
    # «Conviene» siempre con su calificación: ya no hay un «pagar como máximo» ni un «conviene» a secas.
    assert "Pagar como máximo" not in texto
    assert f"{usd(ped.precio)}, conviene.**" not in texto
    # Las dos palancas son las de Sobol, con su peso.
    for g in resultado.sensibilidad_global[:2]:
        assert f"{pct(g.indice.total, 0)}" in texto

    titular = bloque_titular(resultado)
    assert "**Veredicto: al precio pedido no conviene ni en el caso base**" in titular
    for cifra in (usd(eq.precio), pct(eq.prob, 0), usd(ped.precio), pct(ped.prob, 0), usd(conf.precio)):
        assert cifra in titular, cifra

    ingles = bloque_ingles(resultado)
    assert "pay at most" not in ingles
    assert "base-case break-even price" in ingles
    assert "does not work in the base case" in ingles
    assert f"meets the hurdle in {ped.prob * 100:.0f} % of the draws" in ingles
    assert f"{ped.prob_asimetrica * 100:.0f} % if the ranges are skewed" in ingles
    assert f"pay no more than about USD {round(conf.precio / 10_000) * 10_000:,.0f}" in ingles


def test_el_texto_se_da_vuelta_si_conviene(parametros: Parametros) -> None:
    """El veredicto y sus frases salen de las cuentas: con un lote más barato dicen lo contrario."""
    chico = SupuestosRiesgo(replicas=2, replicas_variantes=2, por_replica=200, sobol_bloques=2, capital_corridas=200)
    caso = Caso(replace(parametros, precio_terreno=400_000.0), SupuestosAnalisis(riesgo=chico))
    res = analizar(caso)
    assert res.conviene
    texto = bloque_recomendacion(res)
    assert "USD 400.000, conviene en el caso base" in texto
    assert "**Qué lo haría rechazar.**" in texto
    assert "La holgura hasta el equilibrio es de" in texto
    assert "No comprar" not in texto
    assert "Qué haría falta" not in texto
    assert "al precio pedido conviene en el caso base" in bloque_titular(res)
    assert "the deal works in the base case" in bloque_ingles(res)
    assert "El veredicto en el caso base no cambia" in bloque_costos(res)


def test_el_bloque_de_costos_explica_el_cambio(resultado: Resultado) -> None:
    texto = bloque_costos(resultado)
    antes, ahora = resultado.costos_agregados[0].precio, resultado.precio_maximo.precio
    assert f"baja de {usd(antes)} a **{usd(ahora)}**" in texto
    assert "da vuelta el veredicto" in texto
    assert "supuestos de trabajo, no datos de mercado" in texto


def test_el_recorrido_manda_a_cuanto_creerle() -> None:
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    recorrido = readme.split("## Recorrido de 3 minutos", 1)[1].split("\n## ", 1)[0]
    primero = recorrido.split("\n2. ", 1)[0]
    assert "Cuánto creerle" in primero
    assert "tres escalones" in primero


def test_export_web(tmp_path: Path) -> None:
    assert main(["export-web", "--destino", str(tmp_path)]) == 0
    datos = json.loads((tmp_path / "inmobiliario.json").read_text(encoding="utf-8"))
    assert len(datos["casos_prueba"]) == 6


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--version"])
    assert "inmobiliario" in capsys.readouterr().out


def test_riesgo_corrida_grande_no_escribe(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["riesgo", "--replicas", "2", "--por-replica", "50"]) == 0
    salida = capsys.readouterr().out
    assert "100 simulaciones" in salida
    assert "80 % de confianza" in salida
