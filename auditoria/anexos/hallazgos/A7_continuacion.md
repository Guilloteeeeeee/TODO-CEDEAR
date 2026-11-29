# A7 · Estadística de la comparación — continuación (auditor A7b)

SCR = `/tmp/claude-0/-home-user-TODO-CEDEAR/7c37991f-5c1f-5c83-9ebd-d8ce4b904e42/scratchpad`. Scripts y salidas en `SCR/trabajo/A7b/` (cada punto cita su script). Material: `SCR/repo/auditoria/resultado_5_versiones.json`, solapas en `SCR/material/xlsx/`, `data/referencias/ssd_2026-11-21.json`, historial de git de `/home/user/TODO-CEDEAR` (solo lectura: `git show`, `git log`). No modifiqué nada del repo ni de `SCR/repo`.

## Qué estaba pendiente y qué hice

1. **Verificación independiente de los números del primer auditor** (no estaba hecha con otro código): rehice con scikit-learn, scipy y statsmodels kappa simple, lineal y cuadrático, matrices de confusión, Spearman, Pearson, error medio, sesgo, McNemar exacto y error por categoría de SSD (`v01_verificar.py`, `v01_salida.txt`). **Todo da igual** a lo de A7-01 a A7-05.
2. **Solapa Puntajes sin verificar en el texto** (el primer auditor la corrió en `s08` pero no la escribió): 2.684 celdas (puntaje, categoría y distancia de las 5 versiones y SSD, 158 filas) contra el JSON: **0 diferencias**; AEG figura «sin puntaje» en la versión 2, como dice la nota de la solapa Cómo leer.
3. **Resultados corridos pero no escritos** (`SCR/trabajo/A7/s08_salida.txt`): decenas contra bordes en SSD, sensibilidad y especificidad, sesgo por sector con intervalos, redondeo de ,5 y recortes por año. Los volqué abajo (complementos a A7-02 y A7-06, hallazgos A7-13 y A7-15) después de verificarlos.
4. **Medidas que el encargo pedía y faltaban en el texto**: matrices 5×5 de cada versión y error medio por categoría de SSD de las versiones 1 y 2 (estaban solo en las salidas): ver complemento a A7-03.
5. **Nuevo**: convención del borde (A7-11), estabilidad de SSD entre la carga del 10-11/11 y la del 21/11, muestra «nueva» natural para la versión 1 (A7-12), discriminación de las riesgosas con AUC (A7-13), potencia estadística (A7-15), acuerdo entre la 3.1 y la 3.2 (complemento a A7-04).
6. **Script `s09_cv_bloque.py` del primer auditor, escrito y nunca corrido** (validación cruzada solo del bloque de ciclo, orden fuera de la muestra, comparación pareada contra una recalibración trivial): lo corrí sin cambiar su lógica (`s09b_cv_bloque.py`, `s09b_salida.txt`) → A7-14.
7. **Validación cruzada por mitades de A7-07 y A7-08** (entrena con 79 de 158; podía ser pesimista): la repetí con 5 y 10 partes (`v04_kfold_recta.py`) → complemento a A7-08 y corrección a A7-07.
8. **Validación con recortes reales («opción intermedia, que no hice», A7-10 c)**: hecha en parte con los estados de 2019 de la SEC y los recortes de 2020-21 (`v05_recortes_2020.py`, `v05b_salida.txt`) → A7-16 y corrección a A7-10.

## Hallazgos nuevos

