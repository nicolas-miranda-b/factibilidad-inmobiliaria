"""Exportación para la página: ``outputs/web/inmobiliario.json``.

La demo (https://nicolas-miranda-b.github.io/proyectos/inmobiliario/) recalcula en el navegador
el VAN, las TIR y el precio máximo del terreno con un port a TypeScript de
:mod:`inmobiliario.flujos`. Este JSON le da todo lo demás:

* ``parametros``: los de :func:`inmobiliario.flujos.flujos`, con los valores del caso base;
* ``base``: los flujos del caso base por componente y mes, los indicadores, el precio máximo y
  el precio de venta de equilibrio;
* ``escenarios``, ``quiebres``, ``tornado`` y ``linea_base``: lo que la página no recalcula;
* ``supuestos``: cada parámetro con su nombre, unidad y rótulo, y la mezcla de tipologías;
* ``casos_prueba``: 6 combinaciones de parámetros con lo que tiene que dar el port;
* ``riesgo``, ``sensibilidad_global``, ``mapa_decision``, ``estructura_capital`` y ``cascada``: el
  Monte Carlo, los índices de Sobol, la grilla precio × costo con su frontera, el precio máximo según
  el crédito y la cascada del precio máximo (claves nuevas: las de antes no cambian);
* ``veredicto``: la recomendación en tres escalones (equilibrio del caso base, precio pedido y precio
  con la confianza exigida), cada uno con su probabilidad de llegar a la tasa exigida (clave nueva);
* ``costos_agregados``: el precio máximo sin imprevistos, supervisión ni gastos de compra, y al sumarlos
  de a uno (clave nueva).

La forma exacta está en el README («Para el desarrollador de la página»).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from inmobiliario import __version__
from inmobiliario.analisis import Resultado
from inmobiliario.config import (
    DESCRIPCIONES,
    EFICIENCIA,
    ESCENARIOS,
    TIPOLOGIAS,
    Parametros,
)
from inmobiliario.flujos import flujos, precio_maximo_terreno
from inmobiliario.riesgo import Riesgo, Variante, cuantil
from inmobiliario.salidas import AVISO, SERIES, UNIDADES, indicadores_dict, redondeo
from inmobiliario.sensibilidad import aplicar

ARCHIVO = "inmobiliario.json"
CLAVES = (
    "version",
    "aviso",
    "unidades",
    "parametros",
    "base",
    "escenarios",
    "quiebres",
    "tornado",
    "linea_base",
    "supuestos",
    "casos_prueba",
    "riesgo",
    "sensibilidad_global",
    "mapa_decision",
    "estructura_capital",
    "cascada",
    "veredicto",
    "costos_agregados",
)
# Hasta dónde tiene que coincidir el port con Python en los casos de prueba.
TOLERANCIAS = {"usd": 0.01, "tir": 1e-8}


@dataclass(frozen=True)
class CasoPrueba:
    clave: str
    descripcion: str
    parametros: Parametros


def casos_prueba(p: Parametros) -> tuple[CasoPrueba, ...]:
    """Seis combinaciones que recorren todos los caminos de :mod:`inmobiliario.flujos`."""
    pesimista = next(e for e in ESCENARIOS if e.clave == "pesimista")
    return (
        CasoPrueba("base", "El caso base del README.", p),
        CasoPrueba(
            "rapida_y_barata",
            "Precio −8 %, 3 unidades por mes, obra −5 %, tasa exigida 18 %: se vende todo en preventa.",
            replace(
                p, precio_m2=p.precio_m2 * 0.92, absorcion=3.0, costo_obra_m2=p.costo_obra_m2 * 0.95, tasa_exigida=0.18
            ),
        ),
        CasoPrueba(
            "intereses_pagados",
            "Intereses pagados cada mes, tasa del crédito 13 %, repago con el 60 % de cada escritura, "
            "saldo a los 6 meses de la entrega y 1,6 unidades por mes.",
            replace(
                p, capitalizar_intereses=False, tasa_credito=0.13, repago_escrituras=0.6, meses_repago=6, absorcion=1.6
            ),
        ),
        CasoPrueba(
            "sin_credito",
            "Sin crédito constructor, obra +15 % y 20 meses de obra.",
            replace(p, credito_pct=0.0, costo_obra_m2=p.costo_obra_m2 * 1.15, meses_obra=20),
        ),
        CasoPrueba(
            "pesimista",
            "La combinación pesimista: el precio máximo sale por bisección (la utilidad cambia de signo).",
            aplicar(p, pesimista),
        ),
        CasoPrueba(
            "contra_entrega",
            "Sin preventa: se vende desde la entrega (mes 31), 4 unidades por mes, todo contra entrega, "
            "tasa exigida 15 %.",
            replace(p, mes_inicio_preventa=31, absorcion=4.0, tasa_exigida=0.15),
        ),
    )


def esperado(p: Parametros) -> dict[str, Any]:
    """Lo que tiene que dar el port con estos parámetros (sin redondear)."""
    f = flujos(p)
    i = f.indicadores
    pm = precio_maximo_terreno(p)
    return {
        "van": i.van,
        "van_proyecto": i.van_proyecto,
        "tir_proyecto": i.tir_proyecto,
        "tir_capital": i.tir_capital,
        "precio_maximo": pm.precio,
        "metodo_precio_maximo": pm.metodo,
        "utilidad": i.utilidad,
        "deuda_maxima": i.deuda_maxima,
        "cobertura_minima": i.cobertura_minima,
        "mes_cierre": i.mes_cierre,
        "suma_flujo_proyecto": sum(f.flujo_proyecto),
        "suma_flujo_capital": sum(f.flujo_capital),
    }


def _serie(nombre: str, valores: list[float] | list[float | None]) -> list[float | None]:
    decimales = {"avance": 6, "unidades_vendidas": 4, "cobertura": 4}.get(nombre, 2)
    return [redondeo(v, decimales) for v in valores]


# Percentiles del precio máximo del terreno entre corridas que van a la página (0, 1, …, 100).
PERCENTILES = tuple(range(101))


def _usd(valor: float) -> float:
    return round(valor)


def _variante(v: Riesgo | Variante) -> dict[str, Any]:
    return {
        "prob_van_negativo": round(v.prob_van_negativo, 4),
        "error_prob_van_negativo": round(v.error_prob_van_negativo, 4),
        "van_medio": _usd(v.van.media),
        "cuantiles_van": {f"p{round(q * 100):02d}": _usd(x) for q, x in v.van.cuantiles.items()},
        "confianza": [{"confianza": c, "precio": _usd(x)} for c, x in v.confianza],
    }


def riesgo_json(res: Resultado) -> dict[str, Any]:
    r, s = res.riesgo, res.riesgo.supuestos
    claves = [v.clave for v in s.inciertas]
    muestra = r.corridas[:: max(1, r.n // s.muestra_web)][: s.muestra_web]
    return {
        "simulaciones": r.n,
        "replicas": s.replicas,
        "semilla": s.semilla,
        "variables": [
            {
                "clave": v.clave,
                "nombre": v.nombre,
                "relativo": v.relativo,
                "entera": v.entera,
                "minimo": v.minimo,
                "maximo": v.maximo,
                "minimo_asimetrica": a.minimo,
                "maximo_asimetrica": a.maximo,
            }
            for v, a in zip(s.inciertas, s.inciertas_asimetricas, strict=True)
        ],
        "correlaciones": [{"a": a, "b": b, "r": rho} for a, b, rho in s.correlaciones],
        **_variante(r),
        "error_van_medio": _usd(r.error_van_medio),
        "prob_perdida": round(r.prob_perdida, 4),
        "valor_en_riesgo": _usd(r.valor_en_riesgo),
        "cola": _usd(r.cola),
        "prob_cobertura_baja": round(r.prob_cobertura_baja, 4),
        "exposicion": {f"p{round(q * 100):02d}": _usd(x) for q, x in r.exposicion.cuantiles.items()},
        "histograma": {
            "desde": r.histograma[0][0],
            "ancho": s.ancho_histograma,
            "cuentas": [c for _, c in r.histograma],
        },
        "percentiles_precio_maximo": [_usd(cuantil(r.precio_maximo.ordenados, k / 100)) for k in PERCENTILES],
        "escenarios": [
            {
                "clave": e.escenario.clave,
                "van": _usd(e.van),
                "percentil": round(e.percentil, 4),
                "probabilidad": round(e.probabilidad, 4),
                "exacta": e.exacta,
            }
            for e in r.escenarios
        ],
        "variantes": {"sin_correlaciones": _variante(r.independiente), "asimetrica": _variante(r.asimetrica)},
        "abanico": {
            "meses": list(r.abanico.meses),
            **{f"p{round(q * 100):02d}": [_usd(x) for x in v] for q, v in r.abanico.cuantiles.items()},
            "base": [_usd(x) for x in r.abanico.base],
        },
        "muestra": {
            "variables": claves,
            "cambios": [list(c.cambios) for c in muestra],
            "van": [_usd(c.van) for c in muestra],
            "precio_maximo": [_usd(c.precio_maximo) for c in muestra],
        },
    }


def sensibilidad_global_json(res: Resultado) -> list[dict[str, Any]]:
    tornado = {b.variable.clave: k + 1 for k, b in enumerate(res.tornado)}
    return [
        {
            "variable": g.variable.clave,
            "nombre": g.variable.nombre,
            "primer_orden": round(g.indice.primer_orden, 4),
            "error_primer_orden": round(g.indice.error_primer_orden, 4),
            "total": round(g.indice.total, 4),
            "error_total": round(g.indice.error_total, 4),
            "puesto_tornado": tornado.get(g.variable.clave),
        }
        for g in res.sensibilidad_global
    ]


def mapa_json(res: Resultado) -> dict[str, Any]:
    m = res.mapa
    return {
        "precios": list(m.precios),
        "costos": list(m.costos),
        "precio_pedido": res.caso.parametros.precio_terreno,
        "precio_maximo": [[_usd(x) for x in fila] for fila in m.precio_maximo],
        "van": [[_usd(x) for x in fila] for fila in m.van],
        "frontera": [{"costo": c, "precio": redondeo(x, 4)} for c, x in m.frontera],
    }


def capital_json(res: Resultado) -> dict[str, Any]:
    c, s = res.capital, res.caso.analisis.riesgo
    return {
        "tasas": list(s.capital_tasas),
        "creditos": list(s.capital_credito),
        "precio_maximo": [[_usd(c.punto(t, k).precio_maximo) for k in s.capital_credito] for t in s.capital_tasas],
        "van": [[_usd(c.punto(t, k).van) for k in s.capital_credito] for t in s.capital_tasas],
        "exposicion": [[_usd(c.punto(t, k).exposicion) for k in s.capital_credito] for t in s.capital_tasas],
        "tasa_indiferencia": redondeo(c.tasa_indiferencia, 4),
        "riesgo": [
            {
                "credito_pct": x.credito_pct,
                "corridas": x.corridas,
                "van_medio": _usd(x.van_medio),
                "prob_van_negativo": round(x.prob_van_negativo, 4),
                "valor_en_riesgo": _usd(x.valor_en_riesgo),
                "exposicion_mediana": _usd(x.exposicion_mediana),
            }
            for x in c.riesgo
        ],
    }


def veredicto_json(res: Resultado) -> dict[str, Any]:
    v = res.veredicto
    return {
        "conviene_caso_base": v.conviene_caso_base,
        "confianza_exigida": v.confianza_exigida,
        "escalones": [
            {
                "clave": e.clave,
                "precio": _usd(e.precio),
                "prob": round(e.prob, 4),
                "prob_asimetrica": round(e.prob_asimetrica, 4),
            }
            for e in v.escalones
        ],
    }


def inmobiliario_json(res: Resultado) -> dict[str, Any]:
    p, a, f, lb = res.caso.parametros, res.caso.analisis, res.base, res.linea_base
    base = {
        "meses": f.meses,
        "flujos": {serie: _serie(serie, getattr(f, serie)) for serie in SERIES},
        "indicadores": indicadores_dict(f),
        "precio_maximo": {
            "precio": round(res.precio_maximo.precio, 2),
            "metodo": res.precio_maximo.metodo,
            "sin_credito": round(res.precio_maximo_sin_credito.precio, 2),
            "por_m2_de_lote": round(res.precio_maximo.precio / p.superficie_lote_m2, 2),
            "incidencia_sobre_ventas": round(res.precio_maximo.precio / f.indicadores.ingresos, 6),
            "holgura": round(res.holgura, 2),
        },
        "equilibrio": {
            "precio_m2": redondeo(res.equilibrio.valor),
            "cambio_relativo": redondeo(res.equilibrio.cambio_relativo, 6),
        },
    }
    escenarios = [
        {
            "clave": e.escenario.clave,
            "nombre": e.escenario.nombre,
            "cambios": {
                "precio": e.escenario.precio,
                "absorcion": e.escenario.absorcion,
                "costo_obra": e.escenario.costo_obra,
                "tasa_credito_pp": e.escenario.tasa_credito_pp,
            },
            "van": round(e.van, 2),
            "tir_proyecto": redondeo(e.tir_proyecto, 6),
            "tir_capital": redondeo(e.tir_capital, 6),
            "precio_maximo": round(e.precio_maximo.precio, 2),
            "metodo": e.precio_maximo.metodo,
            "conviene": e.conviene,
            "cobertura_minima": redondeo(e.cobertura_minima, 4),
            "mes_cierre": e.mes_cierre,
        }
        for e in res.escenarios
    ]
    quiebres = [
        {
            "variable": q.variable.clave,
            "nombre": q.variable.nombre,
            "unidad": q.variable.unidad,
            "sentido": q.variable.sentido,
            "entera": q.variable.entera,
            "base": round(q.base, 6),
            "quiebre": redondeo(q.valor, 6),
            "cambio": redondeo(q.cambio, 6),
            "cambio_relativo": redondeo(q.cambio_relativo, 6),
            "favorable": q.favorable,
            "limite": q.limite,
        }
        for q in res.quiebres
    ]
    tornado = [
        {
            "variable": b.variable.clave,
            "nombre": b.variable.nombre,
            "bajo": round(b.bajo, 6),
            "alto": round(b.alto, 6),
            "van_bajo": round(b.van_bajo, 2),
            "van_alto": round(b.van_alto, 2),
        }
        for b in res.tornado
    ]
    linea_base = {
        "regla": f"el terreno vale el {round(lb.incidencia * 100)} % de las ventas",
        "incidencia": lb.incidencia,
        "ventas": round(lb.ventas, 2),
        "precio_regla": round(lb.precio_regla, 2),
        "precio_modelo": round(lb.precio_modelo, 2),
        "precio_pedido": round(lb.precio_pedido, 2),
        "diferencia": round(lb.diferencia, 2),
        "van_regla": round(lb.van_regla, 2),
        "tir_capital_regla": redondeo(lb.tir_capital_regla, 6),
        "tir_proyecto_regla": redondeo(lb.tir_proyecto_regla, 6),
        "utilidad_sobre_costo_regla": round(lb.utilidad_sobre_costo_regla, 6),
        "mes_cobro_medio": round(lb.mes_cobro_medio, 2),
        "descuento_cobro_medio": round(lb.descuento_cobro_medio, 6),
        "ventas_venta_inmediata": round(lb.ventas_venta_inmediata, 2),
        "absorcion_sin_descuento": round(lb.absorcion_sin_descuento, 2),
        "tasa_sin_ventaja_del_credito": redondeo(lb.tasa_sin_ventaja_del_credito, 6),
        "cadena": [
            {"clave": x.clave, "nombre": x.nombre, "precio": round(x.precio, 2), "cambio": round(x.cambio, 2)}
            for x in lb.cadena
        ],
        "curva": [
            {
                "tasa": c.tasa,
                "con_credito": round(c.con_credito, 2),
                "sin_credito": round(c.sin_credito, 2),
                "absorcion_lenta": round(c.absorcion_lenta, 2),
            }
            for c in lb.curva
        ],
    }
    supuestos = {
        "parametros": [
            {
                "clave": k,
                "nombre": DESCRIPCIONES[k][0],
                "valor": v,
                "unidad": DESCRIPCIONES[k][1],
                "rotulo": DESCRIPCIONES[k][2],
            }
            for k, v in asdict(p).items()
        ],
        "tipologias": [asdict(t) for t in TIPOLOGIAS],
        "eficiencia": EFICIENCIA,
        "incidencia_regla": a.incidencia_regla,
    }
    return {
        "version": __version__,
        "aviso": AVISO,
        "unidades": UNIDADES,
        "parametros": asdict(p),
        "base": base,
        "escenarios": escenarios,
        "quiebres": quiebres,
        "tornado": tornado,
        "linea_base": linea_base,
        "supuestos": supuestos,
        "casos_prueba": [
            {
                "clave": c.clave,
                "descripcion": c.descripcion,
                "parametros": asdict(c.parametros),
                "esperado": esperado(c.parametros),
                "tolerancias": TOLERANCIAS,
            }
            for c in casos_prueba(p)
        ],
        "riesgo": riesgo_json(res),
        "sensibilidad_global": sensibilidad_global_json(res),
        "mapa_decision": mapa_json(res),
        "estructura_capital": capital_json(res),
        "cascada": [{"clave": x.clave, "nombre": x.nombre, "valor": round(x.valor, 2)} for x in res.cascada],
        "veredicto": veredicto_json(res),
        "costos_agregados": [
            {"clave": x.clave, "nombre": x.nombre, "precio": _usd(x.precio), "cambio": _usd(x.cambio)}
            for x in res.costos_agregados
        ],
    }


def exportar(res: Resultado, destino: Path) -> Path:
    """Escribe ``inmobiliario.json`` (con sangría, para que los cambios se lean en un diff)."""
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / ARCHIVO
    datos = inmobiliario_json(res)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return ruta


def problemas(datos: dict[str, Any]) -> list[str]:
    """Lo que no cuadra con la forma documentada (lista vacía = todo en orden)."""
    salida = []
    if tuple(datos) != CLAVES:
        salida.append(f"claves de nivel superior: {list(datos)} (se esperaba {list(CLAVES)})")
    if list(datos.get("parametros", {})) != list(DESCRIPCIONES):
        salida.append("parametros no tiene los campos de Parametros, en orden")
    if set(datos.get("base", {}).get("flujos", {})) != set(SERIES):
        salida.append("base.flujos no tiene todas las series")
    n = len(datos.get("base", {}).get("meses", []))
    largos = {len(v) for v in datos.get("base", {}).get("flujos", {}).values()}
    if largos != {n}:
        salida.append("las series de base.flujos no tienen un valor por mes")
    if len(datos.get("casos_prueba", [])) != 6:
        salida.append("casos_prueba no tiene 6 casos")
    return salida
