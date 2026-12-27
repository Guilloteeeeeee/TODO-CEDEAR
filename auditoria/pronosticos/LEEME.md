# Los pronósticos de los analistas (26 y 27/12/2026)

Interno: no va en pantalla. Contesta las preguntas de Guille del 26 y 27/12/2026: si los analistas exageran, cómo tamizarlos, por qué cada regla y si conviene usar sus números en la valuación.

## Qué está decidido (Guille, 26/12/2026)
- Se usa **cuánto esperan que cambie** la ganancia, aplicado a nuestra ganancia limpia, y no el número de ellos («sí, de acuerdo»).
- Se bajan y se archivan los de **todas** las empresas, cada trimestre (`bajar_estimaciones.py`; `tareas/renovacion_dividendos.md`, punto 8 sexies).
- Alcanzan para **dos años**. Para más adelante hace falta la **calidad**, y hay que ver cómo entra en el método de valuación («esto grabátelo»). Idea a proponer: años 1 y 2, analistas; del 3.º en adelante, la
  calidad decide cuántos años dura el crecimiento (Morningstar: 1 año sin ventaja, 10 a 15 o más con ventaja amplia) y cuánto margen de seguridad se pide.
- «De acuerdo con bajar la que sube y bajar toda la que baja» (27/12/2026); preguntó por qué la mitad.

**Espera su aprobación:** las cuatro reglas corregidas y la segunda opinión (abajo). Nada de esto toca la app.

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
