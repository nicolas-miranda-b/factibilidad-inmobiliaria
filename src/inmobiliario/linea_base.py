"""Línea base: la regla del mercado «el terreno vale X % de las ventas» contra el modelo.

La incidencia del terreno (precio del terreno / ventas del proyecto) es la regla rápida con que
se tantea un lote: con X = 15 % (un supuesto, ver ``SupuestosAnalisis.incidencia_regla``), el
terreno vale el 15 % de lo que se va a vender. La regla no ve **cuándo** se cobra, **a qué
ritmo** se vende ni **cómo** se financia la obra. Para mostrar cuánto pesa cada cosa, el precio
máximo del modelo se arma en una cadena de variantes, en este orden:

1. sin costo del tiempo (tasa exigida 0 %), con todo vendido el primer mes de preventa y sin
   crédito: el precio que deja utilidad cero;
2. **el tiempo**: la misma venta, a la tasa exigida;
3. **la absorción**: al ritmo del caso base;
4. **la deuda**: con el crédito constructor. Es el precio máximo del modelo.

Cada paso cambia una sola cosa; la diferencia entre pasos es lo que pesa esa cosa en ese orden.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from inmobiliario.config import Parametros
from inmobiliario.flujos import flujos, precio_maximo_terreno, tasa_mensual


@dataclass(frozen=True)
class Paso:
    clave: str
    nombre: str
    precio: float  # precio máximo del terreno con este paso
    cambio: float  # contra el paso anterior (0 en el primero)


@dataclass(frozen=True)
class PuntoCurva:
    tasa: float
    con_credito: float
    sin_credito: float
    absorcion_lenta: float  # con crédito y la absorción del escenario adverso


@dataclass(frozen=True)
class LineaBase:
    incidencia: float
    ventas: float
    precio_regla: float
    precio_modelo: float
    precio_pedido: float
    van_regla: float  # VAN del capital si se paga lo de la regla
    tir_capital_regla: float | None
    tir_proyecto_regla: float | None
    utilidad_sobre_costo_regla: float
    mes_cobro_medio: float  # mes medio de cobro de las ventas, ponderado por lo cobrado
    descuento_cobro_medio: float  # cuánto vale hoy un dólar cobrado en ese mes, a la tasa exigida
    cadena: tuple[Paso, ...]
    curva: tuple[PuntoCurva, ...]

    @property
    def diferencia(self) -> float:
        """Lo que la regla paga de más (+) o de menos (−) contra el modelo."""
        return self.precio_regla - self.precio_modelo


def cadena(p: Parametros) -> tuple[Paso, ...]:
    """Las cuatro variantes del precio máximo, de la más simple al modelo completo."""
    venta_inmediata = replace(p, absorcion=float(p.unidades), credito_pct=0.0)
    variantes = (
        ("sin_tiempo", "Sin costo del tiempo", replace(venta_inmediata, tasa_exigida=0.0)),
        ("tiempo", "El tiempo", venta_inmediata),
        ("absorcion", "La absorción", replace(p, credito_pct=0.0)),
        ("deuda", "La deuda", p),
    )
    pasos: list[Paso] = []
    for clave, nombre, q in variantes:
        precio = precio_maximo_terreno(q).precio
        pasos.append(Paso(clave, nombre, precio, precio - pasos[-1].precio if pasos else 0.0))
    return tuple(pasos)


def curva(p: Parametros, tasas: tuple[float, ...], absorcion_lenta: float) -> tuple[PuntoCurva, ...]:
    """El precio máximo según la tasa exigida, con y sin crédito, y con la absorción lenta."""
    return tuple(
        PuntoCurva(
            tasa=r,
            con_credito=precio_maximo_terreno(replace(p, tasa_exigida=r)).precio,
            sin_credito=precio_maximo_terreno(replace(p, tasa_exigida=r, credito_pct=0.0)).precio,
            absorcion_lenta=precio_maximo_terreno(
                replace(p, tasa_exigida=r, absorcion=p.absorcion * absorcion_lenta)
            ).precio,
        )
        for r in tasas
    )


def linea_base(p: Parametros, incidencia: float, tasas: tuple[float, ...], absorcion_lenta: float) -> LineaBase:
    base = flujos(p)
    ventas = base.indicadores.ingresos
    precio_regla = incidencia * ventas
    con_regla = flujos(replace(p, precio_terreno=precio_regla)).indicadores
    cobros = [a + c + e for a, c, e in zip(base.anticipos, base.cuotas, base.escrituras, strict=True)]
    mes_medio = sum(t * c for t, c in enumerate(cobros)) / sum(cobros)
    pasos = cadena(p)
    return LineaBase(
        incidencia=incidencia,
        ventas=ventas,
        precio_regla=precio_regla,
        precio_modelo=pasos[-1].precio,
        precio_pedido=p.precio_terreno,
        van_regla=con_regla.van,
        tir_capital_regla=con_regla.tir_capital,
        tir_proyecto_regla=con_regla.tir_proyecto,
        utilidad_sobre_costo_regla=con_regla.utilidad_sobre_costo,
        mes_cobro_medio=mes_medio,
        descuento_cobro_medio=(1 + tasa_mensual(p.tasa_exigida)) ** -mes_medio,
        cadena=pasos,
        curva=curva(p, tasas, absorcion_lenta),
    )
