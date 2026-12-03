# Reporte: cuánto pagar por un terreno

> Caso simulado: el proyecto, los precios, los costos, el crédito y los impuestos son supuestos a confirmar con el mercado; no son datos de ningún cliente ni de ninguna empresa.

Generado por `python -m inmobiliario report`. Se regenera igual con `make reproducir`.

## En una tabla

| | |
|---|---:|
| **Veredicto: al precio pedido conviene en el caso base, no con 80 % de confianza** (probabilidad de llegar a la tasa exigida pagando cada precio, 10.000 simulaciones) | equilibrio USD 820.667: 46 % · pedido USD 650.000: 62 % (31 % con rangos asimétricos) · **USD 418.337: 80 %** |
| **Precio máximo del lote en el caso base** (VAN del capital = 0 a 20 %) | **USD 820.667** |
| Al precio pedido (USD 650.000): VAN y TIR del capital en el caso base | USD 145.598 · 26,8 % |
| Lo que más pesa en el VAN (índices de Sobol) | precio de venta 52 %, costo de obra 26 % |
| Quiebres más cercanos (una variable a la vez) | precio de venta −4,9 % · costo de obra +7,2 % |
| La regla del 15 % de las ventas | paga USD 100.858 de más |

## Recomendación

Montos en **USD**, flujos **mensuales** desde la compra del lote (mes 0), tasas anuales. **Todas las cifras son supuestos** (proyecto, precios, costos, crédito e impuestos), a confirmar con el mercado: no son datos de ningún cliente ni de ninguna empresa.

