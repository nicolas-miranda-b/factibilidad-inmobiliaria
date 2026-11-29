# Método

Cómo calcula el modelo cada número, con las fórmulas y dónde está cada una en el código. Los
valores son los de `Parametros` y `SupuestosAnalisis` (`src/inmobiliario/config.py`).

**Todo es supuesto.** El proyecto, los precios, los costos, el crédito, los impuestos y la tasa
exigida son órdenes de magnitud para un edificio de departamentos en Santa Cruz de la Sierra, a
confirmar con el mercado. No hay datos de ningún cliente ni de ninguna empresa.

**Unidades.** Montos en USD, como se cotiza ese mercado. Tiempo en meses $t = 0, 1, \dots, T$, con
$t = 0$ la compra del lote y $T$ el mes de cierre. Los flujos de caja llevan signo (+ entra, − sale).

## 1. El producto (`config.py`)

La mezcla de tipologías (18 de 1 dormitorio, 30 de 2 y 12 de 3) se resume en tres números:

```math
U = \sum_k n_k \qquad A_v = \sum_k n_k\, a_k \qquad
p = \frac{\sum_k n_k\, a_k\, p_k}{A_v} \qquad A_c = \operatorname{round}(A_v / e)
```

con $n_k$ unidades de la tipología $k$, $a_k$ m² vendibles por unidad, $p_k$ precio de lista por
m², $e$ = 0,70 la eficiencia (m² vendibles / m² construidos). Cada venta del modelo es una
**unidad promedio** de la mezcla, con precio de lista $P = p\, A_v / U$: se supone que la mezcla se
vende pareja, sin que los departamentos chicos se agoten antes.

## 2. Los flujos mensuales (`flujos.py`, función `flujos`)

Los pasos están numerados igual que en el código. Es lo que porta la página a TypeScript: solo
listas, bucles y aritmética.

**Paso 1, calendario.** Con $m_p$ meses de proyecto y permisos, $m_o$ meses de obra, la preventa
desde el mes $N$ y una absorción de $a$ unidades por mes:

```math
F = m_p + m_o \qquad E = F + 1 \qquad
M_v = \left\lceil \frac{U}{a} - 10^{-9} \right\rceil \qquad
L = N + M_v - 1 \qquad T = \max(E, L)
```

$F$ es el último mes de obra, $E$ la entrega (las escrituras de la preventa), $L$ el mes de la
última venta y $T$ el cierre. El $10^{-9}$ evita que un error de redondeo agregue un mes cuando
$U/a$ es entero.

**Paso 2, terreno y proyecto.** El terreno $V_T$ se paga entero en el mes 0. Proyecto, estudios y
permisos ($\pi$ = 6 % del costo de obra $C = A_c\, c$, con $c$ el costo por m² construido) se
pagan parejo en los meses 1 a $m_p$:

```math
\text{terreno}_t = -V_T\,\mathbf{1}[t = 0] \qquad
\text{proyecto}_t = -\frac{\pi C}{m_p}\,\mathbf{1}[1 \le t \le m_p]
```

**Paso 3, obra en curva en S.** Avance acumulado al final del mes $t$ (un polinomio de Hermite: arranca
y termina despacio, con el ritmo máximo a mitad de obra):

```math
x_t = \min\!\left(1, \max\!\left(0, \frac{t - m_p}{m_o}\right)\right) \qquad
S_t = 3x_t^2 - 2x_t^3 \qquad
\text{construcción}_t = -C\,(S_t - S_{t-1})
```

con $S_{-1} = 0$. Como $S$ va de 0 a 1, la suma de la construcción es exactamente $-C$.

**Paso 4, ventas.** Se venden $a$ unidades por mes desde $N$; el último mes, lo que queda:

```math
v_t = \begin{cases} a & N \le t < L \\ U - (M_v - 1)\,a & t = L \\ 0 & \text{si no} \end{cases}
```

Las unidades pueden ser fraccionarias: es el valor esperado de un ritmo de ventas.

**Paso 5, cobros.** Lo firmado antes de la entrega ($s < E$) es **preventa**: lleva el descuento
$d$ y se cobra en tres partes, un anticipo $\alpha$ al firmar, cuotas $\kappa$ al ritmo del avance de
obra que falta y el saldo $1 - \alpha - \kappa$ en la escritura (mes $E$). Lo firmado desde la
entrega se cobra entero, contra entrega, en el mes de la firma:

