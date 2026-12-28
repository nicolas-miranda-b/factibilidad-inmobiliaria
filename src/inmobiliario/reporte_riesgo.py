"""Figuras y bloques del README del riesgo y de la decisión (Monte Carlo, Sobol, mapa, crédito y cascada).

``python -m inmobiliario report`` escribe, además de las de :mod:`inmobiliario.reporte`:

* ``docs/img/riesgo_van.png``: la distribución del VAN y dónde caen los escenarios deterministas;
* ``docs/img/confianza.png``: la probabilidad de llegar a la tasa exigida según lo que se pague;
* ``docs/img/abanico_caja.png``: la caja acumulada del capital propio, con su abanico;
* ``docs/img/sobol.png``: qué parte de la varianza del VAN explica cada variable;
* ``docs/img/mapa_decision.png``: el precio máximo en la grilla precio × costo y la frontera VAN = 0;
* ``docs/img/estructura_capital.png``: el precio máximo según el crédito y su tasa, y el riesgo;
* ``docs/img/cascada.png``: de las ventas al precio máximo del terreno;
* los bloques ``cifras-riesgo`` y ``cifras-decision`` del README.

Usa la paleta y los ayudantes de :mod:`inmobiliario.reporte` (que importa este módulo dentro de
sus funciones, así no hay ciclo).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

from inmobiliario.analisis import Resultado
from inmobiliario.config import Incierta
from inmobiliario.formato import decimal, miles, millones, pct, usd, usd_miles, usd_redondo
from inmobiliario.reporte import (
    CON_ARTICULO,
    EJE,
    GRILLA,
    OSCURO,
    RESTA,
    SERIE,
    SUMA,
    SUPERFICIE,
    TINTA,
    TINTA_2,
    _aviso,
    _eje_limpio,
    _fila,
    _miles_usd,
    _pct_limpio,
)
from inmobiliario.riesgo import prob_conviene

FIGURAS_RIESGO = (
    "riesgo_van.png",
    "confianza.png",
    "abanico_caja.png",
    "sobol.png",
    "mapa_decision.png",
    "estructura_capital.png",
    "cascada.png",
)
TITULOS_RIESGO = {
    "riesgo_van.png": "Distribución del VAN del capital y escenarios deterministas",
    "confianza.png": "Probabilidad de llegar a la tasa exigida según el precio del terreno",
    "abanico_caja.png": "Abanico de la caja acumulada del capital propio",
    "sobol.png": "Índices de Sobol del VAN",
    "mapa_decision.png": "Mapa de decisión: precio de venta × costo de obra",
    "estructura_capital.png": "Precio máximo según el crédito y su tasa, y el riesgo de cada nivel de crédito",
    "cascada.png": "De las ventas al precio máximo del terreno",
}
NEUTRO = "#eeeeee"  # el punto medio del mapa divergente: gris, sin tono


def _encabezado(figura: Figure, titulo: str, subtitulo: str) -> None:
    """Título arriba y subtítulo debajo, anclados por arriba: el subtítulo puede tener dos renglones."""
    alto = figura.get_figheight() * 72  # puntos
    figura.text(0.03, 1 - 10 / alto, titulo, fontsize=12, color=TINTA, weight="bold", va="top")
    figura.text(0.03, 1 - 30 / alto, subtitulo, fontsize=8.5, color=TINTA_2, va="top", linespacing=1.4)


def _pct_eje(valor: float, _: object = None) -> str:
    return f"{valor:.0f} %".replace("-", "−")


# --------------------------------------------------------------------------- #
# Figuras
# --------------------------------------------------------------------------- #


def figura_riesgo_van(res: Resultado, ruta: Path) -> None:
    """Histograma del VAN simulado y, debajo, el VAN de cada escenario determinista con su percentil."""
    r, p = res.riesgo, res.caso.parametros
    figura, (arriba, abajo) = plt.subplots(
        2, 1, figsize=(10.0, 7.2), dpi=150, sharex=True, gridspec_kw={"height_ratios": [2.0, 1.25]}
    )
    figura.subplots_adjust(left=0.30, right=0.95, top=0.84, bottom=0.10, hspace=0.10)
    ancho = r.supuestos.ancho_histograma / 1e3
    for borde, cuenta in r.histograma:
        x = borde / 1e3
        color = RESTA if borde < 0 else SUMA
        arriba.bar(x + ancho / 2, 100 * cuenta / r.n, width=ancho * 0.92, color=color, linewidth=0)
    techo = max(100 * c / r.n for _, c in r.histograma) * 1.30
    arriba.set_ylim(0, techo)
    arriba.axvline(0, color=TINTA, linewidth=1.0)
    for valor, texto, lado in (
        (r.valor_en_riesgo, f"el 5 % peor queda debajo\nde {usd_miles(r.valor_en_riesgo)}", "right"),
        (r.van_base, f"caso base\n(determinista):\n{usd_miles(r.van_base)}", "left" if r.van_base >= 0 else "right"),
    ):
        arriba.axvline(valor / 1e3, color=TINTA_2, linewidth=0.9)
        corrido = valor / 1e3 + (12 if lado == "left" else -12)
        arriba.text(corrido, techo * 0.97, texto, va="top", ha=lado, fontsize=7.5, color=TINTA)
    izquierda = min(b for b, _ in r.histograma) / 1e3
    arriba.text(
        izquierda,
        techo * 0.45,
        f"VAN < 0 en el\n{pct(r.prob_van_negativo)} de las\nsimulaciones",
        ha="left",
        va="center",
        fontsize=8.5,
        color=TINTA,
        weight="bold",
    )
    derecha = max(b for b, _ in r.histograma) / 1e3 + ancho
    arriba.text(
        derecha,
        techo * 0.45,
        f"VAN ≥ 0 en el\n{pct(1 - r.prob_van_negativo)}",
        ha="right",
        va="center",
        fontsize=8.5,
        color=TINTA,
        weight="bold",
    )
    arriba.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f} %"))
    arriba.set_ylabel("Simulaciones (%)")
    _eje_limpio(arriba)
    leyenda = [Patch(facecolor=RESTA, label="No llega a la tasa exigida"), Patch(facecolor=SUMA, label="Llega")]
    arriba.legend(handles=leyenda, loc="upper right", frameon=False, fontsize=8, labelcolor=TINTA)

    filas = [("Caso base", r.van_base, None)] + [(e.escenario.nombre, e.van, e.probabilidad) for e in r.escenarios]
    y = list(range(len(filas)))[::-1]
    for yi, (nombre, van, _prob) in zip(y, filas, strict=True):
        abajo.plot([0, van / 1e3], [yi, yi], color=GRILLA, linewidth=2.0, zorder=1)
        abajo.plot(
            [van / 1e3],
            [yi],
            marker="o",
            markersize=7,
            color=OSCURO if nombre == "Caso base" else (RESTA if van < 0 else SUMA),
            markeredgecolor=SUPERFICIE,
            markeredgewidth=1.5,
            zorder=3,
        )
        percentil = r.van.acumulada(van)
        abajo.annotate(
            f"{pct(percentil, 0)} de las simulaciones, peor",
            (van / 1e3, yi),
            xytext=(10 if van >= 0 or nombre.startswith("Combinación") else -10, 0),
            textcoords="offset points",
            ha="left" if van >= 0 or nombre.startswith("Combinación") else "right",
            va="center",
            fontsize=7.5,
            color=TINTA_2,
        )
    rotulos = []
    for nombre, _, prob in filas:
        if prob is None:
            rotulos.append(nombre)
        else:
            corto = nombre.replace("Combinación pesimista (las cuatro juntas)", "Las cuatro juntas")
            rotulos.append(f"{corto}\n(probabilidad: {pct(prob, 1 if prob >= 0.01 else 2)})")
    abajo.set_yticks(y, rotulos)
    abajo.tick_params(axis="y", labelsize=7.5, colors=TINTA)
    abajo.set_ylim(-0.6, len(filas) - 0.4)
    abajo.axvline(0, color=TINTA, linewidth=1.0)
    abajo.xaxis.set_major_formatter(FuncFormatter(_miles_usd))
    abajo.set_xlabel(f"VAN del capital a {_pct_limpio(p.tasa_exigida)} anual, al precio pedido; miles de USD")
    _eje_limpio(abajo, "x")
    _encabezado(
        figura,
        f"Al precio pedido, el capital no llega al {_pct_limpio(p.tasa_exigida)} en "
        f"{round(100 * r.prob_van_negativo)} de cada 100 simulaciones",
        f"{miles(r.n)} simulaciones de precio, costo, absorción, plazo y tasa del crédito a la vez"
        + ". Abajo, el VAN de cada escenario del README,\nla probabilidad de que sus variables salgan igual "
        "o peor y la parte de las simulaciones con un VAN menor.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_confianza(res: Resultado, ruta: Path) -> None:
    """P(VAN ≥ 0) según el precio que se pague por el terreno, con las dos variantes."""
    r, p = res.riesgo, res.caso.parametros
    precios = [10_000.0 * k for k in range(0, 141)]
    series = (
        ("Principal: simétrica, con correlaciones", r.precio_maximo.ordenados, SERIE[0]),
        ("Sin correlaciones", r.independiente.precio_maximo.ordenados, SERIE[1]),
        ("Asimétrica: más para perder que para ganar", r.asimetrica.precio_maximo.ordenados, SERIE[2]),
    )
    figura, eje = plt.subplots(figsize=(10.0, 5.6), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.95, top=0.80, bottom=0.14)
    for nombre, ordenados, color in series:
        eje.plot(
            [x / 1e3 for x in precios],
            [100 * prob_conviene(ordenados, x) for x in precios],
            color=color,
            linewidth=2.0,
            label=nombre,
        )
    for valor, texto in (
        (p.precio_terreno, f"precio pedido\n{usd_miles(p.precio_terreno)}"),
        (res.precio_maximo.precio, f"máximo del caso base\n{usd_miles(res.precio_maximo.precio)}"),
    ):
        eje.axvline(valor / 1e3, color=EJE, linewidth=0.9, zorder=0)
        izquierda = valor == min(p.precio_terreno, res.precio_maximo.precio)  # cada rótulo, de su lado de afuera
        eje.text(
            valor / 1e3 + (-8 if izquierda else 8),
            99,
            texto,
            va="top",
            ha="right" if izquierda else "left",
            fontsize=7.5,
            color=TINTA_2,
        )
    marcas = [
        (p.precio_terreno, prob_conviene(r.precio_maximo.ordenados, p.precio_terreno)),
        (res.precio_maximo.precio, prob_conviene(r.precio_maximo.ordenados, res.precio_maximo.precio)),
    ]
    ochenta = next(x for c, x in r.confianza if abs(c - 0.8) < 1e-9)
    marcas.append((ochenta, 0.8))
    for x, prob in marcas:
        eje.plot([x / 1e3], [100 * prob], marker="o", markersize=7, color=OSCURO, markeredgecolor=SUPERFICIE, zorder=4)
        eje.annotate(
            f"{usd_miles(x)}: {pct(prob, 0)}",
            (x / 1e3, 100 * prob),
            xytext=(7, 5),
            textcoords="offset points",
            ha="left",
            va="bottom",
            fontsize=8,
            color=TINTA,
            bbox={"boxstyle": "square,pad=0.1", "fc": SUPERFICIE, "ec": "none"},
        )
    eje.set_xlim(0, precios[-1] / 1e3)
    eje.set_ylim(0, 100)
    eje.yaxis.set_major_formatter(FuncFormatter(_pct_eje))
    eje.xaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_xlabel("Precio que se paga por el terreno, miles de USD")
    eje.set_ylabel(f"Probabilidad de que el capital rinda {_pct_limpio(p.tasa_exigida)} o más")
    _eje_limpio(eje, "both")
    eje.legend(loc="lower left", frameon=False, fontsize=8, labelcolor=TINTA)
    _encabezado(
        figura,
        f"Para comprar con 80 % de confianza, pagar como máximo {usd_redondo(ochenta)}, no "
        f"{usd_redondo(res.precio_maximo.precio)}",
        "Cada curva es la fracción de simulaciones en que el capital llega a la tasa exigida pagando ese precio. "
        "La forma de la\nincertidumbre pesa más que las correlaciones: con rangos asimétricos la curva se corre a "
        "la izquierda.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_abanico(res: Resultado, ruta: Path) -> None:
    """Caja acumulada del capital propio: bandas del 90 % y del 50 % de las simulaciones, mediana y caso base."""
    r = res.riesgo
    a = r.abanico
    meses_ = list(a.meses)

    def k(q: float) -> list[float]:
        return [v / 1e3 for v in a.cuantiles[q]]

    figura, eje = plt.subplots(figsize=(10.0, 5.6), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.95, top=0.80, bottom=0.13)
    eje.fill_between(
        meses_, k(0.05), k(0.95), color=SERIE[0], alpha=0.14, linewidth=0, label="90 % de las simulaciones"
    )
    eje.fill_between(
        meses_, k(0.25), k(0.75), color=SERIE[0], alpha=0.32, linewidth=0, label="50 % de las simulaciones"
    )
    eje.plot(meses_, k(0.5), color=OSCURO, linewidth=2.0, label="Mediana")
    eje.plot(meses_, [v / 1e3 for v in a.base], color=TINTA, linewidth=1.0, label="Caso base (determinista)")
    eje.axhline(0, color=TINTA_2, linewidth=0.8)
    peor = min(range(len(meses_)), key=lambda t: a.cuantiles[0.05][t])
    eje.annotate(
        f"necesidad máxima de capital: mediana {millones(r.exposicion.cuantil(0.5))};\n"
        f"en el 5 % de las simulaciones, más de {millones(r.exposicion.cuantil(0.95))}",
        (peor, a.cuantiles[0.05][peor] / 1e3),
        xytext=(0, -12),
        textcoords="offset points",
        ha="center",
        va="top",
        fontsize=8,
        color=TINTA,
    )
    final = len(meses_) - 1
    eje.annotate(
        f"al cierre, mediana {millones(a.cuantiles[0.5][final])}",
        (final, a.cuantiles[0.5][final] / 1e3),
        xytext=(-6, 10),
        textcoords="offset points",
        ha="right",
        va="bottom",
        fontsize=8,
        color=TINTA,
    )
    abajo = min(a.cuantiles[0.05]) / 1e3
    eje.set_ylim(abajo * 1.35, max(a.cuantiles[0.95]) / 1e3 * 1.15)
    eje.set_xlim(0, final)
    eje.xaxis.set_major_locator(MultipleLocator(6))
    eje.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_xlabel("Mes desde la compra del lote (las simulaciones que cierran antes quedan en su saldo final)")
    eje.set_ylabel("Caja acumulada del capital propio, miles de USD")
    _eje_limpio(eje, "both")
    eje.legend(loc="upper left", frameon=False, fontsize=8, labelcolor=TINTA)
    _encabezado(
        figura,
        f"El capital puesto llega a {millones(r.exposicion.cuantil(0.5))} (mediana) y pasa de "
        f"{millones(r.exposicion.cuantil(0.95))} en el 5 % peor",
        "Caja acumulada del capital propio mes a mes en las simulaciones del Monte Carlo, al precio pedido: "
        "la absorción y el plazo\nmueven cuándo vuelve la plata; el precio y el costo, cuánto.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_sobol(res: Resultado, ruta: Path) -> None:
    """Primer orden e interacciones de cada variable, con el error del índice total."""
    globales = list(res.sensibilidad_global)[::-1]
    puesto = {b.variable.clave: k + 1 for k, b in enumerate(res.tornado)}
    figura, eje = plt.subplots(figsize=(10.0, 4.8), dpi=150)
    figura.subplots_adjust(left=0.20, right=0.80, top=0.78, bottom=0.15)
    for y, g in enumerate(globales):
        primero = max(0.0, g.indice.primer_orden) * 100
        resto = max(0.0, g.indice.interacciones) * 100
        eje.barh(y, primero, height=0.56, color=SERIE[0], edgecolor=SUPERFICIE, linewidth=1.0)
        eje.barh(y, resto, left=primero, height=0.56, color=SERIE[2], edgecolor=SUPERFICIE, linewidth=1.0)
        total = g.indice.total * 100
        eje.errorbar(total, y, xerr=2 * g.indice.error_total * 100, color=TINTA_2, capsize=3, linewidth=0.9)
        eje.text(
            max(total, primero + resto) + 2 * g.indice.error_total * 100 + 1.2,
            y,
            f"{decimal(total, 1)} %  (tornado: {puesto[g.variable.clave]}.º)",
            va="center",
            fontsize=8,
            color=TINTA,
        )
    eje.set_yticks(range(len(globales)), [g.variable.nombre for g in globales])
    eje.tick_params(axis="y", labelsize=8.5, colors=TINTA)
    eje.set_xlim(0, max(g.indice.total for g in globales) * 100 * 1.12)
    eje.xaxis.set_major_formatter(FuncFormatter(_pct_eje))
    eje.set_xlabel("Parte de la varianza del VAN del capital (índice de Sobol total, con ± 2 errores estándar)")
    _eje_limpio(eje, "x")
    leyenda = [
        Patch(facecolor=SERIE[0], label="Sola (primer orden)"),
        Patch(facecolor=SERIE[2], label="En combinación con otras"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.86),
        ncol=2,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.0,
    )
    primera = res.sensibilidad_global[0]
    interacciones = sum(max(0.0, g.indice.interacciones) for g in res.sensibilidad_global)
    _encabezado(
        figura,
        f"{CON_ARTICULO[primera.variable.clave].capitalize()} explica "
        f"{pct(primera.indice.total, 0)} de la varianza del VAN; las interacciones, {pct(interacciones, 0)}",
        "Índices de Sobol con las cinco variables moviéndose a la vez en sus rangos (sin correlaciones). "
        "Entre paréntesis, el puesto en el tornado.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def _frontera(res: Resultado) -> tuple[list[float], list[float]]:
    puntos = [(100 * precio, 100 * costo) for costo, precio in res.mapa.frontera if precio is not None]
    return [x for x, _ in puntos], [y for _, y in puntos]


def pendiente_frontera(res: Resultado) -> float:
    """Puntos de precio de venta que pide cada punto de costo de obra, a lo largo de la frontera."""
    xs, ys = _frontera(res)
    return (xs[-1] - xs[0]) / (ys[-1] - ys[0])


def figura_mapa(res: Resultado, ruta: Path) -> None:
    """Precio máximo del terreno en la grilla precio × costo, centrado en el precio pedido, y la frontera."""
    m, p = res.mapa, res.caso.parametros
    figura, eje = plt.subplots(figsize=(10.0, 6.6), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.86, top=0.82, bottom=0.12)
    mapa_color = LinearSegmentedColormap.from_list("decision", [RESTA, NEUTRO, SUMA])
    valores = [[x / 1e3 for x in fila] for fila in m.precio_maximo]
    planos = [x for fila in valores for x in fila]
    norma = TwoSlopeNorm(vmin=min(planos), vcenter=p.precio_terreno / 1e3, vmax=max(planos))
    paso_x = (m.precios[1] - m.precios[0]) * 100
    paso_y = (m.costos[1] - m.costos[0]) * 100
    bordes_x = [100 * x - paso_x / 2 for x in m.precios] + [100 * m.precios[-1] + paso_x / 2]
    bordes_y = [100 * y - paso_y / 2 for y in m.costos] + [100 * m.costos[-1] + paso_y / 2]
    malla = eje.pcolormesh(bordes_x, bordes_y, valores, cmap=mapa_color, norm=norma, shading="flat")
    xs, ys = _frontera(res)
    eje.plot(xs, ys, color=TINTA, linewidth=2.0)
    medio = len(xs) * 3 // 4
    eje.annotate(
        "frontera: VAN = 0\nal precio pedido",
        (xs[medio], ys[medio]),
        xytext=(10, -2),
        textcoords="offset points",
        ha="left",
        va="top",
        fontsize=8,
        color=TINTA,
        bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none", "alpha": 0.85},
    )
    eje.text(
        bordes_x[0] + 1, bordes_y[-1] - 1, "no conviene", ha="left", va="top", fontsize=9, color=TINTA, weight="bold"
    )
    eje.text(
        bordes_x[-1] - 1, bordes_y[0] + 1, "conviene", ha="right", va="bottom", fontsize=9, color=TINTA, weight="bold"
    )
    puntos = [(0.0, 0.0, f"caso base: máximo {usd_miles(res.precio_maximo.precio)}")]
    for e in res.escenarios:
        if e.escenario.clave == "precio":
            puntos.append((100 * (e.escenario.precio - 1), 0.0, e.escenario.nombre.lower()))
        if e.escenario.clave == "costo":
            puntos.append((0.0, 100 * (e.escenario.costo_obra - 1), e.escenario.nombre.lower()))
    for x, y, texto in puntos:
        eje.plot([x], [y], marker="o", markersize=7, color=OSCURO, markeredgecolor=SUPERFICIE, markeredgewidth=1.5)
        eje.annotate(
            texto,
            (x, y),
            xytext=(7, 5),
            textcoords="offset points",
            fontsize=7.5,
            color=TINTA,
            bbox={"boxstyle": "square,pad=0.1", "fc": SUPERFICIE, "ec": "none", "alpha": 0.8},
        )
    eje.axhline(0, color=SUPERFICIE, linewidth=0.6, alpha=0.7)
    eje.axvline(0, color=SUPERFICIE, linewidth=0.6, alpha=0.7)
    eje.set_xlim(bordes_x[0], bordes_x[-1])
    eje.set_ylim(bordes_y[0], bordes_y[-1])
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f} %".replace("-", "−")))
    eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f} %".replace("-", "−")))
    eje.set_xlabel("Cambio del precio de venta contra el caso base")
    eje.set_ylabel("Cambio del costo de obra contra el caso base")
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)
    eje.tick_params(length=0)
    barra = figura.colorbar(malla, ax=eje, fraction=0.04, pad=0.02)
    barra.set_label("Precio máximo del terreno, miles de USD", color=TINTA_2)
    barra.ax.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    barra.ax.axhline(p.precio_terreno / 1e3, color=TINTA, linewidth=1.5)
    barra.outline.set_visible(False)
    barra.ax.tick_params(length=0, colors=TINTA_2)
    _encabezado(
        figura,
        f"Cada punto que sube la obra se compensa con {decimal(pendiente_frontera(res), 2)} puntos de precio de venta",
        f"Precio máximo del terreno con el precio de venta y el costo de obra movidos juntos. En la frontera vale "
        f"lo que pide el vendedor\n({usd_miles(p.precio_terreno)}): a la izquierda y arriba de ella, el VAN del "
        "capital al precio pedido es negativo.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_capital(res: Resultado, ruta: Path) -> None:
    """Izquierda: precio máximo según el crédito, una línea por tasa. Derecha: la cola mala sobre el capital."""
    c, p, s = res.capital, res.caso.parametros, res.caso.analisis.riesgo
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.0, 5.4), dpi=150, gridspec_kw={"width_ratios": [1.6, 1.0]})
    figura.subplots_adjust(left=0.09, right=0.97, top=0.78, bottom=0.14, wspace=0.42)
    creditos = [100 * x for x in s.capital_credito]
    for tasa, color in zip(s.capital_tasas, SERIE, strict=True):
        valores = [c.punto(tasa, k).precio_maximo / 1e3 for k in s.capital_credito]
        izq.plot(creditos, valores, color=color, linewidth=2.0, label=f"Tasa del crédito {_pct_limpio(tasa)}")
        izq.text(creditos[-1] + 1.5, valores[-1], _pct_limpio(tasa), va="center", fontsize=8, color=TINTA)
    izq.axhline(p.precio_terreno / 1e3, color=TINTA_2, linewidth=0.9)
    izq.text(
        creditos[-1],
        p.precio_terreno / 1e3 + 4,
        f"precio pedido: {usd_miles(p.precio_terreno)}",
        ha="right",
        va="bottom",
        fontsize=7.5,
        color=TINTA_2,
    )
    izq.set_ylim(min(p.precio_terreno, *(x.precio_maximo for x in c.puntos)) / 1e3 - 30, None)
    base = c.punto(p.tasa_credito, p.credito_pct)
    izq.plot(
        [100 * p.credito_pct],
        [base.precio_maximo / 1e3],
        marker="o",
        markersize=7,
        color=OSCURO,
        markeredgecolor=SUPERFICIE,
    )
    izq.annotate(
        f"caso base: {usd_miles(base.precio_maximo)}",
        (100 * p.credito_pct, base.precio_maximo / 1e3),
        xytext=(-6, 8),
        textcoords="offset points",
        ha="right",
        fontsize=7.5,
        color=TINTA,
    )
    izq.set_xlim(0, creditos[-1] + 7)
    izq.xaxis.set_major_formatter(FuncFormatter(_pct_eje))
    izq.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    izq.set_xlabel("Crédito constructor, % del costo de obra")
    izq.set_ylabel("Precio máximo del terreno, miles de USD")
    _eje_limpio(izq, "both")
    izq.legend(loc="upper left", frameon=False, fontsize=7.5, labelcolor=TINTA)
    izq.set_title("Cuánto vale el lote según el crédito", fontsize=9, color=TINTA, loc="left")

    niveles = list(c.riesgo)
    x = list(range(len(niveles)))
    cola = [100 * -n.valor_en_riesgo / n.exposicion_mediana for n in niveles]
    der.bar(x, cola, width=0.56, color=SERIE[0], linewidth=0)
    for xi, v, n in zip(x, cola, niveles, strict=True):
        der.text(
            xi,
            v + max(cola) * 0.02,
            f"{decimal(v, 0)} %\nP(VAN < 0):\n{pct(n.prob_van_negativo, 0)}",
            ha="center",
            va="bottom",
            fontsize=7.5,
            color=TINTA,
        )
    der.set_xticks(x, [f"{_pct_limpio(n.credito_pct)}" for n in niveles])
    der.set_ylim(0, max(cola) * 1.45)
    der.yaxis.set_major_formatter(FuncFormatter(_pct_eje))
    der.set_xlabel("Crédito, % del costo de obra (tasa del caso base)")
    der.set_ylabel("VAN del 5 % peor / capital mediano puesto")
    _eje_limpio(der)
    der.set_title("Cuánto pesa la cola mala sobre el capital", fontsize=9, color=TINTA, loc="left")
    indiferencia = c.tasa_indiferencia
    titulo = (
        f"El crédito suma mientras cueste menos de {pct(indiferencia)}, pero agranda la cola mala sobre el capital"
        if indiferencia is not None
        else "Cuánto crédito conviene según su tasa"
    )
    _encabezado(
        figura,
        titulo,
        f"Con la misma tasa exigida de {_pct_limpio(p.tasa_exigida)} para el capital con y sin deuda. A la derecha, "
        f"{miles(c.riesgo[0].corridas)} simulaciones del Monte Carlo repetidas con cada nivel de crédito.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def figura_cascada(res: Resultado, ruta: Path) -> None:
    """De las ventas al precio máximo del terreno, en valor presente a la tasa exigida."""
    tramos = res.cascada
    p = res.caso.parametros
    figura, eje = plt.subplots(figsize=(10.0, 5.6), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.97, top=0.81, bottom=0.18)
    etiquetas = {
        "ventas": "Ventas sin\ndescontar",
        "tiempo": "Cobrarlas\nmás tarde",
        "compra": "Compra\ndel lote",
        "obra": "Obra",
        "adicionales": "Imprevistos\ny superv.",
        "proyecto": "Proyecto y\npermisos",
        "comercial": "Comisiones\ny marketing",
        "gastos": "Gastos\ngenerales",
        "it": "IT",
        "credito": "Crédito\n(neto)",
        "iue": "IUE",
    }
    nivel = 0.0
    barras: list[tuple[float, float, str, str]] = []
    for k, t in enumerate(tramos):
        valor = t.valor / 1e3
        if k == 0:
            barras.append((0.0, valor, OSCURO, etiquetas[t.clave]))
        else:
            barras.append((nivel, valor, SUMA if valor >= 0 else RESTA, etiquetas[t.clave]))
        nivel += valor
    barras.append((0.0, nivel, OSCURO, "Precio máximo\ndel terreno"))
    techo = tramos[0].valor / 1e3
    for x, (base, alto, color, _) in enumerate(barras):
        eje.bar(x, alto, bottom=base, width=0.62, color=color, linewidth=0)
        tope = base + max(alto, 0.0)
        extremos = (0, len(barras) - 1)
        texto = _miles_usd(alto) if x in extremos else f"{'+' if alto >= 0 else '−'}{_miles_usd(abs(alto))}"
        eje.text(x, tope + techo * 0.015, texto, ha="center", va="bottom", fontsize=8, color=TINTA)
        if x > 0:
            extremo = base if 0 < x < len(barras) - 1 else alto
            eje.plot([x - 1 + 0.31, x - 0.31], [extremo, extremo], color=TINTA_2, linewidth=0.7)
    eje.axhline(p.precio_terreno / 1e3, color=TINTA_2, linewidth=0.9)
    eje.text(
        2,  # debajo de los gastos de compra, donde no hay barras
        p.precio_terreno / 1e3 - techo * 0.01,
        f"precio pedido:\n{usd_miles(p.precio_terreno)}",
        ha="center",
        va="top",
        fontsize=7.5,
        color=TINTA_2,
    )
    eje.set_xticks(range(len(barras)), [b[3] for b in barras])
    eje.tick_params(axis="x", labelsize=8, colors=TINTA)
    eje.set_xlim(-0.6, len(barras) - 0.4)
    eje.set_ylim(0, techo * 1.1)
    eje.yaxis.set_major_formatter(FuncFormatter(_miles_usd))
    eje.set_ylabel(f"Miles de USD de hoy, a {_pct_limpio(p.tasa_exigida)} anual")
    _eje_limpio(eje)
    tiempo = next(t for t in tramos if t.clave == "tiempo")
    obra = next(t for t in tramos if t.clave == "obra")
    _encabezado(
        figura,
        f"El tiempo y la obra se llevan {millones(-(tiempo.valor + obra.valor))} de los "
        f"{millones(tramos[0].valor)} de ventas",
        f"Lo que queda para el terreno: {usd(res.precio_maximo.precio)}. Cada barra es el valor presente de un "
        "componente del flujo del capital propio,\ncon el terreno al precio máximo; suman ese precio.",
    )
    _aviso(figura)
    figura.savefig(ruta)
    plt.close(figura)


def escribir_figuras_riesgo(res: Resultado, directorio: Path) -> list[Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    funciones = (
        figura_riesgo_van,
        figura_confianza,
        figura_abanico,
        figura_sobol,
        figura_mapa,
        figura_capital,
        figura_cascada,
    )
    rutas = []
    for nombre, funcion in zip(FIGURAS_RIESGO, funciones, strict=True):
        ruta = directorio / nombre
        funcion(res, ruta)
        rutas.append(ruta)
    return rutas


# --------------------------------------------------------------------------- #
# Texto
# --------------------------------------------------------------------------- #


def _confianza(c: Sequence[tuple[float, float]], nivel: float) -> float:
    return next(x for k, x in c if abs(k - nivel) < 1e-9)


def frase_riesgo(res: Resultado) -> str:
    """«Cuánto creerle»: de dónde salen las probabilidades de la recomendación y qué tan firmes son."""
    r, p, v = res.riesgo, res.caso.parametros, res.veredicto
    ped = v.escalon("pedido")
    sin_correlaciones = prob_conviene(r.independiente.precio_maximo.ordenados, p.precio_terreno)
    correlaciones = "casi no cambian" if abs(sin_correlaciones - ped.prob) < 0.03 else "cambian"
    forma = "más" if abs(ped.prob_asimetrica - ped.prob) > abs(sin_correlaciones - ped.prob) else "menos"
    return (
        "**Cuánto creerle.** Las probabilidades de los escalones salen de mover a la vez las cinco variables de "
        f"mercado ({miles(r.n)} simulaciones, [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) con rangos que "
        f"también son supuestos. Al precio pedido el capital pierde plata en {pct(r.prob_perdida, 0)} de los casos y "
        f"rinde menos que el {_pct_limpio(p.tasa_exigida)} en {pct(r.prob_van_negativo, 0)}. Las correlaciones "
        f"{correlaciones} la probabilidad al precio pedido ({pct(ped.prob, 0)} con ellas, {pct(sin_correlaciones, 0)} "
        f"sin ellas); la forma de los rangos pesa {forma} ({pct(ped.prob_asimetrica, 0)} con los asimétricos). "
        "Saber cuál se parece al mercado vale más que afinar la simulación; los quiebres, en "
        "cambio, no dependen de ningún rango."
    )


def bloque_riesgo(res: Resultado) -> str:
    r, p, s = res.riesgo, res.caso.parametros, res.riesgo.supuestos
    variantes = (("Principal", r), ("Sin correlaciones", r.independiente), ("Asimétrica", r.asimetrica))

    def con_error(valor: float, error: float) -> str:
        return f"{pct(valor)} ± {pct(error)}"

    def rango(v: Incierta) -> str:
        if v.relativo:
            return f"{pct(v.minimo, 0, signo=True)} a {pct(v.maximo, 0, signo=True)}"
        if v.entera:
            return f"{round(v.minimo):+d} a {round(v.maximo):+d} meses".replace("-", "−")
        return f"{decimal(100 * v.minimo, 0)} a +{decimal(100 * v.maximo, 0)} pp".replace("-", "−")

    lineas = [
        f"**Qué se sortea.** {miles(r.n)} simulaciones "
        + f"({s.replicas} réplicas independientes de {miles(s.por_replica)} en hipercubo latino; "
        + "el error de cada cifra sale de la dispersión entre réplicas). Cada variable sigue una triangular con el "
        "caso base como valor más probable y el doble del rango del tornado (así el rango del tornado es el 75 % "
        "central); se correlacionan con una cópula gaussiana. Las distribuciones son **supuestos**, como todo lo "
        "demás: la probabilidad que sale es la de esos rangos, y por eso se repite con otra forma.",
        "",
        "| Variable | Principal (simétrica) | Asimétrica |",
        "|---|---:|---:|",
    ]
    for v, a in zip(s.inciertas, s.inciertas_asimetricas, strict=True):
        lineas.append(_fila(v.nombre, rango(v), rango(a)))
    nombres = {v.clave: v.nombre.lower() for v in s.inciertas}
    lineas += [
        "",
        "Correlaciones: "
        + "; ".join(f"{nombres[a]} y {nombres[b]}, {decimal(rho, 1)}" for a, b, rho in s.correlaciones)
        + ". La tasa exigida no se sortea (es la vara del desarrollador) ni el descuento ni el inicio de la "
        "preventa (los decide él).",
        "",
        "| Al precio pedido | " + " | ".join(nombre for nombre, _ in variantes) + " |",
        "|---|---:|---:|---:|",
        _fila(
            f"P(VAN < 0): el capital no llega al {_pct_limpio(p.tasa_exigida)}",
            *[con_error(v.prob_van_negativo, v.error_prob_van_negativo) for _, v in variantes],
        ),
        _fila("VAN medio", *[usd(v.van.media) for _, v in variantes]),
        _fila("VAN mediano", *[usd(v.van.cuantiles[0.5]) for _, v in variantes]),
        _fila("VAN del 5 % peor (valor en riesgo)", *[usd(v.van.cuantiles[0.05]) for _, v in variantes]),
    ]
    for nivel in (0.5, 0.8, 0.9):
        lineas.append(
            _fila(
                f"Precio del terreno con {pct(nivel, 0)} de confianza",
                *[usd(_confianza(v.confianza, nivel)) for _, v in variantes],
            )
        )
    absorcion = next(b for b in res.tornado if b.variable.clave == "absorcion")
    baja, sube = absorcion.van_base - absorcion.van_bajo, absorcion.van_alto - absorcion.van_base
    escenarios = {e.escenario.clave: e for e in r.escenarios}
    mediana = _confianza(r.confianza, 0.5)
    lineas += [
        "",
        f"- **Al precio pedido el VAN es negativo en {pct(r.prob_van_negativo)} de las simulaciones** (error "
        f"estándar {pct(r.error_prob_van_negativo)}): el capital rinde menos que el {_pct_limpio(p.tasa_exigida)}. "
        f"La utilidad después del IUE es negativa, o sea que se pierde plata, en {pct(r.prob_perdida)}. "
        f"En el 5 % peor el VAN queda debajo de {usd(r.valor_en_riesgo)} (promedio de esa cola: {usd(r.cola)}).",
        f"- **El VAN medio, {usd(r.van.media)}, es {'menor' if r.van.media < r.van_base else 'mayor'} que el del caso "
        f"base, {usd(r.van_base)}**"
        + (
            f": con las mismas chances de subir que de bajar, la absorción lenta resta más de lo que suma la rápida "
            f"(en el tornado, −30 % resta {usd(baja)} y +30 % suma {usd(sube)})"
            if r.van.media < r.van_base and baja > sube
            else ""
        )
        + f". El precio con 50 % de confianza es {usd(mediana)}, "
        f"{'debajo' if mediana < res.precio_maximo.precio else 'encima'} del máximo determinista, "
        f"{usd(res.precio_maximo.precio)}.",
        f"- **Los escenarios del README no son igual de probables.** Con estos rangos, un precio −10 % o peor "
        f"tiene {pct(escenarios['precio'].probabilidad)} de probabilidad; una obra +15 % o peor, "
        f"{pct(escenarios['costo'].probabilidad)}; las cuatro juntas, {pct(escenarios['pesimista'].probabilidad, 2)}. "
        f"Pero ninguno es el peor caso: el {pct(escenarios['precio'].percentil, 0)} de las simulaciones da un VAN "
        "menor que el del escenario de precio, porque varias variables se mueven un poco a la vez.",
        f"- **Las correlaciones casi no mueven la probabilidad** ({pct(r.prob_van_negativo)} con ellas, "
        f"{pct(r.independiente.prob_van_negativo)} sin ellas), **pero sí la cola**: con 90 % de confianza se "
        f"pagaría {usd(_confianza(r.confianza, 0.9))} con correlaciones y "
        f"{usd(_confianza(r.independiente.confianza, 0.9))} sin ellas. **La forma pesa más**: con los rangos "
        f"asimétricos la probabilidad de no llegar sube a {pct(r.asimetrica.prob_van_negativo)} y el precio con 50 % "
        f"de confianza baja a {usd(_confianza(r.asimetrica.confianza, 0.5))}. Saber cuál de las "
        "dos se parece al mercado vale más que afinar la simulación.",
        f"- **La caja.** El capital propio que llega a estar puesto a la vez tiene mediana "
        f"{usd(r.exposicion.cuantil(0.5))} y en el 5 % de las simulaciones pasa de {usd(r.exposicion.cuantil(0.95))} "
        f"(caso base: {usd(res.base.indicadores.exposicion_capital)}). En {pct(r.prob_cobertura_baja)} de las "
        "simulaciones la cobertura con ventas firmadas baja de 1 en algún mes: lo firmado no alcanza para repagar "
        "el crédito y el resto depende de seguir vendiendo.",
    ]
    globales = res.sensibilidad_global
    interacciones = sum(max(0.0, g.indice.interacciones) for g in globales)
    tornado = [b.variable.clave for b in res.tornado if b.variable.clave in {g.variable.clave for g in globales}]
    mismo_orden = tornado == [g.variable.clave for g in globales]
    lineas += [
        "",
        "**Sensibilidad global (índices de Sobol).** Qué parte de la varianza del VAN explica cada variable, con "
        f"las cinco moviéndose a la vez ({s.sobol_bloques} bloques de {s.sobol_por_bloque} puntos en el diseño de "
        f"Saltelli: {miles(s.sobol_bloques * s.sobol_por_bloque * (len(globales) + 2))} evaluaciones"
        + "; sin correlaciones, que Sobol necesita variables independientes):",
        "",
        "| Variable | Sola (primer orden) | Total (con interacciones) | Puesto en el tornado |",
        "|---|---:|---:|---:|",
    ]
    puesto = {b.variable.clave: k + 1 for k, b in enumerate(res.tornado)}
    for g in globales:
        lineas.append(
            _fila(
                g.variable.nombre,
                f"{pct(g.indice.primer_orden)} ± {pct(g.indice.error_primer_orden)}",
                f"{pct(g.indice.total)} ± {pct(g.indice.error_total)}",
                f"{puesto[g.variable.clave]}.º",
            )
        )
    lineas += [
        "",
        f"Las interacciones suman {pct(interacciones)} de la varianza: mover una variable a la vez, como el tornado "
        "y los quiebres, no esconde efectos combinados grandes"
        + (
            ", y el tornado ordena estas cinco variables igual que Sobol. Lo que agrega Sobol es el peso de cada "
            "una con su probabilidad"
            if mismo_orden
            else ", aunque el orden de las variables cambia contra el tornado"
        )
        + f": {CON_ARTICULO[globales[0].variable.clave]} explica {pct(globales[0].indice.total, 0)} y "
        f"{CON_ARTICULO[globales[1].variable.clave]}, {pct(globales[1].indice.total, 0)}. Sobol también depende de "
        "los rangos que se le dan a cada variable: no reemplaza a los quiebres, que no dependen de ninguno.",
    ]
    return "\n".join(lineas)


def bloque_decision(res: Resultado) -> str:
    p, c, m = res.caso.parametros, res.capital, res.mapa
    medio = c.punto(p.tasa_credito, p.credito_pct).precio_maximo
    diez_puntos = c.punto(p.tasa_credito, round(p.credito_pct + 0.1, 2)).precio_maximo - medio
    lineas = [
        "**Mapa de decisión.** El precio máximo del terreno en una grilla de "
        f"{len(m.precios)} × {len(m.costos)} combinaciones de precio de venta ({pct(m.precios[0], 0, signo=True)} a "
        f"{pct(m.precios[-1], 0, signo=True)}) y costo de obra ({pct(m.costos[0], 0, signo=True)} a "
        f"{pct(m.costos[-1], 0, signo=True)}). La frontera (VAN = 0 al precio pedido) se resuelve por bisección "
        f"para cada costo: con el costo del caso base cruza en {pct(m.precio_de_equilibrio(0.0) or 0, signo=True)} "
        f"de precio (el quiebre del precio) y es casi una recta de pendiente {decimal(pendiente_frontera(res), 2)}: "
        f"**cada punto que se pasa la obra pide {decimal(pendiente_frontera(res), 2)} puntos más de precio de "
        "venta** para que el lote siga valiendo lo que pide el vendedor. Los quiebres de una variable a la vez son "
        "los dos cortes de esta línea con los ejes.",
        "",
        f"**Estructura de capital.** El crédito del caso ({_pct_limpio(p.credito_pct)} de la obra) sube el precio "
        f"máximo mientras su tasa sea menor que **{pct(c.tasa_indiferencia)}**"
        " (con la misma tasa exigida al capital con y sin deuda; los intereses se descuentan del IUE). A "
        f"{_pct_limpio(p.tasa_credito)}, cada 10 puntos de crédito suman unos {usd_redondo(diez_puntos, 1_000)} al "
        "precio del lote. Más crédito también baja la probabilidad de no llegar a la tasa exigida, pero deja menos "
        "capital para absorber la cola mala:",
        "",
        "| Crédito (% de la obra) | VAN medio | P(VAN < 0) | VAN del 5 % peor | Capital mediano puesto "
        "| Cola / capital |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for n in c.riesgo:
        lineas.append(
            _fila(
                _pct_limpio(n.credito_pct),
                usd(n.van_medio),
                pct(n.prob_van_negativo),
                usd(n.valor_en_riesgo),
                usd(n.exposicion_mediana),
                pct(-n.valor_en_riesgo / n.exposicion_mediana, 0),
            )
        )
    primero, ultimo = c.riesgo[0], c.riesgo[-1]
    lineas += [
        "",
        f"De {_pct_limpio(primero.credito_pct)} a {_pct_limpio(ultimo.credito_pct)} de crédito, el VAN del 5 % peor "
        f"mejora de {usd(primero.valor_en_riesgo)} a {usd(ultimo.valor_en_riesgo)}, pero el capital puesto baja más "
        f"rápido, de {usd(primero.exposicion_mediana)} a {usd(ultimo.exposicion_mediana)}: esa cola pasa de "
        f"{pct(-primero.valor_en_riesgo / primero.exposicion_mediana, 0)} a "
        f"{pct(-ultimo.valor_en_riesgo / ultimo.exposicion_mediana, 0)} del capital. Por eso un socio le exige más "
        "al capital apalancado, y por eso cuánto crédito tomar es una decisión sobre el riesgo, no solo sobre la "
        "tasa. El tope que acepte el banco es un dato a pedirle.",
        "",
        "**Cascada del precio máximo**, en USD de hoy a la tasa exigida, con el terreno a ese precio (suma exacta):",
        "",
        "| Tramo | Valor presente |",
        "|---|---:|",
    ]
    for t in res.cascada:
        lineas.append(_fila(t.nombre, usd(t.valor)))
    lineas.append(_fila("**Precio máximo del terreno**", f"**{usd(res.precio_maximo.precio)}**"))
    return "\n".join(lineas)


def bloque_titular(res: Resultado) -> str:
    """Las cifras principales en una tabla, para abrir el README: primero el veredicto en tres escalones."""
    p, i, r, lb, v = res.caso.parametros, res.base.indicadores, res.riesgo, res.linea_base, res.veredicto
    eq, ped, conf = (v.escalon(k) for k in ("equilibrio", "pedido", "confianza"))
    globales = res.sensibilidad_global
    cercanos = [
        f"{q.variable.nombre.lower()} {pct(q.cambio_relativo or 0, signo=True)}"
        for q in res.quiebres
        if q.variable.clave != "tasa_exigida" and q.valor is not None
    ]
    confianza = pct(v.confianza_exigida, 0)
    if not v.conviene_caso_base:
        veredicto = "al precio pedido no conviene ni en el caso base"
    elif ped.prob < v.confianza_exigida:
        veredicto = f"al precio pedido conviene en el caso base, no con {confianza} de confianza"
    else:
        veredicto = f"al precio pedido conviene, con {confianza} de confianza o más"
    filas = [
        (
            f"**Veredicto: {veredicto}** (probabilidad de llegar a la tasa exigida pagando cada precio, "
            f"{miles(r.n)} simulaciones)",
            f"equilibrio {usd(eq.precio)}: {pct(eq.prob, 0)} · pedido {usd(ped.precio)}: {pct(ped.prob, 0)} "
            f"({pct(ped.prob_asimetrica, 0)} con rangos asimétricos) · **{usd(conf.precio)}: {confianza}**",
        ),
        (
            f"**Precio máximo del lote en el caso base** (VAN del capital = 0 a {_pct_limpio(p.tasa_exigida)})",
            f"**{usd(eq.precio)}**",
        ),
        (
            f"Al precio pedido ({usd(p.precio_terreno)}): VAN y TIR del capital en el caso base",
            f"{usd(i.van)} · {pct(i.tir_capital)}",
        ),
        (
            "Lo que más pesa en el VAN (índices de Sobol)",
            f"{globales[0].variable.nombre.lower()} {pct(globales[0].indice.total, 0)}, "
            f"{globales[1].variable.nombre.lower()} {pct(globales[1].indice.total, 0)}",
        ),
        (
            "Quiebres más cercanos (una variable a la vez)"
            if res.conviene
            else "Lo que haría falta para que convenga (una variable a la vez)",
            " · ".join(cercanos[:2]),
        ),
        (
            "Sin imprevistos, supervisión ni gastos de compra (los tres, supuestos de trabajo), el precio máximo sería",
            usd(res.costos_agregados[0].precio),
        ),
        (
            f"La regla del {round(lb.incidencia * 100)} % de las ventas",
            f"paga {usd(abs(lb.diferencia))} {'de más' if lb.diferencia > 0 else 'de menos'}",
        ),
    ]
    lineas = ["| | |", "|---|---:|"] + [_fila(a, b) for a, b in filas]
    return "\n".join(lineas)
