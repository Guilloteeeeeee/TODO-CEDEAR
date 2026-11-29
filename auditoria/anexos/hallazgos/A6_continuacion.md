# A6 · Sectores especiales — continuación (auditor de continuación)

Material: el mismo del primer auditor (METODOS 3.2, 4.3, 5; `scoring/dividendo_v1.py`, `scoring/dividendo.py`, `calibrar_dividendo.py`, archivos cargados a mano en `data/`). Scripts y salidas propias en `SCR/trabajo/A6b/` (`util.py` tiene la función `variante`, que recalcula la base cambiando variables y vuelve a aplicar ajustes y topes; probada: con cero cambios da el mismo puntaje en las 158 en las versiones 2 y 3). Control previo: recalculé las 158 con la herramienta común y las cinco versiones dan idéntico a `auditoria/resultado_5_versiones.json` (0 diferencias). El grupo de la entrada (`TICKER_TO_SECTOR`) coincide con el `sector` del cache que usa `capa` (3.1 y 3.2) en las 158.

## Qué estaba pendiente y qué hice
- **Punto 1 del encargo (grupo correcto)**: el primer auditor listó las 22 de los grupos especiales, pero no revisó si hay empresas fuera de esos grupos que deberían estar adentro, ni el resto de la app. Hecho (`c02_grupos.txt`, `c03_app.py`): ninguna de las 158 está en un grupo equivocado de forma grosera; aparecen dos casos de régimen discutible (Blackstone como banco, A6-14; minoristas fuera de «Consumo Básico», A6-19) y fondos de clientes en ADP y Marsh (complemento de A6-05). En la app hay 34 de «Bancos y seguros», 3 REITs y 8 utilities; ningún REIT ni utility de la app quedó fuera de las 158 salvo KEPCO, Sabesp, Oklo y Talen (las dos últimas sin dividendo).
- **Punto 2 (datos a mano: fecha, vigencia)**: el primer auditor revisó fuentes y requisitos del CET1, pero no las fechas ni si el código controla el vencimiento. Hecho: A6-17.
- **Punto 3 (coherencia de REITs sobre 75)**: no estaba tratado. Hecho en «Complementos» (pesos efectivos por sector).
- **Punto 6 (financieras propias)**: el primer auditor midió cobertura y deuda; faltaba ver que el payout de flujo libre sigue siendo el consolidado (A6-13) y el perímetro de la cobertura de GM (A6-22).
- **Versión 1 en sectores especiales (sección 3.2)**: estaba «no medido» (A6-08) y el último script del primer auditor (`s09_resto`) la calculó pero no llegó a escribirla. Hecho: A6-20, A6-21 y complemento sobre National Grid.
- **NextEra (intereses pagados)**: el primer auditor probó con y sin `solo_pagados` y le dio igual, sin explicar por qué ni medir la sensibilidad. Hecho: A6-15.
- **Utilities: «EPS Payout Normalizado» del Word** y **ventas de National Grid**: no tratados. Hechos: A6-16 y A6-18.
- **Verificación de todas las cuentas del primer auditor** (A6-01, 02, 03, 04, 05, 06, 07, 08, 09, 10 y la tabla del punto 2): rehechas con scripts propios (`c04_verif.py`, `c05_verif2.py`, `c06_punto2.py`). Todo coincide salvo dos conteos de A6-05 y A6-06 que valen para la versión 2 y no para la 3 (ver «Correcciones»).

## Hallazgos nuevos

