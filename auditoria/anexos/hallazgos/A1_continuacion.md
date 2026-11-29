# Hallazgos del auditor A1 · Fidelidad al Word (continuación, A1b)

Área: la misma del primer auditor A1 (versión 2 = `scoring/dividendo_v1.calcular(e, version=2)` contra el Word de Guille del 16/11/2026 y METODOS 4). Mis scripts y salidas: `/tmp/claude-0/-home-user-TODO-CEDEAR/7c37991f-5c1f-5c83-9ebd-d8ce4b904e42/scratchpad/trabajo/A1b/`. Recalculé las 158 con la herramienta común: la versión 2 da idéntico a `auditoria/resultado_5_versiones.json` en las 158 (`s0_check.py`).

## Qué estaba pendiente y qué hice

Comparé el encargo original (`SCR/material/encargos/A1.md`, 6 puntos y aportes a los pendientes 2, 8 y 9) con `SCR/hallazgos/A1.md`. Quedó sin hacer, sin medir o sin verificar contra los datos crudos:

1. **Punto 1 (variables generales)**: no estaba escrita la comparación de pesos, zonas y puntos de la gris variable por variable; no se informó el resultado de los períodos mezclados (dividendos de 12 meses contra flujo libre del último año, `scan3.py` lo calculó pero no lo reportó); no se miraron los casos borde de la deuda neta ÷ EBITDA (EBITDA negativo o cero) ni de la prueba ácida.
2. **Punto 2 (matriz sectorial)**: no se controló corte por corte cada sector; quedó «sin medir por tiempo» el «Consumo Defensivo (Staples / Retail)» (minoristas del grupo Consumo Discrecional); no se revisó si el grupo «asset-light» del código coincide con el del Word (semiconductores y hardware tienen inventarios), ni el «EPS Payout Normalizado» de las utilities.
3. **Punto 3 (frenos, castigos y premios)**: el control de la racha de aumentos contra las listas de Guille (`scan8.py`) se corrió pero no se informó; no se revisó cómo se cuenta `anios_sin_suba` (si un año con recorte cuenta como «sin suba») ni el congelamiento con series convertidas; quedó «sin medir» la definición de «pagos erráticos»; no se controló la tolerancia de 5 % de las series convertidas; hay que revisar el dato «Diageo 2017» del punto 4 de «Verificado sin hallazgo».
4. **Punto 5 (reglas que el Word no define)**: sin medir el mínimo de 40 puntos posibles, la cobertura obligatoria, «sin dividendo, sin puntaje», las ventas de 3 años y la mezcla de estimaciones de 12 meses (ni el efecto del mes de cierre que falta).
5. **Punto 6 (Aegon)**: los dos datos que faltan (ingresos de 2022 negativos, sin estimaciones) no se verificaron contra los datos crudos.
6. **Datos crudos de hallazgos existentes**: series de Delta, GM y Las Vegas Sands (A1-04), Siemens y TotalEnergies (A1-05), ganancias retenidas de los bancos (A1-07), las variables que faltan en JNJ, TTE y TM (A1-06).
7. **Nuevo**: el redondeo final (`int(round(...))`).

