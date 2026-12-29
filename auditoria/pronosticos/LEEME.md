# Los pronósticos de los analistas (26 y 27/12/2026)

Interno: no va en pantalla. Contesta las preguntas de Guille del 26 y 27/12/2026: si los analistas exageran, cómo tamizarlos, por qué cada regla y si conviene usar sus números en la valuación.

## Qué está decidido (Guille, 26/12/2026)
- Se usa **cuánto esperan que cambie** la ganancia, aplicado a nuestra ganancia limpia, y no el número de ellos («sí, de acuerdo»).
- Se bajan y se archivan los de **todas** las empresas, cada trimestre (`bajar_estimaciones.py`; `tareas/renovacion_dividendos.md`, punto 8 sexies).
- Alcanzan para **dos años**. Para más adelante hace falta la **calidad**, y hay que ver cómo entra en el método de valuación («esto grabátelo»). Idea a proponer: años 1 y 2, analistas; del 3.º en adelante, la
  calidad decide cuántos años dura el crecimiento (Morningstar: 1 año sin ventaja, 10 a 15 o más con ventaja amplia) y cuánto margen de seguridad se pide.
- «De acuerdo con bajar la que sube y bajar toda la que baja» (27/12/2026); preguntó por qué la mitad.

- **27/12/2026:** «baja a 3 analistas»; reglas 3 y 4, «ok» (los próximos 12 meses enteros y la mitad de la suba del segundo año; no contar la suba si en 90 días lo bajaron más de 10 %). La segunda opinión: «esto me
  gusta, habría que ver de aplicarlo y cómo, tratando de extrapolarlo a los otros múltiplos».

**Espera su aprobación:** la segunda opinión con todos los múltiplos y cómo se ve (última sección). Hasta entonces está en la rama `taller-segunda-opinion`, sin publicar.

## Errores de la primera versión (26/12), corregidos el 27/12
1. **Se comparaban dos ganancias distintas.** Yahoo publica dos pronósticos: el **contable** (la ganancia que la empresa informa) y el **ajustado** (sin el pago en acciones ni lo de una sola vez). Se comparaba el
   ajustado de ellos con el contable nuestro. Por eso parecía que exageraban y que Pepsi, Medtronic o Analog Devices «se contradecían». Desde el 27/12 se guardan los dos (`contable`, `ajustado`) y la fecha del ejercicio
   (`cierre`) en `data/estimaciones_analistas.json`.
2. **Quedaban afuera 11 empresas que acaban de cerrar su ejercicio** (Apple, Visa, Costco, Disney, Micron, Qualcomm, Starbucks, Accenture, FedEx, Johnson Controls, Skyworks): no tienen columna de 12 meses y se
   tomaban como «sin dato».
3. **Se dijo que exageran mucho** comparando lo que esperan hoy para dos años (+32 %, con un 2026 que ya casi terminó) con lo que pasó en 15 años (+13 %). No era comparable.

## Medido con pronósticos reales (`real_1_bajar.py`, `real_2_medir.py`)
Stock Analysis publica el P/E adelantado de cada cierre de los últimos 5 ejercicios: con el P/E del mismo día sale lo que esperaban. 1.391 casos de 392 empresas (176 de la app y 216 que no están), cierres de 2021 a 2025, a un año.

| Pregunta | Qué dio |
|---|---|
| ¿Exageran? | Con la misma vara, no: esperaban +6 % y pasó +9 % (770 casos; en las que no están en la app, +5 % y +7 %). Con cada una en su vara, sí: +11 % contra +8 % |
| ¿Y cuando esperan que baje? | Más de 5 % de baja: ganó menos en 77 de cada 100. En el resto, 29. Entre −5 y 0 % no anticipa nada (47) |
| ¿Qué parte creerles si sube? | Entero deja el menor error: 10,0 %; la mitad, 12,1 %; nada, 15,3 % |
| ¿Cuántos analistas? | 1 o 2: error de 55 %. 3 o 4: 10 % (solo 24 casos). 5 a 9: 18 %. 10 a 19: 14 %. 20 o más: 12 % |
| ¿El que baja el pronóstico lo sigue bajando? | Sí: de 45 que lo habían bajado más de 10 %, 82 % lo volvió a bajar en los 30 días siguientes; de las que no cambiaron, 40 % (579 empresas, septiembre a diciembre de 2026) |

**Límites:** cinco años sin una recesión larga. En 25 años, con el S&P 500 a un año, los analistas se pasaron 5,9 % en promedio; sin 2001, 2008, 2009 y 2020, 0,6 % (FactSet, 04/12/2026,
https://insight.factset.com/are-industry-analysts-overestimating-sp-500-eps-for-2027). Son empresas que siguen existiendo. Y es a **un año**: a dos se pasan más (McKinsey, 1985-2000: 10 % a un año, 18 % a dos, 22 % a tres,
https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/prophets-and-profits).