### A6-13 · Financieras propias: el cambio 4 arregla cobertura y deuda, pero el payout de flujo libre sigue siendo el consolidado (Toyota y GM pierden por eso 20 de 20)
- Versión(es): 2 / 3 (y 3.1 / 3.2)
- Dónde: METODOS 5 (cambio 4) y 4.2 (payout de flujo libre) · `scoring/dividendo_v1.py`, líneas 340-343 y 360 (`fcf_pay` con `Flujo de efectivo libre` y `Dividendos pagados` consolidados; la regla de `financiera_propia` solo toca las líneas 266-287 y 399-407) · `data/financieras_propias.json` (no tiene campo de flujo libre ni de inversión)
- Tipo: inconsistencia del método (la razón del cambio 4 vale igual para el flujo libre) + problema de datos
- Gravedad: media
- Evidencia: el flujo libre es el flujo operativo menos la inversión en activos fijos. En las automotrices con financiera, la inversión que anota Yahoo es enorme frente a su flujo operativo: Toyota, 12 meses, flujo operativo 4,13 billones de yenes contra inversión 5,31 → flujo libre −1,18 → payout 999 % → 0 de 20; GM, flujo operativo 23,2 mil millones de dólares contra inversión 22,6 → flujo libre 0,6 contra dividendos de 1,17 → payout 193 % → 0 de 20. En cambio PACCAR (67 %), Deere (54 %), Caterpillar (30 %), IBM (45 %) y Ford (47 %) dan valores normales. Qué parte de esa inversión son autos y camiones comprados por la financiera para alquilar no está en el material (no hay filas por segmento): no verificable con el material. El mecanismo sí: la regla de Guille («cobertura y deuda del negocio industrial, como SSD») no llega al flujo libre, y el payout de flujo libre es «payout principal»: en zona crítica también anula el premio (línea 515).
- Efecto medido (sensibilidad, `c07_nuevos.py`): si el flujo libre del negocio industrial diera zona gris o segura: Toyota versión 3 74 → 86 o 97 (de «Seguro» a «Muy seguro»), versión 2 66 → 77 u 88; GM versión 3 62 → 72 u 80 (techo de errático), versión 2 47 → 57 o 67. Honda queda en 20 por los topes. SSD: Toyota 50, GM 60 (subir las aleja de SSD, lo que no prueba nada en ningún sentido).
- Qué propondría (Guille decide): A. dejarlo y anotarlo como límite conocido (pro: no agrega datos a mano; contra: el método castiga a Toyota y GM con el mismo efecto que la regla quiso sacar en cobertura y deuda). B. cargar en `financieras_propias.json` el flujo operativo y la inversión del negocio industrial (Toyota publica «Non-Financial Services Businesses»; GM publica el flujo del negocio automotor) y usarlos en el payout de flujo libre (pro: coherente con el cambio 4; contra: más datos a mano que renovar cada trimestre). C. en las empresas de la lista, no usar el payout de flujo libre y repartir sus 20 puntos (contra: saca la variable que el Word pone primera en el pilar fundamental).

### A6-14 · Blackstone (administradora de fondos) se mide con el régimen de bancos: queda sin cobertura de intereses, sin deuda y sin medida de capital
- Versión(es): 2 / 3 (y 3.1 / 3.2); en la 1 también va como banco
- Dónde: METODOS 4.3 (fila «Bancos y seguros») · `scoring/dividendo_v1.py`, líneas 248 (`if not banco`), 394 y 457 · `config/sectors.py` (BX en «Bancos y seguros») · `data/cet1_bancos.json` (BX «no_aplica: administradora de fondos») · Word, Matriz de Excepciones, «Bancos y Aseguradoras»: desactiva payout de flujo libre, deuda neta ÷ EBITDA, EBIT ÷ intereses y prueba ácida porque «La deuda (depósitos) es su insumo operativo»
- Tipo: duda de interpretación (el código es fiel al grupo; la razón del Word no vale para una administradora de fondos, que no toma depósitos)
- Gravedad: media
- Evidencia: Blackstone no es banco ni aseguradora: no tiene depósitos ni capital regulatorio (por eso no tiene CET1). Con el régimen de bancos le quedan solo payout de ganancias (112 % → 0), payout futuro (70 % → 7), ventas (+20 % → 10) y ganancias retenidas ÷ activos (0): base 30,9 sobre 55 posibles, −25 por recorte → 6. Medida como empresa general (`grupo` de una industrial, `c07_nuevos.py`) aparece su cobertura de intereses (16,0 veces → 25 de 25) y el payout de flujo libre (115 % → 0); Yahoo no trae su deuda neta ÷ EBITDA ni su activo corriente. Resultado: 28 en las versiones 2 y 3 (base 52,5, −25 por recorte). SSD: 45.
- Efecto medido: BX pasa de 6 («Muy inseguro») a 28 («Inseguro») en las versiones 2 y 3. BX es la única administradora de fondos de las 158 (IBKR, broker, sí custodia dinero de clientes y el régimen de bancos le cabe mejor; no lo medí como general).
- Qué propondría (Guille decide): A. dejarla como banco (pro: un grupo, una regla; contra: se la evalúa sin su deuda, con una razón del Word que no le corresponde). B. medir a las administradoras de fondos como empresa general (pro: usa la cobertura de intereses, que el Word pone como variable de nivel 2; contra: una excepción más, por una empresa hoy). Las dos dejan a BX abajo de 40 por el recorte y el payout mayor a 100 %.

