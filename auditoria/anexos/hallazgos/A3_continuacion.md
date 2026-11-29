# Continuación del auditor A3 · Versión 1 (scoring/dividendo.py, sección 3 de METODOS_5_VERSIONES.md)

Datos: los del repo (entradas con `hoy` = 2026-11-10; estimaciones del 2026-11-11). Scripts y salidas en `SCR/trabajo/A3b/`. Control: el recálculo de la versión 1 da idéntico al de `auditoria/resultado_5_versiones.json` en las 158 empresas (`b_check.py`); las categorías dan 2/5/14/60/77 (SSD 1/9/48/70/30), como dice A3-10.

## Qué estaba pendiente y qué hice

- Re-verifiqué con scripts propios los números de A3-01, A3-02, A3-06, A3-07 y A3-08 (`b_reverif.py`): se reproducen exactos, salvo el conteo de A3-06 (ver correcciones).
- El primer auditor dejó scripts escritos después de su informe (`a3_p1c.py`, `a3_p1d.py`, `a3_orden.py`, `a3_p2b.py`) cuyos resultados nunca entraron en los hallazgos: los rehice en `b_lote2.py`, `b_lote3.py` y `b_p2.py` (payout de ganancias con dos definiciones, FFO de los REIT, bancos, años con suba con huecos, bordes, posible caníbal, cobertura con el mismo período, cociente de deuda de Yahoo, orden contra SSD).
- Medí los dos efectos que figuraban como «no llegué a medir»: cobertura con períodos distintos y «posible caníbal».
- Revisé lo que estaba como «no verificable» y se podía ver con el material: cómo se arma la mediana de rendimiento de la alarma (`data/fetcher.py`), por qué el cociente de ERIC de 2023 es negativo, la estimación de los analistas de GILD, MOS y MRK, y la tendencia (pilar 5) empresa por empresa.
- Encontré la causa de casi todos los datos «viejos» de deuda de A3-04 (Yahoo deja vacía la deuda neta cuando es negativa): A3-11.
- Sumé la correlación de orden (Spearman) para el punto 11.

## Hallazgos nuevos

### A3-11 · La regla «caja neta: 9» no se aplica nunca: Yahoo no informa la deuda neta cuando es negativa
- Versión(es): 1
- Dónde: METODOS 3.3 («Deuda neta ÷ EBITDA … Caja neta: 9»; «Con deuda neta negativa cuenta 0») · `scoring/dividendo.py`, `calcular`, líneas 589-607 (`nd_u = ultimo(s[ND])[0]`, `if nd_u is not None and nd_u <= 0` → 9) · `data/yahoo_extra.py`, `ESTADOS`, línea 360 (la fila «Deuda neta» es el campo «Net Debt» de Yahoo) y línea 582 (el cociente «Deuda neta / EBITDA» se arma con esa fila)
- Tipo: problema de datos (el código hace lo que dice el método, pero el dato que necesita la regla no llega nunca)
- Gravedad: media
- Evidencia (`trabajo/A3b/b_deuda_neta.py`, `b_caja_neta2.py`): (a) en los 618 años con «Deuda neta» de Yahoo de las empresas que no son bancos, **ninguno es ≤ 0**; en los 87 años donde falta, 65 tienen deuda total − caja ≤ 0 y casi todos los demás dan negativo si se restan los alquileres (la «Net Debt» de Yahoo coincide con deuda total − alquileres − caja: mediana del cociente 1,000, ±2 % en 379 de 618 años). O sea: Yahoo deja la celda vacía justo cuando hay caja neta. Por eso la variable «caja neta» se da en **0 de las 158** empresas. (b) Consecuencias: 9 empresas sin ninguna de las dos variables de deuda (ACN, ASML, COST, GRMN, LRCX, NVS, ROST, TJX, TSM; el pilar 2 queda solo con la cobertura, y GRMN, sin cobertura en la versión 1, queda sin pilar 2); y 14 empresas se juzgan con la última deuda neta *positiva* guardada, de años anteriores, aunque el último balance muestre caja neta (AEM, AMAT, B, ERIC, KGC, MU, NEM, PAAS, SNA, SONY) o más deuda (GSK, SHEL, SIEGY). Esto amplía A3-04: la causa de casi todos los datos «viejos» de deuda es esta celda vacía. (c) Novartis (NVS) no tiene «Net Debt» en ningún año aunque su deuda neta es positiva y grande (deuda total 48.310 millones − caja 8.970 = 39.300 millones a 12 meses): hoy no se le mide la deuda.
- Efecto medido (variante: si falta la deuda neta de Yahoo en el último balance, se usa deuda total − alquileres − caja de ese balance, la misma definición de Yahoo): cambian **5 puntajes y 2 categorías**: ERIC 74→82 (hoy saca 0 de 9 por un cociente negativo de 2023; su último balance tiene 23.400 millones de coronas de caja neta), GSK 82→78 (su deuda creció en 2026: 1,32 → 2,15 veces el EBITDA), NVS 87→83 (deuda 1,7 veces el EBITDA, 7 de 9; deuda ÷ capital 50 %, 2 de 4), GRMN 93→95, SIEGY 82→84. En las otras 9 con caja neta no cambia nada porque ya sacaban 9 de 9 con la deuda vieja chica o porque la cobertura sola ya les daba 25 de 25. Ojo: el arreglo necesita control, porque en Honda la «Deuda total» de 2026 trae solo la de corto plazo (4.915 mil millones de yenes, falta la de largo plazo) y daría una caja neta falsa (en Honda no cambia el puntaje porque tiene tope de 20).
- Qué propondría (decide Guille; es arreglo de datos, no de método): (1) calcular la deuda neta propia del último balance (deuda total − caja, con o sin alquileres, a definir) cuando Yahoo la deja vacía, solo si están la deuda de corto y la de largo plazo: aplica la regla tal como está escrita; contra: hay que elegir si los alquileres son deuda (con alquileres cambian 27 puntajes y 4 categorías, sin alquileres 5 y 2), (2) dejarlo como está y escribir en 3.3 que con caja neta las dos variables de deuda no cuentan: más simple, pero deja a NVS sin medir la deuda y a ERIC con 0 de 9.