### A7-11 · Toda la ventaja de las 3.1 y 3.2 depende de una convención que no se puede verificar: si para SSD el borde fuera con la categoría de arriba, la versión 1 empata o gana
- Versión(es): todas (sobre todo 1 contra 3.1 y 3.2)
- Dónde: METODOS 1 («el borde va con la categoría de abajo: 80 es seguro»); solapa Cómo leer («Categorías (las de SSD): … 61-80 segura»); `auditoria/calcular_5_versiones.py` `cat` (línea 43)
- Tipo: duda de interpretación (supuesto no verificado del que depende la comparación)
- Gravedad: media (no cambia ningún puntaje, pero la conclusión «la 3.1 y la 3.2 coinciden mucho más con SSD» se sostiene solo con esa convención)
- Evidencia (`trabajo/A7b/v02_borde_ssd_holdout.py`, salida `v02_salida.txt`, parte a): misma categoría con SSD según dónde va el borde (20/40/60/80):

  | Versión | Planilla (borde abajo en las dos) | SSD con borde arriba, la app abajo | Borde arriba en las dos |
  |---|---|---|---|
  | V1 | 35,4 % | **48,7 %** | 48,7 % |
  | V2 | 32,5 % | 47,1 % | 45,2 % |
  | V3 | 28,5 % | 45,6 % | 46,8 % |
  | V3.1 | **56,3 %** | 46,8 % | 47,5 % |
  | V3.2 | 54,4 % | 48,1 % | 53,2 % |

  - Con el borde arriba, las 27 empresas con 80 de SSD pasan a «Muy segura» y las 20 con 60 a «Segura»: SSD queda con 57 «Muy seguras» en lugar de 30. Las versiones 1 a 3, que ponen alto (A7-03), pasan a acertar más; la 3.1, que comprime arriba de 60, pierde. La diferencia de +20,9 puntos de la 3.1 sobre la 1 se vuelve −1,9; ninguna versión se separa de las otras.
  - Es la otra cara de A7-02: 55 de 158 puntajes de SSD están en un borde, así que la convención decide la categoría de más de un tercio de la referencia.
  - **Lo que sugiere el material sobre la convención de SSD** (parte b): en la lista completa (160 con número), justo arriba de un borde hay 41 (2 empresas), **61 (6: AVY, COP, ERIC, MSI, NVS, PLD)** y 81 (1, PCAR); justo abajo, 39 (0), **59 (0)** y 79 (1). De los 42 valores que no son decena ni 99, 9 están en 41/61/81 y 1 en 39/59/79. En una escala que casi siempre usa decenas, que aparezca seis veces el 61 y nunca el 59 encaja con que 61 sea el primer puntaje de «Segura» (o sea, que 60 sea «Al límite», como supone METODOS 1). Es una pista, no una prueba: el método de SSD y su tabla de categorías no están en el material.
- Efecto medido: ningún puntaje cambia. Si la convención real de SSD fuera la otra, las cinco versiones quedarían entre 45 y 53 % y la elección entre ellas no podría apoyarse en la concordancia.
- Qué propondría: (a) que Guille confirme en la página de SSD qué categoría corresponde a un 60 y a un 80 exactos (pro: un dato de 5 minutos que decide si la tabla de Concordancia vale; contra: ninguno); (b) mientras tanto, presentar la concordancia también con la tolerancia en los bordes de A7-02, que no depende de la convención.

### A7-12 · La versión 1 también está «calibrada contra SSD»: en las 21 empresas con que se ajustó acierta el 66,7 %, en las demás cerca del 30 %
- Versión(es): 1 (y, en menor medida, 3); comparación con 3.1 y 3.2
- Dónde: METODOS 1 («Versión 1 … con los 3 ajustes de la primera calibración y las decisiones del 10 y 11/11»); `calibrar_dividendo.py`, diccionario `SSD` (líneas 31-41; historia en git: 21 empresas el 10/11 en el commit `2cfea39`, 64 el 11/11 en `f40103a`; la lista completa llega el 21/11, commit `44eb9e2`); `PENDIENTES_01-12.md` (entradas del 10 al 11/11: pesos y ajustes elegidos mirando la diferencia con SSD)
- Tipo: duda de interpretación (sobreajuste de la versión 1; la comparación no es «limpia» para ninguna versión)
- Gravedad: media (pesa en el punto 11: la versión 1 se compara con las 3.1 y 3.2 como si fuera la única sin ajuste, y no es así)
- Evidencia (`v02_borde_ssd_holdout.py` partes c y d; `v03_primeras_auc_potencia.py` parte a):
  - **SSD fue estable**: las 63 empresas que Guille cargó a mano el 10 y 11/11 con número tienen **exactamente el mismo puntaje** en la lista del 21/11 (63 de 63). La única diferencia es Philips (PHG): 73 el 11/11 y «NP» (no paga) el 21/11, ya señalada en `PENDIENTES_01-12.md` (v1.5.81). Así que la referencia no se movió en esos 10 días: lo que cambia entre grupos es el método, no SSD.
  - Misma categoría por grupo de empresas, según cuándo entraron a la comparación:

  | Versión | 21 del 10/11 (primera calibración de la V1) | 42 del 11/11 | 95 nuevas del 21/11 |
  |---|---|---|---|
  | V1 | **66,7 %** (error medio 5,7) | 28,6 % (15,2) | 31,6 % (16,6) |
  | V2 | 38,1 % (12,3) | 40,5 % (15,0) | 27,7 % (19,1) |
  | V3 | 38,1 % (11,7) | 31,0 % (16,0) | 25,3 % (19,0) |
  | V3.1 | 71,4 % (10,9) | 61,9 % (10,0) | 50,5 % (13,9) |
  | V3.2 | 61,9 % (10,2) | 69,0 % (10,8) | 46,3 % (14,3) |

  - Las 21 del 10/11 son grandes de EE.UU. (KO, PG, JNJ, PEP, MCD, ADP, TXN, ABBV, MO, VZ, T, PFE, MMM, CVX, XOM, F, NEE, O, PLD, WELL, JPM) y son «fáciles» para todas (la 3.1 acierta 71 %). Pero la versión 1 cae de 67 a 29-32 % al salir de ellas (−35 a −38 puntos), mientras que la 2 y la 3, que no se ajustaron con esas 21, caen 0 a 13 puntos. La caída extra de la 1 (unos 25 puntos sobre 21 empresas, o sea unas 5 empresas) es el sobreajuste de su primera calibración; no se puede separar con exactitud de la composición (21 empresas, intervalo ancho).
  - Las 95 empresas que aparecieron el 21/11 son más difíciles para todas: más bancos y seguros (14), industriales (13) y materiales (12). Todas las versiones aciertan menos ahí (diferencia viejas − nuevas: V1 +9,7 [−6,1; +25,0], V2 +12,0, V3 +8,1, V3.1 +14,6 [−1,3; +29,8], **V3.2 +20,4 [+5,0; +35,7]**).
  - Ninguna versión está libre: la 1 se ajustó el 10-11/11 con 21 a 64 empresas; la 3 sumó decisiones del 21 al 23/11 con la lista completa ya cargada (por ejemplo, la v1.5.82 se midió por «contra SSD la diferencia media baja a 16,7», `PENDIENTES_01-12.md`); la 3.1 y la 3.2 se eligieron el 23/11 con las 158. La única referencia que ninguna versión «vio» sería una lista nueva.
