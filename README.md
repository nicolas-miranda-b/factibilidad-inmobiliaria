# Cuánto pagar por un terreno: un edificio de departamentos en Santa Cruz

[![CI](https://github.com/nicolas-miranda-b/factibilidad-inmobiliaria/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/factibilidad-inmobiliaria/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/inmobiliario/>

Un caso de decisión, no solo una planilla: un desarrollador evalúa comprar un lote en Santa Cruz de
la Sierra (Bolivia) para un edificio de unos 60 departamentos. El modelo arma el flujo de caja mes a
mes desde la compra del lote (terreno, permisos, obra en curva en S, preventa y ventas por absorción,
comisiones, gastos, impuestos y un crédito constructor), resuelve **el precio máximo que puede pagar
por el terreno sin bajar de su retorno exigido** y dice **qué variable haría rechazar el proyecto**.
Una regla del mercado sirve de comparación y una planilla con fórmulas de Excel, de contraste.

> **Todo es supuesto.** El proyecto, la mezcla de departamentos, los precios, los costos, el
> crédito, los impuestos y la tasa exigida son órdenes de magnitud plausibles para Santa Cruz,
> **supuestos a confirmar con el mercado**, con nombre en
> [`src/inmobiliario/config.py`](src/inmobiliario/config.py). No son datos de ningún cliente ni de
> ninguna empresa, y no citan fuentes: son el punto de partida que un desarrollador reemplazaría
> con sus cotizaciones.

**Moneda y horizonte.** Todo en **USD**, como se cotiza ese mercado, con flujos **mensuales**
desde la compra del lote (mes 0) hasta el cierre; tasas anuales.

**In English.** A residual land valuation for a 60-unit apartment building in Santa Cruz de la
Sierra, Bolivia. Monthly cash flows in USD from the land purchase: permits, an S-curve construction
schedule, presales with a discount, a down payment and installments tied to construction progress,
sales at an absorption pace, commissions, overheads, simplified Bolivian taxes (IT on collections,
IUE on profit) and a construction loan drawn with progress and repaid from closings. The maximum
land price is the one at which the equity NPV at the required return is zero, solved in closed
form (the land is paid in month 0, so the NPV is linear in it) with a bisection fallback when the
profit tax kink breaks linearity. Adverse scenarios, tipping points, a tornado and the market rule
of thumb test the answer; an Excel workbook written with live formulas reproduces it cell by cell.
`make reproducir` regenerates every number, sentence and figure below. Every input is an assumption.

<!-- cifras-ingles:inicio -->
**Answer** (every figure is an assumption; USD, monthly cash flows): pay at most **about USD 820,000** for the lot (USD 820,667 under these assumptions; USD 513 per m² of land, 13.4 % of sales), the price at which the developer's equity earns exactly its 20 % hurdle. At the seller's asking price (USD 650,000) the equity NPV is USD 145,598, the equity IRR 26.8 % and the unlevered project IRR 20.5 %, with peak equity of USD 1,190,598. The deal is rejected if sale prices drop 4.9 % or construction costs rise 7.2 %; 3 of the 4 single adverse scenarios turn the NPV negative. The market rule of thumb (land = 15 % of sales) would pay USD 921,525, USD 100,858 more than the model: it ignores the time between paying for the land and collecting the sales, the absorption pace and the construction loan. An Excel workbook written with live formulas (`=NPV`, `=IRR`) reproduces the model cell by cell.
<!-- cifras-ingles:fin -->

## La pregunta

El dueño de un lote en un barrio residencial pide un precio. El desarrollador puede levantar ahí
un edificio de 60 departamentos y quiere saber dos cosas antes de ofertar:

1. **¿Cuánto es lo máximo que puede pagar** sin que su capital rinda menos que lo que exige?
2. **¿Qué tendría que pasar para que el proyecto no convenga?** El terreno es un residuo: lo que
   queda de las ventas después de la obra, los costos, los impuestos y el retorno del capital. Un
   cambio chico en el precio de venta o en el costo de obra mueve mucho lo que vale el lote.

## Recomendación

<!-- cifras:inicio -->
Montos en **USD**, flujos **mensuales** desde la compra del lote (mes 0), tasas anuales. **Todas las cifras son supuestos** (proyecto, precios, costos, crédito e impuestos), a confirmar con el mercado: no son datos de ningún cliente ni de ninguna empresa.

**Pagar como máximo unos USD 820 mil por el lote** (USD 820.667 con estos supuestos; USD 513 por m² de lote; 13,4 % de las ventas). Con ese precio el capital propio rinde exactamente la tasa exigida de 20 % anual: el VAN del capital da 0. Es una cifra tan firme como sus supuestos: con uno solo de los 4 escenarios adversos, el máximo queda entre USD 460 mil (costo de obra +15 %) y USD 790 mil (tasa del crédito +3 pp).

**Al precio que pide el vendedor, USD 650.000, conviene.** El VAN del capital a 20 % es USD 145.598; la TIR del capital propio, 26,8 %, y la del proyecto sin deuda, 20,5 %; la utilidad sobre costo, 21,5 %. La holgura es de USD 170.667 (26,3 % sobre el pedido). Sin el crédito constructor el máximo sería USD 669.640, apenas por encima del pedido. Esa diferencia supone que al capital se le exige el mismo 20 % con deuda que sin ella. Con deuda corre más riesgo: si se le exigiera 26,0 %, el crédito ya no sumaría nada, y al precio pedido seguiría conviniendo (la TIR del capital es 26,8 %).

**Qué lo haría rechazar.** Moviendo una variable a la vez, el VAN cruza cero si el precio de venta baja 4,9 % (a USD 1.336 por m², el precio de equilibrio, en vez de USD 1.405) o si la obra cuesta 7,2 % más (USD 515 por m² en vez de USD 480). Son los quiebres más cercanos (tabla completa en [Sensibilidad](#sensibilidad)). 3 de los 4 escenarios adversos, solos, lo hacen rechazar (todos menos el de tasa del crédito +3 pp); con los cuatro juntos el precio máximo es −USD 145.523 (ni regalado alcanza la tasa exigida).

**Antes de firmar, conviene cerrar el precio de venta (con la lista de edificios comparables o una preventa de prueba) y el costo de obra (con un contrato a precio cerrado con la constructora).** La regla del mercado (el terreno vale el 15 % de las ventas) diría USD 921.525: USD 100.858 más que el modelo (ver [Línea base](#línea-base-la-incidencia-del-terreno)).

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
<!-- cifras:fin -->

![Precio máximo del terreno según la tasa exigida, con y sin crédito y con absorción lenta](docs/img/precio_tasa.png)

Cada curva es el precio del terreno con el que el capital rinde exactamente la tasa del eje. Donde
la curva azul cruza el precio pedido está la TIR del capital al precio pedido; donde cruza la
tasa exigida, el precio máximo.

## Recorrido de 3 minutos

1. **La respuesta (30 s).** Los dos primeros párrafos de [Recomendación](#recomendación): el precio
   máximo y si conviene al precio que pide el vendedor.
2. **De dónde sale la plata (45 s).** La figura de flujos (`docs/img/flujos.png`): cuánto capital
   pone el desarrollador antes de cobrar las escrituras y cuándo lo recupera.
3. **Qué lo haría rechazar (45 s).** La tabla de quiebres y el tornado en
   [Sensibilidad](#sensibilidad): qué variable, sola, deja el VAN en cero y cuánto tiene que moverse.
4. **Por qué no alcanza la regla (30 s).** El puente de [Línea base](#línea-base-la-incidencia-del-terreno)
   (`docs/img/linea_base.png`): el tiempo, la absorción y la deuda.
5. **Cuánto creerle a la cuenta (30 s).** [Validación](#validación): dos casos a mano y una
   planilla con fórmulas de Excel que da lo mismo, celda por celda.

## Datos y licencias

No hay datos de terceros: todas las cifras son **supuestos** con nombre en `config.py`
(`Parametros`, `TIPOLOGIAS`, `SupuestosAnalisis`). Cada uno lleva su rótulo: **supuesto a
confirmar con el mercado** (lo que un desarrollador cotiza: precios, costos, plazos, crédito),
**simplificación** (los impuestos) o **decisión del desarrollador** (la tasa exigida).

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
2. **El calendario.** Mes 0: se paga el terreno, al contado. Meses 1 a 6: proyecto y permisos. Obra
   en 24 meses según una curva en S ($3x^2 - 2x^3$: arranca y termina despacio). Entrega al mes
   siguiente del fin de obra.
3. **Las ventas.** Preventa desde el mes 6 a un ritmo fijo de unidades por mes (la absorción),
   con descuento sobre la lista. Lo que se firma antes de la entrega paga un anticipo al firmar,
   cuotas al ritmo del avance de obra que falta y el saldo en la escritura; lo que se firma después,
   todo contra entrega.
4. **Los costos.** Proyecto y permisos, construcción según el avance, comisiones al firmar,
   marketing mientras quedan unidades, gastos generales hasta el cierre, IT sobre lo cobrado e IUE
   al cierre.
5. **El crédito constructor.** El banco desembolsa la mitad de cada avance de obra hasta un tope
   del 50 % del costo de obra (los intereses capitalizados también cuentan para el tope), cobra
   10 % anual y se repaga con cada escritura; a los 12 meses de la entrega, o al cierre, se paga lo
   que quede.
6. **Los indicadores.** VAN del capital propio (con el crédito) a la tasa exigida, que es el
   criterio de decisión; VAN y TIR del proyecto sin deuda; TIR del capital; utilidad sobre costo;
   exposición máxima de caja con y sin crédito; deuda máxima y cobertura.
7. **El precio máximo del terreno.** El que deja el VAN del capital en cero a la tasa exigida.
   Como el terreno se paga en el mes 0, el VAN es una recta en su precio, con pendiente
   $-(1 - \text{IUE}\cdot(1+r)^{-T})$: cada dólar de terreno cuesta un dólar hoy y ahorra 25 % de
   IUE al cierre. El precio sale cerrado y se comprueba recalculando; si la utilidad cambia de
   signo en el camino (el IUE deja de bajar con el precio y la recta se quiebra), se biseca.
8. **Sensibilidad.** Escenarios adversos, quiebres de cada variable y un tornado, siempre al precio
   que pide el vendedor.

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
<!-- cifras-linea-base:fin -->

![Del precio sin costo del tiempo al precio máximo del modelo, paso a paso](docs/img/linea_base.png)

## Validación

Tres comprobaciones, todas en `make check`:

- **Dos casos chicos resueltos a mano** ([`validacion.py`](src/inmobiliario/validacion.py)): uno
  con una sola venta, de TIR exacta, y otro con todos los componentes (preventa, cuotas por avance,
  crédito que toca el tope, IT e IUE), con cada flujo de cada mes calculado a mano.
- **Una planilla con fórmulas de Excel** como contraste independiente (abajo).
- **Propiedades**: la suma de los flujos cuadra con los totales de ingresos y costos; la deuda
  nunca pasa el tope y se repaga entera; el VAN baja si sube la tasa; con el precio máximo el VAN
  da 0 y la TIR del capital es la exigida; en cada quiebre el VAN cruza cero y es el primer cruce;
  dos corridas dan archivos idénticos.

<!-- cifras-validacion:inicio -->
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
<!-- cifras-validacion:fin -->

## Sensibilidad

Siempre **al precio que pide el vendedor**. Los escenarios mueven lo que más suele fallar en un
proyecto: el precio de venta (−10 %), el ritmo de ventas (absorción 30 % más lenta), el costo de
obra (+15 %) y la tasa del crédito (+3 pp), cada uno solo y los cuatro juntos. La tasa exigida no
es un escenario: es la vara del desarrollador (su efecto está en la curva de la
[Recomendación](#recomendación) y en los quiebres).

Los **quiebres** dicen cuánto tiene que moverse cada variable, sola, para que el VAN del capital
cruce cero. Se buscan recorriendo la variable en el sentido adverso hasta el primer cruce y
bisecando ahí: el VAN no es lineal en el precio de venta, la absorción o los plazos (mueven el
calendario, el crédito y el IUE). Las variables en meses se recorren de a un mes.

<!-- cifras-sensibilidad:inicio -->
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
<!-- cifras-sensibilidad:fin -->

![Precio máximo del terreno en cada escenario adverso contra el precio pedido](docs/img/escenarios.png)

![Tornado: VAN del capital al precio pedido con cada variable en su valor bajo y alto](docs/img/tornado.png)

## Límites

- **Todas las cifras son supuestos.** Muestran el orden de magnitud del método, no el mercado de
  Santa Cruz. El resultado depende sobre todo del precio de venta y del costo de obra, que son
  justamente los dos datos que hay que cotizar.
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
make reproducir   # build + report + export-web, unos 10 segundos
make check        # ruff, formato, mypy estricto y pytest (unos 40 s: evalúa la planilla de Excel)
```

En Windows, sin `make`: `.venv\Scripts\pip install -e ".[dev]"` y después
`python -m inmobiliario build`, `report` y `export-web` (es lo que corre `make reproducir`); `make
check` son `ruff check src tests`, `ruff format --check src tests`, `mypy` y `pytest`.

| Comando | Qué escribe |
|---|---|
| `python -m inmobiliario build` | En `outputs/`: `flujos_mensuales.csv`, `escenarios.csv`, `quiebres.csv`, `tornado.csv`, `linea_base.csv`, `curva_tasa.csv`, `resumen.json` y `evaluacion.xlsx` (la planilla con fórmulas) |
| `python -m inmobiliario report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m inmobiliario export-web` | `outputs/web/inmobiliario.json` para la página, y comprueba su forma |

Todo es determinista (no hay azar): dos corridas seguidas dan archivos idénticos, la planilla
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

Todo lo demás (escenarios, quiebres, tornado, línea base) viene calculado en
`outputs/web/inmobiliario.json`. Montos en USD; meses desde la compra del lote; tasas anuales en
fracción (0.2 = 20 %); los flujos con signo (+ entra, − sale).

```text
version:   texto
aviso:     texto                       # «todas las cifras son supuestos…», para mostrar en la página
unidades:  { moneda, horizonte, tasas, superficies: texto }
parametros: Parametros                 # los del caso base: la entrada de flujos()

Parametros: {                          # números salvo capitalizar_intereses (booleano)
  precio_terreno, superficie_lote_m2, unidades, m2_vendibles, m2_construidos, precio_m2,
  costo_obra_m2, proyecto_pct, meses_proyecto, meses_obra, mes_inicio_preventa, absorcion,
  descuento_preventa, anticipo, cuotas_avance, comision, marketing_mes, gastos_generales_mes,
  it, iue, credito_pct, tasa_credito, capitalizar_intereses, repago_escrituras, meses_repago,
  tasa_exigida
}                                      # meses_* y mes_* y unidades son enteros

base: {
  meses: [0, 1, …, T]                  # T = mes de cierre
  flujos: {                            # una lista por serie, un valor por mes (largo T + 1)
    avance, unidades_vendidas, contratos,                       # estados, sin signo
    terreno, proyecto, construccion, anticipos, cuotas, escrituras,
    comisiones, marketing, gastos_generales, it, iue_sin_deuda,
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
  linea_base.py   la regla de la incidencia del terreno y la cadena tiempo, absorción, deuda
  analisis.py     el cálculo completo, en orden
  validacion.py   dos casos chicos resueltos a mano
  planilla.py     outputs/evaluacion.xlsx con fórmulas de Excel
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README
  web.py          JSON para la página y casos de prueba del port
  formato.py      cifras en español
  cli.py          python -m inmobiliario
tests/            pytest (unos 40 segundos: evalúa la planilla de Excel en cuatro casos)
docs/             método y figuras
outputs/          resultados de make reproducir
```

## Licencia

Código bajo licencia MIT (ver [`LICENSE`](LICENSE)), © 2026 Nicolás Miranda Bastos. El caso no usa
datos de terceros: todas las cifras son supuestos.