```math
K_s = v_s P (1 - d\,\mathbf{1}[s < E])
\qquad
\text{anticipos}_s = \alpha K_s\,\mathbf{1}[s < E]
\qquad
\text{cuotas}_t = \sum_{s < t,\ s < E,\ S_s < 1} \kappa K_s\,\frac{S_t - S_{t-1}}{1 - S_s}
```

```math
\text{escrituras}_t = \mathbf{1}[t = E]\Big((1 - \alpha - \kappa)\sum_{s<E} K_s + \kappa \sum_{s<E,\ S_s = 1} K_s\Big)
+ \mathbf{1}[t \ge E]\, K_t
```

Las cuotas de una venta firmada en $s$ reparten $\kappa K_s$ en proporción a lo que avanza la obra
cada mes después de la firma: suman exactamente $\kappa K_s$. Si la obra ya terminó ($S_s = 1$,
firma en el último mes de obra), las cuotas van con la escritura. Los cobros son
$R_t = \text{anticipos}_t + \text{cuotas}_t + \text{escrituras}_t$ y suman $\sum_s K_s$.

**Paso 6, costos de venta, gastos e IT.** Comisión $\gamma$ sobre lo firmado, al firmar; marketing
$g_m$ por mes mientras quedan unidades ($N \le t \le L$); gastos generales $g_g$ por mes del 1 al
cierre; IT sobre lo cobrado:

```math
\text{comisiones}_t = -\gamma K_t \qquad
\text{marketing}_t = -g_m\,\mathbf{1}[N \le t \le L] \qquad
\text{gastos}_t = -g_g\,\mathbf{1}[1 \le t \le T] \qquad
\text{IT}_t = -\tau_{IT} R_t
```

El flujo operativo $O_t$ es la suma de los pasos 2 a 6.

**Paso 7, IUE sin deuda y flujo del proyecto.** Utilidad $U_p = \sum_t O_t$; el IUE se paga al
cierre si es positiva:

```math
\text{IUE}^{sd}_T = -\tau_{IUE}\max(0, U_p) \qquad
\text{flujo del proyecto}_t = O_t + \text{IUE}^{sd}_t
```

**Paso 8, crédito constructor.** Tope $D_{max} = \lambda C$ (con $\lambda$ = 50 %), tasa mensual
$i = r_c / 12$ (la tasa del banco es nominal anual) y vencimiento $V = \min(E + m_r, T)$. Cada mes,
con el saldo $B_{t-1}$ del mes anterior ($B_{-1} = 0$), en este orden:

```math
\begin{aligned}
I_t &= i\,B_{t-1} && \text{interés del mes} \\
I^{cap}_t &= \min\big(I_t,\ \max(0, D_{max} - B_{t-1})\big)\ \text{si se capitaliza; si no, } 0 && \text{lo que entra en el tope} \\
I^{pag}_t &= -(I_t - I^{cap}_t) && \text{el resto se paga} \\
D_t &= \min\big(\lambda\,|\text{construcción}_t|,\ \max(0, D_{max} - B_{t-1} - I^{cap}_t)\big) && \text{desembolso según avance} \\
Q_t &= \begin{cases} B_{t-1} + I^{cap}_t + D_t & t \ge V \\ \min(B_{t-1} + I^{cap}_t + D_t,\ \rho\, \text{escrituras}_t) & \text{si no} \end{cases} && \text{repago} \\
B_t &= B_{t-1} + I^{cap}_t + D_t - Q_t
\end{aligned}
```

El saldo nunca pasa el tope (los intereses capitalizados también cuentan para el tope) y en el
vencimiento, o al cierre si llega antes, se paga lo que quede: la deuda siempre se repaga entera.
$\rho$ = 100 % es la parte de cada cobro de escritura que el banco toma para repagarse.

**Paso 9, IUE con el crédito y flujo del capital propio.** Los intereses se descuentan de la
utilidad, y el desarrollador pone (o recibe) todo lo que el crédito no cubre:

```math
\text{IUE}_T = -\tau_{IUE}\max\Big(0, U_p - \sum_t I_t\Big) \qquad
\text{flujo del capital}_t = O_t + D_t + I^{pag}_t - Q_t + \text{IUE}_t
```

