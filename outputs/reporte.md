# Reporte: cuánto pagar por un terreno

> Caso simulado: el proyecto, los precios, los costos, el crédito y los impuestos son supuestos a confirmar con el mercado; no son datos de ningún cliente ni de ninguna empresa.

Generado por `python -m inmobiliario report`. Se regenera igual con `make reproducir`.

## En una tabla

| | |
|---|---:|
| **Veredicto: al precio pedido no conviene ni en el caso base** (probabilidad de llegar a la tasa exigida pagando cada precio, 10.000 simulaciones) | equilibrio USD 597.775: 46 % · pedido USD 650.000: 41 % (8 % con rangos asimétricos) · **USD 207.468: 80 %** |
| **Precio máximo del lote en el caso base** (VAN del capital = 0 a 20 %) | **USD 597.775** |
| Al precio pedido (USD 650.000): VAN y TIR del capital en el caso base | −USD 46.336 · 18,0 % |
| Lo que más pesa en el VAN (índices de Sobol) | precio de venta 50 %, costo de obra 29 % |
| Lo que haría falta para que convenga (una variable a la vez) | precio de venta +1,6 % · costo de obra −2,1 % |
| Sin imprevistos, supervisión ni gastos de compra (los tres, supuestos de trabajo), el precio máximo sería | USD 820.667 |
| La regla del 15 % de las ventas | paga USD 323.750 de más |

## Recomendación

Montos en **USD**, flujos **mensuales** desde la compra del lote (mes 0), tasas anuales. **Todas las cifras son supuestos** (proyecto, precios, costos, crédito e impuestos), a confirmar con el mercado: no son datos de ningún cliente ni de ninguna empresa.

