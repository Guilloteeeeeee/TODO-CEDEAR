# Traspaso de la charla del 22 al 27/12/2026 (leer después de CLAUDE.md)

**Cómo arrancar**
1. Clonar SCREENER-CEDEAR (privado) y TODO-CEDEAR (la app publicada). Este archivo y todo lo nuevo están en la rama **`taller-segunda-opinion`** de SCREENER-CEDEAR; `main` es lo publicado (v1.5.142 desde el 28/12/2026).
2. Datos y herramientas de las pruebas: rama **`datos-pruebas`** (solo un archivo, `trabajo_2026-12-27.tar.xz`). Descomprimir, copiar su `control_publicacion/` a la raíz del repo y usar `trabajo/` como «carpeta de trabajo» de los scripts de `auditoria/pronosticos/`. Comprobado el 27/12 desde una copia limpia: `justo_10_medida.py` da exactamente lo mismo. **Esa rama no se mezcla con ninguna otra**: `auditoria/` y lo que está en `main` se copian al repositorio público.
3. Leer `auditoria/pronosticos/LEEME.md` (todo lo medido) y el principio de `PENDIENTES_01-12.md`.

**Cómo hay que contestarle a Guille:** sus puntos en su orden, corto, sin sumar temas (el 27/12 mezclar GuruFocus con sus preguntas «hizo un lío bárbaro»), sin jerga (es médico), con «Conclusión resumen». Regla de las tres puertas de CLAUDE.md antes de decir «no se puede». Primero la posición, después el porqué.

## Lo que sigue, en orden
1. **GuruFocus:** va a copiar y pegar la lista de las 150 (`auditoria/pronosticos/gurufocus/las_150.txt`; con esa se ve cuáles faltan). La planilla anterior traía Ticker, Precio, GF Value, Categoria GF y Notas, y solo 25 empresas. Lo que pidió (27/12): usar el GF Value también en las «posible trampa de valor», homologar sus categorías con las nuestras, sacar las que no tienen dato y **calcular la concordancia de todos los escenarios** (app, solo la baja, un cuarto, la mitad, tres cuartos, toda). `gurufocus/1_leer.py` lee planillas: si pega texto, pasarlo antes a una planilla con esas columnas. Después `justo_6_planilla.py` y la planilla https://claude.ai/artifact/KtNAFCgrgWR1oJPJZgokoc. Usar las diferencias grandes para buscar errores nuestros (Samsung, Micron, SK hynix: P/E bajo en el pico del ciclo). Decirle siempre: parecernos más a GuruFocus no prueba que tengamos razón.
2. **Su propuesta de valuación (la baja y la suba enteras de lo que esperan los analistas):** armada en la app, apagada (`VALORACION_CON_ANALISTAS` en `config/ajustes.py`), con la prueba `tests/test_con_analistas.py`. El 27/12 se le mandaron 5 fotos antes y después (están en `trabajo/fotos/`). **Falta su respuesta sobre cómo se ve y sobre los seis textos nuevos:**
   1) columna «Esperado»; 2) «Precio estimado con lo que esperan los analistas»; 3) «Los analistas esperan que su ganancia suba 48% en los próximos 12 meses»; 4) «En los últimos tres meses bajaron su pronóstico más de 10%: por eso esa suba no se cuenta»; 5) la causa cuando no hay pronóstico usable («Tiene menos de tres analistas: la comparamos con lo que ya ganó»); 6) en el celular, cada número con su nombre (Hoy, Esperado, Mediana).
   Para volver a sacar fotos: `trabajo/herramientas/` (`pasar.sh`, `subir.sh`, `piezas.py`, `armar.py`; piden la variable S).
   **No publicar nada sin su sí expreso** («No publiques nada, porque realmente hay que rever esto tal cual te lo planteé»). Recomendación dada: publicarla después de comparar con GuruFocus.
   Si dice que sí: encender la llave, `calcular_adelantados.py`, `rescorar_cache.py`, sacar la segunda opinión del código, actualizar las pruebas de foto, `control_antes_de_publicar.py`, versión nueva, los dos manuales y el zip.