**Paso 10, cobertura de la deuda con ventas firmadas.**

```math
\text{por cobrar}_t = \max\Big(0, \sum_{s \le t} K_s - \sum_{s \le t} R_s\Big) \qquad
\text{cobertura}_t = \frac{\text{por cobrar}_t}{B_t} \quad (B_t > 0)
```

**Por qué no el DSCR.** El DSCR (flujo operativo / servicio de la deuda) es el indicador de un
crédito para un activo que ya renta, como un edificio de alquiler. En un crédito de desarrollo no
hay flujo operativo hasta las escrituras: lo que repaga la deuda son las ventas. Por eso el banco
mira el tope sobre el costo (*loan to cost*) y cuánto de la deuda está cubierto por ventas ya
firmadas. Con cobertura menor que 1, lo firmado no alcanza para repagar y el resto depende de
vender lo que queda. El modelo informa la cobertura mes a mes y su mínimo; el umbral que exige un
banco real (y si exige una preventa mínima antes del primer desembolso) es un dato a pedirle.

**Paso 11, indicadores.** Tasa exigida mensual, compuesta: $r_m = (1 + r)^{1/12} - 1$.

```math
\text{VAN} = \sum_{t=0}^{T} \frac{\text{flujo}_t}{(1 + r_m)^t} \qquad
\text{TIR anual} = (1 + r^*)^{12} - 1,\ \ \text{VAN}(r^*) = 0
```

- **VAN** del capital propio (el criterio de decisión) y del proyecto sin deuda, a la tasa exigida.
- **TIR** del proyecto y del capital: la tasa mensual $r^*$ se busca por bisección entre −5 % y
  +100 % mensual, 100 pasos. Si el VAN no cambia de signo en ese rango, no hay TIR (`None`). El
  flujo puede cambiar de signo más de una vez (el IUE al cierre suele dejar negativo el último
  mes), y entonces podría haber más de una TIR; el piso de −5 % mensual deja afuera la raíz
  espuria de tasas muy negativas. En los casos del README el VAN baja con la tasa en todo el rango
  de 0 % a 60 % anual (lo comprueba `tests/test_flujos.py`), así que la TIR es única ahí. Con
  pérdidas, el VAN puede no ser monótono: la TIR de esos casos se lee con cuidado.
- **Utilidad sobre costo** $= (\sum K - \text{costo total}) / \text{costo total}$, antes del IUE, con
  costo total = terreno + proyecto + obra + comisiones + marketing + gastos + IT + intereses.
- **Exposición máxima de caja**: el menor saldo acumulado $\min_t \sum_{s \le t} \text{flujo}_s$, en
  positivo, con y sin crédito: cuánto capital llega a estar puesto al mismo tiempo.
- **Deuda máxima** y **cobertura mínima** con el mes en que se dan.

## 3. Precio máximo del terreno (`flujos.py`, `precio_maximo_terreno`)

El precio máximo es el $V_T$ que deja el VAN del capital en 0 a la tasa exigida: con él, la TIR
del capital es exactamente la exigida.

**Cerrado.** El terreno se paga en el mes 0, así que cada dólar de precio baja el VAN un dólar,
menos lo que ahorra de IUE al cierre (si la utilidad es positiva, el terreno es un costo
deducible). El crédito no depende del terreno (el banco financia la obra), así que no cambia la
pendiente. Con $\delta = (1 + r_m)^{-T}$:

```math
\frac{\partial\,\text{VAN}}{\partial V_T} = -\big(1 - \tau_{IUE}\,\delta\,\mathbf{1}[\text{utilidad} > 0]\big)
\qquad\Rightarrow\qquad
V_T^* = V_T + \frac{\text{VAN}(V_T)}{1 - \tau_{IUE}\,\delta\,\mathbf{1}[\text{utilidad} > 0]}
```