### A6-15 · NextEra: su cobertura de intereses está a 4 % del corte crítico, y de eso depende también su premio de aristócrata (82 → 62)
- Versión(es): 2 / 3 (y 3.1 / 3.2)
- Dónde: METODOS 2.1.4 y 4.2 (cobertura: crítica menos de 2,0) · `scoring/dividendo_v1.py`, líneas 253-258 (`solo_pagados`), 288-300 (por período: gasto → pagados) y 515 (premio anulado con cobertura crítica) · `data/intereses_manuales.json` (NEE, `solo_pagados`)
- Tipo: duda de interpretación (sensibilidad de una decisión de Guille; no es error)
- Gravedad: baja
- Evidencia: datos de NEE (miles de millones de dólares): resultado operativo 12 meses 8,35 y 2025 8,02; intereses pagados 12 meses 4,01; gasto por intereses 2025 4,57 (2024: 2,23; 2023: 3,32; sin dato de 12 meses). Cobertura usada: 8,35 ÷ 4,01 = 2,08 → gris (10 de 25). (1) Por qué el primer auditor obtuvo lo mismo con y sin `solo_pagados`: Yahoo no trae el gasto de 12 meses, así que en el período «12 meses» el código ya cae en los intereses pagados (línea 290); hoy `solo_pagados` no cambia nada. (2) Sensibilidad: con intereses pagados de 4,17 (4 % más) la cobertura baja de 2,0 → 0 de 25 y se anula el premio de aristócrata (+10). Lo mismo pasaría si se midiera con el último año fiscal (8,02 ÷ 4,57 = 1,75). Recalculado (`c07_nuevos.py`): versión 3 82 → 62, versión 2 71 → 52 (las dos bajan una categoría).
- Efecto medido: sin efecto hoy; con una suba chica de los intereses pagados, 20 puntos y una categoría.
- Qué propondría: no cambiar nada del método por esto; anotar en la ficha (o en la renovación trimestral) que NEE está en el borde. Si Guille quiere menos saltos, la opción sería graduar la cobertura de las utilities (otra discusión de método, sin respaldo en el Word).

### A6-16 · Utilities: el Word pide payout sobre «EPS normalizado» y el código usa la ganancia contable diluida (sin efecto hoy)
- Versión(es): 2 / 3
- Dónde: Word, «Utilities Reguladas»: «1. EPS Payout Normalizado» y «payout sobre EPS ajustado (S&P Global)» · METODOS 4.3 (dice «ganancia por acción de 12 meses», sin aclarar que no es la normalizada) y 7.2 (no lo lista entre las interpretaciones) · `scoring/dividendo_v1.py`, líneas 351-356 (`Ganancia por acción (diluida)` de Yahoo)
- Tipo: duda de interpretación (desvío del Word no documentado)
- Gravedad: baja (sin efecto hoy)
- Evidencia: la ganancia contable de las utilities mueve mucho por coberturas valuadas a mercado y ventas de activos. Payout con la ganancia contable: CEG 13,7 %, NEE 44,9 %, NGG 60,4 %, VST 12,4 %. Como aproximación de la normalizada se puede usar el payout futuro de la misma salida (dividendo ÷ ganancia estimada por los analistas, que estiman sobre la ganancia ajustada): CEG 12,8 %, NEE 57,5 %, NGG 49,5 %, VST 8,6 %. Las cuatro quedan en zona segura (< 70 %) de las dos formas.
- Efecto medido: sin efecto hoy.
- Qué propondría: A. dejarlo y anotarlo en METODOS 7.2 como interpretación (pro: dato automático; contra: una utility con una ganancia contable inflada por una venta puede verse segura). B. usar el menor (o el mayor) payout entre la ganancia contable y la estimada del año en curso. Contra de B: las estimaciones vencen a los 130 días y no siempre están.