3. **Berkshire, hecho (v1.5.142, con su sí del 27/12):** usar la ganancia operativa que publica (sin lo que suben o bajan sus acciones en cartera), en `data/cifras_empresa.json`, como E.ON y Bayer. P/E 16,4 contra 9,5 → 26,4 contra 22,1; Fair Value 384 → 497; «Significativamente» → «Moderadamente Sobrevalorada». Cifras y fuentes, en PENDIENTES.
4. **Los 139 informes que dicen el Fair Value contra la historia:** si se publica el punto 2, decidir qué se hace con esa frase (y con las palabras «margen de seguridad», que ya estaban pendientes).
5. **Casos discutibles de su propuesta:** BP y BHP; Coinbase y otras 6 que hoy pierden plata y podrían llevar P/E con lo que esperan (solo cambiaría Coinbase, de barata a cara).
6. **El PEG:** hoy entra en 19 empresas; sin él cambian de categoría 11. Decide Guille.
7. **Score de Calidad para las 348**, pensado para entrar en la valuación («esto grabátelo»): cuántos años dura el crecimiento después del segundo. Falta definir el método. Ahí se usa «trampa de valor».
8. **Pasar TODO-CEDEAR a privado** («perentorio al final»): los pasos están en PENDIENTES; los clics los hace él.

## Aprobada por Guille el 27/12/2026: «regla del aparato calibrado» (Guille, 27/12/2026: «¿cómo hacemos para que cosas tan groseras no vuelvan a pasar?»)
Antes de recomendarle algo que sale de una medición propia: (1) **misma vara**: comprobar con tres empresas a mano, contra la fuente, que se comparan la misma ganancia, los mismos meses y los mismos pesos que usa la app; (2) **placebo y respuesta conocida**: con datos sorteados la mejora tiene que desaparecer y con la verdad tiene que mejorar (`justo_13_placebo.py`); (3) **si dos resultados propios se contradicen, se frena** y no se recomienda hasta saber por qué; (4) **un revisor que no conozca la conclusión**, que discuta qué se mide y no solo repita la cuenta; (5) mientras falte alguno, decir **«preliminar, no decidas con esto»**. Si dice que sí, va a CLAUDE.md, debajo de las tres puertas. El placebo ya se corrió con su propuesta y la pasa.

## Hecho después, la misma noche (charla de GuruFocus)
- Guille trajo las 150. Comparadas con la regla del aparato calibrado: no alcanza para elegir escenario (`auditoria/pronosticos/LEEME.md`, últimas dos secciones).
- **Error corregido:** EV/EBITDA de AVGO, MU y DELL con el último trimestre (`data/ev_ebitda.py`: la SEC lo tenía, Yahoo no, y se tomaba como extraordinario).
- **Decidido por Guille:** ARM con su año de 466 veces en la mediana (tope 2.000, como el P/E; 24 → 43) y Berkshire con la ganancia operativa que publica (21 → 35; `data/cifras_empresa.json`: renovar cada trimestre).
- **Publicadas las cinco en la v1.5.142 (28/12/2026: «Ok, publica todo (main también)»)**, con el rótulo de «Precio vs fundamentales» y el código de su propuesta, apagado.
- **Pendiente:** las seis que vendieron un negocio (preliminar) y el FFO de Welltower.

## 28/12/2026 a la mañana
- **Publicada la v1.5.142** (`main` y TODO-CEDEAR). La segunda opinión tiene su propia llave, apagada (`SEGUNDA_OPINION`).
- **J&J 2023, error de dato corregido y SIN publicar:** la publicación la frenó el control de permisos de la sesión, no una prueba. Está en esta rama: README.md, data/cache_datos.json, data/limpieza.py, data/limpieza_sa.json y tests/test_limpieza.py. Con el sí de Guille, copiar esos cinco archivos a `main` y a TODO-CEDEAR.
- **Esperan su decisión** (números y fuentes en `auditoria/negocios_vendidos/LEEME.md`): negocios vendidos (cambian JCI, OXY, AIG, MMM y AEG), FFO de los REIT (A o B) y Constellation con la ganancia que publica (73 → 56).
- **Su propuesta con los analistas:** revisada; posición, no encenderla todavía (`auditoria/pronosticos/LEEME.md`, última sección).
- Los manuales no se tocaron: revisar si algo de la 1.5.142 cambia lo que describen.