- Efecto medido: sin efecto en puntajes. Sobre las 95 que la versión 1 nunca vio al calibrarse, la ventaja de la 3.1 sobre la 1 es de 18,9 puntos (50,5 contra 31,6) y la de la 3.2, 14,7; pero ahí la 3.1 y la 3.2 sí están dentro de la muestra con que se eligieron.
- Qué propondría: (a) en el informe, no presentar a la versión 1 como «sin ajuste»: todas las versiones se miraron contra SSD; (b) para cualquier decisión futura, separar ya un grupo de empresas (o esperar una lista nueva de SSD) que no se use para elegir nada. Pro: es la única forma de saber cuánto rinde cada versión con empresas nuevas. Contra: con 158 empresas, apartar un grupo deja menos para decidir.

### A7-13 · Para ordenar a las empresas que SSD ve en riesgo, las cinco versiones son casi iguales (AUC 0,94 a 0,96)
- Versión(es): todas
- Dónde: solapa Concordancia (no tiene una medida de detección); `trabajo/A7/s08_salida.txt` parte 3 (sensibilidad y especificidad, corrido por el primer auditor y no escrito)
- Tipo: duda de interpretación (medida que falta)
- Gravedad: baja (no cambia puntajes; refuerza que la diferencia entre versiones es de escala, no de orden)
- Evidencia (`v03_primeras_auc_potencia.py` parte b). **AUC** = la probabilidad de que, tomando al azar una empresa que SSD ve riesgosa y otra que ve segura, la versión le ponga menos puntaje a la riesgosa (0,5 = azar; 1 = siempre). Ejemplo: AUC 0,95 = en 95 de cada 100 pares, la riesgosa queda abajo.

  | Versión | SSD 40 o menos (10 empresas) | SSD 60 o menos (58 empresas) | Sensibilidad con el corte de la app (SSD ≤ 40 / ≤ 60) | Especificidad (≤ 40 / ≤ 60) |
  |---|---|---|---|---|
  | V1 | 0,95 [0,91; 0,98] | 0,79 [0,71; 0,86] | 4 de 10 / 15 de 58 | 98 % / 94 % |
  | V2 | 0,94 [0,89; 0,98] | 0,82 [0,75; 0,88] | 6 de 10 / 19 de 58 | 94 % / 93 % |
  | V3 | 0,95 [0,91; 0,99] | 0,81 [0,74; 0,88] | 6 de 10 / 15 de 58 | 95 % / 93 % |
  | V3.1 | 0,96 [0,92; 0,99] | 0,83 [0,76; 0,88] | 9 de 10 / 33 de 58 | 93 % / 91 % |
  | V3.2 | 0,96 [0,92; 0,98] | 0,84 [0,78; 0,90] | 9 de 10 / 40 de 58 | 90 % / 88 % |

  - Diferencias de AUC (SSD ≤ 60), pareadas: 3.1 − 3.2 −0,017 [−0,038; +0,002]; 3.1 − 1 +0,038 [−0,025; +0,104]; 3.2 − 1 +0,055 [−0,001; +0,112]; 3.2 − 3 +0,032 [−0,017; +0,082]. **Ninguna diferencia es clara.**
  - O sea: las cinco versiones ordenan casi igual a las empresas que SSD ve flojas; lo que cambia es **dónde ponen el corte**. Con el corte de la app (40 o 60), la versión 1 y la 3 «ven» 4 a 6 de las 10 riesgosas; las 3.1 y 3.2, 9 de 10, porque bajan todo el nivel (y por eso tienen también más falsas alarmas: 6 empresas con SSD de más de 60 quedan en 40 o menos — AEG, DD, DEO, DOW, KOF, T —, contra 1 de la versión 1).
  - Solo 10 de las 158 están en riesgo para SSD (1 «Muy insegura», 9 «Insegura»): la comparación casi no mide la parte que más importa de un score de seguridad, que es separar a las pocas flojas. Con 10 casos, cada una vale 10 puntos de sensibilidad.
