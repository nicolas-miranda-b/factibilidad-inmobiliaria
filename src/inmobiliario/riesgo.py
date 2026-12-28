"""Riesgo: simulación de Monte Carlo con variables correlacionadas, en vez de escenarios sueltos.

Los escenarios del README mueven una variable (o las cuatro juntas) a un valor elegido. La
simulación sortea las cinco a la vez, miles de veces, y devuelve una **distribución** del VAN y
del precio máximo del terreno: con qué probabilidad el capital no llega a la tasa exigida, cuánto
se pierde en la cola mala y qué precio del lote deja una confianza dada.

Cómo se sortea (``docs/metodo.md`` §6):

1. **Hipercubo latino**: cada variable recorre sus ``n`` estratos de igual probabilidad una sola
   vez, en orden barajado. Cubre los rangos más parejo que el sorteo simple.
2. **Cópula gaussiana**: los uniformes pasan a normales, se mezclan con el factor de Cholesky de
   la matriz de correlaciones y vuelven a uniformes. Las variables quedan correlacionadas sin
   cambiar la distribución de cada una.
3. **Triangular**: cada uniforme pasa por la inversa de la distribución triangular de su variable
   (mínimo, más probable = caso base, máximo).

**Las distribuciones son supuestos** (:data:`inmobiliario.config.INCIERTAS`), igual que todo lo
demás: la probabilidad que sale es la de esos rangos, no la del mercado. Por eso la simulación
se repite con otra forma (rangos asimétricos) y sin correlaciones, y se informa cuánto cambia.

Reproducibilidad: solo se usa ``random.Random(semilla).random()`` (el mismo resultado en
cualquier sistema), las sumas son exactas (``math.fsum``) y lo sorteado se redondea a precisión
fija antes de entrar al modelo, así una diferencia en el último bit de ``log`` o ``erf`` entre
sistemas no cambia ninguna corrida.
"""

from __future__ import annotations

import bisect
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from statistics import NormalDist
from typing import Any

from inmobiliario.config import DECIMALES_SORTEO, Escenario, Incierta, Parametros, SupuestosRiesgo
from inmobiliario.flujos import FlujosMensuales, flujos, tasa_mensual
from inmobiliario.sensibilidad import aplicar

NORMAL = NormalDist()
CUANTILES = (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95)
CUANTILES_ABANICO = (0.05, 0.25, 0.50, 0.75, 0.95)
COLA = 0.05  # la cola mala del valor en riesgo


# --------------------------------------------------------------------------- #
# Sorteo
# --------------------------------------------------------------------------- #


def cholesky(matriz: Sequence[Sequence[float]]) -> list[list[float]]:
    """Factor triangular inferior L con L·Lᵀ = matriz. Falla si la matriz no es definida positiva.

    A mano (sumas, productos y raíces, que dan lo mismo en cualquier procesador) en vez de con
    una librería de álgebra lineal, cuyo último bit depende del procesador.
    """
    n = len(matriz)
    ele = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            suma = math.fsum(ele[i][k] * ele[j][k] for k in range(j))
            if i == j:
                resto = matriz[i][i] - suma
                if resto <= 0:
                    raise ValueError("la matriz de correlaciones no es definida positiva")
                ele[i][j] = math.sqrt(resto)
            else:
                ele[i][j] = (matriz[i][j] - suma) / ele[j][j]
    return ele


def matriz_correlaciones(s: SupuestosRiesgo) -> list[list[float]]:
    claves = [v.clave for v in s.inciertas]
    matriz = [[1.0 if i == j else 0.0 for j in range(len(claves))] for i in range(len(claves))]
    for a, b, r in s.correlaciones:
        i, j = claves.index(a), claves.index(b)
        matriz[i][j] = matriz[j][i] = r
    return matriz


def triangular_inversa(u: float, minimo: float, maximo: float, moda: float = 0.0) -> float:
    """El valor con probabilidad acumulada ``u`` en una triangular (mínimo, moda, máximo)."""
    corte = (moda - minimo) / (maximo - minimo)
    if u <= corte:
        return minimo + math.sqrt(u * (maximo - minimo) * (moda - minimo))
    return maximo - math.sqrt((1 - u) * (maximo - minimo) * (maximo - moda))