Hice todo lo anterior. Resultado: 7 hallazgos nuevos (A1-11 a A1-17: 2 medios, 5 bajos, ninguno alto), 1 corrección a lo escrito por el primer auditor (Diageo 2017) y complementos con datos crudos a A1-01, A1-04, A1-05, A1-06, A1-07 y A1-09 y a los puntos pendientes 1, 6, 8 y 9. Ningún error de programación con efecto en categorías; el punto más importante nuevo es la racha de aumentos (A1-14: McDonald's pierde el premio por la fecha de un pago) y la sensibilidad de las ventas a 3 años (A1-16).

## Hallazgos nuevos

### A1-11 · Redondeo final «al par»: 87,5 sube a 88 pero 92,5 baja a 92
- Versión(es): 2 y 3
- Dónde: METODOS 4.1.5 («redondeado») · `scoring/dividendo_v1.py`, línea 580 (`int(round(round(total, 6)))`)
- Tipo: error de programación (menor)
- Gravedad: baja
- Evidencia: `round()` de Python redondea los ,5 al número par (80,5 → 80; 92,5 → 92; 87,5 → 88), no hacia arriba como se redondea a mano. `s1_redondeo.py`: en la versión 2 hay 5 totales con ,5 exacto, todos bancos con base sobre 80 puntos: Citi, Goldman, JPMorgan y Schwab 87,5 → 88 y Morgan Stanley 92,5 → 92 (a mano sería 93). En la versión 3, Cardinal Health 92,5 → 92 y NextEra 82,5 → 82 (a mano, 93 y 83).
- Efecto medido: 1 puntaje cambia en la versión 2 (MS 92 → 93) y 2 en la 3 (CAH, NEE), +1 cada uno; ninguna categoría. En la versión 2 **no puede** cambiar una categoría: los ,5 solo salen con base sobre 80 (o 40) puntos posibles, y sumados a ajustes múltiplos de 5 dan siempre totales terminados en 2,5 o 7,5, nunca 20,5 / 40,5 / 60,5 / 80,5. En la versión 3 sí podría (medio premio de 2,5, pesos de 7,5 y 3,5): por ejemplo, base 78 + 2,5 = 80,5 → 80 («seguro») en lugar de 81.
- Qué propondría: (a) redondear hacia arriba los ,5 (`math.floor(total + 0.5)`); pro: es lo que cualquiera espera al leer «redondeado» y no depende de si el número es par; contra: ninguno práctico. (b) Dejarlo y escribir en METODOS que el redondeo es «al par»; contra: hay que explicarlo.

### A1-12 · CET1: con requisito mayor a 11 %, un banco debajo de su requisito saca 25 puntos (zona segura)
- Versión(es): 2 y 3
- Dónde: METODOS 4.3 (bancos) · Word, punto 3, fila «Bancos y Aseguradoras» («Segura: > 11 % | Gris: 9,5 %–11 % | Crítica: < Requisito regulatorio») · `scoring/dividendo_v1.py`, línea 334 (`25 if c1 > 11 else 10 if c1 >= piso else 0`) · `data/cet1_bancos.json`
- Tipo: duda de interpretación (el Word se contradice cuando el requisito pasa 11 %; el código resuelve a favor de «segura»)
- Gravedad: baja (sin efecto hoy; latente)
- Evidencia: el código mira primero «más de 11 %» y recién después el requisito. Cuatro de los 10 bancos con CET1 tienen requisito (mínimo con colchones) mayor a 11 %: Citi 11,6 (CET1 12,8), Goldman 11,4 (12,4), JPMorgan 11,5 (13,9) y Morgan Stanley 11,8 (14,9). Si Goldman bajara a 11,2 %, quedaría debajo de su requisito (en EE. UU. eso limita por norma los dividendos y las recompras) y el código le daría 25 de 25, cuando el Word dice «crítica: menor al requisito». El comentario del código (línea 331) supone que el requisito está siempre por debajo de 11.
- Efecto medido: hoy ninguno (todos están arriba de su requisito y de 11 %; el margen más chico es Goldman, 1,0 punto).
- Qué propondría: (a) que «debajo del requisito» sea crítica siempre, antes de mirar el 11 %; pro: es la razón de ser del Word (el colchón regulatorio frena el dividendo); contra: ninguno. (b) Dejarlo; contra: en una crisis, justo cuando importa, un banco con el capital debajo de lo exigido saldría «seguro» en esa variable.

### A1-13 · Cocientes con períodos mezclados: `_ultimo` toma cada fila por separado (año anterior si falta el último; ganancias retenidas de un año con activos de otro)
- Versión(es): 2 y 3
- Dónde: METODOS 2.1.3 («12 meses; si falta, el último año fiscal; nada más viejo») y 4.2 (deuda neta ÷ EBITDA) · `scoring/dividendo_v1.py`, `_ultimo` y `_periodo` (líneas 95-108: miran las 2 primeras columnas)
- Tipo: error de programación (menor)
- Gravedad: baja (2 puntajes, sin categorías)
- Evidencia: `s2_periodos.py`: 14 de las 158 no traen columna de 12 meses (su último año fiscal es muy reciente: AAPL, ACN, AMAT, BHP, COST, DEO, DIS, FDX, JCI, MU, QCOM, SBUX, SIEGY, V). Ahí las dos primeras columnas son el año fiscal 2026 y el 2025, y si la celda de 2026 está vacía `_ultimo` usa 2025. Pasa en la deuda neta de Siemens (usa 38.271 millones de 2025 contra un EBITDA de 2026: 2,17) y de Micron (1.891 de 2025 contra EBITDA 2026), y en todas las filas de resultados de Applied Materials (columna 2026 vacía salvo la ganancia por acción). Con deuda total − caja de 2026: Siemens 1,35 y Micron caja neta; las dos siguen en zona segura. Otras comprobaciones del mismo script: en ninguna empresa general el dividendo pagado y el flujo libre salen de períodos distintos (0 de 158), y en la prueba ácida tampoco; en las ganancias retenidas ÷ activos se mezclan períodos en 6 (AEG, ASML, BP, ERIC, KOF, UL): Yahoo no trae las ganancias retenidas del último trimestre, así que se usan las del último año fiscal divididas por el activo del último trimestre (más grande). En ASML (17.587 + 2.253 millones ÷ 58.981 = 33,6 % → gris; con el activo de 2025, 50.567: 39,2 % → segura) y en Coca-Cola FEMSA (33,5 % → 36,7 %) eso cambia la zona.
- Efecto medido: por el arrastre al año anterior, 0 empresas. Por las ganancias retenidas de un año con el activo de otro período: 2 en la versión 2 (ASML 92 → 97, KOF 42 → 47), ninguna de categoría; en la versión 3 ASML ya tiene 97, porque ahí las recompras la llevan a la zona segura.
- Qué propondría: que el numerador y el denominador de cada cociente salgan del mismo período (si falta el numerador de 12 meses, los dos del último año fiscal), y que `_ultimo` mire «12 meses, si no el año fiscal más nuevo de la tabla» y que, si la celda está vacía, la variable quede sin dato o se arme con otras filas del mismo año (deuda total − caja). Pro: cumple la regla de datos; contra: ninguno práctico. Es también área de A5.


### A1-14 · Racha de aumentos (premio de aristócrata/aspirante): la mediana del año calendario pierde los aumentos que caen en el último pago del año
- Versión(es): 2 y 3 (misma racha, `racha_subas` del historial)
- Dónde: Word, punto 4, «Bonificaciones» («25 años ininterrumpidos de aumentos ordinarios») · METODOS 2.3.2 y 2.3.6 (dividendo regular = mediana de los pagos del año × frecuencia; racha = años seguidos con dividendo regular mayor en más de 0,1 %) · METODOS 4.4.4 · `scoring/dividendo.analizar_dividendos` · `data/ideas_listas.json` (listas de Guille del 08/11)
- Tipo: duda de interpretación (el Word no define «año con aumento»; la definición del código es razonable pero tiene un punto ciego)
- Gravedad: media (cambia 3 puntajes en 5 puntos y 1 categoría)
- Evidencia: `s4_racha.py`: de las 27 empresas de las 158 que están en las listas de aristócratas o reyes de Guille, 10 tienen en el código una racha que no les da el mismo premio (XOM lista 44 → racha 4; CVX 39 → 9; CL 65 → 21; MCD 50 → 17; MO 57 → 17; ABT 54 → 12; ABBV 55 → 12; NUE 53 → 16; CAH 40 → 21; CAT 33 → 22). Revisé el año en que se corta cada racha con los pagos crudos (`s5_cortes_racha.py`). Hay tres causas:
  1. **Congelamientos reales** que las listas cuentan como suba porque comparan el total pagado en el año: Exxon pagó 0,87 los 4 trimestres de 2020 (sin aumento declarado en todo el año); Chevron 1,07 los 4 de 2015; JPMorgan 0,90 en 2020 y 1,00 en 2022. Acá el código es **más fiel** al Word que las listas («aumentos ininterrumpidos»).
  2. **Recortes nominales por escisión**: Altria (0,86 → 0,29 entre 2007 y 2008, al separar Kraft y Philip Morris), Abbott (0,2447 → 0,14 en 2013, al separar AbbVie); AbbVie tiene serie propia recién desde 2013. El Word dice «toda reducción nominal»: el código es fiel; las listas siguen la historia ajustada. Nucor: Yahoo suma el dividendo suplementario al regular y la baja de 2008-09 parece recorte (es problema de datos, área de A4).
  3. **Punto ciego del método**: si una empresa sube a mitad de un año y al año siguiente sube recién en el último pago, la mediana de ese segundo año queda igual a la del anterior y el año cuenta como «sin suba». McDonald's 2008: 1,50 en un pago anual en 2007; en 2008 pasó a trimestral y subió en diciembre (0,375; 0,375; 0,375; 0,50): mediana × 4 = 1,50 = 2007 → racha cortada, aunque subió. Lo mismo Avery Dennison 2020 (0,58; 0,58; 0,58; 0,62) y KLA 2019 (0,075 × 3 y 0,085).
- Probé dos definiciones alternativas con los pagos crudos de las 141 series en dólares: «tasa vigente a fin de año» (`s6b_racha_fin.py`) y «hubo algún pago regular más alto que el anterior dentro del año» (`s6c_racha_dentro.py`). Las dos tienen sus propios saltos cuando los aumentos se separan más de 12 meses (Caterpillar, RTX, Sysco y Target pierden años con las dos), así que ninguna es un patrón mejor en todo. **Solo coinciden las dos** en devolverles el año perdido a McDonald's, Avery Dennison y KLA.
- Efecto medido (versión 2): con el año recuperado, MCD 79 → 84 (de «segura» a «muy segura»; SSD 77), AVY 87 → 92, KLAC 95 → 100. Si se usaran los años de las listas de Guille: cambian 8 (ABBV 67 → 72, ABT 87 → 92, CAH 95 → 100, CVX 87 → 97, MCD 79 → 84, MO 74 → 79, NUE 95 → 100, XOM 87 → 97), 1 de categoría (MCD). Con «tasa a fin de año» cambian 13 y con «algún aumento en el año» 14, la mayoría por los saltos propios de esas reglas.
- Qué propondría: (a) dejar la mediana y agregar una sola excepción: un año cuya mediana no subió cuenta como aumento si su último pago regular es mayor que la mediana del año (aumento de fin de año) y el año siguiente no lo vuelve a contar; pro: arregla el punto ciego sin tocar los congelamientos reales; contra: una regla más que explicar y hay que probarla en las series de la bolsa de origen. (b) Usar los años de las listas de Guille (Intrinio) cuando la empresa está en ellas; pro: coincide con lo que Guille ya muestra en «Ideas»; contra: las listas perdonan congelamientos reales (Exxon 2020) y recortes por escisión, lo contrario de lo que pide el Word. (c) Dejarlo como está y escribir la definición en METODOS; contra: McDonald's pierde 5 puntos por la fecha de un pago. Mi lectura: (a) es la más fiel al Word.

### A1-15 · «Sin dividendo, sin puntaje» deja afuera a una empresa que acaba de suspender, cuando el Word la castiga
- Versión(es): 2 y 3
- Dónde: METODOS 4.1.4 · `scoring/dividendo_v1.py`, líneas 148-150 (`if not V0._n(e.get("dividendo_anual"))`) · Word, punto 4, Recortador Serial («Recorte, suspensión u omisión hace menos de 5 años: −25»)
- Tipo: regla sin respaldo (el Word no la tiene; es de la v1.5.81)
- Gravedad: baja (sin efecto hoy; latente)
- Evidencia: la regla mira solo el dividendo anual del cache (`annual_dividend`). Hoy saca a Fiserv y Snap, que nunca pagaron (la propia lista de SSD los marca en `a_confirmar`: «Fiserv no paga dividendo»; «el 99 parece el de Snap-on»), y eso está bien. Pero una empresa que suspende el dividendo pasa a tener dividendo anual 0 y queda **sin puntaje**, en lugar de mostrar el −25 y el «muy inseguro» que le corresponde por el Word. Entre las 158 no hay ningún caso hoy.
- Efecto medido: 0 empresas.
- Qué propondría: (a) «sin puntaje» solo si no pagó nada en los últimos, por ejemplo, 5 años; si pagó y dejó de pagar, puntaje con el recorte en curso; pro: es lo que dice el Word; contra: hay que definir cómo se calculan los payouts con dividendo 0 (con el último dividendo pagado, o directamente un tope). (b) Dejarlo y mostrar «suspendió su dividendo» en lugar del número; pro: simple y claro; contra: la empresa desaparece de los filtros por puntaje.

### A1-16 · Crecimiento de ventas «de 3 años»: el Word no dice el período y el puntaje es muy sensible a esa elección
- Versión(es): 2 y 3
- Dónde: METODOS 4.2 (ventas: «anual compuesto entre el último año fiscal y 3 años antes») · Word, punto 2, «Crecimiento Ventas (SGR)», sin período · `scoring/dividendo_v1.py`, líneas 379-391
- Tipo: regla sin respaldo (definición de Guille del 16/11, según el docstring: «Crecimiento de ventas: anual compuesto de 3 años fiscales»)
- Gravedad: media (no es un error, pero es la definición con más efecto de las que el Word deja abiertas)
- Evidencia: `s9_ventas.py`, mismos cortes (más de 3 % = 10, 0 a 3 % = 5, negativo = 0), solo cambiando los años: con 1 año cambian 40 puntajes y 10 categorías (COP 80 → 90, GM 47 → 37, HAL 90 → 80, HD 77 → 82, HPQ 80 → 90, SLB 87 → 77, TMO 79 → 89, WFC 65 → 59, BG, HON); con 2 años, 28 y 9; con 5 años, 50 y 12 (DE 60 → 70, GE 85 → 75, NGG 40 → 50, OXY 80 → 90, PFE 59 → 69, SHEL 77 → 87, TMO 79 → 89, entre otras). Con 3 años solo Toyota queda sin dato (Yahoo no trae sus ingresos de 2023 y 2024; verificado en los estados).
- Efecto medido: ver arriba; 3 años es el punto medio, no hay un «correcto» en el material.
- Qué propondría: dejar 3 años (pro: ni un año suelto, que en petroleras y mineras sigue al precio del barril, ni 5 años, que en 2026 arrancan en 2021, un año de rebote) pero escribirlo en METODOS como definición de Guille y no como dato del Word; contra: ninguno. Una alternativa que suaviza bordes: pedir el dato de 3 y de 5 años y usar el peor; contra: castiga dos veces el mismo bache.

### A1-17 · Diageo: los años en que fijaba el dividendo en peniques se miden en dólares
- Versión(es): 2 y 3
- Dónde: Word, punto 6, «Evaluación en Moneda de Origen» («las fluctuaciones del tipo de cambio frente al dólar no anulan el estatus») · METODOS 2.3.1 · `data/moneda_dividendo.py`, `EXCEPCIONES["DEO"]` («desde el año fiscal 2024 informa y fija el dividendo en centavos de dólar»)
- Tipo: problema de datos (la excepción es correcta para hoy, pero se aplica a toda la serie)
- Gravedad: baja (sin efecto hoy)
- Evidencia: la serie de Diageo es la del ADR en dólares desde el principio. Sus «recortes» de 2016 (3,478 → 3,225, −7 %) y 2022 (4,015 → 3,849, −4 %) coinciden con las caídas de la libra (2016 y 2022), en años en que el dividendo se fijaba en peniques. No hay serie de Diageo en `dividendos_locales.json` para comparar.
- Efecto medido: ninguno hoy: Diageo ya tiene un recorte en curso en 2026 (−25) y la racha está en 0 por el año 2025 sin suba; los recortes viejos no cambian ni el «hace» ni la cuenta de errático (2 eventos en 10 años).
- Qué propondría: que la excepción tenga fecha («en dólares desde el ejercicio 2024») y que los años anteriores se midan en libras (bolsa de Londres, DGE.L) o queden sin medir. Pro: es lo que pide el Word; contra: un dato más que bajar. Área de A4.

## Correcciones y complementos a hallazgos existentes

**Corrección a «Verificado sin hallazgo», punto 4 («toda reducción nominal»).** El primer auditor escribió que con tolerancia casi cero aparecen «solo recortes de hace más de 10 años (Diageo 2008 −0,65 % y 2017 −0,03 %, …)». Lo volví a correr (`s7_tol0.py`, tolerancia 1e-9 y sin el umbral de 0,001): aparecen Diageo 2008 y 2017, HP 1975, National Grid 2011, TSMC 2009, 2011 y 2012, Texas Instruments 2001 y 2003 y UnitedHealth 1997. Diageo 2017 es de hace 8 años, no de más de 10. La conclusión («ningún puntaje cambia») sigue valiendo, pero por otra razón: el 2017 es continuación del tramo de 2016 (no es un evento nuevo, `eventos` cuenta el primer año de cada tramo) y Diageo ya tiene un recorte en curso. Ver además A1-17: esos recortes de Diageo son tipo de cambio.

**A1-01 (bordes)**: complemento con A1-12: el CET1 tiene, además de los bordes, un conflicto del Word cuando el requisito del banco pasa 11 % (Citi, Goldman, JPMorgan, Morgan Stanley). Controlé además pesos, zonas y puntos de la gris de **todas** las variables contra el Word, línea por línea de `calcular`: cobertura 25/10/0 (5,0 y 2,0), flujo libre 20/10/0 (60 y 85), payout futuro 15/7/0 (55 y 80), ventas 10/5/0 (3 y 0), deuda 15/7/0 (2,5 y 4,5), ganancias retenidas 10/5/0 (35 y 15), prueba ácida 5/2/0 (1,1 y 0,7); REITs 25/10/0 (3,0 y 1,5), AFFO 20/10/0 (80 y 90), deuda 15/7/0 (5,5 y 6,5); utilities payout 20/10/0 (70 y 80), deuda 15/7/0 (5,0 y 6,0), FFO ÷ Deuda 10/5/0 (15 y 10), ácida crítica < 0,4; bancos CET1 25/10/0 (11 y requisito), payout 20/10/0 (50 y 75). Todo coincide con el Word, salvo lo ya dicho de los bordes de 80 y 75.

**A1-04 (suspensiones)**: verificado con los pagos crudos (`d["divs"]`): Delta pagó una vez en 2020 (19/02) y volvió el 14/07/2023 (nada en 2021 ni 2022); Las Vegas Sands pagó una vez en 2020 y volvió el 07/08/2023; GM pagó una vez en 2020 y volvió el 30/08/2022. Los recortes que marca el historial son [2020, 2021] en las tres: el segundo año en cero (2022 en Delta y Las Vegas Sands) no figura porque 0 contra 0 no es baja, como dijo el primer auditor.

**A1-05 (año de referencia)**: verificado con `dividendos_locales.json`: Siemens pagó 3,90 € el 06/02/2020 y 3,50 € el 04/02/2021. TotalEnergies: en 2020 pagó 0,66 / 0,68 / 0,68 / 0,66 € y en 2021 cuatro veces 0,66 €: el «−1,5 %» del punto pendiente 6 sale de que el dividendo final de 2019 (0,68) era mayor que los interinos de 2020 (0,66), que se mantuvieron.

**A1-06 (base sobre el máximo con dato)**: verificado en los estados: JNJ no tiene ganancias retenidas en 12 meses, 2025 ni 2024 (sí en 2023: 153.843 millones), así que por «nada más viejo» queda sin la variable; TotalEnergies no tiene la fila; Toyota no tiene ingresos de 2023 ni 2024. Distribución del máximo con dato en la versión 2: 30 puntos (1: AEG), 55 (5: AIG, BX, IBKR, TRV, WELL), 75 (2: O, PLD), 80 (10 bancos con CET1), 90 (3), 100 (133), 110 (4 utilities). Subir el mínimo de 40 a 60 dejaría sin puntaje exactamente a las cinco de 55 puntos que señala A1-06, y a nadie más.

**A1-07 (bancos)**: verificado en los estados: los 10 cocientes coinciden (AXP 9,0 %, BAC 8,1 %, C 11,2 %, GS 14,3 %, JPM 12,5 %, MS 10,0 %, SCHW 13,9 %, BNY 17,6 %, USB 15,5 %, WFC 16,8 %). AXP y BAC no tienen fila de acciones en tesorería (cancelan lo que recompran), así que en la versión 2 su cociente no suma nada por recompras.

**A1-09 (Aegon)**: verificado: ingresos 2022 = −21.643 millones de euros (12 meses: 28.217; 2025: 26.864; 2024: 19.519; 2023: 20.056; 2021: 21.091) y Aegon no está en `estimaciones_analistas.json`.

**«No verificable», punto (1) del primer auditor (prueba ácida del comercio minorista)**: ahora medido (`s3_acida.py`). El código es fiel al Word en lo que se puede leer. Con el corte de Consumo Básico (0,6 / 0,4) para todo Consumo Discrecional cambian 9 puntajes en +2 o +3 (AAP 27 → 30, ROST 97 → 100, TJX 90 → 92, SBUX 67 → 69, AVY, EBAY, GM, LVS, TM), ninguno de categoría. Si Hardware y Semiconductores no fueran «asset-light» (el Word justifica la categoría por la falta de inventarios, y estas sí los tienen): 10 cambian, +2 o +3, ninguno de categoría. Si Salud no fuera asset-light (el Word la incluye expresamente) cambiarían 3 de categoría (MRK, PFE, TMO), pero esa lectura contradice el Word. Comunicación (Alphabet, Meta) con el corte asset-light: solo AT&T y T-Mobile pierden 2 puntos. Conclusión: diferencias de hasta 3 puntos, sin categorías; no hace falta tocar nada.

**Utilities, «EPS Payout Normalizado»**: el código usa la ganancia contable de 12 meses, no una «normalizada». Con la estimación de los analistas del año en curso (que es una ganancia ajustada) la zona no cambia en ninguna: NextEra 44,9 % → 61,8 % (las dos seguras, menos de 70 %), Constellation 13,7 → 13,4 %, Vistra 12,4 → 9,8 %, National Grid 60,4 → 53,0 %. Sin efecto hoy; en NextEra la diferencia es grande y podría importar más adelante.

**Congelamiento crónico (versión 2)**: `anios_sin_suba` (`scoring/dividendo.py`, líneas 343-348) no cuenta los años con recorte, así que un recorte seguido de años planos no suma −25 y −5 a la vez. La única serie «convertida» de las 158 es Vodafone, con 2020 +1,0 % y 2021 +6,0 % que son tipo de cambio (fijó 9 centavos de euro esos años): el ruido le corta el congelamiento, pero ya está topada en 20 por pérdida. Sin efecto.


## Complementos a los aportes para los puntos pendientes

**Punto 1 (pagos erráticos), en la versión 2** (`s8_erratico.py`, cambiando `ERRATICO_RECORTES` y `ERRATICO_ANIOS`): hoy son erráticas BHP, BX y RIO. Con 2 o más recortes en 10 años pasan a 10 erráticas, pero **no cambia ningún puntaje** (las nuevas ya tienen un recorte reciente que las deja debajo de 80). Con 3 en 15 años o 2 en 5 años, tampoco. Con 1 recorte en 10 años pasan a 44 y cambian 5, las 5 de categoría («muy segura» → «segura»): Disney 85 → 80, GE 85 → 80, Halliburton 90 → 80, Schlumberger 87 → 80, Welltower 90 → 80; esas ya pagan −10 por su recorte. Así que en la versión 2 elegir 2 o 3 recortes no importa hoy; lo que importa es si un solo recorte ya es «errático» (y eso castigaría dos veces el mismo recorte: −10 y techo 80). Además, el Word dice «historial de pagos erráticos **sin compromiso de dividendo base creciente**»: esa condición no está programada en ninguna versión.

**Punto 2 (FFO ÷ Deuda en utilities)**: nada que corregir a lo del primer auditor; ver arriba el control de la ganancia «normalizada» (sin efecto).

**Punto 8 (bordes)**: sumar A1-12: además del valor exacto de 80 y 75, el Word deja un conflicto en el CET1 cuando el requisito del banco es mayor que 11 % (4 de los 10 bancos). Lo que haría: «debajo del requisito = crítica» siempre.

**Punto 9 (payout futuro con ganancias)**: medí el efecto del mes de cierre que falta (METODOS 2.1.8 y 7.4.1), que el primer auditor proponía arreglar primero. En el material no está el mes de cierre de ninguna empresa (ni en `fichas.json`, ni en los paquetes, ni en el archivo histórico, que guarda solo el año). Pero 39 de las 158 ya tienen un año fiscal 2026 cerrado antes de noviembre, así que seguro **no** cierran en diciembre (AAPL, MSFT, ORCL, CSCO, WMT, HD, PG, COST, NVDA, TM, SONY, entre otras). Para cada una probé los 10 meses posibles (enero a octubre) en la mezcla de 12 meses (`s10_mes.py`): **ningún puntaje de la versión 2 cambia** con ningún mes. La que más se mueve es Starbucks (payout futuro de 68,9 % con diciembre a 78,0 % en el peor mes; gris en todos los casos); Honda va de 33,5 % a 49,4 % (segura). Conclusión: el mes de cierre hay que cargarlo (es un dato), pero hoy no cambia ningún puntaje de la versión 2.

**Punto 6 (TotalEnergies), dato crudo**: ver el complemento de A1-05 (0,68 € del final de 2019 contra interinos de 0,66 € que se mantuvieron).


## No verificable con el material

- **Mes de cierre real de cada empresa**: no está en el material (solo se puede saber que 39 no cierran en diciembre). Lo medido en el punto 9 cubre todos los meses posibles para esas 39; para las otras 119 se supone diciembre.
- **Qué período es la estimación «actual» de Yahoo** (año fiscal en curso o año calendario): `estimaciones_analistas.json` no lo dice; supuse lo mismo que el código.
- **Cómo cuentan los años las listas de Guille (Intrinio)**: por los casos (Exxon 2020, Chevron 2015, Altria, Abbott) parecen comparar el total pagado en el año y seguir la historia ajustada por escisiones, pero el material no trae su método.
- **Nucor**: si la baja de 2008-09 es solo el dividendo suplementario (lo que la haría no recorte del regular) no se puede ver: Yahoo trae un solo monto por pago.
- **Diageo**: si el recorte en curso de 2026 es real (no hay serie en su bolsa de origen ni informe de la empresa en el material).
- **Por qué Aegon tiene ingresos negativos en 2022** (A1-09): sigue sin poder verificarse (cambio de norma contable de seguros o error de Yahoo).
- **Las 16 series de la bolsa de origen** no las revisé con los métodos alternativos de racha de A1-14 (los pagos crudos del ADR no sirven para eso); el punto ciego de la mediana puede estar también ahí.
