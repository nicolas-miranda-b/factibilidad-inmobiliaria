"""``outputs/evaluacion.xlsx``: el mismo modelo escrito con **fórmulas de Excel**, como contraste.

La planilla no copia los números de Python: tiene los supuestos como valores (hoja «Supuestos»)
y todo lo demás como fórmulas que se recalculan al abrirla. Así sirve de contraste independiente:
otra forma de escribir las mismas reglas (columnas acumuladas en vez de bucles anidados) y las
funciones de Excel ``NPV`` e ``IRR`` en vez de las de :mod:`inmobiliario.flujos`.

* «Supuestos»: los parámetros y lo que se deriva de ellos (calendario, costo de obra, tope).
* «Flujos»: un mes por fila, del 0 al cierre, cada componente en una columna.
* «Indicadores»: VAN con ``=NPV(...)``, TIR con ``=IRR(...)``, utilidad, exposición, deuda y
  cobertura; al lado, el valor que da Python y la diferencia.

``tests/test_planilla.py`` evalúa estas fórmulas con la librería ``formulas`` y las compara,
celda por celda, con :func:`inmobiliario.flujos.flujos`.

El archivo es determinista: fechas fijas en las propiedades y en el zip, así dos corridas dan
los mismos bytes.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from inmobiliario.config import DESCRIPCIONES, Parametros
from inmobiliario.flujos import FlujosMensuales, flujos, precio_maximo_terreno

FECHA_FIJA = datetime(2026, 1, 1)
USD = "#,##0;[Red]-#,##0"
PCT = "0.00%"
DECIMAL = "0.0000"
NEGRITA = Font(bold=True)
GRIS = Font(color="666666", italic=True)
ENCABEZADO = PatternFill("solid", fgColor="E7E7E7")


@dataclass(frozen=True)
class Derivado:
    clave: str
    nombre: str
    unidad: str
    formula: str  # con {clave} donde va la celda de otro supuesto
    formato: str


DERIVADOS: tuple[Derivado, ...] = (
    Derivado("costo_obra", "Costo de obra total", "USD", "={m2_construidos}*{costo_obra_m2}", USD),
    Derivado("costo_proyecto", "Proyecto, estudios y permisos", "USD", "={proyecto_pct}*{costo_obra}", USD),
    Derivado("fin_obra", "Último mes de obra", "mes", "={meses_proyecto}+{meses_obra}", "0"),
    Derivado("entrega", "Mes de entrega (escrituras de la preventa)", "mes", "={fin_obra}+1", "0"),
    Derivado("meses_venta", "Meses de venta", "meses", "=ROUNDUP({unidades}/{absorcion}-1E-9,0)", "0"),
    Derivado("ultima_venta", "Mes de la última venta", "mes", "={mes_inicio_preventa}+{meses_venta}-1", "0"),
    Derivado(
        "resto", "Unidades del último mes de venta", "unidades", "={unidades}-({meses_venta}-1)*{absorcion}", DECIMAL
    ),
    Derivado("cierre", "Mes de cierre (IUE)", "mes", "=MAX({entrega},{ultima_venta})", "0"),
    Derivado(
        "vencimiento",
        "Mes en que se paga lo que quede del crédito",
        "mes",
        "=MIN({entrega}+{meses_repago},{cierre})",
        "0",
    ),
    Derivado(
        "precio_unidad", "Precio de lista de la unidad promedio", "USD", "={precio_m2}*{m2_vendibles}/{unidades}", USD
    ),
    Derivado("tope", "Tope del crédito", "USD", "={credito_pct}*{costo_obra}", USD),
    Derivado("r_exigida", "Tasa exigida mensual", "mensual", "=(1+{tasa_exigida})^(1/12)-1", "0.000000%"),
    Derivado("r_credito", "Tasa del crédito mensual", "mensual", "={tasa_credito}/12", "0.000000%"),
)


@dataclass(frozen=True)
class Columna:
    clave: str  # el nombre del campo en FlujosMensuales, o un auxiliar
    encabezado: str
    formato: str
    formula: Callable[[int, bool], str]  # (fila, es la primera fila) -> fórmula


def _columnas(s: dict[str, str], primera: int, ultima: int) -> list[Columna]:
    """Las columnas de «Flujos». ``s`` lleva cada supuesto a su celda absoluta en «Supuestos»."""

    def rango(col: str) -> str:
        return f"{col}${primera}:{col}${ultima}"

    def x(r: int) -> str:  # fracción del plazo de obra transcurrida al final del mes
        return f"MIN(1,MAX(0,(A{r}-{s['meses_proyecto']})/{s['meses_obra']}))"

    def antes(col: str, r: int, primera_fila: bool, si_primera: str = "0") -> str:
        return si_primera if primera_fila else f"{col}{r - 1}"

    venta = f"AND(A{{r}}>={s['mes_inicio_preventa']},A{{r}}<={s['ultima_venta']})"
    return [
        Columna("avance", "Avance de obra acumulado", PCT, lambda r, _: f"=3*{x(r)}^2-2*{x(r)}^3"),
        Columna(
            "construccion",
            "Construcción",
            USD,
            lambda r, p: f"=-{s['costo_obra']}*(B{r}-{antes('B', r, p)})",
        ),
        Columna("imprevistos", "Imprevistos de obra", USD, lambda r, _: f"={s['imprevistos_pct']}*C{r}"),
        Columna("supervision", "Supervisión de obra", USD, lambda r, _: f"={s['supervision_pct']}*C{r}"),
        Columna("terreno", "Terreno", USD, lambda r, _: f"=IF(A{r}=0,-{s['precio_terreno']},0)"),
        Columna("gastos_compra", "Gastos de compra", USD, lambda r, _: f"={s['gastos_compra_pct']}*F{r}"),
        Columna(
            "proyecto",
            "Proyecto y permisos",
            USD,
            lambda r, _: (
                f"=IF(AND(A{r}>=1,A{r}<={s['meses_proyecto']}),-{s['costo_proyecto']}/{s['meses_proyecto']},0)"
            ),
        ),
        Columna(
            "unidades_vendidas",
            "Unidades vendidas",
            DECIMAL,
            lambda r, _: f"=IF({venta.format(r=r)},IF(A{r}<{s['ultima_venta']},{s['absorcion']},{s['resto']}),0)",
        ),
        Columna(
            "contratos",
            "Contratos firmados",
            USD,
            lambda r, _: f"=I{r}*{s['precio_unidad']}*IF(A{r}<{s['entrega']},1-{s['descuento_preventa']},1)",
        ),
        Columna("anticipos", "Anticipos", USD, lambda r, _: f"=IF(A{r}<{s['entrega']},J{r}*{s['anticipo']},0)"),
        Columna(
            "aux_cuotas",
            "Auxiliar: preventa / avance que falta",
            USD,
            lambda r, _: f"=IF(AND(A{r}<{s['entrega']},1-B{r}>1E-9),J{r}/(1-B{r}),0)",
        ),
        Columna("aux_cuotas_acum", "Auxiliar: acumulado", USD, lambda r, p: f"={antes('M', r, p)}+L{r}"),
        Columna(
            "cuotas",
            "Cuotas por avance",
            USD,
            lambda r, p: f"={s['cuotas_avance']}*(B{r}-{antes('B', r, p)})*{antes('M', r, p)}",
        ),
        Columna(
            "aux_sin_avance",
            "Auxiliar: preventa con la obra terminada",
            USD,
            lambda r, _: f"=IF(AND(A{r}<{s['entrega']},1-B{r}<=1E-9),J{r},0)",
        ),
        Columna(
            "aux_preventa", "Auxiliar: contratos de preventa", USD, lambda r, _: f"=IF(A{r}<{s['entrega']},J{r},0)"
        ),
        Columna(
            "escrituras",
            "Escrituras (contra entrega)",
            USD,
            lambda r, _: (
                f"=IF(A{r}={s['entrega']},(1-{s['anticipo']}-{s['cuotas_avance']})*SUM({rango('P')})"
                f"+{s['cuotas_avance']}*SUM({rango('O')}),0)+IF(A{r}>={s['entrega']},J{r},0)"
            ),
        ),
        Columna("cobros", "Cobros", USD, lambda r, _: f"=K{r}+N{r}+Q{r}"),
        Columna("comisiones", "Comisiones", USD, lambda r, _: f"=-{s['comision']}*J{r}"),
        Columna("marketing", "Marketing", USD, lambda r, _: f"=IF({venta.format(r=r)},-{s['marketing_mes']},0)"),
        Columna(
            "gastos_generales",
            "Gastos generales",
            USD,
            lambda r, _: f"=IF(AND(A{r}>=1,A{r}<={s['cierre']}),-{s['gastos_generales_mes']},0)",
        ),
        Columna("it", "IT", USD, lambda r, _: f"=-{s['it']}*R{r}"),
        Columna("operativo", "Flujo operativo", USD, lambda r, _: f"=SUM(C{r}:H{r})+SUM(R{r}:V{r})"),
        Columna(
            "iue_sin_deuda",
            "IUE sin deuda",
            USD,
            lambda r, _: f"=IF(A{r}={s['cierre']},-{s['iue']}*MAX(0,SUM({rango('W')})),0)",
        ),
        Columna("flujo_proyecto", "Flujo del proyecto (sin deuda)", USD, lambda r, _: f"=W{r}+X{r}"),
        Columna("saldo_inicial", "Crédito: saldo inicial", USD, lambda r, p: f"={antes('AF', r, p)}"),
        Columna("intereses", "Crédito: interés del mes", USD, lambda r, _: f"=Z{r}*{s['r_credito']}"),
        Columna(
            "intereses_capitalizados",
            "Crédito: interés capitalizado",
            USD,
            lambda r, _: f"=IF({s['capitalizar_intereses']}=1,MIN(AA{r},MAX(0,{s['tope']}-Z{r})),0)",
        ),
        Columna("intereses_pagados", "Crédito: interés pagado", USD, lambda r, _: f"=-(AA{r}-AB{r})"),
        Columna(
            "desembolsos",
            "Crédito: desembolso",
            USD,
            lambda r, _: f"=MIN({s['credito_pct']}*-C{r},MAX(0,{s['tope']}-Z{r}-AB{r}))",
        ),
        Columna(
            "repagos",
            "Crédito: repago",
            USD,
            lambda r, _: (
                f"=-IF(A{r}>={s['vencimiento']},Z{r}+AB{r}+AD{r},MIN(Z{r}+AB{r}+AD{r},{s['repago_escrituras']}*Q{r}))"
            ),
        ),
        Columna("saldo_deuda", "Crédito: saldo final", USD, lambda r, _: f"=Z{r}+AB{r}+AD{r}+AE{r}"),
        Columna(
            "iue",
            "IUE (con los intereses descontados)",
            USD,
            lambda r, _: f"=IF(A{r}={s['cierre']},-{s['iue']}*MAX(0,SUM({rango('W')})-SUM({rango('AA')})),0)",
        ),
        Columna("flujo_capital", "Flujo del capital propio", USD, lambda r, _: f"=W{r}+AD{r}+AC{r}+AE{r}+AG{r}"),
        Columna("acumulado_capital", "Capital: acumulado", USD, lambda r, p: f"={antes('AI', r, p)}+AH{r}"),
        Columna("acumulado_proyecto", "Proyecto: acumulado", USD, lambda r, p: f"={antes('AJ', r, p)}+Y{r}"),
        Columna(
            "saldo_por_cobrar",
            "Saldo por cobrar de ventas firmadas",
            USD,
            lambda r, _: f"=MAX(0,SUM(J${primera}:J{r})-SUM(R${primera}:R{r}))",
        ),
        Columna("cobertura", "Cobertura con ventas firmadas", "0.00", lambda r, _: f'=IF(AF{r}>1E-9,AK{r}/AF{r},"")'),
    ]


# Dónde queda cada columna: A es el mes; las demás, en el orden de _columnas (B, C, ...).
def letras(columnas: list[Columna]) -> dict[str, str]:
    return {c.clave: get_column_letter(k + 2) for k, c in enumerate(columnas)}


def _supuestos(hoja: Worksheet, p: Parametros) -> dict[str, str]:
    hoja.append(["Supuesto", "Valor", "Unidad", "Rótulo", "Clave"])
    celdas: dict[str, str] = {}
    for clave, valor in asdict(p).items():
        nombre, unidad, rotulo = DESCRIPCIONES[clave]
        hoja.append([nombre, int(valor) if isinstance(valor, bool) else valor, unidad, rotulo, clave])
        celdas[clave] = f"Supuestos!$B${hoja.max_row}"
    hoja.append([])
    hoja.append(["Derivado (fórmula)", "Valor", "Unidad", "", "Clave"])
    for d in DERIVADOS:
        locales = {k: v.replace("Supuestos!", "") for k, v in celdas.items()}
        hoja.append([d.nombre, d.formula.format(**locales), d.unidad, "", d.clave])
        hoja.cell(hoja.max_row, 2).number_format = d.formato
        celdas[d.clave] = f"Supuestos!$B${hoja.max_row}"
    for fila in (1, len(asdict(p)) + 3):
        for celda in hoja[fila]:
            celda.font, celda.fill = NEGRITA, ENCABEZADO
    for k, ancho in zip("ABCDE", (62, 16, 26, 52, 24), strict=True):
        hoja.column_dimensions[k].width = ancho
    return celdas


@dataclass(frozen=True)
class Indicador:
    clave: str
    nombre: str
    formula: str
    formato: str


def indicadores(s: dict[str, str], col: dict[str, str], primera: int, ultima: int) -> list[Indicador]:
    def rango(clave: str) -> str:
        return f"Flujos!{col[clave]}{primera}:{col[clave]}{ultima}"

    def resto(clave: str) -> str:  # del mes 1 al último: NPV descuenta desde el período 1
        return f"Flujos!{col[clave]}{primera + 1}:{col[clave]}{ultima}"

    cap, pro = col["flujo_capital"], col["flujo_proyecto"]
    return [
        Indicador(
            "van",
            "VAN del capital propio",
            f"=Flujos!{cap}{primera}+NPV({s['r_exigida']},{resto('flujo_capital')})",
            USD,
        ),
        Indicador(
            "van_proyecto",
            "VAN del proyecto",
            f"=Flujos!{pro}{primera}+NPV({s['r_exigida']},{resto('flujo_proyecto')})",
            USD,
        ),
        Indicador("tir_proyecto", "TIR del proyecto (anual)", f"=(1+IRR({rango('flujo_proyecto')}))^12-1", PCT),
        Indicador("tir_capital", "TIR del capital propio (anual)", f"=(1+IRR({rango('flujo_capital')}))^12-1", PCT),
        Indicador("ingresos", "Ingresos (contratos)", f"=SUM({rango('contratos')})", USD),
        Indicador(
            "costo_total", "Costo total (sin IUE)", f"=B6-SUM({rango('operativo')})+SUM({rango('intereses')})", USD
        ),
        Indicador("utilidad", "Utilidad antes del IUE", "=B6-B7", USD),
        Indicador("utilidad_sobre_costo", "Utilidad sobre costo", "=B8/B7", PCT),
        Indicador("iue", "IUE pagado", f"=-SUM({rango('iue')})", USD),
        Indicador(
            "exposicion_capital", "Exposición máxima del capital", f"=-MIN(0,MIN({rango('acumulado_capital')}))", USD
        ),
        Indicador(
            "exposicion_proyecto", "Exposición máxima sin deuda", f"=-MIN(0,MIN({rango('acumulado_proyecto')}))", USD
        ),
        Indicador("deuda_maxima", "Deuda máxima", f"=MAX({rango('saldo_deuda')})", USD),
        Indicador("intereses", "Intereses", f"=SUM({rango('intereses')})", USD),
        Indicador("cobertura_minima", "Cobertura mínima con ventas firmadas", f"=MIN({rango('cobertura')})", "0.00"),
        Indicador(
            "precio_maximo",
            "Precio máximo del terreno (fórmula cerrada)",
            f"={s['precio_terreno']}+B2/((1+{s['gastos_compra_pct']})"
            f"*(1-IF(B8>0,{s['iue']}*(1+{s['r_exigida']})^(-{s['cierre']}),0)))",
            USD,
        ),
    ]


def valores_python(f: FlujosMensuales, p: Parametros) -> dict[str, float | None]:
    """Lo que da Python para cada indicador de la hoja (la columna «Python»)."""
    i = f.indicadores
    return {
        "van": i.van,
        "van_proyecto": i.van_proyecto,
        "tir_proyecto": i.tir_proyecto,
        "tir_capital": i.tir_capital,
        "ingresos": i.ingresos,
        "costo_total": i.costo_total,
        "utilidad": i.utilidad,
        "utilidad_sobre_costo": i.utilidad_sobre_costo,
        "iue": i.iue,
        "exposicion_capital": i.exposicion_capital,
        "exposicion_proyecto": i.exposicion_proyecto,
        "deuda_maxima": i.deuda_maxima,
        "intereses": i.intereses,
        "cobertura_minima": i.cobertura_minima,
        "precio_maximo": precio_maximo_terreno(p).precio,
    }


def libro(p: Parametros) -> Workbook:
    """La planilla con fórmulas, con tantas filas como meses tiene el caso en Python."""
    f = flujos(p)
    wb = Workbook()
    hoja_s = wb.active
    assert hoja_s is not None
    hoja_s.title = "Supuestos"
    s = _supuestos(hoja_s, p)

    hoja_f = wb.create_sheet("Flujos")
    primera, ultima = 2, len(f.meses) + 1
    columnas = _columnas(s, primera, ultima)
    hoja_f.append(["Mes", *[c.encabezado for c in columnas]])
    for t in f.meses:
        r = primera + t
        hoja_f.append([t, *[c.formula(r, r == primera) for c in columnas]])
        for k, c in enumerate(columnas, start=2):
            hoja_f.cell(r, k).number_format = c.formato
    for celda in hoja_f[1]:
        celda.font, celda.fill = NEGRITA, ENCABEZADO
        celda.alignment = Alignment(wrap_text=True, vertical="top")
    hoja_f.row_dimensions[1].height = 48
    hoja_f.column_dimensions["A"].width = 6
    for k in range(2, len(columnas) + 2):
        hoja_f.column_dimensions[get_column_letter(k)].width = 14
    hoja_f.freeze_panes = "B2"

    hoja_i = wb.create_sheet("Indicadores")
    hoja_i.append(["Indicador", "Excel (fórmula)", "Python (valor)", "Diferencia"])
    python = valores_python(f, p)
    for k, ind in enumerate(indicadores(s, letras(columnas), primera, ultima), start=2):
        valor = python[ind.clave]
        hoja_i.append([ind.nombre, ind.formula, valor, f'=IF(ISNUMBER(C{k}),B{k}-C{k},"")'])
        for columna in (2, 3, 4):
            hoja_i.cell(k, columna).number_format = ind.formato
    hoja_i.append([])
    hoja_i.append(
        [
            "Filas suficientes (el cierre cae dentro de la hoja)",
            f'=IF({s["cierre"]}<=MAX(Flujos!A{primera}:A{ultima}),"sí","no")',
        ]
    )
    hoja_i.append(["Montos en USD; mes 0 = compra del lote. Todas las cifras son supuestos (ver el README)."])
    hoja_i.cell(hoja_i.max_row, 1).font = GRIS
    for celda in hoja_i[1]:
        celda.font, celda.fill = NEGRITA, ENCABEZADO
    for letra, ancho in zip("ABCD", (52, 18, 18, 14), strict=True):
        hoja_i.column_dimensions[letra].width = ancho

    wb.calculation.fullCalcOnLoad = True  # openpyxl no guarda resultados: que Excel calcule al abrir
    wb.properties.creator = "inmobiliario"
    wb.properties.created = FECHA_FIJA
    wb.properties.modified = FECHA_FIJA
    return wb


def _determinista(contenido: bytes) -> bytes:
    """Reescribe el zip con fechas fijas (openpyxl pone la hora de guardado en el zip y en core.xml).

    También fija el sistema de origen de cada entrada, para que el archivo salga igual en Windows y en Linux.
    """
    fecha = FECHA_FIJA.strftime("%Y-%m-%dT%H:%M:%SZ")
    salida = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(contenido)) as origen, zipfile.ZipFile(salida, "w") as destino:
        for info in origen.infolist():
            datos = origen.read(info.filename)
            if info.filename == "docProps/core.xml":
                texto = datos.decode("utf-8")
                texto = re.sub(r"(<dcterms:(?:created|modified)[^>]*>)[^<]*(<)", rf"\g<1>{fecha}\g<2>", texto)
                datos = texto.encode("utf-8")
            nueva = zipfile.ZipInfo(info.filename, date_time=FECHA_FIJA.timetuple()[:6])
            nueva.compress_type = zipfile.ZIP_DEFLATED
            nueva.create_system = 3  # Unix, en cualquier sistema: si no, Windows escribe otro byte
            nueva.external_attr = 0o644 << 16
            destino.writestr(nueva, datos)
    return salida.getvalue()


def escribir(p: Parametros, ruta: Path) -> Path:
    """Guarda la planilla en ``ruta`` (bytes deterministas)."""
    buffer = io.BytesIO()
    libro(p).save(buffer)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(_determinista(buffer.getvalue()))
    return ruta