### A6-17 · CET1, solvencia y FFO ÷ Deuda no tienen vencimiento en el código (el FFO de los REIT sí)
- Versión(es): 2 / 3
- Dónde: `calibrar_dividendo.py`, `calcular_todo`, líneas 168-171 (toma `cet1`, `requisito`, `solvencia` sin mirar `hasta`) · `scoring/dividendo_v1.py`, `ffo_deuda_sp` (líneas 633-642, sin fecha) · comparar con `scoring/dividendo.py`, `ffo_vigente` (VIGENCIA_FFO 200 días) y `dividendo_v1.py` línea 273 (financieras propias: solo una nota, el dato se sigue usando) · METODOS 2.1.7 («los renueva la tarea trimestral»)
- Tipo: problema de datos (falta un control)
- Gravedad: baja (sin efecto hoy)
- Evidencia: antigüedad al 10/11/2026 (fecha de cálculo): CET1 de los 10 bancos, 41 días (30/09/2026); solvencia de Aegon, 133 días (30/06/2026; el archivo dice que falta la del 3T); FFO ÷ Deuda de NEE, 314 días (año 2025) y de NGG, 224 días (año al 31/03/2026); financieras propias con año 2025, 314 días, y Toyota/Honda, 224 días. Ninguna de las 158 tiene hoy la nota «renovar». Si la tarea trimestral fallara, el CET1 o la solvencia viejos se seguirían usando sin aviso; con el FFO de los REIT, en cambio, el dato vencido se deja de usar.
- Efecto medido: sin efecto hoy.
- Qué propondría: agregar el mismo control que tiene el FFO: datos trimestrales (CET1, solvencia, AFFO) con 200 días; datos anuales (FFO ÷ Deuda, financieras con `anio`) con unos 15 meses, porque se publican una vez por año (con 200 días se perdería el de NEE, que es el último publicado). Qué hacer al vencer (sacar la variable o mostrar aviso) lo decide Guille.

### A6-18 · National Grid: ventas −6,5 % anual con negocios vendidos dentro de la ventana, y no está en `ventas_comparables.json`
- Versión(es): 2 / 3
- Dónde: METODOS 4.2 (crecimiento de ventas, 3 años) y 5 (cambio 11, ventas comparables) · `scoring/dividendo_v1.py`, líneas 379-391 · `data/ventas_comparables.json` (UL, DD, KMB, IP, HON; no NGG)
- Tipo: problema de datos (posible; no verificable con el material)
- Gravedad: baja
- Evidencia: ventas de NGG en libras (miles de millones): año al 31/03/2023 21,66; 2024 19,85; 2025 18,38; 2026 17,69 → −6,53 % anual → 0 de 10. En esos años hubo operaciones discontinuadas: resultado neto contra resultado de operaciones continuas: 2023 7,80 contra 2,71; 2024 2,29 contra 2,22; 2025 2,90 contra 2,83. Si las ventas de 2023 de Yahoo incluyen negocios después vendidos (como pasa en las cinco empresas del archivo), la caída no es comparable. Si se volvió a presentar o no, y cuánto pesa además el traslado del costo de la energía a las tarifas (que sube y baja las ventas sin tocar el margen), no se puede ver con el material.
- Efecto medido: con ventas en gris (5 de 10): versión 2 40 → 45 (de «Inseguro» a «Límite»), versión 3 42 → 47 (misma categoría); en segura: 50 y 52.
- Qué propondría: que la tarea trimestral revise National Grid para `ventas_comparables.json` con su informe anual (como se hizo con Unilever). Si no hay re-presentación, queda como está.

### A6-19 · «Consumo Defensivo (Staples / Retail)»: el corte relajado de la prueba ácida no alcanza a los minoristas de Consumo Discrecional
- Versión(es): 2 / 3
- Dónde: Word, Matriz de Excepciones, «Consumo Defensivo (Staples / Retail)», razón: «Alta rotación de inventarios y cobro inmediato» · METODOS 4.2 · `scoring/dividendo_v1.py`, línea 32 (`STAPLES = {"Consumo Básico"}`) y 464-467
- Tipo: duda de interpretación
- Gravedad: baja
- Evidencia: «Retail» puede leerse como todos los minoristas. Con el corte general, en «Consumo Discrecional»: Home Depot 0,30 (inventario 72 % del activo corriente) → 0; TJX 0,56 → 0; Ross 0,98 → 2; Advance Auto Parts 0,80 → 2; Starbucks 0,54 → 0; eBay 0,78 → 2. Con el corte de Consumo Básico: Home Depot sigue en 0; TJX y Starbucks 2; Ross, AAP y eBay 5.
- Efecto medido (`c07_nuevos.py`): versión 3: TJX 95 → 97, Ross 97 → 99, AAP 27 → 30, eBay 97 → 99, Starbucks 77 → 79; versión 2: TJX 90 → 92, Ross 97 → 100, AAP 27 → 30, eBay 97 → 100, Starbucks 67 → 69. Ninguna cambia de categoría.
- Qué propondría: A. dejarlo (efecto chico; eBay no es un minorista de inventario). B. aplicar el corte de Consumo Básico a la industria «minoristas» (Home Improvement Retail, Apparel Retail, Auto Parts). Contra de B: la lista se arma por industria, que hoy no se usa en el score. Yo lo dejaría anotado.

