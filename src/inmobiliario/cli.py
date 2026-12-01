"""Línea de comandos: ``python -m inmobiliario {build,report,export-web}``.

Cada subcomando corre el cálculo completo (un par de segundos, determinista) y escribe sus
archivos, así ninguno depende de salidas viejas de otro.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from inmobiliario import __version__, config
from inmobiliario.analisis import Resultado, analizar
from inmobiliario.formato import pct, usd
from inmobiliario.reporte import actualizar_readme, escribir_figuras, reporte_md
from inmobiliario.salidas import escribir_salidas
from inmobiliario.web import exportar, problemas


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m inmobiliario",
        description="Cuánto pagar por un terreno: flujo de caja de un edificio en Santa Cruz de la Sierra "
        "(USD, mensual; todas las cifras son supuestos).",
    )
    parser.add_argument("--version", action="version", version=f"inmobiliario {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    build = sub.add_parser("build", help="calcula todo y escribe outputs/ (CSV, JSON y la planilla de Excel)")
    build.add_argument("--salidas", type=Path, default=config.DIR_SALIDAS, help="carpeta de salida (%(default)s)")

    report = sub.add_parser("report", help="figuras en docs/img/, outputs/reporte.md y el README")
    report.add_argument("--figuras", type=Path, default=config.DIR_FIGURAS, help="carpeta de figuras (%(default)s)")
    report.add_argument("--salidas", type=Path, default=config.DIR_SALIDAS, help="carpeta del reporte (%(default)s)")
    report.add_argument("--readme", type=Path, default=Path("README.md"), help="README con los bloques de cifras")

    web = sub.add_parser("export-web", help="outputs/web/inmobiliario.json para la página")
    web.add_argument("--destino", type=Path, default=config.DIR_WEB, help="carpeta de salida (%(default)s)")
    return parser


def _correr() -> Resultado:
    inicio = time.perf_counter()
    res = analizar()
    i, p = res.base.indicadores, res.caso.parametros
    print(
        f"Inmobiliario: {p.unidades} departamentos, cierre en el mes {i.mes_cierre} "
        f"({time.perf_counter() - inicio:.1f} s)."
    )
    print(
        f"  Al precio pedido ({usd(p.precio_terreno)}): VAN del capital {usd(i.van)}, "
        f"TIR del capital {pct(i.tir_capital)} (exigida {pct(p.tasa_exigida)}), TIR del proyecto {pct(i.tir_proyecto)}."
    )
    print(f"  Precio máximo del terreno: {usd(res.precio_maximo.precio)} ({res.precio_maximo.metodo}).")
    return res


def build(args: argparse.Namespace) -> int:
    res = _correr()
    for ruta in escribir_salidas(res, args.salidas):
        print(f"  {ruta}")
    return 0


def report(args: argparse.Namespace) -> int:
    res = _correr()
    figuras = escribir_figuras(res, args.figuras)
    args.salidas.mkdir(parents=True, exist_ok=True)
    ruta_md = args.salidas / "reporte.md"
    raiz = Path("..") / args.figuras if not args.figuras.is_absolute() else args.figuras
    ruta_md.write_text(reporte_md(res, figuras, raiz.as_posix()) + "\n", encoding="utf-8", newline="\n")
    for ruta in [*figuras, ruta_md]:
        print(f"  {ruta}")
    if actualizar_readme(args.readme, res):
        print(f"  {args.readme} (bloques de cifras)")
    else:
        print(f"  {args.readme} sin tocar: no tiene las marcas de cifras.")
    return 0


def export_web(args: argparse.Namespace) -> int:
    res = _correr()
    ruta = exportar(res, args.destino)
    print(f"  {ruta}")
    errores = problemas(json.loads(ruta.read_text(encoding="utf-8")))
    if errores:
        print("El JSON no tiene la forma documentada en el README:", file=sys.stderr)
        for error in errores:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("  Con la forma documentada en el README («Para el desarrollador de la página»).")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    comandos = {"build": build, "report": report, "export-web": export_web}
    return comandos[args.comando](args)