### A3-12 · Bancos y seguros: el supersector les resta siempre, y pesa más que en el resto (5 de 11 puntos del pilar 4)
- Versión(es): 1
- Dónde: METODOS 3.5 (supersector: «bancos y seguros» = Cíclico = 0; flujo libre negativo «no en utilities ni bancos») · `scoring/dividendo.py`, `calcular`, líneas 628-635 · solapa Detalle_V1, las 15 de «Bancos y seguros»
- Tipo: inconsistencia del método (el código hace lo que dice 3.5; es el efecto combinado de dos reglas)
- Gravedad: media
- Evidencia (`trabajo/A3b/b_lote2.py`): en los bancos el pilar 4 tiene solo dos variables (años con suba 6 + supersector 5 = 11) y el supersector da 0 a los 15. El pilar 4 de un banco nunca pasa de 6 ÷ 11 × 15 = **8,2 de 15**; en las demás empresas el supersector pesa 5 de 15. Además el pilar 1 de los bancos es una sola variable llevada a 35 y **13 de los 15 sacan 35 de 35** (payout de 13 % a 42 %; solo AEG 21 y BX 0): el pilar 1 casi no separa bancos entre sí y el pilar 4 los castiga en bloque.
- Efecto medido: sacando el supersector solo en bancos cambian **15 puntajes y 2 categorías** (IBKR 74→83, BAC 79→85; JPM, MS, USB, BNY y TRV 82→91). El sesgo contra SSD sube de +8,9 a +9,6: hoy esta regla «acerca» a SSD por casualidad (el sesgo de los bancos, +8,8, es igual al de todas).
- Qué propondría (decide Guille): (1) dejarlo: simple y fiel a Morningstar, pero el castigo extra a los bancos sale de cómo se reparte el pilar, no de una decisión; (2) en bancos, calcular el pilar 4 sobre 15 como en el resto (supersector 5 de 15): mismo castigo para todas las cíclicas; (3) darle a los bancos una variable propia de solidez (por ejemplo el CET1, que ya usan las versiones 2 y 3): mide algo del banco, pero es un cambio de método más grande. Ninguna se debería elegir por acercarse a SSD.