**Cuánto pagar, en tres escalones.** Cada probabilidad es la fracción de las 10.000 simulaciones ([Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) en que el capital llega a la tasa exigida de 20 % pagando ese precio por el lote.

1. **USD 600 mil es el precio de equilibrio del caso base, no un precio para ofertar** (USD 597.775 con estos supuestos; USD 374 por m² de lote; 9,7 % de las ventas). Si todo sale como en el caso base, con ese precio el capital propio rinde exactamente la tasa exigida de 20 % anual (el VAN del capital da 0); pagándolo, llega a la tasa exigida en 46 % de las simulaciones. Es USD 52.225 menos de lo que pide el vendedor (8,0 %).
2. **Al precio que pide el vendedor, USD 650.000, no conviene en el caso base** (VAN del capital −USD 46.336), y el capital llega a la tasa exigida en 41 % de las simulaciones; con rangos asimétricos (más para perder que para ganar), en 8 %.
3. **Quien exija 80 % de confianza no debería pagar más de unos USD 210 mil** (USD 207.468 con estos supuestos; con rangos asimétricos, USD 40 mil).

**Qué hacer.** No comprar al precio pedido. Con estos supuestos el lote vale hasta USD 600 mil, y para tener 80 % de confianza, hasta USD 210 mil: ese es el rango para negociar. Antes de volver a la mesa, conviene cerrar el precio de venta (con la lista de edificios comparables o una preventa de prueba) y el costo de obra (con un contrato a precio cerrado con la constructora), que explican 50 % y 29 % de la varianza del VAN (índices de Sobol). La regla del mercado (el terreno vale el 15 % de las ventas) diría USD 921.525: USD 323.750 más que el equilibrio del modelo (ver [Línea base](#línea-base-la-incidencia-del-terreno)).

**El caso base.** Al precio pedido, el VAN del capital a 20 % es −USD 46.336; la TIR del capital propio, 18,0 %, y la del proyecto sin deuda, 14,7 %; la utilidad sobre costo, 14,6 %: el proyecto gana plata, pero menos que el 20 % anual que exige el capital. El precio pedido pasa el equilibrio en USD 52.225. Sin el crédito constructor el equilibrio sería USD 452.556. Esa diferencia supone que al capital se le exige el mismo 20 % con deuda que sin ella. Con deuda corre más riesgo: si se le exigiera 26,7 %, el crédito ya no sumaría nada. El equilibrio es una cifra tan firme como sus supuestos: con uno solo de los 4 escenarios adversos, queda entre USD 230 mil (costo de obra +15 %) y USD 570 mil (tasa del crédito +3 pp).

**Qué haría falta para que convenga.** Moviendo una variable a la vez, el VAN llega a cero si el precio de venta sube 1,6 % (a USD 1.427 por m², el precio de equilibrio, en vez de USD 1.405) o si la obra cuesta 2,1 % menos (USD 470 por m² en vez de USD 480). Son los quiebres más cercanos (tabla completa en [Sensibilidad](#sensibilidad)). Los escenarios adversos lo alejan más; con los cuatro juntos el precio máximo es −USD 362.569 (ni regalado alcanza la tasa exigida).

**Cuánto creerle.** Las probabilidades de los escalones salen de mover a la vez las cinco variables de mercado (10.000 simulaciones, [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)) con rangos que también son supuestos. Al precio pedido el capital pierde plata en 8 % de los casos y rinde menos que el 20 % en 59 %. Las correlaciones casi no cambian la probabilidad al precio pedido (41 % con ellas, 40 % sin ellas); la forma de los rangos pesa más (8 % con los asimétricos). Saber cuál se parece al mercado vale más que afinar la simulación; los quiebres, en cambio, no dependen de ningún rango.

|  | Al precio pedido (USD 650.000) | Al precio máximo (USD 597.775) |
|---|---:|---:|
| **VAN del capital a 20 %** | **−USD 46.336** | **USD 0** |
| TIR del capital propio (con el crédito) | 18,0 % | 20,0 % |
| TIR del proyecto (sin deuda) | 14,7 % | 16,0 % |
| VAN del proyecto (sin deuda) | −USD 175.179 | −USD 128.843 |
| Utilidad sobre costo (antes del IUE) | 14,6 % | 15,8 % |
| Utilidad después del IUE | USD 586.666 | USD 627.402 |
| Exposición máxima del capital propio | USD 1.411.363 (mes 22) | USD 1.357.049 (mes 22) |
| Exposición máxima sin crédito | USD 2.795.102 (mes 26) | USD 2.740.788 (mes 26) |
| Deuda máxima | USD 1.635.360 (llega al tope) | USD 1.635.360 (llega al tope) |
| Cobertura mínima con ventas firmadas | 1,47 (mes 26) | 1,47 (mes 26) |

## Imprevistos, supervisión y gastos de compra

La primera versión del caso no tenía imprevistos de obra, supervisión ni gastos de compra del lote. Al sumarlos, el precio máximo del terreno baja de USD 820.667 a **USD 597.775**. **Eso da vuelta el veredicto**: sin ellos, al precio pedido (USD 650.000) conviene en el caso base; con ellos, no conviene. El cambio llega al sumar «supervisión de obra».

| Paso | Supuesto | Precio máximo del terreno | Cambio | Al precio pedido |
|---|---:|---:|---:|:-:|
| Sin esos tres costos |  | USD 820.667 |  | conviene |
| Imprevistos de obra | 5 % | USD 703.619 | −USD 117.048 | conviene |
| Supervisión de obra | 3,5 % | USD 621.686 | −USD 81.934 | no conviene |
| Gastos de compra del lote | 4 % | USD 597.775 | −USD 23.911 | no conviene |

Los tres porcentajes son **supuestos de trabajo, no datos de mercado**: 5 % y 3,5 % del costo de obra, que se gastan con el avance, y 4 % del precio del lote, en el mes 0. Se cambian en `config.py` (`imprevistos_pct`, `supervision_pct` y `gastos_compra_pct`) o en la hoja «Supuestos» de la planilla. El crédito se sigue calculando sobre el costo de obra solo: estos costos los pone el capital propio.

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
| Imprevistos de obra, según el avance (`imprevistos_pct`) | 5 % | fracción del costo de obra | supuesto de trabajo: un punto de partida, no un dato de mercado |
| Supervisión y dirección de obra, según el avance (`supervision_pct`) | 3,5 % | fracción del costo de obra | supuesto de trabajo: un punto de partida, no un dato de mercado |
| Gastos de compra del lote (escritura, impuestos y trámites), en el mes 0 (`gastos_compra_pct`) | 4 % | fracción del precio del terreno | supuesto de trabajo: un punto de partida, no un dato de mercado |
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

La regla: **el terreno vale el 15 % de las ventas**. Con ventas por USD 6.143.500, paga **USD 921.525**; el modelo, **USD 597.775**. La regla paga USD 323.750 de más (54,2 % del precio del modelo). Pagando lo de la regla, el VAN del capital es −USD 287.242 y la TIR del capital, 9,6 %, menos que el 20 % exigido; la utilidad sobre costo sigue siendo positiva (8,9 %), pero no dice cuándo llega.

| Paso | Qué cambia | Precio máximo del terreno | Cambio |
|---|---|---:|---:|
| Sin costo del tiempo | Tasa exigida 0 %, las 60 unidades firmadas el mes 6, sin crédito: el precio que deja utilidad cero | USD 1.637.421 |  |
| El tiempo | La misma venta, a la tasa exigida de 20 % | USD 846.329 | −USD 791.091 |
| La absorción | Al ritmo del caso base: 2,0 unidades por mes, hasta el mes 35 | USD 452.556 | −USD 393.773 |
| La deuda | Con el crédito: 50 % de la obra al 10 % (es el precio máximo del modelo) | USD 597.775 | +USD 145.219 |

- **El tiempo** (−USD 791.091). El terreno se paga en el mes 0 y, con las 60 unidades firmadas el mes 6, el cobro medio de las ventas cae en el mes 22,2: a 20 % anual, un dólar cobrado ese mes vale 0,71 hoy. La regla cuenta las ventas como si se cobraran el día de la compra.
- **La absorción** (−USD 393.773). A 2,0 unidades por mes la última venta llega en el mes 35: los cobros se corren, el marketing y los gastos generales duran más y el capital queda puesto más tiempo. El paso trae además otro efecto: a este ritmo, 10 unidades se firman después de la entrega, a precio de lista sin el descuento de preventa, y las ventas pasan de USD 6.031.800 a USD 6.143.500. Sin descuento de preventa en las dos variantes, el ritmo solo restaría USD 484.391.
- **La deuda** (+USD 145.219). El crédito cuesta 10 % y reemplaza capital que exige 20 %; además, los intereses se descuentan del IUE. Sin crédito el precio máximo sería USD 452.556.

El orden importa (cada paso se mide con los anteriores ya puestos); el total no: la cadena siempre termina en el precio del modelo.

## Validación

| Caso | Qué se compara | A mano | Modelo |
|---|---|---:|---:|
| A: una venta | Flujo | −1.000; 0; 0; 1.331 | −1.000; 0; 0; 1.331 |
| A: una venta | TIR mensual | 10,0000 % | 10,0000 % |
| A: una venta | VAN a 10 % mensual | 0,00 | 0,00 |
| B: todos los componentes | 24 series × 5 meses | 120 valores | 120 iguales |
| B: todos los componentes | VAN del capital a 1 % mensual | 266,65 | 266,65 |
| B: todos los componentes | Exposición máxima | 476,40 (mes 2) | 476,40 (mes 2) |
| B: todos los componentes | Cobertura mínima | 2,925 (mes 3) | 2,925 (mes 3) |
| B: todos los componentes | Precio máximo del terreno | 637,46 | 637,46 |

**La planilla** `outputs/evaluacion.xlsx` tiene el caso base con 1.376 fórmulas de Excel: 36 meses × 37 columnas en «Flujos» y los indicadores con `=NPV(...)` e `=IRR(...)` en «Indicadores». Ningún flujo está copiado de Python: solo los supuestos son valores. `tests/test_planilla.py` la evalúa con la librería [`formulas`](https://pypi.org/project/formulas/) (un motor de cálculo de Excel en Python, independiente de este código) y compara cada celda de cada mes y cada indicador con el modelo, en el caso base y en otros tres casos (intereses pagados, venta solo contra entrega y la combinación pesimista).

## Sensibilidad

**Escenarios adversos**, al precio pedido de USD 650.000 (VAN del capital a 20 %):

| Escenario | VAN del capital | TIR del capital | TIR del proyecto | Precio máximo del terreno | ¿Se compra al precio pedido? |
|---|---:|---:|---:|---:|:-:|
| Caso base | −USD 46.336 | 18,0 % | 14,7 % | USD 597.775 | **no** |
| Precio de venta −10 % | −USD 343.041 | 4,8 % | 5,8 % | USD 263.359 | **no** |
| Absorción 30 % más lenta | −USD 252.035 | 12,1 % | 11,1 % | USD 374.436 | **no** |
| Costo de obra +15 % | −USD 375.634 | 4,2 % | 5,5 % | USD 226.623 | **no** |
| Tasa del crédito +3 pp | −USD 74.557 | 16,7 % | 14,7 % | USD 565.967 | **no** |
| Combinación pesimista (las cuatro juntas) | −USD 981.844 | −8,6 % | −2,7 % | −USD 362.569 | **no** |

**Quiebres**: cuánto tiene que moverse cada variable, sola, para que el VAN del capital cruce cero al precio pedido, de la más cercana a la más lejana (por cambio relativo). Como el caso base no conviene, se buscan en el sentido favorable: qué haría falta para que convenga.

| # | Variable | Caso base | Quiebre | Cambio | Cambio relativo |
|---:|---|---:|---:|---:|---:|
| 1 | Precio de venta | USD 1.405 por m² | USD 1.427 por m² | +1,6 % | +1,6 % |
| 2 | Costo de obra | USD 480 por m² | USD 470 por m² | −2,1 % | −2,1 % |
| 3 | Tasa exigida al capital | 20,0 % | 18,0 % | −2,0 pp | −10,2 % |
| 4 | Plazo de obra | 24 meses | 20 meses | −4 meses | −16,7 % |
| 5 | Descuento de preventa | 10,0 % | 8,3 % | −1,7 pp | −16,8 % |
| 6 | Absorción | 2,00 unidades por mes | 2,50 unidades por mes | +25,1 % | +25,1 % |
| 7 | Tasa del crédito | 10,0 % | 4,9 % | −5,1 pp | −50,8 % |
| 8 | Inicio de la preventa | mes 6 | mes 2 | −4 meses | −66,7 % |

El quiebre de la tasa exigida, 18,0 %, es la TIR del capital: es la misma cuenta vista desde el otro lado. En el tornado, con los rangos elegidos, lo que más mueve el VAN es el precio de venta (±10 %: de −USD 343.041 a USD 250.369) y, después, el costo de obra (±10 %: de −USD 265.868 a USD 173.196). El precio de venta y el costo de obra se mueven el mismo ±10 % para que sus barras se puedan comparar. El ancho de cada barra depende del rango que se le da a la variable; los quiebres, no: por eso la recomendación se apoya en ellos.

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
| P(VAN < 0): el capital no llega al 20 % | 58,6 % ± 0,4 % | 60,3 % ± 0,2 % | 91,8 % ± 0,4 % |
| VAN medio | −USD 98.818 | −USD 103.058 | −USD 340.528 |
| VAN mediano | −USD 76.972 | −USD 94.349 | −USD 317.163 |
| VAN del 5 % peor (valor en riesgo) | −USD 755.870 | −USD 701.849 | −USD 821.402 |
| Precio del terreno con 50 % de confianza | USD 563.562 | USD 544.392 | USD 295.892 |
| Precio del terreno con 80 % de confianza | USD 207.468 | USD 213.255 | USD 42.467 |
| Precio del terreno con 90 % de confianza | USD 18.194 | USD 48.831 | −USD 87.526 |

- **Al precio pedido el VAN es negativo en 58,6 % de las simulaciones** (error estándar 0,4 %): el capital rinde menos que el 20 %. La utilidad después del IUE es negativa, o sea que se pierde plata, en 8,4 %. En el 5 % peor el VAN queda debajo de −USD 755.870 (promedio de esa cola: −USD 948.276).
- **El VAN medio, −USD 98.818, es menor que el del caso base, −USD 46.336**: con las mismas chances de subir que de bajar, la absorción lenta resta más de lo que suma la rápida (en el tornado, −30 % resta USD 205.699 y +30 % suma USD 56.084). El precio con 50 % de confianza es USD 563.562, debajo del máximo determinista, USD 597.775.
- **Los escenarios del README no son igual de probables.** Con estos rangos, un precio −10 % o peor tiene 12,5 % de probabilidad; una obra +15 % o peor, 3,1 %; las cuatro juntas, 0,03 %. Pero ninguno es el peor caso: el 24 % de las simulaciones da un VAN menor que el del escenario de precio, porque varias variables se mueven un poco a la vez.
- **Las correlaciones casi no mueven la probabilidad** (58,6 % con ellas, 60,3 % sin ellas), **pero sí la cola**: con 90 % de confianza se pagaría USD 18.194 con correlaciones y USD 48.831 sin ellas. **La forma pesa más**: con los rangos asimétricos la probabilidad de no llegar sube a 91,8 % y el precio con 50 % de confianza baja a USD 295.892. Saber cuál de las dos se parece al mercado vale más que afinar la simulación.
- **La caja.** El capital propio que llega a estar puesto a la vez tiene mediana USD 1.422.579 y en el 5 % de las simulaciones pasa de USD 2.197.020 (caso base: USD 1.411.363). En 15,0 % de las simulaciones la cobertura con ventas firmadas baja de 1 en algún mes: lo firmado no alcanza para repagar el crédito y el resto depende de seguir vendiendo.

**Sensibilidad global (índices de Sobol).** Qué parte de la varianza del VAN explica cada variable, con las cinco moviéndose a la vez (8 bloques de 256 puntos en el diseño de Saltelli: 14.336 evaluaciones; sin correlaciones, que Sobol necesita variables independientes):

| Variable | Sola (primer orden) | Total (con interacciones) | Puesto en el tornado |
|---|---:|---:|---:|
| Precio de venta | 48,2 % ± 1,8 % | 49,8 % ± 1,5 % | 1.º |
| Costo de obra | 27,2 % ± 1,3 % | 28,6 % ± 0,6 % | 2.º |
| Absorción | 17,2 % ± 1,2 % | 17,4 % ± 0,5 % | 4.º |
| Plazo de obra | 1,1 % ± 0,5 % | 1,9 % ± 0,1 % | 6.º |
| Tasa del crédito | 0,5 % ± 0,4 % | 0,5 % ± 0,0 % | 8.º |

Las interacciones suman 4,1 % de la varianza: mover una variable a la vez, como el tornado y los quiebres, no esconde efectos combinados grandes, y el tornado ordena estas cinco variables igual que Sobol. Lo que agrega Sobol es el peso de cada una con su probabilidad: el precio de venta explica 50 % y el costo de obra, 29 %. Sobol también depende de los rangos que se le dan a cada variable: no reemplaza a los quiebres, que no dependen de ninguno.

## Mapa de decisión, crédito y cascada

**Mapa de decisión.** El precio máximo del terreno en una grilla de 29 × 33 combinaciones de precio de venta (−20 % a +15 %) y costo de obra (−10 % a +30 %). La frontera (VAN = 0 al precio pedido) se resuelve por bisección para cada costo: con el costo del caso base cruza en +1,6 % de precio (el quiebre del precio) y es casi una recta de pendiente 0,74: **cada punto que se pasa la obra pide 0,74 puntos más de precio de venta** para que el lote siga valiendo lo que pide el vendedor. Los quiebres de una variable a la vez son los dos cortes de esta línea con los ejes.

**Estructura de capital.** El crédito del caso (50 % de la obra) sube el precio máximo mientras su tasa sea menor que **23,3 %** (con la misma tasa exigida al capital con y sin deuda; los intereses se descuentan del IUE). A 10 %, cada 10 puntos de crédito suman unos USD 29 mil al precio del lote. Más crédito también baja la probabilidad de no llegar a la tasa exigida, pero deja menos capital para absorber la cola mala:

| Crédito (% de la obra) | VAN medio | P(VAN < 0) | VAN del 5 % peor | Capital mediano puesto | Cola / capital |
|---:|---:|---:|---:|---:|---:|
| 0 % | −USD 230.444 | 72,6 % | −USD 904.520 | USD 2.818.494 | 32 % |
| 25 % | −USD 167.662 | 66,0 % | −USD 842.086 | USD 2.093.669 | 40 % |
| 50 % | −USD 105.018 | 59,1 % | −USD 786.331 | USD 1.433.366 | 55 % |
| 75 % | −USD 40.037 | 51,4 % | −USD 715.410 | USD 937.535 | 76 % |

De 0 % a 75 % de crédito, el VAN del 5 % peor mejora de −USD 904.520 a −USD 715.410, pero el capital puesto baja más rápido, de USD 2.818.494 a USD 937.535: esa cola pasa de 32 % a 76 % del capital. Por eso un socio le exige más al capital apalancado, y por eso cuánto crédito tomar es una decisión sobre el riesgo, no solo sobre la tasa. El tope que acepte el banco es un dato a pedirle.

**Cascada del precio máximo**, en USD de hoy a la tasa exigida, con el terreno a ese precio (suma exacta):

| Tramo | Valor presente |
|---|---:|
| Ventas (sin descontar) | USD 6.143.500 |
| Cobrarlas con el tiempo | −USD 2.070.268 |
| Gastos de compra del lote | −USD 23.911 |
| Obra | −USD 2.477.533 |
| Imprevistos y supervisión | −USD 210.590 |
| Proyecto y permisos | −USD 186.143 |
| Comisiones y marketing | −USD 246.513 |
| Gastos generales | −USD 188.580 |
| IT | −USD 122.197 |
| Crédito constructor (neto) | USD 102.888 |
| IUE | −USD 122.879 |
| **Precio máximo del terreno** | **USD 597.775** |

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