def triangular_acumulada(x: float, minimo: float, maximo: float, moda: float = 0.0) -> float:
    """P(X ≤ x) en una triangular (mínimo, moda, máximo)."""
    if x <= minimo:
        return 0.0
    if x >= maximo:
        return 1.0
    if x <= moda:
        return (x - minimo) ** 2 / ((maximo - minimo) * (moda - minimo))
    return 1 - (maximo - x) ** 2 / ((maximo - minimo) * (maximo - moda))


def _barajar(valores: list[float], rng: random.Random) -> None:
    """Fisher-Yates con ``rng.random()``, lo único de ``random`` que Python garantiza estable."""
    for i in range(len(valores) - 1, 0, -1):
        j = int(rng.random() * (i + 1))
        valores[i], valores[j] = valores[j], valores[i]


def hipercubo_latino(n: int, k: int, rng: random.Random) -> list[list[float]]:
    """``n`` puntos en (0, 1)^k: en cada dimensión hay exactamente uno por estrato de ancho 1/n."""
    columnas = []
    for _ in range(k):
        columna = [(i + rng.random()) / n for i in range(n)]
        _barajar(columna, rng)
        columnas.append(columna)
    return [[columnas[d][i] for d in range(k)] for i in range(n)]


def cambio(v: Incierta, u: float) -> float:
    """El cambio de la variable contra el caso base con probabilidad acumulada ``u``, redondeado."""
    x = triangular_inversa(u, v.minimo, v.maximo)
    return float(round(x)) if v.entera else round(x, DECIMALES_SORTEO)


def sortear(
    s: SupuestosRiesgo,
    n: int,
    rng: random.Random,
    inciertas: Sequence[Incierta] | None = None,
    correlacionadas: bool = True,
) -> list[tuple[float, ...]]:
    """``n`` sorteos de los cambios de cada variable incierta contra el caso base."""
    inciertas = s.inciertas if inciertas is None else inciertas
    ele = cholesky(matriz_correlaciones(s))
    k = len(inciertas)
    salida = []
    for punto in hipercubo_latino(n, k, rng):
        if correlacionadas:
            z = [NORMAL.inv_cdf(u) for u in punto]
            punto = [NORMAL.cdf(math.fsum(ele[i][j] * z[j] for j in range(i + 1))) for i in range(k)]
        salida.append(tuple(cambio(v, u) for v, u in zip(inciertas, punto, strict=True)))
    return salida


def con_cambios(p: Parametros, inciertas: Sequence[Incierta], cambios: Sequence[float]) -> Parametros:
    """Los parámetros con cada variable incierta movida su cambio (relativo o en su unidad)."""
    nuevos: dict[str, Any] = {}
    for v, c in zip(inciertas, cambios, strict=True):
        base = getattr(p, v.clave)
        nuevos[v.clave] = round(base + c) if v.entera else (base * (1 + c) if v.relativo else base + c)
    return replace(p, **nuevos)


# --------------------------------------------------------------------------- #
# Una corrida
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Corrida:
    """Una simulación: lo sorteado y lo que da el modelo, al precio del terreno pedido."""

    cambios: tuple[float, ...]  # de cada variable incierta, en orden
    van: float  # del capital, a la tasa exigida
    precio_maximo: float  # el precio del terreno con VAN = 0 en esta corrida
    utilidad_neta: float  # después del IUE, sin descontar: negativa = se pierde plata
    exposicion: float  # el capital propio que llega a estar puesto a la vez
    cobertura_minima: float | None
    mes_cierre: int
    caja: tuple[float, ...]  # caja acumulada del capital propio, mes a mes


def precio_maximo_por_tramos(p: Parametros, f: FlujosMensuales) -> float:
    """El precio máximo del terreno, cerrado también cuando la utilidad cambia de signo.

    El VAN es lineal por tramos en el precio del terreno ``T``, con un solo quiebre donde la
    utilidad se hace cero (``docs/metodo.md`` §3): cada dólar de terreno, con sus gastos de compra ``g``,
    baja el VAN ``1 + g`` dólares y, mientras hay utilidad, ahorra ``IUE · d`` de impuesto al cierre sobre
    lo mismo. Con ``x = (1 + g)(T − T₀)``:

        VAN(x) = VAN₀ − x − IUE · d · (max(0, U₀ − x) − max(0, U₀))

    Se resuelve VAN(x) = 0 en el tramo con utilidad y, si la solución cae fuera, en el otro.
    Da lo mismo que :func:`inmobiliario.flujos.precio_maximo_terreno` (que biseca en ese caso)
    sin volver a evaluar el modelo: lo comprueba ``tests/test_riesgo.py``.
    """
    i = f.indicadores
    ahorro = p.iue * (1 + tasa_mensual(p.tasa_exigida)) ** -i.mes_cierre
    con_utilidad = (i.van - ahorro * (i.utilidad - max(0.0, i.utilidad))) / (1 - ahorro)
    x = con_utilidad if con_utilidad < i.utilidad else i.van + ahorro * max(0.0, i.utilidad)
    return p.precio_terreno + x / (1 + p.gastos_compra_pct)