## 28/12/2026 a la tarde (charla de GuruFocus)
- **v1.5.145 PUBLICADA (28/12, 18:20)** en `main` y en TODO-CEDEAR, con su sí de las 18:08 («podrías si no cambia nada según lo que estás encontrando en la bibliografía», «negocios vendidos listo, se publica entonces»). Pruebas en verde y control en PASA. Negocios vendidos, REIT (B) y Constellation, aprobados por él («cómo lo soluciono OK», «REIT OK», «OK, hacelo entonces»), más un error de pantalla en diez fichas. Está en `taller-segunda-opinion`.
- **Regla de la biblioteca** en CLAUDE.md, a su pedido.
- **Manual interno al día con la 1.5.144.** Al publicar la 1.5.145 hay que tocar: versión, negocios vendidos (2.3), REIT, Constellation en «cifras de la propia empresa», calendario del valor estimado (Berkshire y Constellation), cuadernos de decisiones y número de pruebas (104).
- **Analistas:** recomendado no encenderlos en el puntaje y mostrar la segunda opinión en fotos (`auditoria/pronosticos/LEEME.md`, última sección). Decide él.
- **Analistas, 17:56:** Guille preguntó por qué dejarla fuera si probaba mejor. Se probó un freno (nadie pasa de cara a barata ni al revés; queda en razonable): 66,7 contra 61,9 y menos errores graves (`auditoria/pronosticos/LEEME.md`, última sección). Recomendación nueva: encenderla con el freno, primero en fotos y con revisor. Sigue apagada; espera su sí.
- **28/12, 18:08 a 18:45:** (1) cíclicas, probado con 14 años: el problema existe (la etiqueta no se distingue del azar) y normalizar no lo arregla (`auditoria/prueba_historica/LEEME.md`); (2) revisor de los analistas: la propuesta entera acierta más, el freno no convence y ninguna rinde más (`auditoria/pronosticos/LEEME.md`); (3) segunda pasada de la bibliografía. Falta: pronósticos de 2007 y 2019 (web.archive.org, si Guille lo habilita), el 25 % de lo extraordinario y los cortes de las categorías. Nada de esto está en la app.
- **Biblioteca «con todo»** (17:52): primera revisión de las reglas de la app en `auditoria/bibliografia/LEEME.md`. Lo que no coincide con los libros: las cíclicas (la app no normaliza la ganancia al medio del ciclo). Decide él si se estudia antes del Score de Calidad.
- **Encontrado, sin tocar:** la mediana del P/FCF de Block cuenta un año de 7.387 veces; con el tope de 2.000 del P/E bajaría de 69 a 34 (no cambia de categoría).

## Los números que importan (comprobados el 27/12)
- Prueba con 1.021 compras de 310 empresas de EE.UU. (2022 a 2025): la app acierta 61,9 de cada 100 y su propuesta 67,5 (la mejora, 5,6; entre 3,1 y 8,2). Un cuarto de la suba, 66,0; la mitad, 66,2. En contra: no hubo una recesión en esos años, y acertar la etiqueta no fue ganar más plata.
- Hoy: 297 con pronóstico, 21 con valor estimado y 30 contra su historia. Cambian de categoría 79 y de lado 49: baratas 129 → 149, razonables 72 → 71, caras 147 → 128. Las 8 que pasan de cara a barata son todas de chips (en la prueba, en chips acertó 32 de 43 contra 23 de la app).
- **Errores de medición que ya se cometieron y no hay que repetir:** comparar lo que esperan los analistas con NUESTRA ganancia (se mide en la cuenta de ellos y se aplica a la nuestra); mirar nueve meses en lugar de doce; dar el mismo peso a todos los múltiplos (van los pesos de cada sector). Por eso antes se le había recomendado la mitad y un cuarto.