- Efecto medido: sin efecto en puntajes.
- Qué propondría: sumar a la solapa el AUC (o al menos la sensibilidad con la cantidad de casos al lado). Pro: muestra que la discusión 1 / 3 / 3.1 / 3.2 es sobre todo de escala y cortes, que se puede decidir aparte (A7-07). Contra: otra medida que explicar.

### A7-14 · Fuera de la muestra, el bloque de ciclo mejora el orden de verdad, pero en categorías no le gana a una recta de dos números, y sus parámetros no quedan fijados por los datos
- Versión(es): 3.1, 3.2 (bloque de ciclo)
- Dónde: METODOS 6.1 (paso 2) y 6.2 (tabla de parámetros); `auditoria/calcular_5_versiones.py` `OP1`, `OP2` (líneas 13-14); script del primer auditor `SCR/trabajo/A7/s09_cv_bloque.py`
- Tipo: regla sin respaldo (estadístico) para los valores de las restas; el bloque como idea sí tiene algo de respaldo (ver abajo y A7-16)
- Gravedad: media (pesa en los puntos 3 y 4)
- Evidencia (`trabajo/A7b/s09b_cv_bloque.py` = el `s09` del primer auditor sin cambios de lógica, salida `s09b_salida.txt`; 1.000 mitades al azar; chequeo: con el bloque en cero la réplica da la versión 3 en 158 de 158):
  - **Orden (Spearman) fuera de la muestra**: eligiendo el bloque que mejor ordena en una mitad, en la otra mitad el Spearman sube de 0,599 (versión 3) a 0,667: **+0,068** (95 % de las mitades entre −0,003 y +0,131; mejora en el 97 %). O sea, la mejora de orden de A7-03 (+0,07) **se mantiene con empresas no usadas para elegir**: no es solo ajuste.
  - **Categorías**: aplicando a las dos variantes la misma recalibración por percentiles aprendida en la mitad de entrenamiento, el bloque suma apenas **+2,6 puntos** de concordancia (−7,6 a +11,4). Y en las mismas 400 mitades, la capa completa (bloque + compresión + techo + frenos, 51.840 combinaciones) elegida con una mitad da 49,7 % en la otra, contra **51,1 %** de una recta a + b × V3 elegida con la misma mitad (diferencia −1,5 puntos; la capa gana solo en el 38 % de las mitades). Con la recta redondeada a enteros, como los puntajes de la app: 51,5 % (`s09b_salida_redondeo.txt`).
  - **Los valores de cada resta no quedan fijados**: con el resto como la 3.1, la resta por sector cíclico elegida en cada mitad fue 0 (7 %), 5 (38 %), 10 (14 %), 15 (26 %) o 20 (15 %); la de bancos, de 0 a 20 con ninguna arriba del 34 %; la de recorte en 2020-21 salió **0 en el 57 al 72 % de las mitades** (según el resto), o sea que esa resta casi no tiene apoyo en la concordancia; la de 2008-09, 10 en el 58 al 66 %.
  - Ganancia del bloque contra no tocar nada (resto como la 3): +15,7 puntos fuera de la muestra; pero eso es contra no recalibrar, y una recalibración trivial logra lo mismo (A7-07).
- Efecto medido: sin efecto en puntajes.
- Qué propondría: si Guille quiere el bloque, que lo quiera por lo que sí muestra (ordena un poco mejor y, en 2020-21, las cíclicas recortaron más: A7-16), no por la concordancia de categorías; los valores (−5, −10, −15) elegirlos por criterio y dejarlos fijos. Pro: el orden es la parte del score que no depende de la escala. Contra: la mejora es chica (+0,07) y viene de una sola referencia.