### A6-20 · Versión 1: bancos y aseguradoras sin ninguna medida de capital (el CET1 cargado no se usa)
- Versión(es): 1
- Dónde: METODOS 3.2 («Bancos y seguros: solo payout de ganancias, … llevada a 35») y 3.3 (pilar 2 «no se usa en bancos y seguros») · `scoring/dividendo.py`, `calcular`, líneas 545 y 569 (`35 / 15`) y 575 (`if not banco`)
- Tipo: inconsistencia del método (falta la variable que el propio Word y la versión 2 consideran la principal en bancos)
- Gravedad: baja (la versión 1 es la más vieja; el código hace lo que dice su método)
- Evidencia: en la versión 1 un banco se mide con payout de ganancias (35 de 35 en los 10 bancos: payout entre 21 y 42 %), historial, suba de ganancias, sector («Cíclico», 0 de 5 para todos) y tendencia. El capital no entra: American Express, con CET1 10,9 % (zona gris en las versiones 2 y 3), saca 87, más que JPMorgan (82, CET1 13,9 %) y Morgan Stanley (82, 14,9 %); Goldman 87, Schwab 90, Citi 74. El orden de la versión 1 entre bancos sale del historial y no de la solidez.
- Efecto medido: no hay una variante definida para medir; es un rasgo de la versión 1.
- Qué propondría: si Guille sigue con la versión 1 (o una combinación), sumar el CET1 (y la solvencia en aseguradoras) al pilar 1 o 2 de los bancos. Si sigue con la 2 o la 3, ya está cubierto.

### A6-21 · Versión 1, REITs: Realty Income pierde 8 de 35 puntos por estar 0,3 sobre el escalón de 75 % (77 contra 85)
- Versión(es): 1
- Dónde: METODOS 3.2 (Utilities y REITs: «hasta 75 → 35 · 85 → 27») · `scoring/dividendo.py`, línea 37 (`ESC_UR_PAYOUT`) y 503-521 (FFO de `ffo_reit.json`, el mejor de 12 meses y último año; payout = dividendo anual por acción ÷ FFO)
- Tipo: inconsistencia del método (efecto de borde de una escala con escalones grandes)
- Gravedad: baja
- Evidencia: payout de O = 3,26 (dividendo anual actual, cache) ÷ 4,33 (FFO normalizado de 12 meses, `ffo_reit.json`) = 75,3 % → 27 de 35. Con 75,0 % (FFO de 4,347) el pilar 1 da 35 y el puntaje 85 en lugar de 77 (de «Seguro» a «Muy seguro»; recalculado con `SD.calcular`). Además mezcla el dividendo de hoy con el FFO pasado, mientras que las versiones 2 y 3 usan dividendos pagados y AFFO de los mismos 12 meses (73,2 %). Prologis (69,4 %) y Welltower (54,9 %) están lejos del escalón.
- Efecto medido: 1 empresa, 8 puntos y una categoría, por 0,3 puntos de payout.
- Qué propondría: si se usa la versión 1: A. dejarlo (es su escala); B. medir el payout del REIT con dividendos pagados y FFO (o AFFO) del mismo período, como la 2 y la 3. Ninguna de las dos quita el salto de 8 puntos en el borde.