### A3-13 · Payout de ganancias con dos definiciones según la moneda de los estados
- Versión(es): 1
- Dónde: METODOS 3.2 (dólares: dividendo anual por acción ÷ ganancia por acción; otra moneda: dividendos pagados ÷ resultado neto) y 2.2.3 · `scoring/dividendo.py`, `payout_ganancias`, líneas 488-501
- Tipo: inconsistencia del método (está escrito así; la razón, no mezclar monedas, es buena)
- Gravedad: media
- Evidencia (`b_lote2.py`): son dos medidas distintas. La de dólares usa el dividendo anual de hoy (del cache, sin extraordinarios); la de otra moneda, lo que efectivamente pagó en el período (con extraordinarios). En las 94 empresas en dólares que tienen las dos, la diferencia mediana es chica (+1 punto de payout), pero el puntaje cambia en 12: BHP 102 % contra 69 % (0 contra 9 de 15), SCCO 70 % contra 48 %, PCAR 27 % contra 53 % (paga extraordinarios grandes: 3,00 en diciembre de 2024 y 1,40 en diciembre de 2025).
- Efecto medido: con «pagados ÷ resultado neto» para todas cambian **14 puntajes y 3 categorías** (BHP 58→68, TXN 78→82, LVS 63→60). Concordancia con SSD igual (35,4 %).
- Qué propondría: (1) dejarlo y aclarar en 3.2 que no es la misma medida; (2) «pagados ÷ resultado neto» para todas: una sola definición y sin problema de monedas, pero mira el pasado (con extraordinarios) y no el dividendo de hoy; (3) «dividendo anual ÷ ganancia por acción» para todas, con la ganancia pasada a dólares por ADR (como las versiones 2 y 3 desde la v1.5.79): mismo criterio para todas, pero depende de la conversión.

### A3-14 · Tendencia: con estimación del año en curso negativa se usa el cálculo de 3 años contra una pérdida
- Versión(es): 1
- Dónde: METODOS 3.6 · `scoring/dividendo.py`, `calcular`, líneas 637-652
- Tipo: duda de interpretación (borde no previsto en el método)
- Gravedad: baja
- Evidencia (`b_lote3.py`; `data/estimaciones_analistas.json`): la tendencia usa «estimación del próximo año ÷ la del año en curso − 1» solo si la del año en curso es positiva; si no, compara la ganancia de 12 meses con la de 3 años antes. En GILD (estimación 2026 −0,98; 2027 +10,12) y MOS (−0,06 y +1,44) los analistas esperan recuperación, pero el código compara la pérdida de 12 meses con la ganancia de 3 años antes: −170 % y −201 %, 0 de 5. Son las 2 únicas de 158 con la regla de 3 años (155 usan analistas, 1 sin dato); del total, 133 sacan 5 de 5.
- Efecto medido: no lo corrí como variante porque requiere una regla nueva; como máximo, 5 puntos en GILD y en MOS.
- Qué propondría: escribir qué pasa con estimación negativa (por ejemplo, 5 si la del próximo año es positiva y 0 si las dos son negativas). Cambio chico; decide Guille.

### A3-15 · «Posible caníbal»: suma 3 o 4 puntos a 10 empresas y tiene un escalón en la cobertura de 10 puntos
- Versión(es): 1
- Dónde: METODOS 3.3 · `scoring/dividendo.py`, `calcular`, líneas 599-607
- Tipo: regla sin respaldo medido (decisión de método)
- Gravedad: baja
- Evidencia (`b_p2.py`): la regla saca la variable deuda ÷ capital (4) a ABBV, BKNG, CAH, CL, DELL, HPQ, MCD, MO, PM y SBUX (patrimonio negativo o cociente ≥ 90 %, cobertura A o mejor); el pilar 2 se reparte entre cobertura y deuda, y CAH y BKNG quedan con 25 de 25 con patrimonio negativo. LVS (103 %) y PBI (207 %) están igual pero con cobertura A− (8 puntos): a ellas la variable les cuenta 0 de 4. Una cobertura de 4,25 contra 4,24 decide si la variable sale o vale 0.
- Efecto medido: sin la regla cambian **10 puntajes (−3 o −4) y 1 categoría** (ABBV 81→78).
- Qué propondría: (1) dejarla: recomprar acciones con deuda no es por sí solo riesgo si la cobertura es buena; (2) que la variable valga la mitad (2 de 4) en vez de salir: sin escalón; (3) sacarla: más simple. Efecto chico en cualquier caso.