## Para publicar con la próxima versión
- Error de pantalla corregido en la rama: en «Precio vs fundamentales», los porcentajes de más de 1.000 % salían cortados o sin punto de miles (38 empresas; `ui/precio_vs.py`).
- KEPCO: P/E 4,1 → cerca de 3,5 con la próxima tanda de datos («ok»).
- Copiar el CLAUDE.md nuevo a TODO-CEDEAR (le falta la regla de las tres puertas) y poner esa regla en `tareas/*.md`.

## En pausa
- **Casilleros vacíos en los años viejos de los Estados Financieros:** 57.981 de 155.618 celdas, casi todas de 2016 a 2021. Se estaba probando completarlos con la SEC, solo con renglones que dan lo mismo que lo guardado en todos los años en común. Quedaron los scripts y el primer resultado (`trabajo/casilleros/`, `nucleo.py` y `exp3.pkl`); no se cambió ningún dato.
- Logos nítidos de las 26 de la tanda 4, contexto macro, informes que faltan, seguimiento histórico por empresa (30/11), aviso legal con un abogado.

## Con fecha
Enero: paquetes de las que cerraron en octubre (ADI, AVGO, DELL, MDT, MRVL, PATH, ANF, DOCU) y Nike; ejercicio nuevo de DE, AVGO, AMAT, ADI y HPQ; P/E de Boeing; pronóstico 2027 de IP. Enero a marzo: las fusionadas (KMB, SYY, SWKS, GPRK, NG). 28/02 y 02/03: primeras renovaciones automáticas. Febrero y marzo: ejercicio 2026 de BBAS3, BTG, WEG y SK hynix; HON e IP. Abril: GE Vernova, ARCO y STNE. 31/05: Panasonic y Nissan. Junio y noviembre: deuda de Honda. Agosto: CAAP.

## Enlaces
Planilla de las 348: https://claude.ai/artifact/KtNAFCgrgWR1oJPJZgokoc · Engranajes de la valuación: https://claude.ai/artifact/XUnbea4hZa2Fa1nL2eJqZr · Manual: https://claude.ai/artifact/BNtV3gcDSdLTWChaA4mYRV · Copia para usuarios: https://claude.ai/artifact/7jAWNghsiJg6QkFM721N8r · Errores corregidos en la 1.5.141: https://claude.ai/artifact/JWGP7xzJtn51HpRJzPngRK

## 28/12/2026 al mediodía (la charla del 22/12, que cierra acá)
- **Publicada la v1.5.143** (`main` y TODO-CEDEAR): los textos de la valuación que decidió Guille y la corrección de Johnson & Johnson que había quedado sin publicar. Seguir desde `main`; `taller-segunda-opinion` quedó igual que `main`.
- **La propuesta con los analistas sigue APAGADA** por orden suya: «lo de encenderlo no todavía, eso lo veo en la otra charla». Sus textos ya están decididos y puestos; al encenderla aparecen solos. Para encenderla, con su sí: `VALORACION_CON_ANALISTAS = True`, `python rescorar_cache.py`, pruebas, control y versión nueva. Con los datos de hoy cambiarían de categoría 79 y de lado 50.
- **Textos que ya no van:** las frases de «por qué va solo con historia» (Guille: «en estos casos no pongas nada»).
- **El sector o la industria:** no entran como tercer tercio del puntaje (van al Score de Calidad; tanteo en la rama `tanteo-sector`), pero **siguen como referencia** cuando un múltiplo tiene menos de 3 años de historia propia. Eso no se toca.
- **Publicada también la v1.5.144 (28/12, a la tarde; Guille: «listo, publica todo como versión 144»).** Seguir desde esa. (a) Las 21 de valor estimado dicen «Fair Value estimado». (b) «Ganancia muy baja que amplifica artificialmente el múltiplo», en todas las que tienen ese problema: Palo Alto, Dow, TripAdvisor, Tesla y Ternium (regla en README.md; ningún puntaje cambia). (c) El «?» de los analistas, apagado, dice «supuestos futuros».