### A7-15 · Con estas 158 empresas la concordancia no puede elegir entre la 3.1 y la 3.2, ni ahora ni con más listas de SSD del mismo tamaño
- Versión(es): 3.1, 3.2 (y la validación futura de A7-10)
- Dónde: solapa Concordancia; METODOS 7.3 (opción 1 u opción 2)
- Tipo: duda de interpretación (tamaño de muestra)
- Gravedad: baja (confirma A7-04 con un número)
- Evidencia (`v03_primeras_auc_potencia.py` parte c; prueba de McNemar con 80 % de potencia y 5 % de error):
  - La 3.1 y la 3.2 discrepan en el acierto de 31 de 158 empresas (17 y 14). Para que una diferencia real de 1,9 puntos se detecte 8 de cada 10 veces harían falta **unas 4.270 empresas**; para 5 puntos, unas 610; para 10 puntos, unas 150. La app tiene 323 empresas y SSD califica 160 de ellas: el desempate no está en ningún dato posible de este tamaño.
  - Validación con recortes reales (A7-10 b): en la muestra hubo 6,3 recortes por año en promedio fuera de 2008-09 y 2020-21 (`SCR/trabajo/A7/s08_salida.txt` parte 6: 2020 tuvo 19 y 2021, 10). Para separar un grupo que recorta 8 % por año de otro que recorta 2 % hacen falta unas 206 empresas-año por grupo (con 79 empresas por grupo, unos 2,6 años); para separar 6 % de 3 %, unos 9,5 años. O sea: la validación propia es posible, pero solo para diferencias grandes entre categorías, y tarda.
- Efecto medido: sin efecto en puntajes.
- Qué propondría: decidir 3.1 o 3.2 por criterio (qué regla se puede explicar mejor), no por concordancia; si se arma la validación con recortes, medir categorías extremas (las de arriba contra las de abajo), que es lo único que el tamaño permite.

### A7-16 · Primera prueba contra recortes reales (2020-21, con datos de 2019): el payout sobre flujo libre y el sector cíclico anticiparon recortes; semiconductores y tecnología no recortaron
- Versión(es): 3 (variables y zonas), 3.1 y 3.2 (bloque de ciclo)
- Dónde: METODOS 5 y 4.2 (zonas: cobertura segura más de 5 y crítica menos de 2; payout sobre flujo libre seguro menos de 60 % y crítico más de 85 %; `scoring/dividendo_v1.py` líneas 320 y 360), METODOS 6.1 paso 2 (`CIC`); datos: `data/historico/estados.json` (año 2019, fuente SEC), historial de cada empresa en `resultado_5_versiones.json` (`crisis_2020`, `recortes`)
- Tipo: duda de interpretación (validación parcial; separa qué reglas tienen apoyo en hechos y no solo en SSD)
- Gravedad: media (es la única evidencia del material que no depende de SSD)
- Evidencia (`trabajo/A7b/v05_recortes_2020.py`, salida `v05_salida.txt`; `v05b_salida.txt`). Empresas generales (sin bancos, seguros ni REITs) con estados de 2019 en dólares e historial en 2019-21: 118; recortaron en 2020-21: 16 (BHP, BP, DAL, DIS, EQNR, F, FCX, GM, HAL, LVS, OXY, RIO, SHEL, SIEGY, SLB, TTE).

  | Variable de 2019 (zonas de la versión 3) | Zona segura | Gris | Crítica | Sin dato | AUC [IC 95 %] |
  |---|---|---|---|---|---|
  | Payout sobre flujo libre | 1 de 48 recortó (2 %) | 1 de 9 (11 %) | 3 de 8 (38 %) | 11 de 53 | 0,79 [0,51; 0,97] |
  | Cobertura de intereses (resultado operativo ÷ intereses) | 5 de 58 (9 %) | 1 de 11 (9 %) | 2 de 4 (50 %) | 8 de 45 | 0,64 [0,42; 0,86] |
  | Payout sobre ganancias (zonas 70/80, como referencia) | 3 de 66 (5 %) | 0 de 4 | 5 de 20 (25 %) | 8 de 28 | 0,66 [0,37; 0,95] |

  - Fuera de zona segura contra zona segura en el payout sobre flujo libre: 4 de 17 contra 1 de 48 (prueba exacta de Fisher p = 0,015). En la cobertura la diferencia no es clara (p = 0,35).
  - **Sector cíclico del bloque**: 15 de 75 cíclicas recortaron (20 %) contra 1 de 43 del resto (2 %), p = 0,005. Pero adentro del grupo es muy desparejo (todas las empresas con historial, `v05b_salida.txt`): Energía 7 de 13, Consumo Discrecional 4 de 15, Materiales 3 de 17, Industrial 2 de 16, **Semiconductores 0 de 11 y Hardware y servicios TI 0 de 10**. Bancos y seguros: 3 de 15 en 2020-21 y 9 de 14 en 2008-09 (las cíclicas, 17 de 66 en 2008-09).
  - Recorte previo (2008-2019): 7 de 30 recortaron otra vez (23 %) contra 9 de 88 (10 %), p = 0,12: va en la dirección esperada, sin certeza.
  - Límites (por qué es parcial): (1) solo están las empresas que hoy pagan y SSD califica (las que suspendieron y no volvieron, como Boeing, no están): eso hace que haya menos recortes de los que hubo; (2) una sola crisis, con una causa muy particular (la pandemia golpeó energía, viajes y autos); (3) faltan deuda, EBITDA y estimaciones de 2019 (los precios mensuales sí están), así que no se puede calcular el puntaje completo de 2019; (4) los estados guardados son la última versión publicada de 2019 (puede haber correcciones posteriores); (5) 16 recortes: los intervalos son anchos. El puntaje V3 de hoy contra esos recortes da AUC 0,76, pero eso es trampa: el historial de hoy ya contiene el recorte de 2020.
