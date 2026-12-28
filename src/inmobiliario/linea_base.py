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

Cada paso cambia una sola cosa del calendario; la diferencia entre pasos es lo que pesa esa cosa en
ese orden. El paso de la absorción trae un efecto más: al ritmo del caso base, lo que se firma después
de la entrega va a precio de lista, sin el descuento de preventa, y las ventas suben. Para separarlo,
se informa también cuánto restaría ese paso sin descuento de preventa (en las dos variantes).

El crédito suma valor porque el capital apalancado se descuenta a la misma tasa exigida que el
proyecto sin deuda. :func:`tasa_sin_ventaja_del_credito` da la tasa que habría que exigirle al
capital con deuda para que el crédito no sume nada.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from inmobiliario.config import Parametros
from inmobiliario.flujos import ITERACIONES, FlujosMensuales, flujos, precio_maximo_terreno, tasa_mensual


@dataclass(frozen=True)
class Paso:
    clave: str
    nombre: str
    precio: float  # precio máximo del terreno con este paso
    cambio: float  # contra el paso anterior (0 en el primero)


# Los tres costos que se agregaron al modelo en diciembre de 2026, en el orden en que se suman.
COSTOS_AGREGADOS: tuple[tuple[str, str], ...] = (
    ("imprevistos_pct", "Imprevistos de obra"),
    ("supervision_pct", "Supervisión de obra"),
    ("gastos_compra_pct", "Gastos de compra del lote"),
)


def costos_agregados(p: Parametros) -> tuple[Paso, ...]:
    """El precio máximo sin los tres costos agregados y al sumarlos de a uno; termina en el del modelo."""
    q = replace(p, imprevistos_pct=0.0, supervision_pct=0.0, gastos_compra_pct=0.0)
    pasos = [Paso("sin_costos_agregados", "Sin esos tres costos", precio_maximo_terreno(q).precio, 0.0)]
    for clave, nombre in COSTOS_AGREGADOS:
        q = con_costo(q, clave, float(getattr(p, clave)))
        precio = precio_maximo_terreno(q).precio
        pasos.append(Paso(clave, nombre, precio, precio - pasos[-1].precio))
    return tuple(pasos)


def con_costo(p: Parametros, clave: str, valor: float) -> Parametros:
    cambio: dict[str, Any] = {clave: valor}
    return replace(p, **cambio)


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
    # Mes medio de cobro de las ventas en la variante «El tiempo» (todo firmado el primer mes de
    # preventa), ponderado por lo cobrado, y cuánto vale hoy un dólar cobrado ese mes a la tasa exigida.
    mes_cobro_medio: float
    descuento_cobro_medio: float
    ventas_venta_inmediata: float  # las ventas de esa variante: todo con descuento de preventa
    absorcion_sin_descuento: float  # el cambio del paso «La absorción» sin descuento de preventa
    # La tasa exigida al capital con crédito con la que el precio máximo baja al de sin crédito (None si
    # el crédito no suma valor a la tasa exigida o no hay tasa en el rango que lo iguale).
    tasa_sin_ventaja_del_credito: float | None
    cadena: tuple[Paso, ...]
    curva: tuple[PuntoCurva, ...]

    @property
    def diferencia(self) -> float:
        """Lo que la regla paga de más (+) o de menos (−) contra el modelo."""
        return self.precio_regla - self.precio_modelo


def venta_inmediata(p: Parametros) -> Parametros:
    """La variante «El tiempo»: las unidades firmadas el primer mes de preventa, sin crédito."""
    return replace(p, absorcion=float(p.unidades), credito_pct=0.0)


def mes_medio_de_cobro(f: FlujosMensuales) -> float:
    """El mes medio de cobro de las ventas (anticipos, cuotas y escrituras), ponderado por lo cobrado."""
    cobros = [a + c + e for a, c, e in zip(f.anticipos, f.cuotas, f.escrituras, strict=True)]
    return sum(t * c for t, c in enumerate(cobros)) / sum(cobros)


def tasa_sin_ventaja_del_credito(p: Parametros, tasa_maxima: float = 2.0) -> float | None:
    """La tasa exigida al capital con crédito que deja el precio máximo igual al de sin crédito.

    El precio máximo baja con la tasa exigida, así que se biseca entre la tasa del caso y
    ``tasa_maxima``.
    """
    objetivo = precio_maximo_terreno(replace(p, credito_pct=0.0)).precio

    def exceso(tasa: float) -> float:
        return precio_maximo_terreno(replace(p, tasa_exigida=tasa)).precio - objetivo

    bajo, alto = p.tasa_exigida, tasa_maxima
    if exceso(bajo) <= 0 or exceso(alto) >= 0:
        return None
    for _ in range(ITERACIONES):
        medio = (bajo + alto) / 2
        if exceso(medio) > 0:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


def cadena(p: Parametros) -> tuple[Paso, ...]:
    """Las cuatro variantes del precio máximo, de la más simple al modelo completo."""
    inmediata = venta_inmediata(p)
    variantes = (
        ("sin_tiempo", "Sin costo del tiempo", replace(inmediata, tasa_exigida=0.0)),
        ("tiempo", "El tiempo", inmediata),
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
    inmediata = venta_inmediata(p)
    f_inmediata = flujos(inmediata)
    mes_medio = mes_medio_de_cobro(f_inmediata)
    sin_descuento = (
        precio_maximo_terreno(replace(p, credito_pct=0.0, descuento_preventa=0.0)).precio
        - precio_maximo_terreno(replace(inmediata, descuento_preventa=0.0)).precio
    )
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
        ventas_venta_inmediata=f_inmediata.indicadores.ingresos,
        absorcion_sin_descuento=sin_descuento,
        tasa_sin_ventaja_del_credito=tasa_sin_ventaja_del_credito(p),
        cadena=pasos,
        curva=curva(p, tasas, absorcion_lenta),
    )
