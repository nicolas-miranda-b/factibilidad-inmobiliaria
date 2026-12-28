# Cuánto pagar por un terreno: un edificio de departamentos en Santa Cruz

[![CI](https://github.com/nicolas-miranda-b/factibilidad-inmobiliaria/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/factibilidad-inmobiliaria/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/inmobiliario/>

Un caso de decisión, no solo una planilla: un desarrollador evalúa comprar un lote en Santa Cruz de
la Sierra (Bolivia) para un edificio de unos 60 departamentos y quiere saber **cuánto puede pagar sin
que su capital rinda menos de lo que exige**, **qué cambiaría la respuesta** y **con qué probabilidad
sale bien**. El modelo arma el flujo de caja mes a mes, resuelve el precio máximo del terreno, lo
pone a prueba con escenarios, quiebres, una simulación de Monte Carlo con variables correlacionadas
e índices de Sobol, y lo contrasta con una regla del mercado y con una planilla de Excel que da lo
mismo, celda por celda.

<!-- cifras-titular:inicio -->
| | |
|---|---:|
| **Veredicto: al precio pedido no conviene ni en el caso base** (probabilidad de llegar a la tasa exigida pagando cada precio, 10.000 simulaciones) | equilibrio USD 597.775: 46 % · pedido USD 650.000: 41 % (8 % con rangos asimétricos) · **USD 207.468: 80 %** |
| **Precio máximo del lote en el caso base** (VAN del capital = 0 a 20 %) | **USD 597.775** |
| Al precio pedido (USD 650.000): VAN y TIR del capital en el caso base | −USD 46.336 · 18,0 % |
| Lo que más pesa en el VAN (índices de Sobol) | precio de venta 50 %, costo de obra 29 % |
| Lo que haría falta para que convenga (una variable a la vez) | precio de venta +1,6 % · costo de obra −2,1 % |
| Sin imprevistos, supervisión ni gastos de compra (los tres, supuestos de trabajo), el precio máximo sería | USD 820.667 |
| La regla del 15 % de las ventas | paga USD 323.750 de más |
<!-- cifras-titular:fin -->

![Probabilidad de llegar a la tasa exigida según lo que se pague por el lote](docs/img/confianza.png)

> **Todo es supuesto.** El proyecto, la mezcla de departamentos, los precios, los costos, el
> crédito, los impuestos y la tasa exigida son órdenes de magnitud plausibles para Santa Cruz,
> **supuestos a confirmar con el mercado**, con nombre en
> [`src/inmobiliario/config.py`](src/inmobiliario/config.py). No son datos de ningún cliente ni de
> ninguna empresa, y no citan fuentes: son el punto de partida que un desarrollador reemplazaría
> con sus cotizaciones.

**Moneda y horizonte.** Todo en **USD**, como se cotiza ese mercado, con flujos **mensuales**
desde la compra del lote (mes 0) hasta el cierre; tasas anuales.

**In English.** A residual land valuation for a 60-unit apartment building in Santa Cruz de la
Sierra, Bolivia. Monthly cash flows in USD from the land purchase and its closing costs: permits, an
S-curve construction schedule with contingency and supervision, presales with a discount, a down payment and installments tied to construction progress,
sales at an absorption pace, commissions, overheads, simplified Bolivian taxes (IT on collections,
IUE on profit) and a construction loan drawn with progress and repaid from closings. The maximum
land price is the one at which the equity NPV at the required return is zero, solved in closed
form (the land is paid in month 0, so the NPV is linear in it) with a bisection fallback when the
profit tax kink breaks linearity. Adverse scenarios, tipping points, a tornado and the market rule
of thumb test the answer; a Monte Carlo with correlated inputs, Sobol indices, a price × cost decision
map and a capital-structure sweep say how much to trust it; an Excel workbook written with live
formulas reproduces it cell by cell.
`make reproducir` regenerates every number, sentence and figure below. Every input is an assumption.

<!-- cifras-ingles:inicio -->
**Answer** (every figure is an assumption; USD, monthly cash flows): **USD 600,000 is the base-case break-even price, not the bid** (USD 597,775 under these assumptions; USD 374 per m² of land, 9.7 % of sales): if everything goes as in the base case, the developer's equity earns exactly its 20 % hurdle, but paying it meets the hurdle in 46 % of 10,000 correlated Monte Carlo draws (price, cost, absorption, schedule, loan rate). At the seller's asking price (USD 650,000) the deal does not work in the base case (equity NPV −USD 46,336, equity IRR 18.0 %, unlevered project IRR 14.7 %, peak equity USD 1,411,363) and meets the hurdle in 41 % of the draws (8 % if the ranges are skewed to the downside). A buyer who wants 80 % confidence should pay no more than about USD 210,000: do not buy at the asking price; negotiate down, and lock in sale prices and construction costs, which explain 50 % and 29 % of the NPV variance (Sobol indices; interactions are small). The deal would break even at the asking price if sale prices rise 1.6 % or construction costs drop 2.1 %. Site contingency, supervision and closing costs are working assumptions, not market data; without them the break-even would be USD 820,667. The market rule of thumb (land = 15 % of sales) would pay USD 921,525, USD 323,750 more than the model: it ignores the time between paying for the land and collecting the sales, the absorption pace and the construction loan. An Excel workbook written with live formulas (`=NPV`, `=IRR`) reproduces the model cell by cell.
<!-- cifras-ingles:fin -->

## La pregunta

El dueño de un lote en un barrio residencial pide un precio. El desarrollador puede levantar ahí
un edificio de 60 departamentos y quiere saber dos cosas antes de ofertar:

1. **¿Cuánto es lo máximo que puede pagar** sin que su capital rinda menos que lo que exige?
2. **¿Qué tendría que pasar para que la respuesta cambie?** El terreno es un residuo: lo que
   queda de las ventas después de la obra, los costos, los impuestos y el retorno del capital. Un
   cambio chico en el precio de venta o en el costo de obra mueve mucho lo que vale el lote.

## Recomendación

<!-- cifras:inicio -->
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
<!-- cifras:fin -->

### Imprevistos, supervisión y gastos de compra

<!-- cifras-costos:inicio -->
La primera versión del caso no tenía imprevistos de obra, supervisión ni gastos de compra del lote. Al sumarlos, el precio máximo del terreno baja de USD 820.667 a **USD 597.775**. **Eso da vuelta el veredicto**: sin ellos, al precio pedido (USD 650.000) conviene en el caso base; con ellos, no conviene. El cambio llega al sumar «supervisión de obra».

| Paso | Supuesto | Precio máximo del terreno | Cambio | Al precio pedido |
|---|---:|---:|---:|:-:|
| Sin esos tres costos |  | USD 820.667 |  | conviene |
| Imprevistos de obra | 5 % | USD 703.619 | −USD 117.048 | conviene |
| Supervisión de obra | 3,5 % | USD 621.686 | −USD 81.934 | no conviene |
| Gastos de compra del lote | 4 % | USD 597.775 | −USD 23.911 | no conviene |

Los tres porcentajes son **supuestos de trabajo, no datos de mercado**: 5 % y 3,5 % del costo de obra, que se gastan con el avance, y 4 % del precio del lote, en el mes 0. Se cambian en `config.py` (`imprevistos_pct`, `supervision_pct` y `gastos_compra_pct`) o en la hoja «Supuestos» de la planilla. El crédito se sigue calculando sobre el costo de obra solo: estos costos los pone el capital propio.
<!-- cifras-costos:fin -->

![Precio máximo del terreno según la tasa exigida, con y sin crédito y con absorción lenta](docs/img/precio_tasa.png)

Cada curva es el precio del terreno con el que el capital rinde exactamente la tasa del eje. Donde
la curva azul cruza el precio pedido está la TIR del capital al precio pedido; donde cruza la
tasa exigida, el precio máximo.

## Galería

| | |
|---|---|
| ![Distribución del VAN](docs/img/riesgo_van.png) | ![Mapa de decisión](docs/img/mapa_decision.png) |
| **Distribución del VAN** al precio pedido en 10.000 simulaciones y dónde caen los escenarios del README: ninguno es el peor caso. | **Mapa de decisión**: el precio máximo del lote con el precio de venta y el costo de obra movidos juntos, y la frontera VAN = 0. |
| ![Abanico de la caja](docs/img/abanico_caja.png) | ![Sensibilidad global](docs/img/sobol.png) |
| **Abanico de la caja** del capital propio: cuánta plata hay que poner y cuándo vuelve. | **Sensibilidad global** (Sobol): qué parte de la varianza del VAN explica cada variable, contra el puesto en el tornado. |
| ![Estructura de capital](docs/img/estructura_capital.png) | ![Cascada del precio máximo](docs/img/cascada.png) |
| **Estructura de capital**: cuánto vale el lote según el crédito y su tasa, y cuánto pesa la cola mala sobre el capital. | **Cascada**: de las ventas al precio máximo del lote, en valor presente; suma exacta. |

## Qué técnica y por qué

| Técnica | Qué responde | Contra qué se compara | Cómo se valida |
|---|---|---|---|
| Flujo de caja mensual y precio máximo cerrado ([método](docs/metodo.md) §2–3) | Cuánto pagar para que el capital rinda la tasa exigida | La regla «el terreno vale 15 % de las ventas» | Dos casos a mano y una planilla con fórmulas de Excel evaluada por un motor independiente |
| Quiebres y tornado (§4) | Qué variable, sola, cambia el veredicto y cuánto tiene que moverse | — | En cada quiebre el VAN cruza cero y es el primer cruce |
| Monte Carlo: hipercubo latino, cópula gaussiana, triangulares (§7) | Con qué probabilidad sale bien y cuánto pagar con una confianza dada | Los escenarios deterministas del README | Error estándar entre réplicas; corrida de 50.000 y otra semilla; la variante asimétrica y la sin correlaciones |
| Índices de Sobol, Saltelli y Jansen (§8) | Qué variable pesa más con todas moviéndose a la vez, y si interactúan | El tornado, que mueve una a la vez | La función de Ishigami, de índices conocidos, y una lineal |
| Mapa de decisión (§9) | Cuánto precio de venta hay que conseguir por cada punto de sobrecosto | Los quiebres de una variable | La frontera pasa por los dos quiebres; el VAN es cero sobre ella |
| Estructura de capital (§9) | Cuánto crédito conviene según la tasa, y a qué riesgo | El caso sin crédito | Con 0 % de crédito da el precio sin crédito; con el del caso, el del modelo |
| Cascada en valor presente (§9) | De dónde sale el precio máximo, componente por componente | — | Suma exactamente el precio máximo |

Todo en Python puro (`random`, `math`, `statistics`), sin numpy: el mismo modelo que la página porta a
TypeScript, y las mismas cifras en Windows y en Linux.

## Recorrido de 3 minutos

1. **La respuesta (45 s).** En [Recomendación](#recomendación), los tres escalones, «Qué hacer» y
   «Cuánto creerle»: el precio de equilibrio del caso base, qué tan probable es llegar a la tasa
   exigida al precio que pide el vendedor, cuánto pagar para tener 80 % de confianza y qué tan firmes
   son esas probabilidades.
2. **De dónde sale la plata (45 s).** La figura de flujos (`docs/img/flujos.png`): cuánto capital
   pone el desarrollador antes de cobrar las escrituras y cuándo lo recupera.
3. **Qué daría vuelta la respuesta (45 s).** La tabla de quiebres y el tornado en
   [Sensibilidad](#sensibilidad): qué variable, sola, deja el VAN en cero y cuánto tiene que moverse.
4. **Por qué no alcanza la regla (30 s).** El puente de [Línea base](#línea-base-la-incidencia-del-terreno)
   (`docs/img/linea_base.png`): el tiempo, la absorción y la deuda.
5. **Cuánto creerle a la cuenta (30 s).** [Validación](#validación): dos casos a mano y una
   planilla con fórmulas de Excel que da lo mismo, celda por celda.
6. **Cuánto creerle al precio (30 s).** [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo): la
   probabilidad de llegar a la tasa exigida según lo que se pague (`docs/img/confianza.png`) y qué
   pasa si la incertidumbre es asimétrica.

## Datos y licencias

No hay datos de terceros: todas las cifras son **supuestos** con nombre en `config.py`
(`Parametros`, `TIPOLOGIAS`, `SupuestosAnalisis`). Cada uno lleva su rótulo: **supuesto a
confirmar con el mercado** (lo que un desarrollador cotiza: precios, costos, plazos, crédito),
**simplificación** (los impuestos), **decisión del desarrollador** (la tasa exigida) o **supuesto de
trabajo** (los imprevistos, la supervisión y los gastos de compra: tres porcentajes puestos como punto
de partida, sin una fuente de mercado detrás).

<!-- cifras-datos:inicio -->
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
<!-- cifras-datos:fin -->

**Impuestos, simplificados.** El modelo cobra un **IT de 3 %** sobre lo que se cobra cada mes y
un **IUE de 25 %** sobre la utilidad del proyecto, pagado al cierre (con el crédito, los intereses
se descuentan de la utilidad). Es una simplificación para el orden de magnitud: el tratamiento real
(si corresponde IVA en la venta, cómo se compensa el IT con el IUE, los anticipos del IUE en cada
gestión, el impuesto municipal a las transferencias, si el proyecto va en un fideicomiso) depende de
cómo se estructure el proyecto y **lo define el contador**.

Código bajo licencia MIT (ver [Licencia](#licencia)).

## Método

1. **El producto.** La mezcla de tipologías (1, 2 y 3 dormitorios) da las unidades, los m²
   vendibles y el precio de lista promedio por m²; con una eficiencia de 70 %, los m² construidos.
   Cada venta es una unidad promedio de la mezcla.
2. **El calendario.** Mes 0: se paga el terreno, al contado, con sus gastos de compra. Meses 1 a 6: proyecto y permisos. Obra
   en 24 meses según una curva en S ($3x^2 - 2x^3$: arranca y termina despacio). Entrega al mes
   siguiente del fin de obra.
3. **Las ventas.** Preventa desde el mes 6 a un ritmo fijo de unidades por mes (la absorción),
   con descuento sobre la lista. Lo que se firma antes de la entrega paga un anticipo al firmar,
   cuotas al ritmo del avance de obra que falta y el saldo en la escritura; lo que se firma después,
   todo contra entrega.
4. **Los costos.** Gastos de compra del lote, proyecto y permisos, construcción según el avance con sus
   imprevistos y su supervisión, comisiones al firmar,
   marketing mientras quedan unidades, gastos generales hasta el cierre, IT sobre lo cobrado e IUE
   al cierre.
5. **El crédito constructor.** El banco desembolsa la mitad de cada avance de obra hasta un tope
   del 50 % del costo de obra, sin contar imprevistos ni supervisión (los intereses capitalizados
   también cuentan para el tope), cobra
   10 % anual y se repaga con cada escritura; a los 12 meses de la entrega, o al cierre, se paga lo
   que quede.
6. **Los indicadores.** VAN del capital propio (con el crédito) a la tasa exigida, que es el
   criterio de decisión; VAN y TIR del proyecto sin deuda; TIR del capital; utilidad sobre costo;
   exposición máxima de caja con y sin crédito; deuda máxima y cobertura.
7. **El precio máximo del terreno.** El que deja el VAN del capital en cero a la tasa exigida.
   Como el terreno se paga en el mes 0, el VAN es una recta en su precio, con pendiente
   $-(1+g)(1 - \text{IUE}\cdot(1+r)^{-T})$: cada dólar de terreno cuesta un dólar más sus gastos de
   compra $g$ hoy y ahorra 25 % de IUE sobre eso al cierre. Es lo que recibe el vendedor: los gastos de
   compra van aparte. El precio sale cerrado y se comprueba recalculando; si la utilidad cambia de
   signo en el camino (el IUE deja de bajar con el precio y la recta se quiebra), se biseca.
8. **Sensibilidad.** Escenarios adversos, quiebres de cada variable y un tornado, siempre al precio
   que pide el vendedor.
9. **Riesgo y decisión.** Un Monte Carlo con las variables de mercado correlacionadas, índices de
   Sobol, el mapa precio × costo con su frontera, el crédito según su tasa y la cascada del precio
   máximo (ver [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)).

**Cobertura de la deuda: por qué no el DSCR.** El DSCR (flujo operativo / servicio de la deuda) es
el indicador de un crédito para un activo que ya renta. En un crédito de desarrollo no hay flujo
operativo hasta las escrituras: lo que repaga la deuda son las ventas. Por eso el modelo informa,
mes a mes, la **cobertura con ventas firmadas** (lo firmado que falta cobrar / saldo de la deuda) y
el tope sobre el costo (*loan to cost*). Con cobertura menor que 1, lo firmado no alcanza para
repagar y el resto depende de vender lo que queda.

Las fórmulas, paso a paso y con el lugar del código donde está cada una, en
[`docs/metodo.md`](docs/metodo.md). El núcleo es una sola función pura,
[`flujos(parametros)`](src/inmobiliario/flujos.py), escrita para portarla a TypeScript.

![Caja mensual por componente y caja acumulada del capital propio y del proyecto](docs/img/flujos.png)

El terreno se paga entero en el mes 0 y la obra se lleva casi toda la caja hasta la entrega. El
crédito pone la mitad de cada avance y la preventa adelanta anticipos y cuotas, así que el capital
propio llega a poner bastante menos que el proyecto sin deuda. La caja vuelve con las escrituras,
que también repagan el crédito.

![Saldo del crédito contra su tope, ventas firmadas por cobrar y cobertura](docs/img/deuda.png)

## Línea base: la incidencia del terreno

La regla rápida del mercado para tantear un lote: **el terreno vale un porcentaje fijo de las
ventas del proyecto** (la incidencia del terreno). Se usa X = 15 %, un valor habitual para tantear,
**rotulado como supuesto**: la incidencia de la zona es un dato a confirmar con el mercado.

<!-- cifras-linea-base:inicio -->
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
<!-- cifras-linea-base:fin -->

![Del precio sin costo del tiempo al precio máximo del modelo, paso a paso](docs/img/linea_base.png)

## Validación

Cuatro comprobaciones, todas en `make check`:

- **Dos casos chicos resueltos a mano** ([`validacion.py`](src/inmobiliario/validacion.py)): uno
  con una sola venta, de TIR exacta, y otro con todos los componentes (preventa, cuotas por avance,
  crédito que toca el tope, IT e IUE), con cada flujo de cada mes calculado a mano.
- **Una planilla con fórmulas de Excel** como contraste independiente (abajo).
- **Propiedades**: la suma de los flujos cuadra con los totales de ingresos y costos; la deuda
  nunca pasa el tope y se repaga entera; el VAN baja si sube la tasa; con el precio máximo el VAN
  da 0 y la TIR del capital es la exigida; en cada quiebre el VAN cruza cero y es el primer cruce;
  dos corridas dan archivos idénticos.
- **El riesgo y la decisión** (`tests/test_riesgo.py`, `test_sobol.py`, `test_decision.py`): el
  hipercubo deja un punto por estrato y la cópula, la correlación de rangos pedida; el precio máximo
  por tramos de cada simulación es el del modelo; Sobol recupera los índices conocidos de la función
  de Ishigami; la frontera del mapa pasa por los dos quiebres; la cascada suma el precio máximo; y la
  corrida grande (`python -m inmobiliario riesgo --replicas 50`) da las mismas cifras dentro de su
  error.

<!-- cifras-validacion:inicio -->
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
<!-- cifras-validacion:fin -->

## Sensibilidad

Siempre **al precio que pide el vendedor**. Los escenarios mueven lo que más suele fallar en un
proyecto: el precio de venta (−10 %), el ritmo de ventas (absorción 30 % más lenta), el costo de
obra (+15 %) y la tasa del crédito (+3 pp), cada uno solo y los cuatro juntos. La tasa exigida no
es un escenario: es la vara del desarrollador (su efecto está en la curva de la
[Recomendación](#recomendación) y en los quiebres).

Los **quiebres** dicen cuánto tiene que moverse cada variable, sola, para que el VAN del capital
cruce cero. Se buscan recorriendo la variable hasta el primer cruce y bisecando ahí: en el sentido
adverso si el caso base conviene (qué lo haría rechazar) y en el favorable si no conviene (qué haría
falta para comprar): el VAN no es lineal en el precio de venta, la absorción o los plazos (mueven el
calendario, el crédito y el IUE). Las variables en meses se recorren de a un mes.

<!-- cifras-sensibilidad:inicio -->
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
<!-- cifras-sensibilidad:fin -->

![Precio máximo del terreno en cada escenario adverso contra el precio pedido](docs/img/escenarios.png)

![Tornado: VAN del capital al precio pedido con cada variable en su valor bajo y alto](docs/img/tornado.png)

## Riesgo: cuánto creerle al precio máximo

Los escenarios mueven una variable (o las cuatro juntas) a un valor elegido, y no dicen qué tan
probable es cada uno. El Monte Carlo sortea a la vez las cinco variables de mercado y de obra que
se pueden cotizar (precio de venta, costo de obra, absorción, plazo de obra y tasa del crédito),
con correlaciones entre ellas, y devuelve una **distribución** del VAN y del precio máximo: con qué
probabilidad el capital llega a la tasa exigida, cuánto se pierde en la cola mala y qué precio del
lote deja una confianza dada. Método y validación en [`docs/metodo.md`](docs/metodo.md) §7–8.

<!-- cifras-riesgo:inicio -->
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
<!-- cifras-riesgo:fin -->

![Distribución del VAN del capital y escenarios deterministas](docs/img/riesgo_van.png)

![Abanico de la caja acumulada del capital propio](docs/img/abanico_caja.png)

![Índices de Sobol del VAN contra el puesto en el tornado](docs/img/sobol.png)

## Mapa de decisión, crédito y cascada

<!-- cifras-decision:inicio -->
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
<!-- cifras-decision:fin -->

![Mapa de decisión: precio de venta × costo de obra](docs/img/mapa_decision.png)

![Precio máximo según el crédito y su tasa, y la cola mala sobre el capital](docs/img/estructura_capital.png)

![De las ventas al precio máximo del terreno](docs/img/cascada.png)

## Límites

- **Todas las cifras son supuestos.** Muestran el orden de magnitud del método, no el mercado de
  Santa Cruz. El resultado depende sobre todo del precio de venta y del costo de obra, que son
  justamente los dos datos que hay que cotizar.
- **Imprevistos, supervisión y gastos de compra son supuestos de trabajo.** No salen de una cotización
  ni de un arancel, y mueven el precio máximo tanto como para cambiar el veredicto (ver
  [la tabla](#imprevistos-supervisión-y-gastos-de-compra)). Los imprevistos son un gasto esperado y se
  suman al rango de costo del Monte Carlo: si la cotización de obra ya los trae, hay que ponerlos en 0
  para no contarlos dos veces.
- **El costo de obra no dice si incluye IVA.** Los USD por m² son un supuesto y no separan el
  impuesto: hay que aclararlo con la constructora y con el contador antes de usar la cuenta.
- **Una unidad promedio.** Se supone que la mezcla se vende pareja. Si los departamentos de un
  dormitorio se agotan primero, el final de la venta es más lento y más caro de lo que dice el
  modelo.
- **Absorción constante.** El mismo ritmo de ventas desde la preventa hasta la última unidad, sin
  estacionalidad, sin un empujón en el lanzamiento ni una cola lenta al final.
- **Precios fijos en USD.** Sin inflación de costos durante la obra, sin subas de lista a medida que
  avanza la obra y sin riesgo cambiario.
- **El crédito es simple.** Sin comisión de apertura, sin preventa mínima antes del primer
  desembolso, sin garantías ni fideicomiso; el banco desembolsa una fracción fija de cada avance.
- **La misma tasa exigida con y sin deuda.** El crédito sube el precio máximo porque reemplaza
  capital que exige 20 % con deuda al 10 %. Pero el capital con deuda corre más riesgo y un socio
  le exigiría más: la [Recomendación](#recomendación) dice con qué tasa el crédito deja de sumar.
- **Impuestos simplificados** (ver [Datos y licencias](#datos-y-licencias)): el IUE se paga una sola
  vez al cierre y no hay IVA, crédito fiscal ni impuesto municipal a la transferencia.
- **Sin resciliaciones ni morosidad**: cada comprador paga todo a tiempo.
- **Una variable a la vez** en los quiebres y el tornado; la combinación está solo en el escenario
  pesimista. El tornado depende además del rango que se le da a cada variable (el precio y el
  costo se mueven el mismo ±10 %); los quiebres, no.
- **Las distribuciones del Monte Carlo son supuestos.** La probabilidad que sale es la de esos
  rangos y correlaciones, no la del mercado: con rangos asimétricos cambia mucho (ver
  [Riesgo](#riesgo-cuánto-creerle-al-precio-máximo)). Lo que sí no depende de ellas es el orden de
  lo que importa (precio, costo, absorción) y la forma del abanico de caja. La tasa exigida es fija
  (no se le suma una prima por riesgo según el apalancamiento) y el descuento y el inicio de la
  preventa no se sortean.
- **Sobol supone variables independientes** y, como el tornado, depende de los rangos: sirve para
  ordenar y para medir las interacciones, no reemplaza a los quiebres.
- **La TIR puede no ser única** cuando el flujo cambia de signo más de una vez (el IUE al cierre
  deja negativo el último mes). En el caso base y en los cuatro escenarios simples el VAN baja con
  la tasa entre −50 % y +60 % anual (lo prueba `tests/test_flujos.py`) y la TIR es una sola; con
  pérdidas hay que leerla con cuidado.

## Qué haría falta con datos reales

| Pieza | Fuente real |
|---|---|
| Precio de venta por tipología | Listas de edificios comparables en la zona (corredores, portales), con lo que efectivamente se cerró, no lo que se publica. Una preventa de prueba antes de comprar. |
| Absorción | Unidades vendidas por mes en edificios comparables, desde el lanzamiento; y cuánto se vende en pozo. |
| Costo de obra | Cotización de una constructora sobre el anteproyecto, idealmente a precio cerrado (suma alzada), con su plazo y multas por atraso. |
| Superficies y mezcla | Anteproyecto de arquitectura sobre el lote: m² vendibles y construidos según la norma de la zona. |
| Imprevistos y supervisión | La cotización de obra (si ya los incluye, van en 0) y el contrato de dirección o fiscalización. |
| Gastos de compra | Presupuesto del notario y del contador para la escritura, el impuesto a la transferencia, el registro y el corredor, si lo hay. |
| Proyecto y permisos | Honorarios de arquitectura e ingeniería, estudios y aranceles municipales; plazo real de aprobación. |
| Crédito constructor | Condiciones por escrito del banco: tope, tasa, preventa mínima, comisiones, cómo desembolsa y cómo se repaga. |
| Impuestos | El contador: IVA, IT, IUE, anticipos y estructura (sociedad o fideicomiso). |
| Tasa exigida | Lo que exige el capital del desarrollador o de sus socios para este riesgo. |
| Incidencia del terreno | Operaciones recientes de lotes en la zona y las ventas de lo que se construyó en ellos. |

Con eso el método es el mismo: los flujos mes a mes, el precio máximo a la tasa exigida, los
quiebres para saber qué dato verificar antes de firmar y la planilla para que otro la audite.

## Cómo reproducir

Python 3.12.

```bash
git clone https://github.com/nicolas-miranda-b/factibilidad-inmobiliaria
cd factibilidad-inmobiliaria
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
make reproducir   # build + report + export-web, menos de un minuto (el riesgo, unos 8 s por comando)
make check        # ruff, formato, mypy estricto y pytest (alrededor de un minuto: evalúa la planilla)
```

En Windows, sin `make`: `.venv\Scripts\pip install -e ".[dev]"` y después
`python -m inmobiliario build`, `report` y `export-web` (es lo que corre `make reproducir`); `make
check` son `ruff check src tests`, `ruff format --check src tests`, `mypy` y `pytest`.

| Comando | Qué escribe |
|---|---|
| `python -m inmobiliario build` | En `outputs/`: `flujos_mensuales.csv`, `escenarios.csv`, `quiebres.csv`, `tornado.csv`, `linea_base.csv`, `curva_tasa.csv`, `riesgo.csv`, `riesgo_escenarios.csv`, `abanico_caja.csv`, `sobol.csv`, `mapa_decision.csv`, `frontera.csv`, `estructura_capital.csv`, `riesgo_credito.csv`, `cascada.csv`, `resumen.json` y `evaluacion.xlsx` (la planilla con fórmulas) |
| `python -m inmobiliario report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m inmobiliario export-web` | `outputs/web/inmobiliario.json` para la página, y comprueba su forma |
| `python -m inmobiliario riesgo --replicas 50` | Nada: repite el Monte Carlo con 50.000 simulaciones (o las que se pidan) e imprime las cifras con su error, para ver si las del README ya convergieron |

Todo es determinista: el Monte Carlo y los índices de Sobol sortean con semilla fija
(`random.Random`, cuyo `random()` es el mismo en cualquier sistema) y lo sorteado se redondea a seis
decimales antes de entrar al modelo, así una diferencia en el último bit de una función matemática
entre sistemas no cambia ninguna corrida. Dos corridas seguidas dan archivos idénticos, la planilla
incluida. En Windows salen las mismas salidas y el mismo README (el repo fija el fin de línea LF en
`.gitattributes`); solo las figuras PNG cambian algunos bytes según el sistema. Para cambiar un supuesto, se edita `src/inmobiliario/config.py` y se corre
`make reproducir`: las cifras, las frases y las figuras del README se regeneran.

## Para el desarrollador de la página

La demo recalcula en el navegador el VAN, las TIR y el precio máximo del terreno con controles de
precio de venta (`precio_m2`), ritmo de ventas (`absorcion`), costo de obra (`costo_obra_m2`) y
tasa (`tasa_credito`, la del crédito; la exigida al capital es `tasa_exigida`). Para eso hay que
portar a TypeScript dos funciones de [`src/inmobiliario/flujos.py`](src/inmobiliario/flujos.py):

- `flujos(parametros)`: los pasos 1 a 11 de [`docs/metodo.md`](docs/metodo.md) §2, con listas y
  bucles. `tasa_mensual`, `curva_s`, `van`, `tir` (bisección de 100 pasos entre −5 % y +100 %
  mensual) y `_exposicion` son auxiliares de pocas líneas.
- `precio_maximo_terreno(parametros)`: la fórmula cerrada, la comprobación y la bisección de
  respaldo ([`docs/metodo.md`](docs/metodo.md) §3).

Todo lo demás (escenarios, quiebres, tornado, línea base, riesgo, Sobol, mapa, crédito y cascada)
viene calculado en
`outputs/web/inmobiliario.json`. Montos en USD; meses desde la compra del lote; tasas anuales en
fracción (0.2 = 20 %); los flujos con signo (+ entra, − sale).

```text
version:   texto
aviso:     texto                       # «todas las cifras son supuestos…», para mostrar en la página
unidades:  { moneda, horizonte, tasas, superficies: texto }
parametros: Parametros                 # los del caso base: la entrada de flujos()

Parametros: {                          # números salvo capitalizar_intereses (booleano)
  precio_terreno, superficie_lote_m2, unidades, m2_vendibles, m2_construidos, precio_m2,
  costo_obra_m2, proyecto_pct,
  imprevistos_pct, supervision_pct,    # fracción del costo de obra, con el avance (nuevos)
  gastos_compra_pct,                   # fracción del precio del terreno, en el mes 0 (nuevo)
  meses_proyecto, meses_obra, mes_inicio_preventa, absorcion,
  descuento_preventa, anticipo, cuotas_avance, comision, marketing_mes, gastos_generales_mes,
  it, iue, credito_pct, tasa_credito, capitalizar_intereses, repago_escrituras, meses_repago,
  tasa_exigida
}                                      # meses_* y mes_* y unidades son enteros

base: {
  meses: [0, 1, …, T]                  # T = mes de cierre
  flujos: {                            # una lista por serie, un valor por mes (largo T + 1)
    avance, unidades_vendidas, contratos,                       # estados, sin signo
    terreno, gastos_compra, proyecto, construccion, imprevistos, supervision,
    anticipos, cuotas, escrituras, comisiones, marketing, gastos_generales, it, iue_sin_deuda,
    flujo_proyecto,                                             # = suma de las anteriores
    desembolsos, intereses, intereses_capitalizados, intereses_pagados, repagos,
    saldo_deuda, iue,
    flujo_capital,                     # operativo + desembolsos + intereses_pagados + repagos + iue
    saldo_por_cobrar,
    cobertura                          # número | null (null sin deuda)
  }
  indicadores: {
    van, van_proyecto: número          # USD de hoy, a la tasa exigida; van es el del capital
    tir_proyecto, tir_capital: número | null   # anuales
    ingresos, costo_total, utilidad, utilidad_sobre_costo, iue, utilidad_neta: número
    exposicion_capital, exposicion_proyecto: número (USD, en positivo)
    mes_exposicion_capital, mes_exposicion_proyecto: entero
    tope_credito, deuda_maxima, intereses: número
    cobertura_minima: número | null, mes_cobertura_minima: entero | null
    unidades_preventa: número, mes_entrega, mes_ultima_venta, mes_cierre: entero
  }
  precio_maximo: { precio, sin_credito, por_m2_de_lote, incidencia_sobre_ventas, holgura: número,
                   metodo: "cerrado" | "biseccion" }
  equilibrio: { precio_m2: número, cambio_relativo: número }   # precio de venta con VAN = 0
}

escenarios: [{                         # al precio pedido; en orden: precio, absorcion, costo, tasa, pesimista
  clave, nombre: texto,
  cambios: { precio, absorcion, costo_obra: multiplicador, tasa_credito_pp: fracción que se suma },
  van: número, tir_proyecto, tir_capital: número | null,
  precio_maximo: número, metodo: texto, conviene: booleano,
  cobertura_minima: número | null, mes_cierre: entero
}]

quiebres: [{                           # del más cercano al más lejano (por |cambio_relativo|)
  variable: clave de Parametros, nombre, unidad: texto,
  sentido: -1 | 1,                     # hacia dónde empeora el VAN
  favorable: booleano,                 # true: el caso base no conviene y el quiebre es cuánto tiene que mejorar
  entera: booleano,                    # se recorre de a un mes
  base: número, quiebre, cambio, cambio_relativo: número | null,   # null: no cruza antes de limite
  limite: número
}]

tornado: [{ variable, nombre: texto, bajo, alto, van_bajo, van_alto: número }]   # de la barra más ancha

linea_base: {
  regla: texto, incidencia: número,
  ventas, precio_regla, precio_modelo, precio_pedido, diferencia: número,
  van_regla: número, tir_capital_regla, tir_proyecto_regla: número | null,
  utilidad_sobre_costo_regla: número,
  mes_cobro_medio, descuento_cobro_medio: número,   # de la variante «El tiempo»: todo firmado el mes N
  ventas_venta_inmediata: número,      # las ventas de esa variante (todo con descuento de preventa)
  absorcion_sin_descuento: número,     # el cambio del paso «absorcion» sin descuento de preventa
  tasa_sin_ventaja_del_credito: número | null,   # tasa exigida con crédito que iguala el máximo sin crédito
  cadena: [{ clave: "sin_tiempo" | "tiempo" | "absorcion" | "deuda", nombre: texto,
             precio, cambio: número }],
  curva: [{ tasa, con_credito, sin_credito, absorcion_lenta: número }]   # tasa exigida de 8 % a 30 %
}

supuestos: {
  parametros: [{ clave, nombre: texto, valor: número | booleano, unidad, rotulo: texto }],
  tipologias: [{ nombre: texto, unidades: entero, m2, precio_m2: número }],
  eficiencia, incidencia_regla: número
}

casos_prueba: [{                       # 6 casos para comprobar el port
  clave, descripcion: texto,
  parametros: Parametros,              # completos: se pasan tal cual a flujos()
  esperado: {
    van, van_proyecto: número, tir_proyecto, tir_capital: número | null,
    precio_maximo: número, metodo_precio_maximo: "cerrado" | "biseccion",
    utilidad, deuda_maxima: número, cobertura_minima: número | null, mes_cierre: entero,
    suma_flujo_proyecto, suma_flujo_capital: número
  },
  tolerancias: { usd: 0.01, tir: 1e-8 }
}]

# Claves nuevas (diciembre de 2026): las de arriba no cambiaron. Montos en USD enteros; probabilidades
# y fracciones con 4 decimales. Todo al precio pedido del terreno y a la tasa exigida.

riesgo: {                              # Monte Carlo (§ Riesgo)
  simulaciones, replicas, semilla: entero,
  variables: [{ clave, nombre: texto, relativo, entera: booleano,
                minimo, maximo,                      # triangular principal: cambio contra el caso base
                minimo_asimetrica, maximo_asimetrica: número }],   # la de la variante asimétrica
  correlaciones: [{ a, b: clave, r: número }],
  prob_van_negativo, error_prob_van_negativo: número,  # P(VAN < 0) y su error estándar
  van_medio, error_van_medio: número,
  cuantiles_van: { p05, p10, p25, p50, p75, p90, p95: número },
  confianza: [{ confianza, precio: número }],  # precio del terreno con P(VAN ≥ 0) = confianza
  prob_perdida: número,                # P(utilidad después del IUE < 0): perder plata
  valor_en_riesgo, cola: número,       # VAN del 5 % peor y su promedio
  prob_cobertura_baja: número,         # P(cobertura mínima con ventas firmadas < 1)
  exposicion: { p05 … p95 },           # capital propio máximo puesto a la vez
  histograma: { desde, ancho: número, cuentas: [entero] },   # barras del VAN
  percentiles_precio_maximo: [número × 101],   # P(VAN ≥ 0 | terreno a X) = fracción por encima de X
  escenarios: [{ clave, van, percentil, probabilidad: número, exacta: booleano }],
  variantes: { sin_correlaciones, asimetrica: { prob_van_negativo, error_prob_van_negativo, van_medio,
                                                cuantiles_van, confianza } },
  abanico: { meses: [entero], p05, p25, p50, p75, p95, base: [número] },   # caja acumulada del capital
  muestra: { variables: [clave], cambios: [[número]], van, precio_maximo: [número] }   # 400 corridas
}

sensibilidad_global: [{                # índices de Sobol del VAN, del mayor total al menor
  variable, nombre: texto, primer_orden, error_primer_orden, total, error_total: número,
  puesto_tornado: entero               # su puesto en el tornado, para comparar
}]

mapa_decision: {                       # precio de venta × costo de obra, en cambios contra el caso base
  precios, costos: [número], precio_pedido: número,
  precio_maximo, van: [[número]],      # [fila de costo][columna de precio]
  frontera: [{ costo, precio: número | null }]   # cambio de precio con VAN = 0 para cada costo
}

estructura_capital: {
  tasas, creditos: [número],           # tasa del crédito y crédito como fracción de la obra
  precio_maximo, van, exposicion: [[número]],    # [tasa][crédito]
  tasa_indiferencia: número | null,    # tasa con la que el crédito del caso no cambia el precio máximo
  riesgo: [{ credito_pct, corridas, van_medio, prob_van_negativo, valor_en_riesgo, exposicion_mediana }]
}

cascada: [{ clave, nombre: texto, valor: número }]   # suman el precio máximo del terreno

# Clave nueva (diciembre de 2026, la recomendación en tres escalones): las de arriba no cambiaron.

veredicto: {
  conviene_caso_base: booleano,        # VAN del capital ≥ 0 al precio pedido con los supuestos del caso base
  confianza_exigida: número,           # 0.8: la confianza con la que se lee la recomendación
  escalones: [{                        # en orden: equilibrio, pedido, confianza
    clave: "equilibrio" | "pedido" | "confianza",   # precio máximo del caso base, el que pide el vendedor
                                                    # y el que deja P(VAN ≥ 0) = confianza_exigida
    precio: número,                    # USD entero
    prob, prob_asimetrica: número      # P(VAN ≥ 0) pagando ese precio, con los rangos principales y asimétricos
  }]
}

# Clave nueva (diciembre de 2026): cuánto baja el precio máximo al sumar imprevistos, supervisión y gastos de compra.

costos_agregados: [{                   # en orden: sin los tres costos, y al sumarlos de a uno
  clave: "sin_costos_agregados" | "imprevistos_pct" | "supervision_pct" | "gastos_compra_pct",
  nombre: texto, precio, cambio: número   # USD enteros; el último precio es base.precio_maximo.precio
}]
```

Los valores de `base` y de los análisis están redondeados (USD a centavos, fracciones a 6
decimales); los de `casos_prueba.esperado` van sin redondear. Los seis casos recorren todos los
caminos del código: el caso base, todo vendido en preventa, intereses pagados con repago parcial,
sin crédito, la combinación pesimista (el precio máximo sale por bisección y es negativo) y la
venta solo contra entrega. `export-web` falla si el JSON no tiene esta forma, y
`tests/test_web.py` comprueba que cada clave esté documentada aquí.

## Estructura

```
src/inmobiliario/
  config.py       supuestos con nombre: proyecto, tipologías, escenarios, variables y regla
  flujos.py       el modelo: flujos(parametros) y precio_maximo_terreno (lo que se porta a TypeScript)
  sensibilidad.py escenarios adversos, quiebres y tornado
  riesgo.py       Monte Carlo: hipercubo latino, cópula gaussiana, triangulares y resúmenes
  sobol.py        índices de Sobol (Saltelli y Jansen) con su error por bloques
  decision.py     mapa precio × costo y su frontera, estructura de capital y cascada
  linea_base.py   la regla de la incidencia del terreno y la cadena tiempo, absorción, deuda
  analisis.py     el cálculo completo, en orden
  validacion.py   dos casos chicos resueltos a mano
  planilla.py     outputs/evaluacion.xlsx con fórmulas de Excel
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README
  reporte_riesgo.py las figuras y los bloques del riesgo y de la decisión
  web.py          JSON para la página y casos de prueba del port
  formato.py      cifras en español
  cli.py          python -m inmobiliario
tests/            pytest (alrededor de un minuto: evalúa la planilla de Excel en cuatro casos)
docs/             método y figuras
outputs/          resultados de make reproducir
```

## Licencia

Código bajo licencia MIT (ver [`LICENSE`](LICENSE)), © 2026 Nicolás Miranda Bastos. El caso no usa
datos de terceros: todas las cifras son supuestos.