### A6-22 · GM: la cobertura de intereses divide el resultado consolidado (con GM Financial) por los intereses del negocio automotor
- Versión(es): 2 / 3 (con y sin la regla de financieras: la regla no toca la cobertura de GM porque el archivo no trae `intereses`)
- Dónde: `data/financieras_propias.json` (GM: «Intereses: Yahoo ya trae los del negocio automotor»; nota general: «ebit … si falta, el consolidado») · `scoring/dividendo_v1.py`, líneas 279-300
- Tipo: problema de datos (perímetro)
- Gravedad: baja (no verificable con el material)
- Evidencia: resultado operativo de 12 meses 4,34 mil millones (consolidado, incluye lo que gana GM Financial) ÷ gasto por intereses 0,64 (solo automotor) = 6,8 → segura. El resultado de GM Financial no está en el material (no hay filas por segmento). Cuenta: si GM Financial aporta más de 1,14 mil millones (4,34 − 5 × 0,64) al resultado consolidado de 12 meses, la cobertura del negocio automotor baja de 5,0 y pasa a gris. El primer auditor señaló el mismo problema de perímetro en el EBITDA (deuda) y en Toyota; en GM es en la cobertura.
- Efecto medido (sensibilidad): con cobertura en gris, GM versión 3 62 → 47 (de «Seguro» a «Límite»), versión 2 47 → 32.
- Qué propondría: en la renovación trimestral, cargar `ebit` del negocio automotor de GM (GM publica «EBIT-adjusted» por segmento) para que numerador y denominador sean del mismo perímetro.

## Correcciones y complementos a hallazgos existentes
- **A6-05 (corrección menor de conteo)**: «con el corte general para todas las asset-light cambian 24 puntajes» vale para la **versión 2**; en la **versión 3 cambian 18** (el tope 99 y techos absorben el resto). Las categorías que cambian sí son las que dice (versión 3: MRK 79 → 82, PFE 59 → 62; versión 2: además TMO 79 → 82). «Si vuelven al corte general solo hardware y semiconductores: cambian 10 puntajes»: 10 en la versión 2, **6 en la 3**. Verifiqué los conteos de zonas (20 críticas, 18 grises, 11 seguras sobre 49) y las 26 que pierden puntos solo por el corte propio: coinciden.
- **A6-05 (complemento)**: en ADP y Marsh la prueba ácida mezcla los fondos de clientes: ADP tiene activo corriente 52,8 mil millones y pasivo corriente 51,4 con caja propia de 3,3 (el resto son sobre todo fondos de sus clientes de nómina); da 1,03 → 2 de 5. Marsh 1,09 → 2. La cifra separada de fondos de clientes no está en el material.
- **A6-06 (corrección menor)**: «13 bajan entre 2 y 5 puntos» es la **versión 2**; en la **versión 3 son 12** (Costco queda en 99 por el tope). Kimberly-Clark (62 → 57) y Coca-Cola FEMSA (42 → 39) cambian de categoría en las dos: correcto.
- **A6-09 (complemento)**: Ford y Honda quedan en 20 por **dos** topes a la vez: freno por pérdida (resultado neto negativo en el último año) y cobertura menor a 1,5 (−4,71 y −2,11). Con o sin la regla de financieras, y aunque se corrigiera el perímetro, el freno por pérdida las deja en 20. Lo demás de A6-09 verificado (PACCAR 65 → 80, Deere 60 → 80, GM 47 → 62, IBM 92 → 99, Toyota 66 → 74, CAT 99 igual). Ver además A6-13 y A6-22.
- **A6-04 (verificado y complemento)**: los siete con payout de flujo libre mayor a 100 % son los que dice (C, GS, JPM, MS y NGG 999; NEE 124; BX 115); el mayor rendimiento de las 158 es Verizon 6,1 %. En los REIT el payout de flujo libre hoy no pasa 100 % (O 73 %, PLD 71 %, WELL 66 %), así que en ellos la segunda condición de la trampa no se cumpliría hoy.
- **A6-01, A6-03, A6-07, A6-08, A6-10**: rehechos, coinciden exactamente. En A6-01 opción C falta el número de la versión 2 para AXP: 69 → 88 (BNY y USB 80 → 99).
- **A6-11 (complemento)**: Prologis tiene su payout de AFFO en 78,9 %, a 1,1 puntos del corte de 80 %; en gris bajaría de 99/100 a 88 (sigue «Muy segura»). Si el AFFO de Realty Income vence o falta, la variable no cuenta y O baja de 93 a 86 (dato del script `s09_resto` del primer auditor, verificado).

## Complementos a los aportes para los puntos pendientes

