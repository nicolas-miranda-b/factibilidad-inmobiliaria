"""Archivos que escribe ``python -m inmobiliario build`` en ``outputs/``.

* ``flujos_mensuales.csv``: el caso base, un mes por fila y un componente por columna;
* ``escenarios.csv``: los escenarios adversos, con VAN, TIR y precio máximo del terreno;
* ``quiebres.csv``: cuánto tiene que moverse cada variable para que el VAN cruce cero;
* ``tornado.csv``: el VAN con cada variable en su valor bajo y alto;
* ``linea_base.csv``: la regla de la incidencia del terreno y la cadena del precio máximo;
* ``curva_tasa.csv``: el precio máximo según la tasa exigida (con y sin crédito);
* ``resumen.json``: parámetros, indicadores, precio máximo, equilibrio y línea base;
* ``evaluacion.xlsx``: el mismo modelo con fórmulas de Excel (ver :mod:`inmobiliario.planilla`).

Montos en USD; meses desde la compra del lote; tasas anuales en fracción. **Todas las cifras
son supuestos**, no datos de un proyecto real.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any

from inmobiliario import __version__
from inmobiliario.analisis import Resultado
from inmobiliario.flujos import FlujosMensuales
from inmobiliario.planilla import escribir as escribir_planilla

AVISO = (
    "Caso simulado: el proyecto, los precios, los costos, el crédito y los impuestos son supuestos "
    "a confirmar con el mercado; no son datos de ningún cliente ni de ninguna empresa."
)
UNIDADES = {
    "moneda": "USD",
    "horizonte": "mensual, desde la compra del lote (mes 0)",
    "tasas": "anuales, en fracción",
    "superficies": "m²",
}
# Las series de FlujosMensuales que van al CSV y a la página, en orden.
SERIES = tuple(f.name for f in fields(FlujosMensuales) if f.name not in ("meses", "indicadores"))


def redondeo(valor: float | None, decimales: int = 2) -> float | None:
    return None if valor is None else round(valor, decimales)


def _csv(ruta: Path, encabezado: list[str], filas: list[list[Any]]) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, lineterminator="\n")
        escritor.writerow(encabezado)
        escritor.writerows(filas)
    return ruta


def _json(ruta: Path, datos: object) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return ruta


def _celda(valor: float | None, decimales: int) -> str:
    return "" if valor is None else f"{valor:.{decimales}f}"


def flujos_csv(f: FlujosMensuales, ruta: Path) -> Path:
    decimales = {"avance": 6, "unidades_vendidas": 4, "cobertura": 4}
    filas = [[t, *[_celda(getattr(f, serie)[t], decimales.get(serie, 2)) for serie in SERIES]] for t in f.meses]
    return _csv(ruta, ["mes", *SERIES], filas)


def indicadores_dict(f: FlujosMensuales) -> dict[str, Any]:
    """Los indicadores redondeados: USD a centavos, fracciones a 6 decimales."""
    salida: dict[str, Any] = {}
    for clave, valor in asdict(f.indicadores).items():
        if isinstance(valor, int) or valor is None:
            salida[clave] = valor
        elif clave.startswith(("tir", "utilidad_sobre", "cobertura")):
            salida[clave] = round(valor, 6)
        else:
            salida[clave] = round(valor, 2)
    return salida


def escenarios_csv(res: Resultado, ruta: Path) -> Path:
    base = res.base.indicadores
    filas = [
        [
            "base",
            "Caso base",
            f"{base.van:.2f}",
            _celda(base.tir_proyecto, 6),
            _celda(base.tir_capital, 6),
            f"{res.precio_maximo.precio:.2f}",
            res.precio_maximo.metodo,
            "si" if res.conviene else "no",
            _celda(base.cobertura_minima, 4),
            base.mes_cierre,
        ]
    ]
    for e in res.escenarios:
        filas.append(
            [
                e.escenario.clave,
                e.escenario.nombre,
                f"{e.van:.2f}",
                _celda(e.tir_proyecto, 6),
                _celda(e.tir_capital, 6),
                f"{e.precio_maximo.precio:.2f}",
                e.precio_maximo.metodo,
                "si" if e.conviene else "no",
                _celda(e.cobertura_minima, 4),
                e.mes_cierre,
            ]
        )
    encabezado = [
        "escenario",
        "nombre",
        "van_usd",
        "tir_proyecto",
        "tir_capital",
        "precio_maximo_terreno_usd",
        "metodo_precio_maximo",
        "conviene_al_precio_pedido",
        "cobertura_minima",
        "mes_cierre",
    ]
    return _csv(ruta, encabezado, filas)


def quiebres_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            q.variable.clave,
            q.variable.nombre,
            q.variable.unidad,
            f"{q.base:.6f}",
            _celda(q.valor, 6),
            _celda(q.cambio, 6),
            _celda(q.cambio_relativo, 6),
        ]
        for q in res.quiebres
    ]
    encabezado = ["variable", "nombre", "unidad", "base", "quiebre", "cambio", "cambio_relativo"]
    return _csv(ruta, encabezado, filas)


def tornado_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            b.variable.clave,
            b.variable.nombre,
            f"{b.bajo:.6f}",
            f"{b.alto:.6f}",
            f"{b.van_bajo:.2f}",
            f"{b.van_alto:.2f}",
            f"{b.van_base:.2f}",
        ]
        for b in res.tornado
    ]
    encabezado = ["variable", "nombre", "valor_bajo", "valor_alto", "van_bajo_usd", "van_alto_usd", "van_base_usd"]
    return _csv(ruta, encabezado, filas)


def linea_base_csv(res: Resultado, ruta: Path) -> Path:
    lb = res.linea_base
    filas: list[list[Any]] = [
        ["regla", f"Regla: {round(lb.incidencia * 100)} % de las ventas", f"{lb.precio_regla:.2f}", ""],
        ["pedido", "Precio que pide el vendedor", f"{lb.precio_pedido:.2f}", ""],
    ]
    filas += [[p.clave, p.nombre, f"{p.precio:.2f}", f"{p.cambio:.2f}"] for p in lb.cadena]
    return _csv(ruta, ["paso", "nombre", "precio_usd", "cambio_usd"], filas)


def curva_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [f"{c.tasa:.2f}", f"{c.con_credito:.2f}", f"{c.sin_credito:.2f}", f"{c.absorcion_lenta:.2f}"]
        for c in res.linea_base.curva
    ]
    return _csv(ruta, ["tasa_exigida", "con_credito_usd", "sin_credito_usd", "absorcion_lenta_usd"], filas)


def resumen(res: Resultado) -> dict[str, Any]:
    p, lb, eq = res.caso.parametros, res.linea_base, res.equilibrio
    return {
        "version": __version__,
        "aviso": AVISO,
        "unidades": UNIDADES,
        "parametros": asdict(p),
        "indicadores": indicadores_dict(res.base),
        "precio_maximo": {
            "con_credito": round(res.precio_maximo.precio, 2),
            "sin_credito": round(res.precio_maximo_sin_credito.precio, 2),
            "metodo": res.precio_maximo.metodo,
            "por_m2_de_lote": round(res.precio_maximo.precio / p.superficie_lote_m2, 2),
            "incidencia_sobre_ventas": round(res.precio_maximo.precio / res.base.indicadores.ingresos, 6),
            "holgura_contra_el_pedido": round(res.holgura, 2),
            "conviene_al_precio_pedido": res.conviene,
        },
        "equilibrio": {
            "precio_m2": redondeo(eq.valor),
            "cambio_relativo": redondeo(eq.cambio_relativo, 6),
        },
        "linea_base": {
            "incidencia": lb.incidencia,
            "precio_regla": round(lb.precio_regla, 2),
            "precio_modelo": round(lb.precio_modelo, 2),
            "van_con_la_regla": round(lb.van_regla, 2),
            "tir_capital_con_la_regla": redondeo(lb.tir_capital_regla, 6),
            "mes_cobro_medio": round(lb.mes_cobro_medio, 2),
        },
    }


def escribir_salidas(res: Resultado, directorio: Path) -> list[Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    return [
        flujos_csv(res.base, directorio / "flujos_mensuales.csv"),
        escenarios_csv(res, directorio / "escenarios.csv"),
        quiebres_csv(res, directorio / "quiebres.csv"),
        tornado_csv(res, directorio / "tornado.csv"),
        linea_base_csv(res, directorio / "linea_base.csv"),
        curva_csv(res, directorio / "curva_tasa.csv"),
        _json(directorio / "resumen.json", resumen(res)),
        escribir_planilla(res.caso.parametros, directorio / "evaluacion.xlsx"),
    ]