def caja_acumulada(flujo: Sequence[float]) -> list[float]:
    acumulado, salida = 0.0, []
    for x in flujo:
        acumulado += x
        salida.append(acumulado)
    return salida


def correr(p: Parametros, inciertas: Sequence[Incierta], cambios: tuple[float, ...]) -> Corrida:
    q = con_cambios(p, inciertas, cambios)
    f = flujos(q, calcular_tir=False)
    i = f.indicadores
    return Corrida(
        cambios=cambios,
        van=i.van,
        precio_maximo=precio_maximo_por_tramos(q, f),
        utilidad_neta=i.utilidad_neta,
        exposicion=i.exposicion_capital,
        cobertura_minima=i.cobertura_minima,
        mes_cierre=i.mes_cierre,
        caja=tuple(caja_acumulada(f.flujo_capital)),
    )


# --------------------------------------------------------------------------- #
# Resúmenes
# --------------------------------------------------------------------------- #


def cuantil(ordenados: Sequence[float], q: float) -> float:
    """Cuantil ``q`` de una lista ordenada, interpolando entre vecinos (el de numpy por defecto)."""
    posicion = q * (len(ordenados) - 1)
    abajo = math.floor(posicion)
    arriba = min(abajo + 1, len(ordenados) - 1)
    return ordenados[abajo] + (ordenados[arriba] - ordenados[abajo]) * (posicion - abajo)


def prob_conviene(ordenados: Sequence[float], precio: float) -> float:
    """Fracción de corridas cuyo precio máximo alcanza ``precio`` (P(VAN ≥ 0) pagando eso)."""
    return 1 - bisect.bisect_left(ordenados, precio) / len(ordenados)


def media(valores: Sequence[float]) -> float:
    return math.fsum(valores) / len(valores)


def error_estandar(por_replica: Sequence[float]) -> float:
    """Error estándar de la media de las réplicas: su desvío entre √(cantidad)."""
    m = media(por_replica)
    varianza = math.fsum((x - m) ** 2 for x in por_replica) / (len(por_replica) - 1)
    return math.sqrt(varianza / len(por_replica))


@dataclass(frozen=True)
class Resumen:
    """Una variable de resultado en todas las corridas: media, cuantiles y los valores ordenados."""

    media: float
    cuantiles: dict[float, float]  # los de CUANTILES
    ordenados: tuple[float, ...]

    def cuantil(self, q: float) -> float:
        return cuantil(self.ordenados, q)

    def acumulada(self, x: float) -> float:
        """Fracción de corridas con valor ≤ x."""
        return sum(v <= x for v in self.ordenados) / len(self.ordenados)


def resumir(valores: Sequence[float]) -> Resumen:
    ordenados = tuple(sorted(valores))
    return Resumen(media(ordenados), {q: cuantil(ordenados, q) for q in CUANTILES}, ordenados)


@dataclass(frozen=True)
class EscenarioEnRiesgo:
    """Dónde cae un escenario determinista del README dentro de la distribución simulada."""

    escenario: Escenario
    van: float
    percentil: float  # fracción de corridas con VAN menor o igual que el del escenario
    probabilidad: float  # de que las variables que mueve el escenario salgan, todas, igual o peor
    exacta: bool  # la probabilidad sale de la triangular (una variable) o de contar corridas (varias)


@dataclass(frozen=True)
class Abanico:
    """Caja acumulada del capital propio, mes a mes: cuantiles entre corridas y el caso base."""

    meses: tuple[int, ...]
    cuantiles: dict[float, tuple[float, ...]]  # los de CUANTILES_ABANICO
    base: tuple[float, ...]


