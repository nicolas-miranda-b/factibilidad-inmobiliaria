"""La línea de comandos de punta a punta, en carpetas temporales."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from inmobiliario.analisis import Resultado
from inmobiliario.cli import main
from inmobiliario.reporte import BLOQUES, FIGURAS, actualizar_readme, bloques, marcas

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
    assert "Pagar como máximo" in texto
    assert "Qué lo haría rechazar" in texto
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