## 28/12/2026, cerca de las 19:20: «seguí investigando todo lo que puedas»
- Hecho: prueba nueva con 14 años de balances trimestrales, incluidos 2015 y 2020 (`auditoria/prueba_historica/LEEME.md`, última sección; `panel_1.py` a `panel_7.py`), tercera pasada de bibliografía y revisor independiente. **Nada cambió en la app; llaves apagadas; nada publicado.**
- En una línea: usar un pronóstico acierta más (50 → 57 de cada 100) y los errores graves bajan de 16 a 10; pidiendo además 15 % de margen, a 6. Antes de una crisis empata con la app y llama baratas a más empresas. Para elegir qué comprar, ninguna sirve.
- **Corrige lo dicho a la tarde:** «en las cíclicas no se distingue del azar» salía de usar el último ejercicio cerrado.
- Guille dijo que por ahora no opina. Cuando quiera decidir: (1) analistas solos o con el modelo propio; (2) pedir más margen, a todas o según lo previsible que sea la empresa; (3) qué avisar en las cíclicas. El margen según lo previsible de cada empresa ya se probó (`panel_8.py`): casi igual que el mismo margen a todas; lo que sí separa es avisar qué empresas son poco previsibles. Falta probar la cuenta con la ganancia ya limpia.
- Datos fuera del repositorio: `/home/claude/datos_pruebas/ciclo` (panel.pkl, pron.pkl, notas.pkl, con_analistas.pkl) y `ciclo3/q.json`.

## 28/12/2026, cerca de las 20:25: la propuesta de los analistas, lista para publicar (v1.5.146, rama `encendida-146`)
- Guille: «ok, entonces, para que mi propuesta se ponga en marcha, ¿qué hacemos? Creo que ya es hora». Se preparó encendida en una rama aparte; pruebas en verde y control en PASA. **Falta su sí expreso para publicar.** `main`, TODO-CEDEAR y `taller-segunda-opinion` siguen con la llave apagada.
- Planilla con las 79 que cambian: https://claude.ai/artifact/Tq2PabfGG7uDGC5snZYUEv
- Al publicar: juntar `encendida-146` en `main`, copiar a TODO-CEDEAR con `git archive`, zip, y poner al día los dos manuales (qué compara la valoración, la columna «Esperado por analistas», el Fair Value proyectado).
- Le quedan para decidir, sin frenar la publicación: (1) la columna «Calidad de la Empresa» muestra el puntaje de precio, y con los analistas Broadcom pasa de 35 a 80 de «calidad»; (2) renovar los pronósticos una vez por mes y no cada tres; (3) el aviso de ganancia poco previsible (de acuerdo en hacerlo después); (4) 27 informes cuyo Fair Value escrito queda del otro lado: llevan su fecha.

## 28/12/2026, cerca de las 22: cerrado todo lo chico de la 1.5.146 (rama `encendida-146`)
- Guille: los 27 informes quedan como están; pronósticos una vez por mes («sí, ok»); el aviso, «hacelo y pasame»; la columna «Calidad» queda como está por ahora; las ocho de chips, ok. Quiere que su próximo mensaje sea solo encender o no.
- **Hecho:** aviso de ganancia que cambia mucho (27 empresas), tarea del día 14, recordatorio del día 1 sin `bajar_estimaciones.bat`, textos que hablaban solo de la historia, notas para los informes nuevos.
- **Idea nueva suya:** proyectar la ganancia 5 años y traerla a hoy. Medida y contada: con el CAGR empeora; se podría hacer aparte, con rango y solo en las estables. Preliminar; no frena la 1.5.146. Ofreció (se le pidió) su Excel viejo.
- **Al publicar, con su sí:** juntar en `main`, `git archive` a TODO-CEDEAR, zip y los dos manuales (qué compara la valoración, columna «Esperado por analistas», «Fair Value estimado según múltiplos proyectados», el aviso nuevo y la renovación mensual).

## 28/12/2026, 22:20: publicada la v1.5.146 con el sí de Guille
«Encender la propuesta, publicalo en la 146 con aviso nuevo incluido y avisame así cerramos esta charla.» Los dos textos del aviso son de él. La tarea del día 14 dice siempre cuántos pronósticos se consiguieron y cuáles no. El Sticker Price de Phil Town se probó y no se adopta. Seguir desde `main`. Lo que sigue: Score de Calidad; la idea de los 5 años (aparte, con rango, preliminar) y TODO-CEDEAR a privado, al final.
