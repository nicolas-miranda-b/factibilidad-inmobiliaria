"""Línea de comandos: ``python -m inmobiliario {build,report,export-web,riesgo}``.

Cada subcomando corre el cálculo completo (unos 10 segundos, determinista: el Monte Carlo tiene
semilla fija) y escribe sus archivos, así ninguno depende de salidas viejas de otro. ``riesgo``
repite solo el Monte Carlo con más réplicas, para ver si las cifras del README ya convergieron;
no escribe nada.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from inmobiliario import __version__, config
from inmobiliario.analisis import Resultado, analizar
from inmobiliario.formato import pct, usd
from inmobiliario.reporte import actualizar_readme, escribir_figuras, reporte_md
from inmobiliario.riesgo import simular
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

    riesgo = sub.add_parser("riesgo", help="el Monte Carlo con más réplicas (corrida grande; no escribe archivos)")
    riesgo.add_argument("--replicas", type=int, default=50, help="réplicas de hipercubo latino (%(default)s)")
    riesgo.add_argument("--por-replica", type=int, default=1_000, help="simulaciones por réplica (%(default)s)")
    riesgo.add_argument("--semilla", type=int, default=None, help="otra semilla (por omisión, la del README)")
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


def riesgo(args: argparse.Namespace) -> int:
    """La simulación grande: las cifras principales del Monte Carlo con su error, para compararlas con el README."""
    caso = config.Caso()
    base = caso.analisis.riesgo
    s = replace(
        base,
        replicas=args.replicas,
        por_replica=args.por_replica,
        semilla=base.semilla if args.semilla is None else args.semilla,
    )
    inicio = time.perf_counter()
    r = simular(caso.parametros, s, caso.analisis.escenarios)
    print(f"Monte Carlo: {r.n} simulaciones en {s.replicas} réplicas ({time.perf_counter() - inicio:.0f} s).")
    print(f"  P(VAN < 0): {pct(r.prob_van_negativo, 2)} ± {pct(r.error_prob_van_negativo, 2)} (error estándar)")
    print(f"  P(perder plata): {pct(r.prob_perdida, 2)} ± {pct(r.error_prob_perdida, 2)}")
    print(f"  VAN medio: {usd(r.van.media)} ± {usd(r.error_van_medio)}; 5 % peor: {usd(r.valor_en_riesgo)}")
    for c, precio in r.confianza:
        print(f"  Precio del terreno con {pct(c, 0)} de confianza: {usd(precio)}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    # En una consola de Windows (cp1252) el «−» de las cifras no se puede escribir: se reemplaza.
    if isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.encoding.lower().replace("-", "") != "utf8":
        sys.stdout.reconfigure(errors="replace")
    comandos = {"build": build, "report": report, "export-web": export_web, "riesgo": riesgo}
    return comandos[args.comando](args)
