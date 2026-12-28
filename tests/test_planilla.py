"""Contraste independiente: las fórmulas de ``evaluacion.xlsx``, evaluadas con ``formulas``, dan lo mismo que Python.

La librería ``formulas`` es un motor de cálculo de Excel escrito en Python que no comparte código
con el modelo: lee el archivo, arma el grafo de fórmulas y lo calcula. Se compara cada celda de
la hoja «Flujos» (todas las columnas, todos los meses) y cada indicador de «Indicadores».
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from inmobiliario.config import ESCENARIOS, Parametros
from inmobiliario.flujos import FlujosMensuales, flujos, precio_maximo_terreno
from inmobiliario.planilla import DERIVADOS, _columnas, escribir, indicadores, letras, valores_python
from inmobiliario.sensibilidad import aplicar

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import formulas

CASOS = {
    "base": Parametros(),
    # Intereses pagados, repago con el 60 % de cada escritura y vencimiento a los 3 meses.
    "intereses_pagados": replace(
        Parametros(),
        capitalizar_intereses=False,
        tasa_credito=0.13,
        repago_escrituras=0.6,
        meses_repago=3,
        absorcion=1.6,
    ),
    # Sin preventa: todo contra entrega, desde el mes de la entrega.
    "contra_entrega": replace(Parametros(), mes_inicio_preventa=31, absorcion=4.0),
    # Utilidad negativa (IUE cero) y cobertura cero después de la entrega.
    "pesimista": aplicar(Parametros(), next(e for e in ESCENARIOS if e.clave == "pesimista")),
}


@dataclass(frozen=True)
class Evaluada:
    p: Parametros
    f: FlujosMensuales
    celdas: dict[tuple[str, str], Any]  # (hoja, celda) -> valor calculado por `formulas`


def _evaluar(ruta: Path) -> dict[tuple[str, str], Any]:
    modelo = formulas.ExcelModel().loads(str(ruta)).finish()
    salida: dict[tuple[str, str], Any] = {}
    for clave, valor in modelo.calculate().items():
        hoja, celda = clave.rsplit("!", 1)
        hoja = hoja.split("]", 1)[1].strip("'").upper()
        if ":" in celda:
            continue
        dato = getattr(valor, "value", valor)
        salida[(hoja, celda.upper())] = (
            dato[0][0] if hasattr(dato, "__getitem__") and not isinstance(dato, str) else dato
        )
    return salida


@pytest.fixture(scope="module", params=sorted(CASOS))
def evaluada(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Evaluada:
    p = CASOS[request.param]
    ruta = escribir(p, tmp_path_factory.mktemp(request.param) / "evaluacion.xlsx")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        celdas = _evaluar(ruta)
    return Evaluada(p, flujos(p), celdas)


def _numero(valor: Any) -> float | None:
    if valor is None or valor == "":
        return None
    return float(valor)


def test_cada_celda_de_flujos_da_lo_mismo_que_python(evaluada: Evaluada) -> None:
    columnas = _columnas(dict.fromkeys([*Parametros.__dataclass_fields__, *(d.clave for d in DERIVADOS)], "X"), 2, 3)
    letra = letras(columnas)
    f = evaluada.f
    comparadas = 0
    for c in columnas:
        if not hasattr(f, c.clave):
            continue  # auxiliares de la planilla
        serie = getattr(f, c.clave)
        for t in f.meses:
            excel = _numero(evaluada.celdas[("FLUJOS", f"{letra[c.clave]}{t + 2}")])
            python = serie[t]
            if python is None:
                assert excel is None, (c.clave, t)
            else:
                assert excel == pytest.approx(python, rel=1e-9, abs=1e-6), (c.clave, t)
            comparadas += 1
    assert comparadas >= 25 * len(f.meses)


def test_cada_indicador_da_lo_mismo_que_python(evaluada: Evaluada) -> None:
    s = dict.fromkeys([*Parametros.__dataclass_fields__, *(d.clave for d in DERIVADOS)], "X")
    python = valores_python(evaluada.f, evaluada.p)
    filas = indicadores(s, letras(_columnas(s, 2, 3)), 2, 3)
    pm = precio_maximo_terreno(evaluada.p)
    for fila, ind in enumerate(filas, start=2):
        excel = _numero(evaluada.celdas[("INDICADORES", f"B{fila}")])
        esperado = python[ind.clave]
        if ind.clave == "precio_maximo" and pm.metodo != "cerrado":
            continue  # la fórmula cerrada de la planilla no vale cuando la utilidad cambia de signo
        assert esperado is not None, ind.clave
        assert excel == pytest.approx(esperado, rel=1e-9, abs=1e-6), ind.clave
    assert evaluada.celdas[("INDICADORES", f"B{len(filas) + 3}")] == "sí"  # filas suficientes


def test_las_formulas_apuntan_a_su_columna(tmp_path: Path) -> None:
    """Cada referencia a «Flujos» en las fórmulas va a la columna que dice su encabezado."""
    ruta = escribir(Parametros(), tmp_path / "evaluacion.xlsx")
    wb = load_workbook(ruta)
    hoja = wb["Flujos"]
    encabezados = {get_column_letter(k): celda.value for k, celda in enumerate(hoja[1], start=1)}
    columnas = _columnas(dict.fromkeys([*Parametros.__dataclass_fields__, *(d.clave for d in DERIVADOS)], "X"), 2, 3)
    assert [c.encabezado for c in columnas] == [encabezados[letras(columnas)[c.clave]] for c in columnas]
    # Las letras escritas a mano en las fórmulas son las de letras(): por ejemplo, el flujo del
    # capital (AH) suma operativo (W), desembolso (AD), interés pagado (AC), repago (AE) e IUE (AG).
    letra = letras(columnas)
    formula = hoja[f"{letra['flujo_capital']}5"].value
    for clave in ("operativo", "desembolsos", "intereses_pagados", "repagos", "iue"):
        assert re.search(rf"\b{letra[clave]}5\b", formula), clave
    assert hoja["A2"].value == 0
    assert hoja[f"A{hoja.max_row}"].value == len(flujos(Parametros()).meses) - 1
    # Solo los supuestos son valores: en «Flujos» todo lo que no es el mes es una fórmula.
    for fila in hoja.iter_rows(min_row=2, min_col=2):
        assert all(isinstance(c.value, str) and c.value.startswith("=") for c in fila)
    indicadores_hoja = wb["Indicadores"]
    assert indicadores_hoja["B2"].value.startswith(f"=Flujos!{letra['flujo_capital']}2+NPV(")
    assert "IRR(" in indicadores_hoja["B5"].value


def test_la_planilla_es_determinista(tmp_path: Path) -> None:
    a = escribir(Parametros(), tmp_path / "a.xlsx").read_bytes()
    b = escribir(Parametros(), tmp_path / "b.xlsx").read_bytes()
    assert a == b