### A3-16 · Pilar 4 con muy pocos años: 41 empresas con 4 años de flujo libre y 18 con 3 comparaciones de ganancia
- Versión(es): 1
- Dónde: METODOS 3.5 («en los últimos 12»; «hasta 12 comparaciones … (3 o más)») · `scoring/dividendo.py`, líneas 623-635
- Tipo: problema de datos
- Gravedad: baja
- Evidencia (`b_lote2.py`): años de flujo libre usados: 12 en 47 empresas, 10-11 en 37, **4 en 41**; comparaciones de ganancia por acción: 12 en 88, **3 en 18**. «Ningún año negativo» da 4 de 4 igual con 4 años que con 12, y «3 subas de 3» da 6 de 6 igual que 12 de 12. Además, en 6 empresas se comparan años no seguidos porque falta uno en el medio (AAP, AVY, JNJ, NGG, SNA, TM); comparando solo años seguidos cambia 1 puntaje (AVY 80→78).
- Efecto medido: el de los huecos, 1 puntaje; el de los pocos años no se puede medir sin los años que faltan.
- Qué propondría: un mínimo de años para dar el máximo (por ejemplo 8), o que sin ese mínimo la variable no cuente. Decide Guille.

## Correcciones y complementos a hallazgos existentes

### A3-06 (redondeo) · corrección del conteo
El código no redondea siempre «al par»: 6 de los 43 totales en ,5 llegan con ruido de punto flotante (`b_redondeo.py`). TM da 54,50000000000001 y queda en **55** (al par serían 54); KOF, ORCL y RIO dan 56,49999999999999 y quedan en 56. Con ,5 hacia arriba (sacando antes el ruido, como ya hace `capa` de la 3.1/3.2 con `round(round(tot, 6))`) cambian **24 puntajes, no 21** (faltaban KOF, ORCL y RIO, que pasarían a 57) y siguen siendo **2 categorías** (AVY y NUE, 80→81). Sea cual sea la regla elegida, conviene limpiar el ruido antes de redondear.

### A3-04 (datos viejos) · la causa y una advertencia sobre el arreglo propuesto
(a) Casi todos los datos de deuda «viejos» vienen de que Yahoo deja vacía la deuda neta cuando es negativa (A3-11): en AEM, AMAT, B, ERIC, KGC, MU, NEM, PAAS, SNA y SONY el último balance tiene caja neta. El arreglo de A3-04 («nada más viejo»: devolver vacío) las dejaría **sin dato**, cuando lo fiel al método es darles «caja neta: 9». En ERIC el resultado coincide (74→82 con las dos), pero por razones distintas. (b) El cociente negativo de ERIC de 2023 (−1,31) sale de un EBITDA de Yahoo de **−8.900 millones de coronas con resultado operativo de +11.980 millones** el mismo año: un EBITDA menor que el resultado operativo es incoherente (dato de Yahoo); queda resuelto el punto de «no verificable». (c) IBKR figura entre los casos de A3-04, pero es de «Bancos y seguros», que no usa el pilar 2: sin efecto.

### A3-01 (el mejor de dos) · lo de GILD, MRK y MOS ya se puede ver en parte
En `data/estimaciones_analistas.json` los analistas también esperan para el año en curso mucho menos que el último año fiscal: GILD −0,98 (12 meses −3,16; año 2025 6,78), MOS −0,06 (12 meses −3,54; 2025 1,70) y MRK 2,78 (12 meses 0,97; 2025 7,28). La versión 1 juzga el payout de ganancias con el año 2025, que nadie espera repetir este año. No prueba si es un cargo de una sola vez (no hay detalle trimestral: el paquete de Yahoo guarda solo 12 meses y años), pero debilita el argumento de que «el mejor de dos» solo saltea un trimestre raro.

### A3-07 (alarma de rendimiento) · el mecanismo empresa por empresa y la mediana
- La mediana de 5 años sale de `data/fetcher.py`, `_calc_divy_history` (líneas 777-802): suma de dividendos de cada año calendario ÷ precio de ese año, entre el año del último precio − 4 y el año del último precio. **El año en curso entra con los pagos hechos hasta la fecha** y una empresa con poca historia entra con su primer año incompleto, lo que baja la mediana. Esto resuelve el «no verificable» de A3-07.
- NVDA: subió su pago trimestral de 0,01 a **0,25 dólares** en junio de 2026 (`data/historico/dividendos.json`): la alarma salta solo por la suba del dividendo, no por caída del precio. TMUS: pagó por primera vez a fines de 2023, tiene 3 años en la mediana (0,84 %, 1,37 %, 1,85 %) y subió de 0,88 a 1,02 por trimestre. NKE (0,40 → 0,41) y NVO: el rendimiento subió por caída del precio, que es lo que la regla busca. PCAR: el rendimiento actual del cache (2,69 %) no es dividendo anual ÷ precio (1,40 ÷ 104,34 = 1,34 %), parece incluir los extraordinarios; dudoso.
- O sea, de las 5 alarmas, 2 son «trampa» en el sentido buscado (NKE, NVO), 2 son subas del dividendo (NVDA, TMUS) y 1 es dudosa (PCAR).