- Efecto medido: sin efecto en puntajes.
- Qué propondría: usar esto como evidencia de que (a) el payout sobre flujo libre con sus zonas tiene respaldo en hechos, y (b) la idea de castigar el ciclo tiene apoyo, **pero no la lista actual**: semiconductores y tecnología están adentro del bloque y en 2020-21 no recortó ninguna. Si se mantiene el bloque, revisar la lista con los recortes de 2008-09 y 2020-21 por sector o industria (A8). Pro: es evidencia que no viene de SSD. Contra: una crisis y 16 casos; puede ser sobreajuste a la pandemia.

## Correcciones y complementos a hallazgos existentes

### Complemento a A7-01 (solapa Puntajes)
- La solapa Puntajes también está bien: 2.684 celdas comparadas contra el JSON, 0 diferencias (`v01_salida.txt`).

### Complemento a A7-02 (bordes): SSD redondea a decenas en general, no a los bordes en particular
- De los 106 puntajes de SSD que terminan en 0, 55 caen en un borde (20/40/60/80) y 51 en las otras decenas (30: 1, 50: 16, 70: 24, 90: 10); 10 y 100: ninguno (`v01_salida.txt`; ya estaba en `SCR/trabajo/A7/s08_salida.txt` parte 2 sin escribir). Las decenas de borde no tienen más empresas que las vecinas del medio (80: 27 contra 70: 24; 60: 20 contra 50: 16 y 70: 24): el amontonamiento es de toda la escala de a 10, y como los bordes son 4 de esas decenas, la mitad cae en un borde. Lo que sí parece especial son los puntajes justo arriba de un borde (61 aparece 6 veces, 59 nunca: ver A7-11).

### Complemento a A7-03 (medidas que faltaban en el texto)
- Verificadas con scikit-learn y scipy (`v01_salida.txt`): kappa simple 0,091 / 0,091 / 0,022 / 0,333 / 0,339; lineal 0,264 / 0,280 / 0,244 / 0,451 / 0,483; cuadrático 0,448 / 0,472 / 0,463 / 0,584 / 0,628 (V1 / V2 / V3 / V3.1 / V3.2); intervalos del kappa lineal en `SCR/trabajo/A7/s03_salida.txt` (V1 0,17-0,36; V3 0,15-0,33; V3.1 0,34-0,55; V3.2 0,39-0,57). Acuerdo esperado por azar: 29,0 / 25,7 / 26,9 / 34,5 / 31,0 %.
- Matrices 5×5 (filas = SSD de Muy insegura a Muy segura; columnas = versión, mismo orden):
  - V1: [0 0 0 1 0] [2 2 4 1 0] [0 2 5 29 12] [0 1 5 24 40] [0 0 0 5 25]
  - V2 (157): [0 0 1 0 0] [5 1 2 1 0] [3 2 5 26 12] [2 2 2 18 45] [0 0 1 2 27]
  - V3: [0 0 1 0 0] [5 1 2 1 0] [2 1 3 32 10] [2 2 3 16 47] [0 0 0 5 25]
  - V3.1: [0 1 0 0 0] [4 4 1 0 0] [2 2 19 24 1] [2 4 3 55 6] [0 0 0 19 11]
  - V3.2: [0 1 0 0 0] [5 3 1 0 0] [2 7 21 18 0] [2 4 5 46 13] [0 0 1 13 16]
- Error medio sin signo por categoría de SSD (puntos; entre paréntesis, el sesgo), que en A7-05 solo estaba para 3, 3.1 y 3.2:

  | SSD (n) | V1 | V2 | V3 | V3.1 | V3.2 |
  |---|---|---|---|---|---|
  | Muy insegura (1) | 46,0 (+46) | 32,0 (+32) | 32,0 (+32) | 12,0 (+12) | 12,0 (+12) |
  | Insegura (9) | 19,2 (+7,2) | 22,3 (−7,9) | 22,3 (−7,9) | 22,2 (−13,8) | 23,2 (−18,1) |
  | Al límite (48) | 21,5 (+19,5) | 22,0 (+15,4) | 22,8 (+18,8) | 12,2 (+4,0) | 13,6 (+2,1) |
  | Segura (70) | 12,6 (+7,2) | 17,3 (+9,2) | 17,9 (+10,3) | 10,3 (−5,5) | 12,4 (−2,4) |
  | Muy segura (30) | 6,8 (−4,8) | 6,6 (+0,8) | 4,6 (+1,3) | 14,9 (−14,9) | 9,6 (−8,1) |

  Lectura: todas las versiones se equivocan más en las «Al límite» de SSD; las 3.1 y 3.2 achican ese error a la mitad y lo pagan en las «Muy seguras» (la 3.1 triplica el error ahí: 4,6 → 14,9).