### Punto 2 (FFO ÷ Deuda en utilities)
- Tabla del primer auditor rehecha con mi script (`c06_punto2.py`): coincide en las 32 celdas.
- Dos datos que suman a la decisión: (1) el FFO ÷ Deuda de NEE es del año 2025 (314 días al cálculo) y el de NGG del año al 31/03/2026: si se agrega un vencimiento (A6-17), tiene que ser anual; (2) en NEE la cobertura de intereses está en el borde (A6-15): su puntaje de la versión 3 depende más de eso (20 puntos) que de la opción de peso del FFO ÷ Deuda (75 a 90 entre las cuatro opciones). La recomendación del primer auditor (7,5 + 7,5 también en la versión 2) no cambia con esto.

### Coherencia de las bases por sector (punto 3 del encargo)
Peso efectivo de cada variable sobre 100, cuando todas tienen dato:
- **REITs (75 posibles)**: cobertura de cargos fijos 33,3 · AFFO 26,7 · deuda 20,0 · ventas 13,3 · ácida 6,7. Fiel al Word (desactiva payout futuro sobre ganancias y ganancias retenidas, «manteniendo el peso en puntos» de lo que reemplaza). Consecuencia: el REIT no tiene variable hacia adelante (no hay AFFO futuro), y la prueba ácida pesa más que en una general (ver A6-10).
- **Bancos, versión 3 (70 posibles)**: CET1 35,7 · payout de ganancias 28,6 · payout futuro 21,4 · ventas 14,3. **Versión 2 (80)**: 31,3 · 25 · 18,8 · 12,5 · ganancias retenidas 12,5.
- **Aseguradora con solvencia (Aegon, versión 3)**: solvencia 25 + payout 20 + ganancias retenidas 10 = 55 (le faltan payout futuro y ventas): la solvencia pesa 45 % de su base.
- **Utilities, versión 2 (110 → 100)**: la deuda (deuda neta ÷ EBITDA + FFO ÷ Deuda) pesa 22,7 contra 15 en el resto.

### Punto 3 (bloque de ciclo) y punto 4 (3.1 o 3.2), solo lo que toca a mi área
- Todo «Bancos y seguros» recibe la resta de banco, incluidas aseguradoras de daños (Travelers), un broker (IBKR) y una administradora (BX), que no tienen la exposición al crédito que justifica la resta. En la 3.2, el techo de 80 por variable principal fuera de zona segura alcanza a los cinco bancos con CET1 entre 10,0 y 10,9 % y a NEE (deuda neta ÷ EBITDA crítica). No lo medí en detalle (área de A8).

### Punto 8 (bordes del corte crítico)
- Verificado: ningún banco ni aseguradora tiene payout de ganancias o futuro en 75 % (rango 13-42 % y 16-37 %, salvo Aegon 70,9 % y Blackstone 112 % y 70 %). Sin efecto hoy.

### Punto 11 (qué cambiar antes de mostrar), en mi área, por orden
1. Régimen de las financieras propias completo: flujo libre (A6-13) y perímetro de la cobertura de GM (A6-22).
2. Blackstone como empresa general o anotada (A6-14).
3. Vencimiento de los datos cargados a mano (A6-17).
4. Revisar National Grid en ventas comparables (A6-18).
El resto (A6-15, A6-16, A6-19, A6-20, A6-21) son anotaciones sin efecto hoy o de la versión 1.

## No verificable con el material
- Cuánto de la inversión de Toyota y GM es compra de vehículos para alquilar de sus financieras, y su flujo libre del negocio industrial (A6-13).
- El resultado de GM Financial dentro del resultado operativo consolidado de GM (A6-22).
- Si National Grid volvió a presentar sus ventas sin los negocios vendidos, y cuánto pesa el traslado del costo de la energía (A6-18).
- Los fondos de clientes de ADP y Marsh dentro de su activo y pasivo corriente (complemento de A6-05).
- La ganancia normalizada de cada utility (A6-16; usé la estimación de analistas como aproximación).
- Lo ya listado por el primer auditor (CET1 de fuentes secundarias, solvencia de AIG y Travelers, AFFO y FFO de los REIT, FFO ÷ Deuda de S&P de CEG y VST).

## Resumen de gravedades (hallazgos nuevos)
Alta: 0 · Media: 2 (A6-13, A6-14) · Baja: 8 (A6-15 a A6-22). Correcciones a hallazgos existentes: 2 (conteos de A6-05 y A6-06, solo de versión); complementos: A6-01, A6-04, A6-05, A6-09, A6-11. Errores de programación nuevos: ninguno; son decisiones de método, interpretaciones y datos de perímetro.
