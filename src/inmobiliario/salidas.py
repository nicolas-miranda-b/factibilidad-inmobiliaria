"""Archivos que escribe ``python -m inmobiliario build`` en ``outputs/``.

* ``flujos_mensuales.csv``: el caso base, un mes por fila y un componente por columna;
* ``escenarios.csv``: los escenarios adversos, con VAN, TIR y precio máximo del terreno;
* ``quiebres.csv``: cuánto tiene que moverse cada variable para que el VAN cruce cero;
* ``tornado.csv``: el VAN con cada variable en su valor bajo y alto;
* ``linea_base.csv``: la regla de la incidencia del terreno y la cadena del precio máximo;
* ``curva_tasa.csv``: el precio máximo según la tasa exigida (con y sin crédito);
* ``riesgo.csv``: el Monte Carlo resumido (probabilidades, cuantiles del VAN, valor en riesgo y
  precio del terreno según la confianza), con su error y con las dos variantes;
* ``riesgo_escenarios.csv``: dónde cae cada escenario adverso en la distribución simulada;
* ``abanico_caja.csv``: cuantiles de la caja acumulada del capital propio, mes a mes;
* ``sobol.csv``: índices de Sobol del VAN (primer orden y total) con su error;
* ``mapa_decision.csv`` y ``frontera.csv``: precio de venta × costo de obra y la frontera VAN = 0;
* ``estructura_capital.csv`` y ``riesgo_credito.csv``: precio máximo según crédito y tasa, y el
  riesgo de cada nivel de crédito;
* ``cascada.csv``: de las ventas al precio máximo del terreno, en valor presente;
* ``resumen.json``: parámetros, indicadores, precio máximo, equilibrio, línea base y riesgo;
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
from inmobiliario.riesgo import CUANTILES, Riesgo, Variante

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
            "favorable" if q.favorable else "adverso",
        ]
        for q in res.quiebres
    ]
    encabezado = ["variable", "nombre", "unidad", "base", "quiebre", "cambio", "cambio_relativo", "sentido_buscado"]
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


def _metricas(r: Riesgo | Variante) -> dict[str, float]:
    """Las cifras del Monte Carlo que se pueden comparar entre la simulación principal y sus variantes."""
    salida = {
        "prob_van_negativo": r.prob_van_negativo,
        "error_prob_van_negativo": r.error_prob_van_negativo,
        "van_medio": r.van.media,
    }
    salida |= {f"van_p{round(q * 100):02d}": r.van.cuantiles[q] for q in CUANTILES}
    salida |= {f"precio_terreno_confianza_{round(c * 100)}": precio for c, precio in r.confianza}
    return salida


def riesgo_csv(res: Resultado, ruta: Path) -> Path:
    r = res.riesgo
    principal = _metricas(r) | {
        "error_van_medio": r.error_van_medio,
        "prob_perdida": r.prob_perdida,
        "error_prob_perdida": r.error_prob_perdida,
        "valor_en_riesgo_5": r.valor_en_riesgo,
        "cola_5": r.cola,
        "prob_cobertura_menor_que_1": r.prob_cobertura_baja,
        "exposicion_p50": r.exposicion.cuantil(0.5),
        "exposicion_p95": r.exposicion.cuantil(0.95),
        "simulaciones": float(r.n),
    }
    independiente, asimetrica = _metricas(r.independiente), _metricas(r.asimetrica)
    filas = [
        [clave, f"{valor:.6f}", _celda(independiente.get(clave), 6), _celda(asimetrica.get(clave), 6)]
        for clave, valor in principal.items()
    ]
    return _csv(ruta, ["metrica", "principal", "sin_correlaciones", "asimetrica"], filas)


def riesgo_escenarios_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            e.escenario.clave,
            e.escenario.nombre,
            f"{e.van:.2f}",
            f"{e.percentil:.6f}",
            f"{e.probabilidad:.6f}",
            "triangular" if e.exacta else "corridas",
        ]
        for e in res.riesgo.escenarios
    ]
    encabezado = ["escenario", "nombre", "van_usd", "percentil_en_la_simulacion", "probabilidad_igual_o_peor", "de"]
    return _csv(ruta, encabezado, filas)


def abanico_csv(res: Resultado, ruta: Path) -> Path:
    a = res.riesgo.abanico
    cuantiles = sorted(a.cuantiles)
    filas = [[t, *[f"{a.cuantiles[q][t]:.2f}" for q in cuantiles], f"{a.base[t]:.2f}"] for t in a.meses]
    return _csv(ruta, ["mes", *[f"p{round(q * 100):02d}_usd" for q in cuantiles], "caso_base_usd"], filas)


def sobol_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            g.variable.clave,
            g.variable.nombre,
            f"{g.indice.primer_orden:.6f}",
            f"{g.indice.error_primer_orden:.6f}",
            f"{g.indice.total:.6f}",
            f"{g.indice.error_total:.6f}",
        ]
        for g in res.sensibilidad_global
    ]
    encabezado = ["variable", "nombre", "primer_orden", "error_primer_orden", "total", "error_total"]
    return _csv(ruta, encabezado, filas)


def mapa_csv(res: Resultado, ruta: Path) -> Path:
    m = res.mapa
    filas = [
        [f"{costo:.4f}", f"{precio:.4f}", f"{m.van[i][j]:.2f}", f"{m.precio_maximo[i][j]:.2f}"]
        for i, costo in enumerate(m.costos)
        for j, precio in enumerate(m.precios)
    ]
    return _csv(ruta, ["cambio_costo_obra", "cambio_precio_venta", "van_usd", "precio_maximo_terreno_usd"], filas)


def frontera_csv(res: Resultado, ruta: Path) -> Path:
    filas = [[f"{costo:.4f}", _celda(precio, 6)] for costo, precio in res.mapa.frontera]
    return _csv(ruta, ["cambio_costo_obra", "cambio_precio_venta_con_van_cero"], filas)


def capital_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            f"{x.tasa_credito:.2f}",
            f"{x.credito_pct:.2f}",
            f"{x.precio_maximo:.2f}",
            f"{x.van:.2f}",
            f"{x.exposicion:.2f}",
        ]
        for x in res.capital.puntos
    ]
    encabezado = ["tasa_credito", "credito_pct", "precio_maximo_terreno_usd", "van_usd", "exposicion_capital_usd"]
    return _csv(ruta, encabezado, filas)


def riesgo_credito_csv(res: Resultado, ruta: Path) -> Path:
    filas = [
        [
            f"{x.credito_pct:.2f}",
            x.corridas,
            f"{x.van_medio:.2f}",
            f"{x.prob_van_negativo:.6f}",
            f"{x.valor_en_riesgo:.2f}",
            f"{x.exposicion_mediana:.2f}",
        ]
        for x in res.capital.riesgo
    ]
    encabezado = [
        "credito_pct",
        "corridas",
        "van_medio_usd",
        "prob_van_negativo",
        "valor_en_riesgo_5_usd",
        "exposicion_mediana_usd",
    ]
    return _csv(ruta, encabezado, filas)


def cascada_csv(res: Resultado, ruta: Path) -> Path:
    filas = [[x.clave, x.nombre, f"{x.valor:.2f}"] for x in res.cascada]
    filas.append(["precio_maximo", "Precio máximo del terreno", f"{res.precio_maximo.precio:.2f}"])
    return _csv(ruta, ["tramo", "nombre", "valor_presente_usd"], filas)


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
        "costos_agregados": {x.clave: round(x.precio, 2) for x in res.costos_agregados},
        "linea_base": {
            "incidencia": lb.incidencia,
            "precio_regla": round(lb.precio_regla, 2),
            "precio_modelo": round(lb.precio_modelo, 2),
            "van_con_la_regla": round(lb.van_regla, 2),
            "tir_capital_con_la_regla": redondeo(lb.tir_capital_regla, 6),
            "mes_cobro_medio": round(lb.mes_cobro_medio, 2),
        },
        "riesgo": {
            "simulaciones": res.riesgo.n,
            "prob_van_negativo": round(res.riesgo.prob_van_negativo, 6),
            "error_prob_van_negativo": round(res.riesgo.error_prob_van_negativo, 6),
            "prob_perdida": round(res.riesgo.prob_perdida, 6),
            "van_medio": round(res.riesgo.van.media, 2),
            "valor_en_riesgo_5": round(res.riesgo.valor_en_riesgo, 2),
            "precio_terreno_confianza": {f"{round(c * 100)}": round(x, 2) for c, x in res.riesgo.confianza},
            "tasa_credito_indiferencia": redondeo(res.capital.tasa_indiferencia, 6),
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
        riesgo_csv(res, directorio / "riesgo.csv"),
        riesgo_escenarios_csv(res, directorio / "riesgo_escenarios.csv"),
        abanico_csv(res, directorio / "abanico_caja.csv"),
        sobol_csv(res, directorio / "sobol.csv"),
        mapa_csv(res, directorio / "mapa_decision.csv"),
        frontera_csv(res, directorio / "frontera.csv"),
        capital_csv(res, directorio / "estructura_capital.csv"),
        riesgo_credito_csv(res, directorio / "riesgo_credito.csv"),
        cascada_csv(res, directorio / "cascada.csv"),
        _json(directorio / "resumen.json", resumen(res)),
        escribir_planilla(res.caso.parametros, directorio / "evaluacion.xlsx"),
    ]