### Complemento a A7-04 (3.1 contra 3.2): empatan en el total, pero no son el mismo instrumento
- La 3.1 y la 3.2 ponen en distinta categoría a **33 de 158 empresas** (21 %; kappa lineal entre ellas 0,79): en 17 acierta solo la 3.1, en 14 solo la 3.2 y en 2 ninguna (`v02_salida.txt` parte e). Ejemplos (3.1 / 3.2 / SSD): CAH 80 / 92 / 74, PLD 76 / 86 / 61, META 75 / 85 / 70, WFC 49 / 39 / 60, CAT 73 / 82 / 93, AAPL 78 / 85 / 99. Para quien mira una empresa en particular, elegir una u otra sí cambia lo que ve en una de cada cinco.

### Complemento a A7-06 (sesgo por sector con intervalos; corrido en `s08` y no escrito)
- Verifiqué los promedios (`v06_salida.txt`); los intervalos y pruebas son de `SCR/trabajo/A7/s08_salida.txt` parte 4. La prueba de Kruskal-Wallis (¿el sesgo depende del sector?) da p = 0,036 en la V1, 0,059 en la V3, 0,73 en la 3.1 y 0,31 en la 3.2: las 3.1 y 3.2 sacan la diferencia entre sectores que tenían la 1 y la 3. Sesgos con intervalo que no toca el cero: V3 en Energía +17,8 [+13; +23], Semiconductores +18,3 [+10; +26], Hardware +18,6 [+12; +25], Bancos +15,7 [+4; +26]; 3.1 en Materiales −12,7 [−25; −1] y Consumo Discrecional −7,9 [−15; −1]; 3.2 en Materiales −15,2 [−28; −3] y Consumo Discrecional −10,6 [−18; −4]. Diferencia de sesgo cíclicas − resto: V3 +4,3 [−1,4; +10,1]; 3.1 −1,3 [−6,3; +3,5]; **3.2 −4,9 [−10,3; +0,5]** (la 3.2 pasa a castigar a las cíclicas más que SSD, sin certeza).

### Corrección a A7-07 (transformación trivial): iguala el % pero no el kappa, y la mejora de orden sí se mantiene fuera de la muestra
- La recta 28 + 0,40 × V3 llega al 56,3 % de la 3.1 **sin poner a ninguna empresa en «Muy segura» ni en «Muy insegura»** (reparte 0 / 10 / 66 / 82 / 0; SSD 1 / 9 / 48 / 70 / 30) (`v04_kfold_recta.py`, `v04_salida.txt`). Su kappa lineal es 0,398, contra 0,451 de la 3.1 y 0,483 de la 3.2; la mejor recta según kappa lineal (−18 + 1,00 × V3, o sea restar 18) llega a 0,420 dentro de la muestra. Entonces el hallazgo vale para el % de coincidencia, pero **la frase «una transformación sin ningún criterio de riesgo logra casi lo mismo» es cierta para el % y no para el kappa ponderado**: ahí la 3.1 y la 3.2 sacan una ventaja chica que una recta no consigue (0,03 a 0,06).
- A7-07 decía que la mejora de orden «con empresas nuevas sería menor»: medida fuera de la muestra se mantiene (+0,068, A7-14).
- Lo demás de A7-07 queda en pie; con la recta redondeada a enteros los resultados no cambian (A7-14).

### Complemento a A7-08 (validación cruzada): el ~50 % no era pesimismo de usar mitades
- La validación por mitades entrena con 79 empresas y podía subestimar lo que rinde algo elegido con las 158. La repetí con 5 partes (entrena con ~127) y 10 partes (~143), 30 a 60 repeticiones (`v04_salida.txt`): la grilla completa de la capa da **49,2 % y 49,6 %** fuera de la muestra (por mitades, 49,7 %): no mejora con más empresas de entrenamiento, señal de que el 58,2 % del máximo dentro de la muestra es ruido. En cambio, la recta sobre la V3 da 54,6 % (5 partes) y **56,2 % (10 partes)**: con suficientes empresas, dos números elegidos contra SSD generalizan casi sin pérdida, y la grilla de 10 parámetros no. La recta sobre la V1 da 43-45 %.
- Conclusión de A7-08 confirmada y reforzada: para parecerse a la escala de SSD, una recalibración simple es más estable que elegir las restas del bloque contra SSD.