### A3-09 (reglas sin uso) · dos más que no se usan hoy
- La regla del pilar 3 «si no se puede medir en su moneda, años pagando» no se aplica a ninguna: las 158 tienen historial medible (141 en dólares, 16 en moneda local, 1 convertido; `fuente_historial`).
- El FFO de los REIT: «el mejor de 12 meses y último año» no cambia nada hoy (con el menor, los 3 REIT dan igual).

### Efectos que el primer auditor no llegó a medir
- Cobertura de intereses con períodos distintos (10 empresas: AAPL, ASML, CEG, CRM, DELL, LLY, NEE, NVDA, ROST, TJX; `b_p2.py`): METODOS 3.3 lo permite («dato de 12 meses o último año de cada uno»). Con el mismo período cambia **1 puntaje** (DELL 79→76: 14.547 millones de resultado de 12 meses ÷ 1.560 de intereses del año fiscal daba 9,3 veces, AAA; con el mismo año da 5,4, A). Sin cambio de categoría.
- «Posible caníbal»: ver A3-15 (10 puntajes, 1 categoría).
- Bordes con el redondeo a 2 decimales (3.1): solo 3 valores caen justo en un corte después de redondear (CSCO 0,997 → 1,00; UL 2,004 → 2,00; VOD 1,999 → 2,00); con el valor sin redondear cambia 1 puntaje (UL 86→84). Es la regla escrita; sin hallazgo.

### A3-10 y punto 11 · la versión 1 es la que peor ordena
La correlación de orden con SSD (Spearman, 1 = mismo orden; `b_lote3.py` sobre `resultado_5_versiones.json`) da: versión 1 **0,574**, versión 2 0,628, versión 3 0,603, 3.1 0,675, 3.2 0,696. La frase del primer auditor «entre las tres versiones programadas es la más cercana a SSD en las tres medidas» es cierta para misma categoría, ±1 categoría y diferencia media, pero **en orden la versión 1 es la más lejana de las cinco**: se parece a SSD en el nivel de las categorías más que en quién va arriba de quién.

## Complementos a los aportes para los puntos pendientes

### Punto 11 (con qué versión seguir), desde la versión 1
- Sumar a las debilidades: peor orden contra SSD (Spearman 0,574, la más baja de las cinco); una regla escrita que no se aplica nunca por falta del dato (caja neta, A3-11) y una empresa grande sin medir la deuda (NVS); bancos castigados en bloque por cómo se reparte el pilar 4 (A3-12); payout de ganancias que no es la misma medida en todas (A3-13).
- Sumar a las fortalezas: los arreglos pendientes son casi todos de datos y chicos (A3-11: 5 puntajes y 2 categorías; A3-06 corregido: 24 puntajes de 1 punto y 2 categorías; cobertura con el mismo período: 1 puntaje). La versión 1 no tiene frenos que hundan el puntaje por un dato malo.
- Si Guille sigue con otra versión, dos lecciones de la 1 sirven para todas: completar la caja neta cuando Yahoo deja la celda vacía (la deuda neta ÷ EBITDA de las versiones 2 y 3 lee los mismos estados; no lo revisé en ellas, es área de A5) y limpiar el ruido de punto flotante antes de redondear.

### Punto 9 (trampa de rendimiento)
La alarma de la versión 1 (−10 con rendimiento ≥ 2 veces su mediana) acierta en 2 de 5 casos: en NVDA y TMUS salta por subas del dividendo, en PCAR es dudosa (ver complemento de A3-07). Si se usa algo parecido en otra versión, la mediana debería excluir el año en curso incompleto y el primer año de pago.

## No verificable con el material
- Si los cargos que hunden la ganancia de 12 meses de GILD, MRK y MOS son de una sola vez: no hay datos trimestrales en el material (solo 12 meses y años).
- La estimación de BP (9,12 dólares para el año en curso contra 3,41 de 12 meses): sigue sin poder confirmarse; `data/historico/estimaciones.json` tiene un solo registro (11/11/2026).
- Por qué Yahoo no da «Net Debt» de Novartis en ningún año, y si el rendimiento actual de PCAR incluye extraordinarios (no está la fórmula del cache para ese campo en lo que revisé).
- Los años de flujo libre y de ganancias que faltan en las 41 y 18 empresas de A3-16.
- Qué mide SSD por dentro y la clasificación de Morningstar empresa por empresa (igual que el primer auditor).
