"""Dos casos chicos resueltos a mano, para comprobar el modelo contra cuentas que se pueden seguir.

**Caso A, una sola venta.** Terreno de USD 1.000 en el mes 0, nada de costos y una unidad que se
vende contra entrega en el mes 3 por USD 1.331. El flujo es [−1.000, 0, 0, +1.331]: como
1,1³ = 1,331, la TIR mensual es exactamente 10 % (anual 1,1¹² − 1 = 213,84 %) y el VAN a 10 %
mensual es 0.

**Caso B, todos los componentes.** Dos unidades de 50 m² a USD 20 por m² (USD 1.000 cada una),
100 m² de obra a USD 8 (USD 800 en dos meses: la curva en S da 50 % y 50 %), imprevistos de 5 % y
supervisión de 3,5 % de la obra, gastos de compra de 4 % del lote (USD 300), proyecto 5 % de la obra en
el mes 1, preventa desde el mes 2 a una unidad por mes con 10 % de descuento (USD 900),
20 % de anticipo, 30 % en cuotas por avance y el resto en la escritura (mes 4), comisión 5 %,
marketing USD 10 al mes, gastos USD 5 al mes, IT 3 %, IUE 25 %, crédito del 50 % de la obra al
12 % anual (1 % al mes) con intereses capitalizados, y tasa exigida de 1 % al mes. Cada flujo
está calculado a mano en :data:`FLUJOS_B` (la cuenta de cada mes, en el comentario).
"""

from __future__ import annotations

from inmobiliario.config import Parametros

CASO_A = Parametros(
    precio_terreno=1_000.0,
    unidades=1,
    m2_vendibles=1.0,
    m2_construidos=1.0,
    precio_m2=1_331.0,
    costo_obra_m2=0.0,
    proyecto_pct=0.0,
    imprevistos_pct=0.0,
    supervision_pct=0.0,
    gastos_compra_pct=0.0,
    meses_proyecto=1,
    meses_obra=1,
    mes_inicio_preventa=3,  # = la entrega: se vende contra entrega
    absorcion=1.0,
    descuento_preventa=0.0,
    comision=0.0,
    marketing_mes=0.0,
    gastos_generales_mes=0.0,
    it=0.0,
    iue=0.0,
    credito_pct=0.0,
    tasa_exigida=1.1**12 - 1,  # 10 % mensual
)
FLUJO_A = [-1_000.0, 0.0, 0.0, 1_331.0]
TIR_MENSUAL_A = 0.10

CASO_B = Parametros(
    precio_terreno=300.0,
    unidades=2,
    m2_vendibles=100.0,
    m2_construidos=100.0,
    precio_m2=20.0,
    costo_obra_m2=8.0,
    proyecto_pct=0.05,
    imprevistos_pct=0.05,
    supervision_pct=0.035,
    gastos_compra_pct=0.04,
    meses_proyecto=1,
    meses_obra=2,
    mes_inicio_preventa=2,
    absorcion=1.0,
    descuento_preventa=0.10,
    anticipo=0.20,
    cuotas_avance=0.30,
    comision=0.05,
    marketing_mes=10.0,
    gastos_generales_mes=5.0,
    it=0.03,
    iue=0.25,
    credito_pct=0.50,
    tasa_credito=0.12,
    capitalizar_intereses=True,
    repago_escrituras=1.0,
    meses_repago=12,
    tasa_exigida=1.01**12 - 1,  # 1 % mensual
)
# Cada componente, mes por mes (0 a 4), hecho a mano:
FLUJOS_B: dict[str, list[float]] = {
    "terreno": [-300.0, 0.0, 0.0, 0.0, 0.0],
    "gastos_compra": [-12.0, 0.0, 0.0, 0.0, 0.0],  # 4 % × 300
    "proyecto": [0.0, -40.0, 0.0, 0.0, 0.0],  # 5 % × 800, todo en el mes 1
    "construccion": [0.0, 0.0, -400.0, -400.0, 0.0],  # curva en S: 3(½)² − 2(½)³ = ½ en cada mes
    "imprevistos": [0.0, 0.0, -20.0, -20.0, 0.0],  # 5 % × 400
    "supervision": [0.0, 0.0, -14.0, -14.0, 0.0],  # 3,5 % × 400
    "anticipos": [0.0, 0.0, 180.0, 180.0, 0.0],  # 20 % × 900
    "cuotas": [0.0, 0.0, 0.0, 270.0, 0.0],  # la del mes 2: 30 % × 900 × ½ / ½; la del 3 va a la escritura
    "escrituras": [0.0, 0.0, 0.0, 0.0, 1_170.0],  # 50 % × 900 × 2 + 270
    "comisiones": [0.0, 0.0, -45.0, -45.0, 0.0],  # 5 % × 900
    "marketing": [0.0, 0.0, -10.0, -10.0, 0.0],
    "gastos_generales": [0.0, -5.0, -5.0, -5.0, -5.0],
    "it": [0.0, 0.0, -5.4, -13.5, -35.1],  # 3 % de 180, 450 y 1.170
    "iue_sin_deuda": [0.0, 0.0, 0.0, 0.0, -99.0],  # 25 % × 396 (suma del flujo operativo)
    "flujo_proyecto": [-312.0, -45.0, -319.4, -57.5, 1_030.9],
    # Crédito: tope 400. Mes 2: desembolsa 200. Mes 3: interés 2 (se capitaliza, saldo 202) y
    # desembolsa 198 (hasta el tope). Mes 4: interés 4 (ya no entra en el tope: se paga) y se
    # repaga el saldo de 400 con la escritura.
    "desembolsos": [0.0, 0.0, 200.0, 198.0, 0.0],
    "intereses": [0.0, 0.0, 0.0, 2.0, 4.0],
    "intereses_capitalizados": [0.0, 0.0, 0.0, 2.0, 0.0],
    "intereses_pagados": [0.0, 0.0, 0.0, 0.0, -4.0],
    "repagos": [0.0, 0.0, 0.0, 0.0, -400.0],
    "saldo_deuda": [0.0, 0.0, 200.0, 400.0, 0.0],
    "iue": [0.0, 0.0, 0.0, 0.0, -97.5],  # 25 % × (396 − 6 de intereses)
    "flujo_capital": [-312.0, -45.0, -119.4, 140.5, 628.4],
    "saldo_por_cobrar": [0.0, 0.0, 720.0, 1_170.0, 0.0],
}
TASA_MENSUAL_B = 0.01
# VAN del capital a 1 % mensual, escrito término a término.
VAN_B = -312.0 - 45.0 / 1.01 - 119.4 / 1.01**2 + 140.5 / 1.01**3 + 628.4 / 1.01**4
EXPOSICION_B = (476.4, 2)  # acumulado: −312, −357, −476,4, −335,9, +292,5
COBERTURA_MINIMA_B = (1_170.0 / 400.0, 3)  # mes 2: 720 / 200 = 3,6; mes 3: 1.170 / 400 = 2,925
# Precio máximo: cada dólar de terreno trae 4 centavos de gastos y baja el VAN 1,04 × (1 − 25 % × 1,01⁻⁴).
PRECIO_MAXIMO_B = 300.0 + VAN_B / (1.04 * (1 - 0.25 * 1.01**-4))