@dataclass(frozen=True)
class Variante:
    """La misma simulación con otro supuesto (sin correlaciones o con rangos asimétricos), resumida."""

    inciertas: tuple[Incierta, ...]
    correlacionadas: bool
    n: int
    prob_van_negativo: float
    error_prob_van_negativo: float
    van: Resumen
    precio_maximo: Resumen
    confianza: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Riesgo:
    supuestos: SupuestosRiesgo
    precio_pedido: float
    van_base: float
    corridas: tuple[Corrida, ...]
    van: Resumen
    precio_maximo: Resumen
    exposicion: Resumen
    prob_van_negativo: float  # P(el capital no llega a la tasa exigida)
    error_prob_van_negativo: float  # error estándar, de la dispersión entre réplicas
    prob_perdida: float  # P(utilidad neta < 0): se pierde plata, sin descontar
    error_prob_perdida: float
    error_van_medio: float
    valor_en_riesgo: float  # el VAN del 5 % peor (cuantil 0,05)
    cola: float  # el VAN medio dentro de ese 5 % peor
    prob_cobertura_baja: float  # P(cobertura mínima con ventas firmadas < 1)
    confianza: tuple[tuple[float, float], ...]  # (confianza, precio del terreno que la deja)
    histograma: tuple[tuple[float, int], ...]  # (borde izquierdo de la barra, corridas)
    abanico: Abanico
    escenarios: tuple[EscenarioEnRiesgo, ...]
    independiente: Variante  # sin correlaciones, para ver cuánto pesan
    asimetrica: Variante  # con la estimación de tres puntos asimétrica

    @property
    def n(self) -> int:
        return len(self.corridas)

    def prob_conviene(self, precio_terreno: float) -> float:
        """P(VAN ≥ 0) si el terreno se paga ``precio_terreno``: las corridas cuyo máximo lo alcanza."""
        return sum(c.precio_maximo >= precio_terreno for c in self.corridas) / self.n

    def escenario(self, clave: str) -> EscenarioEnRiesgo:
        return next(e for e in self.escenarios if e.escenario.clave == clave)


def _histograma(valores: Sequence[float], ancho: float) -> tuple[tuple[float, int], ...]:
    primero = math.floor(min(valores) / ancho)
    ultimo = math.floor(max(valores) / ancho)
    cuentas = [0] * (ultimo - primero + 1)
    for v in valores:
        cuentas[math.floor(v / ancho) - primero] += 1
    return tuple(((primero + k) * ancho, c) for k, c in enumerate(cuentas))


def _abanico(corridas: Sequence[Corrida], base: Sequence[float]) -> Abanico:
    """Cada corrida cierra en su mes; después de cerrar, su caja acumulada queda en el valor final."""
    largo = max(max(len(c.caja) for c in corridas), len(base))

    def hasta(caja: Sequence[float], t: int) -> float:
        return caja[min(t, len(caja) - 1)]

    cuantiles: dict[float, list[float]] = {q: [] for q in CUANTILES_ABANICO}
    for t in range(largo):
        columna = sorted(hasta(c.caja, t) for c in corridas)
        for q in cuantiles:
            cuantiles[q].append(cuantil(columna, q))
    return Abanico(
        meses=tuple(range(largo)),
        cuantiles={q: tuple(v) for q, v in cuantiles.items()},
        base=tuple(hasta(base, t) for t in range(largo)),
    )


def _adversas(s: SupuestosRiesgo, e: Escenario) -> list[tuple[int, float, int]]:
    """Las variables que mueve el escenario: (posición, cambio contra el caso base, sentido adverso)."""
    posicion = {v.clave: k for k, v in enumerate(s.inciertas)}
    movidas = []
    if e.precio != 1:
        movidas.append((posicion["precio_m2"], e.precio - 1, -1))
    if e.absorcion != 1:
        movidas.append((posicion["absorcion"], e.absorcion - 1, -1))
    if e.costo_obra != 1:
        movidas.append((posicion["costo_obra_m2"], e.costo_obra - 1, 1))
    if e.tasa_credito_pp != 0:
        movidas.append((posicion["tasa_credito"], e.tasa_credito_pp, 1))
    return movidas


