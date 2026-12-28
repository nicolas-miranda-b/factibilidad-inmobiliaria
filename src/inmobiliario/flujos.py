"""El modelo en una función: parámetros → flujos mensuales por componente → indicadores.

Este módulo es lo que la página porta a TypeScript: solo listas, bucles y aritmética, sin numpy
ni otras dependencias, y cada paso numerado igual que en ``docs/metodo.md``. Convenciones:

* montos en USD; los flujos de caja llevan signo (+ entra, − sale); los saldos no;
* el mes 0 es la compra del lote; las listas tienen un valor por mes, del 0 al cierre;
* las tasas son anuales: la exigida se lleva a mensual compuesta, ``(1 + r) ** (1 / 12) − 1``,
  y la del crédito es nominal, ``r / 12``, como la cobra un banco.

:func:`flujos` arma el caso; :func:`precio_maximo_terreno` busca el precio del terreno que deja
el VAN del capital en cero a la tasa exigida (cerrado si es lineal, por bisección si no).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from inmobiliario.config import Parametros

EPS = 1e-9  # unidades y avances menores que esto cuentan como cero
# Búsqueda de la TIR: tasa mensual entre −5 % y +100 % (≈ −46 % anual y sin tope práctico), 100 bisecciones.
TIR_MENSUAL_MIN, TIR_MENSUAL_MAX, ITERACIONES = -0.05, 1.0, 100
TOLERANCIA_VAN = 0.01  # USD: el precio máximo cerrado se acepta si deja el VAN a menos de esto de 0


@dataclass(frozen=True)
class Indicadores:
    """Indicadores del caso. VAN en USD de hoy (mes 0); TIR anuales; ``None`` si no existe."""

    van: float  # del capital propio (con el crédito), a la tasa exigida: el criterio de decisión
    van_proyecto: float  # del proyecto sin deuda, a la misma tasa
    tir_proyecto: float | None
    tir_capital: float | None
    ingresos: float  # suma de los contratos firmados (= lo cobrado)
    # Terreno y gastos de compra, proyecto, obra, imprevistos, supervisión, comisiones, marketing, gastos, IT e
    # intereses.
    costo_total: float
    utilidad: float  # ingresos − costo total, antes del IUE
    utilidad_sobre_costo: float
    iue: float  # lo que se paga de IUE (con el crédito: los intereses se descuentan)
    utilidad_neta: float  # utilidad − IUE
    exposicion_capital: float  # el mayor saldo acumulado negativo del capital propio, en positivo
    mes_exposicion_capital: int
    exposicion_proyecto: float  # lo mismo sin deuda
    mes_exposicion_proyecto: int
    tope_credito: float
    deuda_maxima: float
    intereses: float
    cobertura_minima: float | None  # saldo por cobrar de ventas firmadas / saldo de la deuda
    mes_cobertura_minima: int | None
    unidades_preventa: float  # vendidas antes de la entrega
    mes_entrega: int
    mes_ultima_venta: int
    mes_cierre: int


@dataclass(frozen=True)
class FlujosMensuales:
    """Los flujos del caso, un valor por mes (``meses[t] == t``), y sus indicadores."""

    meses: list[int]
    # Estados (sin signo)
    avance: list[float]  # avance de obra acumulado al final del mes, de 0 a 1
    unidades_vendidas: list[float]
    contratos: list[float]  # valor de lo firmado en el mes
    # Flujos del proyecto (+ entra, − sale)
    terreno: list[float]
    gastos_compra: list[float]  # escritura, impuestos y trámites de la compra del lote
    proyecto: list[float]
    construccion: list[float]
    imprevistos: list[float]
    supervision: list[float]
    anticipos: list[float]
    cuotas: list[float]
    escrituras: list[float]
    comisiones: list[float]
    marketing: list[float]
    gastos_generales: list[float]
    it: list[float]
    iue_sin_deuda: list[float]
    flujo_proyecto: list[float]
    # Crédito constructor
    desembolsos: list[float]  # +
    intereses: list[float]  # devengados en el mes (sin signo)
    intereses_capitalizados: list[float]  # sin signo: se suman al saldo
    intereses_pagados: list[float]  # −
    repagos: list[float]  # −
    saldo_deuda: list[float]  # al final del mes
    iue: list[float]  # − (con los intereses descontados)
    flujo_capital: list[float]
    saldo_por_cobrar: list[float]  # lo firmado que falta cobrar, al final del mes
    cobertura: list[float | None]  # saldo por cobrar / saldo de la deuda (None sin deuda)
    indicadores: Indicadores


def curva_s(x: float) -> float:
    """Avance acumulado de obra con una fracción ``x`` del plazo: 3x² − 2x³, de 0 a 1."""
    x = min(1.0, max(0.0, x))
    return 3 * x * x - 2 * x * x * x


def tasa_mensual(tasa_anual: float) -> float:
    """Tasa anual efectiva → mensual compuesta."""
    return float((1 + tasa_anual) ** (1 / 12) - 1)


def van(flujo: list[float], tasa_mes: float) -> float:
    """Valor actual en el mes 0 de un flujo mensual: Σ flujo[t] / (1 + tasa)^t."""
    return sum(f / (1 + tasa_mes) ** t for t, f in enumerate(flujo))


def tir(flujo: list[float]) -> float | None:
    """TIR anual: la tasa mensual que anula el VAN, por bisección, llevada a anual.

    Devuelve ``None`` si el VAN no cambia de signo entre las tasas extremas (no hay TIR en ese
    rango). Con más de un cambio de signo en el flujo puede haber más de una TIR: la bisección
    devuelve una de las que están en el rango.
    """
    bajo, alto = TIR_MENSUAL_MIN, TIR_MENSUAL_MAX
    van_bajo = van(flujo, bajo)
    if van_bajo * van(flujo, alto) > 0:
        return None
    for _ in range(ITERACIONES):
        medio = (bajo + alto) / 2
        van_medio = van(flujo, medio)
        if (van_medio > 0) == (van_bajo > 0):
            bajo, van_bajo = medio, van_medio
        else:
            alto = medio
    return float((1 + (bajo + alto) / 2) ** 12 - 1)


def flujos(p: Parametros, calcular_tir: bool = True) -> FlujosMensuales:
    """Parámetros → flujos mensuales por componente → indicadores. Pasos de ``docs/metodo.md`` §2.

    Con ``calcular_tir=False`` las dos TIR quedan en ``None`` y todo lo demás sale igual: es para
    las simulaciones y las búsquedas, que evalúan miles de casos y solo miran el VAN (cada TIR son
    200 VAN por bisección: nueve décimas del tiempo de un caso).
    """
    # 1. Calendario.
    fin_obra = p.meses_proyecto + p.meses_obra
    entrega = fin_obra + 1  # escrituras de la preventa
    meses_venta = math.ceil(p.unidades / p.absorcion - EPS)
    ultima_venta = p.mes_inicio_preventa + meses_venta - 1
    cierre = max(entrega, ultima_venta)
    n = cierre + 1
    meses = list(range(n))
    cero = [0.0] * n

    # 2. Terreno y sus gastos de compra (mes 0), proyecto y permisos (parejo en los meses 1 a meses_proyecto).
    costo_obra = p.m2_construidos * p.costo_obra_m2
    terreno = [-p.precio_terreno if t == 0 else 0.0 for t in meses]
    gastos_compra = [p.gastos_compra_pct * terreno[t] for t in meses]
    proyecto = [-p.proyecto_pct * costo_obra / p.meses_proyecto if 1 <= t <= p.meses_proyecto else 0.0 for t in meses]

    # 3. Obra según la curva en S: lo que avanza cada mes por el costo total. Los imprevistos y la supervisión
    #    van con el avance, sobre el costo de obra.
    avance = [curva_s((t - p.meses_proyecto) / p.meses_obra) for t in meses]
    construccion = [-costo_obra * (avance[t] - (avance[t - 1] if t > 0 else 0.0)) for t in meses]
    imprevistos = [p.imprevistos_pct * construccion[t] for t in meses]
    supervision = [p.supervision_pct * construccion[t] for t in meses]

    # 4. Ventas: `absorcion` unidades por mes desde la preventa; el último mes, lo que queda.
    vendidas = list(cero)
    for t in range(p.mes_inicio_preventa, ultima_venta + 1):
        vendidas[t] = p.absorcion if t < ultima_venta else p.unidades - (meses_venta - 1) * p.absorcion

    # 5. Cobros. Cada unidad es la unidad promedio de la mezcla. Lo firmado antes de la entrega
    #    lleva el descuento de preventa y se cobra: anticipo al firmar, cuotas según el avance de
    #    obra que falta y el saldo en la escritura (la entrega). Lo firmado desde la entrega se
    #    cobra entero, contra entrega, en el mes de la firma.
    precio_unidad = p.precio_m2 * p.m2_vendibles / p.unidades
    contratos, anticipos, cuotas, escrituras = list(cero), list(cero), list(cero), list(cero)
    for s in meses:
        if vendidas[s] <= 0:
            continue
        if s < entrega:
            valor = vendidas[s] * precio_unidad * (1 - p.descuento_preventa)
            anticipos[s] += valor * p.anticipo
            falta = 1 - avance[s]
            if falta > EPS:
                for t in range(s + 1, fin_obra + 1):
                    cuotas[t] += valor * p.cuotas_avance * (avance[t] - avance[t - 1]) / falta
            else:  # firmado con la obra terminada: las cuotas van con la escritura
                escrituras[entrega] += valor * p.cuotas_avance
            escrituras[entrega] += valor * (1 - p.anticipo - p.cuotas_avance)
        else:
            valor = vendidas[s] * precio_unidad
            escrituras[s] += valor
        contratos[s] = valor
    cobros = [anticipos[t] + cuotas[t] + escrituras[t] for t in meses]

    # 6. Comisiones (al firmar), marketing (mientras se vende), gastos generales (mes 1 al cierre)
    #    e IT (sobre lo cobrado).
    comisiones = [-p.comision * contratos[t] for t in meses]
    marketing = [-p.marketing_mes if p.mes_inicio_preventa <= t <= ultima_venta else 0.0 for t in meses]
    gastos = [-p.gastos_generales_mes if 1 <= t <= cierre else 0.0 for t in meses]
    it = [-p.it * cobros[t] for t in meses]
    operativo = [
        terreno[t]
        + gastos_compra[t]
        + proyecto[t]
        + construccion[t]
        + imprevistos[t]
        + supervision[t]
        + cobros[t]
        + comisiones[t]
        + marketing[t]
        + gastos[t]
        + it[t]
        for t in meses
    ]

    # 7. IUE sin deuda, al cierre, sobre la utilidad (si es positiva). Flujo del proyecto.
    iue_sin_deuda = list(cero)
    iue_sin_deuda[cierre] = -p.iue * max(0.0, sum(operativo))
    flujo_proyecto = [operativo[t] + iue_sin_deuda[t] for t in meses]

    # 8. Crédito constructor. Cada mes, en orden: interés sobre el saldo del mes anterior
    #    (capitalizado mientras entre en el tope; el resto se paga), desembolso de la parte
    #    financiada del avance (hasta el tope) y repago con las escrituras; en el vencimiento o
    #    en el cierre, lo que quede. El saldo nunca pasa el tope. El tope y los desembolsos son sobre el
    #    costo de obra: los imprevistos, la supervisión y los gastos de compra los pone el capital.
    tope = p.credito_pct * costo_obra
    vencimiento = min(entrega + p.meses_repago, cierre)
    desembolsos, intereses, capitalizados = list(cero), list(cero), list(cero)
    pagados, repagos, saldo_deuda = list(cero), list(cero), list(cero)
    saldo = 0.0
    for t in meses:
        intereses[t] = saldo * p.tasa_credito / 12
        capitalizados[t] = min(intereses[t], max(0.0, tope - saldo)) if p.capitalizar_intereses else 0.0
        pagados[t] = -(intereses[t] - capitalizados[t])
        saldo += capitalizados[t]
        desembolsos[t] = min(p.credito_pct * -construccion[t], max(0.0, tope - saldo))
        saldo += desembolsos[t]
        repago = saldo if t >= vencimiento else min(saldo, p.repago_escrituras * escrituras[t])
        repagos[t] = -repago
        saldo -= repago
        saldo_deuda[t] = saldo

    # 9. IUE con el crédito (los intereses se descuentan) y flujo del capital propio.
    iue = list(cero)
    iue[cierre] = -p.iue * max(0.0, sum(operativo) - sum(intereses))
    flujo_capital = [operativo[t] + desembolsos[t] + pagados[t] + repagos[t] + iue[t] for t in meses]

    # 10. Cobertura de la deuda con ventas firmadas: lo firmado que falta cobrar / saldo de la deuda.
    saldo_por_cobrar = list(cero)
    cobertura: list[float | None] = [None] * n
    por_cobrar = 0.0
    for t in meses:
        por_cobrar += contratos[t] - cobros[t]
        saldo_por_cobrar[t] = max(0.0, por_cobrar)
        cobertura[t] = saldo_por_cobrar[t] / saldo_deuda[t] if saldo_deuda[t] > EPS else None

    # 11. Indicadores.
    r = tasa_mensual(p.tasa_exigida)
    ingresos = sum(contratos)
    costo_total = ingresos - sum(operativo) + sum(intereses)
    utilidad = ingresos - costo_total
    con_deuda = [(c, t) for t, c in enumerate(cobertura) if c is not None]
    cobertura_minima = min(con_deuda) if con_deuda else None
    exp_capital, mes_capital = _exposicion(flujo_capital)
    exp_proyecto, mes_proyecto = _exposicion(flujo_proyecto)
    indicadores = Indicadores(
        van=van(flujo_capital, r),
        van_proyecto=van(flujo_proyecto, r),
        tir_proyecto=tir(flujo_proyecto) if calcular_tir else None,
        tir_capital=tir(flujo_capital) if calcular_tir else None,
        ingresos=ingresos,
        costo_total=costo_total,
        utilidad=utilidad,
        utilidad_sobre_costo=utilidad / costo_total,
        iue=-iue[cierre],
        utilidad_neta=utilidad + iue[cierre],
        exposicion_capital=exp_capital,
        mes_exposicion_capital=mes_capital,
        exposicion_proyecto=exp_proyecto,
        mes_exposicion_proyecto=mes_proyecto,
        tope_credito=tope,
        deuda_maxima=max(saldo_deuda),
        intereses=sum(intereses),
        cobertura_minima=cobertura_minima[0] if cobertura_minima else None,
        mes_cobertura_minima=cobertura_minima[1] if cobertura_minima else None,
        unidades_preventa=sum(vendidas[t] for t in meses if t < entrega),
        mes_entrega=entrega,
        mes_ultima_venta=ultima_venta,
        mes_cierre=cierre,
    )
    return FlujosMensuales(
        meses=meses,
        avance=avance,
        unidades_vendidas=vendidas,
        contratos=contratos,
        terreno=terreno,
        gastos_compra=gastos_compra,
        proyecto=proyecto,
        construccion=construccion,
        imprevistos=imprevistos,
        supervision=supervision,
        anticipos=anticipos,
        cuotas=cuotas,
        escrituras=escrituras,
        comisiones=comisiones,
        marketing=marketing,
        gastos_generales=gastos,
        it=it,
        iue_sin_deuda=iue_sin_deuda,
        flujo_proyecto=flujo_proyecto,
        desembolsos=desembolsos,
        intereses=intereses,
        intereses_capitalizados=capitalizados,
        intereses_pagados=pagados,
        repagos=repagos,
        saldo_deuda=saldo_deuda,
        iue=iue,
        flujo_capital=flujo_capital,
        saldo_por_cobrar=saldo_por_cobrar,
        cobertura=cobertura,
        indicadores=indicadores,
    )


def _exposicion(flujo: list[float]) -> tuple[float, int]:
    """El peor saldo acumulado (en positivo) y el mes en que se da."""
    acumulado, peor, mes = 0.0, 0.0, 0
    for t, f in enumerate(flujo):
        acumulado += f
        if acumulado < peor:
            peor, mes = acumulado, t
    return -peor, mes


@dataclass(frozen=True)
class PrecioMaximo:
    """El precio del terreno con el que el VAN del capital da 0 a la tasa exigida."""

    precio: float  # USD; negativo si ni regalado alcanza la tasa exigida
    metodo: str  # "cerrado" o "biseccion"
    van: float  # el VAN con ese precio (≈ 0)


def precio_maximo_terreno(p: Parametros, base: FlujosMensuales | None = None) -> PrecioMaximo:
    """Precio del terreno que deja el VAN del capital en cero a la tasa exigida.

    ``base`` son los flujos de ``p`` si ya están calculados (ahorra una evaluación en las
    simulaciones); si no, se calculan acá.

    Es lo que recibe el vendedor: los gastos de compra (``g`` por dólar de precio) van aparte y los paga el
    comprador. El terreno y sus gastos se pagan en el mes 0, así que cada dólar de precio baja el VAN
    ``1 + g``, menos lo que eso ahorra de IUE al cierre si la utilidad es positiva:
    ∂VAN/∂precio = −(1 + g)(1 − IUE · d), con d = (1 + r)^−cierre. El crédito no depende del terreno (el
    banco financia la obra), así que no cambia la pendiente. Con esa recta el precio es cerrado:
    precio* = precio + VAN / ((1 + g)(1 − IUE · d)). Si en el camino la utilidad cambia de signo, el IUE
    deja de bajar con el precio y la recta cambia de pendiente: entonces se usa bisección.
    """
    ind = (base or flujos(p, calcular_tir=False)).indicadores
    d = (1 + tasa_mensual(p.tasa_exigida)) ** -ind.mes_cierre
    pendiente = (1 + p.gastos_compra_pct) * (1 - (p.iue * d if ind.utilidad > 0 else 0.0))
    candidato = p.precio_terreno + ind.van / pendiente
    van_candidato = _van_con_terreno(p, candidato)
    if abs(van_candidato) <= TOLERANCIA_VAN:
        return PrecioMaximo(candidato, "cerrado", van_candidato)
    # Bisección: el VAN baja siempre con el precio (la pendiente es negativa en los dos tramos).
    bajo, alto = min(p.precio_terreno, candidato), max(p.precio_terreno, candidato)
    paso = max(1.0, abs(ind.van))
    while _van_con_terreno(p, bajo) < 0:
        bajo -= paso
        paso *= 2
    while _van_con_terreno(p, alto) > 0:
        alto += paso
        paso *= 2
    for _ in range(ITERACIONES):
        medio = (bajo + alto) / 2
        if _van_con_terreno(p, medio) > 0:
            bajo = medio
        else:
            alto = medio
    precio = (bajo + alto) / 2
    return PrecioMaximo(precio, "biseccion", _van_con_terreno(p, precio))


def _van_con_terreno(p: Parametros, precio: float) -> float:
    return flujos(replace(p, precio_terreno=precio), calcular_tir=False).indicadores.van
