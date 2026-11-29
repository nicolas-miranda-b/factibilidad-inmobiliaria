"""Parámetros del caso: todo lo que se puede cambiar está en un solo lugar.

**Todo es supuesto.** Son órdenes de magnitud plausibles para un edificio de departamentos en un
barrio residencial de Santa Cruz de la Sierra (Bolivia), en USD como se cotiza ese mercado, pero
no salen de un relevamiento: cada cifra es un **supuesto a confirmar con el mercado** (corredores
inmobiliarios, constructoras, el banco y el contador del proyecto). No son datos de ningún cliente
ni de ninguna empresa.

:class:`Parametros` es plano a propósito (números y un booleano): es lo que recibe
:func:`inmobiliario.flujos.flujos` y lo que exporta ``export-web`` para que la página recalcule
en el navegador. La mezcla de tipologías (:data:`TIPOLOGIAS`) se resume en tres números: unidades,
m² vendibles y precio de lista promedio por m².
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DIR_SALIDAS = Path("outputs")
DIR_FIGURAS = Path("docs/img")
DIR_WEB = Path("outputs/web")

ROTULO_SUPUESTO = "supuesto a confirmar con el mercado"


@dataclass(frozen=True)
class Tipologia:
    """Un tipo de departamento: cuántos hay, cuántos m² vendibles tiene y a qué precio de lista."""

    nombre: str
    unidades: int
    m2: float  # m² vendibles por unidad (superficie del departamento)
    precio_m2: float  # USD por m² vendible, precio de lista (sin descuento de preventa)


# Mezcla de tipologías: 60 departamentos en un barrio residencial. Los chicos se venden algo más
# caros por m² (pasa en casi todos los mercados). Supuestos a confirmar con el mercado.
TIPOLOGIAS: tuple[Tipologia, ...] = (
    Tipologia("1 dormitorio", 18, 55.0, 1_480.0),
    Tipologia("2 dormitorios", 30, 80.0, 1_400.0),
    Tipologia("3 dormitorios", 12, 115.0, 1_360.0),
)
UNIDADES = sum(t.unidades for t in TIPOLOGIAS)
M2_VENDIBLES = sum(t.unidades * t.m2 for t in TIPOLOGIAS)
PRECIO_M2_PROMEDIO = sum(t.unidades * t.m2 * t.precio_m2 for t in TIPOLOGIAS) / M2_VENDIBLES
# m² vendibles / m² construidos: el resto son circulaciones, muros, áreas comunes y estacionamientos.
EFICIENCIA = 0.70
M2_CONSTRUIDOS = round(M2_VENDIBLES / EFICIENCIA)


@dataclass(frozen=True)
class Parametros:
    """Todo lo que recibe el modelo. Montos en USD; tiempos en meses desde la compra del lote (mes 0).

    El calendario sale de tres números: proyecto y permisos en los meses 1 a ``meses_proyecto``,
    obra en los ``meses_obra`` siguientes y entrega (escrituras de la preventa) el mes siguiente al
    fin de la obra. La preventa empieza en ``mes_inicio_preventa`` y se vende ``absorcion``
    unidades por mes (puede ser fraccionario: es un valor esperado).
    """

    # Terreno: lo que pide el vendedor, al contado en el mes 0
    precio_terreno: float = 650_000.0
    superficie_lote_m2: float = 1_600.0
    # El producto (de TIPOLOGIAS)
    unidades: int = UNIDADES
    m2_vendibles: float = M2_VENDIBLES
    m2_construidos: float = M2_CONSTRUIDOS
    precio_m2: float = PRECIO_M2_PROMEDIO  # USD por m² vendible, lista, promedio de la mezcla
    # Costos
    costo_obra_m2: float = 480.0  # USD por m² construido: obra gruesa, fina e instalaciones
    proyecto_pct: float = 0.06  # proyecto, estudios y permisos, en fracción del costo de obra
    meses_proyecto: int = 6  # meses 1 a 6; la obra empieza en el 7
    meses_obra: int = 24  # avance según una curva en S
    # Ventas
    mes_inicio_preventa: int = 6
    absorcion: float = 2.0  # unidades por mes
    descuento_preventa: float = 0.10  # sobre la lista, para lo que se firma antes de la entrega
    anticipo: float = 0.20  # de la preventa, al firmar
    cuotas_avance: float = 0.30  # de la preventa, en cuotas según el avance de obra que falta
    comision: float = 0.03  # comisión de venta sobre el precio del contrato, al firmar
    marketing_mes: float = 5_000.0  # USD al mes mientras quedan unidades por vender
    gastos_generales_mes: float = 7_000.0  # USD al mes, del mes 1 al cierre (gerencia y oficina)
    # Impuestos (simplificados: ver el README)
    it: float = 0.03  # impuesto a las transacciones, sobre lo cobrado
    iue: float = 0.25  # impuesto a las utilidades de las empresas, sobre la utilidad, al cierre
    # Crédito constructor
    credito_pct: float = 0.50  # tope en fracción del costo de obra; es también la parte de cada avance que desembolsa
    tasa_credito: float = 0.10  # anual nominal; se cobra 1/12 por mes
    capitalizar_intereses: bool = True  # si no, los intereses se pagan cada mes
    repago_escrituras: float = 1.0  # fracción de cada cobro de escritura que va a repagar la deuda
    meses_repago: int = 12  # a los N meses de la entrega se paga entero lo que quede (o antes, al cierre)
    # Decisión
    tasa_exigida: float = 0.20  # anual efectiva, sobre el capital propio del desarrollador

    def __post_init__(self) -> None:
        if self.unidades <= 0 or self.m2_vendibles <= 0 or self.m2_construidos <= 0:
            raise ValueError("las unidades y los m² tienen que ser positivos")
        if self.absorcion <= 0:
            raise ValueError("la absorción (unidades por mes) tiene que ser positiva")
        if self.meses_proyecto < 1 or self.meses_obra < 1:
            raise ValueError("el proyecto y la obra duran al menos un mes")
        if self.mes_inicio_preventa < 1:
            raise ValueError("la preventa empieza después de comprar el lote (mes 1 o más)")
        if self.meses_repago < 0:
            raise ValueError("el plazo de repago no puede ser negativo")
        if self.anticipo < 0 or self.cuotas_avance < 0 or self.anticipo + self.cuotas_avance > 1:
            raise ValueError("el anticipo y las cuotas son fracciones del precio que suman 1 o menos")
        fracciones = (self.descuento_preventa, self.comision, self.it, self.iue, self.credito_pct)
        if any(not 0 <= f < 1 for f in fracciones) or not 0 <= self.repago_escrituras <= 1:
            raise ValueError("descuento, comisión, impuestos, crédito y repago son fracciones entre 0 y 1")
        if self.tasa_exigida <= -1 or self.tasa_credito < 0:
            raise ValueError("la tasa exigida tiene que ser mayor que −100 % y la del crédito no negativa")


ROTULO_IMPUESTO = "simplificación: el tratamiento real lo define el contador"
ROTULO_DECISION = "decisión del desarrollador (supuesto)"
ROTULO_DERIVADO = "sale de la mezcla de tipologías"

# Cada parámetro: nombre para leer, unidad y rótulo (qué tipo de cifra es). En el orden de Parametros.
DESCRIPCIONES: dict[str, tuple[str, str, str]] = {
    "precio_terreno": ("Precio que pide el vendedor del lote, al contado en el mes 0", "USD", ROTULO_SUPUESTO),
    "superficie_lote_m2": ("Superficie del lote", "m²", ROTULO_SUPUESTO),
    "unidades": ("Departamentos", "unidades", ROTULO_DERIVADO),
    "m2_vendibles": ("Superficie vendible", "m²", ROTULO_DERIVADO),
    "m2_construidos": (f"Superficie construida (vendible / {EFICIENCIA:.2f})".replace(".", ","), "m²", ROTULO_SUPUESTO),
    "precio_m2": ("Precio de lista promedio", "USD por m² vendible", ROTULO_SUPUESTO),
    "costo_obra_m2": ("Costo de obra (gruesa, fina e instalaciones)", "USD por m² construido", ROTULO_SUPUESTO),
    "proyecto_pct": ("Proyecto, estudios y permisos", "fracción del costo de obra", ROTULO_SUPUESTO),
    "meses_proyecto": ("Meses de proyecto y permisos (del mes 1)", "meses", ROTULO_SUPUESTO),
    "meses_obra": ("Plazo de obra (curva en S)", "meses", ROTULO_SUPUESTO),
    "mes_inicio_preventa": ("Mes en que empieza la preventa", "mes", ROTULO_SUPUESTO),
    "absorcion": ("Absorción (ritmo de ventas)", "unidades por mes", ROTULO_SUPUESTO),
    "descuento_preventa": ("Descuento de preventa sobre la lista", "fracción", ROTULO_SUPUESTO),
    "anticipo": ("Anticipo de la preventa, al firmar", "fracción del precio", ROTULO_SUPUESTO),
    "cuotas_avance": ("Cuotas de la preventa según el avance de obra", "fracción del precio", ROTULO_SUPUESTO),
    "comision": ("Comisión de venta, al firmar", "fracción del precio", ROTULO_SUPUESTO),
    "marketing_mes": ("Marketing, mientras quedan unidades por vender", "USD al mes", ROTULO_SUPUESTO),
    "gastos_generales_mes": (
        "Gastos generales (gerencia y oficina), del mes 1 al cierre",
        "USD al mes",
        ROTULO_SUPUESTO,
    ),
    "it": ("IT, sobre lo cobrado", "fracción", ROTULO_IMPUESTO),
    "iue": ("IUE, sobre la utilidad, al cierre", "fracción", ROTULO_IMPUESTO),
    "credito_pct": (
        "Crédito constructor: tope y parte financiada de cada avance",
        "fracción del costo de obra",
        ROTULO_SUPUESTO,
    ),
    "tasa_credito": ("Tasa del crédito (nominal; 1/12 por mes)", "anual", ROTULO_SUPUESTO),
    "capitalizar_intereses": ("Intereses capitalizados (1) o pagados cada mes (0)", "sí o no", ROTULO_SUPUESTO),
    "repago_escrituras": ("Parte de cada cobro de escritura que repaga el crédito", "fracción", ROTULO_SUPUESTO),
    "meses_repago": ("Meses después de la entrega para pagar el saldo del crédito", "meses", ROTULO_SUPUESTO),
    "tasa_exigida": ("Tasa exigida al capital propio (efectiva)", "anual", ROTULO_DECISION),
}


@dataclass(frozen=True)
class Escenario:
    """Un escenario adverso: cambios sobre el caso base, con nombre."""

    clave: str
    nombre: str
    precio: float = 1.0  # multiplica precio_m2
    absorcion: float = 1.0  # multiplica absorcion
    costo_obra: float = 1.0  # multiplica costo_obra_m2
    tasa_credito_pp: float = 0.0  # se suma a tasa_credito (puntos porcentuales, en fracción)


ESCENARIOS: tuple[Escenario, ...] = (
    Escenario("precio", "Precio de venta −10 %", precio=0.90),
    Escenario("absorcion", "Absorción 30 % más lenta", absorcion=0.70),
    Escenario("costo", "Costo de obra +15 %", costo_obra=1.15),
    Escenario("tasa", "Tasa del crédito +3 pp", tasa_credito_pp=0.03),
    Escenario(
        "pesimista",
        "Combinación pesimista (las cuatro juntas)",
        precio=0.90,
        absorcion=0.70,
        costo_obra=1.15,
        tasa_credito_pp=0.03,
    ),
)


@dataclass(frozen=True)
class Variable:
    """Una variable de los quiebres y del tornado.

    ``sentido`` es hacia dónde empeora el VAN: −1 si baja (precio, absorción), +1 si sube (costo,
    tasas, plazos). El tornado la mueve ``± rango`` (en fracción si ``relativo``; si no, en la
    unidad de la variable). El quiebre se busca desde el caso base en el sentido adverso hasta
    ``limite`` (en la unidad de la variable).
    """

    clave: str  # el campo de Parametros
    nombre: str
    unidad: str
    sentido: int
    rango: float
    relativo: bool
    limite: float
    entera: bool = False


# El precio de venta y el costo de obra se mueven el mismo ±10 % en el tornado, para que sus barras se
# puedan comparar (el escenario de costo, en cambio, usa +15 %: la obra se pasa más de lo que baja el precio).
VARIABLES: tuple[Variable, ...] = (
    Variable("precio_m2", "Precio de venta", "USD por m² vendible", -1, 0.10, True, 400.0),
    Variable("absorcion", "Absorción", "unidades por mes", -1, 0.30, True, 0.2),
    Variable("costo_obra_m2", "Costo de obra", "USD por m² construido", +1, 0.10, True, 1_500.0),
    Variable("meses_obra", "Plazo de obra", "meses", +1, 4.0, False, 72.0, entera=True),
    Variable("mes_inicio_preventa", "Inicio de la preventa", "mes", +1, 3.0, False, 60.0, entera=True),
    Variable("descuento_preventa", "Descuento de preventa", "fracción de la lista", +1, 0.05, False, 0.60),
    Variable("tasa_credito", "Tasa del crédito", "anual", +1, 0.03, False, 0.80),
    Variable("tasa_exigida", "Tasa exigida al capital", "anual", +1, 0.03, False, 2.00),
)


@dataclass(frozen=True)
class SupuestosAnalisis:
    """Cómo se hace el análisis alrededor del modelo (no cambian los flujos del caso base)."""

    # Línea base: la regla del mercado «el terreno vale X % de las ventas» (incidencia del terreno).
    incidencia_regla: float = 0.15
    # Curva del precio máximo contra la tasa exigida (figura de la línea base).
    tasas_curva: tuple[float, ...] = tuple(round(0.08 + 0.01 * k, 2) for k in range(23))  # 8 % a 30 %
    escenarios: tuple[Escenario, ...] = ESCENARIOS
    variables: tuple[Variable, ...] = VARIABLES
    pasos_quiebre: int = 60  # tramos en que se recorre cada variable continua antes de la bisección

    def __post_init__(self) -> None:
        if not 0 < self.incidencia_regla < 1:
            raise ValueError("la incidencia del terreno es una fracción de las ventas")


@dataclass(frozen=True)
class Caso:
    """El caso del README: los parámetros del proyecto y los del análisis."""

    parametros: Parametros = field(default_factory=Parametros)
    analisis: SupuestosAnalisis = field(default_factory=SupuestosAnalisis)