**Cuánto pagar, en tres escalones.** Cada probabilidad es la fracción de las 10.000 simulaciones ([Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) en que el capital llega a la tasa exigida de 20 % pagando ese precio por el lote.

1. **USD 820 mil es el precio de equilibrio del caso base, no un precio para ofertar** (USD 820.667 con estos supuestos; USD 513 por m² de lote; 13,4 % de las ventas). Si todo sale como en el caso base, con ese precio el capital propio rinde exactamente la tasa exigida de 20 % anual (el VAN del capital da 0); pagándolo, llega a la tasa exigida en 46 % de las simulaciones.
2. **Al precio que pide el vendedor, USD 650.000, conviene en el caso base** (VAN del capital USD 145.598), y el capital llega a la tasa exigida en 62 % de las simulaciones; con rangos asimétricos (más para perder que para ganar), en 31 %: con esa forma lo más probable es no llegar (el precio con 50 % de confianza baja a USD 513.289, debajo del pedido).
3. **Quien exija 80 % de confianza no debería pagar más de unos USD 420 mil** (USD 418.337 con estos supuestos; con rangos asimétricos, USD 260 mil).

**Qué hacer.** Negociar a la baja: al precio pedido la confianza es 62 % y llega a 80 % recién en USD 420 mil. O, antes de firmar, cerrar el precio de venta (con la lista de edificios comparables o una preventa de prueba) y el costo de obra (con un contrato a precio cerrado con la constructora), que explican 52 % y 26 % de la varianza del VAN (índices de Sobol). La regla del mercado (el terreno vale el 15 % de las ventas) diría USD 921.525: USD 100.858 más que el equilibrio del modelo (ver [Línea base](#línea-base-la-incidencia-del-terreno)).

**El caso base.** Al precio pedido, el VAN del capital a 20 % es USD 145.598; la TIR del capital propio, 26,8 %, y la del proyecto sin deuda, 20,5 %; la utilidad sobre costo, 21,5 %. La holgura hasta el equilibrio es de USD 170.667 (26,3 % sobre el pedido). Sin el crédito constructor el equilibrio sería USD 669.640, apenas por encima del pedido. Esa diferencia supone que al capital se le exige el mismo 20 % con deuda que sin ella. Con deuda corre más riesgo: si se le exigiera 26,0 %, el crédito ya no sumaría nada, y al precio pedido seguiría conviniendo (la TIR del capital es 26,8 %). El equilibrio es una cifra tan firme como sus supuestos: con uno solo de los 4 escenarios adversos, queda entre USD 460 mil (costo de obra +15 %) y USD 790 mil (tasa del crédito +3 pp).

**Qué lo haría rechazar.** Moviendo una variable a la vez, el VAN cruza cero si el precio de venta baja 4,9 % (a USD 1.336 por m², el precio de equilibrio, en vez de USD 1.405) o si la obra cuesta 7,2 % más (USD 515 por m² en vez de USD 480). Son los quiebres más cercanos (tabla completa en [Sensibilidad](#sensibilidad)). 3 de los 4 escenarios adversos, solos, lo hacen rechazar (todos menos el de tasa del crédito +3 pp); con los cuatro juntos el precio máximo es −USD 145.523 (ni regalado alcanza la tasa exigida).

**Cuánto creerle.** Las probabilidades de los escalones salen de mover a la vez las cinco variables de mercado (10.000 simulaciones, [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) con rangos que también son supuestos. Al precio pedido el capital pierde plata en 2 % de los casos: el riesgo principal no es perder, es rendir menos que el 20 %. Las correlaciones casi no cambian la probabilidad al precio pedido (62 % con ellas, 61 % sin ellas); la forma de los rangos pesa más (31 % con los asimétricos). Saber cuál se parece al mercado vale más que afinar la simulación; los quiebres de «Qué lo haría rechazar», en cambio, no dependen de ningún rango.

|  | Al precio pedido (USD 650.000) | Al precio máximo (USD 820.667) |
|---|---:|---:|
| **VAN del capital a 20 %** | **USD 145.598** | **USD 0** |
| TIR del capital propio (con el crédito) | 26,8 % | 20,0 % |
| TIR del proyecto (sin deuda) | 20,5 % | 16,3 % |
| VAN del proyecto (sin deuda) | USD 16.755 | −USD 128.843 |
| Utilidad sobre costo (antes del IUE) | 21,5 % | 17,5 % |
| Utilidad después del IUE | USD 814.675 | USD 686.674 |
| Exposición máxima del capital propio | USD 1.190.598 (mes 21) | USD 1.361.265 (mes 21) |
| Exposición máxima sin crédito | USD 2.517.424 (mes 25) | USD 2.688.091 (mes 25) |
| Deuda máxima | USD 1.635.360 (llega al tope) | USD 1.635.360 (llega al tope) |
| Cobertura mínima con ventas firmadas | 1,47 (mes 26) | 1,47 (mes 26) |

## Supuestos

| Supuesto | Valor | Unidad | Qué es |
|---|---:|---|---|
| Precio que pide el vendedor del lote, al contado en el mes 0 (`precio_terreno`) | USD 650.000 | USD | supuesto a confirmar con el mercado |
| Superficie del lote (`superficie_lote_m2`) | 1.600 m² | m² | supuesto a confirmar con el mercado |
| Departamentos (`unidades`) | 60 | unidades | sale de la mezcla de tipologías |
| Superficie vendible (`m2_vendibles`) | 4.770 m² | m² | sale de la mezcla de tipologías |
| Superficie construida (vendible / 0,70) (`m2_construidos`) | 6.814 m² | m² | supuesto a confirmar con el mercado |
| Precio de lista promedio (`precio_m2`) | USD 1.405 | USD por m² vendible | supuesto a confirmar con el mercado |
| Costo de obra (gruesa, fina e instalaciones) (`costo_obra_m2`) | USD 480 | USD por m² construido | supuesto a confirmar con el mercado |
| Proyecto, estudios y permisos (`proyecto_pct`) | 6 % | fracción del costo de obra | supuesto a confirmar con el mercado |
| Meses de proyecto y permisos (del mes 1) (`meses_proyecto`) | 6 | meses | supuesto a confirmar con el mercado |
| Plazo de obra (curva en S) (`meses_obra`) | 24 | meses | supuesto a confirmar con el mercado |
| Mes en que empieza la preventa (`mes_inicio_preventa`) | 6 | mes | supuesto a confirmar con el mercado |
| Absorción (ritmo de ventas) (`absorcion`) | 2,0 | unidades por mes | supuesto a confirmar con el mercado |
| Descuento de preventa sobre la lista (`descuento_preventa`) | 10 % | fracción | supuesto a confirmar con el mercado |
| Anticipo de la preventa, al firmar (`anticipo`) | 20 % | fracción del precio | supuesto a confirmar con el mercado |
| Cuotas de la preventa según el avance de obra (`cuotas_avance`) | 30 % | fracción del precio | supuesto a confirmar con el mercado |
| Comisión de venta, al firmar (`comision`) | 3 % | fracción del precio | supuesto a confirmar con el mercado |
| Marketing, mientras quedan unidades por vender (`marketing_mes`) | USD 5.000 | USD al mes | supuesto a confirmar con el mercado |
| Gastos generales (gerencia y oficina), del mes 1 al cierre (`gastos_generales_mes`) | USD 7.000 | USD al mes | supuesto a confirmar con el mercado |
| IT, sobre lo cobrado (`it`) | 3 % | fracción | simplificación: el tratamiento real lo define el contador |
| IUE, sobre la utilidad, al cierre (`iue`) | 25 % | fracción | simplificación: el tratamiento real lo define el contador |
| Crédito constructor: tope y parte financiada de cada avance (`credito_pct`) | 50 % | fracción del costo de obra | supuesto a confirmar con el mercado |
| Tasa del crédito (nominal; 1/12 por mes) (`tasa_credito`) | 10 % | anual | supuesto a confirmar con el mercado |
| Intereses capitalizados (1) o pagados cada mes (0) (`capitalizar_intereses`) | sí | sí o no | supuesto a confirmar con el mercado |
| Parte de cada cobro de escritura que repaga el crédito (`repago_escrituras`) | 100 % | fracción | supuesto a confirmar con el mercado |
| Meses después de la entrega para pagar el saldo del crédito (`meses_repago`) | 12 | meses | supuesto a confirmar con el mercado |
| Tasa exigida al capital propio (efectiva) (`tasa_exigida`) | 20 % | anual | decisión del desarrollador (supuesto) |

**La mezcla de tipologías** (60 departamentos, 4.770 m² vendibles, 6.814 m² construidos con una eficiencia de 70 %):

| Tipología | Unidades | m² por unidad | Precio de lista por m² | Precio de lista por unidad |
|---|---:|---:|---:|---:|
| 1 dormitorio | 18 | 55 | USD 1.480 | USD 81.400 |
| 2 dormitorios | 30 | 80 | USD 1.400 | USD 112.000 |
| 3 dormitorios | 12 | 115 | USD 1.360 | USD 156.400 |

Precio de lista promedio: USD 1.405 por m² vendible; cada venta del modelo es una unidad promedio de la mezcla (USD 111.700 de lista). Calendario que sale de los supuestos: proyecto y permisos en los meses 1 a 6, obra del 7 al 30, preventa desde el 6 (50 unidades antes de la entrega), entrega en el 31, última venta en el 35 y cierre en el 35.

## Línea base: la incidencia del terreno

La regla: **el terreno vale el 15 % de las ventas**. Con ventas por USD 6.143.500, paga **USD 921.525**; el modelo, **USD 820.667**. La regla paga USD 100.858 de más (12,3 % del precio del modelo). Pagando lo de la regla, el VAN del capital es −USD 86.043 y la TIR del capital, 16,7 %, menos que el 20 % exigido; la utilidad sobre costo sigue siendo positiva (15,3 %), pero no dice cuándo llega.

| Paso | Qué cambia | Precio máximo del terreno | Cambio |
|---|---|---:|---:|
| Sin costo del tiempo | Tasa exigida 0 %, las 60 unidades firmadas el mes 6, sin crédito: el precio que deja utilidad cero | USD 1.980.929 |  |
| El tiempo | La misma venta, a la tasa exigida de 20 % | USD 1.078.302 | −USD 902.627 |
| La absorción | Al ritmo del caso base: 2,0 unidades por mes, hasta el mes 35 | USD 669.640 | −USD 408.662 |
| La deuda | Con el crédito: 50 % de la obra al 10 % (es el precio máximo del modelo) | USD 820.667 | +USD 151.028 |

- **El tiempo** (−USD 902.627). El terreno se paga en el mes 0 y, con las 60 unidades firmadas el mes 6, el cobro medio de las ventas cae en el mes 22,2: a 20 % anual, un dólar cobrado ese mes vale 0,71 hoy. La regla cuenta las ventas como si se cobraran el día de la compra.
- **La absorción** (−USD 408.662). A 2,0 unidades por mes la última venta llega en el mes 35: los cobros se corren, el marketing y los gastos generales duran más y el capital queda puesto más tiempo. El paso trae además otro efecto: a este ritmo, 10 unidades se firman después de la entrega, a precio de lista sin el descuento de preventa, y las ventas pasan de USD 6.031.800 a USD 6.143.500. Sin descuento de preventa en las dos variantes, el ritmo solo restaría USD 502.904.
- **La deuda** (+USD 151.028). El crédito cuesta 10 % y reemplaza capital que exige 20 %; además, los intereses se descuentan del IUE. Sin crédito el precio máximo sería USD 669.640.

El orden importa (cada paso se mide con los anteriores ya puestos); el total no: la cadena siempre termina en el precio del modelo.

## Validación

| Caso | Qué se compara | A mano | Modelo |
|---|---|---:|---:|
| A: una venta | Flujo | −1.000; 0; 0; 1.331 | −1.000; 0; 0; 1.331 |
| A: una venta | TIR mensual | 10,0000 % | 10,0000 % |
| A: una venta | VAN a 10 % mensual | 0,00 | 0,00 |
| B: todos los componentes | 21 series × 5 meses | 105 valores | 105 iguales |
| B: todos los componentes | VAN del capital a 1 % mensual | 325,76 | 325,76 |
| B: todos los componentes | Exposición máxima | 430,40 (mes 2) | 430,40 (mes 2) |
| B: todos los componentes | Cobertura mínima | 2,925 (mes 3) | 2,925 (mes 3) |
| B: todos los componentes | Precio máximo del terreno | 728,77 | 728,77 |

**La planilla** `outputs/evaluacion.xlsx` tiene el caso base con 1.268 fórmulas de Excel: 36 meses × 34 columnas en «Flujos» y los indicadores con `=NPV(...)` e `=IRR(...)` en «Indicadores». Ningún flujo está copiado de Python: solo los supuestos son valores. `tests/test_planilla.py` la evalúa con la librería [`formulas`](https://pypi.org/project/formulas/) (un motor de cálculo de Excel en Python, independiente de este código) y compara cada celda de cada mes y cada indicador con el modelo, en el caso base y en otros tres casos (intereses pagados, venta solo contra entrega y la combinación pesimista).

## Sensibilidad

**Escenarios adversos**, al precio pedido de USD 650.000 (VAN del capital a 20 %):

| Escenario | VAN del capital | TIR del capital | TIR del proyecto | Precio máximo del terreno | ¿Se compra al precio pedido? |
|---|---:|---:|---:|---:|:-:|
| Caso base | USD 145.598 | 26,8 % | 20,5 % | USD 820.667 | sí |
| Precio de venta −10 % | −USD 151.107 | 12,8 % | 11,1 % | USD 472.874 | **no** |
| Absorción 30 % más lenta | −USD 52.097 | 18,2 % | 15,6 % | USD 590.761 | **no** |
| Costo de obra +15 % | −USD 158.237 | 12,8 % | 11,0 % | USD 464.517 | **no** |
| Tasa del crédito +3 pp | USD 117.377 | 25,5 % | 20,5 % | USD 787.588 | sí |
| Combinación pesimista (las cuatro juntas) | −USD 713.665 | −2,3 % | 1,7 % | −USD 145.523 | **no** |

**Quiebres**: cuánto tiene que moverse cada variable, sola, para que el VAN del capital cruce cero al precio pedido, de la más cercana a la más lejana (por cambio relativo).

| # | Variable | Caso base | Quiebre | Cambio | Cambio relativo |
|---:|---|---:|---:|---:|---:|
| 1 | Precio de venta | USD 1.405 por m² | USD 1.336 por m² | −4,9 % | −4,9 % |
| 2 | Costo de obra | USD 480 por m² | USD 515 por m² | +7,2 % | +7,2 % |
| 3 | Absorción | 2,00 unidades por mes | 1,50 unidades por mes | −25,0 % | −25,0 % |
| 4 | Tasa exigida al capital | 20,0 % | 26,8 % | +6,8 pp | +34,2 % |
| 5 | Plazo de obra | 24 meses | 33 meses | +9 meses | +37,5 % |
| 6 | Descuento de preventa | 10,0 % | 15,3 % | +5,3 pp | +52,7 % |
| 7 | Inicio de la preventa | mes 6 | mes 14 | +8 meses | +133,3 % |
| 8 | Tasa del crédito | 10,0 % | 24,9 % | +14,9 pp | +149,5 % |

El quiebre de la tasa exigida, 26,8 %, es la TIR del capital: es la misma cuenta vista desde el otro lado. En el tornado, con los rangos elegidos, lo que más mueve el VAN es el precio de venta (±10 %: de −USD 151.107 a USD 442.303) y, después, el costo de obra (±10 %: de −USD 56.959 a USD 348.155). El precio de venta y el costo de obra se mueven el mismo ±10 % para que sus barras se puedan comparar. El ancho de cada barra depende del rango que se le da a la variable; los quiebres, no: por eso la recomendación se apoya en ellos.

## Riesgo: cuánto creerle al precio máximo

**Qué se sortea.** 10.000 simulaciones (10 réplicas independientes de 1.000 en hipercubo latino; el error de cada cifra sale de la dispersión entre réplicas). Cada variable sigue una triangular con el caso base como valor más probable y el doble del rango del tornado (así el rango del tornado es el 75 % central); se correlacionan con una cópula gaussiana. Las distribuciones son **supuestos**, como todo lo demás: la probabilidad que sale es la de esos rangos, y por eso se repite con otra forma.

| Variable | Principal (simétrica) | Asimétrica |
|---|---:|---:|
| Precio de venta | −20 % a +20 % | −15 % a +10 % |
| Costo de obra | −20 % a +20 % | −5 % a +25 % |
| Absorción | −60 % a +60 % | −50 % a +40 % |
| Plazo de obra | −8 a +8 meses | −2 a +10 meses |
| Tasa del crédito | −6 a +6 pp | −1 a +5 pp |

Correlaciones: precio de venta y absorción, 0,5; costo de obra y plazo de obra, 0,5; precio de venta y costo de obra, 0,2; absorción y tasa del crédito, −0,3. La tasa exigida no se sortea (es la vara del desarrollador) ni el descuento ni el inicio de la preventa (los decide él).

| Al precio pedido | Principal | Sin correlaciones | Asimétrica |
|---|---:|---:|---:|
| P(VAN < 0): el capital no llega al 20 % | 37,6 % ± 0,2 % | 38,6 % ± 0,6 % | 68,7 % ± 0,5 % |
| VAN medio | USD 96.990 | USD 93.601 | −USD 134.018 |
| VAN mediano | USD 115.794 | USD 98.281 | −USD 117.171 |
| VAN del 5 % peor (valor en riesgo) | −USD 529.585 | −USD 475.086 | −USD 576.858 |
| Precio del terreno con 50 % de confianza | USD 784.685 | USD 764.811 | USD 513.289 |
| Precio del terreno con 80 % de confianza | USD 418.337 | USD 428.312 | USD 258.935 |
| Precio del terreno con 90 % de confianza | USD 224.118 | USD 258.057 | USD 121.299 |

- **Al precio pedido el VAN es negativo en 37,6 % de las simulaciones** (error estándar 0,2 %) y la utilidad después del IUE, en 2,2 %: el riesgo principal no es perder plata, es que el capital rinda menos que el 20 %. En el 5 % peor el VAN queda debajo de −USD 529.585 (promedio de esa cola: −USD 714.188).
- **El VAN medio, USD 96.990, es menor que el del caso base, USD 145.598**: con las mismas chances de subir que de bajar, la absorción lenta resta más de lo que suma la rápida (en el tornado, −30 % resta USD 197.695 y +30 % suma USD 53.286). Por eso el precio con 50 % de confianza, USD 784.685, queda debajo del máximo determinista, USD 820.667.
- **Los escenarios del README no son igual de probables.** Con estos rangos, un precio −10 % o peor tiene 12,5 % de probabilidad; una obra +15 % o peor, 3,1 %; las cuatro juntas, 0,03 %. Pero ninguno es el peor caso: el 24 % de las simulaciones da un VAN menor que el del escenario de precio, porque varias variables se mueven un poco a la vez.
- **Las correlaciones casi no mueven la probabilidad** (37,6 % con ellas, 38,6 % sin ellas), **pero sí la cola**: con 90 % de confianza se pagaría USD 224.118 con correlaciones y USD 258.057 sin ellas. **La forma pesa más**: con los rangos asimétricos la probabilidad de no llegar sube a 68,7 % y el precio con 50 % de confianza baja a USD 513.289, debajo del pedido. Saber cuál de las dos se parece al mercado vale más que afinar la simulación.
- **La caja.** El capital propio que llega a estar puesto a la vez tiene mediana USD 1.200.872 y en el 5 % de las simulaciones pasa de USD 1.895.585 (caso base: USD 1.190.598). En 15,0 % de las simulaciones la cobertura con ventas firmadas baja de 1 en algún mes: lo firmado no alcanza para repagar el crédito y el resto depende de seguir vendiendo.

**Sensibilidad global (índices de Sobol).** Qué parte de la varianza del VAN explica cada variable, con las cinco moviéndose a la vez (8 bloques de 256 puntos en el diseño de Saltelli: 14.336 evaluaciones; sin correlaciones, que Sobol necesita variables independientes):

| Variable | Sola (primer orden) | Total (con interacciones) | Puesto en el tornado |
|---|---:|---:|---:|
| Precio de venta | 50,4 % ± 1,8 % | 52,0 % ± 1,5 % | 1.º |
| Costo de obra | 24,3 % ± 1,2 % | 25,5 % ± 0,5 % | 2.º |
| Absorción | 17,5 % ± 1,1 % | 17,7 % ± 0,5 % | 4.º |
| Plazo de obra | 1,5 % ± 0,5 % | 2,4 % ± 0,1 % | 5.º |
| Tasa del crédito | 0,5 % ± 0,4 % | 0,5 % ± 0,0 % | 8.º |

Las interacciones suman 4,0 % de la varianza: mover una variable a la vez, como el tornado y los quiebres, no esconde efectos combinados grandes, y el tornado ordena estas cinco variables igual que Sobol. Lo que agrega Sobol es el peso de cada una con su probabilidad: el precio de venta explica 52 % y el costo de obra, 26 %. Sobol también depende de los rangos que se le dan a cada variable: no reemplaza a los quiebres, que no dependen de ninguno.

## Mapa de decisión, crédito y cascada

**Mapa de decisión.** El precio máximo del terreno en una grilla de 29 × 33 combinaciones de precio de venta (−20 % a +15 %) y costo de obra (−10 % a +30 %). La frontera (VAN = 0 al precio pedido) se resuelve por bisección para cada costo: con el costo del caso base cruza en −4,9 % de precio (el quiebre del precio) y es casi una recta de pendiente 0,68: **cada punto que se pasa la obra pide 0,68 puntos más de precio de venta** para que el lote siga valiendo lo que pide el vendedor. Los quiebres de una variable a la vez son los dos cortes de esta línea con los ejes.

**Estructura de capital.** El crédito del caso (50 % de la obra) sube el precio máximo mientras su tasa sea menor que **23,3 %** (con la misma tasa exigida al capital con y sin deuda; los intereses se descuentan del IUE). A 10 %, cada 10 puntos de crédito suman unos USD 30 mil al precio del lote. Más crédito también baja la probabilidad de no llegar a la tasa exigida, pero deja menos capital para absorber la cola mala:

| Crédito (% de la obra) | VAN medio | P(VAN < 0) | VAN del 5 % peor | Capital mediano puesto | Cola / capital |
|---:|---:|---:|---:|---:|---:|
| 0 % | −USD 35.407 | 52,1 % | −USD 695.650 | USD 2.543.655 | 27 % |
| 25 % | USD 27.954 | 44,8 % | −USD 624.932 | USD 1.833.015 | 34 % |
| 50 % | USD 91.384 | 38,0 % | −USD 555.844 | USD 1.210.841 | 46 % |
| 75 % | USD 157.441 | 31,3 % | −USD 481.490 | USD 867.243 | 56 % |

De 0 % a 75 % de crédito, el VAN del 5 % peor mejora de −USD 695.650 a −USD 481.490, pero el capital puesto baja más rápido, de USD 2.543.655 a USD 867.243: esa cola pasa de 27 % a 56 % del capital. Por eso un socio le exige más al capital apalancado, y por eso cuánto crédito tomar es una decisión sobre el riesgo, no solo sobre la tasa. El tope que acepte el banco es un dato a pedirle.

**Cascada del precio máximo**, en USD de hoy a la tasa exigida, con el terreno a ese precio (suma exacta):

| Tramo | Valor presente |
|---|---:|
| Ventas (sin descontar) | USD 6.143.500 |
| Cobrarlas con el tiempo | −USD 2.070.268 |
| Obra | −USD 2.477.533 |
| Proyecto y permisos | −USD 186.143 |
| Comisiones y marketing | −USD 246.513 |
| Gastos generales | −USD 188.580 |
| IT | −USD 122.197 |
| Crédito constructor (neto) | USD 102.888 |
| IUE | −USD 134.488 |
| **Precio máximo del terreno** | **USD 820.667** |

## Figuras

![Caja mensual por componente y caja acumulada](../docs/img/flujos.png)

![Saldo del crédito, tope y cobertura con ventas firmadas](../docs/img/deuda.png)

![De la regla al precio máximo del modelo, paso a paso](../docs/img/linea_base.png)

![Precio máximo del terreno según la tasa exigida](../docs/img/precio_tasa.png)

![Precio máximo del terreno en cada escenario adverso](../docs/img/escenarios.png)

![Tornado del VAN del capital al precio pedido](../docs/img/tornado.png)

![Distribución del VAN del capital y escenarios deterministas](../docs/img/riesgo_van.png)

![Probabilidad de llegar a la tasa exigida según el precio del terreno](../docs/img/confianza.png)

![Abanico de la caja acumulada del capital propio](../docs/img/abanico_caja.png)

![Índices de Sobol del VAN](../docs/img/sobol.png)

![Mapa de decisión: precio de venta × costo de obra](../docs/img/mapa_decision.png)

![Precio máximo según el crédito y su tasa, y el riesgo de cada nivel de crédito](../docs/img/estructura_capital.png)

![De las ventas al precio máximo del terreno](../docs/img/cascada.png)
