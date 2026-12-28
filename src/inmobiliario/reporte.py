"""Figuras (matplotlib) y reporte en Markdown con las cifras de una corrida.

``python -m inmobiliario report`` escribe:

* ``docs/img/flujos.png``: caja mensual por componente y caja acumulada, con y sin crédito;
* ``docs/img/deuda.png``: saldo del crédito contra su tope y cobertura con ventas firmadas;
* ``docs/img/linea_base.png``: de la regla del 15 % al precio máximo del modelo, paso a paso;
* ``docs/img/precio_tasa.png``: precio máximo del terreno según la tasa exigida;
* ``docs/img/escenarios.png``: precio máximo en cada escenario adverso contra el precio pedido;
* ``docs/img/tornado.png``: VAN del capital con cada variable en su valor bajo y alto;
* las siete figuras del riesgo y de la decisión (:mod:`inmobiliario.reporte_riesgo`);
* ``outputs/reporte.md``: las cifras, en tablas;
* los bloques de cifras del ``README.md`` (entre las marcas ``<!-- cifras... -->``).

Ninguna cifra ni frase de los bloques está escrita a mano: salen de la corrida.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import itertools

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

from inmobiliario.analisis import Resultado
from inmobiliario.config import DESCRIPCIONES, EFICIENCIA, TIPOLOGIAS, Variable
from inmobiliario.flujos import FlujosMensuales, Indicadores, flujos, precio_maximo_terreno
from inmobiliario.formato import decimal, meses, miles, millones, pct, pp, usd, usd_miles, usd_redondo
from inmobiliario.planilla import libro
from inmobiliario.salidas import AVISO
from inmobiliario.sensibilidad import BarraTornado, Quiebre, ResultadoEscenario
from inmobiliario.validacion import (
    CASO_A,
    CASO_B,
    COBERTURA_MINIMA_B,
    EXPOSICION_B,
    FLUJO_A,
    FLUJOS_B,
    PRECIO_MAXIMO_B,
    TASA_MENSUAL_B,
    TIR_MENSUAL_A,
    VAN_B,
)

# Paleta categórica de orden fijo, separable con daltonismo (lo comprueba tests/test_paleta.py; ver
# docs/metodo.md, «Figuras»).
SERIE = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")
TINTA, TINTA_2, GRILLA, EJE, SUPERFICIE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
OSCURO = "#0e3d7e"  # totales y el resultado del modelo
SUMA, RESTA = SERIE[0], SERIE[1]  # sube y baja (puente y tornado): azul y naranja
MARCA_INICIO, MARCA_FIN = "<!-- cifras:inicio -->", "<!-- cifras:fin -->"
FIGURAS_BASE = ("flujos.png", "deuda.png", "linea_base.png", "precio_tasa.png", "escenarios.png", "tornado.png")
# Las del riesgo y la decisión, en el orden de inmobiliario.reporte_riesgo.FIGURAS_RIESGO.
FIGURAS = (
    *FIGURAS_BASE,
    "riesgo_van.png",
    "confianza.png",
    "abanico_caja.png",
    "sobol.png",
    "mapa_decision.png",
    "estructura_capital.png",
    "cascada.png",
)
BLOQUES = (
    "titular",
    "",
    "costos",
    "ingles",
    "datos",
    "linea-base",
    "validacion",
    "sensibilidad",
    "riesgo",
    "decision",
)

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 9,
        "axes.edgecolor": EJE,
        "axes.labelcolor": TINTA_2,
        "axes.titlecolor": TINTA,
        "xtick.color": TINTA_2,
        "ytick.color": TINTA_2,
        "figure.facecolor": SUPERFICIE,
        "axes.facecolor": SUPERFICIE,
        "savefig.facecolor": SUPERFICIE,
    }
)


# --------------------------------------------------------------------------- #
# Figuras
# --------------------------------------------------------------------------- #


def _miles_usd(valor: float, _: object = None) -> str:
    return miles(valor).replace("-", "−")


def _eje_limpio(eje: Axes, grilla: str = "y") -> None:
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)
    eje.grid(axis=grilla, color=GRILLA, linewidth=0.6)  # type: ignore[arg-type]
    eje.set_axisbelow(True)
    eje.tick_params(length=0)


def _monto(valor: float) -> str:
    """«USD 2,80 millones» desde un millón; si no, «USD 650 mil»."""
    return millones(valor) if abs(valor) >= 1e6 else usd_miles(valor)


def _encabezado(figura: Figure, titulo: str, subtitulo: str) -> None:
    figura.text(0.03, 0.955, titulo, fontsize=12, color=TINTA, weight="bold")
    figura.text(0.03, 0.915, subtitulo, fontsize=8.5, color=TINTA_2)


def _aviso(figura: Figure) -> None:
    figura.text(0.03, 0.02, AVISO, fontsize=7, color=TINTA_2)


def _hitos(eje: Axes, f: FlujosMensuales, res: Resultado, arriba: float | None) -> None:
    """Líneas verticales finas en el inicio de la obra y en la entrega (con su nombre si ``arriba``)."""
    p = res.caso.parametros
    for mes, texto in (
        (p.meses_proyecto + 0.5, "empieza la obra"),
        (f.indicadores.mes_entrega - 0.5, "entrega"),
    ):
        eje.axvline(mes, color=EJE, linewidth=0.8, zorder=0)
        if arriba is not None:
            eje.text(mes - 0.3, arriba, texto, fontsize=7.5, color=TINTA_2, va="top", ha="right")


def _etiquetas_sin_choque(alturas: list[float], separacion: float) -> list[float]:
    """Corre hacia arriba o abajo las etiquetas de fin de línea para que no se encimen."""
    orden = sorted(range(len(alturas)), key=lambda k: alturas[k])
    salida = list(alturas)
    for anterior, actual in itertools.pairwise(orden):
        if salida[actual] - salida[anterior] < separacion:
            salida[actual] = salida[anterior] + separacion
    return salida


def figura_flujos(res: Resultado, ruta: Path) -> None:
    """Caja mensual del capital propio por componente y caja acumulada con y sin crédito."""
    f = res.base
    n = len(f.meses)
    grupos: list[tuple[str, list[float]]] = [
        ("Cobros de ventas", [f.anticipos[t] + f.cuotas[t] + f.escrituras[t] for t in f.meses]),
        ("Terreno y su compra", [f.terreno[t] + f.gastos_compra[t] for t in f.meses]),
        (
            "Obra, supervisión y proyecto",
            [f.construccion[t] + f.imprevistos[t] + f.supervision[t] + f.proyecto[t] for t in f.meses],
        ),
        (
            "Ventas, gastos e impuestos",
            [f.comisiones[t] + f.marketing[t] + f.gastos_generales[t] + f.it[t] + f.iue[t] for t in f.meses],
        ),
        ("Crédito (neto)", [f.desembolsos[t] + f.intereses_pagados[t] + f.repagos[t] for t in f.meses]),
    ]
    figura, (arriba, abajo) = plt.subplots(
        2, 1, figsize=(10.0, 7.4), dpi=150, sharex=True, gridspec_kw={"height_ratios": [1.25, 1.0]}
    )
    figura.subplots_adjust(left=0.09, right=0.97, top=0.83, bottom=0.11, hspace=0.12)
    positivo, negativo = [0.0] * n, [0.0] * n
    for (nombre, valores), color in zip(grupos, SERIE, strict=True):
        alturas = [v / 1e3 for v in valores]
        bases = [positivo[t] if alturas[t] >= 0 else negativo[t] for t in range(n)]
        arriba.bar(
            f.meses, alturas, bottom=bases, width=0.8, color=color, edgecolor=SUPERFICIE, linewidth=0.6, label=nombre
        )
        for t in range(n):
            if alturas[t] >= 0:
                positivo[t] += alturas[t]
            else:
                negativo[t] += alturas[t]
    techo = max(positivo) * 1.12
    arriba.set_ylim(min(negativo) * 1.08, techo)
    arriba.axhline(0, color=TINTA_2, linewidth=0.8)
    arriba.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    arriba.set_ylabel("Miles de USD en el mes")
    _eje_limpio(arriba)
    _hitos(arriba, f, res, techo)
    i = f.indicadores
    pico = max(range(n), key=lambda t: f.escrituras[t])
    repago = min(range(n), key=lambda t: f.repagos[t])
    arriba.text(
        pico - 0.7,
        positivo[pico] * 0.8,
        f"escrituras de la\npreventa: {_monto(f.escrituras[pico])}",
        fontsize=7.5,
        color=TINTA,
        va="center",
        ha="right",
    )
    arriba.text(
        repago - 0.7,
        negativo[repago] * 0.75,
        f"repago del\ncrédito: {_monto(-f.repagos[repago])}",
        fontsize=7.5,
        color=TINTA,
        va="center",
        ha="right",
    )

    acumulado: dict[str, list[float]] = {}
    for clave, serie in (("capital", f.flujo_capital), ("proyecto", f.flujo_proyecto)):
        suma, salida = 0.0, []
        for v in serie:
            suma += v
            salida.append(suma / 1e3)
        acumulado[clave] = salida
    cierre_capital = usd_miles(acumulado["capital"][-1] * 1e3)
    cierre_proyecto = usd_miles(acumulado["proyecto"][-1] * 1e3)
    abajo.plot(
        f.meses,
        acumulado["capital"],
        color=OSCURO,
        linewidth=2.0,
        label=f"Capital propio, con el crédito (al cierre: {cierre_capital})",
    )
    abajo.plot(
        f.meses,
        acumulado["proyecto"],
        color=TINTA_2,
        linewidth=2.0,
        label=f"Sin crédito, flujo del proyecto (al cierre: {cierre_proyecto})",
    )
    abajo.axhline(0, color=TINTA_2, linewidth=0.8)
    for clave, mes, valor, color in (
        ("capital", i.mes_exposicion_capital, i.exposicion_capital, OSCURO),
        ("proyecto", i.mes_exposicion_proyecto, i.exposicion_proyecto, TINTA_2),
    ):
        y = acumulado[clave][mes]
        abajo.plot([mes], [y], marker="o", markersize=6, color=color, markeredgecolor=SUPERFICIE)
        abajo.annotate(
            f"exposición máxima: {millones(valor)} (mes {mes})",
            (mes, y),
            xytext=(0, -9),
            textcoords="offset points",
            ha="center",
            va="top",
            fontsize=7.5,
            color=TINTA,
        )
    abajo.set_ylim(min(acumulado["proyecto"] + acumulado["capital"]) * 1.25, max(acumulado["proyecto"]) * 1.45)
    abajo.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    abajo.set_ylabel("Miles de USD acumulados")
    abajo.set_xlabel("Mes desde la compra del lote")
    abajo.xaxis.set_major_locator(MultipleLocator(3))
    abajo.set_xlim(-0.8, n - 0.2)
    _eje_limpio(abajo)
    _hitos(abajo, f, res, None)
    abajo.legend(loc="upper left", frameon=False, fontsize=8, labelcolor=TINTA)
    _encabezado(
        figura,
        f"El capital propio llega a poner {millones(i.exposicion_capital)} antes de las escrituras",
        f"Caja mensual por componente (+ entra, − sale) y caja acumulada, con el terreno al precio pedido "
        f"({usd_miles(res.caso.parametros.precio_terreno)}). Cierre en el mes {i.mes_cierre}.",
    )
    figura.legend(
        *arriba.get_legend_handles_labels(),
        loc="upper left",
        bbox_to_anchor=(0.025, 0.905),
        ncol=5,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
        columnspacing=1.2,
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_deuda(res: Resultado, ruta: Path) -> None:
    """Saldo del crédito contra el tope y lo firmado por cobrar; cobertura mes a mes."""
    f, i = res.base, res.base.indicadores
    figura, (arriba, abajo) = plt.subplots(2, 1, figsize=(10.0, 6.6), dpi=150, sharex=True)
    figura.subplots_adjust(left=0.09, right=0.97, top=0.84, bottom=0.12, hspace=0.12)
    saldo = [v / 1e3 for v in f.saldo_deuda]
    cobrar = [v / 1e3 for v in f.saldo_por_cobrar]
    arriba.plot(f.meses, saldo, color=SERIE[0], linewidth=2.0, label="Saldo del crédito")
    arriba.plot(f.meses, cobrar, color=SERIE[1], linewidth=2.0, label="Ventas firmadas que falta cobrar")
    arriba.axhline(i.tope_credito / 1e3, color=TINTA_2, linewidth=0.9)
    arriba.text(
        0.2,
        i.tope_credito / 1e3,
        f"tope del crédito: {usd_miles(i.tope_credito)}",
        va="bottom",
        fontsize=7.5,
        color=TINTA_2,
    )
    techo = max(cobrar + saldo) * 1.18
    arriba.set_ylim(0, techo)
    arriba.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    arriba.set_ylabel("Miles de USD al final del mes")
    _eje_limpio(arriba)
    _hitos(arriba, f, res, techo)
    arriba.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86), frameon=False, fontsize=8, labelcolor=TINTA)

    # La cobertura se dibuja desde que la deuda pasa el 10 % del tope: antes es un cociente enorme
    # sobre un saldo chico, que no dice nada.
    desde = 0.10 * i.tope_credito
    puntos = [
        (t, c) for t, c, s in zip(f.meses, f.cobertura, f.saldo_deuda, strict=True) if c is not None and s >= desde
    ]
    if puntos:
        meses_c = [t for t, _ in puntos]
        valores = [c for _, c in puntos]
        abajo.plot(meses_c, valores, color=OSCURO, linewidth=2.0)
        abajo.set_ylim(0, max(valores) * 1.15)
    abajo.axhline(1.0, color=TINTA_2, linewidth=0.9)
    abajo.text(0.2, 1.0, "1,0: lo firmado alcanza para repagar", va="bottom", fontsize=7.5, color=TINTA_2)
    if i.cobertura_minima is not None and i.mes_cobertura_minima is not None:
        abajo.plot(
            [i.mes_cobertura_minima],
            [i.cobertura_minima],
            marker="o",
            markersize=6,
            color=OSCURO,
            markeredgecolor=SUPERFICIE,
        )
        abajo.annotate(
            f"mínima: {decimal(i.cobertura_minima, 2)} (mes {i.mes_cobertura_minima})",
            (i.mes_cobertura_minima, i.cobertura_minima),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=7.5,
            color=TINTA,
        )
    abajo.set_ylabel("Cobertura (veces)")
    abajo.set_xlabel("Mes desde la compra del lote")
    abajo.xaxis.set_major_locator(MultipleLocator(3))
    abajo.set_xlim(-0.8, len(f.meses) - 0.2)
    _eje_limpio(abajo)
    _hitos(abajo, f, res, None)
    devuelto = next(t for t in f.meses if t >= i.mes_entrega and f.saldo_deuda[t] <= 1e-6)
    _encabezado(
        figura,
        f"El crédito llega a su tope y se repaga entero en el mes {devuelto}, con las escrituras",
        "Arriba, el saldo del crédito y lo firmado que falta cobrar; abajo, su cociente (la cobertura), "
        "desde que el saldo pasa el 10 % del tope.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_linea_base(res: Resultado, ruta: Path) -> None:
    """Puente: del precio sin costo del tiempo al del modelo, con la regla y el precio pedido."""
    lb = res.linea_base
    figura, eje = plt.subplots(figsize=(10.0, 5.4), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.79, top=0.81, bottom=0.16)
    etiquetas = ["Sin costo\ndel tiempo", "El tiempo", "La absorción", "La deuda", "Precio máximo\ndel modelo"]
    nivel = lb.cadena[0].precio / 1e3
    barras: list[tuple[float, float, str]] = [(0.0, nivel, OSCURO)]
    for paso in lb.cadena[1:]:
        cambio = paso.cambio / 1e3
        barras.append((nivel, cambio, SUMA if cambio >= 0 else RESTA))
        nivel += cambio
    barras.append((0.0, nivel, OSCURO))
    for x, (base, alto, color) in enumerate(barras):
        eje.bar(x, alto, bottom=base, width=0.62, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
        tope = base + max(alto, 0.0)
        texto = _miles_usd(alto) if x in (0, len(barras) - 1) else f"{'+' if alto >= 0 else '−'}{miles(abs(alto))}"
        eje.text(
            x,
            tope + 25,
            texto,
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=TINTA,
            zorder=4,
            bbox={"boxstyle": "square,pad=0.1", "fc": SUPERFICIE, "ec": "none"},
        )
        if x > 0:
            extremo = base if 0 < x < len(barras) - 1 else alto
            eje.plot([x - 1 + 0.31, x - 0.31], [extremo, extremo], color=TINTA_2, linewidth=0.7)
    for valor, texto, color in (
        (lb.precio_regla, f"Regla: {round(lb.incidencia * 100)} % de las ventas\n{usd(lb.precio_regla)}", TINTA_2),
        (lb.precio_pedido, f"Lo que pide el vendedor\n{usd(lb.precio_pedido)}", TINTA),
    ):
        eje.axhline(valor / 1e3, color=color, linewidth=1.0)
        eje.text(len(barras) - 0.5, valor / 1e3, texto, va="center", fontsize=8, color=TINTA, clip_on=False)
    eje.set_xticks(range(len(barras)), etiquetas)
    eje.set_xlim(-0.6, len(barras) - 0.6)
    eje.set_ylim(0, lb.cadena[0].precio / 1e3 * 1.1)
    eje.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_ylabel("Precio máximo del terreno, miles de USD")
    _eje_limpio(eje)
    eje.tick_params(axis="x", labelsize=8.5, colors=TINTA)
    leyenda = [Patch(facecolor=SUMA, label="Sube el precio"), Patch(facecolor=RESTA, label="Baja el precio")]
    eje.legend(handles=leyenda, loc="upper right", frameon=False, fontsize=8, labelcolor=TINTA)
    diferencia = lb.diferencia
    _encabezado(
        figura,
        f"La regla del {round(lb.incidencia * 100)} % paga {usd_miles(abs(diferencia))} "
        f"{'de más' if diferencia > 0 else 'de menos'}: no ve el tiempo, la absorción ni la deuda",
        "Precio máximo del terreno armado paso a paso; cada barra cambia una sola cosa, en este orden.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_precio_tasa(res: Resultado, ruta: Path) -> None:
    """Precio máximo del terreno según la tasa exigida, con y sin crédito y con absorción lenta."""
    lb, p = res.linea_base, res.caso.parametros
    tasas = [c.tasa * 100 for c in lb.curva]
    lenta = res.escenario("absorcion").escenario.absorcion
    figura, eje = plt.subplots(figsize=(10.0, 5.4), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.76, top=0.81, bottom=0.14)
    series = (
        ("Con el crédito (caso base)", [c.con_credito / 1e3 for c in lb.curva], SERIE[0]),
        ("Sin crédito", [c.sin_credito / 1e3 for c in lb.curva], SERIE[1]),
        (f"Con el crédito y absorción ×{decimal(lenta, 1)}", [c.absorcion_lenta / 1e3 for c in lb.curva], SERIE[2]),
    )
    finales = _etiquetas_sin_choque([valores[-1] for _, valores, _ in series], 38.0)
    for (nombre, valores, color), y_texto in zip(series, finales, strict=True):
        eje.plot(tasas, valores, color=color, linewidth=2.0, label=nombre)
        eje.text(tasas[-1] + 0.3, y_texto, nombre, va="center", fontsize=8, color=TINTA)
    eje.axhline(lb.precio_regla / 1e3, color=TINTA_2, linewidth=0.9)
    eje.text(
        tasas[-1],
        lb.precio_regla / 1e3,
        f"regla del {round(lb.incidencia * 100)} %: {usd_miles(lb.precio_regla)} ",
        ha="right",
        va="bottom",
        fontsize=7.5,
        color=TINTA_2,
    )
    eje.axhline(lb.precio_pedido / 1e3, color=TINTA, linewidth=0.9)
    eje.text(
        tasas[-1],
        lb.precio_pedido / 1e3,
        f"precio pedido: {usd_miles(lb.precio_pedido)} ",
        ha="right",
        va="bottom",
        fontsize=7.5,
        color=TINTA,
    )
    eje.axvline(p.tasa_exigida * 100, color=EJE, linewidth=0.8)
    eje.plot(
        [p.tasa_exigida * 100],
        [res.precio_maximo.precio / 1e3],
        marker="o",
        markersize=7,
        color=OSCURO,
        markeredgecolor=SUPERFICIE,
    )
    eje.annotate(
        f"tasa exigida {_pct_limpio(p.tasa_exigida)}: {usd_miles(res.precio_maximo.precio)}",
        (p.tasa_exigida * 100, res.precio_maximo.precio / 1e3),
        xytext=(8, 6),
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontsize=8,
        color=TINTA,
    )
    tir = res.base.indicadores.tir_capital
    if tir is not None:
        eje.plot(
            [tir * 100], [p.precio_terreno / 1e3], marker="o", markersize=7, color=OSCURO, markeredgecolor=SUPERFICIE
        )
        eje.annotate(
            f"al precio pedido, el capital\nrinde {pct(tir)}",
            (tir * 100, p.precio_terreno / 1e3),
            xytext=(6, 10),
            textcoords="offset points",
            ha="left",
            va="bottom",
            fontsize=8,
            color=TINTA,
        )
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f} %"))
    eje.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_xlabel("Tasa exigida al capital propio (anual)")
    eje.set_ylabel("Precio máximo del terreno, miles de USD")
    _eje_limpio(eje, "both")
    eje.legend(loc="lower left", frameon=False, fontsize=8, labelcolor=TINTA)
    _encabezado(
        figura,
        "Cuanto más se exige al capital, menos vale el lote; el crédito sostiene el precio",
        "Precio del terreno con el que el VAN del capital da 0, para cada tasa exigida.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_escenarios(res: Resultado, ruta: Path) -> None:
    """Precio máximo del terreno en el caso base y en cada escenario adverso."""
    p = res.caso.parametros
    filas = [
        ("Caso base", res.precio_maximo.precio),
        *[(e.escenario.nombre, e.precio_maximo.precio) for e in res.escenarios],
    ]
    figura, eje = plt.subplots(figsize=(10.0, 4.8), dpi=150)
    figura.subplots_adjust(left=0.30, right=0.95, top=0.80, bottom=0.16)
    valores = [v / 1e3 for _, v in filas]
    y = list(range(len(filas)))[::-1]
    eje.barh(
        y, valores, height=0.56, color=[OSCURO, *[SERIE[0]] * (len(filas) - 1)], edgecolor=SUPERFICIE, linewidth=1.0
    )
    ancho = max(valores) - min(0.0, min(valores))
    for yi, v in zip(y, valores, strict=True):
        compra = v * 1e3 >= p.precio_terreno
        texto = _miles_usd(v) + ("" if compra else "  · rechazar al precio pedido")
        eje.text(
            max(v, 0.0) + 0.012 * ancho,
            yi,
            texto,
            va="center",
            ha="left",
            fontsize=8,
            color=TINTA,
            zorder=4,
            bbox={"boxstyle": "square,pad=0.15", "fc": SUPERFICIE, "ec": "none"},
        )
    eje.axvline(p.precio_terreno / 1e3, color=TINTA, linewidth=1.0)
    eje.text(
        p.precio_terreno / 1e3,
        len(filas) - 0.45,
        f"precio pedido: {usd_miles(p.precio_terreno)}",
        ha="center",
        fontsize=7.5,
        color=TINTA,
        bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none"},
    )
    eje.axvline(0, color=TINTA_2, linewidth=0.8)
    eje.set_yticks(y, [nombre for nombre, _ in filas])
    eje.tick_params(axis="y", labelsize=8.5, colors=TINTA)
    eje.set_ylim(-0.7, len(filas) - 0.1)
    eje.set_xlim(min(0.0, min(valores)) * 1.15, max(*valores, p.precio_terreno / 1e3) * 1.55)
    eje.xaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_xlabel("Precio máximo del terreno, miles de USD (VAN del capital = 0 a la tasa exigida)")
    _eje_limpio(eje, "x")
    rechazos = sum(not e.conviene for e in res.escenarios if e.escenario.clave != "pesimista")
    simples = sum(e.escenario.clave != "pesimista" for e in res.escenarios)
    titulo = (
        f"{rechazos} de los {simples} escenarios adversos, solos, bajan el precio máximo por debajo del pedido"
        if res.conviene
        else f"Ya en el caso base el precio máximo queda {usd_miles(-res.holgura)} por debajo del pedido"
    )
    _encabezado(
        figura,
        titulo,
        f"Precio máximo del terreno con la tasa exigida de {_pct_limpio(p.tasa_exigida)} en cada escenario.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


# El nombre de cada variable con su artículo, para las frases.
CON_ARTICULO = {
    "precio_m2": "el precio de venta",
    "costo_obra_m2": "el costo de obra",
    "absorcion": "la absorción",
    "meses_obra": "el plazo de obra",
    "mes_inicio_preventa": "el inicio de la preventa",
    "descuento_preventa": "el descuento de preventa",
    "tasa_credito": "la tasa del crédito",
    "tasa_exigida": "la tasa exigida al capital",
}


def figura_tornado(res: Resultado, ruta: Path) -> None:
    """VAN del capital al precio pedido con cada variable en su valor bajo y alto."""
    barras = list(res.tornado)[::-1]  # la más ancha arriba
    van_base = res.base.indicadores.van / 1e3
    figura, eje = plt.subplots(figsize=(10.0, 5.8), dpi=150)
    figura.subplots_adjust(left=0.25, right=0.95, top=0.80, bottom=0.13)
    todos = [v / 1e3 for b in barras for v in (b.van_bajo, b.van_alto)]
    izquierda, derecha = min([*todos, 0.0]), max(todos)
    margen = 0.18 * (derecha - izquierda)
    for y, b in enumerate(barras):
        for van_x, color in ((b.van_bajo, SUMA), (b.van_alto, RESTA)):
            v = van_x / 1e3
            eje.barh(y, v - van_base, left=van_base, height=0.56, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
            derecha_base = v >= van_base
            eje.text(
                v + (0.01 if derecha_base else -0.01) * (derecha - izquierda + 2 * margen),
                y,
                _miles_usd(v),
                ha="left" if derecha_base else "right",
                va="center",
                fontsize=7.5,
                color=TINTA,
            )
    eje.axvline(van_base, color=TINTA, linewidth=1.0)
    eje.text(
        van_base,
        len(barras) - 0.35,
        f"caso base: {_miles_usd(van_base)}",
        ha="center",
        fontsize=7.5,
        color=TINTA,
        bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none"},
    )
    eje.axvline(0, color=TINTA_2, linewidth=0.9)
    eje.text(0, -0.85, "VAN negativo: rechazar al precio pedido ", ha="right", fontsize=7.5, color=TINTA_2)
    eje.set_yticks(range(len(barras)), [_rotulo_tornado(b) for b in barras])
    eje.tick_params(axis="y", labelsize=8, colors=TINTA)
    eje.set_ylim(-1.1, len(barras) - 0.1)
    eje.set_xlim(izquierda - margen, derecha + margen)
    eje.xaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_xlabel(f"VAN del capital a {_pct_limpio(res.caso.parametros.tasa_exigida)} anual, miles de USD")
    _eje_limpio(eje, "x")
    leyenda = [Patch(facecolor=SUMA, label="Valor bajo de la variable"), Patch(facecolor=RESTA, label="Valor alto")]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.905),
        ncol=2,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
    )
    primera = res.tornado[0]
    _encabezado(
        figura,
        f"Con estos rangos, lo que más mueve el VAN es {CON_ARTICULO[primera.variable.clave]}",
        f"Al precio que pide el vendedor ({usd_miles(res.caso.parametros.precio_terreno)}), una variable a la vez. "
        "El ancho de cada barra depende del rango que se le da a la variable (a la izquierda).",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def escribir_figuras(res: Resultado, directorio: Path) -> list[Path]:
    from inmobiliario.reporte_riesgo import FIGURAS_RIESGO, escribir_figuras_riesgo

    assert (*FIGURAS_BASE, *FIGURAS_RIESGO) == FIGURAS
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = [directorio / nombre for nombre in FIGURAS_BASE]
    figura_flujos(res, rutas[0])
    figura_deuda(res, rutas[1])
    figura_linea_base(res, rutas[2])
    figura_precio_tasa(res, rutas[3])
    figura_escenarios(res, rutas[4])
    figura_tornado(res, rutas[5])
    return rutas + escribir_figuras_riesgo(res, directorio)


# --------------------------------------------------------------------------- #
# Texto
# --------------------------------------------------------------------------- #

# Qué dato conviene cerrar antes de firmar, según la variable del quiebre.
ACCION = {
    "precio_m2": "el precio de venta (con la lista de edificios comparables o una preventa de prueba)",
    "costo_obra_m2": "el costo de obra (con un contrato a precio cerrado con la constructora)",
    "absorcion": "el ritmo de ventas (con lo que vendieron edificios comparables de la zona)",
    "meses_obra": "el plazo de obra (con multas por atraso en el contrato)",
    "mes_inicio_preventa": "cuándo se puede empezar a vender (con los planos aprobados)",
    "descuento_preventa": "el descuento de preventa (con lo que se ofrece en pozo en la zona)",
    "tasa_credito": "la tasa del crédito (por escrito, con el banco)",
    "tasa_exigida": "la tasa que exige el capital",
}


def _fila(*celdas: str) -> str:
    return "| " + " | ".join(celdas) + " |"


def _pct_limpio(fraccion: float) -> str:
    """0.2 -> "20 %"; 0.035 -> "3,5 %"."""
    return pct(fraccion, 0) if abs(fraccion * 100 - round(fraccion * 100)) < 1e-9 else pct(fraccion, 1)


def _valor_variable(v: Variable, x: float) -> str:
    if v.clave in ("precio_m2", "costo_obra_m2"):
        return f"{usd(x)} por m²"
    if v.entera:
        return f"mes {round(x)}" if v.clave == "mes_inicio_preventa" else meses(x)
    if v.clave == "absorcion":
        return f"{decimal(x, 2)} unidades por mes"
    return pct(x)


def _valor_corto(v: Variable, x: float) -> str:
    if v.clave in ("precio_m2", "costo_obra_m2"):
        return miles(x)
    if v.entera:
        return str(round(x))
    if v.clave == "absorcion":
        return decimal(x, 2)
    return pct(x)


UNIDAD_CORTA = {"precio_m2": " USD/m²", "costo_obra_m2": " USD/m²", "absorcion": " u/mes", "meses_obra": " meses"}


def _rango_tornado(v: Variable) -> str:
    """Cuánto se mueve la variable en el tornado: «±15 %», «±4 meses» o «±3,0 pp»."""
    if v.relativo:
        return f"±{_pct_limpio(v.rango)}"
    if v.entera:
        return f"±{meses(v.rango)}"
    return f"±{pp(v.rango)[1:]}"


def _rotulo_tornado(b: BarraTornado) -> str:
    v = b.variable
    prefijo = "mes " if v.clave == "mes_inicio_preventa" else ""
    valores = f"{prefijo}{_valor_corto(v, b.bajo)} / {_valor_corto(v, b.alto)}{UNIDAD_CORTA.get(v.clave, '')}"
    return f"{v.nombre} ({_rango_tornado(v)})\n{valores}"


def _cambio(q: Quiebre) -> str:
    """El cambio hasta el quiebre: «−4,9 %», «+9 meses», «−4 meses» o «+5,3 pp»."""
    if q.cambio is None or q.cambio_relativo is None:
        return "—"
    v = q.variable
    if v.relativo:
        return pct(q.cambio_relativo, signo=True)
    if v.entera:
        return f"{'+' if q.cambio > 0 else '−'}{meses(abs(q.cambio))}"
    return pp(q.cambio)


def _frase_quiebre(q: Quiebre) -> str:
    """El quiebre en palabras: «el precio de venta baja 4,9 % (a USD 1.336 por m² en vez de USD 1.405)».

    El verbo sale del signo del cambio: hacia lo adverso si el caso base conviene, hacia lo favorable si no.
    """
    v = q.variable
    if q.valor is None:
        return f"{v.nombre.lower()} no cruza cero antes de {_valor_variable(v, q.limite)}"
    base, valor = _valor_variable(v, q.base), _valor_variable(v, q.valor)
    cambio, relativo = q.cambio or 0.0, q.cambio_relativo or 0.0
    sube = cambio > 0
    textos = {
        "precio_m2": (
            f"el precio de venta {'sube' if sube else 'baja'} {pct(abs(relativo))} "
            f"(a {valor}, el precio de equilibrio, en vez de {usd(q.base)})"
        ),
        "costo_obra_m2": (
            f"la obra cuesta {pct(abs(relativo))} {'más' if sube else 'menos'} ({valor} en vez de {usd(q.base)})"
        ),
        "absorcion": f"se venden {valor} en vez de {base} ({pct(relativo, signo=True)})",
        "meses_obra": (
            f"la obra {'se atrasa' if sube else 'termina'} {meses(abs(cambio))}{'' if sube else ' antes'} "
            f"({valor} en vez de {base})"
        ),
        "mes_inicio_preventa": (
            f"la preventa empieza {meses(abs(cambio))} {'más tarde' if sube else 'antes'} "
            f"({valor} en vez del {round(q.base)})"
        ),
        "descuento_preventa": f"el descuento de preventa {'sube' if sube else 'baja'} a {valor} ({pp(cambio)})",
        "tasa_credito": f"la tasa del crédito {'sube' if sube else 'baja'} a {valor} ({pp(cambio)})",
        "tasa_exigida": (
            f"el desarrollador {'exige más de' if sube else 'se conforma con'} {valor} (es la TIR del capital)"
        ),
    }
    return textos[v.clave]


def _mercado(res: Resultado) -> list[Quiebre]:
    """Los quiebres de variables de mercado y de obra (sin la tasa exigida, que es una decisión)."""
    return [q for q in res.quiebres if q.variable.clave != "tasa_exigida" and q.valor is not None]


def _cobertura(i: Indicadores) -> str:
    if i.cobertura_minima is None:
        return "sin deuda"
    return f"{decimal(i.cobertura_minima, 2)} (mes {i.mes_cobertura_minima})"


def _deuda(i: Indicadores) -> str:
    if i.tope_credito == 0:
        return "sin deuda"
    if abs(i.deuda_maxima - i.tope_credito) < 0.5:
        return f"{usd(i.deuda_maxima)} (llega al tope)"
    return f"{usd(i.deuda_maxima)} (tope {usd(i.tope_credito)})"


def _escenarios_simples(res: Resultado) -> list[ResultadoEscenario]:
    return [e for e in res.escenarios if e.escenario.clave != "pesimista"]


def _ventaja_del_credito(res: Resultado) -> str:
    """La tasa con la que el crédito deja de sumar: la misma vara con y sin deuda es un supuesto."""
    p, i, tasa = res.caso.parametros, res.base.indicadores, res.linea_base.tasa_sin_ventaja_del_credito
    if tasa is None:
        return ""
    texto = (
        f" Esa diferencia supone que al capital se le exige el mismo {_pct_limpio(p.tasa_exigida)} con deuda que sin "
        f"ella. Con deuda corre más riesgo: si se le exigiera {pct(tasa)}, el crédito ya no sumaría nada"
    )
    if i.tir_capital is None or not res.conviene:
        return texto + "."
    veredicto = "seguiría conviniendo" if i.tir_capital > tasa else "ya no convendría"
    return texto + f", y al precio pedido {veredicto} (la TIR del capital es {pct(i.tir_capital)})."


def tabla_indicadores(res: Resultado) -> str:
    """Los indicadores al precio pedido y al precio máximo, lado a lado."""
    p = res.caso.parametros
    pedido = res.base.indicadores
    maximo = flujos(replace(p, precio_terreno=res.precio_maximo.precio)).indicadores
    filas: list[tuple[str, Callable[[Indicadores], str]]] = [
        (f"**VAN del capital a {_pct_limpio(p.tasa_exigida)}**", lambda i: f"**{usd(i.van)}**"),
        ("TIR del capital propio (con el crédito)", lambda i: pct(i.tir_capital)),
        ("TIR del proyecto (sin deuda)", lambda i: pct(i.tir_proyecto)),
        ("VAN del proyecto (sin deuda)", lambda i: usd(i.van_proyecto)),
        ("Utilidad sobre costo (antes del IUE)", lambda i: pct(i.utilidad_sobre_costo)),
        ("Utilidad después del IUE", lambda i: usd(i.utilidad_neta)),
        (
            "Exposición máxima del capital propio",
            lambda i: f"{usd(i.exposicion_capital)} (mes {i.mes_exposicion_capital})",
        ),
        ("Exposición máxima sin crédito", lambda i: f"{usd(i.exposicion_proyecto)} (mes {i.mes_exposicion_proyecto})"),
        ("Deuda máxima", _deuda),
        ("Cobertura mínima con ventas firmadas", _cobertura),
    ]
    lineas = [
        _fila("", f"Al precio pedido ({usd(p.precio_terreno)})", f"Al precio máximo ({usd(res.precio_maximo.precio)})"),
        "|---|---:|---:|",
    ]
    lineas += [_fila(nombre, funcion(pedido), funcion(maximo)) for nombre, funcion in filas]
    return "\n".join(lineas)


def _escalones(res: Resultado) -> list[str]:
    """Los tres precios de la recomendación, con su probabilidad de llegar a la tasa exigida."""
    p, i, r, v = res.caso.parametros, res.base.indicadores, res.riesgo, res.veredicto
    eq, ped, conf = (v.escalon(k) for k in ("equilibrio", "pedido", "confianza"))
    tasa = _pct_limpio(p.tasa_exigida)
    mediana_asimetrica = next(x for c, x in r.asimetrica.confianza if abs(c - 0.5) < 1e-9)
    confianza_asimetrica = next(x for c, x in r.asimetrica.confianza if abs(c - v.confianza_exigida) < 1e-9)
    asimetrica = f"; con rangos asimétricos (más para perder que para ganar), en {pct(ped.prob_asimetrica, 0)}" + (
        f": con esa forma lo más probable es no llegar (el precio con 50 % de confianza baja a "
        f"{usd(mediana_asimetrica)}, debajo del pedido)."
        if ped.prob_asimetrica < 0.5 <= ped.prob
        else "."
    )
    contra_pedido = (
        ""
        if v.conviene_caso_base
        else f" Es {usd(-res.holgura)} menos de lo que pide el vendedor ({pct(-res.holgura / p.precio_terreno)})."
    )
    return [
        f"1. **{usd_redondo(eq.precio)} es el precio de equilibrio del caso base"
        + (", no un precio para ofertar**" if eq.prob < v.confianza_exigida else "**")
        + f" ({usd(eq.precio)} con estos supuestos; {usd(eq.precio / p.superficie_lote_m2)} por m² de lote; "
        f"{pct(eq.precio / i.ingresos)} de las ventas). Si todo sale como en el caso base, con ese precio el capital "
        f"propio rinde exactamente la tasa exigida de {tasa} anual (el VAN del capital da 0); pagándolo, llega a la "
        f"tasa exigida en {pct(eq.prob, 0)} de las simulaciones." + contra_pedido,
        f"2. **Al precio que pide el vendedor, {usd(ped.precio)}, "
        f"{'conviene' if v.conviene_caso_base else 'no conviene'} en el caso base** (VAN del capital "
        f"{usd(i.van)}), y el capital llega a la tasa exigida en {pct(ped.prob, 0)} de las simulaciones" + asimetrica,
        f"3. **Quien exija {pct(v.confianza_exigida, 0)} de confianza no debería pagar más de unos "
        f"{usd_redondo(conf.precio)}** ({usd(conf.precio)} con estos supuestos; con rangos asimétricos, "
        f"{usd_redondo(confianza_asimetrica)}).",
    ]


def _que_hacer(res: Resultado) -> str:
    """La acción que sale de los tres escalones y de los índices de Sobol."""
    lb, v = res.linea_base, res.veredicto
    ped, conf = v.escalon("pedido"), v.escalon("confianza")
    palancas = res.sensibilidad_global[:2]
    cerrar = (
        " y ".join(ACCION[g.variable.clave] for g in palancas)
        + ", que explican "
        + " y ".join(pct(g.indice.total, 0) for g in palancas)
        + " de la varianza del VAN (índices de Sobol)"
    )
    if not v.conviene_caso_base:
        accion = (
            f"**Qué hacer.** No comprar al precio pedido. Con estos supuestos el lote vale hasta "
            f"{usd_redondo(v.escalon('equilibrio').precio)}, y para tener {pct(v.confianza_exigida, 0)} de confianza, "
            f"hasta {usd_redondo(conf.precio)}: ese es el rango para negociar. Antes de volver a la mesa, conviene "
            "cerrar " + cerrar
        )
    elif ped.prob < v.confianza_exigida:
        accion = (
            f"**Qué hacer.** Negociar a la baja: al precio pedido la confianza es {pct(ped.prob, 0)} y llega a "
            f"{pct(v.confianza_exigida, 0)} recién en {usd_redondo(conf.precio)}. O, antes de firmar, cerrar " + cerrar
        )
    else:
        accion = (
            f"**Qué hacer.** Al precio pedido la confianza ya es {pct(ped.prob, 0)}. Antes de firmar, conviene cerrar "
            + cerrar
        )
    return (
        accion + ". "
        f"La regla del mercado (el terreno vale el {round(lb.incidencia * 100)} % de las ventas) diría "
        f"{usd(lb.precio_regla)}: {usd(abs(lb.diferencia))} {'más' if lb.diferencia > 0 else 'menos'} que el "
        "equilibrio del modelo (ver [Línea base](#línea-base-la-incidencia-del-terreno))."
    )


def bloque_recomendacion(res: Resultado) -> str:
    from inmobiliario.reporte_riesgo import frase_riesgo

    p, i = res.caso.parametros, res.base.indicadores
    cercanos = _mercado(res)[:2]
    simples = _escenarios_simples(res)
    rechazos = [e for e in simples if not e.conviene]
    maximos = sorted(simples, key=lambda e: e.precio_maximo.precio)
    sostiene = [e for e in simples if e.conviene]
    pesimista = res.escenario("pesimista")
    lineas = [
        "Montos en **USD**, flujos **mensuales** desde la compra del lote (mes 0), tasas anuales. "
        "**Todas las cifras son supuestos** (proyecto, precios, costos, crédito e impuestos), a confirmar con el "
        "mercado: no son datos de ningún cliente ni de ninguna empresa.",
        "",
        "**Cuánto pagar, en tres escalones.** Cada probabilidad es la fracción de las "
        f"{miles(res.riesgo.n)} simulaciones ([Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) en que el capital "
        f"llega a la tasa exigida de {_pct_limpio(p.tasa_exigida)} pagando ese precio por el lote.",
        "",
        *_escalones(res),
        "",
        _que_hacer(res),
        "",
        f"**El caso base.** Al precio pedido, el VAN del capital a {_pct_limpio(p.tasa_exigida)} es {usd(i.van)}; la "
        f"TIR del capital propio, {pct(i.tir_capital)}, y la del proyecto sin deuda, {pct(i.tir_proyecto)}; la "
        f"utilidad sobre costo, {pct(i.utilidad_sobre_costo)}: "
        + (
            f"el proyecto gana plata, pero menos que el {_pct_limpio(p.tasa_exigida)} anual que exige el capital. "
            if i.utilidad_neta > 0 and not res.conviene
            else ("el capital llega a lo que exige. " if res.conviene else "el proyecto pierde plata. ")
        )
        + (
            f"La holgura hasta el equilibrio es de {usd(res.holgura)} ({pct(res.holgura / p.precio_terreno)} sobre "
            "el pedido). "
            if res.conviene
            else f"El precio pedido pasa el equilibrio en {usd(-res.holgura)}. "
        )
        + f"Sin el crédito constructor el equilibrio sería {usd(res.precio_maximo_sin_credito.precio)}"
        + (
            ", apenas por encima del pedido."
            if 0 <= res.precio_maximo_sin_credito.precio - p.precio_terreno < 0.1 * p.precio_terreno
            else "."
        )
        + _ventaja_del_credito(res)
        + (
            f" El equilibrio es una cifra tan firme como sus supuestos: con uno solo de los {len(simples)} escenarios "
            f"adversos, queda entre {usd_redondo(maximos[0].precio_maximo.precio)} "
            f"({maximos[0].escenario.nombre.lower()}) y {usd_redondo(maximos[-1].precio_maximo.precio)} "
            f"({maximos[-1].escenario.nombre.lower()})."
            if maximos
            else ""
        ),
        "",
        (
            "**Qué lo haría rechazar.** Moviendo una variable a la vez, el VAN cruza cero si "
            if res.conviene
            else "**Qué haría falta para que convenga.** Moviendo una variable a la vez, el VAN llega a cero si "
        )
        + " o si ".join(_frase_quiebre(q) for q in cercanos)
        + ". Son los quiebres más cercanos (tabla completa en [Sensibilidad](#sensibilidad)). "
        + (
            f"{len(rechazos)} de los {len(simples)} escenarios adversos, solos, lo hacen rechazar"
            + (
                f" (todos menos el de {', '.join(e.escenario.nombre.lower() for e in sostiene)})"
                if sostiene and rechazos
                else ""
            )
            if res.conviene
            else "Los escenarios adversos lo alejan más"
        )
        + f"; con los cuatro juntos el precio máximo es {usd(pesimista.precio_maximo.precio)}"
        + (" (ni regalado alcanza la tasa exigida)." if pesimista.precio_maximo.precio < 0 else "."),
        "",
        frase_riesgo(res),
        "",
        tabla_indicadores(res),
    ]
    return "\n".join(lineas)


def bloque_costos(res: Resultado) -> str:
    """Los tres costos agregados: cuánto baja el precio máximo con cada uno y si dan vuelta el veredicto."""
    p, pasos = res.caso.parametros, res.costos_agregados
    antes, ahora = pasos[0].precio, pasos[-1].precio
    pedido = p.precio_terreno

    def dice(precio: float) -> str:
        return "conviene" if precio >= pedido else "no conviene"

    if dice(antes) == dice(ahora):
        cambio = f"El veredicto en el caso base no cambia: al precio pedido {dice(ahora)} con y sin ellos."
    else:
        vuelta = next(x for x in pasos[1:] if dice(x.precio) == dice(ahora))
        cambio = (
            f"**Eso da vuelta el veredicto**: sin ellos, al precio pedido ({usd(pedido)}) {dice(antes)} en el caso "
            f"base; con ellos, {dice(ahora)}. El cambio llega al sumar «{vuelta.nombre.lower()}»."
        )
    lineas = [
        "La primera versión del caso no tenía imprevistos de obra, supervisión ni gastos de compra del lote. Al "
        f"sumarlos, el precio máximo del terreno baja de {usd(antes)} a **{usd(ahora)}**. {cambio}",
        "",
        "| Paso | Supuesto | Precio máximo del terreno | Cambio | Al precio pedido |",
        "|---|---:|---:|---:|:-:|",
    ]
    for x in pasos:
        valor = "" if x.clave == pasos[0].clave else _pct_limpio(float(getattr(p, x.clave)))
        cambio_usd = "" if x.clave == pasos[0].clave else ("+" if x.cambio > 0 else "") + usd(x.cambio)
        lineas.append(_fila(x.nombre, valor, usd(x.precio), cambio_usd, dice(x.precio)))
    lineas += [
        "",
        f"Los tres porcentajes son **supuestos de trabajo, no datos de mercado**: {_pct_limpio(p.imprevistos_pct)} y "
        f"{_pct_limpio(p.supervision_pct)} del costo de obra, que se gastan con el avance, y "
        f"{_pct_limpio(p.gastos_compra_pct)} del precio del lote, en el mes 0. Se cambian en `config.py` "
        "(`imprevistos_pct`, `supervision_pct` y `gastos_compra_pct`) o en la hoja «Supuestos» de la planilla. El "
        "crédito se sigue calculando sobre el costo de obra solo: estos costos los pone el capital propio.",
    ]
    return "\n".join(lineas)


def bloque_ingles(res: Resultado) -> str:
    p, i, lb, r, v = res.caso.parametros, res.base.indicadores, res.linea_base, res.riesgo, res.veredicto
    cercanos = _mercado(res)[:2]
    eq, ped, conf = (v.escalon(k) for k in ("equilibrio", "pedido", "confianza"))

    def en(q: Quiebre) -> str:
        nombres = {
            "precio_m2": "sale prices",
            "costo_obra_m2": "construction costs",
            "absorcion": "the absorption pace",
            "meses_obra": "construction",
            "mes_inicio_preventa": "the presale start",
            "descuento_preventa": "the presale discount",
            "tasa_credito": "the loan rate",
        }
        nombre = nombres[q.variable.clave]
        if q.variable.entera:
            n = round(q.cambio or 0)
            return f"{nombre} {'slips' if n > 0 else 'is shortened by'} {abs(n)} months"
        if q.variable.relativo:
            rel = q.cambio_relativo or 0.0
            return f"{nombre} {'drop' if rel < 0 else 'rise'} {abs(rel) * 100:.1f} %"
        puntos = (q.cambio or 0) * 100
        return f"{nombre} {'rises' if puntos > 0 else 'falls'} {abs(puntos):.1f} percentage points"

    palancas_en = {
        "precio_m2": "sale prices",
        "costo_obra_m2": "construction costs",
        "absorcion": "the absorption pace",
        "meses_obra": "the construction schedule",
        "tasa_credito": "the loan rate",
    }

    def usd_en(x: float) -> str:
        return f"{'−' if x < 0 else ''}USD {abs(x):,.0f}"

    def usd_en_redondo(x: float) -> str:
        return usd_en(round(x / 10_000) * 10_000)

    def pct_en(x: float) -> str:
        return f"{x * 100:.0f} %"

    rechazos = sum(not e.conviene for e in res.escenarios if e.escenario.clave != "pesimista")
    simples = sum(e.escenario.clave != "pesimista" for e in res.escenarios)
    palancas = res.sensibilidad_global[:2]
    interacciones = sum(max(0.0, g.indice.interacciones) for g in res.sensibilidad_global)
    return (
        f"**Answer** (every figure is an assumption; USD, monthly cash flows): "
        f"**{usd_en_redondo(eq.precio)} is the base-case break-even price"
        + (", not the bid**" if eq.prob < v.confianza_exigida else "**")
        + f" ({usd_en(eq.precio)} under these assumptions; {usd_en(eq.precio / p.superficie_lote_m2)} per m² of land, "
        f"{eq.precio / i.ingresos * 100:.1f} % of sales): if everything goes as in the base case, the developer's "
        f"equity earns exactly its {p.tasa_exigida * 100:.0f} % hurdle, but paying it meets the hurdle in "
        f"{pct_en(eq.prob)} of {r.n:,} correlated Monte Carlo draws (price, cost, absorption, schedule, loan rate). "
        f"At the seller's asking price ({usd_en(ped.precio)}) the deal "
        f"{'works' if v.conviene_caso_base else 'does not work'} in the base case (equity NPV {usd_en(i.van)}, "
        f"equity IRR {(i.tir_capital or 0) * 100:.1f} %, unlevered project IRR {(i.tir_proyecto or 0) * 100:.1f} %, "
        f"peak equity {usd_en(i.exposicion_capital)}) and meets the hurdle in {pct_en(ped.prob)} of the draws "
        f"({pct_en(ped.prob_asimetrica)} if the ranges are skewed to the downside). A buyer who wants "
        f"{pct_en(v.confianza_exigida)} confidence should pay no more than about {usd_en_redondo(conf.precio)}"
        + (
            (": negotiate down, or first lock in " if ped.prob < v.confianza_exigida else "; before signing, lock in ")
            if v.conviene_caso_base
            else ": do not buy at the asking price; negotiate down, and lock in "
        )
        + " and ".join(palancas_en[g.variable.clave] for g in palancas)
        + ", which explain "
        + " and ".join(pct_en(g.indice.total) for g in palancas)
        + " of the NPV variance (Sobol indices"
        + ("; interactions are small). " if interacciones < 0.1 else "). ")
        + (
            f"In the base case the deal is rejected if {en(cercanos[0])} or {en(cercanos[1])}; "
            f"{rechazos} of the {simples} single adverse scenarios turn the NPV negative. "
            if v.conviene_caso_base
            else f"The deal would break even at the asking price if {en(cercanos[0])} or {en(cercanos[1])}. "
        )
        + f"Site contingency, supervision and closing costs are working assumptions, not market data; without them "
        f"the break-even would be {usd_en(res.costos_agregados[0].precio)}. The market rule of thumb "
        f"(land = {lb.incidencia * 100:.0f} % of sales) would pay {usd_en(lb.precio_regla)}, "
        f"{usd_en(abs(lb.diferencia))} {'more' if lb.diferencia > 0 else 'less'} than the model: it ignores the time "
        "between paying for the land and collecting the sales, the absorption pace and the construction loan. "
        "An Excel workbook written with live formulas (`=NPV`, `=IRR`) reproduces the model cell by cell."
    )


def _valor_parametro(clave: str, valor: object) -> str:
    unidad = DESCRIPCIONES[clave][1]
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    assert isinstance(valor, int | float)
    if unidad.startswith("USD"):
        return usd(valor)
    if unidad == "m²":
        return f"{miles(valor)} m²"
    if unidad in ("unidades", "meses", "mes"):
        return str(round(valor))
    if unidad == "unidades por mes":
        return decimal(valor, 1)
    return _pct_limpio(float(valor))


def bloque_datos(res: Resultado) -> str:
    p, i = res.caso.parametros, res.base.indicadores
    lineas = [
        "| Supuesto | Valor | Unidad | Qué es |",
        "|---|---:|---|---|",
    ]
    for clave, valor in asdict(p).items():
        nombre, unidad, rotulo = DESCRIPCIONES[clave]
        lineas.append(_fila(f"{nombre} (`{clave}`)", _valor_parametro(clave, valor), unidad, rotulo))
    lineas += [
        "",
        f"**La mezcla de tipologías** ({p.unidades} departamentos, {miles(p.m2_vendibles)} m² vendibles, "
        f"{miles(p.m2_construidos)} m² construidos con una eficiencia de {_pct_limpio(EFICIENCIA)}):",
        "",
        "| Tipología | Unidades | m² por unidad | Precio de lista por m² | Precio de lista por unidad |",
        "|---|---:|---:|---:|---:|",
    ]
    for t in TIPOLOGIAS:
        lineas.append(_fila(t.nombre, str(t.unidades), miles(t.m2), usd(t.precio_m2), usd(t.m2 * t.precio_m2)))
    lineas += [
        "",
        f"Precio de lista promedio: {usd(p.precio_m2)} por m² vendible; cada venta del modelo es una unidad promedio "
        f"de la mezcla ({usd(p.precio_m2 * p.m2_vendibles / p.unidades)} de lista). Calendario que sale de los "
        f"supuestos: proyecto y permisos en los meses 1 a {p.meses_proyecto}, obra del {p.meses_proyecto + 1} al "
        f"{p.meses_proyecto + p.meses_obra}, preventa desde el {p.mes_inicio_preventa} "
        f"({decimal(i.unidades_preventa, 0)} unidades antes de la entrega), entrega en el {i.mes_entrega}, "
        "última venta "
        f"en el {i.mes_ultima_venta} y cierre en el {i.mes_cierre}.",
    ]
    return "\n".join(lineas)


def bloque_linea_base(res: Resultado) -> str:
    p, lb = res.caso.parametros, res.linea_base
    pasos = {x.clave: x for x in lb.cadena}
    explicacion = {
        "sin_tiempo": f"Tasa exigida 0 %, las {p.unidades} unidades firmadas el mes {p.mes_inicio_preventa}, "
        "sin crédito: "
        "el precio que deja utilidad cero",
        "tiempo": f"La misma venta, a la tasa exigida de {_pct_limpio(p.tasa_exigida)}",
        "absorcion": f"Al ritmo del caso base: {decimal(p.absorcion, 1)} unidades por mes, hasta el mes "
        f"{res.base.indicadores.mes_ultima_venta}",
        "deuda": f"Con el crédito: {_pct_limpio(p.credito_pct)} de la obra al {_pct_limpio(p.tasa_credito)} "
        "(es el precio máximo del modelo)",
    }
    lineas = [
        f"La regla: **el terreno vale el {round(lb.incidencia * 100)} % de las ventas**. Con ventas por "
        f"{usd(lb.ventas)}, paga **{usd(lb.precio_regla)}**; el modelo, **{usd(lb.precio_modelo)}**. La regla paga "
        f"{usd(abs(lb.diferencia))} {'de más' if lb.diferencia > 0 else 'de menos'} "
        f"({pct(abs(lb.diferencia) / lb.precio_modelo)} del precio del modelo). Pagando lo de la regla, el VAN del "
        f"capital es {usd(lb.van_regla)} y la TIR del capital, {pct(lb.tir_capital_regla)}, "
        f"{'menos' if (lb.tir_capital_regla or 0) < p.tasa_exigida else 'más'} que el {_pct_limpio(p.tasa_exigida)} "
        "exigido; "
        + (
            f"la utilidad sobre costo sigue siendo positiva ({pct(lb.utilidad_sobre_costo_regla)}), pero no dice "
            "cuándo llega."
            if lb.utilidad_sobre_costo_regla > 0
            else f"y la utilidad sobre costo es {pct(lb.utilidad_sobre_costo_regla)}."
        ),
        "",
        "| Paso | Qué cambia | Precio máximo del terreno | Cambio |",
        "|---|---|---:|---:|",
    ]
    for x in lb.cadena:
        cambio = "" if x.clave == "sin_tiempo" else ("+" if x.cambio >= 0 else "") + usd(x.cambio)
        lineas.append(_fila(x.nombre, explicacion[x.clave], usd(x.precio), cambio))
    lineas += [
        "",
        f"- **El tiempo** ({usd(pasos['tiempo'].cambio)}). El terreno se paga en el mes 0 y, con las {p.unidades} "
        f"unidades firmadas el mes {p.mes_inicio_preventa}, el cobro medio de las ventas cae en el mes "
        f"{decimal(lb.mes_cobro_medio, 1)}: a {_pct_limpio(p.tasa_exigida)} anual, un dólar cobrado ese mes vale "
        f"{decimal(lb.descuento_cobro_medio, 2)} hoy. La regla cuenta las ventas como si se cobraran el día de la "
        "compra.",
        f"- **La absorción** ({usd(pasos['absorcion'].cambio)}). A {decimal(p.absorcion, 1)} unidades por mes la "
        f"última venta llega en el mes {res.base.indicadores.mes_ultima_venta}: los cobros se corren, el marketing "
        "y los gastos generales duran más y el capital queda puesto más tiempo." + _mezcla_de_precios(res),
        f"- **La deuda** ({'+' if pasos['deuda'].cambio >= 0 else ''}{usd(pasos['deuda'].cambio)}). El crédito "
        f"cuesta {_pct_limpio(p.tasa_credito)} y reemplaza capital que exige {_pct_limpio(p.tasa_exigida)}; además, "
        "los intereses se descuentan del IUE. Sin crédito el precio máximo sería "
        f"{usd(res.precio_maximo_sin_credito.precio)}.",
        "",
        "El orden importa (cada paso se mide con los anteriores ya puestos); el total no: la cadena siempre termina "
        "en el precio del modelo.",
    ]
    return "\n".join(lineas)


def _mezcla_de_precios(res: Resultado) -> str:
    """El otro efecto del paso de la absorción: lo firmado después de la entrega va sin descuento."""
    p, i, lb = res.caso.parametros, res.base.indicadores, res.linea_base
    despues = p.unidades - i.unidades_preventa
    if abs(lb.ventas - lb.ventas_venta_inmediata) < 0.5 or despues <= 0:
        return ""
    verbo = "restaría" if lb.absorcion_sin_descuento < 0 else "sumaría"
    return (
        f" El paso trae además otro efecto: a este ritmo, {decimal(despues, 0)} unidades se firman después de la "
        f"entrega, a precio de lista sin el descuento de preventa, y las ventas pasan de "
        f"{usd(lb.ventas_venta_inmediata)} a {usd(lb.ventas)}. Sin descuento de preventa en las dos variantes, el "
        f"ritmo solo {verbo} {usd(abs(lb.absorcion_sin_descuento))}."
    )


def _rangos_comparables(res: Resultado) -> str:
    """Si el precio de venta y el costo de obra se mueven lo mismo en el tornado, decirlo."""
    variables = {b.variable.clave: b.variable for b in res.tornado}
    precio, costo = variables.get("precio_m2"), variables.get("costo_obra_m2")
    if precio is None or costo is None or not (precio.relativo and costo.relativo) or precio.rango != costo.rango:
        return ""
    return (
        f" El precio de venta y el costo de obra se mueven el mismo {_rango_tornado(precio)} para que sus barras se "
        "puedan comparar."
    )


def _formulas_planilla(res: Resultado) -> tuple[int, int, int]:
    """Filas de meses, columnas de flujos y fórmulas de la planilla."""
    wb = libro(res.caso.parametros)
    formulas = sum(
        1
        for hoja in wb.worksheets
        for fila in hoja.iter_rows()
        for c in fila
        if isinstance(c.value, str) and c.value.startswith("=")
    )
    hoja = wb["Flujos"]
    return hoja.max_row - 1, hoja.max_column - 1, formulas


def bloque_validacion(res: Resultado) -> str:
    a = flujos(CASO_A)
    b = flujos(CASO_B)
    tir_a = (1 + (a.indicadores.tir_capital or 0)) ** (1 / 12) - 1
    iguales = sum(
        abs(x - y) < 1e-9 for clave, mano in FLUJOS_B.items() for x, y in zip(getattr(b, clave), mano, strict=True)
    )
    total = sum(len(v) for v in FLUJOS_B.values())
    pm_b = precio_maximo_terreno(CASO_B).precio
    ib = b.indicadores
    filas_f, columnas_f, n_formulas = _formulas_planilla(res)
    lineas = [
        "| Caso | Qué se compara | A mano | Modelo |",
        "|---|---|---:|---:|",
        _fila(
            "A: una venta",
            "Flujo",
            "; ".join(_miles_usd(x) for x in FLUJO_A),
            "; ".join(_miles_usd(x) for x in a.flujo_capital),
        ),
        _fila("A: una venta", "TIR mensual", pct(TIR_MENSUAL_A, 4), pct(tir_a, 4)),
        _fila("A: una venta", "VAN a 10 % mensual", "0,00", decimal(a.indicadores.van, 2)),
        _fila(
            "B: todos los componentes",
            f"{len(FLUJOS_B)} series × {len(b.meses)} meses",
            f"{total} valores",
            f"{iguales} iguales",
        ),
        _fila(
            "B: todos los componentes",
            f"VAN del capital a {pct(TASA_MENSUAL_B, 0)} mensual",
            decimal(VAN_B, 2),
            decimal(ib.van, 2),
        ),
        _fila(
            "B: todos los componentes",
            "Exposición máxima",
            f"{decimal(EXPOSICION_B[0], 2)} (mes {EXPOSICION_B[1]})",
            f"{decimal(ib.exposicion_capital, 2)} (mes {ib.mes_exposicion_capital})",
        ),
        _fila(
            "B: todos los componentes",
            "Cobertura mínima",
            f"{decimal(COBERTURA_MINIMA_B[0], 3)} (mes {COBERTURA_MINIMA_B[1]})",
            f"{decimal(ib.cobertura_minima or 0, 3)} (mes {ib.mes_cobertura_minima})",
        ),
        _fila("B: todos los componentes", "Precio máximo del terreno", decimal(PRECIO_MAXIMO_B, 2), decimal(pm_b, 2)),
        "",
        f"**La planilla** `outputs/evaluacion.xlsx` tiene el caso base con {miles(n_formulas)} fórmulas de Excel: "
        f"{filas_f} meses × {columnas_f} columnas en «Flujos» y los indicadores con `=NPV(...)` e `=IRR(...)` en "
        "«Indicadores». Ningún flujo está copiado de Python: solo los supuestos son valores. "
        "`tests/test_planilla.py` la evalúa con la librería [`formulas`](https://pypi.org/project/formulas/) (un "
        "motor de cálculo de Excel en Python, independiente de este código) y compara cada celda de cada mes y cada "
        "indicador con el modelo, en el caso base y en otros tres casos (intereses pagados, venta solo contra "
        "entrega y la combinación pesimista).",
    ]
    return "\n".join(lineas)


def bloque_sensibilidad(res: Resultado) -> str:
    p, i = res.caso.parametros, res.base.indicadores
    lineas = [
        f"**Escenarios adversos**, al precio pedido de {usd(p.precio_terreno)} (VAN del capital a "
        f"{_pct_limpio(p.tasa_exigida)}):",
        "",
        "| Escenario | VAN del capital | TIR del capital | TIR del proyecto | Precio máximo del terreno "
        "| ¿Se compra al precio pedido? |",
        "|---|---:|---:|---:|---:|:-:|",
        _fila(
            "Caso base",
            usd(i.van),
            pct(i.tir_capital),
            pct(i.tir_proyecto),
            usd(res.precio_maximo.precio),
            "sí" if res.conviene else "**no**",
        ),
    ]
    for e in res.escenarios:
        lineas.append(
            _fila(
                e.escenario.nombre,
                usd(e.van),
                pct(e.tir_capital),
                pct(e.tir_proyecto),
                usd(e.precio_maximo.precio),
                "sí" if e.conviene else "**no**",
            )
        )
    lineas += [
        "",
        "**Quiebres**: cuánto tiene que moverse cada variable, sola, para que el VAN del capital cruce cero al precio "
        "pedido, de la más cercana a la más lejana (por cambio relativo). "
        + (
            "Como el caso base conviene, se buscan en el sentido adverso: qué lo haría rechazar."
            if res.conviene
            else "Como el caso base no conviene, se buscan en el sentido favorable: qué haría falta para que convenga."
        ),
        "",
        "| # | Variable | Caso base | Quiebre | Cambio | Cambio relativo |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for k, q in enumerate(res.quiebres, start=1):
        lineas.append(
            _fila(
                str(k),
                q.variable.nombre,
                _valor_variable(q.variable, q.base),
                _valor_variable(q.variable, q.valor) if q.valor is not None else "no cruza",
                _cambio(q),
                pct(q.cambio_relativo, signo=True) if q.cambio_relativo is not None else "—",
            )
        )
    tasa = next(q for q in res.quiebres if q.variable.clave == "tasa_exigida")
    primera, segunda = res.tornado[0], res.tornado[1]
    lineas += [
        "",
        f"El quiebre de la tasa exigida, {pct(tasa.valor)}, es la TIR del capital: es la misma cuenta vista desde el "
        f"otro lado. En el tornado, con los rangos elegidos, lo que más mueve el VAN es "
        f"{CON_ARTICULO[primera.variable.clave]} ({_rango_tornado(primera.variable)}: de "
        f"{usd(min(primera.van_bajo, primera.van_alto))} a {usd(max(primera.van_bajo, primera.van_alto))}) y, "
        f"después, {CON_ARTICULO[segunda.variable.clave]} ({_rango_tornado(segunda.variable)}: de "
        f"{usd(min(segunda.van_bajo, segunda.van_alto))} a {usd(max(segunda.van_bajo, segunda.van_alto))})."
        + _rangos_comparables(res)
        + " El ancho de cada barra depende del rango que se le da a la variable; los quiebres, no: por eso la "
        "recomendación se apoya en ellos.",
    ]
    return "\n".join(lineas)


def bloques(res: Resultado) -> dict[str, str]:
    """Contenido de cada bloque del README, por nombre (el principal es ""), en el orden de ``BLOQUES``."""
    from inmobiliario.reporte_riesgo import bloque_decision, bloque_riesgo, bloque_titular

    contenido = {
        "": bloque_recomendacion(res),
        "costos": bloque_costos(res),
        "ingles": bloque_ingles(res),
        "datos": bloque_datos(res),
        "linea-base": bloque_linea_base(res),
        "validacion": bloque_validacion(res),
        "sensibilidad": bloque_sensibilidad(res),
        "riesgo": bloque_riesgo(res),
        "titular": bloque_titular(res),
        "decision": bloque_decision(res),
    }
    return {nombre: contenido[nombre] for nombre in BLOQUES}


def marcas(nombre: str) -> tuple[str, str]:
    """Marcas de un bloque del README: ``<!-- cifras:inicio -->`` o ``<!-- cifras-datos:inicio -->``."""
    if not nombre:
        return MARCA_INICIO, MARCA_FIN
    return f"<!-- cifras-{nombre}:inicio -->", f"<!-- cifras-{nombre}:fin -->"


def reporte_md(res: Resultado, figuras: list[Path], raiz_figuras: str) -> str:
    contenido = bloques(res)
    titulos = {
        "flujos.png": "Caja mensual por componente y caja acumulada",
        "deuda.png": "Saldo del crédito, tope y cobertura con ventas firmadas",
        "linea_base.png": "De la regla al precio máximo del modelo, paso a paso",
        "precio_tasa.png": "Precio máximo del terreno según la tasa exigida",
        "escenarios.png": "Precio máximo del terreno en cada escenario adverso",
        "tornado.png": "Tornado del VAN del capital al precio pedido",
    }
    from inmobiliario.reporte_riesgo import TITULOS_RIESGO

    titulos |= TITULOS_RIESGO
    lineas = [
        "# Reporte: cuánto pagar por un terreno",
        "",
        f"> {AVISO}",
        "",
        "Generado por `python -m inmobiliario report`. Se regenera igual con `make reproducir`.",
        "",
        "## En una tabla",
        "",
        contenido["titular"],
        "",
        "## Recomendación",
        "",
        contenido[""],
        "",
        "## Imprevistos, supervisión y gastos de compra",
        "",
        contenido["costos"],
        "",
        "## Supuestos",
        "",
        contenido["datos"],
        "",
        "## Línea base: la incidencia del terreno",
        "",
        contenido["linea-base"],
        "",
        "## Validación",
        "",
        contenido["validacion"],
        "",
        "## Sensibilidad",
        "",
        contenido["sensibilidad"],
        "",
        "## Riesgo: cuánto creerle al precio máximo",
        "",
        contenido["riesgo"],
        "",
        "## Mapa de decisión, crédito y cascada",
        "",
        contenido["decision"],
        "",
        "## Figuras",
        "",
    ]
    for ruta in figuras:
        lineas += [f"![{titulos[ruta.name]}]({raiz_figuras}/{ruta.name})", ""]
    return "\n".join(lineas).rstrip()


def actualizar_readme(ruta: Path, res: Resultado) -> bool:
    """Reemplaza los bloques de cifras del README. Devuelve False si no encuentra el principal.

    Cada bloque va entre sus marcas (:func:`marcas`); los que no están en el README se saltean.
    """
    if not ruta.exists():
        return False
    texto = ruta.read_text(encoding="utf-8")
    nuevo = texto
    encontrado = False
    for nombre, contenido in bloques(res).items():
        inicio_m, fin_m = marcas(nombre)
        inicio, fin = nuevo.find(inicio_m), nuevo.find(fin_m)
        if inicio < 0 or fin < inicio:
            continue
        encontrado = encontrado or nombre == ""
        nuevo = nuevo[: inicio + len(inicio_m)] + "\n" + contenido + "\n" + nuevo[fin:]
    if not encontrado:
        return False
    if nuevo != texto:
        ruta.write_text(nuevo, encoding="utf-8", newline="\n")
    return True