**Comprobación y bisección.** Se recalcula el VAN con $V_T^*$. Si queda a menos de USD 0,01 de
cero, ese es el precio (`metodo = "cerrado"`). Si no, es porque entre $V_T$ y $V_T^*$ la utilidad
cambió de signo: el IUE deja de bajar con el precio y la recta cambia de pendiente (el VAN es
lineal por tramos, con un quiebre donde la utilidad es cero). Entonces se busca un intervalo
donde el VAN cambie de signo (el VAN siempre baja con el precio: la pendiente es negativa en los dos
tramos) y se biseca 100 veces (`metodo = "biseccion"`). Pasa en la combinación pesimista, donde
la utilidad es negativa al precio pedido y el máximo sale negativo: ni regalado el lote alcanza la
tasa exigida.

`tests/test_precio_maximo.py` comprueba que con el precio máximo el VAN da 0 (USD 0,01) y la TIR
del capital es la exigida, en el caso base, en los escenarios y en un caso que pasa por la
bisección.

**Equilibrio.** El precio de venta por m² que da VAN = 0 al precio del terreno pedido es el
quiebre del precio de venta (paso siguiente). No es lineal (el precio mueve el IUE y lo que se
repaga con cada escritura), así que se resuelve por bisección.

## 4. Escenarios, quiebres y tornado (`sensibilidad.py`)

Siempre al precio del terreno que pide el vendedor.

**Escenarios adversos** (`ESCENARIOS`): precio de venta ×0,90; absorción ×0,70 (30 % más lenta:
se venden 1,4 unidades por mes en vez de 2); costo de obra ×1,15; tasa del **crédito** +3 pp
(la tasa exigida es la vara del desarrollador, no un escenario de mercado: su efecto está en la
curva del precio máximo y en los quiebres); y las cuatro juntas. Para cada uno: VAN, TIR y precio
máximo del terreno.

**Quiebres.** Para cada variable (`VARIABLES`), el valor con que el VAN del capital cruza cero
moviéndola sola. Se recorre desde el caso base en el sentido adverso, en 60 tramos hasta un límite,
hasta el primer tramo donde el VAN pasa a negativo, y ahí se biseca 100 veces. Así se encuentra el
**primer** cruce aunque el VAN no sea monótono (la absorción, por ejemplo, cambia cuántas unidades
se venden con descuento de preventa). Las variables en meses (plazo de obra, inicio de la preventa)
se recorren de a un mes: el quiebre es el primer mes entero con VAN negativo. Se ordenan por cambio
relativo $|x^* - x_0| / x_0$, de la más cercana a la más lejana. El quiebre de la tasa exigida es,
por definición, la TIR del capital (una prueba lo comprueba).

**Tornado.** El VAN con cada variable en su valor bajo y alto: precio y costo de obra ±10 %,
absorción ±30 %, plazo de obra ±4 meses, inicio de la preventa ±3 meses, descuento de preventa
±5 pp, tasa del crédito ±3 pp y tasa exigida ±3 pp. El precio y el costo se mueven el mismo rango
para que sus barras se puedan comparar (el escenario de costo, en cambio, usa +15 %: la obra suele
pasarse más de lo que baja el precio). El ancho de cada barra depende del rango que se le da a la
variable; los quiebres no dependen de ningún rango, y por eso la recomendación se apoya en ellos.

## 5. Línea base: la incidencia del terreno (`linea_base.py`)

La regla del mercado: el terreno vale una fracción $x$ de las ventas, $V_T^{regla} = x \sum_s K_s$,
con $x$ = 15 % (un supuesto: un valor habitual para tantear lotes, a confirmar con el mercado).

Para ver de dónde sale la diferencia con el modelo, el precio máximo se arma en cuatro variantes
encadenadas; cada una cambia una sola cosa respecto de la anterior:

| Paso | Variante | Qué muestra |
|---|---|---|
| Sin costo del tiempo | tasa exigida 0 %, las 60 unidades firmadas en el mes $N$, sin crédito | el precio que deja utilidad cero |
| El tiempo | la misma venta, a la tasa exigida | cuánto pesa que el terreno se pague hoy y la venta se cobre en 2 o 3 años |
| La absorción | al ritmo del caso base | cuánto pesa vender de a poco |
| La deuda | con el crédito constructor | el precio máximo del modelo |

Las diferencias entre pasos suman la diferencia total. El orden importa (cada efecto se mide con los
anteriores ya puestos); se eligió el del tiempo de un proyecto: primero el costo del dinero, después
el ritmo de venta, al final la financiación. Además se informan:

- el **mes medio de cobro** de la variante «El tiempo» (todo firmado en el mes $N$),
  $\bar t = \sum_t t R_t / \sum_t R_t$, y su factor de descuento $(1 + r_m)^{-\bar t}$: es lo que
  explica ese paso;
- **la mezcla de precios** del paso de la absorción. Al ritmo del caso base, lo que se firma después
  de la entrega paga la lista, sin el descuento de preventa, y las ventas suben. Ese efecto va a
  favor y achica el paso; para separarlo se informa también el paso con descuento de preventa 0 en
  las dos variantes, donde las ventas son las mismas y solo cuenta el ritmo;
- **la tasa sin ventaja del crédito**: la tasa exigida al capital con crédito con la que el precio
  máximo baja al de sin crédito (bisección entre la tasa del caso y 200 %). El paso de la deuda
  supone la misma vara para el capital con y sin deuda; con deuda el capital corre más riesgo, y
  esa tasa dice cuánto más habría que exigirle para que el crédito no sume nada;
- la curva del precio máximo según la tasa exigida, con y sin crédito y con la absorción lenta.

## 6. Contraste independiente: la planilla de Excel (`planilla.py`)

`make reproducir` escribe `outputs/evaluacion.xlsx` con openpyxl. Solo los supuestos son valores
(hoja «Supuestos»); todo lo demás son **fórmulas de Excel**:

- «Supuestos»: además de los parámetros, los derivados como fórmulas (`=ROUNDUP(...)` para los
  meses de venta, `=MAX(...)` para el cierre, el tope, las tasas mensuales).
- «Flujos»: un mes por fila y un componente por columna. Las cuotas, que en Python son un bucle
  doble, en Excel son una columna auxiliar acumulada ($\sum_{s<t} K_s/(1 - S_s)$) multiplicada por
  el avance del mes: otra forma de escribir la misma regla.
- «Indicadores»: `=Flujos!AE2+NPV(r_m, Flujos!AE3:AE37)` (NPV de Excel descuenta desde el período
  1, por eso el mes 0 va aparte), `=(1+IRR(...))^12-1`, la exposición con `=MIN` de la caja
  acumulada, la cobertura mínima con `=MIN` de la columna de cobertura y el precio máximo con la
  fórmula cerrada. Al lado, el valor de Python y la diferencia.

`tests/test_planilla.py` evalúa el archivo con la librería
[`formulas`](https://pypi.org/project/formulas/) (un motor de cálculo de Excel escrito en Python,
que no comparte código con este modelo) y compara cada celda de «Flujos» con la serie de Python y
cada indicador, en el caso base y en tres casos más que recorren otros caminos (intereses pagados y
repago parcial; venta solo contra entrega; la combinación pesimista, sin IUE y con cobertura cero).
Además comprueba que cada fórmula apunte a la columna que dice su encabezado.

## 7. Figuras

Paleta categórica de orden fijo, separable con daltonismo: simulando protanopia y deuteranopia
con las matrices de Machado, Oliveira y Fernandes (2009), el peor par de vecinos queda a ΔE 11,8
(distancia en OKLab × 100; por debajo de 8 se confunden). Lo calcula `tests/test_paleta.py`.
Azul `#257de0`, naranja `#f47230`, aguamarina `#00b894`, amarillo `#f2a600` y rosa `#ee7fac`.
Como cuatro de ellos no llegan a 3:1 de contraste sobre blanco, cada figura lleva
etiquetas directas y leyenda, y el README tiene las mismas cifras en tablas. Subir y bajar (puente
y tornado) van en azul y naranja; los totales y el resultado del modelo, en azul oscuro `#0e3d7e`.
Cada eje dice su unidad.

## 8. Reproducibilidad

No hay azar: el modelo es determinista. Las figuras, los CSV, el JSON y el README salen iguales en
dos corridas seguidas. La planilla también: openpyxl guarda la hora en el zip y en
`docProps/core.xml`, y `planilla.py` la reemplaza por una fecha fija. También fija el sistema de
origen de cada entrada del zip (Unix), que si no cambia un byte entre Windows y Linux.

Entre sistemas: los CSV, el JSON, la planilla y el README salen iguales en Windows y en Linux
(`.gitattributes` fija el fin de línea LF). Las figuras PNG pueden cambiar algunos bytes; las
versionadas son las de Linux, como en la CI.