### Corrección a A7-10: la validación con recortes reales sí se puede hacer en parte con este material
- A7-10 decía que «con este material no se puede» y dejaba la opción intermedia sin hacer. Con los años 2019 de la SEC guardados en `data/historico/estados.json` (153 de las 158 tienen 2019) se pueden calcular el payout sobre flujo libre, la cobertura y el payout sobre ganancias de 2019 y contrastarlos con los recortes de 2020-21: hecho en A7-16. Los precios de diciembre de 2019 sí están (`data/historico/precios_mensuales.json`, 157 de 158). Lo que sigue sin poderse es el puntaje completo de 2019 (faltan deuda, EBITDA y estimaciones de analistas de esa fecha), así que la parte de A7-10 sobre «calcular el score con datos de una fecha pasada» sigue siendo «no verificable con el material».

## Complementos a los aportes para los puntos pendientes

**Punto 3 · Bloque de ciclo**
- Dos datos nuevos a favor de la idea: fuera de la muestra el bloque ordena mejor (+0,07 de Spearman, A7-14), y en 2020-21 las cíclicas recortaron 20 % contra 2 % del resto (A7-16). Dos datos en contra de los valores y la lista: la concordancia no fija los valores de las restas (la de 2020-21 sale 0 en la mayoría de las mitades, A7-14) y dos sectores de la lista (Semiconductores, Hardware y servicios TI: 0 recortes de 21 empresas en 2020-21) no se comportaron como cíclicos. Por sector o por industria: la evidencia de recortes reales sugiere que la lista importa más que el tamaño de la resta; revisarla con 2008-09 y 2020-21 (pro: evidencia de hechos; contra: dos crisis, pocas empresas por sector).

**Punto 4 · Opción 1 u opción 2**
- Sigue siendo un empate (A7-04) y no hay muestra que lo pueda romper: harían falta unas 4.270 empresas (A7-15). Pero no son lo mismo para el usuario: ponen distinta categoría a 33 de 158 (A7-04, complemento). Con la convención del borde al revés, la 3.2 aguanta mejor (53 % contra 47 % de la 3.1, A7-11), porque la 3.1 depende más de que 60 y 80 vayan abajo. En el kappa lineal, la 3.2 queda apenas arriba (0,48 contra 0,45). Ninguna de esas diferencias es firme; si Guille quiere un desempate «de robustez», la 3.2 depende menos de la convención del borde.

**Punto 11 · Con qué versión seguir**
- Ninguna comparación es «limpia»: la versión 1 se ajustó contra 21 a 64 empresas de SSD (acierta 67 % en esas 21 y ~30 % en el resto, A7-12) y las 3.1 y 3.2 contra las 158. En las 95 empresas que la versión 1 no vio, la 3.1 le gana 50,5 contra 31,6 %.
- Las cinco ordenan casi igual a las riesgosas (AUC 0,94-0,96, A7-13): la elección es sobre todo de **escala** (dónde caen los cortes) y de **reglas defendibles**, no de capacidad de detectar.
- Toda la ventaja de las 3.1 y 3.2 depende de que para SSD un 60 o un 80 sean de la categoría de abajo (A7-11). **Antes de decidir, conviene confirmar ese dato en SSD.**
- Lo único que no depende de SSD (A7-16) respalda el payout sobre flujo libre con sus zonas y, en parte, el castigo a ciertos sectores cíclicos.

**Sección 7.3.3 · Freno por pérdida 20 → 40**
- Sin novedades respecto de A7-09 (verificado: lo deciden Ford y Vodafone). En la prueba de 2020-21 (A7-16), Ford y GM recortaron; no alcanza para elegir el número del freno.

## No verificable con el material

- La tabla de categorías de SSD (si un 60 o un 80 exactos son de la categoría de arriba o de abajo): de eso depende la conclusión de la solapa Concordancia (A7-11). Hay una pista a favor de METODOS 1 (seis 61 y ningún 59), no una prueba.
- El puntaje completo de cualquier versión con datos de una fecha pasada: faltan deuda, EBITDA y estimaciones de analistas de 2019 (A7-16 solo usa tres variables; los precios mensuales de 2019 sí están).
- Las empresas que recortaron y dejaron de pagar (sesgo de supervivencia de A7-16): no están en la lista de SSD con número ni en las 158.
- Qué empresas usó exactamente Guille el 10-11/11 para cada decisión de la versión 1 más allá del diccionario `SSD` de `calibrar_dividendo.py` y de lo que cuenta `PENDIENTES_01-12.md` (los scripts de `/home/claude/calib/` que cita no están en este entorno).

## Resumen
- Hallazgos nuevos: 6 (A7-11 a A7-16) · media 4 (A7-11, A7-12, A7-14, A7-16) · baja 2 (A7-13, A7-15) · alta 0.
- Correcciones: 2 (A7-07, A7-10). Complementos: 6 (A7-01, A7-02, A7-03, A7-04, A7-06, A7-08).
- Ningún error de programación: todo lo del primer auditor que volví a calcular con otro código dio igual.