def _escenarios(
    p: Parametros, s: SupuestosRiesgo, escenarios: Sequence[Escenario], corridas: Sequence[Corrida], van: Resumen
) -> tuple[EscenarioEnRiesgo, ...]:
    salida = []
    for e in escenarios:
        van_e = flujos(aplicar(p, e), calcular_tir=False).indicadores.van
        movidas = _adversas(s, e)
        if len(movidas) == 1:  # una sola variable: la probabilidad exacta de la triangular
            k, valor, sentido = movidas[0]
            acumulada = triangular_acumulada(valor, s.inciertas[k].minimo, s.inciertas[k].maximo)
            probabilidad, exacta = (acumulada if sentido < 0 else 1 - acumulada), True
        else:  # varias: las corridas que salieron igual o peor en todas
            peores = sum(all((c.cambios[k] - valor) * sentido >= 0 for k, valor, sentido in movidas) for c in corridas)
            probabilidad, exacta = peores / len(corridas), False
        salida.append(EscenarioEnRiesgo(e, van_e, van.acumulada(van_e), probabilidad, exacta))
    return tuple(salida)


# --------------------------------------------------------------------------- #
# Simulación
# --------------------------------------------------------------------------- #


def _variante(
    p: Parametros, s: SupuestosRiesgo, rng: random.Random, inciertas: tuple[Incierta, ...], correlacionadas: bool
) -> Variante:
    replicas = []
    for _ in range(s.replicas_variantes):
        replica = []
        for cambios in sortear(s, s.por_replica, rng, inciertas, correlacionadas):
            q = con_cambios(p, inciertas, cambios)
            f = flujos(q, calcular_tir=False)
            replica.append((f.indicadores.van, precio_maximo_por_tramos(q, f)))
        replicas.append(replica)
    todas = [x for replica in replicas for x in replica]
    precio_maximo = resumir([pm for _, pm in todas])
    return Variante(
        inciertas=inciertas,
        correlacionadas=correlacionadas,
        n=len(todas),
        prob_van_negativo=media([float(v < 0) for v, _ in todas]),
        error_prob_van_negativo=error_estandar([media([float(v < 0) for v, _ in r]) for r in replicas]),
        van=resumir([v for v, _ in todas]),
        precio_maximo=precio_maximo,
        confianza=tuple((c, precio_maximo.cuantil(1 - c)) for c in s.confianzas),
    )


def simular(p: Parametros, s: SupuestosRiesgo, escenarios: Sequence[Escenario] = ()) -> Riesgo:
    """La simulación completa: réplicas con correlaciones, las dos variantes y los resúmenes."""
    rng = random.Random(s.semilla)
    replicas = [
        [correr(p, s.inciertas, cambios) for cambios in sortear(s, s.por_replica, rng)] for _ in range(s.replicas)
    ]
    corridas = tuple(c for replica in replicas for c in replica)
    van = resumir([c.van for c in corridas])
    base = flujos(p, calcular_tir=False)
    limite = van.cuantil(COLA)
    precio_maximo = resumir([c.precio_maximo for c in corridas])
    con_deuda = [c.cobertura_minima for c in corridas if c.cobertura_minima is not None]
    return Riesgo(
        supuestos=s,
        precio_pedido=p.precio_terreno,
        van_base=base.indicadores.van,
        corridas=corridas,
        van=van,
        precio_maximo=precio_maximo,
        exposicion=resumir([c.exposicion for c in corridas]),
        prob_van_negativo=media([float(c.van < 0) for c in corridas]),
        error_prob_van_negativo=error_estandar([media([float(c.van < 0) for c in r]) for r in replicas]),
        prob_perdida=media([float(c.utilidad_neta < 0) for c in corridas]),
        error_prob_perdida=error_estandar([media([float(c.utilidad_neta < 0) for c in r]) for r in replicas]),
        error_van_medio=error_estandar([media([c.van for c in r]) for r in replicas]),
        valor_en_riesgo=limite,
        cola=media([v for v in van.ordenados if v <= limite]),
        prob_cobertura_baja=sum(c < 1 for c in con_deuda) / len(corridas),
        confianza=tuple((c, precio_maximo.cuantil(1 - c)) for c in s.confianzas),
        histograma=_histograma(van.ordenados, s.ancho_histograma),
        abanico=_abanico(corridas, caja_acumulada(base.flujo_capital)),
        escenarios=_escenarios(p, s, escenarios, corridas, van),
        independiente=_variante(p, s, rng, s.inciertas, correlacionadas=False),
        asimetrica=_variante(p, s, rng, s.inciertas_asimetricas, correlacionadas=True),
    )