**Un estudio con 25 años de datos** (Bradshaw y otros, versión de 2010, 1983-2008, https://psc.ky.gov/pscecf/2012-00221/rateintervention@ag.ky.gov/10252012c/Bradshaw_et_al,_A_reexam_of_Analysts_forecasts_relative_to_time_series_-_2010.pdf):
cuando esperan una baja aciertan mucho más que suponer «gana lo mismo que el año pasado» (2,09 % del precio a 11 meses); cuando esperan una suba, casi nada (menos de 0,01 %) y a 23 meses es peor (0,29 %). Con uno o dos
analistas la ventaja es «economically trivial».

## Las cuatro reglas, corregidas (`tamiz.py`)
1. **Tres analistas o más** (antes 5, sin prueba).
2. **Dos cuentas, cada una en su vara.** La nuestra no se estima: es la ganancia publicada de los últimos 12 meses, sin lo de una sola vez.
3. **Los próximos 12 meses, entero; de la suba del año siguiente, la mitad** (antes la mitad de todo).
4. **Si en 90 días lo bajaron más de 10 %, no se cuenta la suba** (igual que antes; el corte de 10 % es una elección: con menos, siguen bajando pero poco).

Pasan 252 de 348 (antes 174). De las otras 96: 38 pierden dinero, 29 tienen menos de 3 analistas, 25 se contradicen y 4 no tienen pronóstico.

## ¿Usarlos en los múltiplos? (`adelantados.py`)
Guille, 27/12/2026: «¿y ajustar los múltiplos que usamos para los diferentes sectores a lo que estiman los analistas?».

**Adentro del puntaje, no (propuesta):**
- Solo se podría el P/E, que pesa 40 % en promedio: Yahoo publica pronósticos de ganancia y de ventas, no de EBITDA, flujo libre ni patrimonio.
- Hay P/E adelantado con su historia en 186 de las 286 que usan P/E (faltan 78 de afuera y 22 de EE.UU., casi todas bancos, aseguradoras y eléctricas). Las otras 62 no tienen P/E.
- Cambiarían de categoría 63 de 186, 44 hacia más barata.
- **No eligió mejor:** 1.115 compras de 327 empresas, junio de 2022 a 2025, el tercio más barato: 100 dólares → 116 a un año por lo ya ganado y 117 por lo esperado (comprar todas, 120); a tres años, 185 y 184. El estudio
  más largo (Gray y Vogel, 1982-2010, https://alphaarchitect.com/wp-content/uploads/2022/11/AAJPMFall12AnalyzingValuationMeasures.pdf): 8,63 % por año contra 11,73 % del mercado, «the worst-performing metric by a wide margin».
- Para **explicar** el precio sí es la mejor medida, y en casi todas las industrias (Liu, Nissim y Thomas, 2002, 1982-1999,
  https://business.columbia.edu/sites/default/files-efs/pubfiles/318/Equity_Valuation_Using_Multiples.pdf). Es lo mismo visto del otro lado: el pronóstico ya está en el precio.

**Como segunda opinión, sí (propuesta):** avisar cuando el P/E de siempre y el adelantado, cada uno contra su propia historia, dicen lo contrario. Hoy, 6 de las 72 baratas con dato (Baidu, Johnson Controls, IFF,
Bristol-Myers, Medtronic y Nike) y 20 de las 74 caras (AMD, Lam Research, Nucor, Bunge…). No necesita el tamiz: la exageración está en los dos lados y se cancela. Reemplaza al aviso «esperan que gane menos» del 26/12.

**No es para que rinda más.** Las baratas en las que esperaban que ganara menos ganaron menos en 72 de cada 100 casos (las otras, en 33), pero la acción rindió parecido o más: 100 dólares → 117 a un año contra 113 (413 compras).
La simulación del 26/12 (10,5 % por año contra 14,8 %) no se confirmó: usaba lo que la empresa ganó de verdad, que nadie sabía; el pronóstico real lo conocen todos.

**En el valor intrínseco, sí:** es su lugar natural, porque ahí hace falta saber cuánto va a ganar, y en eso aciertan.

## La segunda opinión con todos los múltiplos (27/12/2026; `data/adelantado.py`, `calcular_adelantados.py`)
Los mismos múltiplos del puntaje con lo que se espera para los próximos 12 meses, cada uno contra su propia historia hecha igual. Mismos pesos y misma escala. No toca el puntaje, la categoría ni el Fair Value.

**¿Hay analistas en todas?** En Nueva York, 33 empresas tenían menos de 3. Mirando también su bolsa de origen (`calibrar_dividendo._origen`), 339 de 348 tienen 3 o más y 331 tienen 5 o más. Las 17 con menos de 5: 4 van por valor
estimado (JMIA, NG, BMNR, LAR); 7 tienen 3 o 4 (Berkshire, Santander Brasil, Prologis, Televisa, VeriSign, Sysco, Hapvida); 6 no llegan a 3 (Braskem, Xerox, GeoPark, BrasilAgro, Bioceres, SunCar). En MarketScreener las siguen más
(Prologis 17, Sysco 14, Hapvida 12, Santander Brasil 11, Braskem 8), pero ese número es el de los que opinan de la acción: la ganancia esperada es la misma que la de Yahoo, cifra por cifra (Televisa, GeoPark, Braskem, Xerox, Nike).

**De la ganancia a los demás renglones** (`segunda_1_extrapolar.py`, 8.730 años de empresa de la SEC, con la ganancia acertada): EBITDA, error típico 6,5 % (dejarlo igual, 14,8 %); patrimonio, 7,0 % (10,4 %); flujo libre, 23,5 % (28,5 %).
Con los pronósticos que había (1.294 casos): EBITDA 10,8 % (12,3 %); flujo libre 27,6 % (27,4 %: no mejora, tampoco empeora; se adelanta igual para que todos los múltiplos hablen del mismo futuro).

**Contra el pronóstico directo del EBITDA** (8 empresas leídas en MarketScreener el 27/12/2026; sus condiciones no dejan bajar ni reproducir los datos, sirve solo para controlar): Nike −11 % contra −10 %; Lam +58 y +60; Bristol-Myers +4 y
+5; Texas Instruments +38 y +32; Abbott +14 y +14; Coca-Cola +7 y +6; Pfizer −8 y −3; Alibaba +80 y +50. La peor es Alibaba.

**La historia adelantada** es la verdadera en el P/E de unas 200 empresas (Stock Analysis). En lo demás, la mediana de siempre ÷ lo que esa empresa suele crecer: contra la verdadera, 0,78 de correlación, 12 % de diferencia típica y del mismo
lado en 80 de cada 100 (175 empresas). Por eso hacen falta 10 puntos para decir que las dos opiniones no coinciden.

**¿Sirve?** (`segunda_2_probar.py`, compras de junio de 2022 a 2025, 357 empresas, con un puntaje parecido al de la app)

| | compras | al año siguiente ganó menos | 100 dólares a un año |
|---|---|---|---|
| Barata, y la segunda opinión no lo confirma | 93 | 74 de cada 100 | 110 |
| Las demás baratas | 422 | 44 de cada 100 | 114 |
| Cara, y la segunda opinión dice que no | 41 | 20 de cada 100 | 132 |
| Las demás caras | 399 | 21 de cada 100 | 122 |

- En las baratas, la diferencia de ganancia es firme (30 puntos; entre 20 y 40). La del precio, no (4 dólares; entre −12 y +4).
- En las caras no separa nada: por eso la leyenda «Valoración poco confiable» va **solo** cuando el puntaje la ve barata y la segunda opinión no lo confirma. En las caras se muestra el recuadro, sin leyenda.
- Elegir con la segunda opinión en lugar del puntaje da lo mismo (el tercio más barato, 114 y 115 a un año): no reemplaza al puntaje.

**Hoy:** 316 empresas, más 21 con valor estimado (que ya van con lo que se espera) = 337 de 348. Coinciden 261.
**Las 11 que faltan, con lo que se probó:** Honeywell, FedEx, DuPont e International Paper: contra su historia, los números todavía mezclan la empresa de antes; con los que publicaron sin el negocio separado, el pronóstico parte de otra base; contra su
industria, da 26, 90, 61 y 83 puntos, que no es creíble. Se completan solas con cuatro trimestres propios. Natura: su historia no se parece a sí misma (8, 13, 52, 283), su ganancia de hoy es casi cero y contra la industria da 100. Las otras 6 no llegan a
3 analistas en ninguna de las tres fuentes.
**REIT:** su ganancia por acción no sirve (sube y baja con las propiedades que venden): va lo que esperan del FFO, cargado con su fuente en `data/ffo_reit.json` («esperado»).

## El Fair Value con lo que esperan los analistas (27/12/2026; `data/precio_justo.py`; `justo_1` a `justo_12` y `engranajes/`). SIN APROBAR, SIN PUBLICAR
**BIEN MEDIDO (27/12/2026, noche; `real_3_trimestres.py`, `justo_10_medida.py`, `justo_11_recortes.py`): gana la propuesta de Guille, la baja y la suba enteras.** Antes se le había recomendado la mitad y después un cuarto, por tres errores de medición:
1. los tres múltiplos pesaban igual (corregido en `justo_8`);
2. se comparaba lo que esperan los analistas con NUESTRA ganancia. Casi la mitad de las veces ellos cuentan otra (sin el pago en acciones, sin amortizaciones) y la suba salía inflada. Lo destapó la pregunta de Guille: «si no la miden igual, ¿no podemos extrapolarlo?». Se mide su
   cambio contra lo que ellos mismos dicen que ganó la empresa y se aplica a la nuestra;
3. el P/E adelantado de Stock Analysis cuenta desde el último trimestre INFORMADO: al cierre del ejercicio miraba nueve meses de cambio y no doce. Lo encontró un segundo revisor.

| 1.021 compras, 310 empresas de EE.UU., junio de 2022 a 2025, pesos de cada sector | app hoy | solo la baja | un cuarto | la mitad | tres cuartos | **toda (la de Guille, traída a hoy)** |
|---|---|---|---|---|---|---|
| Acierta, de cada 100 | 61,9 | 65,3 | 66,0 | 66,2 | 66,8 | **67,5** |
| Contra la app, con su intervalo | | +3,4 (1,4 a 5,6) | +4,1 (1,9 a 6,5) | +4,3 (2,0 a 6,7) | +4,9 (2,4 a 7,4) | **+5,6 (3,1 a 8,2)** |
| Esperaban menos de −5 % (194) | 46 | 63 | 63 | 63 | 63 | 63 |
| Entre −5 y +15 % (639) | 68 | 68 | 69 | 69 | 69 | 69 |
| +15 a +40 % (138; esperaban +20, pasó +27) | 62 | 62 | 61 | 62 | 65 | 67 |
| Más de +40 % (50; esperaban +74, pasó +65) | 44 | 44 | 58 | 58 | 62 | 68 |
| Cuando cambia la etiqueta, acertó la nueva / la app | | 74 / 39 | 86 / 44 | 92 / 48 | 103 / 53 | 113 / 56 |
| Caras que rescata (no lo eran) | | 0 | 8 (6) | 15 (11) | 26 (19) | 34 (26) |
| Cambian de lado hoy, de 297 | | 10 | 15 | 34 | 39 | 49 |

- De 5 en 5 la curva sube siempre (`curva` en aciertos.json); entre 10 y 70 % casi no cambia. Toda contra un cuarto: +1,5 (0,2 a 2,7). Diciendo siempre «cara», 38.
- Tres programas: 61,9 → 67,5; 61,4 → 67,3 (+5,9; 3,2 a 8,6); el del revisor, 61,6 → 67,3 (+5,6; 3,1 a 8,2). Con el pronóstico del trimestre de la compra en lugar del ejercicio entero, 61,5 → 65,3 (+3,7; 1,0 a 6,5). Por año, app y toda: 2022 63/67, 2023 53/63, 2024 61/70, 2025 71/70.
- La cuenta de Guille tal cual (dentro de un año), contra su propia vara: 66,6 y la app 59,2.
- **«La cara que en realidad no lo era»:** de 83 caras con suba esperada de más de 15 %, 39 no lo eran (18 baratas, 21 razonables); por tercios, las muy caras 25 de cada 100, las del medio 41 y las apenas caras 75.
- **Qué pasó en cada cambio** (veces: acertó la nueva / la app / ninguna): cara → barata 9: 5/2/2; cara → razonable 25: 8/6/11; razonable → barata 38: 26/11/1; barata → razonable 71: 27/21/23; razonable → cara 56: 40/11/5; barata → cara 14: 7/5/2.
- **¿Se cumple lo que esperan?** 3.084 pronósticos de 319 empresas, en su cuenta: −25 → −33; −9 → −11; +1 → +2; +10 → +10; +21 → +24; +90 → +82; error típico 7,9 %, sesgo 0,3 %. Semiconductores 12 % contra 7 % del resto (NVIDIA 2022: +27 → −25).
- **La regla de los recortes se pudo medir hacia atrás** (se había dicho que no): si en 90 días bajaron el pronóstico más de 10 %, lo real quedó 10 % debajo; con suba esperada, +39 → +6 (43 casos). Se sostiene, aunque en los aciertos casi no se nota (16 compras, cambia 2 etiquetas). Desde el
  27/12/2026 también se guarda qué esperaban 90 días antes (`data/historico/estimaciones.json`).
- **En contra:** en 2022-2025 no hubo recesión. FactSet (04/12/2026): en 25 años los analistas se pasaron 5,9 % en promedio; sin 2001 (+36), 2008 (+43), 2009 (+29) y 2020 (+27), 0,6 %. Y acertar la etiqueta no fue ganar plata: a un año, 100 dólares en las baratas 116 y en las caras 125 (con la app, 115 y 126).
- **Bancos, aseguradoras, REIT y eléctricas:** la misma regla (Guille, 27/12/2026: «entiendo lo mismo que vos»). Sin medir. Tres caminos: Stock Analysis no publica pronósticos viejos de 48 de 49; Yahoo solo da el de hoy; el error justo antes de los últimos cuatro balances es 5,4 % en
  bancos, 8,0 % en aseguradoras y 7,0 % en el resto.

**Cómo se cuentan hoy los 12 meses** (`data/adelantado.py`): los que siguen al último trimestre publicado, no a hoy (contando desde hoy entraban 15 meses de crecimiento), y exactos: lo que esperan para el ejercicio en curso menos lo que ya informó (`informados`, de Yahoo), más la parte que toca
del que viene con su estacionalidad. Coincide con Stock Analysis con un error típico de 1,8 %. Si las tres mediciones se contradicen vale la de la cuenta de los analistas, que es la que se probó (Trip.com, Etsy, Tripadvisor, Constellation, Cemex, Twilio y Golar).

**Hoy** (`justo_12_hoy.py`): 297 con pronóstico, 21 con valor estimado y 30 contra su historia: 6 con menos de 3 analistas y 24 que pierden plata, ganan casi nada o sus cuentas no cierran con las de los analistas. A 7 de ellas que hoy pierden y esperan que ganen (MOS, COIN, HOG, AAL, CAR, PANW,
NSAN) se les probó el P/E habitual con lo que esperan: solo cambiaría Coinbase, de barata a cara. **Sin aplicar.** Cambian de lado con toda la suba: cara → barata 8 (AMAT AMD AVGO HHPD KLAC LRCX MRVL WDC), cara → razonable 15, razonable → barata 17, barata → razonable 5 (BP GS ROST SCCO TRV),
razonable → cara 4 (GLNG SPOT TGT TM).

**GuruFocus** (Guille, 27/12/2026; comparar con las 150 más grandes): la planilla que trajo tiene 25; con las 23 que tienen dato, la misma categoría de cinco en 9 con la app, 10 con solo la baja, 9 con un cuarto, 8 con la mitad y 8 con toda: diferencias de uno o dos casos, no dicen nada todavía. Faltan 125.
El GF Value mezcla múltiplos históricos, crecimiento pasado y estimaciones: coincidir con él no es acertar.

**Página con los engranajes** (21 empresas, una por grupo de valuación, las tres maneras con sus cuentas, perillas y aciertos por escenario): https://claude.ai/artifact/XUnbea4hZa2Fa1nL2eJqZr. Se rehace con `justo_10_medida.py` (aciertos.json) y `justo_12_hoy.py` (hoy.json) → `engranajes/1_numeros.py` → `2_armar.py` →
`3_pagina.py`, y se controla con `engranajes/control.js`, `4_control.py` y `5_textos.py`. Muestra el método y los pesos: es interna, no va en la app.

Guille: «tiene que poder estimarse el precio justo con los datos adelantados; si lo hago yo en mi Excel, ¿cómo no podrías vos? Habría que ver una comparativa de cómo cambian los Fair Value y ver cómo ajustamos el score» · «No publiques
nada, porque realmente hay que rever esto» · analistas: 5 o más siempre que se pueda, 3 como mínimo.

**La cuenta.** Los mismos métodos, pesos y múltiplo habitual del Fair Value, con lo que ganaría en los próximos 12 meses. Eso da lo que valdría **dentro de un año**; para saber cuánto vale hoy: (ese precio + el dividendo del año) ÷ 1,09. Sin
ese paso, 159 de 294 quedan 10 % o más por debajo de su Fair Value, contra 114 de hoy. El 9 % es lo que se le pide por año a una acción; con 8 cambian de lado otras 2 (Marsh y SAP) y con 10, otras 3 (Goldman,
Shell y Unilever).
**La propuesta (corregida arriba):** método por método, la baja y la suba enteras (`PARTE` = 1); si en 90 días bajaron su pronóstico más de 10 %, la suba no cuenta. Del mismo número salen el puntaje y el Fair Value.

**La primera prueba, con los tres múltiplos pesando igual, nuestra ganancia y nueve meses (reemplazada por la de arriba; no usar)** (1.075 compras, 327 empresas de EE.UU. sin financieras, junio de 2022 a 2025, el pronóstico en crudo; «acierta» = dice barata, razonable o cara igual que la misma cuenta con lo que ganó de verdad):

| | contra su historia | la cuenta entera | la propuesta |
|---|---|---|---|
| Acierta, de cada 100 | 59 | 59 | **62** (+3,0; entre +0,5 y +5,3) |
| Esperaban que bajara más de 5 % (150) | 49 | 61 | **61** (+12; entre +3 y +21) |
| Esperaban que subiera más de 15 % (443) | 59 | 55 | 61 |
| Caras que dejan de serlo (63 con la propuesta) | acertó 25 | | acertó 21 |
| Baratas que dejan de serlo (62) | acertó 19 | | acertó 28 |

- La mejora está en las que iban a ganar menos y en las razonables. En las que la historia da por caras y el pronóstico rescata (el ejemplo de Guille), 38 de 63 no estaban caras, pero la etiqueta nueva no acierta más que la vieja.
- Creer toda la suba empeora: cuando esperaban más de 40 %, con la misma vara, pasó cerca de la mitad (81 → 44).
- **En el precio, un año después, no hay diferencia** entre las rescatadas y las que siguen caras (−3,2; entre −16,0 y +10,7). Y en esos años las caras subieron más que las baratas con cualquiera de las cuentas (100 → 124 contra 115).
- Con dos recortes más estrictos de las mismas compras, +2,2 y +2,6. La regla se eligió entre ocho con las mismas compras; la verdad usa la misma fórmula. La regla de la del medio no se pudo probar ahí (la historia trae un solo pronóstico).

**La regla 2, la del medio** (145 empresas en las que Stock Analysis publica el P/E adelantado y su historia): del mismo lado en 77 de cada 100 (la historia sola, 67; el promedio, 73). La cuenta oficial sola empata (77) y se equivoca algo menos
en lo típico (9,9 % contra 11,2 %). Con los controles, los errores de más de 30 % bajan de 16 a 14 de cada 100. Los controles salieron de casos: que otra de las tres le dé parecido (Golar: −50, +1 y −79 %); nunca más que lo que espera nadie
(Alibaba daba +60 % y es +19 %); los mismos 12 meses del P/E (Micron daba +150 % y es +69 %); la moneda del pronóstico (Vista en pesos mexicanos, Gold Fields en rands); la contabilidad de los analistas (MUFG, ING); un solo cálculo de más
de 60 % lo tienen que confirmar las ventas o el P/E adelantado de Stock Analysis (Broadcom, Uber); con la ganancia de hoy casi cero, no se usa (Natura).

**Con 2 analistas:** contra su historia, como hoy. Son 3 (Braskem, Xerox, GeoPark). Con 1 o 2 el error típico de la ganancia es 55 %; con 3 o 4, 10 % (24 casos).

**Como quedaba con la mitad y los 12 meses contados desde hoy (reemplazado arriba)** (precios del 24 al 26/12/2026): 294 con pronóstico usable, 21 que ya van con lo que esperan (valor estimado) y 33 contra su historia: 6 con menos de 3 analistas; 14 cuyo negocio pierde plata o gana muy poco; 4 con un solo cálculo enorme
que nadie confirma; 3 que hoy ganan casi cero; 4 que se contradicen; International Paper (da su pronóstico de 2027 a fines de enero) y Siemens (en 2027 deja de sumar a Healthineers). Con la propuesta cambian de lado 35 y de categoría 64:
Cara → Razonable 17 (AMD, Broadcom, Western Digital, Marvell, KLA, Lam, Applied Materials…), Razonable → Barata 10, Barata → Razonable 6 (Pfizer, Travelers, BP, Occidental, Southern Copper, Ross) y Razonable → Cara 2.
**Al borde** (menos de 1 punto del corte): Unilever, Ecolab, POSCO y Spotify.

Planilla con las 348, una calculadora y la prueba: https://claude.ai/artifact/KtNAFCgrgWR1oJPJZgokoc. Revisada tres veces por un segundo par de ojos con código propio; lo que encontró y se corrigió está en `data/adelantado.py` y en
`tests/test_precio_justo.py`. **Discutible, lo tiene que decidir Guille:** BP y BHP bajan porque con la vara de los analistas ganarían menos que en los últimos 12 meses, aunque lo que esperan es más que la ganancia con la que se hace su P/E.

## La propuesta puesta en la app, sin publicar (27/12/2026)
- Llave `VALORACION_CON_ANALISTAS` (config/ajustes.py), apagada. Con ella encendida, el puntaje y el Fair Value coinciden con la planilla en las 297 con pronóstico y no cambian en las otras 51.
- Cambian de categoría 79 y de lado 49: baratas 129 → 149, razonables 72 → 71, caras 147 → 128. «Fundamentales Fuertes» pasa de 33 a 42: entran FCX, TSM, TXN, WDC, AVGO, LRCX, KLAC, MRVL, MRSH, ADI, AMAT y SAP; salen ROST, SCCO y GS.
- Las 8 que pasan de cara a barata son todas de chips. En la prueba, en chips (43 compras de 15 empresas) la propuesta acertó 32 y la app 23; son los años de la suba de la inteligencia artificial.
- Falta decidir, si se publica: los textos nuevos, la frase del Fair Value de los 139 informes ya escritos (la escribieron contra la historia), el manual y su copia.
- Errores de pantalla encontrados al sacar las fotos, corregidos en esta rama: en «Precio vs fundamentales» el rótulo del eje salía cortado y sin punto de miles desde 1.000 % (38 fichas).

## ¿El aparato mide bien? Placebo y respuesta conocida (27/12/2026; `justo_13_placebo.py`)
- **Placebo:** a cada empresa, el pronóstico de otra sorteada dentro del mismo año. La mejora desaparece: 57,6 de cada 100 en promedio (200 sorteos, entre 54,4 y 60,7), contra 61,9 de la app y 67,5 con su propio pronóstico. Ningún sorteo lo iguala.
- **Respuesta conocida:** con lo que ganaron de verdad en lugar de lo que esperaban (749 compras con el dato), 74,9; con el pronóstico, 66,4; la app, 58,5. No llega a 100 porque la verdad se mide con nuestra ganancia y el cambio, en la cuenta de los analistas.
- **Partida en dos:** compras de 2022 y 2023, 57,6 → 64,9; de 2024 y 2025, 65,7 → 69,8.
- **La señal que se dejó pasar:** en estas mismas notas convivían «creerles entero deja el menor error» (la mañana del 27/12) y «creer toda la suba empeora: esperaban +81 % y pasó +44 %» (la tarde). Se contradecían y se recomendó igual. Que dos programas dieran lo mismo no alcanzó: los dos medían con la misma vara equivocada.

## GuruFocus con las 150 más grandes, pasada por la regla del aparato calibrado (27/12/2026, noche; `gurufocus/gf_150_2026-12-27.json`, `gurufocus/scripts_27-12/`, que apuntan a las carpetas de esa charla)
148 con GF Value (GEV y SNDK no tienen). Con Broadcom, Micron y Dell corregidas.
- **La primera tabla de esa charla comparaba con dos varas distintas:** nuestras categorías cortan en precio ÷ valor 0,825 / 0,925 / 1,088 / 1,269 y las de GuruFocus en 0,70 / 0,90 / 1,10 / 1,30. El propio GF Value pasado por nuestra escala coincide con su etiqueta en 122 de 148.
- **Las dos partes con la misma vara** (misma categoría / mismo lado, de 148). Cortes de la app: app 64 / 91, baja 63 / 90, cuarto 64 / 91, mitad 70 / 93, tres cuartos 75 / 96, toda 70 / 92. Cortes de GuruFocus: 64 / 93, 65 / 94, 67 / 96, 71 / 94, 73 / 95, 73 / 95.
- **Contra la app, toda la suba:** +6 (−4 a +17) y +9 (−1 a +19): no es firme.
- **Placebo** (300 sorteos del pronóstico): entre todas, 57 y 59; dentro del sector, 61 y 64. Con el verdadero, 70 y 73. El pronóstico tiene información que GuruFocus comparte, pero GuruFocus también usa estimaciones: acercarse es en parte circular. GuruFocus barajado: 31 / 50.
- **Revisor aparte** (tenía CLAUDE.md en su contexto: no fue del todo ciego): el orden favorece a un cuarto, las etiquetas a tres cuartos o toda; ninguno se distingue; «no sirve para elegir». Encontró por su cuenta a AVGO, MU, DELL y ARM.
- **Conclusión:** la comparación sirve para encontrar errores, no para elegir escenario.
- **Pista del revisor, sin resolver:** Welltower va con el FFO de Stock Analysis (4,14; P/FFO 64,4) y la empresa publica 6,19 (P/FFO 43,1; `data/ffo_reit.json`). Sigue muy cara; su Fair Value subiría. Falta mirar los otros REIT.

## P/E de los años viejos en las que vendieron un negocio (27/12/2026, PRELIMINAR; Guille pidió estudiarlo)
La app divide la bolsa de esos años (con el negocio adentro) por la ganancia sin él: el P/E habitual queda alto y la empresa parece más barata. Son 43 con la ganancia del negocio que sigue; en 26 lo vendido seguía adentro en algún año; en 6 cambia la categoría.
Restando de la bolsa lo que valía lo vendido (lo que ya se hace en Honeywell y DuPont): JCI 60,5 → 55,4; OXY 58,7 → 52,6; AIG 74,7 → 66,5; AEG 46,9 → 36,3; MMM 30,5 → 26,2; JNJ 30,8 → 28,1. La cuenta rápida anterior (con la ganancia total) estaba mal: metía a PBI y SAP, que vendieron negocios que perdían plata, y no veía a MMM ni a AEG.
Falta: comprobarlo contra una respuesta conocida; decidir 3M y las escisiones chicas, donde el 23/12 se hizo lo contrario (`data/capitalizacion.py`); confirmar valores (Kenvue, Solventum y Corebridge son estimados).

## Revisor de la propuesta y prueba sin los datos malos (28/12/2026; `justo_14_robusto.py`)
- **Revisor (ceguera parcial: vio los mensajes de Guille, no los números ni qué manera ganó), con código propio:** con la medida del equipo, app 62,0 y toda la suba 68,4 (50 %, 64,5; 75 %, 67,2). Usaría la suba entera si se decide proyectar. Seguridad: media contra 0 y 25 %, media a baja contra 50 %, baja contra 75 %, **baja a media contra la app**.
- **Lo que la medida contesta y lo que no:** dice quién anticipa mejor la etiqueta que saldrá con la ganancia futura. No dice que comprar «baratas» rinda más: con las seis maneras las baratas rindieron MENOS a un año (−7 a −12 puntos), y entre maneras no hay diferencia demostrable.
- **El margen que se le había dado (+3,1 a +8,2) era demasiado angosto:** sorteaba empresas y no años. Por año, toda menos app: 2022 +3,7; 2023 +10,2; 2024 +8,9; 2025 −0,7. Media 5,5 ± 8,0: **incluye el cero**.
- **Datos malos de la prueba** (no de la app): valor en bolsa de BTU 2018 y 2019 y de LIN 2017, ejercicios duplicados de ATI, compras posteriores a una separación o fusión (T, SPGI, AMD 2022) y 161 compras con el último ejercicio de más de 200 días. Sin todo eso (836 compras): app 60,5, toda 67,3. No cambia nada.
- **A favor:** dice barata y era cara, o al revés, 5,0 % contra 8,2 % de la app.
- **Falta:** un año de recesión, empresas desaparecidas, bancos, seguros y REIT. **Posición: no encenderla todavía.**

## Dónde acierta más, qué cambiaría hoy y qué dice la bibliografía (28/12/2026, a la tarde; `justo_15_donde_sirve.py`)
- **La ventaja sale de una de cada cuatro compras.** Si esperan que la ganancia baje más de 5 % (194), la app acierta 46 de cada 100 y la propuesta 63; si esperan que suba 25 % o más (87), 46 y 66. En las otras 740 da lo mismo: 68 y 69.
- **Hoy hay muchas más subas grandes que en la prueba:** esperan 40 % o más en 12,5 % de las empresas (en la prueba, 4,9 %) y en 13 de los 19 semiconductores (en la prueba hubo 6 compras así). Ocho empresas saltarían de cara a barata (AMD, AVGO, MRVL, LRCX, KLAC, AMAT, WDC y HHPD). En la prueba hubo 9 saltos así: 5 bien, 2 a medias y 2 al revés (Southwest, Halliburton).
- **A favor, en los libros:** los múltiplos con la ganancia esperada explican mejor los precios que los de la ganancia pasada (Liu, Nissim y Thomas, Journal of Accounting Research, 2002). Pero miden cercanía al precio de mercado, no qué acción está mal valuada: lo aclaran ellos mismos (Financial Analysts Journal, 2007).
- **En contra:** los analistas exageran en las que vienen creciendo rápido, y esas después rinden menos (Bordalo, Gennaioli, La Porta y Shleifer, Journal of Finance, 2019, que confirma a La Porta, 1996). En las cíclicas, los pronósticos «no predicen el ciclo»: suben siempre, estén arriba o abajo (McKinsey, 36 empresas de EE.UU., 1985 a 1997).
- **Los libros y la prueba propia no coinciden en las cíclicas:** en semiconductores, materiales y energía (195 compras) la propuesta mejora más que en el resto: 54,9 → 69,7; en las demás, 63,6 → 66,9. Son cuatro años sin una caída larga del ciclo. Por la regla del aparato calibrado, se frena: ni encenderla ni sacarle las cíclicas (con las cíclicas como hoy, la ventaja baja a 2,7 ± 5,2).
- **Posición:** el puntaje sigue con la historia; lo que esperan los analistas, como información aparte (la segunda opinión, ya armada y apagada), primero en fotos. PRELIMINAR lo de los tamaños y las cíclicas: sin placebo ni revisor propios.

## La propuesta con un freno (28/12/2026, noche; `justo_16_freno.py`)
Pregunta de Guille: «¿pero por qué fuera? Si las pruebas daban mejor que la app hoy». Tiene razón en parte: se le pidió a su propuesta una seguridad que el método de hoy tampoco tiene.
**Freno:** ninguna empresa pasa de cara a barata, ni al revés, solo por lo que esperan los analistas; se queda en razonable.

| 1.021 compras | acierta el lado | dice barata y era cara, o al revés | contra la app, por año (2022 a 2025) |
|---|---|---|---|
| app de hoy | 61,9 | 8,2 % | |
| propuesta entera | 67,5 | 5,0 % | +3,7 / +10,2 / +8,9 / −0,7 (media 5,5 ± 8,0) |
| **con el freno** | **66,7** | **4,3 %** | +3,2 / +9,1 / +7,4 / −0,7 (media 4,7 ± 7,0) |
| como mucho una categoría | 66,5 | 5,9 % | +2,8 / +9,1 / +7,4 / −1,1 |
| solo la baja | 65,3 | 6,3 % | +2,3 / +6,1 / +6,7 / −1,5 |

- Sorteando empresas, el freno le saca a la app entre 2,1 y 7,4 puntos; por año, el margen sigue incluyendo el cero.
- Placebo (60 sorteos): 57,7 (55,2 a 59,7): la mejora desaparece. Respuesta conocida (749): 71,0 con la verdad, 65,3 con el pronóstico, 58,5 la app.
- Saltos en la prueba: de cara a barata, 9 (5 eran baratas, 2 razonables, 2 caras); de barata a cara, 14 (7 eran caras, 2 razonables, 5 baratas).
- **Hoy** (caché del 24/12, copia aparte con la llave en True): cambian de categoría 79 y de lado 51; el freno alcanza a 8, todas de cara a barata y todas de chips: AMD, MRVL, LRCX, KLAC, WDC, HHPD, AMAT y AVGO.
- **Posición nueva:** encenderla con el freno, después de verla en fotos. Falta: revisor de esta variante, un año de recesión, y que el Fair Value de las frenadas quede de acuerdo con su puntaje. Nada de esto dice que comprar «baratas» rinda más. PRELIMINAR hasta tener el revisor.

## Revisor de las tres maneras (28/12/2026, 18:32; código, datos y salida en `revisor_28-12/`; ceguera parcial: vio CLAUDE.md)
P = la suba y la baja enteras (la de Guille), Q = la app de hoy, R = con el freno. 1.021 compras, 310 empresas, código propio.
- **Acierto:** P 68,8, Q 62,2, R 67,4. P contra Q +6,6 (3,8 a 9,3 sorteando empresas; −2,3 a +15,5 tomando los años). Gana los cuatro años. Errores graves 6,4 / 10,7 / 5,9.
- **Rendimiento a un año, baratas menos caras:** P −5,8, Q −11,3, R −7,3: con ninguna las baratas rindieron más. **La prueba usaba el último ejercicio cerrado y no los últimos 12 meses:** al poner las dos al 30 de junio, el acierto queda (73,2 contra 66,2) y la ventaja en rendimiento desaparece (+0,6; −4,6 a 5,3).
- **Cíclicas (195):** 69 / 52 / 65. El resto: 69 / 65 / 68.
- **Cuando la ganancia cayó más de 10 % de verdad (244):** 52 / 35 / 48. Si los analistas no la esperaban (117): 38 contra 33, casi igual.
- **El freno (R) no convence:** en las 29 compras que frena, P acertó 19, R 5 y Q 5. Corrige la recomendación de esa tarde («encenderla con el freno»).
- **Datos para corregir en la prueba:** cuentas mezcladas en Yelp, Etsy 2024-2025, T-Mobile y Church & Dwight 2023 (no cambian el resultado).
- **Recomendación del revisor:** P al día para describir (seguridad media, media-alta en cíclicas); para prometer mejor rendimiento, ninguna. Falta 2007-2009 y 2020 con pronósticos de esa fecha: camino sin probar, web.archive.org (hay que habilitarlo).
- **Decide Guille** («para encenderla, evaluémoslo una vez que abarquemos estos pasos»). Sigue apagada.
