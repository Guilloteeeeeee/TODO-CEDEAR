# 📊 CEDEAR Screener

Detector de CEDEARs potencialmente infravalorados. Descarga datos automáticamente desde Yahoo Finance y calcula un score de valuación usando métricas fundamentales adaptadas por sector.

## Cómo funciona

**Score total = 100% fundamental: cada múltiplo de hoy contra la mediana de los últimos 5 años de la misma empresa.** El rango de 52 semanas y los parámetros técnicos no entran.

### Pesos vigentes (v1.5.124; `SECTOR_CONFIG` de `config/sectors.py`)

| Grupo de valuación | Métrica 1 | Métrica 2 | Métrica 3 |
|---|---|---|---|
| Materiales Básicos | EV/EBITDA (40%) | P/E (35%) | P/FCF (25%) |
| REITs | P/FFO (50%) | P/AFFO (30%) | Dividendo (20%) |
| Bancos | P/E (45%) | P/Book (35%) | Dividendo (20%) |
| Seguros, brokers y gestoras | P/E (60%) | P/Book (20%) | Dividendo (20%) |
| Pagos y datos | P/E (50%) | P/FCF (50%) | — |
| Minoristas | EV/EBITDA (60%) | P/E (40%) | — |
| Consumo Discrecional | P/E (50%) | P/FCF (25%) | EV/EBITDA (25%) |
| Consumo Básico | P/E (40%) | P/FCF (30%) | Dividendo (30%) |
| Comunicación | P/E (35%) | PEG (35%) | EV/EBITDA (30%) |
| Telecomunicaciones | P/FCF (40%) | P/E (30%) | EV/EBITDA (30%) |
| Industrial | P/E (45%) | EV/EBITDA (30%) | P/FCF (25%) |
| Semiconductores | EV/EBITDA (35%) | P/FCF (35%) | P/E (30%) |
| Software maduro | P/FCF (40%) | P/E (30%) | PEG (30%) |
| Software de alto crecimiento | P/FCF (50%) | P/E (50%) | — |
| Hardware y servicios TI | EV/EBITDA (40%) | P/E (30%) | P/FCF (30%) |
| Energía | P/FCF (35%) | P/E (35%) | P/Book (30%) |
| Salud | P/E (50%) | EV/EBITDA (30%) | P/FCF (20%) |
| Utilities | P/E (50%) | EV/EBITDA (30%) | Dividendo (20%) |

- **Dividendo** = rendimiento total (dividendo + recompras); en los REITs, solo el dividendo. Cuenta únicamente si el Score de Seguridad del Dividendo es Seguro o Muy seguro; si no, su peso se reparte.
- **Software maduro:** P/E menor a 40 y ganancia en 3 de los últimos 5 años; si no, es de alto crecimiento.
- En pantalla se ven 15 grupos: bancos y seguros, minoristas y consumo discrecional, y los dos de software figuran juntos.
- Lo que sigue más abajo es la historia de cada versión: donde diga otros pesos, son los de esa fecha.

### Fuentes de datos y respaldo de sector (v1.2.12 / v1.2.13 / v1.2.14)

- **Stock Analysis es la fuente principal (v1.2.13):** para cada empresa se baja una sola página (ratios anuales) y de ahí salen el valor actual y la mediana de los últimos 5 años fiscales, incluidos PEG y, en REITs, Price/FFO y Price/AFFO reales. Yahoo Finance queda de respaldo para lo que Stock Analysis no trae (con el control de moneda de `data/moneda.py`).
- **v1.2.14 (arreglo de lectura):** en la primera prueba real Stock Analysis respondió bien (HTTP 200) pero la página llegaba ilegible porque el pedido aceptaba compresión `br` y la PC no tiene cómo abrirla. Ahora se pide solo `gzip/deflate`, si llega algo que no parece HTML se reintenta sin compresión, el lector de tabla es más tolerante (encabezado en cualquier fila, textos partidos, años sin "FY") y, si varias páginas seguidas no se pueden leer, se deja de consultar en esa corrida. `probar_stockanalysis.bat` ahora escribe un diagnóstico de lo que llega y guarda `sa_pagina_cruda.bin`.
- **Respaldo de sector:** si a una empresa le falta (o tiene imposible) la mediana histórica propia de una métrica, se compara contra la mediana de su sector (mediana de las medianas de sus pares, mínimo 5). Se ve en el detalle de cada empresa.
- **PEG:** usa su propia historia (5 años fiscales) cuando viene de Stock Analysis; si no, la mediana del sector. Nunca se compara contra sí mismo.
- **Fuente de cada métrica:** el detalle muestra si salió de Yahoo, de Stock Analysis o de la mediana del sector. Al terminar `generar_cache.bat` queda `resultados_cache.txt` con el resumen de fuentes.
- **La app publicada solo lee el caché guardado.** Nunca baja datos de Stock Analysis ni de Yahoo por su cuenta: el caché se genera una vez por trimestre en la PC con `generar_cache.bat` (ver "Cada cuánto actualizar").
- **Trato con Stock Analysis:** respeta su `robots.txt`, una página por empresa con pausa entre pedidos, reintenta una vez si pide frenar y se detiene si lo bloquean. Sus términos de uso piden uso personal y manual, sin scripts, salvo rastreadores que respeten el `robots.txt`: usarlo es una decisión informada del dueño de la herramienta. El interruptor está en `config/ajustes.py` (`STOCK_ANALYSIS_MODO`: `"apagado"`, `"respaldo"` o `"principal"`).
- **Puntaje en sombra vs sector y Seguimiento:** cada fila guarda además `score_total_sector` / `categoria_sector` (la misma cuenta, pero comparando contra los pares del sector hoy). No cambia la categoría oficial. El panel "📈 Seguimiento" de la app compara, entre una copia y la siguiente, cuánto cambió el precio según cada categoría, usando las copias de `data/historial/`. Empieza a medir desde la segunda copia (con al menos 20 días de diferencia).
- **Cada cuánto actualizar (v1.2.15):** una vez por trimestre, el día 1 de marzo, junio, septiembre y diciembre (`MESES_ACTUALIZACION` en `config/ajustes.py`). Para esas fechas casi todas las empresas ya presentaron resultados, que es cuando cambian de verdad los balances; las medianas de 5 años cambian una sola vez por año. Lo que sí se mueve todos los meses es el precio: con un caché de 1 mes, aproximadamente 1 de cada 3 empresas queda en una categoría vecina a la de hoy (solo ~2% se corre 2 o más escalones); con 3 meses, ~45% (y ~9% a 2 o más escalones). Es una estimación hecha moviendo solo los precios con el motor real (volatilidad tomada del rango de 52 semanas); el panel "Seguimiento" va a medirlo con datos reales.
- **Aviso:** si el caché tiene más de 100 días (`DIAS_AVISO_CACHE_VIEJO`), la app muestra un cartel para actualizarlo.

### Vista visual y logos (v1.2.16)

- **Vista visual (en prueba; ver la v1.2.33 para cómo quedó):** arriba de la tabla hay un selector "Tabla clásica / Vista visual (prueba)". La vista visual muestra, por empresa: logo y nombre, la categoría con color y una barra de valoración (punto = precio de hoy, franja = rango de los métodos del Fair Value, raya = Fair Value promedio), una caja con el puntaje y las métricas usadas, el rango de 52 semanas, el Dividend Yield contra su mediana y el Mkt Cap. Se ordena con el selector de al lado. Con qué vista abre la app se cambia en `config/ajustes.py` (`VISTA_POR_DEFECTO`). El código está en `ui/tabla_visual.py`.
- **Logos:** el servicio que se usaba (Clearbit) dejó de funcionar. Ahora cada logo sale, en este orden, de `static/logos/<TICKER>.png` (incrustado en la página), del favicon de la empresa servido por Google (`LOGOS_EN_LINEA` en `config/ajustes.py`) o, si no hay nada, de un círculo con las iniciales. Desde la v1.2.17 la carpeta ya viene con los logos; `descargar_logos.bat` queda como opcional para mejorar o completar alguno (deja `resultados_logos.txt` con el resumen de qué fuente funcionó).

### Financieros separados y logos incluidos (v1.2.17)

- **"Financieros" ahora son dos grupos:** *Bancos y seguros* (P/B 40%, PER 35%, Div. Yield 25%: los bancos y aseguradoras se valúan por su valor contable y sus ganancias) y *Pagos y datos* (V, MA, SPGI, PYPL, COIN, FISV, MRSH: negocios de comisiones y datos, que no prestan plata y se miden mejor por PER, P/FCF y EV/EBITDA). BRK-B, AIG, BX, IBKR y los brokers quedan en *Bancos y seguros*. Mientras no se agregue MRSH al caché, *Pagos y datos* tiene 6 empresas (el respaldo de sector pide al menos 5).
- **Corrección:** MMC (Marsh McLennan) cambió su ticker a **MRSH** el 14/01/2026. En una versión intermedia se había puesto "MMS" por error: MMS es Maximus, otra empresa. Quedó MRSH. Sus datos entran con la próxima corrida en la PC (`actualizar_ticker.bat MRSH` o `generar_cache.bat`); que Yahoo Finance reconozca ya "MRSH" todavía no está verificado.
- **Logos incluidos:** `static/logos/` trae los logos de 64×64 ya armados (fuente: el repositorio público `nvstly/icons` en GitHub; los logos son marcas de cada empresa y se usan solo para identificarla). Los logos blancos se apoyan sobre un fondo gris oscuro para que se vean. MS, IBN, PCAR y SIEGY se agregaron en la v1.2.19.

### Telecomunicaciones aparte (v1.2.18)

- **AT&T, Verizon y T-Mobile salen de "Comunicación"** y forman *Telecomunicaciones*. Son negocios lentos, con mucha deuda y que pagan dividendo: el PEG (crecimiento) no las describe bien, y se miden mejor por dividendo, EV/EBITDA y flujo de caja. *Comunicación* queda para internet y medios (GOOGL, META, NFLX, DIS, SPOT, NTES), con los mismos pesos de antes (PEG incluido).
- **Efecto en el caché:** VZ 52,9 → 40,6 y T 44,6 → 39,9 (las dos pasan de "parece bien valuada" a "tendencia a sobrevaluada"); TMUS 88,9 → 88,2 (sigue "podría estar infravalorada"). Los otros 6 de Comunicación se mueven menos de 1 punto, porque su mediana de PEG ahora se calcula solo entre pares de internet y medios.
- **Pares:** Telecomunicaciones tiene 3 empresas, menos que los 5 que pide el respaldo de sector. No hay problema porque las tres tienen historia propia; si algún día les falta, ese dato se descarta en vez de compararse con el sector.
- **Subgrupos:** Tecnología se dividió en la v1.2.19 (ver abajo). Salud y los demás sectores quedan como están.

### Tecnología en tres grupos (v1.2.19)

- **Grupos:** *Semiconductores* (15: NVDA, TSM, AVGO, MU, AMD, ASML, INTC, AMAT, ARM, TXN, MRVL, ADI, QCOM, LRCX, KLAC), *Software y nube* (11: MSFT, ORCL, PLTR, PANW, CRWD, SAP, SHOP, CRM, NOW, ADBE, SNOW) y *Hardware y servicios TI* (10: AAPL, CSCO, ANET, IBM, ACN, ADP, INFY, DELL, MSI, WDC). El reparto es un criterio mío (una empresa como AVGO podría estar en dos); se cambia en `TICKER_UNIVERSE` de `config/sectors.py`.
- **Los pesos no cambian** (PEG 40 / P/FCF 20 / EV/EBITDA 20 / PER 20) y el PEG se mantiene en todos. Lo que cambia es contra quién se compara cuando falta la historia propia. El PEG de referencia pasa de 1,125 (toda Tecnología) a 0,78 en semiconductores, 1,72 en software y 2,06 en hardware y servicios TI.
- **Efecto en el caché:** 30 de las 36 empresas cambian 1 punto o más y 15 cambian de categoría (ejemplos: TSM 79 → 50, ASML 44 → 29, CSCO 38 → 50, ANET 30 → 48, TXN 45 → 33). Casi todo sale del PEG comparado con el sector, que hoy se usa porque Yahoo no trae la historia de PEG. Con Stock Analysis cada empresa tendrá su propio PEG histórico y el efecto debería achicarse; después de esa corrida se repite la medición y, si el cambio no se justifica, se puede volver al grupo único.
- **Logos:** con MS, IBN, PCAR y SIEGY (logos que pasó Guille) ya están los 166.

### Sector / Industria en pantalla (v1.2.20)

- Las tablas, el filtro y el detalle muestran **"Sector / Industria"** para los grupos que son una industria dentro de un sector más grande. Ejemplos: *Financiero / Pagos y datos*, *Financiero / Bancos y seguros*, *Tecnología / Semiconductores*, *Tecnología / Software y nube*, *Tecnología / Hardware y servicios TI*, *Comunicación / Internet y medios*, *Comunicación / Telecomunicaciones*. Los demás (Salud, Industrial, Energía, etc.) se muestran solo con el nombre del sector.
- Es solo una etiqueta: el puntaje sigue usando los grupos de siempre. El cuadro se define en `SECTOR_E_INDUSTRIA` de `config/sectors.py`, y el orden del filtro y de la columna "Sector" agrupa las industrias del mismo sector.

### Banderas (v1.2.21)

- En la columna **País** de la tabla clásica, en la vista visual y en el detalle de cada empresa se muestra la **bandera** en lugar del nombre (al pasar el mouse por encima aparece el nombre del país). Si el país no está en la lista o no vino de Yahoo, se muestra el nombre o un guion.
- Son imágenes (`assets/flags/<código>.png`, 48×36, del paquete `flag-icons`, licencia MIT) y no emojis, porque en Windows los emojis de banderas se ven como dos letras ("US"). Están las de los países de la lista de traducción de `app.py`; para sumar uno nuevo se agrega la imagen y su nombre en `ISO` de `ui/banderas.py`.
- El filtro "País" y el orden de la columna siguen usando el nombre.

### Colores sobrios y país de respaldo (v1.2.22)

- **Menos colores:** el color queda solo para la **categoría** (el cartel de la tabla clásica y el texto de la vista visual). El Fair Value (+% / −%), el Div. Yield, la cantidad de métricas (4/4), el punto de la barra de valoración y el rango de 52 semanas pasan a gris. Antes el +16% de MELI salía en verde mientras su categoría decía "parece bien valuada", y el semáforo del rango de 52 semanas sumaba otro color más. El rango de 52 semanas es ahora una barrita de un solo color (gris azulado).
- **Colores de Streamlit:** `.streamlit/config.toml` cambia el rojo que Streamlit trae por defecto (filtros, controles deslizantes, selectores) por un gris azulado.
- **País de respaldo:** `PAIS_MANUAL` en `config/sectors.py` completa el país cuando Yahoo no lo informa (hoy FISV y MRSH). El país que informa Yahoo siempre tiene prioridad.
- **Por qué una empresa puede mostrar pocas métricas (1/3, 1/4):** (1) las extranjeras (ADR) con datos de Yahoo en otra moneda tienen la mediana histórica rota y la métrica se descarta; Stock Analysis es la solución prevista; (2) si no paga dividendo, el Div. Yield no se puede calcular; (3) huecos de Yahoo en el valor actual (por ejemplo, P/FCF de FISV o EV/EBITDA negativo de Boeing); (4) BRK-B: Yahoo calcula el P/B con el valor de una acción A, y el resultado no sirve para la B.
- **Por qué el Fair Value y la categoría pueden no coincidir:** el Fair Value descarta un método cuyo precio implícito queda fuera de 1/3x–3x el precio, pero el puntaje sigue usando esa métrica; además el PEG entra en el puntaje y no en el Fair Value, y el puntaje incluye 15% de rango de 52 semanas. Ejemplo MELI (cache del 21/10): su P/FCF (269 vs mediana 14,7) se descarta del Fair Value (+16%) pero pesa 30% en el puntaje, con 2,2 puntos.

### Columna "Valoración" en la tabla clásica (v1.2.23)

- La tabla clásica reemplaza las columnas **Precio** y **Fair Value** por una sola columna **Valoración**, la misma barra de la vista visual: el **punto** es el precio de hoy (con su valor arriba), la **raya oscura** es el Fair Value promedio y la franja gris va alrededor de él (ver v1.2.24). El precio va arriba del punto y el Fair Value con su distancia (por ejemplo "+183%") va abajo, en la leyenda (ver v1.2.25).
- Al hacer clic en el encabezado **Valoración** se ordena por esa distancia (lo que antes ordenaba "Fair Value"). La categoría sigue en su columna y sigue saliendo del puntaje; la franja es solo una ayuda visual.

### Barra de valoración simplificada (v1.2.24)

- La barra de **Valoración** (tabla clásica y vista visual) ahora tiene: una **raya** fina, el **punto del precio** con el color de la categoría, la **raya oscura** del Fair Value promedio y una **franjita** gris alrededor del Fair Value. (La leyenda cambió de lugar en v1.2.25.) Ya no se dibuja el rango entre el método más bajo y el más alto.
- **(La franjita se sacó en la v1.2.33 y volvió en la v1.2.34, ahora siempre centrada en el Fair Value; ver esa sección. Los ajustes `FRANJA_FV_MODO` y `FRANJA_FV_MARGEN` ya no existen: ahora es `RANGO_FV_MARGEN`.)** Era solo dibujo: no cambiaba el Fair Value, el puntaje ni la categoría. Por defecto va del Fair Value −15% al +15%. En `config/ajustes.py`: `FRANJA_FV_MARGEN` cambia ese porcentaje, y `FRANJA_FV_MODO = "promedio_metodos"` la dibuja desde el promedio de los métodos que dan menos que el Fair Value hasta el promedio de los que dan más (con un solo método no hay franja).
- Como la categoría sale del puntaje y no de la franja, un precio puede quedar dentro de la franja con una categoría de "sobrevalorada" o "infravalorada".

### Precio sobre el punto y leyenda abajo (v1.2.25)

- En la barra de **Valoración** el precio de hoy se muestra **solo como número** (por ejemplo `$130`), justo arriba del punto de color. Sin la palabra "Precio".
- Debajo de la raya va la **leyenda**: a la izquierda "● Precio" (con el mismo punto del color de la categoría) y a la derecha "▌ Fair Value $Y +N%" (con la raya oscura y la distancia al Fair Value).
- Es solo un cambio de diseño: el Fair Value, el puntaje y la categoría no cambian. Si el precio queda muy cerca de un borde, el número se corre un poco para que no se corte.

### Caché del 22/10 con Stock Analysis como fuente principal (v1.2.26)

- **Resultado de la corrida:** Stock Analysis aportó datos a **165 de 166** empresas. Solo GEV quedó con Yahoo, probablemente por tener poca historia (la regla pide al menos 3 años fiscales). MRSH (Marsh McLennan) ya está incluida.
- **Métricas por empresa:** antes 9 empresas tenían 0 o 1 métrica; ahora ninguna. Quedan 3 con 2 métricas: BRK-B y NU (no pagan dividendo) y BA (sin EV/EBITDA actual ni dividendo). Reparto actual: 4/4 en 122 empresas, 3/4 en 21, 3/3 en 20, 2/4 en 1 y 2/3 en 2.
- **Datos rotos que se corrigieron:** el caché viejo traía medianas imposibles de empresas de afuera (por ejemplo MUFG: mediana de P/B 0,01 y de PER 0,10; ahora 1,00 y 17,62). Por eso 71 de 165 empresas cambiaron de categoría; la mayoría se movió un solo escalón. Parte del cambio puede deberse a un día de diferencia en los precios (21/10 vs 22/10), pero la mayor parte viene del cambio de fuente.
- **Fair Value y categoría:** solo 3 empresas quedan en contra por más de 5% (INTC, WDC y VST).
- **Cosas a tener en cuenta (no se cambió nada):**
  - **Dividend Yield de ITUB:** la app muestra ~1,5% (Stock Analysis y Yahoo coinciden en la tasa regular). Trendlyne informa 5,65% sobre los últimos 12 meses; en 2025 los dividendos fueron mucho mayores que en años anteriores (posibles pagos extra: es una inferencia, no lo confirmé). Es una diferencia de definición.
  - **GEV:** su mediana histórica sale de pocos años; es menos confiable que la del resto.
  - **Grupos con muchas "sobrevaluadas":** Energía (8 de 10) y Bancos y seguros (10 de 22). Puede ser real o efecto de compararse con una mediana de años de múltiplos bajos; queda para revisar.
  - **MELI:** el P/FCF de Stock Analysis (7,58) parece bajo; su flujo de caja incluye el negocio financiero. No está verificado.

### Pantalla: Sector en negrita, celeste en el Fair Value y nueva escala (v1.2.27)

- **Sector / Industria:** el sector va en **negrita** y la industria entre paréntesis (por ejemplo **Financiero** (Pagos y datos)). En el filtro, como no admite negrita, se ve "Financiero (Pagos y datos)". Los sectores sin industria muestran solo el nombre en negrita.
- **Market Cap** en negrita (tabla clásica y vista visual).
- **Barra de Valoración:** la raya y la franja del Fair Value usan tonos de **celeste claro**; la rayita del Fair Value es un celeste más fuerte. El punto del precio sigue con el color de la categoría.
- **Escala de valoración** (arriba de la tabla, estilo GuruFocus): título y cinco tramos de color con su rango de puntaje (70 o más, 58 a 69, 42 a 57, 30 a 41, menos de 30). Sin circulitos ni cuadraditos, también en el filtro y en el cartel de la categoría. El filtro de categorías ahora se llama **Valoración**.
- **Colores de las categorías** (más fáciles de distinguir): verde oscuro, verde lima, amarillo, naranja y rojo. El código repinta solo los cachés viejos según el nombre de la categoría, así que no hace falta regenerar nada.

### Tabla visual definitiva, filtros nuevos y reglas para GEV y MELI (v1.2.28)

**Las cuatro cosas que habían quedado anotadas en v1.2.26 (decididas con Guille):**
- **Dividend Yield de ITUB:** se deja como está (~1,5%, la tasa regular; la diferencia con otros sitios es de definición).
- **GEV (poca historia):** si una métrica tiene menos de **3 años** de historia propia (`MIN_ANIOS_MEDIANA_PROPIA` en `config/sectors.py`), la app no usa su mediana propia sino la **mediana de su sector** (la misma regla de respaldo que ya existía, con al menos 5 empresas pares). El caché ahora guarda cuántos años hay detrás de cada mediana (`anios_historia`). **Ojo:** el caché del 22/10 todavía no traía ese dato, así que para GEV se cargó a mano "2 años" (es una inferencia mía: cotiza desde abril de 2024). En la próxima corrida de `generar_cache.bat` el dato real reemplaza a ese. Efecto: GEV pasó de 92 puntos ("Podría estar infravalorada") a 39 ("Tendencia a sobrevalorada").
- **Energía y Bancos y seguros ("muchas sobrevaluadas"):** se deja como está.
- **MELI:** el P/FCF se descarta con una lista corta y explícita (`METRICAS_EXCLUIDAS` en `config/sectors.py`): su flujo de caja libre es unas 6,5 veces su ganancia y parece incluir fondos de clientes de Mercado Pago. MELI queda con 2 de 4 métricas; pasó de 81 a 74 puntos y sigue "Podría estar infravalorada". El motivo se ve en el detalle de la empresa. Ninguna otra empresa cambió.

**Tabla visual (ahora es la tabla principal):**
- Los **títulos ordenan al tocarlos** (flecha ▼ / ▲, la columna ordenada se oscurece): Empresa, Mkt Cap, Valoración (por distancia al Fair Value), Puntaje y Div. Yield. Títulos centrados, en blanco y más grandes; la columna Valoración tiene un tono azul clarito.
- **Empresa:** "Nombre • TICKER" con el mismo tono y tamaño; abajo, **sector** (industria) y la bandera del país. El **Market Cap** va en negrita, en la misma línea del nombre (a la derecha) y bajo su propio título "Mkt Cap", que también ordena. Los nombres salen completos desde la próxima corrida de `generar_cache.bat` (Yahoo daba nombres cortados; ahora se usa el nombre largo); mientras tanto se limpian las comas que quedaban colgadas.
- **Div. Yield:** número grande y mini gráfico con la serie anual contra su línea de **mediana de N años**. Mientras el caché no traiga la serie (se genera con la próxima corrida de `generar_cache.bat`) se ve el número y debajo "Mediana histórica: X%".
- **Rango de 52 semanas:** ya no está en la tabla; sigue en el detalle de cada empresa.
- La **tabla clásica** queda solo para revisión: tildando "Vista de revisión: métodos del Fair Value".
- Sector, industria y país **se siguen pudiendo filtrar** aunque ya no sean columnas (lo único que se pierde es ordenar por esas columnas).

**Filtros:** Sector / Industria y Valoración ahora son **pastillas** (sin selección = todas; la elegida se ve en azul oscuro). Requiere `streamlit>=1.46.0` (ya está en `requirements.txt`).

### Aviso legal fijo (v1.2.29; desde la v1.2.41 va al final de la página, ver esa sección)

- Barra fija al pie de la pantalla: "Herramienta de filtrado inicial, con fines informativos y educativos. No es una recomendación de inversión ni una oferta de compra o venta. Los datos pueden tener errores o estar desactualizados: investigá cada empresa antes de decidir." Se ve siempre.
- El texto es una base: se cambia en `config/ajustes.py` (`AVISO_LEGAL`; si se deja vacío no se muestra). Por ser Guille asesor registrado, conviene que lo revise y lo ajuste a lo que corresponda.
- README: se corrigió la frase vieja de "cada 6 horas" (la app solo lee el caché) y se agregó cómo limitar quién ve la app.

### Prueba de ROE y recompras, y notas sobre las tasas (v1.2.30, solo herramienta: no cambia ningún puntaje)

- **Nuevo `probar_roe_recompras.bat`:** baja de Stock Analysis (la misma página de ratios anuales que ya usa `generar_cache`, una por empresa, con pausa y respetando robots.txt) el **ROE**, el ROIC, las **recompras netas de acciones** ("Buyback Yield / Dilution"), el payout, el dividendo, el P/B y el PER, con hasta 5 años de historia. Guarda `resultados_roe_recompras.json` y `.txt`. Sirve para probar **aparte** (sin tocar la app) si ajustar el P/B de los bancos por su ROE, o sumar las recompras al dividendo, cambia el resultado y vale la pena. Se corre una sola vez; `python probar_roe_recompras.py JPM BAC` prueba solo algunas.
- **Puntaje "en sombra" (vs sector):** ya existe desde la v1.2.13 y se guarda en el caché (`score_total_sector`). Se ve solo en el panel "Seguimiento" (no en el detalle de cada empresa), que compara oficial contra sombra apenas hay dos copias del caché separadas por el mínimo de días. Con la actualización trimestral, la primera comparación posible es en diciembre.
- **Nota del 22/10 (simulación, no está en la app):** hoy el múltiplo medio de cada sector está muy por encima de su mediana de 5 años en Bancos (P/B 1,65 veces), Energía (P/FCF 1,46; EV/EBITDA 1,32) y Materiales, y por debajo en Software (0,63) y Comunicación (0,61–0,80). Por eso Energía (90 %) y Bancos (64 %) concentran las "sobrevaluadas". No se puede distinguir con estos datos si el sector está realmente caro o si cambió el nivel de tasas/mercado. Decisión pendiente (opciones: esperar el historial, ajustar cada empresa por lo que se encareció su sector, o combinar).

### Tabla visual: categorías tipo GuruFocus, dibujito del yield, nombre y ticker, tipografía (v1.2.33)

- **Categorías (solo cambia cómo se leen en pantalla):** son cinco niveles al estilo GuruFocus y todos empiezan con "Podría estar" porque es una estimación y no una afirmación: *significativamente infravalorada*, *moderadamente infravalorada*, *razonablemente valuada*, *moderadamente sobrevalorada* y *significativamente sobrevalorada*. Los cortes de puntaje no cambiaron (70 / 58 / 42 / 30). Los nombres que guardan el caché y las copias del historial siguen siendo los de siempre (`PODRÍA ESTAR INFRAVALORADA`, etc.); la tabla de equivalencias es `NOMBRE_VISIBLE` en `scoring/engine.py`. Por eso no hay que regenerar nada.
- **Etiqueta de valoración:** ahora es una pieza de color lleno, más grande (15 px) y centrada, para que los cinco colores se distingan bien. La escala de arriba muestra solo los nombres; el rango de puntaje de cada tramo aparece al pasar el mouse.
- **Barra de valoración (reemplazada en la v1.2.34):** sin franja ni leyenda. El **punto** es el precio (con su valor arriba) y la **rayita azul** es el Fair Value promedio, con su valor y la distancia al precio **justo abajo**. La barra solo deja un margen del 15 % a cada lado para que dos valores parecidos queden cerca (es solo dibujo).
- **Div. Yield (el dibujo cambió en la v1.2.34: ahora muestra el recorrido de los años; la escala corta queda de respaldo):** debajo del número hay una escala corta: la marca del centro es la **mediana histórica** y el punto es hoy. A la derecha rinde más que lo habitual y a la izquierda menos. El punto es **rojo, naranja, amarillo, verde claro o verde** según el puntaje que ese dividendo le da a la empresa en el score (mismos cortes que las categorías); si ese dato no está, según cuánto se aleja de su mediana. Si el puntaje usó la mediana de su sector (poca historia propia, ej. GEV), el dibujo y el texto muestran esa misma mediana ("Mediana del sector"). El texto dice "Mediana histórica" (desde la v1.2.35 ya no muestra la cantidad de años).
- **Empresa:** **Nombre** en negrita y (TICKER) sin negrita ni punto de separación; abajo, sector (industria) y bandera, sin negrita. **Market Cap** pasó a una columna propia, con ese nombre completo y los números centrados.
- **Tipografía:** Inter (pensada para pantallas y tablas de números; viene incluida en `assets/fuentes/`, no se baja de internet). Para volver a la de Streamlit: `FUENTE_APP = ""` en `config/ajustes.py`.
- **Vista de revisión (tabla clásica):** se ensancharon las columnas y la etiqueta de categoría puede ocupar más de una línea.
- **`probar_roe_bancos.bat`:** igual que `probar_roe_recompras.bat` pero solo para las 22 empresas de Bancos y seguros (2 o 3 minutos). Deja los mismos dos archivos de resultados.

### Auditoría de Opus: Fair Value, métricas, caché y pantallas (v1.2.50, 25/10/2026)

Cambios decididos por el dueño después de la auditoría (todo el texto sigue siendo una estimación, nunca una recomendación):

- **Fair Value (`data/fetcher.py`, `calc_fair_value`):** (1) un método que da menos de 1/3 o más de 3 veces el precio YA NO se descarta: entra al promedio con el precio recortado a ese tope (se descartan solo los datos imposibles, `RANGOS_PLAUSIBLES`); así el Fair Value y el puntaje cuentan las mismas métricas y se achican las contradicciones. (2) EV/EBITDA y EV/Ventas pasan por la deuda: precio × (1 + k × (mediana/actual − 1)), con k = valor de la empresa / valor de mercado = (EV/Ventas) / (P/S) de Stock Analysis; sin k, o con k raro (fuera de 0,2 a 5), se usa k = 1 (la cuenta de antes). (3) El método de dividendo usa el rendimiento de Stock Analysis (la misma fuente del puntaje).
- **Métricas (`config/sectors.py`):** P/S → **EV/Ventas** y Dividend Yield → **Rendimiento total** (dividendo + recompras netas, `data/stockanalysis.py`, `calcular_rend_total`) cuando la empresa tiene el dato nuevo con 3 años de historia o más; si no, sigue con la métrica de siempre. No se aplica al Dividend Yield de los REITs. P/B sale de Materiales y Energía (10%, repartido en proporción). Ningún sector pone más de 30% en el rendimiento al accionista (Utilities 45 → 30, Consumo Básico 35 → 30; el exceso se reparte en proporción).
- **P/FFO y P/AFFO (REITs):** ya no se aproximan con el P/E (en un REIT el P/E está deformado por la depreciación). Si Stock Analysis no trae el dato real, la métrica no cuenta y su peso se reparte entre las demás (afectaba a PLD y WELL).
- **Dividend Yield sin respaldo de sector:** si la empresa no tiene historia propia suficiente (GEV), la métrica no cuenta y su peso se reparte.
- **Historia corta:** una métrica cuya mediana se armó con solo 3 de los 5 años pesa la mitad (puntaje y Fair Value). No se muestra nada en pantalla.
- **Caché más seguro:** `generar_cache.py` controla la descarga (95% de las empresas con precio, filas y puntajes contra el caché anterior) antes de reemplazar el bueno, escribe a un archivo temporal y recién después lo reemplaza; si no pasa, guarda lo descargado en `data/cache_rechazado.json` y deja el caché bueno intacto (`--forzar` para saltear el control). Cada fila guarda su `fecha_dato`. `actualizar_ticker.py` guarda igual de seguro. Si el caché principal está roto, la app usa la última copia válida de `data/historial/`. `data/cache_datos.json` SÍ se versiona (el `.gitignore` decía lo contrario).
- **`incorporar_v150.py`:** carga al caché, sin bajar nada, EV/Ventas, Rendimiento total y los años de historia de cada métrica a partir de `resultados_ps.json` y `resultados_roe_recompras.json` (ya bajados), y vuelve a puntuar. Con `generar_cache.bat` todo se baja junto.
- **Pantallas:** la ficha ya no muestra el peso de cada métrica ni la "Revisión de los métodos del Fair Value"; "Abrite una cuenta con nosotros" pasó adentro del menú "Sobre Nosotros"; la escala de valoración queda en una sola fila (en el celular, una debajo de otra); la tarjeta del celular rotula el puntaje; las variables de la tabla se agrupan en "Datos básicos" y "Múltiplos".
- **A decidir el 1/12/2026 con la lista nueva de GuruFocus y los retornos reales:** marcar "historia no comparable" cuando el negocio cambió (ej.: Utilities y la demanda de energía por inteligencia artificial) y sacar el 15% técnico (rango de 52 semanas) de la categoría.

### Barra con tres menús, "Quiénes somos", variables a elegir, buscador en la franja y ficha plegable (v1.2.49)

- **Sin cambios de método:** el puntaje, las categorías y el Fair Value son los de la v1.2.48 (el cache es idéntico).
- **Barra negra:** tres menús que se cierran entre sí: **Sobre Nosotros** (Quiénes somos · Nuestras Redes: YouTube, Instagram e Intramed a color · Contactános: Gmail y WhatsApp a color), **Comentarios** (el formulario, ahora aparte) y **Abrite una cuenta** (botón verde destacado con Balanz e Inviu, para que no choque con Sobre Nosotros). Se fue "Seguinos". Los iconos sueltos de un solo color ya no van en la barra (`ICONOS_EN_BARRA = False` en `config/ajustes.py`; en `True` vuelven). **WhatsApp:** falta el QR / el número; mientras tanto el icono aparece apagado con "próximamente" (cargar el número en `ENLACES_MARCA["whatsapp"]`).
- **Buscador en la franja negra**, centrado, desde 1280 px de ancho (en pantallas más angostas y en el celular queda arriba de la tabla como antes).
- **Quiénes somos** (`ui/quienes.py`, se abre con `?pagina=quienes`): el texto de Guille con retoques mínimos (anotados en el archivo) y las dos tarjetas con foto (`assets/marca/foto-*.png`). Se escribió "registrado en la CNV" en lugar de "avalado" (la CNV registra, no avala). Pendiente: mejores fotos.
- **Variables a ver en la tabla** (`ui/variables.py`): un solo control arriba de todo en el Filtro, con buscador ("Buscá y elegí qué ver") y las 15 variables como pastillas (las de siempre vienen con tilde y en negrita; al pasar el mouse se ve una explicación corta). Al elegir una aparecen sus filtros abajo (Sector e industria, Precio mínimo/máximo, Puntaje mínimo/máximo, cada criterio con su mínimo y máximo, etc.). "Volver a las variables de siempre" restablece. Reemplaza a "Columnas de la tabla", "Agregar criterios" y "Métricas mínimas" (el mínimo de métricas quedó fijo en 1). Quedan en la URL (`x`, `pr`, `sc`).
- **Tabla:** se fue "Cómo leer la tabla"; la explicación de "Empresa" está en un "?" del encabezado. **Excel:** "Descargar la tabla en Excel" baja la tabla como está filtrada y con las variables elegidas.
- **"Actualizar datos"** ya no está en el Filtro: pasó al panel `?debug=1`. Sin ese botón la app igual se actualiza sola (datos cada 6 h, precios cada 5 min); el botón solo sirve para forzar la lectura justo después de subir un cache nuevo.
- **Ficha de empresa:** el encabezado perdió el mosaico CEDEAR y el "dólar implícito": abajo del precio en dólares va, más chico, "Precio en pesos $ X (ratio N : 1)" y "Dato al dd/mm/aaaa hh:mm". La descripción de Yahoo va **completa** en una banda ancha (sin resumen escrito a mano: se borró `config/descripciones.py`; sin `data/fichas.json` dice "Descripción pendiente de cargar"). Debajo, **mosaicos desplegables** (el primero abre solo; se cambia en `ABIERTOS` de `ui/ficha.py`): Resumen de la empresa (capitalización, rango de 52 semanas como barrita con la marca de hoy y los precios en los extremos, Dividend Yield con su dibujito), Score de calidad y Valoración (con un "?" que cuenta, sin detalles del método, cómo se llega a la lectura), Estadísticas de la empresa (se unió con el desglose: cada métrica con su dibujito contra la mediana, su Fair Value, su peso y la mediana; sin "Score" ni "Fuente"; sin "(US$)"), la línea de precios y la revisión de los métodos. Se sacó "Cómo sale el puntaje". La **Fuente** va una sola vez, debajo del Aviso, en el pie ("Stock Analysis y Yahoo Finance", con una nota si la descripción es traducción automática).
- **Foso (moat):** no se agregó. Hoy el cache no trae ROIC; la forma de tenerlo es calcularlo con el DCF de Guille (`classify_moat`) para las 166 y guardarlo trimestral en `data/foso.json`, rotulado como estimación propia. Es una decisión pendiente.

### Menú "Sobre Nosotros", "Cómo leer la tabla" desplegable, columnas que se pueden sacar y Excel al costado (v1.2.48)

**El método no cambia** (puntajes, categorías y Fair Value idénticos; el cache no se tocó). Es un cambio de pantalla.

- **Pie y ficha sin lenguaje interno:** ya no se avisa de qué fuente salió cada precio (ni "Stock Analysis, de respaldo" en el pie, ni la fuente en el encabezado de la ficha
  ni en el mosaico CEDEAR). El pie dice "Precios en dólares al dd/mm/aaaa (consultados hh:mm)"; el encabezado de la ficha, "Dato del dd/mm/aaaa (consultado hh:mm)"; el mosaico
  CEDEAR, "Dólar implícito: $ N". En el desglose de métricas de la ficha sigue "Fuente: …" por métrica (es de dónde salió el múltiplo histórico). La fuente de cada precio
  sigue guardada en el dato (`precio_fuente`) por si hay que revisarla.
- **"Cómo leer la tabla" es un menú desplegable**, cerrado al abrir la página, arriba de la tabla. "Tocá el nombre para ver su página con todo el detalle." va en azul
  (clase `tv-tip`). Explica solo las columnas que se ven.
- **Botón "⬇ Descargar en Excel"** en la misma fila, pegado al borde derecho (antes estaba dentro del Filtro). El Excel trae las empresas, el orden y **las columnas que se ven**.
- **Columnas de la tabla (en el Filtro de empresas):** se puede sacar cualquier columna menos Empresa (Sector e industria, Precio, Capitalización bursátil, Valoración, Puntaje de
  calidad); con todas sacadas queda solo Empresa. Se guarda en la URL al abrir una empresa y volver. Si se ordenaba por una columna que se sacó, vuelve al orden de arranque
  (capitalización). En el celular el selector "Ordenar por" también respeta las columnas que se ven.
- **Valoración siempre en dos líneas en la computadora** ("Significativamente" / "Infravalorada"; "Razonablemente" / "Valuada"), sin depender del ancho de la columna. En el celular
  y en la ficha se lee seguida, en una sola línea.
- **Barra de arriba:** un solo menú "Sobre Nosotros ▾" con panel **blanco** (letras oscuras): Quiénes somos (queda "próximamente" hasta cargar el link en `ENLACES_MARCA`), los logos de
  Balanz e Inviu en sus colores (cada uno abre la apertura de cuenta), Comentarios (formulario) y Seguinos (YouTube, Instagram, mail, WhatsApp si hay link, Intramed). Los iconos
  siguen también en la barra (se esconden en pantallas angostas, por eso están en el menú). El logo de Intramed va a todo color sobre un círculo blanco (el de un solo color casi no se veía).

### Tabla con 6 columnas y criterios agregables, buscador, ficha tipo Fiscal AI y precios con respaldo (v1.2.47)

- **Sin cambios de método:** el puntaje, las categorías y el Fair Value son los de la v1.2.46 (el cache es idéntico). Tampoco se recalcula el puntaje con el precio de hoy (cambiarlo sería un cambio de método: queda para decidir).
- **Tabla por defecto (6 columnas):** Empresa (abajo, bandera y ticker) · Sector e industria · Precio (solo US$; sin "cotización de origen") · Capitalización bursátil · Valoración · Puntaje de calidad. **Dividend Yield y Fair Value ya no vienen por defecto**: se suman con "Agregar criterios" y, si no, se ven en la página de cada empresa.
- **Agregar criterios (estilo Fiscal AI):** en el Filtro de empresas, un desplegable con 9 datos (Dividend Yield, Fair Value, P/E, EV/EBITDA, P/FCF, P/Book, P/S, PEG, posición en el rango de 52 semanas). Cada uno suma una columna y, si se escribe un mínimo y/o un máximo, filtra. `ui/criterios.py` (para sumar otro, agregar una línea a `CRITERIOS`). Los criterios y los filtros quedan en la URL (`estado.py`).
- **Filtros como desplegables:** Sector, Industria, Valoración y País (multiselect), capitalización mínima (desplegable) y métricas mínimas. "Vista de revisión de los métodos" salió del filtro: ahora es un mosaico en la página de cada empresa.
- **Buscador** arriba de la tabla (con lupa): busca por nombre o por ticker, sin importar mayúsculas, tildes ni signos.
- **"Cómo leer la tabla"** arriba de la tabla, en el orden de las columnas que se ven (y suma la explicación de cada criterio agregado). Los "?" de los encabezados se sacaron: la explicación aparece al pasar el mouse.
- **Sector e industria (informativo):** `config/industrias.py` tiene la industria en castellano de las 166 empresas (armada a mano; Yahoo's industry queda guardada en `data/fichas.json` para comparar). **No interviene en el puntaje ni en el Fair Value**, que siguen usando el grupo de scoring de `config/sectors.py`.
- **Página de la empresa (formato Fiscal AI, estética TodoCedears):** encabezado con logo, nombre, "Mercado: TICKER" (con **ADR** si lo es), país y precio; "Resumen de la empresa" (descripción de Yahoo con "Mostrar más", nombre, CEO, sitio web, sector, industria, mercado, sede, empleados); Score de calidad, Valoración y CEDEAR (ratio, precio en pesos y de qué fuente salió); "Estadísticas de la empresa" (Perfil / Valoración / Crecimiento); rango de 52 semanas, Dividend Yield contra su mediana, línea de precios y **"Revisión de los métodos del Fair Value"** (qué métodos entraron, con su peso y precio, y los que no, con el motivo). Si falta un dato, esa fila no se muestra: no se inventa nada. "Año de fundación" no está (no hay fuente gratuita confiable).
- **`data/fichas.json` y `bajar_fichas.bat` (nuevo, se corre en la PC, una vez por trimestre junto con el cache):** baja de Yahoo la descripción, el CEO, el sitio web, los empleados, el mercado donde cotiza, el valor de empresa, las acciones, los ingresos y el crecimiento de cada empresa; traduce la descripción con deep-translator (Google, traducción automática: se avisa en pantalla; el original en inglés queda guardado). Yahoo bloquea a los servidores en la nube, por eso se baja en la PC y se sube el archivo. Sin el archivo, la página pide el mercado a Yahoo en el momento (el resumen propio de `config/descripciones.py` se borró en la v1.2.49).
- **ADR (`config/mercados.py`):** lista curada a mano (la lista de ADR no sale de Yahoo). AZN dejó de ser ADR en febrero de 2026; ASML cotiza como "NY Registry Shares", no ADR. `bajar_fichas.py` avisa si una empresa extranjera que cotiza en EE. UU. no está en la lista.
- **Precios en pesos con respaldo:** además de Yahoo (`SIMBOLO.BA`) se lee la tabla de CEDEARs de **Rava**. Para cada empresa se juntan los precios y se usa el primero cuyo dólar implícito (pesos × ratio ÷ dólares) cae a menos de 3 % de la mediana de todas; si ninguno, el más cercano mientras no pase de 25 %. Así un precio viejo o de otro instrumento (DIS, UL, SNOW, ISRG, ORLY, SIEGY) se reemplaza por el de Rava, y los CEDEARs que Yahoo no trae (BNY, MRSH) salen de Rava. La página dice de qué fuente salió cada precio.
- **Precios en dólares con respaldo:** Yahoo primero; las empresas que Yahoo no devuelve se piden de a una a **Stock Analysis** (respeta `robots.txt`, con tope de 30 empresas y 25 segundos por consulta). Desde la v1.2.48 el pie ya no avisa de qué fuente salió cada precio.
- **Ratios corregidos en `data/cedears.csv`:** BAC y ROST 4:1 (la tabla de Rankia trae 41:1: es un error de tipeo), BNY y MRSH con su símbolo de BYMA, HWM sacado (su ratio no cerraba con el precio en pesos). Sin confirmar: SCHW (13:1).
- **Para probar en la PC:** `probar_cedears.bat` (ahora muestra la fuente de cada precio y las que se descartaron) y `bajar_fichas.bat`. Ni Rava ni Stock Analysis se pudieron probar en vivo desde el entorno de desarrollo (está bloqueado): los lectores se probaron con páginas simuladas y, si el formato cambia, la fuente se ignora sin romper nada.
- **Cruce DCF (24/10):** ver `Cruce_Screener_vs_DCF_vs_GuruFocus_24-10-2026.xlsx` (no cambia ningún método).

### Tabla más liviana, ficha de empresa en mosaicos, precios en vivo y CEDEARs (v1.2.46)

**El método no cambia**: puntajes, categorías y Fair Value son idénticos a la v1.2.43/v1.2.45 (el caché no se tocó).

- **Tabla:** negrita solo en el nombre de la empresa, el puntaje y la categoría de la Valoración; en Capitalización bursátil y Precio el signo es **US$**
  (en Argentina "$" se lee como pesos). Un "?" al lado de cada título explica la columna (el de Empresa menciona el buscador editable del Filtro de
  empresas). Se sacó la cantidad de empresas. La columna Dividend Yield muestra solo el número de hoy; el dibujito con la mediana pasó a la ficha.
  El botón de Excel quedó chico, dentro del Filtro de empresas. El Filtro de empresas tiene un buscador por nombre o ticker.
- **Noticias calientes del día:** sin "Ámbito" ni "últimas 24 hs". La fuente es CNBC con los titulares traducidos al español (traducción automática,
  puede tener errores; si falla queda el titular en inglés). No hay un feed de CNBC en español al que se pueda llegar, por eso se traduce. Una sola nota por
  ticker: si una nota nombra una empresa que ya salió en otra más importante, se saltea y se sigue con la que viene (`ordenar` en `ui/noticias.py`).
- **Ficha de empresa** (`ui/ficha.py`), en mosaicos: Score de calidad (grande), Valoración con su Fair Value, Precio, Capitalización bursátil, Sede fiscal
  (país), CEDEAR (ratio de conversión y precio en pesos), Descripción (hasta la v1.2.48 salía de `config/descripciones.py`, borrado en la v1.2.49), Sector e industria,
  Rango de 52 semanas, Dividend Yield contra su mediana, cómo sale el puntaje, y abajo la **línea de precios**: el precio de hoy abajo y, arriba, una flecha
  celeste por cada método del Fair Value (con su nombre y valor), una azul oscura con el promedio, y el **PEG** en gris como dato informativo (no entra al
  puntaje ni al Fair Value; se calcula con el precio del caché, como su múltiplo). En el celular los mosaicos van uno abajo del otro.
  **El "Score de calidad" hoy es el mismo puntaje de precio del screener** (decisión de Guille, provisoria): cuando exista el score de calidad se cambia
  `_tile_score` en `ui/ficha.py`.
- **Precios en vivo** (`data/precios_vivos.py`, `PRECIOS_VIVOS` y `PRECIOS_MINUTOS_CACHE` en `config/ajustes.py`): hasta la v1.2.45 la tabla mostraba el precio
  del caché (se baja una vez por mes desde la PC), por eso no se movía. Ahora, al abrir la app, se baja de Yahoo el último precio de cada empresa (un solo
  pedido, 5 minutos en memoria) y se usa en la tabla y en la ficha; cambian el porcentaje contra el Fair Value, la capitalización, el Dividend Yield de hoy y la
  posición en el rango de 52 semanas. **El puntaje y la categoría NO se recalculan con el precio nuevo** (siguen saliendo de los múltiplos del último caché):
  recalcularlos en vivo sería un cambio de método y lo decide Guille. Un precio que se aleje más de 0,4x–2,5x del del caché se ignora. Si Yahoo no responde,
  la app sigue con el precio del caché y el pie no muestra el renglón "Precios de Yahoo Finance al ...". Desde el entorno de desarrollo Yahoo está bloqueado:
  **esto se probó con un Yahoo simulado y falta verlo andar de verdad** (ver el plan de validación).
- **CEDEARs** (`data/cedears.csv`, `data/cedears.py`): ratio de conversión de cada empresa y su símbolo en BYMA (BAC es BA.C, BBVA es BBV, BNY es BK, BRK-B es
  BRKB, DIS es DISN, MRSH es MMC). Fuente: tabla de BYMA tal como la publica Rankia (actualizada el 20/10/2026), con controles cruzados en algunos casos
  (ARM 27:1 contra TradingView; AZN 4:1, BX 30:1 y el 1:4 de SAN contra la librería CEDEARData de Eco Valores). Los ratios cambian con splits y programas nuevos.
  El precio en pesos sale de Yahoo (símbolo de BYMA + ".BA") y solo se muestra si pasa un control: el dólar que implica (pesos x ratio / dólares) tiene que estar a
  menos de 25% de la mediana de todos los CEDEARs; si no, aparece "—". **`probar_cedears.bat`** (en tu PC) lista el dólar implícito de cada CEDEAR y marca los que se
  apartan más de 10%: sirve para detectar ratios mal cargados.

### Vuelta a la v1.2.43, segunda mirada con el DCF y cambios de pantalla (v1.2.45)

**1) Vuelta atrás (decisión de Guille del 23/10/2026: "volvamos un paso para atrás").** La regla del PEG creíble (v1.2.44) quedó **apagada**: `PEG_CONDICIONAL["sectores"] = ()` en `config/sectors.py`. El puntaje, la categoría y el Fair Value de las 166 empresas son **idénticos a los de la v1.2.43** (se comprobó campo por campo). El código de la regla sigue ahí y probado; para prenderla de nuevo hay que poner `("Semiconductores", "Hardware y servicios TI")` en `"sectores"` y re-puntuar el caché. Motivo: la regla acercaba AVGO y NVDA a GuruFocus pero alejaba a AMAT, ADI, LRCX y DELL, subía mucho sus Fair Value, y dejaba a AVGO "razonablemente valuada" con un Fair Value 40 % por debajo del precio. En vez de afinar el PEG se prueba otra cosa: la segunda mirada con el DCF.

**2) Segunda mirada con el DCF (en curso, no cambia ningún puntaje).** La idea: para las empresas que el screener ve caras (categorías "tendencia a sobrevalorada" o "podría estar sobrevalorada"), ver qué dice el DCF propio (repositorio `M-todo-DCF`, pantalla "Modo lote") y así detectar los casos donde el screener se equivoca por mirar solo múltiplos contra su propia historia (AVGO: todos sus múltiplos están por encima de su historia, salvo el PEG). Hoy son **85 empresas**; en **23** de ellas GuruFocus no las ve caras (marcadas primero en la lista): TSLA, V, JPM, AVGO, VRTX, ABNB, RIO, MSI, LIN, ANET, SBUX, ARM, ORLY, CL, UNP, ADP, MS, SNOW, AIG, COIN, VST, TLN, ECL. Lista completa para pegar en el lote (las 23 primero, el resto de la más cara a la menos cara): `TSLA, V, JPM, AVGO, VRTX, ABNB, RIO, MSI, LIN, ANET, SBUX, ARM, ORLY, CL, UNP, ADP, MS, SNOW, AIG, COIN, VST, TLN, ECL, PBR, DELL, SAN, ITUB, PANW, XOM, AMD, ABBV, DE, BBVA, EQNR, AAPL, CSCO, SHEL, PSX, HSBC, PM, FCX, TTE, WMT, AMAT, AMGN, CAT, MO, JNJ, ING, LRCX, BNY, MRVL, MRK, MMM, CVX, NVS, MUFG, COP, WELL, BRK-B, INTC, KO, C, KLAC, SCCO, BP, SIEGY, WDC, CRWD, BHP, GILD, ADI, PFE, TSM, TXN, CVS, ASML, GEV, TMO, USB, ROST, SONY, PCAR, IBKR, GSK`. El lote lo corre Guille en su app de DCF (Yahoo está bloqueado desde el entorno de Claude) y devuelve el Excel. Con ese Excel se comparan, por empresa: categoría del screener, Fair Value del screener, valor por DCF y por múltiplos del DCF, y categoría de GuruFocus; y se mira si una segunda mirada mejoraría el método. **No se implementa nada en el screener sin decisión explícita de Guille.**

**3) Cambios de pantalla (todos pedidos por Guille el 23/10/2026):**
- **Encabezado:** franja **gris oscuro** (antes negra con filete verde); los textos ("Quiénes somos", "Abrite una cuenta con nosotros", "Comentarios") y, **a la derecha de ellos**, los iconos (YouTube, Instagram, mail, WhatsApp, Intramed) **de un solo color** (gris claro, blanco al pasar el mouse); el icono de Intramed es `assets/marca/intramed-mono.png` (versión blanca del original, que sigue en `intramed.png`). **"Abrite una cuenta con nosotros" ya no lleva recuadro.** Los iconos siguen escondidos en pantallas de menos de 1180 px, como antes.
- **Paneles blancos con sombra suave y sin bordes duros:** la tabla, los recuadros de Noticias y Filtro de empresas, las tarjetas del celular y las de la página de cada empresa. El **fondo de la página** pasa a un gris casi blanco (`FONDO_PAGINA = "#f5f6f8"` en `config/ajustes.py`) para que los paneles blancos se noten; con `"#ffffff"` vuelve al blanco de siempre. El encabezado de la tabla usa el mismo gris oscuro del encabezado de la página.
- **Columna Valoración:** la categoría en **negrita y con el color de su categoría** (verde para las baratas, rojo para las caras, etc.; se mantuvo el color por categoría para no mostrar en verde una empresa cara) y, debajo, **más chico y en gris**, "Fair Value $315 (+48%)".
- **Orden inicial por capitalización bursátil**, de mayor a menor (antes por Valoración); se puede cambiar tocando cualquier título, como siempre. `ORDEN_INICIAL` en `app.py`.
- **"Market Cap" se llama ahora "Capitalización bursátil"** en la tabla, el filtro, el selector del celular, la página de la empresa y el Excel.
- **Signo de pregunta "?"** al lado de "N empresas": despliega una descripción breve de cada una de las 7 columnas (`AYUDA_TABLA` en `ui/tabla_visual.py`).
- **Empresas subrayadas** (línea fina gris, azul al pasar el mouse): en el celular no existe el "pasar el mouse", así que el subrayado fijo es lo que avisa que se puede tocar. Vale para el nombre y el ticker.
- **Noticias Calientes y Filtro de empresas, uno al lado del otro** (en el celular quedan uno abajo del otro). Cada uno se despliega hacia abajo en su mitad y la mitad que se abre se **ensancha** (más ancho para los filtros). Los controles del filtro pasaron a ir de a dos por fila.
- **"Screener" se llama ahora "Filtro de empresas".**
- **Precio:** el título lleva debajo, chico y menos llamativo, "(Cotización origen)"; igual en las tarjetas del celular, en la página de la empresa y en el Excel ("Precio (USD, cotización origen)"). Es el precio de la acción en su mercado de origen, no el del CEDEAR en pesos.

**Lo que NO cambió:** metodología, pesos, categorías, Fair Value y datos (el caché es el de la v1.2.43).

### PEG con historia creíble en Semiconductores y Hardware (v1.2.44)

> **Apagada el mismo día (v1.2.45):** Guille pidió "volver un paso para atrás" porque no tenía sentido lo que se mostraba. Esta sección queda como registro de lo probado y de cómo se enciende de nuevo.

**Qué cambió (decisión de Guille del 23/10/2026):** en *Semiconductores* y *Hardware y servicios TI* el PEG vuelve **solo para las empresas donde es creíble**, con **25 %**; las otras cuatro métricas se achican a 0,75 de su peso (P/S 30 %, P/FCF, EV/EBITDA y PER 15 % cada una). Para las demás empresas de estas dos industrias queda la v1.2.43 sin cambios (P/S 40 %, sin PEG). El resto de los sectores no cambia.

**Cuándo el PEG es creíble (las 5 condiciones juntas, en `PEG_CONDICIONAL` de `config/sectors.py`):** (1) PEG de hoy de 0,1 o más; (2) mediana propia entre 0,3 y 3; (3) la mediana es al menos 2 veces el PEG de hoy; (4) ambos datos vienen de Stock Analysis; (5) la mediana tiene al menos 3 años de historia (si la fila no informa los años, esta condición no se aplica, igual que en el motor). La idea: el PEG sirve cuando su historia es normal y hoy está muy por debajo; no sirve cuando la historia es un disparate de ciclo (WDC: mediana 170; INTC: 6,4) o el PEG de hoy es un piso de ciclo (MU: 0,07).

**A quién le aplica hoy:** NVDA, AVGO, AMAT, ADI, LRCX y DELL (5 de 5 métricas). Las otras 19 de Semis y Hardware siguen con 4. Las otras 141 empresas quedan **idénticas** (se comprobó campo por campo).

| Empresa | Puntaje v1.2.43 → v1.2.44 | Categoría hoy | Fair Value v1.2.43 → v1.2.44 | GuruFocus |
|---|---|---|---|---|
| NVDA | 77,0 → 80,4 | Podría estar infravalorada | 314,64 → 372,35 (+48 % → +75 %) | Muy infravalorada |
| AVGO | 27,5 → 45,0 | Razonablemente valuada | 194,15 → 194,15 (-40 %) | Muy infravalorada |
| AMAT | 21,9 → 40,1 | Tendencia a sobrevalorada | 202,56 → 368,12 (-47 % → -3 %) | Muy sobrevalorada |
| ADI | 33,9 → 47,3 | Razonablemente valuada | 326,40 → 441,02 (-16 % → +14 %) | Sobrevalorada |
| LRCX | 24,8 → 42,4 | Razonablemente valuada | 138,73 → 248,02 (-40 % → +7 %) | Sobrevalorada |
| DELL | 11,6 → 30,8 | Tendencia a sobrevalorada | 186,92 → 414,77 (-59 % → -8 %) | Muy sobrevalorada |

**Resultado medido contra GuruFocus (163 empresas, lista del 23/10/2026):**

| | v1.2.42 (PEG 40 %) | v1.2.43 (P/S 40 %) | v1.2.44 (PEG creíble) |
|---|---|---|---|
| Correlación de orden | 0,683 | 0,800 | 0,796 |
| Categoría exacta | 39,3 % | 46,0 % | 44,2 % |
| A una categoría o menos | 84 % | 89 % | 89 % |
| Categorías opuestas | 18 | 14 | 13 |
| Contradicciones categoría / Fair Value | 9 | 4 | 5 |
| Correlación del Fair Value | 0,636 | 0,754 | 0,722 |
| Semis y Hardware (25 empresas) | 0,253 | 0,756 | 0,744 |

**Costos que hay que tener presentes:**
- **Nos aleja de GuruFocus en 4 de las 6:** AMAT, ADI, LRCX y DELL las ve caras y con la regla nuestro puntaje las ve más baratas. Nos acerca en AVGO y NVDA. El saldo neto es casi cero (0,800 → 0,796), con una categoría opuesta menos.
- **El Fair Value de las 5 empresas que lo recalculan sube mucho** (tabla de arriba) porque usa los mismos pesos. El de AVGO no cambia: el precio implícito por PEG (324 × 1,45 / 0,36 ≈ 1.300) supera 3 veces el precio y se descarta, así que AVGO queda "razonablemente valuada" en el puntaje con un Fair Value 40 % por debajo del precio: es la contradicción nueva (4 → 5).
- **AVGO sigue con todos los múltiplos por encima de su propia historia** salvo el PEG (P/S 17,3 contra 9,7; P/FCF 40,9 contra 19,6; EV/EBITDA 31,5 contra 18,2). Es un límite de comparar contra la historia propia: el crecimiento esperado de AVGO lo mide el PEG, no los otros cuatro. Una segunda mirada con flujos descontados es el complemento natural.
- **La regla se diseñó después de ver AVGO** (riesgo de sobreajuste) y el piso de 0,1 contradice el criterio anterior de "nunca descartar un PEG por bajo" (MU). Además la métrica pesa distinto según la empresa (4 o 5 métricas), lo que es más difícil de explicar.

**VALIDAR EL 1/12/2026 (compromiso con Guille):** la regla queda **fija hasta entonces**: no se tocan los umbrales antes de validar. Con la lista nueva de GuruFocus (fuera de muestra) y los retornos reales desde el 22/10 se compara, con el historial, v1.2.42 (PEG 40 %) contra v1.2.43 (P/S 40 %) contra v1.2.44 (PEG creíble): (1) ¿las 6 empresas con PEG creíble rindieron mejor que las otras de Semis y Hardware?; (2) ¿mejoró o empeoró la concordancia con GuruFocus fuera de muestra?; (3) ¿las contradicciones con el Fair Value crecieron? Los tres métodos se pueden recomputar porque el caché trae los campos `peg_*` y `ps_*`.

**Para volver atrás:** en `config/sectors.py` poner `PEG_CONDICIONAL["sectores"] = ()` y volver a puntuar (`python actualizar_ticker.py` re-puntúa todo el caché sin descargar). Eso devuelve la v1.2.43.

**Lo que cambió en el código:** `config/sectors.py` (`PEG_CONDICIONAL`, `peg_creible`, `metricas_de`), `scoring/engine.py` y `data/fetcher.py` (usan `metricas_de` en lugar de los pesos fijos del sector, tanto en el puntaje como en el Fair Value) y `app.py` (el detalle de la empresa muestra las columnas que corresponden a cada una).

### P/S en lugar del PEG en Semiconductores y Hardware (v1.2.43)

**Qué cambió (decisión de Guille del 23/10/2026, "prueba 2"):** en *Semiconductores* y *Hardware y servicios TI* el **PEG (40 %) sale y entra el P/S (precio / ventas) con el mismo 40 %**. Los otros tres métodos (P/FCF, EV/EBITDA y PER, 20 % cada uno) quedan igual. *Software y nube* y *Comunicación* **conservan el PEG**. En el resto de los sectores no cambia nada.

**Por qué:** al comparar con la lista de GuruFocus del 23/10/2026 (163 empresas) el mayor desacuerdo estaba en estas dos industrias (correlación de orden local 0,25). El PEG se distorsiona en las cíclicas: el crecimiento sale de un piso del ciclo y el cociente se vuelve inestable (WDC: PEG 0,25 contra mediana propia 170; MU: 0,07 contra 1,63; INTC: 0,78 contra 6,42). El P/S no se rompe con ganancias bajas, cíclicas o negativas y Stock Analysis lo trae para las 166 empresas, en la misma página que ya se baja.

**Resultado medido (simulación aparte, todo en `Ronda2_P-S_concordancia_GuruFocus_23-10-2026.xlsx`):** correlación de orden con GuruFocus 0,683 a 0,800; categorías opuestas 18 a 14; contradicciones entre categoría y Fair Value 9 a 4; en Semis y Hardware 0,25 a 0,76. La mejora supera al azar (remuestreo 100 %, permutación p = 0,02) y no depende de los 4 valores más extremos de GuruFocus. **Límites:** (1) el GF Value usa P/S, PER, P/FCF y P/B históricos, así que el parecido es en parte por construcción: **que nos parezcamos más a GuruFocus no prueba que tengamos razón** y el PEG podría estar captando algo que a ellos se les escapa (ej.: AVGO, que GuruFocus ve significativamente infravalorada, pasa de "razonablemente valuada" a "significativamente sobrevalorada"); (2) el P/S no mira márgenes ni deuda; (3) con 25 empresas el efecto local es orientativo. La validación contra la realidad llega con el historial del 1/12.

**Qué cambia en pantalla:** las 25 empresas de Semis y Hardware cambian de puntaje (ver lista abajo) y su **Fair Value** (usa los mismos pesos): ej. NVDA +100 % a +48 % sobre el precio, AMAT +23 % a -47 %, DELL +31 % a -59 %. El detalle de cada una muestra P/S en lugar de PEG y el método P/S en "Fair Value por método". Las otras 141 empresas quedan **idénticas** (se comprobó campo por campo).

**Lo que cambió en el código:** `config/sectors.py` (pesos), `data/stockanalysis.py` (lee la fila "PS Ratio"), `data/fetcher.py` (campos `ps_actual` / `ps_mediana` y método P/S del Fair Value: precio × mediana / actual, igual que EV/EBITDA) y `app.py` (nombre "P/S"). El motor no cambió: es genérico por métrica. P/S sin rango de descarte propio: solo se exige valor actual positivo y al menos 3 años de historia (la regla de Stock Analysis); sin eso queda el respaldo de la mediana del sector.

**Datos del caché:** el P/S de las 166 empresas se bajó el 23/10/2026 a las 18:17 con `probar_ps.bat` y se cargó con `incorporar_ps.py` (sin volver a bajar el resto: el caché conserva su fecha del 22/10). 165 empresas lo tienen; GEV queda sin P/S (2 años de historia), y no le afecta porque su sector (Industrial) no lo usa. Con el próximo `generar_cache.bat` el P/S se baja junto con las demás métricas.

**Historial:** la copia `data/historial/cache_2026-10-22.json` se reemplazó por el caché nuevo (mismos datos del 22/10, más el P/S del 23/10). Trae los dos juegos de datos, PEG y P/S, así que el 1/12 se puede puntuar con cualquiera de los dos métodos y comparar cuál acierta más; la copia anterior (v1.2.42, con PEG) queda en el historial de cambios de GitHub.

**Para volver atrás:** en `config/sectors.py` poner de nuevo `"peg": 0.40` en lugar de `"ps": 0.40` en las dos industrias y volver a puntuar (`python actualizar_ticker.py` re-puntúa todo el caché sin descargar).

**Pendiente (decisión de Guille):** sumar P/S con 0,15 en el resto de los sectores (sin bancos ni REITs) = "prueba 5": correlación 0,822, pero toca 13 sectores y se parece más a GuruFocus por construcción. Ya es solo cambiar pesos. Tampoco se ajustan los pesos del P/S sector por sector (la validación cruzada no mejora el 0,15 parejo).

### Tabla en el celular, descarga en Excel y traducción opcional de titulares (v1.2.42)

- **Celular: cada empresa es una tarjeta.** Con pantallas de hasta 900 px de ancho, la tabla ya no se muestra en 7 columnas apretadas: cada fila pasa a una tarjeta con el logo y el nombre arriba, el ticker a la derecha, la Valoración y el Puntaje, y debajo (con su etiqueta) Market Cap, Precio y Dividend Yield. En el celular desaparecen los títulos de columna y aparece un selector **"Ordenar por"** con 14 opciones (Valoración, Puntaje, Empresa, Ticker, Market Cap, Precio y Dividend Yield, en los dos sentidos). Elegir una opción ordena igual que tocar el título en la compu (comparten el mismo orden guardado). En la compu no cambia nada. El CSS está al final de `ui/tabla_visual.py` y el selector en `app.py` (`ORDENES_MOVIL`). Se revisó en capturas de 390 px de ancho; falta que Guille lo mire en su teléfono.
- **Botón "Descargar la tabla en Excel"** (al lado del conteo de empresas, solo en la vista visual). Baja un `.xlsx` con **las empresas que se ven en ese momento**, con los filtros y el orden elegidos. Hoja "Empresas" con 15 columnas (Empresa, Ticker, País, Sector, Industria, Market Cap, Precio, Fair Value, Fair Value vs precio, Valoración, Puntaje, Métricas usadas, Métricas totales, Dividend Yield y su mediana histórica); los números van como números (se pueden ordenar y sumar), con encabezado fijo y filtros de Excel. Hoja "Aviso" con la fecha de los datos, la versión y el aviso legal. El código está en `ui/exportar.py` y necesita `openpyxl` (agregado a `requirements.txt`). Si la generación falla, el botón no se muestra y la página sigue normal. Ojo: los datos vienen de fuentes de terceros (Yahoo Finance, Stock Analysis) con términos de uso propios; conviene revisarlos antes de promover la descarga como producto.
- **Traducción opcional de titulares de CNBC.** Con `NOTICIAS_IDIOMA = "en"` y `NOTICIAS_TRADUCIR = True` (`config/ajustes.py`), los titulares de CNBC se muestran en español usando el servicio gratuito MyMemory (`ui/traducir.py`); el titular original queda en el texto que aparece al pasar el mouse. Es traducción automática (puede tener errores) y, si el servicio falla o tarda más de 4 segundos, el titular queda en inglés. Sin mail se pueden traducir ~5.000 caracteres por día; con `NOTICIAS_TRADUCIR_MAIL` (o el mail de Comentarios) sube a ~50.000. Viene **apagado**: por defecto las noticias son de Ámbito, que ya está en español.
- **Qué no se pudo probar (igual que en la v1.2.41):** el entorno de desarrollo no tiene salida a internet, así que ni los feeds de Ámbito/CNBC ni MyMemory se probaron en vivo (sí se probó con feeds y respuestas simuladas). Hay que mirar en la PC de Guille si aparecen los titulares.
- **Comentarios (formulario):** Guille mandó un comentario y, después de habilitar el mail, la pestaña quedó en blanco. No se cambió código: la causa no está confirmada (puede ser la página de agradecimiento del servicio FormSubmit o que Streamlit Cloud bloquea la ventana nueva). Alternativa sólida: un Google Form propio y pasar solo su link en `ENLACES_MARCA["comentarios"]` (ya está soportado).
- **Contraste:** las etiquetas de Market Cap / Precio / Dividend Yield en la tarjeta del celular usan el mismo gris oscuro (`#4b5563`) que el resto del texto secundario.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

### Tabla más compacta con columna Ticker, orden de Valoración por categoría, noticias en español y aviso al final (v1.2.41)

- **Noticias Calientes y Screener vienen cerrados** al abrir la página (`NOTICIAS_ABIERTO = False` en `config/ajustes.py`; el Screener se abre con un toque y, cerrado, sus filtros siguen valiendo).
- **La escala de valoración y "Cómo leer la tabla" van adentro del Screener**, debajo de los filtros: primero la escala de colores y debajo la leyenda. Se sacó el subtítulo "según el puntaje final: 100 = muy barata, 0 = muy cara" (el rango de puntaje de cada tramo sigue en el texto que aparece al pasar el mouse). La leyenda ya no va al pie de la tabla.
- **Columna Ticker aparte, sin paréntesis** (la tabla pasa a 7 columnas: Empresa, Ticker, Market Cap, Precio, Valoración, Puntaje, Dividend Yield). El ticker también abre la página de la empresa y se puede ordenar (alfabético; primer toque de A a Z). Los anchos están en `ANCHOS_VISUAL` (`ui/tabla_visual.py`).
- **Tabla más compacta: entran casi el doble de empresas en la misma pantalla.** Medido en pantalla: las filas pasaron de 88 a 127 px de alto a 61 a 67 px. Se achicaron el relleno de las filas (14 → 8 px), el logo (38 → 32 px), el nombre (16 → 14 px), el sector (12,5 → 11,5 px), Market Cap, Precio y Fair Value (15,5 → 14 px), la categoría (15,5 → 14 px), la caja del puntaje y el encabezado. **Market Cap y Precio van con el mismo estilo que el resto**: ya no se oscurece el encabezado de la columna por la que se ordena (se reconoce por la flecha ▲ / ▼); **solo Valoración queda resaltada** (encabezado más oscuro y fondo celeste en las filas).
- **"Dividend Yield" sin abreviar** en el título de la tabla, en el filtro, en la leyenda y en la página de la empresa. En la tabla el rendimiento va **más chico (15 px, antes 22)** y el dibujito de los años fiscales a su lado (112 × 30 px, antes 156 × 46) con "Mediana histórica: X%" debajo. La página de cada empresa conserva el tamaño grande.
- **Razonablemente Valuada en amarillo** (`#CA8A04`, antes un marrón `#854D0E`). Los demás colores de letra no cambian.
- **"Significativamente Infravalorada ¿está al mismo tamaño?":** se midió en pantalla. Los cinco recuadros de la escala eran idénticos (266 × 51 px) y las etiquetas de la tabla medían todas 15,5 px, pero **el texto de la tabla (15,5 px) era más grande que el de la escala (13,5 px)**, y por eso parecía de otro tamaño. Ahora la etiqueta de la tabla y la de la escala miden lo mismo (14 px). Si Guille se refería a otra cosa, hay que decirlo.
- **Valoración ordena por categoría, sin mezclarse.** Antes se ordenaba por la distancia al Fair Value, y como la categoría sale del puntaje (y no del Fair Value), las categorías se intercalaban (hoy hay 9 empresas donde puntaje y Fair Value se contradicen). Ahora el primer orden (flecha ▼) es: Significativamente Infravalorada → Moderadamente Infravalorada → Razonablemente Valuada → Moderadamente Sobrevalorada → Significativamente Sobrevalorada; **adentro de cada categoría**, de mayor a menor distancia entre el Fair Value y el precio; "Datos insuficientes" siempre al final. Con la flecha ▲ se invierte todo. Se probó con el caché real: cada categoría queda en un solo bloque (5 bloques) en los dos sentidos. Ordenar por Puntaje no cambió (y también deja las categorías en bloque).
- **Aviso legal y "Datos al …" al final de la página**, en el pie (aviso, después "Datos al 22/10/2026 · Powered by Claude AI · v1.2.41"). Se sacó la barra fija de abajo de la pantalla y el renglón "Datos al" que estaba debajo de la franja negra. El texto del aviso sigue en `AVISO_LEGAL` (`config/ajustes.py`). También aparece en la página de cada empresa.
- **Titulares en español.** La fuente por defecto pasa a **Ámbito** (`NOTICIAS_IDIOMA = "es"`): feeds de Finanzas y Economía, y la Portada para saber qué notas están destacadas. CNBC (inglés) queda como alternativa: `NOTICIAS_IDIOMA = "en"`. Las fuentes y sus feeds están en `NOTICIAS_FUENTES` (reemplaza a `NOTICIAS_FUENTE` y `NOTICIAS_FEEDS`). El texto del recuadro cambia según el idioma (solo con CNBC dice "titulares en inglés"). Ajustes para español: "Meta de inflación" o "Vale la pena" no cuentan como las empresas Meta y Vale (solo si están en medio del titular), "Coca Cola" sin guion, "Visa y Mastercard" marca las dos, "Shell" solo.
- **Qué no se pudo probar:** desde el entorno de desarrollo no hay salida a internet, así que **los feeds de Ámbito no se probaron en vivo** (se probó el armado, el orden, las menciones y las fechas con feeds simulados). Las direcciones salen de un listado de terceros (feeder.co): `https://www.ambito.com/rss/pages/finanzas.xml`, `.../pages/economia.xml` y `.../home.xml`. Limitaciones conocidas: Ámbito tiene mucha economía y mercados argentinos y **poca tecnología y bolsa de Estados Unidos**, así que habrá menos titulares que nombren empresas del screener que con CNBC; y no se confirmó si alguna nota de Ámbito es solo para suscriptores (el filtro de notas de pago solo reconoce las de CNBC Pro). Si la fuente no responde, aparece el renglón chico de siempre.
- **En el celular la tabla se amontonaba** (7 columnas en pantallas de ~400 px): se resolvió en la v1.2.42 con tarjetas por empresa.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

### Noticias Calientes (ahora con CNBC), recuadros Screener / Noticias, formulario de Comentarios (v1.2.40)

- **Fair Value: queda como está** (decisión de Guille del 23/10, "que quede así por ahora, le veremos más adelante"). Equivale a la opción A. Ver el análisis del 23/10 en la sección v1.2.39 de más abajo.
- **Fuente de noticias: Bloomberg se descartó porque sus notas son de pago.** Ahora salen de CNBC, donde casi todo se lee gratis: Mercados (Market Insider), Tecnología, Economía y, para saber qué está en portada, Top News. Los feeds están en `NOTICIAS_FEEDS` (`config/ajustes.py`) y el nombre que se muestra en `NOTICIAS_FUENTE`. La regla de orden no cambió (empresas del screener, portada, recencia; 5 titulares; solo título, fuente y link). Las notas marcadas "CNBC Pro" (de pago) se sacan de la lista: se detectan por "CNBC Pro" en el título o `/pro/` en el link; **ese patrón no se pudo verificar contra datos reales**.
- **Qué falta confirmar:** (1) los links de los feeds salen de una página de terceros (feeder.co, actualizada el 17/10/2026, feeds probados el 3/10/2026: 30 notas cada uno); desde el entorno de desarrollo no hay internet, así que **no se probó la conexión real con CNBC**. Si en la PC aparece "CNBC no respondió", es lo primero para revisar. (2) No se pudieron leer las condiciones de uso de los RSS de CNBC (https://www.cnbc.com/rss-feeds/): conviene leerlas, porque la app solo muestra título, fuente y link pero el sitio tiene fines comerciales (apertura de cuentas). Se puede apagar todo con `NOTICIAS_ACTIVAS = False`.
- **Recuadros:** "Noticias Calientes" y "Screener" son dos recuadros desplegables con el mismo estilo (fondo celeste muy suave `#f1f6fc`, borde fino `#d3e2f2`, esquinas redondeadas). **Screener** tiene adentro todos los filtros (Sector / Industria, Valoración, País, Market Cap mínimo, Div. Yield mínimo, Métricas mínimas, vista de revisión y Actualizar datos); cerrado, los filtros siguen valiendo (solo se esconden). La tabla va debajo. Estilo en `ui/cajas.py` (Screener) y `ui/noticias.py` (Noticias). El orden es Noticias Calientes arriba y Screener debajo; el rediseño de los filtros queda para la próxima versión.
- **Comentarios:** ahora despliega un cuadro para escribir (mensaje obligatorio, nombre y mail opcionales, hasta 2.000 caracteres). **El mensaje llega por mail a `COMENTARIOS_MAIL` (`finanzas.medicos@gmail.com`)** a través del servicio gratuito FormSubmit (formsubmit.co), sin servidor ni claves propias. Detalles a tener en cuenta: (1) **la primera vez que alguien envíe un mensaje, FormSubmit manda un mail de activación a esa casilla y hay que confirmarlo**; los mensajes enviados antes de confirmar se guardan y llegan al activar. (2) Al enviar se abre una pestaña de FormSubmit que confirma el envío. (3) El mensaje pasa por los servidores de FormSubmit (el cuadro lo avisa); FormSubmit no ofrece garantía de disponibilidad ni panel, y guarda los mensajes 30 días. (4) Se desactivó el captcha de FormSubmit para que sea más simple; protege solo un campo oculto contra robots (`_honey`). Si llegara spam, se puede reactivar el captcha cambiando `_captcha` a `true` en `ui/marca.py`. (5) **No se pudo probar un envío real desde el entorno de desarrollo**: se comprobó que el formulario se dibuja bien y que arma el envío correcto (campos y destino), pero la entrega del mail se verifica enviando un mensaje de prueba. Si se arma un formulario propio (por ejemplo Google Forms), se pone su link en `ENLACES_MARCA["comentarios"]` y se usa ese en lugar del cuadro.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

### Noticias de Bloomberg, iconos de colores, WhatsApp visible y cuentas solo con logos (v1.2.39)

- **(Reemplazado en la v1.2.40: Bloomberg es de pago y la fuente pasó a CNBC.) Noticias de mercado (arriba de los filtros):** 5 titulares de Bloomberg (secciones Mercados, Tecnología y Economía) de las últimas 24 horas. **Regla de orden** (aprobada el 23/10): primero los que nombran empresas del screener (se marcan con una etiqueta verde con el ticker), después los que están en la portada de Bloomberg, y a igualdad, el más reciente. Cada renglón muestra solo **título, fuente y link** (no se copia el texto de la nota). Si hay menos de 5 notas en 24 h se amplía a 48 y a 72 h. Los titulares están en inglés (así los publica Bloomberg).
- **Cómo se baja:** 4 feeds RSS públicos (`NOTICIAS_FEEDS` en `config/ajustes.py`, hoy `NOTICIAS_FUENTES`: las tres secciones y la portada, que solo se usa para saber cuáles notas están ahí), todos a la vez y en segundo plano mientras se cargan los datos; se guardan 15 minutos (los visitantes comparten la descarga). Si Bloomberg no responde, la app sigue normal y aparece un renglón chico avisándolo. Código en `ui/noticias.py`; `NOTICIAS_ACTIVAS = False` lo apaga y `NOTICIAS_ABIERTO = False` lo deja plegado.
- **Qué se probó y qué no:** el armado, el orden, las menciones, el vencimiento de 15 minutos y las fallas se probaron con feeds simulados (56 chequeos). **No se pudo probar la conexión real con Bloomberg desde el entorno de desarrollo** (sin acceso a internet): los links de los feeds están tomados de una página de terceros (feeder.co). Si en la PC no aparecen titulares, es lo primero para revisar.
- **Cómo se detectan las empresas:** por nombre usado en los titulares (por ejemplo "Alphabet" o "Google" para GOOGL; tabla `ALIAS` en `ui/noticias.py`, con las 166 empresas) y por ticker en mayúsculas cuando tiene 3 letras o más. Los nombres que también son palabras comunes se buscan más largos (`Visa Inc`, `Target Corp`, `Shell Plc`) para no confundir "visa" de inmigración con Visa. Limitación: un titular que hable de una empresa sin nombrarla ("el mayor fabricante de chips") no cuenta como mención.
- **Iconos de colores:** YouTube, Instagram, Gmail y WhatsApp como insignias redondas (como la de Intramed), con el dibujo oficial de cada marca (paquete Simple Icons, licencia CC0). **WhatsApp ya se ve**, sin acción hasta que se cargue el link en `ENLACES_MARCA["whatsapp"]` (al pasar el mouse dice "WhatsApp: próximamente").
- **Abrite una cuenta con nosotros:** el desplegable muestra **solo los logos de Balanz e Inviu** (cada uno es un link a la apertura de cuenta). Se sacaron los renglones de abajo; los datos quedan anotados como comentario en `config/ajustes.py` por si se quieren volver a mostrar.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

#### Análisis del 23/10 (solo lectura, sin implementar): ¿se arregla el Fair Value usando solo el mejor método, o descartando el que "está raro"?

Pregunta de Guille: si el P/E de AMZN está inflado por una ganancia contable puntual, ¿no habría que descartarlo?, ¿y qué pasa si el Fair Value usa solo el mejor método? Se simuló sobre las 166 empresas del caché del 22/10. Se cuenta como "contradicción" una empresa cuya categoría va al revés del Fair Value en más de 15 % (barata con Fair Value por debajo del precio, o cara con Fair Value por encima), o que figura como "razonablemente valuada" con el Fair Value a más de 30 % del precio.

| Variante | Contradicciones | Correlación puntaje / FV (Spearman) | Empresas cuyo FV cambia más de 10 % |
|---|---|---|---|
| Hoy (promedio ponderado, corte 1/3x a 3x) | 9 | 0,913 | — |
| S1: solo el método de mayor peso | **17** | 0,800 | 78 |
| O1: tirar los métodos que se alejan más de 50 % de la mediana de todos | 7 | 0,865 | 47 |
| O2: corte actual + tirar los que se alejan más de 50 % de la mediana | 11 | 0,835 | 40 |

- **S1 (solo el mejor método) empeora:** arregla 3 casos (AMZN, DIS, INTC) y rompe 11 (GS, BX, BABA, AMD, AMAT, MRVL, KLAC, CSCO, MSI, MDLZ, VST). En semiconductores el método de mayor peso es el PEG (40 %), justo el más inestable: ADI pasa de +34 % a +102 %, LRCX de +35 % a +149 % y DELL de +31 % a +113 %.
- **O1 mejora poco y a un costo grande:** arregla 4 casos (AMZN, DIS, INTC, ADI), rompe 2 (AMAT, KLAC) y mueve más de 10 % el Fair Value de 47 empresas (28 %) para ganar 2 contradicciones. Baja la coherencia general (0,913 a 0,865).
- **AMZN:** hoy el Fair Value da +65 % (P/E 557 USD implícitos, EV/EBITDA 291, P/FCF descartado por ser 0,08x). Con S1 u O1 daría +16 %, coherente con "razonablemente valuada". Pero el P/E de AMZN no se descarta hoy porque 557 USD es solo 1,9 veces el precio (el corte es 3x).
- **Lo que ninguna regla automática resuelve:** detectar una ganancia "volada" por un hecho contable puntual (como la revalorización de la participación en Anthropic) requiere mirar la ganancia normalizada o las partidas extraordinarias de cada balance; el caché no tiene ese dato (ni el P/E forward). Descartar "lo que se aleja de los demás" detecta desacuerdo entre métodos, no cuál de ellos es el correcto: a veces el que se aleja es el bueno (GEV).
- **Nota técnica:** de 592 precios implícitos, 10 no se reproducen exactos con la fórmula simple (GEV P/E y P/FCF; PEG de NTES, TSM, ASML y SAP; P/FCF de INTC); la comparación igual vale porque la fila "Hoy" usa el Fair Value guardado.
- **Estado:** nada de esto se implementó. Queda abierta la decisión de Guille entre las opciones A, C y D (ver el análisis anterior).

### Franja con Quiénes somos / Abrite una cuenta / Comentarios, título con tipografía nueva y mayúsculas (v1.2.38)

- **Franja negra (derecha):** de izquierda a derecha, los iconos (YouTube, Instagram, mail, WhatsApp de la comunidad e **Intramed con su logo**), **Quiénes somos** (se muestra siempre; sin link queda como texto hasta que se cargue), **Abrite una cuenta con nosotros ▾** (con un borde verde, siempre visible) y **Comentarios**, y el toro chico. Se sacó el botón "Menú". En el celular el título y el toro quedan arriba y los textos pasan a un segundo renglón (el texto se acorta a "Abrite una cuenta"; los iconos se ocultan).
- **Abrite una cuenta con nosotros:** al tocarlo se despliega con los logos de **Balanz** (bordes redondeados) e **Inviu**; cada logo es un link a la apertura de cuenta (Balanz: `…/abrir-cuenta-2.aspx?reference=gdipalma@ap.balanz.com`; Inviu: `https://inviu.page.link/4Yo7`). Debajo de cada logo va un renglón chico: la identificación del agente de Balanz (Ap, matrícula y mail) y el alias de Inviu (solo texto, no es un link). Los logos son `assets/marca/balanz.png` e `inviu.png`; el de Intramed, `assets/marca/intramed.png`. Se cargan en `CUENTAS_MARCA` y `ENLACES_MARCA` de `config/ajustes.py`.
- **Comentarios:** por ahora abre un mail a `finanzas.medicos@gmail.com` con el asunto "Comentarios sobre TodoCedears" ya escrito. Si se arma un formulario (por ejemplo, Google Forms), se pone su link en `ENLACES_MARCA["comentarios"]`.
- **WhatsApp:** se sacó el número personal. El icono vuelve a aparecer cuando se cargue en `ENLACES_MARCA["whatsapp"]` el link de invitación a la comunidad (`https://chat.whatsapp.com/...`).
- **Título:** nueva tipografía (Poppins Bold, de aspecto parecido a la de Investing: redondeada y gruesa), con las letras superpuestas y un fino corte negro entre una y otra; la T y la C en verde vivo `#00E85C`. PNG con fondo transparente en `assets/marca/titulo-todocedears.png`.
- **Mayúsculas en la valoración:** cada palabra con su inicial en mayúscula ("Significativamente Sobrevalorada", "Razonablemente Valuada") en la tabla, la página de cada empresa, la escala de colores y las pastillas del filtro.
- **Imágenes más livianas:** los logos y el título se redujeron al tamaño que se usa en pantalla.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

#### Análisis del 23/10 (solo lectura, sin implementar): qué tira del promedio en las empresas que cambiarían con la opción B

- **Qué son los números:** 22 de 166 empresas tienen al menos un método descartado por el Fair Value (precio implícito fuera de 1/3x a 3x). Por método, el Fair Value descarta: PEG 7 de 42 empresas que lo usan, Div. Yield 6 de 113, P/E 4 de 143, P/FCF 4 de 129, EV/EBITDA 3 de 141, P/B 1 de 41. Además acepta, sin descartar, precios implícitos de 2x o más (o de 0,5x o menos) en 21 casos de P/FCF, 13 de P/E, 9 de PEG y 9 de EV/EBITDA: el corte es grueso.
- **Tres familias de causas** (ver el detalle en la respuesta del 23/10): (1) PEG en semiconductores (peso 40 %): 9 de 15 tienen un PEG de 0,07 a 0,97 que llena el puntaje de la métrica (95 a 100) porque depende de proyecciones de crecimiento; INTC, TXN, WDC y AVGO cambiarían de categoría solo por descartarlo; (2) múltiplos actuales distorsionados por un hecho puntual (AMZN: P/E de 20,1 con ganancias que incluyen una revalorización contable de Anthropic y P/FCF de 838,7 por la inversión en capacidad; MRK: P/E de 117 por un resultado contable deprimido); (3) medianas de 5 años que reflejan otra época (CRWD, P/E mediano 925; WDC, PEG mediano 170; DIS y AMZN, P/E mediano de 55 y 45).
- **Conclusión:** la opción B alinea el puntaje con el Fair Value, pero no corrige la causa (datos puntuales o referencias distorsionadas). En AMZN la haría pasar de "razonablemente valuada" a "significativamente infravalorada" apoyándose en un P/E que está inflado por una ganancia contable no operativa. Pendiente de decisión de Guille.

### Título nuevo, links cargados, menú con cuentas y tabla de 6 columnas (v1.2.37)

- **Título:** `assets/marca/titulo-todocedears.png` es el nuevo título (PNG con fondo transparente, letras superpuestas con un fino corte negro entre una y otra, la T y la C en verde vivo `#00E85C` sobre blanco). Se dibujó a partir de la imagen de Guille con la tipografía Inter Black; si se reemplaza el archivo por otro, la franja lo usa sin tocar código. La línea de abajo de la franja pasó de celeste a ese mismo verde.
- **Links (en `config/ajustes.py`, `ENLACES_MARCA`):** YouTube, Instagram, mail y WhatsApp salen como iconos arriba a la derecha (en el celular se ven solo el menú y el toro). **Intramed** va dentro del menú. **"Quiénes somos" sigue vacío** (no hay link: no se muestra).
- **Menú "Abrite una cuenta con nosotros" (`CUENTAS_MARCA`):** una fila por agente con logo, nombre y un renglón chico: **Balanz** ("Ap: Guillermo Di Palma · Mat. 2372 · gdipalma@ap.balanz.com") e **Inviu** ("Alias: G.DIPALMA.INVIU"). Logos: si existe `assets/marca/balanz.png` / `assets/marca/inviu.png` se usan esos archivos. Si no están, Balanz usa el icono del sitio que sirve Google (lo carga el navegador de quien mira; si no carga queda un cuadradito blanco) e Inviu muestra una inicial: **no se inventó ningún dominio** para Inviu.
- **Tabla de 6 columnas:** Empresa | Market Cap | Precio | **Valoración** | Puntaje | Div. Yield. La columna Valoración junta lo que antes eran dos: **arriba la leyenda** en letras de color y negrita (sin "Podría estar") y **abajo el Fair Value con la distancia al precio entre paréntesis** (`$693 (+157%)`). El título "Valoración" ordena por esa distancia al Fair Value (el orden de arranque); "Puntaje" ordena por puntaje. **Market Cap sin negrita.**
- **"Podría estar":** se sacó de las filas de la tabla. Se mantiene en la escala de colores de arriba, en la página de cada empresa y en la nota de cómo leer la tabla ("podría estar…"), que son los lugares donde queda claro que es una estimación y no una recomendación. Si se quiere volver al aviso chico sobre cada fila: `AVISO_PODRIA_EN_TABLA = True` en `config/ajustes.py`.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

(Reemplazado en la v1.2.37: la tabla tiene 6 columnas y la Valoración incluye el Fair Value.)
### Franja negra, tabla de 7 columnas, página de empresa y pie (v1.2.36)

- **Franja negra de punta a punta** arriba de todo (como Investing): **TodoCedears** en letras blancas y grandes a la izquierda, el toro de Finanzas para Médicos chiquito a la derecha, y el resto de la pantalla en blanco. Si guardás tu imagen del título como `assets/marca/titulo-todocedears.png`, se usa esa imagen en lugar del nombre escrito. A la derecha, **solo si cargaste los links** en `ENLACES_MARCA` (`config/ajustes.py`): iconos de YouTube, Instagram, mail y WhatsApp, y un **menú desplegable** con "Quiénes somos" y "Abrite una cuenta con nosotros". Lo que queda vacío (`""`) no se muestra: no hay links inventados. En WhatsApp alcanza con el número con código de país; en mail, con la dirección. Se ocultó la barra de Streamlit (Deploy y menú de los tres puntos). Sin subtítulo ni descripción debajo. La fecha de los datos va chica, a la derecha debajo de la franja ("Datos al 22/10/2026"), y al final de la página, "Powered by Claude AI · v1.2.36".
- **Tabla de 7 columnas (hoy 6, ver v1.2.37):** Empresa | Market Cap | Precio | Fair Value | Valoración | Puntaje | Div. Yield.
  - *Empresa:* **nombre y (TICKER) en negrita**; debajo, sector (industria) y bandera, sin negrita.
  - *Fair Value:* el valor y, entre paréntesis, cuánto más (+) o menos (−) que el precio de hoy; sin negrita y **sin barra**.
  - *Valoración:* solo la categoría, **en letras de color y negrita** ("Podría estar" chico arriba), sin bloque de color. La escala de arriba (con bloques de color) queda como leyenda.
  - Todos los títulos ordenan al tocarlos; "Valoración" ordena por puntaje y "Fair Value" por la distancia al precio.
- **Página de empresa:** al tocar el nombre o el logo de una empresa se abre su página (`?empresa=TICKER`): precio, Fair Value, valoración, puntaje y Div. Yield; la barra del Fair Value (al centro, con la franja de ±20 %, que salió de la tabla); el rango de 52 semanas; el desglose de métricas y el Fair Value método por método. Arriba, "← Volver a la tabla" devuelve la tabla **con los mismos filtros y el mismo orden** (viajan en el link como un texto corto `f=`). Si se usa el botón "atrás" del navegador, la tabla vuelve con los filtros por defecto. Se sacó el panel de detalle que estaba al final de la tabla. Todavía no hay descripción del negocio: esa información no está en los datos.
- **Corregido:** en el rango de 52 semanas los signos `$` se leían como fórmula y mostraban "Min: 464.01 — Max:" mal formado.
- **Sin cambios de método:** ninguna fórmula, peso, umbral, Fair Value, puntaje ni categoría cambió.

#### Prueba del 23/10 (solo simulación, no se implementó): Fair Value con los pesos del puntaje y el 15 % de 52 semanas

- **El Fair Value ya se calcula así:** es un promedio ponderado de los precios que da cada método, con **los mismos pesos del puntaje** (`SECTOR_CONFIG`), incluido el PEG (ej. MSFT: PEG 0,40; P/FCF, EV/EBITDA y P/E 0,20 cada uno; 639,35 es exactamente ese promedio). El PEG entra al Fair Value en 35 de las 42 empresas cuyo sector lo usa; en el resto da un precio absurdo o falta el dato.
- **Lo que el Fair Value no tiene** es el 15 % técnico del puntaje, y **descarta** los métodos que dan un precio fuera de 1/3 a 3 veces el actual (el puntaje los sigue contando).
- **Variante V1** (85 % el Fair Value de hoy + 15 % el punto medio del rango de 52 semanas; el caché no guarda el promedio de 52 semanas): las contradicciones categoría vs Fair Value bajan de 9 a 5 y la correlación de orden entre puntaje y distancia al Fair Value sube de 0,913 a 0,928. **Pero es en parte mecánico:** un 15 % del Fair Value pasa a ser un precio cercano al de hoy, así que la distancia mediana al precio se achica de 20,7 % a 17,0 % sin que haya más información sobre el valor de la empresa.
- **Variante V2** (no descartar nada, como hace el puntaje): 4 contradicciones, pero con Fair Values absurdos (WDC 273 veces el precio, MU 10, INTC 3,8). **No sirve:** el descarte es necesario.
- **Conclusión:** alinear el Fair Value hacia el puntaje no aporta información y esconde diferencias; la alternativa lógica sigue siendo alinear el puntaje hacia el Fair Value (que el puntaje descarte lo mismo), medida el 22/10: baja las contradicciones de 9 a 3 pero cambia 11 categorías. Ninguna se implementó.

### Cartel oscuro, medidor de valoración, franja más grande, "Mediana histórica" y IBKR corregida (v1.2.35)

- **(Reemplazado en la v1.2.36 por la franja negra.) Cartel de arriba:** fondo azul noche con **letras blancas** ("Todo" en blanco y "Cedears" en celeste), el logo de Finanzas para Médicos sobre un disco blanco y un **subtítulo nuevo** (`SUBTITULO_APP` en `config/ajustes.py`, se cambia a gusto). Se sacó el subtítulo viejo ("Detector de empresas potencialmente infravaloradas — datos de Stock Analysis y Yahoo Finance") y el **cuadro azul grande del caché**: ahora la fecha de los datos va chica, arriba a la derecha del cartel ("Datos al 22/10/2026", con la versión). Los avisos que sí importan siguen: caché con más de 100 días y Yahoo caído.
- **(Reemplazada en la v1.2.36: ahora son solo letras de color, sin medidor ni píldora; `ESTILO_ETIQUETA` ya no existe.) Etiqueta de valoración:** por defecto es un **medidor** de cinco tramos de color, de la más barata (izquierda) a la más cara (derecha), con el tramo de la empresa encendido y su nombre debajo ("Podría estar" chico y la categoría grande). La escala de arriba tiene el mismo orden y los mismos colores. Con `"pildora"` vuelve la etiqueta de color de la v1.2.34.
- **Barra (desde la v1.2.36 está en la página de cada empresa, no en la tabla):** la franja ahora es de ±20 % (`RANGO_FV_MARGEN`) y la escala llega a 1,8 veces el Fair Value (`ESCALA_BARRA_VECES`): la franja pasó de ocupar el 20 % del largo de la barra al 31 %, y quedan pegadas al borde 15 de las 166 empresas (9 %; el número de abajo, +N %, siempre es el real). La franja, la rayita y el punto son más grandes. Sigue siendo una zona de referencia, no un intervalo de confianza; es solo dibujo.
- **Div. Yield:** la leyenda dice solo **"Mediana histórica: X %"**, sin la cantidad de años (cada empresa tiene una historia distinta). Si el puntaje usó la mediana de su sector (poca historia propia, ej. GEV) dice "Mediana del sector", porque ahí el número no es de la empresa.
- **IBKR (decisión del 22/10):** se descartó a mano su **P/B** (`METRICAS_EXCLUIDAS` en `config/sectors.py`): el de hoy (6,2) y los de años anteriores en la fuente (0,6 a 1,4) parecen calculados con distinta base. Su puntaje pasó de 27,6 a 40,3: de "significativamente sobrevalorada" a **"moderadamente sobrevalorada"**. Se re-puntuó el caché y se verificó fila por fila que **no cambió ninguna otra empresa**. La copia `data/historial/cache_2026-10-22.json` es idéntica al caché.
- **Sin cambios de método:** no se tocó ninguna fórmula, peso, umbral ni Fair Value. La corrección por re-valuación del sector (el 42 %) **sigue en espera hasta la comparación del 1/12**.
- **Pendiente de decisión (no implementado):** hay 9 de 166 empresas (5 %) donde la categoría y el Fair Value no cuentan la misma historia (2 de lados opuestos: GEV e INTC; 7 "razonablemente valuadas" con el Fair Value a más de 30 % del precio: NEM, AMZN, DIS, AVGO, ADI, LRCX, DELL). Causas: el puntaje le da peso al PEG (que el Fair Value no usa) y sigue contando métodos que el Fair Value descarta por dar precios absurdos (fuera de 1/3 a 3 veces el precio). Contado con los datos del 22/10: si el puntaje descartara lo mismo que el Fair Value, las contradicciones bajarían de 9 a 3, pero 11 empresas cambiarían de categoría (algunas con saltos grandes, ej. AVGO de razonable a significativamente sobrevalorada). Es un cambio de método: solo con decisión explícita.

### Barra con el Fair Value al centro, recorrido del yield, nombre TodoCedears y tema de finanzas (v1.2.34)

- **Barra de valoración:** el **Fair Value (rayita azul, con su valor y su distancia abajo) va siempre en el centro**. La **franja celeste** (Fair Value ±15 %, simétrica) también está siempre en el centro. El **punto** es el precio de hoy, con el color de la categoría y su valor arriba: a la izquierda cotiza por debajo del Fair Value, a la derecha por encima. La escala es logarítmica: el punto llega al borde cuando el precio es el **doble** (derecha) o la **mitad** (izquierda) del Fair Value, así que la mitad y el doble quedan a la misma distancia del centro; más allá de eso el punto se queda en el borde. Es solo dibujo: no cambia el Fair Value, el puntaje ni la categoría. Se cambia en `config/ajustes.py`: `RANGO_FV_MARGEN` (0.15) y `ESCALA_BARRA_VECES` (2.0). **La franja es una zona de referencia, no un intervalo de confianza:** con los datos del 22/10, los métodos del Fair Value discrepan entre sí (mediana de las 165 empresas con 2 métodos o más) cerca de ±23 % alrededor del Fair Value promedio, y en 1 de cada 4 empresas más de ±37 %.
- **Etiqueta de valoración:** "Podría estar" va chico arriba (aviso de que es una estimación) y la categoría grande abajo. En los filtros y en el Seguimiento se usa el nombre corto, sin "Podría estar" ("Significativamente infravalorada"); el aviso queda en cada empresa, en la escala y en el aviso legal.
- **Div. Yield con su recorrido:** debajo del número hay una línea con el rendimiento de **cada año fiscal** de los últimos 5 años (un puntito por año), una línea punteada con su **mediana** y, al final, **hoy** (punto con el color según su puntaje: rojo, naranja, amarillo, verde claro, verde). Los datos son anuales, no diarios. Se dibuja cuando hay 3 años o más y la mediana de esos años coincide con la mediana que usó el puntaje; si no, queda la escala corta de la v1.2.33. El caché trae la serie en el campo `dividend_yield_serie` (el generador ya la guardaba desde la v1.2.28). **Los datos del 22/10 se completaron con la corrida de `probar_roe_recompras.bat` del mismo día** (mismos datos de Stock Analysis): 131 empresas tienen serie; el resto no paga dividendo, tiene menos de 3 años o su serie no coincide con la mediana (INTC). **No cambió ningún puntaje ni categoría** (se comparó campo por campo con el caché anterior). Con la actualización de diciembre, el generador la guarda solo.
- **Nombre y logo:** la app se llama **TodoCedears** (`NOMBRE_APP` en `config/ajustes.py`). Desde la v1.2.36 el nombre va en la franja negra de arriba y el logo de **Finanzas para Médicos** va chiquito a la derecha (la comunidad y el canal de YouTube del dueño; `assets/marca/`, código en `ui/marca.py`), que también es el icono de la pestaña del navegador. Los iconos y el menú se completan en `ENLACES_MARCA` (ver v1.2.36).
- **Tipografía y colores:** se mantiene Inter y ahora con **números tabulares** en toda la app (todas las cifras con el mismo ancho: los totales y porcentajes quedan alineados como en una planilla). Para ganar contraste (tomando como modelo la tabla de Investing): encabezado de la tabla y controles en **gris pizarra oscuro** (la gama del logo, `#222d36`), texto secundario más oscuro (del gris `#6b7280` al `#4b5563`), texto principal casi negro azulado y gris azulado muy claro en los controles (`.streamlit/config.toml`). El rojo/naranja/amarillo/verde queda solo para la valoración.
- **Columna Puntaje:** se mantiene por ahora, para detectar errores; la idea es sacarla más adelante.
- **Corrección de la copia del 22/10 (`data/historial/cache_2026-10-22.json`):** en la v1.2.32 había quedado una versión vieja, sin las reglas de GEV y MELI de la v1.2.28 (GEV figuraba como "significativamente infravalorada" con 92 puntos en vez de "moderadamente sobrevalorada" con 39; MELI con 81 en vez de 74). Eso habría ensuciado la primera medición del Seguimiento. Ahora la copia es **idéntica** al caché del 22/10 (incluida la serie del yield). **Hay que reemplazar también esa copia en tu carpeta** (copiar el contenido del ZIP encima, sin borrar `data/historial/`).

#### Prueba del ROE real en los 22 bancos (22/10; solo análisis, no cambia ningún puntaje)

Con los datos de `probar_roe_bancos.bat`. Los criterios se fijaron antes de calcular.
- **T1 — "P/B ajustado por ROE" = PER:** P/B ÷ ROE es, por definición, el PER (si el ROE se calcula sobre el mismo patrimonio y ganancia). En los 22 bancos la diferencia mediana es 6,9 % (14 de 22 con menos de 10 %). Ajustar el P/B por el ROE **no agrega información nueva**: el PER ya pesa 35 % en el puntaje de Bancos y seguros.
- **T2 — ¿el ROE explica el P/B?** Hoy, entre bancos (sin IBKR): **sí**, R² = 0,80 (más ROE, más P/B). A lo largo de los años dentro de cada banco (105 observaciones banco × año): **no tanto**, R² = 0,22 (0,58 sin ROE extremos). Por el criterio previo (R² ≥ 0,40 en los dos cortes) **no pasa**.
- **T3 — ¿el cambio del ROE explica la re-valuación del P/B?** Correlación entre P/B de hoy ÷ su mediana y ROE de hoy ÷ su mediana: Pearson 0,42, Spearman 0,36 (criterio: ≥ 0,50). **No pasa.** Casos: SAN (P/B 2,4 veces su mediana con ROE 1,2 veces), BBVA (2,2 y 1,2), HSBC (2,0 y 1,1), C (1,8 y 1,4). Pero MUFG (1,6 y 1,4) sí tiene fundamentos.
- **T4 — impacto:** (A) dividir el P/B por el cambio de ROE movería 6 de 22 bancos un escalón hacia "más barata"; (B) pesos P/B 0,20 / PER 0,55 / DY 0,25 moverían 5. Como T2 y T3 no pasan, **no se propone cambiar el puntaje de bancos**.
- **Dato a revisar (IBKR):** su P/B de hoy es 6,2 contra una mediana de 0,76 (el último año fiscal figura en 1,40). Parece una inconsistencia de la fuente (la capitalización de hoy no es la misma base que la de los años anteriores) y empuja su categoría a "significativamente sobrevalorada". Falta verificarlo; si se confirma, correspondería excluir su P/B a mano (`METRICAS_EXCLUIDAS`, como MELI), cosa que no se hizo sin una decisión explícita. También: Stock Analysis no trae el ROE de hoy de MS (se usó el del último año fiscal) y el de HDB está afectado por su fusión con HDFC.

### Se prueba y se descarta el puntaje "ajustado"; panel de Seguimiento más claro; ROE corregido (v1.2.32)

- **Qué pasó:** la v1.2.31 agregó un tercer puntaje en sombra ("ajustado": la historia de cada empresa corregida por cuánto se encareció su sector). Con los datos del 22/10 cambiaba la categoría de 69 de las 166 empresas (42 %; 58 por un escalón y 11 por dos) y llevaba el promedio de cada sector hacia el centro (Energía 24 → 44, Bancos 39 → 54, Comunicación 65 → 54). Por construcción un ajuste así no puede decir que un sector entero está caro o barato, y no se puede saber hoy si acierta más. Como no cambia el puntaje oficial y solo agrega datos al panel, **se sacó en la v1.2.32**: el puntaje oficial no cambia y ya no se guarda ninguna columna `*_ajustado`. La simulación se puede rehacer cuando haga falta, fuera de la app, con las copias de `data/historial/` (guardan los valores actuales y las medianas de cada empresa).
- **Sigue en la app el puntaje en sombra "vs sector"** (v1.2.13, aprobado el 21/10): solo se ve dentro del panel "Seguimiento", que está cerrado por defecto. No aparece en la tabla ni en el detalle de cada empresa. Si se quiere sacar también, es una línea en `scoring/engine.py`.
- **Seguimiento más claro:** una sola tabla "Por categoría" con oficial y vs sector lado a lado, y, mientras falta la segunda copia, el cartel dice desde qué fecha se puede medir (última copia + 20 días).
- **Copia del 22/10:** `data/historial/cache_2026-10-22.json` queda en el ZIP, sin columnas ajustadas. **No borrar la carpeta `data/historial/`**: copiar el contenido del ZIP encima de la carpeta actual. En diciembre, al correr `generar_cache.bat`, se crea la segunda copia y el panel mide solo.
- **`probar_roe_recompras.py` corregido:** en la v1.2.30 el lector se quedaba solo con las tablas de múltiplos y rendimientos y descartaba la de "Financial Efficiency", así que el **ROE y el ROIC no se bajaron**. Ahora pide también esa tabla (`PALABRAS_TABLAS`). Para tener el ROE real hay que volver a correr `probar_roe_recompras.bat`. Es una herramienta aparte: no cambia ningún puntaje.

### Reglas de datos (v1.2.11)

- **Valores imposibles se descartan y el peso se reparte entre las métricas que quedan.** Se descarta una métrica si su valor actual o su mediana histórica cae fuera de un rango posible (ej.: un PER de 0,1). Los rangos están en `config/sectors.py` (`RANGOS_PLAUSIBLES`) y solo cortan lo imposible, no los valores altos pero reales.
- **Mínimo de métricas: 1.** Si no queda ninguna métrica fundamental, la categoría se arma solo con el rango de 52 semanas (la columna "Métricas" muestra 0/N). Gris solo si no hay ni eso.
- **PEG: se compara contra la mediana de su sector** (Tecnología y Comunicación), no contra sí mismo. El PEG nunca se descarta por ser alto o bajo.
- **Fair Value:** un método cuyo precio implícito queda fuera de 1/3× – 3× el precio actual no entra al promedio del Fair Value (el motivo se ve en el detalle). No cambia el score.
- **Empresas de fuera de EEUU (`data/moneda.py`):** los estados contables se convierten a la moneda de cotización (tipo de cambio anual para la historia) y las acciones se expresan en equivalentes del ADR. Si Yahoo rotula mal la moneda de los estados (caso VALE), se detecta comparando contra los múltiplos de Yahoo y no se convierte.
- **Historial:** cada vez que corrés `generar_cache.bat` queda una copia con fecha en `data/historial/`.

Para aplicar el control de moneda a las empresas de afuera sin bajar todo: `actualizar_extranjeras.bat`.
Para ver qué hace con cada ADR: `probar_moneda_screener.bat` (guarda `resultados_moneda_screener.txt`).

### Categorías de color

| Color | Categoría (como se lee en pantalla desde la v1.2.33) | Score |
|---|---|---|
| 🟢 Verde oscuro | Podría estar significativamente infravalorada | ≥ 70 |
| 🟩 Verde claro | Podría estar moderadamente infravalorada | 58–69 |
| 🟡 Amarillo | Podría estar razonablemente valuada | 42–57 |
| 🟠 Naranja | Podría estar moderadamente sobrevalorada | 30–41 |
| 🔴 Rojo | Podría estar significativamente sobrevalorada | < 30 |
| ⚫ Gris | Datos insuficientes (ni métricas ni rango de 52 semanas) | — |

> ⚠️ **Aviso:** Este screener es una herramienta de filtrado inicial. Una empresa con score alto puede ser una trampa de valor. Siempre investigá más antes de invertir.

## Instalación

```bash
git clone https://github.com/TU_USUARIO/cedear-screener.git
cd cedear-screener
pip install -r requirements.txt
streamlit run app.py
```

## Deploy en Streamlit Cloud

1. Fork este repositorio en tu GitHub
2. Entrá a [share.streamlit.io](https://share.streamlit.io)
3. "New app" → elegís el repo → `app.py` como archivo principal
4. Deploy

La app solo **lee el caché** (`data/cache_datos.json`) y no consulta Yahoo ni Stock Analysis: los datos se actualizan una vez por trimestre corriendo `generar_cache.bat` en la PC y subiendo el caché nuevo a GitHub (Streamlit Cloud se actualiza solo al subirlo).

Si la app es pública, cualquiera con el link la puede usar; para limitar quién entra: *App settings → Sharing → "Only specific people can view this app"*.

## Estructura del proyecto

```
cedear-screener/
├── app.py                  # App Streamlit principal
├── requirements.txt
├── config/
│   ├── sectors.py          # Sectores, métricas, pesos y universo de tickers
│   └── ajustes.py          # Interruptor de Stock Analysis, nombre de la app, tipografia, barra de valoracion, aviso legal
├── data/
│   ├── fetcher.py          # Descarga de datos (Yahoo Finance)
│   ├── moneda.py           # Control de moneda y acciones por ADR (empresas de fuera de EEUU)
│   ├── stockanalysis.py    # Ratios de Stock Analysis (respaldo o fuente principal)
│   ├── resumen.py          # Resumen de fuentes al generar el caché
│   ├── historial/          # Copias con fecha del cache (se crean con generar_cache)
│   └── tickers_custom.json # Universo personalizado (se genera al editar)
├── scoring/
│   ├── engine.py           # Motor de scoring y categorías
│   └── seguimiento.py      # Seguimiento con las copias del historial
├── ui/
│   ├── tabla_visual.py     # Vista visual de la tabla (v1.2.16)
│   ├── fuentes.py          # Tipografia Inter incrustada en el CSS (v1.2.33)
│   ├── marca.py            # Franja negra de arriba, iconos de colores, textos, desplegable de cuentas y pie (v1.2.36 a v1.2.39) e icono de la pestaña
│   ├── noticias.py         # Noticias Calientes (v1.2.39; CNBC desde la v1.2.40): descarga, orden por la regla aprobada y dibujo
│   ├── traducir.py         # Traducción opcional de titulares de CNBC con MyMemory (v1.2.42)
│   ├── exportar.py         # Descarga de la tabla en Excel (v1.2.42)
│   ├── variables.py        # Lista de "Variables a ver en la tabla" (v1.2.49)
│   ├── quienes.py          # Página "Quiénes somos" (v1.2.49)
│   ├── cajas.py            # Estilo del recuadro Screener (v1.2.40)
│   ├── estado.py           # Filtros y orden en la URL para volver desde la pagina de una empresa (v1.2.36)
│   ├── logos.py            # Logos: archivo local, favicon o iniciales
│   └── banderas.py         # Banderas de los paises (v1.2.21)
├── static/logos/           # Logos 64x64 (<TICKER>.png), ya incluidos desde la v1.2.17
├── assets/flags/           # Banderas 48x36 (<codigo>.png) de los paises
├── assets/marca/           # Logo de Finanzas para Medicos (128 px)
├── assets/fuentes/         # Tipografia Inter (incluida, licencia SIL OFL); se elige en config/ajustes.py (FUENTE_APP)
├── probar_ps.py/.bat       # Baja el P/S y otros multiplos de Stock Analysis (solo trae datos, v1.2.43)
├── incorporar_ps.py        # Carga esos datos en el cache y vuelve a puntuar sin descargar nada (v1.2.43)
└── descargar_logos.py/.bat # Baja los logos a static/logos/
```

### v1.5.147 — dividendos de nueve empresas y texto de países (02/01/2027; Guille, 29/12/2026: «Texto ok, dividendos ok»)

- **Error 1, cuántas acciones hay en un ADR:** el score de dividendos lo deducía de la capitalización y en algunas erraba (Itaú daba 0,2 y es 1). Ahora sale de la tabla con documento (`moneda_dividendo.titulos_por_adr`): 1 si los pagos ya son del ADR; si no, la tabla `data/adr_relaciones.json` ÷ acciones del título local.
- **Error 2, pagos que faltan:** a Yahoo le faltan pagos de agosto a diciembre de 2025 de varios ADR, y la app descartaba la serie de la bolsa de origen por un pago chico (`moneda_dividendo.pagos_de_origen` lo compara con la mediana de los 6 anteriores). Por eso Vivo figuraba con un recorte en 2025 que no existió.
- **Resultado:** Itaú 79 → 54 (Límite; 2025 y 2026 con el promedio de los dos años, opción B de Guille: adelantó dividendos en diciembre de 2025 por el impuesto nuevo), Vivo 52 → 70 (Seguro; la devolución de capital no es dividendo), Femsa 17 → 44 (Límite; el extraordinario de 2026 se contaba como regular en el flujo libre), Bradesco 59 → 47 (Límite, por ejercicio). Santander Brasil y Embraer, por ejercicio, Sabesp, Harmony y Suzano: corregidas por dentro, mismo puntaje. Las otras 239 que pagan no cambian. En la valoración de precio cambia de categoría solo Itaú: 27,3 → 32,1 (Tendencia a sobrevalorada; Fair Value 5,04 → 5,62), porque su dividendo deja de contar.
- **Evaluá tu Portfolio:** con menos de 5 % en otros países desarrollados (`GEO_OTROS_DES_MIN`; los fondos mundiales o sin detalle cuentan a favor) ya no dice «muy bien equilibrada», sino «bien encaminada», y las Conclusiones sugieren sumar Europa, Japón o Canadá. Texto aprobado por Guille.
- Pruebas nuevas: `test_dividendo_siete.py`, `test_v15147_paises.py`. Todas en verde; control antes de publicar: PASA.

### v1.5.146 — la valoración con lo que esperan los analistas (28/12/2026; Guille, 22:20: «Encender la propuesta, publicalo en la 146 con aviso nuevo incluido»)

- **La propuesta de Guille, encendida** (`VALORACION_CON_ANALISTAS = True`): a la ganancia, el flujo y el EBITDA de los últimos 12 meses se les aplica el cambio que esperan los analistas para los 12 que vienen (la baja y la suba enteras; tres analistas como mínimo; la suba no cuenta si en 90 días bajaron el pronóstico más de 10 %) y se trae a hoy con 9 % anual. Los textos y la columna «Esperado por analistas» son los que decidió él el 28/12/2026.
- **Por qué:** en 3.235 casos de 2021 a 2025 acierta la etiqueta 57 de cada 100 veces contra 50, y se equivoca feo 12 contra 16 (`auditoria/prueba_historica/LEEME.md`); con las 1.021 compras de la otra prueba, 67,5 contra 61,9. No sirve para prometer rendimiento, y antes de una crisis empata con la anterior y llama baratas a más empresas.
- **Qué cambia:** 297 de las 348 tienen pronóstico; en 291 mueve la valoración (en 5 la suba no se cuenta porque los analistas la venían bajando, y MP Materials hoy pierde). Las demás van solo con su historia (21 van por valor estimado, 21 pierden dinero, 4 ganan muy poco para medir un cambio, 3 tienen menos de tres analistas y 2 se partieron hace poco). Cambian de categoría 79 y de lado 51: 42 hacia barata y 9 hacia cara. Ocho saltan de cara a barata, todas de chips y hardware: WDC, AMD, AVGO, MRVL, LRCX, KLAC, AMAT y Hon Hai.
- **Contra GuruFocus** (148 de las más grandes, la misma vara): misma categoría 74 contra 65; mismo lado 95 contra 92. La diferencia no es firme, y GuruFocus también usa estimaciones.
- El rango de Fair Value razonable no se muestra en 8 empresas cuyo Fair Value llega a su tope (3 veces el precio o la tercera parte).
- **Aviso nuevo** (Guille, 28/12/2026: «hacelo y pasame»): «Valoración menos confiable: beneficios irregulares que no permiten un cálculo fiable.» (`ficha.AVISO_VAIVEN`), con su «?». Va si la ganancia cambió entre ejercicios, en promedio de los últimos 5, 3 % o más de lo que la empresa vale en bolsa (`limpieza.vaiven`, `VAIVEN`; la misma ganancia con la que se hace el P/E). Lo llevan 27; conservan su rango de Fair Value. No va en las que ya tienen «Valoración poco confiable» ni en las sobrevaloradas. Medición: 2021-2025 con analistas, de cada 100 «baratas» con ese vaivén 26 eran caras, contra 14 en el resto; en las «caras», 12 y 12. Prueba `tests/test_vaiven.py`.
- **Los pronósticos se renuevan solos una vez por mes** (tarea programada del día 14, 18:26; `tareas/renovacion_pronosticos.md`). El recordatorio mensual ya no le pide `bajar_estimaciones.bat`.
- **«Fundamentales Fuertes» (Ideas)** pasa de 33 a 43 empresas: entran ADI, AMAT, ARM, AVGO, FCX, KLAC, LRCX, MRSH, MRVL, SAP, TSM, TXN y WDC (nueve de chips y una de discos); salen GS, ROST y SCCO.
- La explicación del puntaje en el Filtro dice «contra su historia y contra lo proyectado por analistas» (`ui/variables.py`). Quien escribe un informe nuevo recibe lo que esperan los analistas y el aviso (`af_v4._notas_del_fair_value`), para explicar por qué el múltiplo puede quedar de un lado y el Fair Value del otro. Los 27 informes ya escritos quedan como están (Guille).
- Pruebas: `test_con_analistas.py`, `test_negocios_vendidos.py`, `test_segunda_opinion.py` y `test_zona_razonable.py` sirven con la llave encendida o apagada. Todas en verde; control antes de publicar: PASA.

### v1.5.145 — negocios vendidos, REIT y Constellation (28/12/2026; Guille: «cómo lo soluciono OK», «REIT OK», «OK, hacelo entonces»)

- **Negocios vendidos o repartidos** (`data/negocios_vendidos.py` y `.json`, con documento por empresa): en los años en que la empresa todavía tenía el negocio que después vendió, el P/E (y el EV/EBITDA) va con el valor en bolsa y la ganancia de la misma empresa: se resta la proporción que valía lo vendido. Es la cuenta de CRSP para comparar precios de antes y después de un reparto. Con respuesta conocida (48 ejercicios de 22 empresas) erra 13 %; como estaba, 33 %. P/E habitual y puntaje: Johnson Controls 36,6 → 34,3 y 60 → 55 (Moderadamente Infravalorada → Razonable); Occidental 18,0 → 14,9 y 59 → 55 (Moderadamente Infravalorada → Razonable); AIG 18,1 → 15,4 y 75 → 67 (Significativamente → Moderadamente Infravalorada); 3M 26,2 → 24,9 y 30 → 26 (Moderadamente → Significativamente Sobrevalorada); Aegon 12,4 → 10,4 y 47 → 36 (Razonable → Moderadamente Sobrevalorada); Johnson & Johnson casi no cambia. Si aparece un caso nuevo, avisa por mail.
- **REIT** (`data/reit.py`, `data/ffo_reit.json` «valuacion»): P/FFO y P/AFFO con el precio de cada fecha y el FFO que publica la empresa. Stock Analysis usa para «hoy» el precio del cierre del trimestre y para los años viejos, precios descontados por dividendos. Realty Income 51 → 52, Prologis 47 → 53, Welltower 9 → 16 (Fair Value 114 → 153). Ninguna cambia de categoría.
- **Constellation** (`data/cifras_empresa.json`): P/E con la ganancia operativa que publica. 73 → 53 puntos, Fair Value 451 → 290, Significativamente Infravalorada → Razonable. Con 3 años de historia, ese P/E pesa la mitad.
- **Error de pantalla corregido:** en diez empresas (Johnson Controls, Berkshire, Santander, Aegon, StoneCo, Kimberly-Clark, Danaher, Sony, Unilever y Siemens) la ficha mostraba al lado de la mediana los P/E de cada año de otra fuente. Berkshire: años de 6 a 16 al lado de una mediana de 22,1. Ahora van los años que arman la mediana (`ficha.anuales_coherentes`).
- **Error evitado:** si Yahoo no manda los precios viejos y queda la mediana de la bajada anterior, el ajuste no entra dos veces (`cache_seguro._sin_ajustes`).
- Prueba nueva: `tests/test_negocios_vendidos.py`. Control antes de publicar: PASA.

### v1.5.144 — tres textos de la valuación (28/12/2026; Guille: «Listo, publica todo como versión 144»)

- **Las 21 con valor estimado** (pierden dinero o no tienen historia): debajo del Fair Value dicen «Fair Value estimado» (antes, «Precio estimado»; `ficha.FV_ESPECIAL`).
- **«Valoración poco confiable: ganancia muy baja que amplifica artificialmente el múltiplo.»** (`LEYENDA_GANANCIA_BAJA`), en todas las que tienen ese problema (Guille: «a todas las que tengan este problema habría que ponerles la misma frase»): Palo Alto (antes, «su ganancia de hoy es muy baja»), Dow y TripAdvisor (antes, «no hay concordancia entre sus múltiplos»), Tesla y Ternium (no llevaban leyenda; dejan de mostrar el rango de Fair Value razonable, como todas las poco confiables). Regla (`ficha._ganancia_baja`): gana la mitad o menos que en un año normal suyo (`limpieza.ganancia_contra_normal`: mediana de los años con ganancia entre los 5 últimos, sin extraordinarios) y su P/E es el doble o más del habitual, contra su propia historia. Son los topes del control E2 (`ALTO` 2, `BAJO` 0,5). Natura y Nissan también la cumplen, pero llevan una causa peor: su flujo de caja es negativo.
- **Apagado con la valoración de los analistas:** el «?» dice «supuestos futuros» en lugar de «preceptos futuros».
- Ninguna empresa cambia de puntaje, categoría ni Fair Value. `data/cache_datos.json` suma un solo campo, `ganancia_vs_normal`.

### v1.5.143 — textos de la valuación decididos por Guille y Johnson & Johnson corregida (28/12/2026; Guille: «publicá todo», «lo de encenderlo no todavía»)

- **Debajo del Fair Value:** «Fair Value estimado según múltiplos históricos» (antes, «Precio estimado según múltiplos históricos»). Las 21 con valor estimado siguen diciendo «Precio estimado» (cambió en la 1.5.144).
- **La zona razonable** se llama «Rango de Fair Value razonable según nuestras estimaciones», en el recuadro amarillo y en el gráfico de los métodos. Los números son los mismos.
- **«Valoración poco confiable»:** se nombra una sola causa, la peor. Natura y Upstart pasan a «su flujo de caja es negativo».
- **Johnson & Johnson (error de dato, corregido el 28/12/2026):** Stock Analysis cargó el juicio del talco de 2023 como una ganancia de 11.500 millones; fue una pérdida de 7.152 (comunicado de la empresa del 23/01/2024). El P/E de ese año salía 74,5; con la cifra oficial es 18,0. Mediana 23,4 → 18,3; puntaje 31 → 24, Fair Value 204 → 181, Moderadamente → Significativamente Sobrevalorada (`limpieza.CORREGIDO`).
- **Listo y apagado (`VALORACION_CON_ANALISTAS` = False):** la columna «Esperado por analistas» con su «?», que muestra la frase de cada empresa; «Fair Value estimado según múltiplos proyectados»; y las explicaciones nuevas del «?» de Valoración por Múltiplos, de la solapa Valuación y de la columna Valoración. Hablan de lo que proyectan los analistas: aparecen solos al encender la llave. Las empresas que van solo contra su historia no llevan ninguna aclaración.
- Los programas que rehacen el puntaje (`generar_cache.py`, `actualizar_ticker.py`, `rescorar_cache.py`) recalculan lo que esperan los analistas desde el último balance, si la llave está encendida.
- Salvo Johnson & Johnson, ninguna empresa cambia de puntaje, categoría ni Fair Value.
- **Control antes de publicar (28/12, 12:39): primero frenó** por StoneCo: P/E 6,0 en la app contra 3,0 en Stock Analysis, 2,00 veces justas. Es la decisión de Guille del 22/12 (los 12 meses suman un crédito de impuestos); quedó anotada en `NIVELES_EXPLICADOS` y, repetido, **pasa**. No cambió ningún dato.

### v1.5.142 — cinco valoraciones corregidas y rótulo del gráfico de fundamentales (28/12/2026; Guille: «Ok, publica todo (main también)»)

- **Broadcom, Micron y Dell (error corregido):** el EV/EBITDA de hoy salía de los 12 meses de Yahoo, atrasados un trimestre. La SEC ya tenía el trimestre nuevo, la app comparaba los dos períodos distintos y lo tomaba como algo extraordinario (`data/ev_ebitda.py`). Broadcom 30 → 35 puntos (Fair Value 312 → 335; Significativamente → Moderadamente Sobrevalorada), Micron 95 → 99 (1.646 → 1.791) y Dell 25 → 29 (247 → 274).
- **ARM (Guille 27/12, opción B):** su año de EV/EBITDA de 466 veces cuenta en la mediana, con el mismo tope que el P/E (2.000 veces; antes, 200). 24 → 43 puntos, Fair Value 118 → 172, Razonablemente Valuada.
- **Berkshire (Guille 27/12):** P/E con la ganancia operativa que publica la empresa, hoy y en los años de la mediana (`data/cifras_empresa.json`; se renueva cada trimestre). 21 → 35 puntos, Fair Value 384 → 496, Moderadamente Sobrevalorada.
- **«Precio vs fundamentales del negocio»:** los porcentajes de más de 1.000 % salían cortados en el eje o sin punto de miles (cambian 71 fichas; `ui/precio_vs.py`).
- **Apagado, no se ve ni cambia ningún número:** la valoración con lo que esperan los analistas (`VALORACION_CON_ANALISTAS`) y la segunda opinión (`SEGUNDA_OPINION`), las dos en False en `config/ajustes.py`.
- Ninguna otra empresa cambia de puntaje, categoría ni Fair Value.

### v1.5.141 — errores corregidos al escribir el manual, tanda 4 y zona razonable (24 al 26/12/2026; publicada el 26/12/2026)

Guille, 24/12/2026: «Todo lo que sean correcciones de datos, pantalla, etc. y que se deban a "errores" corregilos directamente pero informame cuál era el error y qué corrección hiciste». Salvo las decisiones de abajo, todo lo que sigue es corrección de errores: no cambian pesos, cortes ni categorías.

**Decisiones de Guille del 25/12/2026 («Si, ok a todo»)**
- **Dividendo anual de las que pagan desparejo** (AmBev, ASUR, Barrick, NetEase, Vale…): la suma de 12 meses y no el último pago × la frecuencia (`DESPAREJO_SUMA` en `scoring/dividendo.py`; se usa para el payout y para ver si este año está recortando). Con la definición del 07/12 cambiaban 13 payouts y 2 puntajes (Vale 0 → 7 y NetEase 75 Seguro → 90 Muy seguro, sin ver que este año paga menos).
- **Boeing por ventas:** si el negocio pierde plata y ningún múltiplo tiene historia propia para comparar, no se usa la industria: va por ventas, con los filtros de siempre (`limpieza.negocio_a_perdida`, `engine._solo_con_la_industria`). Boeing 3,5 → 69,9. La misma regla alcanza a NIO (99,1 → 69,9) y a Natera (2,0 → 30,0). Los tres llevan Fair Value (ver abajo).
- **ROIC con el impuesto que pagó cada empresa** (`yahoo_extra.tasa_del_roic`): impuesto ÷ resultado antes de impuestos; si perdió o tuvo impuesto a favor, la de Yahoo, y si esa es su 40 % de relleno, 21 %. Cambian más de un punto 88 casilleros de 60 empresas (Equinor 2022: 74,5 → 34,9 %; TotalEnergies 2022: 22,3 → 14,4 %; BP 12 meses: 21,0 → 13,3 %; Qualcomm 2025: 25,5 → 15,0 %). Contra Stock Analysis queda más cerca en 55 de 83. No entra en ningún puntaje.

**Respuestas de Guille a los 16 puntos (25/12/2026)**
- **Fair Value para todas** («no puede no tener Fair Value»): también las que van por ventas, acotado con el mismo tope del puntaje.
- **EV/EBITDA de las que informan cada seis meses, con 12 meses** (`ev_ebitda.SEMESTRALES_12M`): Rio Tinto, Vodafone, National Grid, Gold Fields y Unilever. Ninguna cambia de categoría.
- **Un solo múltiplo alcanza** para valorar; si la valoración es poco confiable, la leyenda dice por qué.
- **Score de dividendos de GM, Toyota, Honda y Mercedes** con el flujo de caja sin su financiera. **PagSeguro como banco.** Honeywell e International Paper quedan como están y sin leyenda.
- **Tres frases del dividendo** que decían algo mal (Paccar, las que arrastran pérdidas acumuladas y los años de aumentos «hasta 2025»).
- **«Dividendos Altos»** con la columna «Seguridad del Dividendo».
- **Coma decimal y punto de miles en toda la app** (`ui/numeros.py`): las fichas de empresas y de ETFs mostraban «$ 94.1» y «65,900» empleados.
- **Sin «Datos al…» ni leyendas con la fecha de los datos, y sin paneles internos** en ningún lado de la app.
- **Los informes viejos con errores** se corrigen en el texto. **Las renovaciones trimestrales de datos** se publican solas si pasan los controles (`tareas/`).

**Tanda 4: 26 empresas y 5 ETFs nuevos** (Guille: «carga todos esos cedears y agregá también a Anthropic y…»). La app tiene 348 empresas y 101 ETFs, todas con Fair Value y categoría.
- Alemania y Francia: adidas, BASF, Bayer, E.ON, Mercedes-Benz, Deutsche Telekom, Danone. Asia: SK hynix, Samsung, Hon Hai (Foxconn), NEC, Panasonic, Nissan. Brasil: Banco do Brasil, BTG Pactual, B3, Equatorial, Hapvida, Lojas Renner, Magazine Luiza, Natura, Prio, Localiza, WEG, Rede D'Or. Estados Unidos: Anthropic. ETFs: QLD, SSO, CQQQ, XSMO, IGPT; y el de India (INDA) ya tiene CEDEAR.
- **`data/bolsas.py`, puerta única** para las que no cotizan en Nueva York: su símbolo de BYMA es de otra empresa en Yahoo y en Stock Analysis (BAS, ADS y DTEA). Precio, dividendos e historial, en dólares y por certificado, cada día con su tipo de cambio.
- **`data/cifras_empresa.py`:** E.ON, Bayer, Equatorial y BASF se valoran con la ganancia ajustada que publican. Con la contable o la «sin extraordinarios» de Stock Analysis, la app veía baratas a E.ON (78,9 → 21,6), a Equatorial (72,7 → 42,6) y a BASF (51,5 → 28,0).
- **Anthropic** pierde plata y no tiene historia: valor estimado con la misma cuenta que CoreWeave (65 dólares contra 157), con la leyenda «la empresa pierde dinero».
- **Dividendos:** en Brasil muchas adelantaron pagos en diciembre de 2025 por el impuesto nuevo; el rendimiento es lo pagado en 12 meses, sin eso (Rede D'Or 1,9 % y no 11,7 %). Banco do Brasil y BTG, por ejercicio: la app decía que Banco do Brasil había subido 21 % el dividendo de 2025, y lo bajó 66 %.
- No se cargó Telebras (RCTB4): la relación que publica BYMA es de antes de que agrupara sus acciones (Guille 26/12: «ok»).
- **Respuestas de Guille del 26/12/2026:** los precios de menos de 10 dólares van con dos decimales en la ficha y el filtro (Renner, 1,53 y no 1,5; `tabla_visual._money`). Natura queda con su valoración, y la leyenda dice las dos causas: «su ganancia de hoy es muy baja y su flujo de caja es negativo» (`ficha._causa_un_multiplo`: P/E de más del doble del habitual y flujo negativo). La tarea programada vieja del valor estimado quedó apagada.
- **Zona razonable (Guille 26/12/2026: «me gusta, de acuerdo»):** debajo del Fair Value y como franja amarilla en el gráfico de los métodos. Son los precios entre los que la app llama a la empresa «Razonablemente Valuada», con sus mismos múltiplos y medianas (`engine.zona_razonable`, `ficha.zona_de`): en general, de 8 % abajo a 9 % arriba del Fair Value (Coca-Cola, 77,5 a 92,0). El ±7 % parejo que se había propuesto dejaba el precio afuera del rango en 22 de las 72 «Razonablemente Valuada»; así no hay ninguna contradicción en las 261 que la llevan. No es un margen de error, y la ayuda lo dice.
- **Leyenda nueva, texto de Guille:** «Valoración poco confiable: no hay concordancia entre sus múltiplos», cuando uno da un precio de más del triple que otro (15 empresas: Spotify, Charles Schwab, Hapvida, Golar, Atlassian…). Las que llevan alguna leyenda de valoración poco confiable no muestran la zona. Prueba `tests/test_zona_razonable.py`.

**Errores que aparecieron al revisar la tanda 4**
- La remuneración de los directivos de las que cotizan en otra bolsa salía en su moneda con el signo de dólares (Samsung: «US$ 5,1B»; son 3,8 millones).
- La ficha mostraba múltiplos de años con ganancia casi nula (P/E de 16.742 en Hecla): los de más de 2.000 no van; la mediana ya no los contaba.
- «Última fecha ex-dividendo» vieja o vacía en 6 empresas (HDFC, CAAP, Eni, Embraer, KB, POSCO): va la del último pago de la lista.
- «Evaluá tu Portfolio» mostraba en inglés 11 países (México, Corea del Sur, Luxemburgo…). Agnico Eagle quedaba sin país en la tabla: si Yahoo no lo manda, queda el anterior.
- «Comparación contra empresas de el sector…» → «del sector». Dividendos de ETF de menos de diez centavos, con cuatro decimales (CQQQ decía 0,00).
- Bajar pocas empresas borraba las alertas y la medición de las demás. La foto mensual de los ETFs no se guardaba.
- **Dos controles nuevos** (pasos 14 y 15 de `control_antes_de_publicar.py`): la ganancia limpia salía de una sola fuente; ahora se compara con la que esperan los analistas, hoy y en cada año de la historia.
- **Lo que encontró el control obligatorio al pasarlo con las 348 (26/12/2026; la primera vez frenó):**
  - Lojas Renner: la ficha ya corregía su resultado operativo (Yahoo deja gastos afuera), pero la valuación seguía con el de Yahoo en los años de la historia. Mediana del EV/EBITDA 6,5 y no 3,8; puntaje 84,5 → 99,4, misma categoría; Fair Value 2,83 → 3,80 dólares (`yahoo_limpio.como_la_ficha`). Lo mismo la deuda de E.ON.
  - La causa de fondo: la valuación leía el estado de resultados anual con otro nombre (`financials`) y se salteaba la limpieza de `data/yahoo_limpio.py`. Revisadas las 348 en vivo: cambiaba algo en 8 y solo movía el puntaje de Renner. Ahora cualquier nombre pasa por la limpieza (`ALIAS`).
  - Natura: 2022 y 2023 eran las cuentas de Natura Cosméticos cuando era una parte del grupo (absorbió a la holding el 01/07/2025); parecía que las ventas habían saltado 42 %. Esos años no van (`yahoo_limpio.DESDE`).
  - El control compara ahora el EBITDA de cada año de la valuación con el de la ficha (985 años de 261 empresas, todos coinciden) y lee los datos de cada bolsa en su moneda.

**Otros errores corregidos el 25/12/2026**
- **Deuda neta del último trimestre:** la corrección del 24/12 restaba los alquileres dos veces en las empresas de norma de EE.UU. cuya deuda de Yahoo ya no los incluye (32 empresas: Danaher 20.800 y no 19.522 millones, Colgate 6.189 y no 5.623; Abbott, Linde, Procter & Gamble, PepsiCo…). `yahoo_extra.alquileres_del_trimestre`, `ALQUILER_EN_LA_DEUDA`. Ningún puntaje cambia.
- **MUFG y HDFC Bank mezclaban dos contabilidades.** MUFG: todo con la japonesa que publica el banco. HDFC Bank: todo con la de EE.UU. de su informe para la SEC. Ningún puntaje cambia. A MUFG hay que sumarle los 12 meses nuevos cada trimestre (`data/correcciones_estados.json`).
- **Caja de Nu:** el trimestre con la misma definición que los años: 15.446 y no 22.290 millones de dólares (`control_filas.caja_de_la_misma_fuente`).
- **71 informes con cifras viejas:** ROIC y deuda neta con las cuentas de la ficha a la fecha de cada informe, e ingresos de Nu. En algunos cambia el sentido de la frase: Microsoft, Nike y Alibaba tienen más caja que deuda; el ROIC de Johnson & Johnson supera al de su industria.
- **Gráfico de precios:** las fechas del eje salían en inglés («Dec 28», «February»). El rendimiento MAX va con separador de miles.
- Cemex: su flujo operativo de 2023 y 2024 es el del último 20-F, que volvió a presentar esos años; la diferencia con la SEC era del informe anterior.
- **Sabesp (SBSP3):** figuraba entre los CEDEARs sin cargar, y la empresa ya estaba en la app con su ADR (SBS). El buscador encuentra los dos tickers y la ficha muestra «B3: SBSP3», como en Petrobras (`data/gemelos.py`).
- **«Evaluá tu Portfolio» solo reconocía PETR3** entre los tickers locales de Brasil: con VALE3, ITUB3, ABEV3, BBDC3, CSNA3, SUZB3, TIMS3, VIVT3 o SBSP3 la posición quedaba sin sector ni país (`ui/cartera._ALIAS_BYMA`).

**Lo que encontraron los dos revisores independientes (25/12/2026; prueba `tests/test_revision_25dic.py`)**
- **ING:** los ingresos salían de la contabilidad del informe para la SEC (Stock Analysis: 30.751, 18.365, 21.248 y 25.763 millones de euros) y la ganancia, de la que publica el banco. El score calculaba que sus ventas caían 5,5 % por año. Van los de Yahoo (18.891, 22.674, 22.554 y 22.903), que coinciden con lo que informó el banco: 46 → 75, «Seguro» (`control_ventas.SA_OTRA_DEFINICION`, `sec.OTRA_FIJA`, `correcciones_estados.json`). El paso 13 del control ahora mira también que ingresos y ganancia salgan de la misma contabilidad.
- El puntaje se redondeaba y podía mostrar el número de otra categoría (Riot, 69,9: «70» y «Moderadamente»): `engine.puntaje_entero`. Pasaba en 9 empresas.
- El globito del gráfico «Precio contra el Fair Value de cada método» mostraba el peso de cada múltiplo.
- Competidores mostraba margen operativo, ROIC y deuda neta / EBITDA en brókers y bancos (Interactive Brokers, ROIC de 146 %; XP, margen de −55 %), aunque el pie de la tabla dice que ahí no aplican; tampoco va el ROIC en su tabla de Ratios. Marsh es corredora de seguros y no aseguradora: vuelve a mostrar todo (`estados_visual.NO_FINANCIERAS`).
- Rentabilidad con pérdida: el texto decía al revés el número de «todo el primer día» y el de «de a poco».
- **El P/E sin lo extraordinario iba atrasado (`limpieza.al_dia`):** se hacía con el valor en bolsa del día en que se bajó la limpieza (hasta 5 días antes) y la app lo tomaba como del día del precio. Unas 45 empresas, entre 0,5 y 4 %; lo mismo la valoración por ventas. Colgate vuelve a «parece bien valuada» (57,7): son 7 las que cambian de categoría de valoración contra la publicada.
- **«La ganancia por acción, −533 %» (`ui/precio_vs.py`):** nada cae más de 100 %. Si la empresa hoy pierde, la frase dice «pasó a ser negativa» y la línea va al piso (14 fichas en la publicada). Y si bajaron los dos, «cayó menos» en lugar de «creció más».
- La tasa de impuesto del ROIC de 12 meses sigue siendo el promedio de los 4 trimestres (`yahoo_extra.TASA_12M`): la de los 12 meses de Yahoo es 40 % justo en 27 empresas que perdieron o tuvieron impuesto a favor (GE Vernova daba 12,0 % y es 15,5 %).
- Avis: el costo cierra con la misma cuenta en todos los años (`control_filas.BRUTA_JUSTA`), no solo en 2022 y 2023.
- Informes de Welltower, BNY, Deere, Interactive Brokers y Blackstone: los ingresos del texto son los de la ficha (los informados a la SEC).
- «Equivale a 1 años» en Procter & Gamble y Ultrapar. El panel «Seguimiento» le hablaba al visitante de `generar_cache.bat`. El control de fechas mira también los dividendos cargados a mano.

**Tabla y valoración**
- La tabla mostraba 302 empresas: las 20 con valor estimado quedaban afuera por el filtro de métricas mínimas.
- National Grid, Unilever, Novartis y Aegon (informan cada seis meses): el P/E salía del último año fiscal y no de los 12 meses.
- **Moneda (`data/moneda.py`, `decidir_contexto`):** Petrobras presenta en dólares y Yahoo dice «reales»; la app volvía a dividir por el real y el EV/EBITDA daba 11,6 (es cerca de 3). `MONEDA_ESTADOS_CORREGIDA` vale ahora para todo.
- **Depreciación con contenidos adentro (`data/yahoo_limpio.py`, `CONTENIDOS`):** Netflix y Baidu. Yahoo suma las series y películas a la depreciación; se usa la que la empresa informa a la SEC. Netflix: EBITDA 2025 13.660 y no 30.082 millones; EV/EBITDA cerca de 17 y no 7,9.
- **Fusiones (`data/fusiones.json`, `capitalizacion.acciones_despues`):** el valor en bolsa cuenta todas las acciones aunque Yahoo todavía no las sume (Sysco, NovaGold). Entra NovaGold (8-K12B del 01/12/2026).
- P/FCF de hoy con los 12 meses que publica Yahoo y la misma cuenta que la mediana (AKO-B, REITs, AIG, Travelers).
- Rendimiento por dividendo en bruto en las de afuera (`data/rendimiento.py`): Stock Analysis lo da neto de impuestos en 35 empresas. Andina: 6,18 % y no 3,71 %. Y si el control corrige el dividendo, el rendimiento lo sigue (Carnival mostraba 0,80 dólares y 1,95 %; Ambev).
- EV del Resumen: mal sumado o viejo en 72 empresas; si no se puede armar con datos de la misma fecha, no se muestra.
- **Decisiones del control E2 (`control_e2._anotar`):** si una sola empresa quedaba con su dato anterior, no se aplicaba ninguna decisión en ninguna.
- **Moneda en que publica Stock Analysis (`control_e2.usd_de_sa`, campo `mon` de `data/limpieza_sa.json`):** Petrobras, Embraer y Vale presentan en dólares y Stock Analysis las pasa a reales.
- Andina no tenía datos de Stock Analysis: la dirección lleva punto (`ako.b`) y la app la pedía con guion (`stockanalysis._simbolo`).
- Boeing: a un trimestre le faltaba el resultado operativo y entraba el oficial de la SEC, con la venta de Jeppesen adentro (desde el 25/12 va por ventas, ver arriba).

**Dividendos**
- Recortes que no existieron, por medir en dólares, por pagos que Yahoo pierde o repite o por contar extraordinarios: HSBC, SAP, Infosys, KB, Nomura, NetEase, Alibaba, JD, Cemex y Johnson Controls, y años de Ericsson y Dow. Control nuevo contra Stock Analysis (paso 7).
- Un solo número de años de aumentos en toda la app (`data/aumentos.py`), con la lista oficial cuando la historia de Yahoo es más corta.
- La ficha muestra los mismos porcentajes que usa el score (`cifras` en `data/score_dividendo.py`): payout de flujo libre, de ganancias y crecimiento a 1, 3, 5 y 10 años.
- Recesión de 2007 a 2009 en la moneda de la empresa (`data/recesion.py`): FEMSA, GSK, ICICI, National Grid y PAC decían «Recortó» y aumentaron.
- Xerox suspendió el dividendo (10-Q de octubre de 2026): va en 0 en `data/dividendos_manuales.json`, igual que Skyworks. Encabezaba «Dividendos Altos» con 8,5 %.
- Pagos que Yahoo perdió en Honda, KEPCO y Ultrapar, completados con la bolsa de origen (`pagos_sa.completar_local`): últimos 5 años o relación de la tabla de ADR.
- «Próximo pago» con fecha pasada en 153 de 247 empresas; fecha de pago anterior a la de corte; frecuencia mal contada (Realty Income «13 pagos por año»).
- «No tiene deuda financiera» salía en todas las que cubren sus intereses 99 veces o más: NVIDIA (33.000 millones de deuda), ASML, TSMC, Micron, Newmont, NetEase, Ross, TJX, Kinross y Agnico Eagle. Ahora dice cuántas veces los cubre; en Paccar no se dice, porque lo que no tiene deuda es su negocio sin la financiera. «1 veces» → «1 vez».
- Scores rehechos con esos datos: BitMine pasa a tener puntaje (19). Quedan 222 con puntaje y 4 no clasificables (BIDU, CAAP, XP, ZM).

**Estados Financieros**
- La ficha usa siempre los estados guardados, que pasaron los controles. Antes, si Yahoo contestaba, mostraba los suyos sin corregir, y la misma ficha podía cambiar entre dos visitas.
- `data/yahoo_limpio.py`: se ignoran las columnas que Yahoo publica a medio cargar (Oracle, Accenture, Costco, Micron, Dell) y sus filas por acción, que cambian de unidad.
- **12 meses con la misma definición que el año (`control_ventas.doce_meses`, `yahoo_extra._ttm_flujo`, `control_filas.completar_12m`):** Honeywell, IFF, DuPont, Santander Brasil, XP, Aegon, Nu, PDD, NetEase…
- **Últimos 12 meses de las que vendieron un negocio (`yahoo_limpio.criterio_12m`, `criterio_flujo`):** Yahoo y Stock Analysis hacen «año + acumulado − acumulado del año anterior», y cuando se vende un negocio el acumulado anterior se vuelve a presentar sin él: lo vendido queda contado dos veces. Las dos fuentes coinciden entre sí y las dos están mal. Controlado contra la SEC. Con negocio vendido van los 4 trimestres presentados (Hecla 1.588 millones de ventas y no 1.823; Etsy 2.874 y no 3.010; IFF +161 antes de impuestos y no −942: la app publicada los tenía bien, el error habría entrado con la primera bajada con la versión nueva de yfinance); sin negocio vendido, los 12 meses de Yahoo, porque a los trimestres a veces les falta un renglón (intereses de Barrick, Pan American, StoneCo, Vivo) o un trimestre entero (Amazon, Boeing). La valuación usa el mismo número que la ficha (`ev_ebitda._op_12m`, `_da_12m`; `fetcher._fcf_app_12m`).
- Vodafone: gastos de 12 meses incompletos (`gastos_completos`; resultado operativo 3.872 y no 7.155). Occidental: ventas de 12 meses 24.974 y no 21.614.
- Altria: ventas sin el impuesto al tabaco, como las otras 13 que lo informan aparte (`sin_impuesto_al_consumo`).
- **Control nuevo contra la SEC (`control_antes_de_publicar.py`, paso 11):** los 12 meses y cada año fiscal de la ficha (ventas, resultado operativo y neto, flujo, CAPEX y dividendos pagados), unas 7.000 cifras, también las de afuera en su moneda. Lo que no coincide lleva su causa en `DOCE_EXPLICADOS`. Errores que encontró, ya corregidos:
  - Interactive Brokers: ingresos netos de intereses, como los informa (6.209 y no 10.222 millones en 2025); la SEC se leía con «ingresos por contratos», que son solo las comisiones (`sec.CONCEPTOS`).
  - Blackstone 2022: 8.518 y no 7.133 (el caso había quedado en «revisar a mano» y Yahoo ya trae el número de la SEC). HSBC 2023: 66.058 y no 64.528.
  - DuPont: el CAPEX de Yahoo sumaba la compra de otras empresas (`yahoo_limpio.sin_compra_de_empresas`) y el flujo de 12 meses sale de la SEC (`sec.flujo_12m`, `control_filas._flujo_de_la_sec`): 1.129 y no 903 millones.
  - Keel: a Yahoo le faltaba el negocio vendido. Danaher 2023: dividendos pagados. Correcciones con fuente en `data/correcciones_estados.json`, que ahora se aplican apenas llega la bajada y mandan siempre (`control_filas.corregir_a_mano`; las de 12 meses llevan `fin_12m`).
  - Bradesco, Sabesp y Suzano: dividendos pagados en 0 en años en que pagaron. En Sabesp y Suzano, Yahoo los pone como intereses (`yahoo_limpio.dividendos_en_su_lugar`); en Bradesco, SEC → Stock Analysis → vacío (`control_filas.dividendos_en_cero`).
  - Johnson & Johnson, Avery Dennison, Advance Auto Parts y Snap-on: los años que cerraron los primeros días de enero quedaban corridos (`sec.anio_fiscal`). En J&J, 2021 mostraba las cifras de 2020 y 2020 faltaba. American Express 2016-2021: ingresos totales y no solo los de comisiones.
  - Intereses de 12 meses que Yahoo no trae: de la SEC antes que de Stock Analysis (NextEra: 585 millones eran un solo trimestre; Weibo no los publica por trimestre).
  - Eni: el costo y la utilidad bruta de 12 meses salían de otra cuenta que las ventas (`yahoo_limpio.sin_mezclar`).
- Los casilleros de 12 meses se completan con Stock Analysis solo si las dos fuentes terminan en la misma fecha (`fin_12m`; Trip.com).
- Si la SEC confirma después las ventas del año con otra fuente, los 12 meses la siguen (`control_ventas._seguir_12m`).
- Ganancia por acción de 12 meses contra el resultado neto de la misma columna (`eps_ttm_contra_resultado`): SpaceX figuraba con ganancia por acción y pérdida total; Walmart, General Motors y otras 6 usaban una vieja. PAC, KEP y NIO: la de Stock Analysis, como decidió Guille el 22/12 (faltaba en el código). Vale, Petrobras y Embraer: acciones y ganancia por año al día (`por_accion_en_dolares`).
- Bancos: las provisiones se sumaban dos veces en 21 (JPMorgan 2025: 182,4 y no 196,7 mil millones). Las tablas de bancos y aseguradoras ya no muestran las filas que el aviso dice que no se muestran.
- ROE y deuda/patrimonio con patrimonio negativo: vacíos (Boeing daba +302 % con pérdida). Unos 5.100 ratios de años viejos que figuraban vacíos teniendo las cifras.
- EBITDA de 12 meses vacío o con otra definición en 38 empresas.
- **Lectura de la SEC (`data/sec.py`):** solo los conceptos de la norma con que está hecho cada informe (Eni 2016-2018), el saldo del cierre y no el del 1.º de enero (Embraer 2017), y sin los errores de escala (Ternium 1.950 por 1,95).
- **Deuda incompleta (`yahoo_limpio.deuda_a_medias`, `alquileres_completos`, `corregido_a_mano`; `control_filas.deuda_por_partes`):** a Honda, Yahoo le pone como deuda total solo la de corto plazo (4,9 billones de yenes; con la de largo plazo del 20-F son 13,8): EV/EBITDA 17,5 y no 7,9, mediana 6,9 y no 3,8. En Infosys (890 y no 516 millones), Alphabet 2024, NVIDIA 2025, Airbnb 2024, ADP y BlackBerry faltaba una parte chica. Las correcciones a mano de deuda y depreciación llegan también a la valuación.
- **Alquileres en rublos (`ev_ebitda.alquiler_financiero`):** a Nebius, que hasta 2023 presentaba en rublos, se le sumaban 31.697 millones de rublos como dólares: EV/EBITDA 52 y no 99.
- **Norma contable (`medicion_ev.norma`):** la del último informe anual y no la que más renglones tiene en toda la historia. Toyota, Honda, Sony, Agnico Eagle y Gold Fields presentan con IFRS (deuda con todos los alquileres) y figuraban con la de EE.UU. `data/historico/ev_sec.json` rehecho.
- **Intereses de 12 meses (`control_filas._intereses_raros`):** Marvell 216 y no 440 millones (score de dividendos 69 → 79, misma categoría); Novo Nordisk; Toyota sin dato, porque el renglón de su semestre incluye la pérdida por separar Hino.
- **Renglones vacíos teniendo el dato (`control_filas.cerrar_cuentas`, `completar_anio`, `sec.huecos`):** flujo operativo de Andina, Bradesco y Riot; pasivo total de Alphabet y NVIDIA; Skyworks 2022 sin estado de resultados; Harmony y BrasilAgro 2025 a medias; recompras de Equinor. BrasilAgro: ventas sin la venta de campos en todos los años (2024: 771 y no 1.019 millones de reales; 12 meses: 890 y no 940).
- **EBITDA menor que el resultado operativo** (faltaba la depreciación): Andina 657 y no 474 mil millones de pesos chilenos, NovaGold, BitMine, Airbnb. Airbnb recupera 2025 en su mediana: 48,3 → 39,7, «Tendencia a sobrevalorada».
- **Deuda neta (`yahoo_extra.deuda_neta_unica`):** la fórmula del score de dividendos (deuda − alquileres − caja e inversiones) en toda la ficha. Faltaba en muchas y en otras no restaba las inversiones de corto plazo: Alphabet figuraba con 68.768 millones de deuda neta y tiene 139.996 más de caja que de deuda; Microsoft, 15.200 y tiene 28.813 a favor; Coca-Cola, 1,72 → 1,53 veces el EBITDA.
- **Años viejos con otra definición (`sec.otra_definicion`):** la ficha no muestra las filas en que la SEC y Yahoo miden cosas distintas: CAPEX de General Motors (7.509 → 21.187 sin que hubiera cambiado nada) y de otras 60, intereses de Ford, ventas de Lloyds, CAPEX de Toyota.
- **Una sola definición por fila (paso 13 del control):** XP mostraba 2025 con todos sus ingresos (17.773 millones de reales) y los otros años y los 12 meses solo con los de servicios (7.425 en 2024, 8.665): parecía que se duplicaban y después caían a la mitad. Nu 2022-2024 y 12 meses con la misma cuenta que 2025 (ingresos − intereses que paga: 8.682 en 2024 y 15.213 en los 12 meses; `yahoo_extra.ventas_candidatas`). Nomura antes de 2023: ingresos netos. Talen: sin el resultado no realizado de los derivados (`yahoo_limpio.sin_derivados`).
- **Tasa de impuesto (`yahoo_extra.tasa_efectiva`, solo al mostrar):** la ayuda dice «Impuesto ÷ resultado antes de impuestos» y mostraba la que Yahoo usa para sus cuentas, casi siempre la general del país (TotalEnergies 2022: 25 %, y pagó 51,4 %) o un error (Procter & Gamble 2023: 1,7 %, y pagó 19,7 %). 517 casilleros de 187 empresas; con pérdida queda vacía. Desde el 25/12 el ROIC usa la misma.
- **Las cuentas cierran (`control_filas.bruta_que_cierra`, `deuda_por_partes`):** costo de ventas de Avis (todos los años) y Hut 8 (2022 y 2023), ingresos de 12 meses de GeoPark (498 y no 535 millones), deuda de largo plazo mayor que la total (Ferrari 2023: 1.599 y no 2.477 millones de euros; ICICI 2025; Interactive Brokers y Lithium Argentina 2022 y 2023), ICICI 2023 con la ganancia después de impuestos en el renglón de antes de impuestos.
- El ROIC de los gráficos de los informes es el mismo con que se escribieron (`af_v4.estados_del_informe`): Oracle, Vale y Micron decían otro número que el texto.
- Una bajada a medias (Yahoo sin contestar el resumen) ya no deja una ficha sin directivos; y si Yahoo no da el tipo de cambio, va el último guardado (Petrobras se comparaba en reales).
- Columnas enteras de guiones en las puntas de las tablas (51 fichas).
- **Gráficos (`ui/estados_visual.py`):** en notebooks y tabletas las barras se salían de su tarjeta y pisaban la de al lado; en yenes y wones los números se pisaban entre sí (ahora en billones desde los diez billones).

**Precio contra el negocio, informes y Resumen**
- El gráfico comparaba el precio en dólares con el negocio en su moneda (Toyota «quedó en 0,1»); ahora los dos en dólares. Faltaba en 143 fichas y está en 318. Mes de cierre de cada empresa.
- Ingresos del Resumen en la moneda del país con el signo de dólares (unas 60).
- Sin la nota interna «Moneda: … fx spot» que salía en 119 fichas.
- El margen del gráfico de los informes es el mismo con que se escribieron; barras sin números encimados.

**ETFs, listas y calendario**
- **ETFs (`data/etfs_yahoo.py`, `analizar_dividendos`):** dividendo anual y rendimiento = lo pagado en los 12 meses que terminan en el último pago (los de Yahoo estaban viejos: SPY 5,66 y pagó 7,93; BITO 21,3 % y rinde 2,4 %); frecuencia por los días entre pagos (VWO figuraba semestral). «Dividendos Altos» no cuenta un reparto de una sola vez (`pago_unico`: EWY, SPXL).
- «Precio vs NAV» solo si las dos fechas coinciden. Descripción de IVV.
- Calendario del INDEC hasta junio de 2027 (los eventos de Argentina se terminaban el 21/12/2026).

**Celular y textos**
- Hueco vacío arriba en Mapa, Ideas, Evaluá tu Portfolio, Quiénes somos y las fichas; título tapado; letras cortadas en el mapa.
- Filtro de empresas: «Mínimo» y «Máximo» se leían cortados en pantallas de 1.440 y 1.100 puntos.
- «Datos al … (cierre)» cuando la bolsa está cerrada. Ayuda del PEG. «Pasó de 28 a 28». «Volver» repetido en Quiénes somos.

**Lo que no se ve**
- `actualizar_ticker.bat` pide el ticker (estaba fijo en BNY) y aplica las decisiones cargadas a mano. `bajar_fichas.bat` renueva lo viejo.
- Una bajada con Yahoo caído ya no borra directivos, agenda ni fotos.
- **Mediana propia (`fetcher._precios_mensuales`, `cache_seguro.conservar_medianas`):** si Yahoo no manda los precios viejos de una empresa, la app insiste y, si no hay caso, deja la mediana de la bajada anterior (hasta 45 días) y avisa por mail. Antes se quedaba sin mediana y la comparaba con la industria sin decir nada (Alphabet pasaba de «parece bien valuada» a «tendencia a sobrevalorada»).
- Paso 13 de `control_antes_de_publicar.py`: las cuentas de cada columna de la ficha cierran entre sí y cada fila tiene la misma definición en todos sus años (3.345 columnas). Encontró a XP, Nu e ICICI. Informa además qué empresas tienen los Estados Financieros un trimestre atrás porque Yahoo no cargó el último (31 el 24/12).
- Paso 12 de `control_antes_de_publicar.py`: el valor de la empresa (bolsa + deuda − caja) contra Stock Analysis, hoy y cada año (1.158 valores). Encontró a Honda y a Nebius. Los motivos escritos se verificaron con los informes (Harley-Davidson, PagSeguro, Harmony, HSBC).
- `control_antes_de_publicar.py`: pasos 7 (recortes), 8 (fechas), 9 (nivel de cada múltiplo contra Stock Analysis) y 10 (acciones contra la portada de la SEC). `control_coherencia.py`: el mismo dato en dos pantallas tiene que dar lo mismo, y el precio dividido la ganancia por acción de la ficha tiene que dar el P/E.
- Pruebas nuevas: `test_tabla_completa`, `test_fichas_todas` (arma las 322 fichas enteras), `test_ingresos_12m`, `test_12m_mezclados`, `test_lecturas_24dic`, `test_etfs_dividendos`, `test_renglones_vacios`, `test_deuda_e_intereses`, `test_cuentas_que_cierran`…

**Errores de datos corregidos después de publicar (27/12/2026; Guille: «error, ok, publicado»; misma versión)**
- **Ganancia por acción de 12 meses en 12 fichas:** Yahoo contesta dos números distintos según el momento, cruzados entre su ganancia por acción y su P/E, y se había guardado el que no es. Va el que confirma Stock Analysis (`yahoo_extra.eps_ttm_contra_resultado`): Nike 1,78 → 1,91, y entre 2 y 7 % en RTX, Baker Hughes, eBay, ConocoPhillips, Palantir, Target, Pitney Bowes, Sea, Sandisk, Twilio y Zoom. No cambió ningún puntaje, categoría ni Fair Value. En Nike, el dividendo es 86 % de la ganancia y no 92 %.
- **Pronósticos de los analistas al día en 344 empresas** (antes, 255), con sus dos cuentas por separado (contable y ajustada). El Score de Seguridad del Dividendo de GeoPark pasa de 8 a 17, siempre «Muy inseguro», porque ahora tiene pronóstico.
- **Control 14 corregido:** multiplicaba dos veces por las acciones del ADR cuando el pronóstico tenía su unidad guardada; ahora compara 290 empresas (antes, 239).

### v1.5.140 — Embraer corregida y control antes de publicar (Guille, 23/12/2026)
- Embraer: el P/E de hoy salía con la relación vieja de su ADR (9,6 en lugar de 38). El control queda fijo para todas las empresas.
- P/FCF de Cameco, Hims y Nokia revisado: el dato es correcto y queda como está.
- `control_antes_de_publicar.py`: compara la valoración con la SEC y con Stock Analysis; obligatorio antes de cada publicación.

### v1.5.139 — todas las empresas valoradas, fusiones y escisiones controladas (Guille, 23/12/2026)
- Honeywell, FedEx, DuPont e International Paper se comparan con su propia historia sin el negocio que separaron; Jumia pasa al valor estimado. Ya no queda ninguna de las 322 sin valoración.
- Control del valor en bolsa de cada año en las 322: corregidas las fusiones recientes (Kimberly-Clark, Sysco, Skyworks, GeoPark) y los años con acciones mal traídas (Cemex, Televisa y otras). Andina con su mediana corregida.
- Western Digital: el P/E de hoy sin la ganancia extraordinaria.
- Ficha: la referencia «de su industria/sector» muestra el número que usa la cuenta (Western Digital, GE).

### v1.5.138 — valoración de las empresas que pierden dinero y de las escisiones chicas (Guille, 22-23/12/2026)
- Empresas que pierden dinero: por ventas si pasan los filtros (RBLX, BA, XPEV, RKLB; ventas de más de 325 millones de dólares) y, si no, con un valor estimado que se renueva cada trimestre (19 empresas, entre ellas CRWV, MSTR y MRNA). Como máximo, un escalón de «Razonablemente Valuada». Cuando sus múltiplos vuelven a servir, pasan solas al método común.
- Leyenda debajo de la valoración con su causa: «Valoración poco confiable: la empresa pierde dinero», «…tiene poca historia» o «…escisión reciente».
- Escisiones: si la empresa conservó el 80 % o más del negocio, sigue con su propia historia (SPGI, UL, DHR, MMM).
- Sin P/E cuando el negocio pierde dinero. En la tabla, las que siguen sin valoración dicen «No Se Puede Valorar: Pierde Dinero».
- Ficha: el resultado operativo es el mismo con el que se calcula el EBITDA. Score de Seguridad del Dividendo: la ganancia limpia entra solo si cambia la categoría (Vodafone pasa a 38).

### v1.5.137 — valuación sin lo extraordinario y datos corregidos (Guille, 22/12/2026)
- Limpieza de lo extraordinario: en el P/E y el EV/EBITDA, los períodos en que lo que pasa una sola vez (cargos, juicios, ventas de activos, inversiones) pesa más de 25 % van con la ganancia limpia, en el dato de hoy y en los años de la mediana. TCOM queda como está. Con pérdida no hay P/E.
- Datos: capitalización de BSBR corregida, dividendos de SWKS (suspendido) y CAAP, Eni con la ganancia del negocio que sigue, exclusiones y medianas decididas en la revisión de múltiplos (HMC, XYZ, ARCO, STNE).
- El último renglón de las tablas de empresas y ETFs ya no se ve cortado.

### v1.5.136 — pantalla compacta en la compu (Guille, 22/12/2026)
- Opción C: cotizaciones, interruptor, buscador, filtro y Excel más chicos y renglones de la tabla más bajos, en empresas y en ETFs. En una pantalla de 1366 × 650 se ven 8 empresas enteras (antes 6) y 7 ETFs (antes 5). El celular no cambia.
- ETFs: columna Descripción más ancha, para que ocupe menos renglones.
- Botón «Evalúa tu Portfolio» ajustado al texto.

### v1.5.135 — cotizaciones: flecha y difuminado a los dos lados (Guille, 22/12/2026)
- Al correr las cotizaciones aparecen también a la izquierda la flecha (para volver) y el difuminado. El difuminado va solo del lado en que hay más para ver.
- Ninguna cotización queda tapada por la flecha (pasaba con el FTSE después del DAX) ni queda un casillero vacío al final: la barra se acomoda al ancho de la pantalla; si entran todas, no hay flechas.

### v1.5.134 — ETFs con la estética nueva y arreglo de la solapa Valuación (Guille, 22/12/2026)
- Error corregido: en 262 de las 322 empresas la solapa Valuación daba error y las que siguen quedaban sin contenido (el año venía como texto en un archivo y como número en otro). Una prueba dibuja ahora la solapa en todas las empresas.
- ETFs: la tabla y la página de cada ETF con la misma estética que las empresas (también en el celular); solapas con íconos, «Nuestro Análisis» y «Técnico».
- La solapa elegida se ilumina en el mismo celeste que el título elegido de la tabla. Las cotizaciones se difuminan antes de la flecha, y la flecha las corre.
- Tabla de empresas: puntitos de Valoración en progresión perfecta, títulos centrados y logo de Nokia visible.
- Modo oscuro: los gráficos de Estados Financieros y el de precio contra el negocio quedaban claros; ahora se ven oscuros.

### v1.5.133 — estética nueva de la tabla de empresas (Guille, 21/12/2026)
- Franja de arriba y cotizaciones como la pantalla de «Comenzar» (ya no negra), con «Evalúa tu Portfolio» en dorado.
- Tabla de empresas: Nro., Ticker y País en su columna, precio y capitalización sin signo, Valoración con línea fina y puntito de color (opción 2), Calidad de la Empresa y Seguridad del Dividendo con número y barrita celeste. El Dividend Yield queda para elegir en el Filtro. En el celular, tarjetas con la misma línea y el nombre de la categoría.
- Solapas de cada empresa con íconos: «Nuestro Análisis» y «Técnico». Letra Inter en toda la app.
- Modo oscuro propio en la tabla; en el resto se sigue invirtiendo el contenido, sin tocar la franja ni las cotizaciones.
- Pantalla de «Comenzar»: «Rent. Div.» y «Seg. Div.» centrados en la tabla de muestra.

### v1.5.132 — fondo del inicio en toda la app y tema al arrancar (Guille, 21/12/2026)
- El fondo del inicio (celeste arriba a la derecha y dorado abajo a la izquierda) pasa a toda la app, en el modo claro y en el oscuro. El fondo blanco grisáceo anterior queda reemplazado.
- Tema al arrancar (opción C): si la persona no eligió con la luna o el sol, según su dispositivo; si el dispositivo no informa nada, oscuro (antes claro).
- Une los cambios de la otra charla del 21/12 (AEG 2022, PAC 2025 y ganancia por acción).

### v1.5.131 — botón «Comenzar» del modo claro más luminoso (Guille, 21/12/2026)
- En el modo claro, el botón «Comenzar» pasa del dorado ocre a un dorado intermedio (opción C): luminoso como el del modo oscuro y un poco más hondo abajo para que se marque sobre el fondo claro; letra oscura igual. El modo oscuro no cambia.
- Incluye las decisiones de Guille del 21/12 sobre ventas (XP, AEG, NU) y los dos arreglos del control de ventas que se trabajaron en otra charla.

### v1.5.130 — el inicio llena la pantalla (Guille, 21/12/2026)
- En la compu, el bloque del inicio (texto y vista previa) se agranda o se achica según la pantalla para ocupar todo el alto libre debajo de la franja, sin pasarse del ancho; el logo y el toro quedan alineados con el bloque. En la versión anterior, en pantallas con escalado de Windows (por ejemplo 125 %) se achicaba de más y quedaba chato. En el celular no cambia.

### v1.5.129 — pantalla de inicio: todo entra en la pantalla, sin barra de cotizaciones y tabla de muestra más simple (Guille, 21/12/2026)
- Todo el inicio entra en la pantalla de la compu sin scroll: el bloque arranca 32 px debajo de la franja (antes 104 px), sin el espacio vacío que Streamlit agrega abajo; en pantallas bajas el texto y la vista previa se achican para entrar (desde 820 px de alto).
- Sin barra de cotizaciones en el inicio (la app ya no la baja ni la espera en esta pantalla; el resto de la app sigue igual).
- Tabla de muestra: solo el nombre de la empresa (sin ticker ni sector) y la Seguridad del Dividendo como cuadradito con el número en el color de su categoría, sin el nombre de la categoría (solo en el inicio).
- Celular de la vista previa: Dividendo y Seg. Div. centrados.

### v1.5.128 — pantalla de inicio nueva con los colores de Argentina; el tema arranca según el dispositivo (Guille, 21/12/2026)
- Estética nueva del inicio (maqueta aprobada el 20/12, lienzo «TodoCedears · Maqueta pantalla de inicio»): franja propia con logo, interruptor de tema y toro; barra de mercados con minigráficos del último mes en la oscura; título en 4 renglones, párrafo justificado, un solo botón; vista previa nítida (portfolio, tabla y celular); «Powered by Claude AI»; sin pie en esta pantalla.
- Colores de Argentina (Guille 21/12): «Cedears» celeste (oscura #74ACDF con brillo, clara celeste vivo sin brillo), «Comenzar» dorado con letra oscura, mensaje en celeste, resplandor celeste y dorado de fondo y franja celeste-blanca-celeste arriba.
- El tema (claro / oscuro) arranca según el celular o la compu si la persona no eligió; si no se puede saber, claro. Lo que elija con luna / sol queda guardado y manda (`ui/tema.py`).
- Pendiente: el modo oscuro del resto de la app (hoy invierte colores) y el fondo iluminado en todas las pantallas.

### v1.5.127 — ventas verdaderas desde Yahoo, red de seguridad de la SEC, Stock Analysis por ADR (13/12/2026)
- **19/12/2026 (noche), paquete de valuación:** capitalización de Stock Analysis cuando Yahoo no la trae + control con precio × acciones ÷ ADR (TX, KOF, LND); tabla de ADR corregida (AZN 1 desde 02/02/2026, MFG 0,2); control E2 de los múltiplos con registro de decisiones (`data/revision_e2.json`); escisiones (`data/escisiones.json`, 10 confirmadas): «Datos insuficientes por escisión reciente» y después referencia de respaldo; referencia de respaldo de PER y P/FCF = promedio de GuruFocus y Finviz por industria; alertas de EV/EBITDA solo en los grupos que lo usan y alertas repetidas una sola vez.
- **20/12/2026 (Guille):** BSBR con 2 acciones por ADR en la tabla (1 ADS = 1 unit = 1 común + 1 preferida) y, como Yahoo da su capitalización al doble, el score de dividendos usa la tabla cuando la cuenta con la capitalización no cierra (solo cambia BSBR: 10 → 46, payout 69,6 %); ING y SBS con sus dividendos por ejercicio (ING 46 con los 0,27 € de octubre de 2021 como extraordinario; SBS 52); la celda «Datos Insuficientes Por Escisión Reciente» con mayúscula en cada palabra; datos del 20/12 de la PC de Guille.

- **EBITDA de la app (Guille 14/12):** resultado operativo + depreciación y amortización, el mismo en la ficha, el score, el archivo y la valuación (EV/EBITDA de hoy con 4 trimestres y mediana histórica).
- **EV/EBITDA propio (Guille 15-16/12, `data/ev_ebitda.py`):** EBITDA con el resultado operativo **oficial** («as reported», opción C; 2A para las que lo tienen solo en la SEC; 3A: las que no lo presentan usan el de Yahoo), también en la ficha y en el score de dividendos; EV con la fórmula completa (deuda de la regla A, minoritaria, preferidas, caja + inversiones de corto plazo); **mediana de los últimos 5 años fiscales**, con el 5.º año (y los huecos de Yahoo) desde la SEC fila por fila solo si coincide con Yahoo (4A y 5A); sin deuda = cero; Stock Analysis ya no toca el EV/EBITDA; lo que no cierra va al mail de alertas. Lecturas corregidas: depreciación de Yahoo celda por celda (GOOGL) y deuda de la SEC año por año (Broadcom).
- **Extraordinarios y un solo resultado operativo (Guille 19/12):** si en un período el oficial se aleja más de 25 % del de Yahoo (un cargo o una ganancia de una sola vez), ese período va con el de Yahoo, con alerta (E1); la ficha, el score de dividendos y el archivo usan la misma familia que la valuación (B1), con aviso cuando cambia y el oficial de respaldo si a Yahoo le falta un período; la cobertura de intereses del score usa el mismo resultado operativo. Si la diferencia pasa el 25 % en 3 o más de los últimos 5 años, no es un extraordinario sino otra definición y la empresa entera va con el de Yahoo (Disney y 12 más).
- **Ganancia por acción anual:** la de Stock Analysis entra «a confirmar con la SEC» si no cierra con el resultado de los accionistas comunes ÷ acciones; solo se descarta un error grosero (el doble o signo distinto).
- **Ventas («Total Revenue»)**: el diagnóstico del 13/12 (`diagnostico_ventas.py`/`.bat`) confirmó que yfinance 1.7.0 ya no trae la fila «Total
  Revenue» en ninguna empresa, solo «Operating Revenue», que en muchas es otro número (PM 93.859 con impuestos al tabaco en lugar de 40.648; NIO
  76.884 solo autos en lugar de 87.488; Visa antes de incentivos; aerolíneas solo pasajes). Ahora ventas = utilidad bruta + costo de ventas de
  Yahoo, que da exacto el «Total Revenue» de la página de Yahoo (`ingresos_desde_bruta` en data/yahoo_extra.py; coincide con Stock Analysis en
  102 de los 103 parches del 13/12). Si «Total Revenue» vuelve, manda esa fila; sin utilidad bruta (bancos, aseguradoras) queda lo de antes, con
  el control de ventas. Corrige también la columna de 12 meses (PM 96.349 → 43.138) y unas 69 empresas con diferencias chicas (META, AMGN, MCD…).
- **Control contra Stock Analysis en todos los años (Guille 13/12: «para que el dato sirva tiene que coincidir con Stock Analysis»)**: aunque el año
  no haya cambiado contra el archivo, si se separa más de 5 % de Stock Analysis → parche de Stock Analysis + mail + SEC. En los bancos Stock
  Analysis da las ventas ya restadas las provisiones por incobrables: se suman de vuelta para comparar (BAC 2025: 107.422 + 5.675 = 113.097, igual
  que el informe del banco y la página de Yahoo). La columna de 12 meses no se compara (Stock Analysis la corta en otro trimestre).
- **Márgenes** recalculados después de corregir las ventas (`calcular_ratios`, separado de `analizar_estados`; lo llaman bajar_paquetes_yahoo.py
  y bajar_sec.py).
- **Red de seguridad de 5 % (Guille 13/12)**: si la SEC no coincide con Yahoo ni con Stock Analysis, se toma como error de lectura de la SEC,
  queda Stock Analysis y va alerta (`RED` en data/control_ventas.py; antes quedaba la SEC: NIO 2022/2023 quedó en 122,7 y 167,2 millones). Los casos
  viejos pasan solos al leer el registro (`aplicar_red`). Un caso resuelto se cierra si Yahoo y Stock Analysis vuelven a coincidir (Altria pasa a
  ventas sin impuestos, como la página de Yahoo: 20.139 millones en 2025). El rótulo «parche hasta la SEC» se actualiza al confirmarse.
- **Stock Analysis por ADR (Guille 13/12: «PERFECTO»)**: si su ganancia sin multiplicar cierra con la de Yahoo y multiplicada por la tabla no,
  ya viene por ADR (BABA, BIDU, PDD, JD, KOF) (`unidad_sa`).
- Alertas: ya no se avisan las ganancias de 12 meses que salieron bien (eran 34 de las 66 del 13/12). Acciones diluidas de bancos y REIT de Stock
  Analysis con el rótulo «Diluted Shares Outstanding».
- **Las 3 capas de control (Guille 13/12: «vamos por las 3 capas, metele nomás»)**, `data/control_filas.py`:
  capa 1 = detector de reemplazos (qué fila de Yahoo se usó para cada rótulo queda en `estados["claves"]`; si cambia o una fila deja de venir →
  alerta, y la fila que falta queda con el último dato bueno); capa 2 = un año guardado que cambia más de 5 % → queda lo guardado + alerta
  (sin las ventas, que tienen su control, y sin diferencias de menos de 0,5 % de las ventas del año); capa 3 = medición contra Stock Analysis
  de las filas clave (`FILAS_SA`, `fetch_estados_sa`: resultado operativo, neto, EBITDA, intereses, caja, deuda total, flujo operativo, CAPEX,
  dividendos pagados), sin cambiar datos: informe en `data/medicion_sa.json` y en resultados_paquetes_yahoo.txt, para decidir con Guille cómo
  se enciende cada fila. Hallazgo al simular con el archivo: el EBITDA cambió más de 5 % en unas 200 empresas entre el 24/11 y el 08/12
  (ABBV 2025 17.629 → 22.703); `diagnostico_filas.py`/`.bat` muestra qué filas de Yahoo llegan hoy.
- Pruebas: `tests/test_v15127_ventas_yahoo.py`, `tests/test_v15127_capas.py`; `tests/test_v15125_ventas.py` con la red de seguridad.

### v1.5.126 — software maduro con historia de ganancias; STNE, PAGS y XYZ en Pagos y datos (Guille, 13/12/2026)
- **Software maduro** = P/E de 12 meses positivo y menor que 40 **y** resultado neto positivo en al menos 3 de los últimos 5 años fiscales
  (`SOFTWARE_ANIOS_GANANCIA` 3, `SOFTWARE_ANIOS_MIRADOS` 5 en config/sectors.py; `_anios_con_ganancia` en scoring/engine.py lee
  data/historico/estados.json; un año sin dato no suma). Guille eligió la opción 1 (resultado neto, «lo más simple») entre neto, operativo o cualquiera
  de los dos, y aceptó que MSTR salga del software maduro. Quedan en maduro: MSFT, ORCL, SAP, CRM, ADBE, VRSN y ZM; TWLO, PATH y MSTR pasan a alto
  crecimiento (TWLO: Fair Value 174,54 → 196,41, de «razonablemente valuada» a «moderadamente infravalorada»; PATH 17,18 → 14,37 sin cambiar de
  categoría; MSTR igual).
- **STNE, PAGS y XYZ** pasan a Pagos y datos también en pantalla (TICKER_UNIVERSE; el 04/11/2026 habían ido a Software y nube). Su categoría y su
  Fair Value no cambian (por dentro ya eran Pagos y datos desde la v1.5.124).
- Cache del 13/12 vuelto a puntuar y foto de diciembre rehecha. Pruebas: `tests/test_v15124_multiplos_nuevos.py`, `tests/test_v1526_tanda2.py`.

### v1.5.125 — fuentes nuevas: tabla de ADR, Stock Analysis, controles de ventas y dividendo, alertas por mail (Guille, 13/12/2026)
- **Tabla fija de ADR** (`data/adr_relaciones.json`, `data/adr.py`): acciones por ADR de 56 empresas con su fuente (20-F en la SEC o comunicado; Embraer 4 → 1 desde el 16/11/2026). Pendientes de confirmar: AKO-B, BAK, DEO, GGB, HMY, ING, KEP, NOK, PHG. La cuenta con Yahoo queda como control: si no cierra, no se usa y va el alerta con los números.
- **Stock Analysis** (Yahoo dejó de dar la ganancia por acción y las acciones diluidas): acciones diluidas de 12 meses y de cada año, y ganancia por acción de cada año (juntas), donde Yahoo no trae nada (`completar_por_accion_sa`); fuente marcada en el archivo.
- **Último dato bueno**: lo que no se resuelve en una bajada se toma de la anterior, con alerta (`ultimo_dato_bueno`).
- **Control de ventas** (`data/control_ventas.py`, registro `data/parches_datos.json`): Yahoo cambia más de 5 % un año guardado → Stock Analysis; si coincide, se apaga; si no, parche + mail y la SEC (bajar_sec.bat) confirma o desestima (sin SEC → Yahoo).
- **Control del dividendo anual** (`data/control_dividendo.py`, en generar_cache): dividendo ÷ precio contra el rendimiento que publica Yahoo; más de medio punto → Stock Analysis (o último dato bueno) + mail.
- **Alertas** en `data/alertas_datos.json` (`data/alertas_datos.py`); tarea programada «Alertas de datos TodoCedears (mail diario)», 8:37, solo manda mail si hay algo nuevo.
- Pruebas: `tests/test_v15125_adr_sa.py`, `tests/test_v15125_ventas.py`, `tests/test_v15125_dividendo.py`.

### v1.5.124 — múltiplos nuevos para la valuación (Guille, 13/12/2026)
Decisión de Guille del 13/12/2026: queda la referencia actual (historia propia de cada empresa) y se adoptan los múltiplos nuevos y las correcciones
(pruebas de error de precio con las 323 empresas, Damodaran y Dorsey; simulación revisada empresa por empresa en la planilla «Simulación múltiplos nuevos»).
- **Pesos nuevos** (`SECTOR_CONFIG` en config/sectors.py): Bancos P/E 45 · P/B 35 · dividendo 20; Seguros, brokers y gestoras P/E 60 · P/B 20 · dividendo 20;
  Pagos y datos P/E 50 · P/FCF 50; REITs P/FFO 50 · P/AFFO 30 · dividendo 20; Utilities P/E 50 · EV/EBITDA 30 · dividendo 20; Consumo Básico P/E 40 ·
  P/FCF 30 · dividendo 30; Minoristas EV/EBITDA 60 · P/E 40; Consumo Discrecional P/E 50 · P/FCF 25 · EV/EBITDA 25; Industrial P/E 45 · EV/EBITDA 30 ·
  P/FCF 25; Materiales EV/EBITDA 40 · P/E 35 · P/FCF 25; Energía P/FCF 35 · P/E 35 · P/B 30; Salud P/E 50 · EV/EBITDA 30 · P/FCF 20; Semiconductores
  EV/EBITDA 35 · P/FCF 35 · P/E 30; Hardware y servicios TI EV/EBITDA 40 · P/E 30 · P/FCF 30; Software maduro P/FCF 40 · P/E 30 · PEG 30; Software de alto
  crecimiento P/FCF 50 · P/E 50; Comunicación P/E 35 · PEG 35 · EV/EBITDA 30; Telecomunicaciones P/FCF 40 · P/E 30 · EV/EBITDA 30. Siguen las
  sustituciones de la v1.2.50 (EV/Ventas por P/S, rendimiento total por dividendo cuando hay dato).
- **Grupos de valuación por dentro** (`grupo_valuacion`, columna `grupo_valuacion` del cache; en pantalla siguen los grupos de siempre, columna `sector`,
  decisión de Guille): Bancos y seguros → Bancos (industria de Yahoo «Banks…») / Seguros, brokers y gestoras; Consumo Discrecional → Minoristas
  («Retail» o «Stores») / Consumo Discrecional; Software y nube → Software maduro (P/E de 12 meses positivo y menor que 40, `SOFTWARE_PER_MADURO`) /
  Software de alto crecimiento; STNE, PAGS y XYZ → Pagos y datos (`A_PAGOS_Y_DATOS`).
- **Dividendo solo si es seguro** (`DIVIDENDO_SOLO_SI_SEGURO`): en las que pagan dividendo y su Score de Seguridad del Dividendo no es Seguro ni Muy
  seguro, el dividendo y el rendimiento total salen del puntaje y del Fair Value (marca `sin_dividendo_seguridad`; 79 empresas con el archivo del
  12/12). El dato sigue en la tabla. Las que no pagan dividendo conservan el rendimiento total (recompras).
- La deuda neta en los múltiplos con EV y el promedio solo con los métodos válidos ya estaban desde la v1.2.50.
- Cache del 13/12 vuelto a puntuar (`rescorar_cache.py`): cambian de categoría 100 de 323 (igual que la simulación: 0 diferencias de categoría y de
  Fair Value); foto de diciembre rehecha. Con los métodos nuevos, 55 empresas usan alguna referencia de respaldo (antes 52).
- Prueba: `tests/test_v15124_multiplos_nuevos.py`.

### v1.5.123 — generar_cache vuelve a actualizar las empresas (13/12/2026)
- **Error encontrado:** desde la v1.5.43, `fetch_all_tickers_seguro` decidía si una empresa se había bajado bien mirando el campo `precio`, pero la bajada lo guarda como `precio_actual`. Resultado: TODAS las empresas se tomaban como vacías («sin precio» en la ventana) y se les volvía a poner el dato anterior. El cache quedó congelado con los datos del 05-08/11/2026 (corrida del 13/12: las 323 empresas idénticas al cache del 09/11).
- **Arreglo:** `_tiene_precio` (acepta `precio_actual` y `precio`) en `data/fetcher.py`. Prueba `tests/test_v15123_cache_fresco.py` (falla sin el arreglo).
- Datos de la PC de Guille del 13/12/2026: `data/multiplos_anuales.json` (321 de 323; AKO-B 404, SPCX sin tabla).
- **`data/paquetes_yahoo.json` del 13/12 NO se subió:** Yahoo ya no trae «Acciones promedio (diluidas)» y con ese archivo fallan 4 pruebas (gráficos por acción de la ficha, crecimiento de EPS en Competidores, payout futuro de KOF). Queda el anterior hasta que la charla de las fuentes nuevas (etapa 2 de la v1.5.122) complete esos datos desde la SEC / Stock Analysis.
- Cache nuevo del 13/12/2026 15:35, corrido con esta versión: 322 de 323 empresas con datos del día (NGG quedó con su dato anterior). Copia en `data/historial/cache_2026-12-13.json` y foto del mes en `data/historico/fotos/2026-12.json` (armada con el mismo cálculo de generar_cache). `tests/test_v1554_referencias.py`: 52 empresas con respaldo del sector (eran 51 con el cache del 09/11).

### v1.5.122 — Ganancia por acción de 12 meses con las fuentes nuevas (Guille, 12/12/2026)
- Yahoo dejó de traer la ganancia por acción en los estados (08/12). La de 12 meses sale ahora del resumen de Yahoo en las empresas que presentan en dólares (es el mismo número de antes), y de Stock Analysis en las que presentan en otra moneda (por acción común × acciones por ADR, en su moneda). Cada dato queda con su fuente marcada en `data/paquetes_yahoo.json` (no en pantalla).
- `bajar_paquetes_yahoo.bat` informa al final cuántas salieron de cada fuente y cuáles quedaron sin dato.
- Orden de fuentes de Guille (12/12/2026): Yahoo → SEC → Stock Analysis; la ganancia por acción de cada año suma la cuenta como último recurso (próximas etapas).

### v1.5.121 — Foto de la pantalla de inicio con el score de dividendos (Guille, 12/12/2026)
- La vista previa de inicio (foto fija, desenfocada) pasa a los datos del 09/11/2026 y suma la columna «Seg. Div.» con la cajita del Score de Seguridad del Dividendo: Microsoft 99, Alphabet 90 y Coca-Cola 79. En el celular la columna Dividendo se sigue ocultando y queda «Seg. Div.».
- `diagnostico_eps2.bat`: revisa en qué otra parte de Yahoo sigue estando la ganancia por acción (no cambia nada de la app; genera `diagnostico_eps2.txt`).

### v1.5.120 — Leyenda del Score de Seguridad del Dividendo (Guille, 12/12/2026)
- Ficha, solapa Dividendos: debajo de la barra, «Lo que lo protege» y «Lo que lo pone en riesgo» en Límite, Seguro y Muy seguro; en Inseguro y Muy inseguro, solo «Lo que lo pone en riesgo». Explican por qué el dividendo está en esa categoría, sin puntos ni pesos.
- Primero lo que más pesa, 2 cosas por renglón. Si no hay nada en riesgo: «Nada relevante con los datos de hoy.» Si ya dice que recortó el dividendo, no se agrega que lleva pocos años subiéndolo.
- Frases de riesgo de cada categoría (debajo del título, en color): Muy elevado / Elevado / Moderado / Poco / Muy poco riesgo de recorte.
- Los textos los arma `data/score_dividendo.leyenda` y los guarda `calibrar_dividendo.bat` en `data/score_dividendo.json` junto con el puntaje.

### v1.5.119 — Score de Seguridad del Dividendo en pantalla (Guille, 08/12/2026)
- Tabla principal: columna «Seguridad del Dividendo» al final, después del Puntaje de calidad, con la caja de la maqueta del 10/11/2026 en chico (número arriba y categoría abajo, en su color). Las que no pagan dividendo o no se pueden clasificar llevan un guion. Se ordena tocando el título y se filtra por categoría en el Filtro. También va al Excel.
- Ficha, solapa Dividendos: recuadro «Score de Seguridad del Dividendo» con la caja grande, la frase de riesgo y la barra de 5 tramos con la flechita. Si no paga dividendo no va nada; si paga y no se puede clasificar, caja gris con un guion y «No clasificable». La conclusión de abajo espera que Guille apruebe las frases.
- Categorías: 0-19 Muy inseguro · 20-39 Inseguro · 40-59 Límite · 60-79 Seguro · 80-100 Muy seguro.
- Los puntajes salen de `data/score_dividendo.json`, que escribe `calibrar_dividendo.bat` (versión 4.0 de todas las empresas que pagan dividendo, con las estimaciones guardadas por `bajar_estimaciones.bat`). Orden en la PC: los .bat de datos → `bajar_estimaciones.bat` (trimestral) → `calibrar_dividendo.bat`.
- Datos del 08/12/2026: Yahoo dejó de traer la ganancia por acción diluida y las acciones promedio; por decisión de Guille se combinó el paquete nuevo con esas dos filas del 24/11 (YELP, que vino sin estados, queda con el paquete del 24/11). `diagnostico_eps.bat` muestra qué filas trae hoy Yahoo, para arreglar la bajada.

### v1.5.118 — Score de Seguridad del Dividendo: Versión 4.0 del Método final (07/12/2026)
- La versión 4.0 (cierre metodológico del 07/12/2026) pasa a ser el cálculo principal del score (scoring/dividendo_v4.py); la versión 3 queda guardada para comparar. Programación autorizada por Guille el 07/12/2026.
- Registro de correcciones y datos cargados a mano con fuente (data/registro_dividendos.json): historiales de Coca-Cola FEMSA, FEMSA, América Móvil, Aeropuerto del Pacífico, HDFC, Itaú y Bradesco (opción C), Honda por ejercicio, Equinor y Diageo; pagos de Broadcom, TotalEnergies, Rio Tinto y Sony; Vistra, TJX y Ross; recorte en curso de Honeywell; calificaciones de Travelers, AIG e Interactive Brokers; ganancias retenidas de J&J y TotalEnergies.
- Financieras propias con el resultado del negocio industrial con cargos especiales (GM, Ford, Caterpillar, IBM, Harley-Davidson, Honda y Toyota). Wells Fargo: CET1 10,03 % del 10-Q.
- Alertas privadas en data/alertas_dividendo.json (las arma calibrar_dividendo.py). El score sigue sin pantalla.
- Para el EBITDA = resultado operativo + amortizaciones hay que correr bajar_paquetes_yahoo.bat (fila nueva); para guardar la moneda de las estimaciones, bajar_estimaciones.bat.
- 08/12/2026 (Guille): requisito de CET1 de HSBC, Barclays, Lloyds, Santander, BBVA, MUFG, Mizuho, Nomura, KB, HDFC, Itaú, Bradesco y Santander Brasil, con su fuente; XP queda No clasificable (no publica el requisito de su CET1 de grupo).
- Dividendos pagados de 12 meses cargados a mano con fuente (Carnival, Coeur y Gold Fields, esta solo lo pagado a sus accionistas): se usan solo si Yahoo no trae el dato; vencen a los 200 días y los renueva la tarea trimestral.
- Utilities sin FFO ÷ Deuda publicado (Constellation, KEPCO, Sabesp, Vistra): la cuenta de la app, flujo operativo ÷ deuda total del mismo período.
- Empresas que volvieron a pagar después de más de 3 años sin pagos (Carnival, Coeur): historia nueva desde el año en curso, como dice el método.
- Reglas confirmadas por Guille: extraordinario a 1,5 veces del pago habitual, 25 % de tolerancia en las acciones por ADR, estimaciones de analistas a no más de 3 veces (duda entre 1,2 y 1,25 veces) y alerta privada si la deuda total no cierra al 1 % con corto + largo plazo.
- Con esto tienen puntaje 225 de las 227 que pagan dividendo (quedan XP, sin requisito, y CAAP, sin historial de pagos).

### v1.5.117 — Score de Seguridad del Dividendo: categorías, techo y frenos nuevos (07/12/2026)
- Categorías del score (Guille, 07/12/2026): 0-19, 20-39, 40-59, 60-79 y 80-100 (`CATEGORIAS` en `scoring/dividendo.py` y `scoring/dividendo_v1.py`). Las de Simply Safe Dividends (0-20, 21-40, 41-60, 61-80, 81-100) quedan solo para comparar (`CATEGORIAS_SSD`, `categoria_ssd`).
- Versión 3 del score: techo de 79 (antes 80) y frenos de 19 (pérdida, cobertura letal; antes 20) y 39 (antes 40), para que cada tope siga dejando a la empresa en la misma categoría (`TECHO`, `FRENO`, `FRENO_TRAMPA`). Las versiones 1 y 2 quedan como estaban.
- El score sigue sin pantalla. El resto de la versión 4.0 del método (cierre del 07/12/2026) no está programado: espera la autorización de Guille.

### v1.5.116 — Evalúa tu Portfolio: Renta Fija y Argentina en las Conclusiones (07/12/2026)
- Plazo largo de la Renta Fija en un solo punto (M2): «Considerar sumar bonos u ONs de plazos más cortos… **Por qué:** la mayor parte de tu Renta Fija es de plazo largo (vencimientos a más de 5 años)…».
- Ajuste de Argentina solo si las acciones argentinas superan el 20% de la Renta Variable (también junto al de Estados Unidos): «Ir llevando parte de lo invertido en Argentina hacia otros países desarrollados (Estados Unidos, Europa, Japón, Canadá)…». Con Argentina alta por bonos y ONs no sale; la observación de Diversificación Geográfica queda como estaba.
- Renta Fija argentina de más del 20% de la Renta Fija: primer ajuste de la Renta Fija, «Si tenés la opción, considerar derivar parte de tu Renta Fija argentina hacia bonos soberanos y corporativos con grado de inversión (por ejemplo, del Tesoro de Estados Unidos o de empresas grandes de países desarrollados)…».

### v1.5.115 — Evalúa tu Portfolio: auditorías de Silvana, Federico y Griselda (07/12/2026)
- Diversificación sectorial: nota debajo de la de Morningstar con los ETFs amplios de la cartera: «Los ETFs amplios (como IEUR, VEA…) no se consideran para el cálculo de la diversificación sectorial.» Sin tortas de sectores, versión corta «…como especificamos anteriormente…».
- Notas numeradas de corrido en todo el informe (Nota 1, Nota 2…), en pantalla y en el PDF.
- Renta Fija de plazo largo también en las Conclusiones, dos puntos seguidos (textos aprobados): «**La mayor parte de tu Renta Fija es de plazo largo**…» y «Considerar sumar bonos u ONs de plazos más cortos…».
- Conclusiones: lo positivo primero y los ajustes en el orden de la devolución (Estructura y Renta Fija, Geografía, Sectores, Posiciones, Liquidez, Beta); el de ETFs apalancados, inversos o de volatilidad al final; la frase queda «…esto es lo que vemos:».
- Liquidez (L1): de 0,1% a 0,4%, «Tenés apenas X de liquidez…»; «No tenés liquidez cargada» solo con 0,0%.
- Criptoactivos (C1): con 0% y la referencia los incluye, entran en «Aumentar progresivamente la ponderación de…», igual que el Oro.
- ONs por emisor (R2): con el 50% o más de las ONs en un mismo emisor (también con una sola ON), observación en Estructura y ajuste «Considerar sumar Obligaciones Negociables de otros emisores…»; va junto con el de sector si saltan los dos.
- Ponderación (P2): «Ir acercando de a poco la ponderación de…» sale también cuando falta otra clase (antes solo si no faltaba nada).

### v1.5.114 — Noticias: separación entre la rayita de color y el título (07/12/2026)
- En pantallas de poca altura (760 píxeles o menos), las notas del panel de Noticias tenían el título pegado a la rayita de color: ahora hay 8 píxeles de separación (opción «separación chica» elegida por Guille). En pantallas más altas sigue en 12 píxeles, como antes.

### v1.5.113 — Evalúa tu Portfolio: advertencia por ETFs apalancados, inversos y de volatilidad (07/12/2026)
- Textos y regla de Guille: con cualquier monto, al final de «Estructura de tu cartera» va «Tenés ETFs apalancados (…). Estos productos buscan multiplicar el resultado del día del índice en cuestión…» y, si hay inversos, su frase aparte («…buscan dar el resultado opuesto al del día…»). Con VXX (categoría Volatilidad), texto «corto» elegido por Guille: «Tenés ETFs de volatilidad (VXX). Estos productos siguen contratos de futuros sobre el índice de volatilidad (VIX) que van renovando todo el tiempo…». Las advertencias van justo antes de la «Nota» de la cartera de referencia.
- Primer ajuste de las Conclusiones: «Considerar si los ETFs apalancados, inversos o de volatilidad (…) siguen teniendo sentido (siempre los tres tipos, Guille) en tu cartera de largo plazo. Por qué: se recalculan todos los días y están pensados para plazos cortos.»

### v1.5.112 — Evalúa tu Portfolio: temáticos en la frase de exposición indirecta (07/12/2026)
- Opción B de Guille: temáticos y de minería se nombran solo si su composición en Yahoo tiene el sector que falta, y la frase dice a cuál expone: «…los ETFs amplios como SPY, VEA y QQQ te exponen en forma indirecta a los dos, e ITA, a Industria.» (aprobada). Con un solo sector que falta, misma lista de mayor a menor peso. Dos temáticos de sectores distintos: «…a los dos, ITA, a Industria, y XOP, a Energía.» (aprobada). Los apalancados no se nombran.
- Sin ETFs de mercado amplio, frase adaptada: «Si bien no tenés exposición directa, ITA te expone en forma indirecta a Industria.»

### v1.5.111 — Evalúa tu Portfolio: exposición indirecta a los sectores que faltan (07/12/2026)
- Texto de Guille, después de «De los 11 sectores, los únicos que no tenés son…»: «Si bien no tenés exposición directa, los ETFs amplios como SPY, VEA… te exponen en forma indirecta.» Se nombran todos los ETFs de mercado amplio de la cartera (categorías USA, Internacionales no USA e Internacionales con USA), de mayor a menor peso. El ajuste «Considerar sumar empresas o ETFs del sector…» se queda. Temáticos, minería y apalancados no se nombran (pendiente de Guille).

### v1.5.110 — Evalúa tu Portfolio: pasos que se habilitan, un decimal y ETFs de desarrollados (07/12/2026)
- Pasos 2, 3 y 4: grises y bloqueados hasta que el paso anterior está completo (1: edad y perfil; 2: archivo y moneda; 3: tabla sin el recuadro rojo). Decisión de Guille.
- Porcentajes de la cartera con un decimal en todo (tarjetas, tortas, textos y liquidez); las partes suman 100,0% (mayor resto en décimas; lo que existe nunca figura 0,0%). Decisión de Guille. Las reglas fijas (2 a 5%, 10 a 20%…) y la cartera de referencia siguen en enteros.
- Tabla del paso 3: VEA y EFA «Desarrollados No USA» (EFA «… No Canadá»), IEUR y EZU «Europa», BBAX «Desarrollados Asia Pacífico No Japón» (`ZONA_ETF`). El análisis no cambia.

### v1.5.109 — Evalúa tu Portfolio: lista de ONs y bonos argentinos de Guille (06/12/2026)
- `data/rf_argentina.json`: 645 tickers (577 de ONs, 30 soberanos, 26 de provincias y ciudades, 12 BOPREAL) copiados por Guille de Club FCI, con vencimiento y, en las ONs, emisor y sector GICS. Se arma con `data/referencias/armar_rf_argentina.py` desde los textos de `data/referencias/rf_argentina_2026-12-06/`.
- La lista manda sobre las reglas por letras: AES Argentina (AEC2O, AEC3O) ya no se toma como Aeropuertos; ONs de Supervielle (BPC…) y Promedon (PBS…) son ONs; 22 tickers de soberanos, provincias y BOPREAL que no se reconocían ahora sí.
- Si el resumen del broker no trae la fecha de vencimiento, se usa la de la lista (para la Renta Fija de plazo largo y los vencimientos próximos).
- Sectores de Guille (06/12): PCR y PCR / Luz de Tres Picos = Materiales Básicos; Mirgor y Havanna = Consumo Discrecional; Fiplasto = Industria; MSU S.A., Inversora Juramento y Vitalcan = Consumo Básico; Futuros y Opciones = Finanzas. Sin sector (decisión de Guille): Tango Energy, Energy Solar 360, DQD, Gente de la Pampa, Hijos de Salvador Muñoz.

### v1.5.108 — Evalúa tu Portfolio: Renta Fija de plazo largo, Capex y Cresud (05/12/2026)
- Observación de Renta Fija de plazo largo (regla de Guille): si los bonos de gobierno y las ONs con vencimiento en más de 5 años (solo los que tienen la fecha registrada en el resumen del broker) superan el 50% de la Renta Fija, en Estructura va `RF_LARGO_TXT`, sin porcentajes y sin ajuste en las conclusiones.
- Emisores: Capex (CA) = Energía; Cresud (CS) = Industria (conglomerado). La acción CRES también pasa a Industria.

### v1.5.107 — Evalúa tu Portfolio: atomización, SCHD y renta fija argentina (05/12/2026)
- Atomización (decisión de Guille): con más de 40 posiciones de Renta Variable (empresas + ETFs) se avisa en «Diversificación sectorial (detalle GICS)» y se suma el ajuste «Considerar agrupar las posiciones más chicas en menos instrumentos». Reemplaza el ajuste viejo de más de 45 empresas. «Invertís en ETFs» queda como estaba.
- SCHD (Schwab U.S. Dividend Equity ETF) se reconoce como ETF de USA solo en la evaluación (`ETFS_EVALUACION`); no entra en la tabla de ETFs.
- Emisores de ONs del informe de renta fija de Inviu: Arcor, Mastellone, San Miguel (Consumo Básico), Loma Negra, Aluar (Materiales Básicos), Central Puerto, CT Barragán (Servicios Públicos), Banco Hipotecario, Banco Macro (Finanzas), AA2000 (AR) y CLISA (Industria). Capex y Cresud quedan sin sector hasta que decida Guille.
- Renta Fija Argentina: BOPREAL en dólares (BPA7D…, BPJ5D, BPY6D), bonos de provincias y ciudades, Globales en euros (GE), Bonte (TO26) y letras dólar linked (D16E6). Antes algunos se tomaban como ONs.

### v1.5.106 — Evalúa tu Portfolio: Generación Mediterránea y especies con sufijo (05/12/2026)
- Emisor de ONs MR = Generación Mediterránea (grupo Albanesi), Servicios Públicos.
- Tickers con sufijo de especie (Balanz: «AAPL.E») se reconocen como la empresa o el ETF sin el sufijo, solo si sin él es uno conocido («BA.C» sigue siendo Bank of America).

### v1.5.105 — Evalúa tu Portfolio: emisores de ONs (05/12/2026)
- Se suman a la tabla de emisores de ONs, verificados en el resumen de Balanz: Pan American Energy (PN, Energía), Edenor (DN, Servicios Públicos) y MSU Energy (RU, Servicios Públicos).

### v1.5.104 — Evalúa tu Portfolio: redondeo de la Liquidez y fondos de corto plazo (05/12/2026)
- Las partes de la liquidez («Esa liquidez está en…») suman exactamente el total que se muestra (mismo método que las tortas).
- Fondos de Balanz con «corto plazo» en el nombre (BCAHA, ESTRA1A) = Renta Fija de corto plazo de Argentina.

### v1.5.103 — Evalúa tu Portfolio: respuestas de Guille al análisis 5 (05/12/2026)
- Con poco ubicado por sector, texto de Guille: «La mayor parte de tu Renta Variable está en ETFs amplios, que ya vienen diversificados entre sectores. El resto de tus posiciones (acciones sueltas y ETFs de un solo sector) son apenas el X% de tu Renta Variable: sacar conclusiones de sectores con una parte tan chica daría una idea equivocada de cómo está ponderada tu cartera.»
- SMH cuenta como Tecnología.
- Fondos «Ahorro corto plazo» (BCAHA de Balanz): Renta Fija de corto plazo de Argentina, no liquidez.

### v1.5.102 — Evalúa tu Portfolio: respuestas de Guille y lectura de INVIU (05/12/2026)
- Con menos del 25% de la Renta Variable ubicado por sector: sin tortas de sectores (Guille: «no corresponde»).
- Carteras con acciones y ETFs sectoriales: «**Tus empresas y ETFs están muy bien repartidos** entre los supersectores» (texto de Guille).
- Beta bajo con perfil Agresivo: «Según el objetivo para tu edad y perfil de riesgo, es un dato para tener en cuenta.» (antes «Para un perfil Agresivo, que busca más crecimiento…», chocaba con el Objetivo por edad).
- Lectura del Excel de **Tenencias de INVIU**: sus montos son fórmulas sin el resultado guardado; ahora se calculan como lo hace INVIU (cantidad × precio, TC MEP/CCL del archivo). Efectivo, bonos, ONs (vienen mezcladas con los bonos) con su vencimiento, y CEDEARs.

### v1.5.101 — Evalúa tu Portfolio: respuestas de Guille a los análisis 3 y 4 (05/12/2026)
- «Sin ubicar»: «Si nos indicás el país en el paso 3 («Esto es lo que leímos»), lo afinamos.» (antes hablaba de la columna País del Excel aunque se subiera un PDF).
- XME cuenta como Materiales Básicos y URA como Energía en Diversificación Sectorial. XME figura con país Estados Unidos (era lo que quedaba «Sin ubicar» en la cartera de Mario).
- Sector que falta: con 3 o más ETFs sectoriales y 1 o 2 de los 11 sectores sin ninguna posición: «De los 11 sectores, el único que no tenés es **Materiales Básicos**.» y el ajuste «Considerar sumar empresas o ETFs del sector Materiales Básicos. **Por qué:** así tu Renta Variable abarca todos los sectores de la economía.»
- Corea del Sur sigue en Emergentes (decisión de Guille).

### v1.5.100 — Evalúa tu Portfolio: respuestas de Guille al análisis 2 (05/12/2026)
- Con solo ETFs (sin acciones sueltas): «**Tus empresas (vía ETFs) están muy bien repartidas** entre los supersectores» (texto de Guille), en Sectores y en Conclusiones.
- Quedan como están (decisión de Guille): textos de la v1.5.98, sin aviso de plazo largo de la Renta Fija, sin aviso de saldos negativos en pesos.

### v1.5.99 — Evalúa tu Portfolio: correcciones de Guille al análisis 1 (05/12/2026)
- Se sacó la frase «Este punto mira tus empresas y tus ETFs de un solo sector…» (Guille no la pidió).
- Si lo que se puede ubicar por sector es menos del 25% de la Renta Variable, no hay conclusiones de sectores y va el texto de Guille: «La mayor parte de tu Renta Variable está en ETFs amplios, que ya vienen diversificados entre sectores. El resto de tus posiciones son escasas para sacar conclusiones relevantes.»
- ETFs repetidos: queda como estaba (sin aviso).

### v1.5.98 — Evalúa tu Portfolio: análisis 1 de Guille (cartera de Balanz, 05/12/2026)
- **Diversificación Sectorial (error):** los ETFs de un solo sector (XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY) cuentan como su sector (decisión de Guille: opción A). Antes solo contaban las acciones sueltas: con 2 acciones y 11 ETFs sectoriales daba 68% Cíclico y pedía sumar defensivas cuando la cartera ya tenía 45% Defensivo.
- **Renta Fija:** aviso cuando las ONs se concentran en un sector (50% o más de lo que hay en ONs; emisor por las 2 primeras letras del ticker de BYMA, solo códigos verificados) con su ajuste; aviso de bonos u ONs que vencen dentro de 30 días (fecha leída del resumen del broker). TMVE8 (dual TAMAR) y TZV27 (dólar linked) se reconocen como bonos argentinos.
- **Estructura:** leyenda debajo del gráfico «Porcentajes sobre lo invertido. No se contempla la liquidez.» (cuando hay liquidez).
- «N ETFs de Renta Variable» (GLD va en Oro).
- PDF: encabezados de las páginas 2 en adelante solo con la fecha; número de página con el mismo estilo que «Finanzas para Médicos Argentina»; «Abrazo grande.» como el texto de al lado, en negrita; la frase que abre la lista de conclusiones no queda sola al pie.
- Prueba nueva: `tests/test_v1598_cartera_gabriela.py`.

### v1.5.97 — Evalúa tu Portfolio: más aire en el PDF (05/12/2026)
- Los gráficos ya no se achican. El PDF se arma en dos vueltas: la primera mide cuánto sobra al pie de cada hoja y la segunda reparte ese lugar entre los espacios de la hoja (títulos, párrafos, tarjetas). Todas las hojas menos la última llegan hasta abajo, sin un hueco grande. Base de espaciado más generosa.
- Liquidez y Beta siempre lado a lado (si no entran, pasan juntas a la hoja siguiente y el sobrante se reparte).
- Encabezado: TodoCedears más grande ocupando el alto de las dos líneas; a su derecha «Evaluación de tu Portfolio» en rosa con la fecha abajo.
- Notas en cursiva.

### v1.5.96 — Evalúa tu Portfolio: ajustes de Guille al diseño nuevo (01/12/2026)
- Encabezado espejado: a la izquierda TodoCedears, «Evaluación de tu Portfolio» en rosa y la fecha; a la derecha «Finanzas para Médicos Argentina», los autores y el toro.
- Sin huecos en blanco: el título con su torta se achica un poco si no entra en lo que queda de la página (hasta 70%) en vez de pasar entero a la siguiente; Liquidez y Beta van lado a lado y, si no entran, una debajo de la otra cortándose entre párrafos. El cierre y el Aviso Legal van juntos.
- Tarjetas del mismo tamaño (Renta Variable/Renta Fija/Oro/Cripto y Liquidez/Beta), en el PDF y en pantalla. Leyenda de las tortas con puntos de color.
- «Sensibilidad del Portfolio (Beta)»; su valor con el mismo estilo que el de la liquidez.
- Lo positivo de las conclusiones sin rótulo, con la idea en negrita («**Invertís en ETFs**, lo cual resuelve buena parte de la diversificación.»). Frase antes de la lista, sin negrita: «Comparada con la cartera de referencia para tu edad y perfil de riesgo, esto es lo que vemos en orden de importancia:».

### v1.5.95 — Evalúa tu Portfolio: PDF con el diseño nuevo (01/12/2026)
- PDF con la estética de la maqueta de Guille: encabezado oscuro con línea verde; a la izquierda el toro, «Finanzas para Médicos Argentina» y los autores; a la derecha TodoCedears, «Evaluación de tu Portfolio» en rosa (como en la app) y solo la fecha. En las páginas siguientes, encabezado chico.
- «Hola Jorge» más chico y sin punto; objetivo en tarjeta verde; títulos con barrita verde; tortas con su leyenda en tarjetas; notas en recuadro gris; Liquidez y Beta lado a lado con su valor; conclusiones numeradas en tarjetas (todas iguales) con «Por qué:» en verde; «Abrazo grande.» en verde; Aviso Legal en recuadro gris.
- Renta Variable, Renta Fija, Oro y Criptomonedas en tarjetas debajo del gráfico (también en pantalla), con el % directo (sin «en un»).
- «Estados Unidos (USA)», «Desarrollados No USA», «Sensibilidad de la cartera (Beta)»; el punto positivo de las conclusiones ahora dice «Punto a favor:» (antes «Lo que no tocaríamos por ahora»).
- Pie: solo «Finanzas para Médicos Argentina» y el número de página. Letra del cuerpo más oscura (#1E293B, sin llegar a negro). Sin saltos de página forzados (se acabó el hueco en blanco después de la Nota de Estructura).
- Prueba nueva: `tests/test_v1595_pdf_nuevo.py`.

### v1.5.94 — Bono a 10 años con 2 decimales (01/12/2026)
- Barra de mercados: la tasa del bono de EE.UU. a 10 años se muestra con 2 decimales (antes 3) y el % va pegado al número en toda la barra (4,02%, -0,43%).

### v1.5.93 — Evalúa tu Portfolio: ajustes de Guille sobre la evaluación de Jorge (01/12/2026)
- **Sector principal**: «Dentro del supersector Sensible, Tecnología (…)» nombra todas sus empresas de mayor a menor peso (antes iban agrupadas por industria) y va justo arriba del gráfico de sectores. (IREN no figura en Tecnología porque Yahoo la clasifica como Servicios Financieros: en la app es Financiero / Pagos y datos.)
- **Nunca «y N más»**: se nombran todas las empresas (`_nom`).
- **Conclusiones en una sola lista numerada**: primero «Lo que no tocaríamos: …» y después las diferencias en orden de importancia. El punto de las que superan el 5% arranca «Para reducir el riesgo propio de cada empresa…» (antes «Si querés diversificar más…», que contradecía lo de los ETFs).
- **Sectores, supersectores e industrias con mayúscula** (Sensible, Defensivo, Tecnología, Consumo Básico…).
- **Leyenda al principio** (`AVISO_INICIO`): «La intención no es que cambies tus tenencias si tenés motivos para tenerlas, sino ayudarte a tomar conciencia de cómo está armado hoy tu portfolio.»
- **Beta comentado** (Guille: «si no, para qué lo mostramos»; corte en 1 con una franja de 0,95 a 1,05 «en línea con el mercado»): más de 1,05 → «la porción de Renta Variable de tu cartera es más volátil que el mercado de referencia…» + texto por perfil (Conservador y Agresivo redactados por Guille; Moderado, también con su redacción; aprobados el 01/12); menos de 0,95 → «menos volátil que el mercado de referencia…» (+ frase para perfil Agresivo). Nota teórica siempre. Conservador con beta alto y sin el ajuste de defensivas: «Darle más lugar a empresas o ETFs más estables, para que el Beta de tu cartera sea menor a 1». `BETA_ALTO`, `BETA_BAJO`, `BETA_TXT_PERFIL`.
- **Sin «notamos que» / «también notamos» / «analizando tu caso vemos que»** (Guille, 01/12): cada frase arranca directo con la idea («**Estados Unidos tiene una presencia menor** en tu cartera (53%)…», «**Argentina tiene una presencia importante** (31%)…», «Tu cartera tiene **las empresas del supersector Sensible sobreponderadas** (54%) y **las del supersector Defensivo infraponderadas** (27%).»).
- **Bonos (redacción de Guille)**: «Los bonos argentinos tienen más riesgo que… En general, los bonos de plazos más cortos sufren menos que los más largos si en el país cambian las condiciones macroeconómicas.» y «El programa no evalúa la calidad de cada empresa emisora de los bonos corporativos (Obligaciones Negociables): sería prudente mirar la calificación crediticia de cada una.»
- **Cierre nuevo** (Guille, 01/12): «Hasta aquí nuestro aporte. Esperamos te sirva para tener otra mirada sobre tu portfolio. Si necesitás una consulta personalizada, contactanos.» + «Abrazo grande.»
- Pruebas: `tests/test_v1593_cartera_jorge.py` (OK 20).

### v1.5.92 — Evalúa tu Portfolio: ajustes de Guille sobre la evaluación de Ariel (30/11/2026)
- **Argentina aparte** (decisión de Guille): MSCI la clasifica como mercado aislado («Standalone»), no como emergente. En la torta figura «Argentina»; para comparar con la cartera teórica suma dentro del 20% Internacional no USA. Bonos y ONs argentinos y acciones locales van a Argentina. Si pesa más de 15% (y el 20% se pasa de 30%) se comenta aparte.
- **Un solo redondeo** (`tortas`, `repartir`, `pct_txt` en ui/cartera.py): la torta, la lista y el texto citan el mismo número; cada torta suma 100 y lo menor de 1% va con un decimal y coma (Oro 0,2% en los dos lados). Beta con coma (1,00).
- **Nunca «y 1 más»**: si falta uno solo se lo nombra; la conclusión usa la misma lista que la página 2.
- **ETFs temáticos y de minería ubicados por país** según sus principales tenencias (`_geo_tenencias`: país de la empresa en la app o bolsa del símbolo, .TO, .AX…): SMH y CIBR ya no quedan «Sin ubicar». (El «Sin ubicar» de Ariel eran SMH y CIBR, no GLD ni IBIT: oro y cripto no entran en la geografía.)
- **Beta**: los ETFs toman su beta de `data/etfs_yahoo.json` (`etfs_con_yahoo`; antes no lo leía y por eso el beta cubría solo 73%). Las acciones argentinas no entran al beta (Guille: sus betas, casi cero o negativos, reflejan riesgo argentino) y el texto ya no dice sobre qué % se calculó.
- **Textos**: bonos argentinos (frase nueva, más clara), liquidez (redacción de Guille), «idealmente» en vez de «mínimamente», nota teórica «otros países desarrollados y Argentina (20%)», descargo sin la coma.
- **Paso 1**: el nombre en negrita, la edad no. **Paso 3**: lo que no tiene clase, moneda o país va en un recuadro rojo y no deja avanzar; los montos que no cierran con la moneda van en rojo y hay que tildar «Revisé…» para seguir.
- **PDF**: las porciones de 7% o más llevan su % adentro de la dona. ECOG reconocida (Utilities, Argentina).
- Aprobado por Guille (30/11): frases de Argentina, paso 1 y frase de bonos con su redacción («…sufren menos que los más largos…»).
- Pruebas: `tests/test_v1592_cartera_ariel.py` (OK 34).

### v1.5.91 — Numeración de las versiones del score de dividendos y versión 2 programada, para la auditoría (24/11/2026)
- **Guille: numeración para auditar.** Versión 1 = el primer método (`scoring/dividendo.py`, «v0.2»); versión 2 = su Word del 16/11 con lo definido ese día; versión 3 = la versión 2 con sus decisiones posteriores (`scoring/dividendo_v1.py`, antes «v1»); versiones 3.1 y 3.2 = opciones 1 y 2 (solo simulación). Los arreglos de lectura de datos van igual para todas.
- **Versión 2 programada**: `dividendo_v1.calcular(e, version=2)` apaga las 14 decisiones posteriores al 16/11 (recompras, solvencia de aseguradoras, FFO de Welltower, financieras propias, medio premio, tope 99, pago futuro de utilities y bancos, utilities 7,5 + 7,5, congelamiento = errático, ventas comparables, «el castigo que resta más», bancos sin ganancias retenidas, Sony). `calibrar_dividendo.calcular_todo` guarda `r["v2"]`. Sin argumento sigue siendo la versión 3: ningún puntaje de la app cambia.
- Contra SSD (158 empresas, datos del 24/11): versión 1 35,4 % misma categoría; versión 2 32,5 %; versión 3 28,5 %; 3.1 56,3 %; 3.2 54,4 %.
- Pruebas: `tests/test_v1591_version2.py` (OK 15); `tests/test_v1575_intereses_well.py` actualizada.

### v1.5.90 — La SEC compara cifras y no solo la etiqueta de moneda; fichas con el mes de cierre del ejercicio (24/11/2026)
- **Vale, Embraer y Petrobras:** Yahoo da sus estados en dólares pero los rotula BRL (Petrobras 2024: resultado neto 7,5 mil millones = los US$ 7,5 mil millones que informó la empresa; en reales fueron R$ 36,6 mil millones). `bajar_sec.bat` salteaba sus años por la etiqueta. Ahora, si todo lo guardado tiene una sola etiqueta, distinta de la de la SEC, y en el año en común más nuevo el resultado neto o los ingresos coinciden (5 %), los años de la SEC se suman con la etiqueta de lo guardado y la marca `moneda_sec` (`sec.con_etiqueta_de_lo_guardado`; también en `sec.huecos`). Si las cifras no coinciden (moneda distinta de verdad), se saltea como antes. El score de dividendos y la tabla ya los trataban como dólares (v1.5.79).
- **Fichas:** las 323 fichas del 24/11 vinieron sin el mes de cierre del ejercicio: Yahoo ya no da `lastFiscalYearEnd`. `bajar_fichas.py` lo saca de la fecha del último balance anual (`_mes_de_columnas`). Hace falta para el pago futuro del score v1 (Toyota, Sony, Microsoft, Apple, Visa, Oracle, Nike, Costco, BHP, Diageo no cierran en diciembre).
- `data/fichas.json` del 24/11 (323 de 323; FISV sin descripción).
- **Guille tiene que correr de nuevo:** `bajar_fichas.bat` y `bajar_sec.bat` con esta versión.
- Pruebas: `tests/test_v1590_sec_etiqueta_fichas.py` (OK 15); `tests/test_v1572_intereses_affo_cet1.py` actualizada (etiqueta distinta con cifras iguales se completa).

### v1.5.89 — Datos de los .bat de Guille (24/11/2026) y recortes que eran solo del año calendario
- **Datos nuevos de la PC de Guille:** `data/paquetes_yahoo.json`, `data/historico/estados.json` y `cambios.json` (paquetes de Yahoo + SEC: 298 empresas corregidas; IBN dio error 404; VALE, EMBJ y PBR sin años de la SEC porque la SEC los trae en dólares y el archivo en reales), `data/historico/dividendos_locales.json` y `monedas.json` (dividendos de la bolsa de origen: 50 de 57 sirven; quedan afuera HMY, SUZ, HDB, ITUB, BBD, VIV y EMBJ por saltos de unidad o fechas que no coinciden con el ADR) y `data/multiplos_anuales.json` (primera vez). Ganancias retenidas en 314 de 323 empresas; «Resultado de operaciones continuas» en las 323 (Sony: pérdida de 2026 por la escisión de su financiera, ganancia de las que siguen → ya no tiene freno por pérdida).
- **Recortes que eran solo del año calendario (arreglo de lectura).** En las que pagan a cuenta y final, el año calendario junta el final de un ejercicio con el pago a cuenta del siguiente. Si la empresa sube el pago a cuenta y baja el final, o empieza a pagar a cuenta, el año calendario baja aunque el dividendo de cada ejercicio suba. Ejemplo, Toyota: ejercicios 200 → 210 → 210 yenes; años calendario 2015 = 125 + 100 = 225 y 2016 = 110 + 100 = 210, que se leía como recorte. Ahora, cuando el año del recorte y el anterior tienen sus 2 pagos, el recorte cuenta solo si también aparece corriendo los pagos medio año (`CORRIMIENTO_DIAS`, `solo_calendario` en `analizar_dividendos`). Salen como recorte en los últimos 10 años: Toyota 2016, Mizuho 2016, Novo Nordisk 2017, Lloyds 2018, Diageo 2019, ASML 2020, Ternium 2022, Ultrapar 2023, Gold Fields 2024 y Honda 2025. Una suspensión o un pago que falta siguen contando (Vale 2019). Vale para el v0.2 y el v1. Puntajes v1 que cambian entre las 158 de SSD: ASML 87 → 97, Novo Nordisk 65 → 75, Toyota 64 → 74.
- **Revisado y sin cambio:** las series mexicanas de la bolsa de origen (Coca-Cola FEMSA, FEMSA, América Móvil, Aeropuerto del Pacífico) vienen incompletas en Yahoo (faltan los pagos de octubre y noviembre desde 2021 y algunos vienen juntos en uno); completarlas con el ADR pasado a pesos empeoraba la lectura, así que quedan como estaban. Ver PENDIENTES.
- Pruebas: `tests/test_v1589_semestrales.py` (OK 9).

### v1.5.88 — Score v1: bancos sin ganancias retenidas ÷ activos; sin freno por pérdida cuando viene de operaciones discontinuadas (23/11/2026)
- **Guille: «Bancos opción B».** Donde hay CET1 cargado, ganancias retenidas ÷ activos no se usa: un banco trabaja con unas 10 veces más activos que patrimonio y el cociente le da bajo aunque sea sólido; su capital ya lo mide el CET1. La base se reparte entre las demás variables. Aseguradoras, administradoras y brokers sin CET1 siguen con la medida.
- **Guille: «Sony, vamos con la B».** Si la pérdida del último año fiscal viene de operaciones discontinuadas (escisión o venta) y el resultado de las operaciones que siguen fue positivo, no hay freno por pérdida. Fila nueva de Yahoo «Resultado de operaciones continuas» (`Net Income From Continuing Operation Net Minority Interest`), que trae `bajar_paquetes_yahoo.bat` (no se muestra en la ficha).
- Con los datos de hoy no cambia ningún puntaje de la app: las ganancias retenidas y la fila nueva llegan con `bajar_paquetes_yahoo.bat`.
- Pruebas: `tests/test_v1588_bancos_sony.py` (OK 10).

### v1.5.87 — Se saca de la app lo copiado de Stock Analysis en la v1.5.86 (23/11/2026)
- **Guille: «no era mi idea eh. Mi idea era hacer los simulacros acá para ir viendo mejoras antes de tener los datos finales de Yahoo Finance / SEC traídos con los bats».** Se deshizo la v1.5.86: salen `data/ganancias_retenidas_manuales.json`, `data/dividendos_locales_manuales.json`, el respaldo en el score v1 y su prueba. El score v1 vuelve a ser el de la v1.5.85.
- Los datos de Stock Analysis y el código de la simulación quedan fuera de la app, solo para simular en la nube antes de tener los datos de los .bat.
- Queda el CET1 de XP (17,2 % al 30/09/2026) en `data/cet1_bancos.json`: sale del informe de la propia empresa, como los demás bancos de ese archivo.

### v1.5.85 — Score v1: con dividendo errático y recorte cuenta el castigo que resta más (23/11/2026)
- **Guille: «el recorte no debería restar aparte en los dividendos erráticos, sino castiga doble. A partir de ahora si hay divi errático y recorte castiga el que reste más puntos de los 2».** El techo de 80 resta lo que el puntaje tenga por encima de 80; el recorte, 25 (menos de 5 años) o 10 (5 a 10 años). Cuenta solo el que resta más, y una nota dice cuál («cuenta el que resta más, el techo de 80» o «…, el recorte»). Vale también para el dividendo variable declarado (mismo techo).
- **No cambia ningún puntaje** (323 empresas comparadas antes y después): el techo ya se aplicaba después de restar el recorte, así que nunca se sumaban. Ahora queda escrito como regla. De las 28 empresas con las dos cosas, en 5 pesa más el techo (Freeport, GE, Halliburton, SLB y Western Digital, en 80) y en 23 el recorte (AT&T, Pitney Bowes, HSBC, Santander…).
- Pruebas: `tests/test_v1585_recorte_erratico.py` (OK 21); `test_v1581` ajustada.

### v1.5.84 — Score v1: ventas comparables cuando la empresa separa un negocio; comparación con SSD por categoría (23/11/2026)
- **Guille: «ok ventas».** Cuando una empresa separa o vende un negocio y lo presenta como operación discontinuada, su informe anual vuelve a presentar solo los años recientes sin ese negocio, pero Yahoo trae el año más viejo todavía con el negocio adentro: las ventas parecían caer. Ahora el crecimiento de ventas se mide desde el primer año presentado de la misma forma (2 años como mínimo), con `data/ventas_comparables.json` (desde, motivo, fuente, revisado): Unilever (helados), DuPont (Qnity y Aramids), Kimberly-Clark (IFP con Suzano), International Paper (Global Cellulose Fibers) y Honeywell (Solstice), todas verificadas en documentos de la empresa. Las compras (por ejemplo, DS Smith en International Paper) y las ventas que la empresa no vuelve a presentar quedan como las informa Yahoo. Cambian DuPont (ventas 0 → 5, sigue en 20 por sus topes) y Honeywell (52 → 58).
- La tarea trimestral («… y ventas comparables») revisa el archivo y busca escisiones nuevas (paso 8 bis).
- **Comparación con SSD por categoría** (pedido de Guille), solapa «Por categoría (v1.5.84)» de la planilla «Score de dividendos: nosotros contra SSD (21/11/2026)»: misma categoría 48, una arriba 75, dos arriba 13, tres arriba 0, una abajo 16, dos abajo 4, tres abajo 2 (158 empresas), con la causa sospechada de cada una.
- Pruebas: `tests/test_v1584_ventas.py` (OK 11).

### v1.5.83 — Score v1: el congelamiento hace errático al dividendo (21/11/2026)
- **Guille cambió la regla de la v1.5.82: «no lo consideres como recorte sino como dividendo errático».** 3 o más años completos seguidos sin subir el dividendo, si terminaron en los últimos 10 años (o siguen), hacen errático al dividendo: techo 80 y sin premio, igual que 3 recortes en 10 años. Ya no resta −25/−10. El recorte sigue restando aparte (`congelado_hasta` en el resultado; desde la v1.5.85, cuenta el que resta más de los dos).
- **En la moneda en que la empresa emite el dividendo** (Guille: «siempre tener en cuenta la moneda de emisión»): dólares o pagos de la bolsa de origen (57 de las 58 de afuera tienen su símbolo local; falta Vodafone). Con la serie convertida desde el ADR queda sin medir y lo anota («congelamiento sin medir»): el tipo de cambio mensual mueve ±3 % y tapa una suba chica (Unilever 2024: +2,2 % en euros, −1 % convertido). Se mide cuando lleguen `dividendos_locales.json` y `monedas.json` (`bajar_dividendos_locales.bat`).
- Cambian 24 empresas (NVIDIA, Interactive Brokers, Equifax, AstraZeneca, Baker Hughes, Micron, Kinross, Agnico Eagle, Halliburton, SLB… quedan en 80). Contra SSD: diferencia media 17,2 (v1.5.81: 18,0; v1.5.82: 16,7), «Muy segura» 82 de 158.
- Pruebas: `tests/test_v1581_congelamiento.py` (OK 12) y `test_v1571` ajustadas.

### v1.5.82 — Score v1: el congelamiento cuenta como un recorte (21/11/2026)
- **Decisión de Guille: «el congelamiento debe correr la misma suerte que un recorte, suspensiones u omisiones».** 3 o más años completos seguidos sin subir el dividendo son un evento como un recorte, fechado en el último año congelado: −25 si terminó hace menos de 5 años (o sigue congelado), −10 si terminó hace 5 a 10, y sin premio. Manda el evento más reciente (recorte o congelamiento): no se suman. No cuenta para los pagos erráticos (eso es subir y bajar). Reemplaza el −5 del congelamiento crónico (`congelamientos` en scoring/dividendo_v1.py).
- Solo se mide con el dividendo en dólares o en su moneda: con la serie convertida, el tipo de cambio no deja ver una suba del 3 % (las de afuera se van a medir cuando estén los dividendos de la bolsa de origen, `bajar_dividendos_locales.bat`).
- Cambian 21 empresas (NVIDIA 99 → 75, Interactive Brokers 99 → 75, AstraZeneca 83 → 58, Equifax 97 → 72, AIG 78 → 53, CVS 78 → 53, Baker Hughes 88 → 63…). Contra SSD: diferencia media 18,0 → 16,7, misma categoría 30 % → 32 %, a una categoría o menos 83 % → 87 %; 17 se acercan a SSD y 3 se alejan.
- Pruebas: `tests/test_v1581_congelamiento.py` (OK 12); `test_v1571` ajustada.

### v1.5.81 — Comparación completa con SSD (21/11/2026)
- **Lista completa de Simply Safe Dividends** que pasó Guille (323 CEDEARs) guardada en `data/referencias/ssd_2026-11-21.json`; `calibrar_dividendo.py` la usa (manda sobre la lista vieja). Las «sin calificar» quedan sin score de SSD; las que no pagan y las «a confirmar» (Snap con 99, Fiserv con 60, Roku con «*») no se comparan.
- **Score v1 sin dividendo = sin score** («no paga dividendo»): Roku, Snap y Fiserv salían con puntaje.
- Resultado (158 empresas con número de SSD): v1 a 18,0 puntos en promedio (10,6 por encima), misma categoría en 30 %, a una categoría o menos en 83 %; v0.2 a 14,5 (8,7 por encima), 39 % y 91 %. El v1 pone 96 de 158 en «Muy segura» (SSD: 30). Planilla con todas: «Score de dividendos: nosotros contra SSD (21/11/2026)».

### v1.5.80 — Dividendos: consolidaciones que mantienen comparable el dividendo (Unilever, National Grid) (21/11/2026)
- **Unilever:** en diciembre de 2025 separó The Magnum Ice Cream Company y consolidó sus acciones (8 nuevas por cada 9) para que precio, ganancia y dividendo por acción siguieran comparables. Yahoo anotó la consolidación como un split y agrandó los dividendos de antes, pero no descontó la escisión: el dividendo de 2026 (0,4664 euros por trimestre, +3 % según la empresa) parecía un recorte. Ahora se deshace ese ajuste (`data/moneda_dividendo.py`: `CONSOLIDACIONES_COMPARABLES`, `sin_consolidacion`, en `historial`, también para los pagos de la bolsa de origen). Unilever: v1 49 → 74, v0.2 78 → 84 (SSD 60).
- **National Grid:** la consolidación de 2017 (11 por cada 12, con el dividendo extraordinario de 84,375 peniques) tiene el mismo tratamiento: desaparece el recorte falso de 2017. El de 2025 queda (Guille 21/11/2026: «sí, hay un recorte»). Sigue en 27.
- Pruebas: `tests/test_v1580_consolidaciones.py` (OK 8; controla que cada factor coincida con el archivo de splits).

### v1.5.79 — Score v1: deuda de las utilities 7,5 + 7,5, pago futuro de los bancos, monedas de las empresas de afuera, National Grid y KEPCO (17/11/2026)
- **Utilities (Guille: «mitad y mitad, 15 puntos de 100 la deuda»):** los 15 puntos de deuda se reparten entre deuda neta ÷ EBITDA (7,5) y FFO ÷ Deuda (7,5); cada una con zona segura 7,5, gris 3,5 y crítica 0. El total de las utilities queda sobre 100, como el resto.
- **Bancos (Guille: «misma lógica»):** el pago futuro usa el mismo corte que el pago actual de los bancos (segura < 50 %, crítica ≥ 75 %). Hoy no cambia a ningún banco por esto.
- **Error corregido (empresas con estados en otra moneda):** el v1 dividía el dividendo por ADR en dólares por la ganancia por acción en la moneda de la empresa. National Grid daba 99 % de pago (dólares ÷ libras; con sus propias cifras es 48,49 p ÷ 65,5 p = 74 %), KB, KEPCO, HDFC o MUFG casi 0 % (dólares ÷ wones, rupias o yenes). Ahora la ganancia se pasa a dólares por ADR (`a_dolares_adr`: tipo de cambio del cache; acciones del balance llevadas a las del ADR con capitalización ÷ precio o, si falta, precio ÷ PER: Santander Brasil 2 por ADR, Coca-Cola FEMSA 10) y la estimación de los analistas se reconoce en su base como en v0.2 (`estimacion_en_dolares`). Control: si Yahoo marca los estados en otra moneda pero vienen en dólares (Petrobras, Embraer), no se convierten (precio ÷ PER lo delata). `entrada` suma `per` (PER de hoy).
- **KEPCO:** la deuda del último trimestre de Yahoo (3,1 billones de wones contra 132,9 del cierre 2025, con el pasivo subiendo) se descarta y se usa la del año; FFO ÷ Deuda (cuenta de la app) pasa de 577 % a 13,6 % (zona gris). Regla general: deuda del trimestre por debajo de la mitad de la del año, caída mayor al 10 % del pasivo y pasivo que no baja con ella; si el pasivo baja (Spotify, Hecla, Honeywell), es un pago de verdad y queda.
- **Dividendo regular de las que pagan a cuenta y final (`analizar_dividendos`, también v0.2):** con 2 pagos desparejos por año y un pago de más, la mediana × 2 inflaba el año (National Grid: el «pago» que Yahoo anota en las ampliaciones de capital de 2010 y 2024 y el extraordinario de 2017). Ahora se descarta el pago que menos se parece al del año anterior en la misma época y se suman los que quedan. Cambian solo años viejos de AstraZeneca y BHP y National Grid; ningún puntaje de v0.2 cambia.
- **National Grid:** el recorte de 2025 queda, porque es real por acción: 58,52 p → 46,72 p (−20 %; −10 % aun ajustando la ampliación como un split, según la NIC 33). La empresa lo llama «rebased»: mantuvo el dividendo total con 29 % más de acciones (45,26 p → 46,72 p, +3 %). **Decide Guille** si un «rebase» por ampliación de capital cuenta como recorte. Hoy: 27 (sin el recorte, 52; SSD 45).
- Cambian 14 puntajes v1: AEG 46 → 68, BBD 93 → 79, BSBR 71 → 57, CEG 95 → 94, JOYY 25 → 33, KEP 80 → 73, LYG 61 → 76, NEE 80 → 85, NGG 17 → 27, PAGS 56 → 47, SBS 85 → 83, UL 41 → 49, VIV 97 → 80, VST 75 → 73.
- Pruebas: `tests/test_v1579_monedas_utilities.py` (OK 27); `test_v1571` y `test_v1578` ajustadas a 7,5.

### v1.5.78 — Score v1: medio premio con aumentos simbólicos, tope 99, utilities con su corte de pago futuro y FFO ÷ Deuda de la empresa (17/11/2026)
- **Aumentos simbólicos (Guille: «de acuerdo, vamos con eso»):** si el dividendo regular creció menos de 1,5 % por año en los últimos 3 años completos, el premio queda en la mitad (aristócrata +5, aspirante +2,5). Se mide en la moneda del dividendo (`CRECIMIENTO_SIMBOLICO`, `CRECIMIENTO_ANIOS`). Hoy alcanza a IBM (0,6 %), Cardinal Health (0,8 %) y Medtronic (1,4 %). Se usan 3 años porque a 5 Yahoo deforma los pagos viejos cuando la empresa separa un negocio (IBM y Kyndryl).
- **Tope 99** (`TOPE_SCORE`, Guille: por estética).
- **Utilities, pago futuro con su propio corte** (Guille: «sí, obvio»): segura por debajo de 70 %, crítica arriba de 80 %, igual que el pago actual sobre ganancias.
- **FFO ÷ Deuda de las utilities desde lo que publica cada empresa** (`data/ffo_deuda_utilities.json`, `ffo_deuda_sp`; el documento pide el de S&P): NextEra 19,4 % (S&P, 2025); National Grid 13,0 % (su propio cálculo con criterio de calificadoras, no el de S&P); Constellation y Vistra no lo publican (cuenta de la app); KEPCO y Sabesp pendientes. Lo renueva la tarea trimestral.
- Resultado: NextEra 67 → 80 (SSD: 80).
- Pruebas: `tests/test_v1578_utilities_premio.py` (OK 17); `test_v1571` ajustada al tope 99.

### v1.5.77 — Renovación trimestral de intereses y financieras propias (17/11/2026)
- **Pedido de Guille: renovar cada trimestre también los intereses cargados a mano y las cifras de las financieras, en la misma tarea que el FFO, el CET1 y la solvencia.** La tarea programada trimestral ahora también actualiza `data/intereses_manuales.json` (año fiscal nuevo cuando sale el informe anual; si alguna empresa con dividendo queda sin cobertura, busca sus intereses) y `data/financieras_propias.json`.
- `data/financieras_propias.json` acepta cifras trimestrales: `hasta` (cierre del último trimestre) con la deuda y la caja a esa fecha y los intereses de los 12 meses que terminan ahí. El resultado y el EBITDA salen de la columna de 12 meses de Yahoo si la empresa no publica los del negocio industrial. Con más de 200 días (`VIGENCIA_FINANCIERA`) avisa «renovar».
- Pruebas: `tests/test_v1577_financieras_trimestre.py` (OK 7).

### v1.5.76 — Score v1: empresas con financiera propia medidas como SSD y NextEra con intereses pagados (17/11/2026)
- **Financiera propia (Guille: «sí, hagámoslo como hace SSD»):** en las empresas que tienen una financiera para prestarles a sus clientes, la cobertura de intereses y la deuda neta ÷ EBITDA se miden solo del negocio industrial (`data/financieras_propias.json`, con fuente). Los intereses de la financiera son el costo de un negocio de préstamos que pagan sus clientes, como en un banco. Cargadas: PACCAR (los camiones no tienen deuda), Deere (Equipment Operations), GM, Ford, IBM, Toyota y Honda. Caterpillar y Harley-Davidson quedan con la deuda consolidada como pendiente, porque no cambia su puntaje. Si Yahoo ya trae los intereses sin la financiera (Caterpillar, GM, Ford, Harley, Honda, IBM), la cobertura sigue normal. Cambios: PACCAR 61 → 78, Deere 56 → 89, GM 48 → 64, Toyota 36 → 46, IBM 96 → 100; Ford, Honda y Harley siguen en 20 por los topes de pérdida. Avisa cuando las cifras quedan de un año viejo.
- **NextEra (Guille: «hagamos como hacés vos, SSD distorsiona en este punto»):** su gasto por intereses mezcla ganancias y pérdidas de coberturas de tasa (14,8 veces en los últimos 12 meses). Con `solo_pagados` en `data/intereses_manuales.json` usa siempre los intereses pagados (Yahoo, 12 meses o último año; si faltan, 3.500 millones de 2025). Da 67 (Seguro) en lugar de 47; con la línea deformada habría dado 82.
- `calibrar_dividendo.py`: nueva sección «INTERESES» que lista las empresas cuyo gasto por intereses difiere más de 30 % de los intereses pagados del mismo año (`comparar_intereses`, `listado_intereses`, `DIF_INTERESES`), para revisar todas cuando corra `bajar_paquetes_yahoo.bat`.
- Pruebas: `tests/test_v1576_financieras_nee.py` (OK 46).

### v1.5.75 — Score v1: intereses de todas las empresas, Welltower con FFO, cortes de solvencia aprobados (17/11/2026)
- **Intereses «sí o sí» (Guille):** cargados con fuente en `data/intereses_manuales.json` los de las 6 que faltaban. Nike (año fiscal 2026), NetEase, GE Vernova y Arcos Dorados: intereses PAGADOS del flujo de efectivo, porque en resultados solo informan intereses netos de lo que ganan por su caja (o, en Arcos Dorados, achicados por intereses de un crédito fiscal en Brasil). Salesforce (año fiscal 2026) y Eli Lilly (2025): gasto por intereses. Con los datos de hoy, las 196 empresas con dividendo (sin contar bancos y aseguradoras) tienen cobertura de intereses y score. La prueba nueva controla que siga así.
- **Welltower** (Guille: «WELL con FFO, pero no aclares»): no publica AFFO; el score v1 usa su FFO normalizado de 12 meses en ese lugar (`usar_ffo_como_affo` en `data/ffo_reit.json`), con el nombre AFFO. Da 70 (Seguro).
- **Solvencia de las aseguradoras:** cortes aprobados por Guille («OK, de acuerdo»): segura más de 150 %, gris desde el requisito (100 %), crítica por debajo.
- Esperan decisión de Guille: cobertura y deuda de las empresas con financiera propia (PACCAR, Deere, GM y otras) e intereses de NextEra (coberturas de tasa).
- Pruebas: `tests/test_v1575_intereses_well.py` (OK 38).

### v1.5.74 — Score v1: recompras en ganancias retenidas, sin deuda = cobertura máxima, solvencia de aseguradoras (17/11/2026)
- **Ganancias retenidas de las «caníbales» (aprobado por Guille: «me gusta la solución»):** ganancias retenidas + lo mayor entre las acciones en tesorería y las recompras de los últimos 10 años fiscales (`RECOMPRAS_ANIOS`), ÷ activos. `bajar_sec.py` suma las recompras de los años viejos (`PaymentsForRepurchaseOfCommonStock`).
- **Sin intereses y sin deuda financiera → cobertura máxima** (Guille: «si no hay interés a pagar la cobertura es máxima»): la deuda total de Yahoo incluye los alquileres; nueva fila `Deuda por arrendamientos` («Capital Lease Obligations», no se muestra en la ficha). Si la deuda son solo alquileres y no hay intereses informados, cobertura máxima.
- **Aseguradoras con índice de solvencia** (Guille: «hagamos con índice de solvencia»): `data/solvencia_aseguradoras.json` (Aegon 169 % al 30/06/2026; Travelers, AIG y Berkshire no publican el número). Cortes PROPUESTOS, como el CET1: segura más de 150 % (`SOLVENCIA_SEGURA`), gris desde el requisito (100 %), crítica por debajo.
- PACCAR: intereses de su financiera 2025 (783 millones) en `data/intereses_manuales.json` (respaldo: si Yahoo o la SEC lo traen, mandan ellos).
- La tarea programada trimestral ahora renueva FFO y AFFO de los REIT, CET1 de los bancos y solvencia de las aseguradoras (Guille: «renová cada trimestre AFFO y CET1»).
- Pruebas: `tests/test_v1574_recompras_solvencia.py` (OK 23).

### v1.5.73 — Columna de 12 meses con el dato de Yahoo (17/11/2026)
- **Caso de Guille (captura de Eli Lilly en Yahoo):** Yahoo muestra el gasto por intereses de los últimos 12 meses (897,1 millones) aunque 2025 esté vacío; nuestra bajada lo perdía porque la columna de 12 meses se arma sumando 4 trimestres y a la clave «Interest Expense» le faltaba uno. Ahora (`data/yahoo_extra.py`): la suma de trimestres sigue mandando, pero donde falta se usa el dato de 12 meses que publica Yahoo (`tk.ttm_income_stmt`, `tk.ttm_cashflow`, mismo trimestre: `_con_ttm(..., ttm_yahoo=)`); y en las filas de intereses (`POR_CELDA`) cada columna toma la primera clave de Yahoo con dato («Interest Expense» o «Interest Expense Non Operating»). El resto de las filas sigue con una sola clave por fila. Hace falta volver a correr `bajar_paquetes_yahoo.bat`.
- Pruebas: `tests/test_v1573_ttm_yahoo.py` (OK 8).

### v1.5.72 — Score v1: intereses sin datos viejos, AFFO y CET1 cargados (17/11/2026)
- **Gasto por intereses (Guille: usar un dato de 3 años atrás «es una atrocidad»; lo va a necesitar también para el score de calidad):** la cobertura usa resultado e intereses del mismo período (últimos 12 meses o último año fiscal, nada más viejo) y sin cobertura no hay score. Respaldos, en orden: gasto por intereses de Yahoo → de la SEC (nuevo: `bajar_sec.py` completa el gasto por intereses y los intereses pagados en los años que Yahoo deja vacíos, año por año con misma moneda y resultado neto o ingresos dentro de 5 %: `data/sec.huecos`, `historico.completar_huecos`, guardados en `reg["huecos"]` y usados por `estados_completos` solo donde Yahoo no tiene el dato) → intereses pagados (flujo de efectivo) → carga manual con fuente (`data/intereses_manuales.json`: Apple, que no informa el gasto por intereses desde 2024, con los intereses de sus bonos a pagar en el año según su informe anual; Garmin, sin deuda financiera). `resultados_sec.txt` lista las que siguen sin intereses.
- **REITs:** solo el AFFO de la empresa (sin FFO provisorio): dividendos pagados ÷ AFFO de los mismos 12 meses (`affo_payout_12m` en `data/ffo_reit.json`): Realty Income 73,2 %, Prologis 78,9 %. Welltower no publica AFFO: la métrica no cuenta hasta que Guille decida.
- **Bancos:** `data/cet1_bancos.json` con el CET1 al 30/09/2026 de 25 bancos (fuente de cada uno) y el requisito regulatorio de los que tienen 11 % o menos; zona crítica = por debajo del requisito de ese banco (documento), gris hasta el requisito. Aseguradoras, administradoras y brokers: sin CET1 (motivo anotado); NU y XP pendientes.
- Pruebas: `tests/test_v1572_intereses_affo_cet1.py` (OK 78).

### v1.5.71 — Score de dividendos nuevo de Guille (v1), en paralelo
- **`scoring/dividendo_v1.py`:** el score del documento «Score de Seguridad de Dividendos (Escala 0 - 100)» de Guille (16/11/2026), programado aparte del v0.2, que sigue igual. Base de 100 en 7 métricas (cobertura de intereses 25, payout sobre flujo libre 20, payout futuro 15, deuda neta ÷ EBITDA 15, ventas 3 años 10, ganancias retenidas ajustadas ÷ activos 10, prueba ácida 5), bonos y castigos de historial en la moneda del dividendo, frenos (pérdida → 20, cobertura < 1,5 → 20, trampa → −30 y 40, política variable → 80) y sectores (bancos, REITs, utilities). Definiciones de Guille: cada zona va hasta el punto inmediato anterior; freno por pérdida sin excepciones (también REITs); ganancias retenidas + |acciones en tesorería|; trampa = rendimiento > 8% y payout de flujo > 100%; payout futuro con la ganancia de los próximos 12 meses; ventas a 3 años. Propuestas mías a confirmar: pesos de las métricas de reemplazo por sector y «pagos erráticos» = 3 recortes en 10 años.
- **Datos nuevos:** `bajar_paquetes_yahoo.bat` ahora baja ganancias retenidas, acciones en tesorería e intereses pagados (no se muestran en la ficha: `SOLO_SCORE`). `data/cet1_bancos.json` (CET1 de los bancos) y `affo_12m` en `data/ffo_reit.json`, a cargar.
- **Comparación** (`calibrar_dividendo.py` muestra los dos): hoy, sin ganancias retenidas, CET1, AFFO ni dividendos en su moneda, el v1 coincide en categoría con SSD en 22 de 64 (el v0.2, 30). No es la comparación final.
- `analizar_dividendos` devuelve también `recortes`, `racha_subas` y `anios_sin_suba`. Pruebas: `tests/test_v1571_score_v1.py` (OK 35).

### v1.5.70 — Valoración con el precio de hoy y primera tanda de la auditoría (16/11/2026)
- **Decisión de Guille (16/11/2026):** «una valuación con datos contables últimos publicados te dura hasta el siguiente dato contable; lo que cambia es el precio y eso lleva al cambio de categoría». Desde la v1.2.46 el precio de hoy cambiaba el % contra el Fair Value pero no el puntaje ni la categoría. Ahora sí: `scoring/engine.py` (`rescorar_con_precios`, `rescorar_fila`, `factor_metrica`) mueve los múltiplos de precio igual que el precio, EV/EBITDA y EV/Ventas según la deuda (`ev_sobre_cap`) y los rendimientos al revés; las medianas, las métricas usadas y el Fair Value quedan como en el cache. Llave `VALORACION_CON_PRECIO_DE_HOY` en `config/ajustes.py`; en app.py, `_con_precios_de_hoy` en los dos lugares donde se pone el precio de hoy. Con el mismo precio da exactamente el cache (323 de 323); con +10% en todos los precios cambian 93 categorías.
- **Evalúa tu Portfolio, moneda de los montos** (caso real de IOL: el Excel dice «Dólares» en los bonos, que es la moneda del bono, pero «Valor actual» está en pesos en todas las filas; con «Mixta» la Renta Fija daba 99,5% en vez de 57,6%): `revisar_monedas` (si el «Porcentaje de tenencia» muestra que todos los montos están en una misma moneda, se pone una sola, la de los CEDEARs), `chequeo_monedas` (avisos en el paso 3 si la tabla mezcla monedas que el % dice que son una, si una fila no cierra con su % o si el precio por unidad de un CEDEAR dice otra moneda: `moneda_por_precio`, precio × ratio ÷ precio en dólares). La persona corrige en la misma tabla.
- **Evalúa tu Portfolio, textos:** la regla de 2 a 5% por empresa se mide sobre la Renta Variable (decisión de Guille); oro de menos de 0,5% → «Tu exposición a Oro es pequeña… Sería prudente aumentar tu exposición a Oro» (redacción de Guille); liquidez estimada → «Según el archivo proporcionado, cerca del X% de tu cartera estaría en efectivo…»; «qué ajustaríamos» → «Comparada con la cartera de referencia para tu edad y perfil, estas serían las diferencias»; aviso corto al principio (`AVISO_INICIO`, pantalla y PDF); % pegado al número en toda la evaluación, la rentabilidad y los textos de la app; Vista Energy en Argentina (`_EXTRA_EMPRESAS` manda sobre la sede legal).
- **Otros arreglos de la auditoría:** precios de ETFs en segundo plano como los de empresas (`_info_etfs` con `data/swr.py`; antes la tabla esperaba hasta 115 s si Yahoo no respondía); fechas de resultados ya pasadas → «Últimos resultados: presentó el dd/mm» en la ficha y «presentó resultados el…» en la búsqueda del calendario; validador de informes con «ojo», «remedio(s)» y «dosis chica(s)» (hoy 10 informes no pasan: LLY, WMT, UNH, PANW, SPOT, RTX, CRWD, NOW, EQNR, GSK; se corrigen en la pasada de redacción con Opus); amarillo de «Razonablemente Valuada» #a16207 (contraste 4,9 a 1); inicio «para estimar cuáles podrían estar baratas»; nota «Valuación al dd/mm, cuando se escribió este informe» arriba de la valuación del informe en la ficha.
- **Pruebas y mantenimiento:** todas las pruebas terminan con error si hay un MAL (antes 12 no lo hacían); `python correr_pruebas.py` corre todas y dice «Todo verde» o qué falló; Streamlit fijo en 1.67.0 y tope de versión mayor en el resto (`requirements.txt`). Pruebas nuevas: `tests/test_v1570_valoracion_hoy.py` (incluye la «prueba de foto»: volver a puntuar el cache da el mismo puntaje, categoría y Fair Value) y `tests/test_v1570_cartera_monedas.py`.

### v1.5.69 — El recorte del dividendo, en la moneda en que lo fija cada empresa
- **Decisión de Guille (11/11/2026):** «el recorte no debería aplicar si hay un cambio por devaluación o apreciación, sino buscarse en la moneda en que paga el dividendo la empresa». Hasta la v1.5.68, a toda empresa no estadounidense se le contaban los años pagando (no los años sin recortar), y eso dejaba pasar recortes reales (Shell y BP en 2020, Diageo en 2026, GSK en 2022).
- **`data/moneda_dividendo.py`:** moneda del dividendo de cada empresa (por defecto, la de sus balances; excepciones verificadas: Novartis en francos, TotalEnergies en euros, Gold Fields en rands, Infosys en rupias, Vale en reales; XP, PagSeguro, Alibaba, NetEase y JD en dólares; Diageo en dólares) y su símbolo en la bolsa de origen (`LOCAL`). `historial()` elige: dividendo en dólares → regla de EE.UU.; en otra moneda → el dividendo original de la bolsa de origen (`data/historico/dividendos_locales.json`), o los pagos del ADR pasados a su moneda con `data/historico/monedas.json` o los fondos FXB/FXE/FXF/FXY/FXA/FXC (margen de 5%); sin nada → la regla de antes. Los años que la serie en su moneda no alcanza a medir se cuentan como antes.
- **`bajar_dividendos_locales.py`/`.bat`** (nuevo; también corre al final de `bajar_historico.bat`): baja los dividendos de la bolsa de origen (controla que las fechas coincidan con las del ADR) y la historia semanal de las monedas.
- **Pagos que faltan en Yahoo** (en el archivo faltan pagos del 2.º semestre de 2025 en 26 empresas): si el año tuvo menos pagos pero cada pago no bajó y al año siguiente sigue pagando lo mismo o más, con la cantidad de pagos que corresponde, es dato faltante y no recorte (`datos_faltantes`).
- **Calibración** (47 empresas con score de SSD; 23 nuevas de Guille del 11/11/2026): EE.UU. 6,9 puntos (las 21 de siempre, 5,8); afuera, 22,8 → 18,1 puntos, a dos categorías 6 → 1. Siguen arriba de SSD las de afuera (+14,7) y las utilities (NextEra +7, Constellation +15, Vistra +20, National Grid +31): para mirar después.
- `analizar_dividendos(..., tolerancia=0.01)`; `entrada(..., dividendo_variable=None)`.
- Pruebas: `tests/test_v1569_moneda.py` (OK 31).

### v1.5.68 — FFO de los REIT con el dato de cada empresa
- **Decisión de Guille (11/11/2026, opción C: «claro! esto sí»):** en los REIT, el payout se mide con el FFO que informa la empresa en su comunicado de resultados (Welltower y Realty Income: *normalized FFO*; Prologis: *core FFO*; nunca AFFO), cargado a mano con su fuente en `data/ffo_reit.json` (`ffo_12m` = últimos cuatro trimestres, `ffo_anual` = último año; se toma el mejor, como con las ganancias). El de Stock Analysis es el FFO NAREIT, que se hunde con gastos de una sola vez: Welltower 2025 daba 2,68 por acción contra 5,29 normalizado. Si el dato tiene más de 200 días desde el cierre del trimestre, vuelve el de Stock Analysis con una nota (`ffo_empresa`, `ffo_vigente`, `VIGENCIA_FFO`).
- **Resultados:** Welltower 56 → 72 (payout 55% sobre 6,19; SSD 80), Realty Income 85 → 77 (75,3% sobre 4,33, apenas por encima del 75%; SSD 80), Prologis 84 sin cambio (69% sobre 6,17; SSD 61).
- **Calibración:** con las mismas 21 empresas, 6,6 → 5,8 puntos de diferencia media, 12 → 14 en la misma categoría, ninguna a dos. Se sumó National Grid (SSD 45; nuestro 80) y quedan anotadas sin score de SSD Lloyds, Nokia y AmBev: con las 22, 7,1 puntos.
- **Renovación:** una vez por trimestre (fines de febrero, mayo, agosto y noviembre). Lo recuerda el mail del día 1 de marzo, junio, septiembre y diciembre; Guille escribe en un chat «renová el FFO de los REIT». El mail de diciembre de 2026 también le pide volver a correr `bajar_sec.bat`.
- Pruebas: `tests/test_v1568_ffo.py` (OK 25).

### v1.5.67 — Payout en la misma moneda, salto homologado y control más estricto de la SEC
- **Arreglo importante (empresas con balances en otra moneda, 58 que pagan dividendo):** el payout sobre ganancias dividía el dividendo por acción de Yahoo (dólares por ADR) por la ganancia por acción del balance (wones, yenes, coronas…): TSMC daba 0,8%, KB 0,02%, Novo Nordisk 7%. Ahora, con estados en otra moneda o acciones ajustadas por ADR, el payout es **dividendos pagados ÷ resultado neto** (los dos en la moneda del balance); también el tope «el dividendo supera lo que gana». TSMC: 22,6%; KB: 22,3%; Toyota: 28,7%; National Grid 53 → 80; Lloyds 37 → 69; Nokia 62 → 40.
- **Salto homologado** (Guille: «REPLICÁ ESAS X VECES LAS GANANCIAS A LA MONEDA QUE SEA»; `salto_homologado`): Yahoo no dice en qué moneda viene la estimación de los analistas (TSMC en dólares por ADR, KB en wones), así que se prueba la ganancia contable en su moneda, en dólares, por acción y por ADR, y se queda la base de salto más cercano a 1 (lo más prudente); ese salto se aplica al payout. Reemplaza al resguardo de la v1.5.66 (solo dólares). Con pérdida contable y otra moneda, sin excepción.
- **SEC:** al medir la base de cada informe solo cuentan los años en que también coincide el resultado neto, y los años de un informe tienen que dar el mismo factor (dentro de 10 %); un factor fuera de 1/250 a 250 se descarta. Datos de la cuarta corrida (11/11/2026): ExxonMobil con 15 años (2007–2021) y 116 empresas rehechas informe por informe (splits de Apple, Nvidia, Walmart, Coca-Cola… resueltos). A 8 con factor encadenado dudoso (Johnson & Johnson, Nucor, FedEx, Honeywell, Stellantis, Ultrapar, Ternium, CSN) se les sacó la ganancia por acción de la SEC hasta la próxima corrida.
- Calibración contra SSD sin cambios: 6,6 puntos, 12 de 21, ninguna a dos categorías.
- Pruebas: `tests/test_v1562_dividendo.py` (OK 26), `tests/test_v1563_sec.py` (OK 11).

### v1.5.66 — Estimaciones de todas las empresas, desvío recalculado y SEC informe por informe
- **Datos de Guille (11/11/2026):** estimaciones de analistas de 224 de 227 empresas (`data/estimaciones_analistas.json`, `data/historico/estimaciones.json`), tercera corrida de `bajar_sec.bat` y calibración.
- **Desvío estándar recalculado** con todas las empresas: 0,254 en 141 empresas generales (media 1,18; solo EE.UU.: 0,242) → `DESVIO_SALTO` = 0,25: la estimada entra de a poco entre 1,25 y 1,75 veces la contable.
- **Resguardo de moneda:** la excepción de los analistas solo corre con estados en dólares y sin ajuste de acciones por ADR (los analistas estiman en dólares por ADR; contra reales, yuanes o libras daba saltos falsos: Embraer, JD, GSK, Nokia).
- **SEC informe por informe** (`sec.eps_por_informe`, `factores_por_informe`, `llevar_a_base`): cada 10-K/20-F se lleva a la base de hoy de Yahoo con su propio factor, directo (años en común con Yahoo) o encadenado (años en común con un informe más nuevo). Resuelve splits que Yahoo no tiene, escisiones que Yahoo anota como split (DuPont) y cambios de relación del ADR (AstraZeneca, Telefônica Brasil). La unión SEC → Yahoo queda como red de seguridad.
- **ExxonMobil:** desde el 1/7/2026 cotiza como ExxonMobil Holdings Corporation (cambio de domicilio a Texas) y ese registrante todavía no tiene informes anuales: `bajar_sec.py` usa los de Exxon Mobil Corporation (`CIK_ANTERIOR`).
- Mientras tanto, sin ganancia por acción de la SEC: DuPont, AstraZeneca, GE y Dell (unión rara); vuelve en la próxima corrida.
- Calibración contra SSD: 6,6 puntos de diferencia media, 12 de 21 en la misma categoría, ninguna a dos (Chevron 87 → 90 = SSD).
- Pruebas: `tests/test_v1563_sec.py` (OK 9), `tests/test_v1562_dividendo.py` (OK 24).

### v1.5.65 — Score de Seguridad del Dividendo: sin escalón en la excepción de los analistas
- Pedido de Guille (10/11/2026: «PONELE UN DESVÍO ESTÁNDAR AL 1,5 Y LISTO»): la ganancia estimada entra de a poco entre 1,3 y 1,7 veces la contable (1,5 ± 0,2): a 1,3 veces pesa 0%, a 1,5 la mitad y desde 1,7 el 100% (`DESVIO_SALTO`, `peso_estimada`). 0,2 es el desvío estándar del salto en las 15 empresas de la calibración sin gastos extraordinarios (0,207; media 1,11); recalcularlo con las estimaciones de todas las empresas.
- Efecto en las 21 comparadas con SSD: Altria (salto 1,38, pesa 20%) 64 → 66; el resto igual. Diferencia media 6,8 puntos, 12 de 21 en la misma categoría, ninguna a dos.

### v1.5.63 — Años de la SEC: segunda corrida de Guille y control de la unión con Yahoo
- **Datos:** entra la segunda corrida de `bajar_sec.bat` (10/11/2026): 11 empresas con años nuevos (Altria, Berkshire, Morgan Stanley, American Express, Blackstone, HDFC, Itaú, Nu, Nomura, Sony, BIOX) y 76 con años rehechos (29 ADR con la ganancia por acción pasada a la base de Yahoo: TSMC ×5, Coca-Cola FEMSA ×80, Toyota ×10, HSBC ×5…).
- **Control nuevo de la unión SEC → Yahoo** (`sec.union_por_accion`): si la base por acción no se pudo verificar en un año en común y en la unión las acciones implícitas (resultado neto ÷ ganancia por acción) saltan menos de 0,6 o más de 1,6 veces, la ganancia por acción de la SEC queda afuera (los montos se guardan). Ya aplicado a Telefônica Brasil, DuPont, AstraZeneca, Cemex y Lloyds. Agnico Eagle (fusión con Kirkland Lake en 2022) y Corning (conversión de preferidas en 2021) tienen un salto real y quedan como están.
- Un factor entre 0,8 y 1,25 ya no se toma como otra base (los ADR van de 0,25 a 80): se deshizo en AmBev, Bradesco, Bunge y S&P Global.
- Calibración contra SSD sin cambios: 6,7 puntos de diferencia media (Altria ya tiene 13 años y sigue en 64). ExxonMobil sigue sin años de la SEC: falta ver su diagnóstico en `resultados_sec.txt`.
- Pruebas: `tests/test_v1563_sec.py` (OK 6 MAL 0).

### v1.5.62 — Score de Seguridad del Dividendo: excepción con la ganancia de los analistas y estimaciones por trimestre
- **Excepción del payout sobre ganancias** (decisión de Guille del 10/11/2026: «SÍ, DE ACUERDO CON TODO»; las que tuvieron pérdida «entrarían también»): si los analistas esperan para el año en curso una ganancia de **1,5 veces o más** la contable, o la contable fue pérdida, el payout se mide contra la estimada (`SALTO_ANALISTAS`). Resguardos: al menos 5 analistas (`MIN_ANALISTAS`), estimación de hace 130 días o menos (`VIGENCIA_ESTIMACION`, `estimacion_vigente`; vale también para la tendencia) y el dividendo cubierto por el flujo de caja libre (payout de flujo ≤ 100%). Bancos, REITs y utilities quedan afuera; los topes siguen con la ganancia contable. La conclusión lo dice: «paga el 49% de la ganancia que esperan los analistas para este año».
- Con las 21 empresas comparadas con SSD: AbbVie 66 → 81, Pfizer 48 → 60, Ford 29 → 40; diferencia media 7,4 → 6,7 puntos, 12 de 21 en la misma categoría, ninguna a dos.
- **`bajar_estimaciones.bat`** (nuevo): baja las estimaciones de analistas de todas las empresas de la app que pagan dividendo (Yahoo, gratis) y las suma al archivo histórico (`data/historico/estimaciones.json`, solo se agrega). Una vez por trimestre, después de los balances: el mail del día 1 de marzo, junio, septiembre y diciembre lo recuerda.

### v1.5.61 — Segunda calibración del Score de Seguridad del Dividendo: arreglos y decisiones de Guille
- **Decisiones de Guille (10/11/2026):** tendencia = estimación de analistas del año próximo contra la del año en curso («peras con peras»); dividendo variable = empresas no estadounidenses; **tabla de Damodaran de empresas chicas por debajo de US$1.000 millones de capitalización** («apliquemos desde 1 B»; `CHICA_MCAP`, `entrada()` pasa `market_cap`).
- **Historial de dividendos** (`analizar_dividendos`): la frecuencia de pagos se lee año por año (la más repetida entre el año anterior, ese y el siguiente; en empate, la del propio año). Ya no cuentan como recorte: el paso de pago anual a trimestral (McDonald's 2008: de 17 a 50 años sin recortar), el año del cambio de semestral a trimestral (Accenture 2019), una baja menor al redondeo de Yahoo (`REDONDEO`, Texas Instruments 2003: de 22 a 54 años), ni los pagos que faltan en el historial de una empresa que según el cache sigue pagando (`sigue_pagando`; Toyota, Sony, Honda, Siemens tenían 0 años pagando). Un pago suelto por año después de una suspensión sigue siendo suspensión (Ford 2020-21).
- **Conclusión:** con el tope «el dividendo supera lo que gana y lo que genera de caja» no se repiten los payouts (Vale) y no se dice dos veces «el dividendo» en la misma oración («…y pagarlo ya usa el 60% de su flujo…»).
- **SEC** (`data/sec.py`, `bajar_sec.py`): compara primero el resultado neto y alcanza con que coincida él o los ingresos (Altria, Diageo, Morgan Stanley, American Express, Berkshire y bancos quedaban afuera por cómo arma cada fuente las ventas); suma los conceptos «EarningsPerShareBasicAndDiluted» y «RevenueFromContractWithCustomerIncludingAssessedTax»; **pasa la ganancia por acción de la SEC a la base de Yahoo** (`factor_por_accion`: en los ADR la SEC informa por acción ordinaria y Yahoo por ADR, TSMC ×5, Coca-Cola FEMSA ×80); los años que ya vinieron de la SEC se rehacen en cada corrida (estado «corregido», `sec_corregido` en cambios.json); «sin datos» ahora dice qué trae el archivo (para entender ExxonMobil).
- **Datos:** entra el archivo histórico que bajó Guille el 10/11/2026 (dividendos, splits, precios mensuales, estados con años de la SEC para 293 empresas). A 24 empresas (ADR y algunas con cambios de acciones: TSM, KOF, CX, HSBC, HON, DD…) se les sacó la ganancia por acción de los años de la SEC hasta la próxima corrida de `bajar_sec.bat`, que la vuelve a poner en la base de Yahoo (anotado en cambios.json como `eps_sec_quitado`).
- **Segunda calibración contra SSD** (21 empresas): diferencia media 7,4 puntos, 13 de 21 en la misma categoría, ninguna a dos categorías. Opciones A (payout con ganancia ajustada de analistas), B (aumentos solo desde el último recorte) y C (FFO de los REIT de los informes de cada empresa) quedan para que decida Guille; ninguna está aplicada.
- Pruebas: `tests/test_v1561_dividendo.py` (OK 30 MAL 0).

### v1.5.58 — Score de Seguridad del Dividendo (cálculo, sin pantalla todavía), años viejos de la SEC y calibración contra SSD
- **Score de Seguridad del Dividendo, método v0.2** (`scoring/dividendo.py`): el método que aprobó Guille el 10/11/2026 (Geraldine Weiss + Simply Safe Dividends, documento «Score de Seguridad del Dividendo — Metodología») más los 3 ajustes que aprobó ese mismo día después de la primera calibración: cobertura con EBITDA en utilities y REITs, payout de flujo libre = el mejor entre 3 años y 12 meses, payout de ganancias = el mejor entre 12 meses y último año fiscal. Calcula score, categoría (5 cajitas) y la conclusión que va debajo. **Todavía no se muestra en la app:** primero se calibra con datos completos.
- **`bajar_sec.bat`** (nuevo, aprobado por Guille): suma al archivo histórico los años viejos de la SEC (gratis) de todas las empresas que presentan informes allí. Solo hacia atrás, en la misma moneda, sin tocar lo de Yahoo, y solo si en el año en común la SEC y Yahoo coinciden dentro de 5%. La ganancia por acción vieja se ajusta por los splits posteriores al informe. Resultado en `resultados_sec.txt`.
- **`calibrar_dividendo.bat`** (nuevo): calcula el score de las 22 empresas que Guille comparó con SSD usando toda la historia de dividendos (`bajar_historico.bat`), los años de la SEC y las estimaciones de analistas de Yahoo (se bajan en el momento y se guardan en `data/estimaciones_analistas.json`). Escribe `resultados_calibracion_dividendo.txt` y `data/calibracion_dividendo.json`. Con `--todas`, además calcula todas las empresas.
- Orden en la PC: `bajar_historico.bat` → `bajar_sec.bat` → `calibrar_dividendo.bat`, y mandar los archivos que salen.
- Arreglo: `data/damodaran.rating_sintetico` no devolvía nada cuando la cobertura caía justo en un borde (2,5x, 3x, 4,25x, 8,5x…). Ahora cada franja va desde su número (incluido) hasta donde arranca la siguiente (regla de bordes de Guille).
- Prueba: `tests/test_v1558_dividendo.py` (el ejemplo del documento da 86; recortes de JPMorgan 2009, Ford 2020 y 3M 2024; pago corrido de diciembre a enero; dividendo extraordinario; bordes; SEC).

### v1.5.57 — Decimales de los puntos de corte
- Guille (10/11/2026): con una sola cifra entera el corte lleva un decimal (1,4%, 2,7x, 9,9%); de 10 para arriba, entero (13,1% → 13%).

### v1.5.56 — Puntos de corte en los gráficos de Estados Financieros
- Los puntos de corte de Guille (Excel del 09/11/2026, vara «OK»: si la empresa cumple, PASA) en 13 gráficos: crecimiento de ingresos, liquidez, margen operativo, margen de flujo libre, ROE, ROIC, deuda neta / EBITDA, cobertura, dividendos / flujo libre, ROA, patrimonio / activo, payout y dividendos / flujo operativo. Fila: la industria de Damodaran de la empresa (72 industrias); si no está, su subgrupo o sector. «n/a» = sin línea.
- Estilo Simply Safe Dividends: frase «**Más de 13% es nuestra preferencia** para los fabricantes de maquinaria.» (alineada a la izquierda) y línea punteada con el número al costado. Cortes en números enteros. Si el corte queda por encima de todas las barras, la escala deja aire para que la línea no tape los números.
- Respaldo: `data/referencias/puntos_corte_2026-11-09.xlsx` (Excel original), `_metodo_2026-11-09.txt` (método) y `.json` (valores); lógica en `data/puntos_corte.py`.

### v1.5.55 — GE Vernova sin PER hasta abril de 2027 y cache del 09/11
- Aprobado por Guille (09/11/2026): el PER de GE Vernova se descarta a mano hasta los resultados del 1.er trimestre de 2027 (fines de abril de 2027). Su ganancia de 12 meses incluye 3.992 millones por revaluar Prolec GE y 330 por vender Proficy (1.er trimestre de 2026). Pasa de «Tendencia a infravalorada» (60,3) a «Parece bien valuada» (54,9).
- Cache del 09/11/2026 (corrido por Guille con la v1.5.54).

### v1.5.54 — Referencias de industria de GuruFocus y Finviz para las empresas sin historia propia
- Decisión de Guille (09/11/2026). Para las 51 empresas sin historia propia suficiente, cada múltiplo se compara contra: PER, P/FCF, P/B y P/S = mediana de su industria en **GuruFocus** (si falta o es un disparate, su sector en GuruFocus; si tampoco, la referencia de antes); PEG = **Finviz** (GuruFocus no lo da), con la misma cascada; EV/EBITDA y el resto = como antes (empresas de la app; el EV/EBITDA de GuruFocus está roto porque mete empresas con EBITDA negativo).
- **Franja anti-disparates**: PER y P/FCF entre 5 y 50, PEG entre 0,3 y 5, P/B entre 0,5 y 20, P/S entre 0,1 y 20. Fuera de eso el valor no se usa.
- Tablas en `data/referencias/` (`gurufocus_2026-11-09.json`, `finviz_2026-11-09.json`; se usa la más nueva), regla en `data/referencias_externas.py`. Se renuevan una vez por año (noviembre).
- **Boeing**: PER descartado a mano hasta los resultados de fines de enero de 2027 (ganancia inflada por la venta de Jeppesen).
- Cambian de categoría 9 empresas: UPST, TWLO, TEAM y BB empeoran; BA, GEV y CDE mejoran; NIO y BMNR pasan a «Parece bien valuada». La ficha dice «de su industria» cuando la referencia es de la industria.

### v1.5.53 — Sin «Ideal» en los gráficos
- Guille (09/11/2026): «sacale esos ideales hasta que lo resuelva» (a JNJ le pedía un margen operativo de 30%: es la suma de toda su industria, no un ideal). Las líneas de referencia quedan apagadas (`MOSTRAR_REFERENCIAS = False` en `ui/estados_visual.py`); el formato visual queda listo para cuando decida la referencia.

### v1.5.52 — Explicaciones al pasar el mouse, «Ideal: más de», carga más rápida
- **Explicación de cada solapa** (empresa y ETF) al pasar el mouse por su título, hacia arriba. En el celular sigue arriba de cada solapa. En Estados Financieros, cada subsolapa (Resultados, Balance, Flujo, Ratios) tiene su propia definición.
- **Líneas de referencia**: dicen «Ideal: más de X» (al pasar el mouse: promedio de la industria según Damodaran).
- **Score de calidad** centrado entre el texto y el borde en «En pocas palabras».
- **ETFs**: la solapa se llama «Análisis Fundamental», como en las empresas, y está solo en los que tienen su informe (hoy, los 11 de sectores).
- **Logo de ASML**: el que mandó Guille; `descargar_logos.py` ya no lo pisa (`MANUALES`).
- **ROIC**: cuando Yahoo trae un capital invertido roto (menos del 90% del patrimonio), se usa deuda + patrimonio. ASML (12 meses) pasaba de 642% a 52%.
- **Rapidez**: la ficha de la empresa ya no espera el paquete de Yahoo si tiene el guardado (lo renueva en segundo plano); precios en pesos y noticias también en segundo plano; un fallo de la foto del CEO se recuerda 30 minutos.
- Pruebas: `tests/test_v1552_solapas_rapidez.py`.

### v1.5.51 — Sin líneas con medianas de la app
- Se sacan las líneas de referencia armadas con la mediana de las empresas de TodoCedears (v1.5.50). Guille (08/11/2026): «no considero que esté bien usar promedios de TodoCedears para esto, estamos concluyendo referencias con muestras muy chicas». Vuelve lo de la v1.5.49: línea solo donde Damodaran calcula igual que nosotros (márgenes y ROE). Queda a su decisión cómo sumar el resto (ver PENDIENTES).

### v1.5.50 — Análisis de ETF y líneas de referencia en todos los ratios
- **Análisis del ETF** (solapa nueva en la página de cada ETF, con PDF para bajar): qué replica, qué tiene adentro (torta de industrias y 10 principales posiciones), cuánto cuesta y cómo se compra, rendimiento contra el S&P 500 a la misma fecha, dividendos, rol en la cartera, pros y contras, riesgos y conclusión. Modelo aprobado por Guille (XLV). Primera tanda: los 11 fondos de sectores de State Street (XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY). Informes en `data/analisis_etf.json`, armado en `ui/etf_informe.py`, PDF con `generar_informe_etf.py` (en `static/informes_etf/`; cada versión queda en el archivo histórico como `ETF-<TICKER>`). Los ETF sin informe muestran que está en preparación.
- **Líneas de referencia en todos los ratios**: donde Damodaran no calcula el número igual que nosotros (ROIC, deuda neta/EBITDA, cobertura de intereses, liquidez, margen de flujo libre, payout, ROA, solvencia), la línea es la **mediana de las demás empresas de la app del mismo sector** (bancos y aseguradoras: de las demás financieras), con la misma fórmula, el último año fiscal y al menos 5 empresas. Los REITs (hay 3) siguen sin esas líneas. Al pasar el mouse dice de dónde sale y cuántas empresas son.
- Pruebas: `tests/test_v1550_etf_informes.py` (y `test_v1549` actualizado).

### v1.5.49 — Estados por tipo de empresa, Ratios visual, precio vs fundamentales, piloto de la SEC
- **Estados Financieros**: cada subsolapa muestra lo que dice ese estado (montos) y Ratios pasa a ser visual (9 gráficos) con la tabla debajo. Tres familias: general, financiera (bancos, aseguradoras: sin costo de ventas, resultado operativo, EBITDA ni flujo libre; con patrimonio sobre activo y ROA) y REIT (EBITDA, flujo operativo por acción, dividendos sobre flujo operativo).
- **Línea de industria rigurosa**: solo donde Damodaran calcula el número igual que nosotros (márgenes bruto, operativo, neto y EBITDA; ROE). Sin ROIC (Damodaran resta la caja), sin cobertura (usa resultado después de impuestos), sin leyenda; el detalle aparece al pasar el mouse. Valores de industria ≤ 0 no se usan (ROE de −0,2% de «Computers/Peripherals»). La tabla de Ratios aplica lo mismo.
- Cobertura de intereses: cuando la fuente no trae el gasto por intereses (Apple 2024-2026) se explica en el gráfico.
- **Precio vs fundamentales del negocio** (solapa Valuación, `ui/precio_vs.py`): cambio % desde el primer cierre fiscal, por defecto contra la ganancia por acción; se puede elegir ventas o flujo libre por acción, o las tres (sin recargar). Usa los cierres mensuales del archivo histórico.
- `bajar_fichas` guarda el mes de cierre del año fiscal (`mes_cierre_fiscal`).
- **Piloto de la SEC** (`piloto_sec.bat`): baja los informes anuales de 10 empresas desde la SEC y los compara con Yahoo; no cambia nada de la app.
- Recordatorio mensual por mail (día 1, 8:37) con lo que hay que correr y los pendientes.
- Pruebas: `tests/test_v1549_estados_familias.py`.

### v1.5.48 — Archivo histórico propio
- **`data/historico/`** (ver su LEEME): todo lo que se baja se guarda para siempre y solo se agrega. Años fiscales de los estados de las 323 empresas (ya hay 5 con un año que Yahoo dejó de traer, como Apple 2022), una foto por mes de precio, múltiplos, score, categoría, ETFs y fichas (octubre y noviembre 2026), las 306 versiones de los informes, y — con el nuevo `bajar_historico.bat` — precios mensuales, dividendos y splits de toda la historia.
- **Splits**: precios y dividendos guardados se ajustan solos al aparecer un split nuevo; en los estados, la ganancia por acción y la cantidad de acciones de años guardados se ajustan por los splits posteriores a su captura; las fotos, al leerlas.
- Correcciones de años ya guardados (más de 5%) quedan anotadas en `cambios.json`; un dato vacío nunca borra uno guardado; no se mezclan monedas.
- Todos los `.bat` suman al archivo solos; la ficha muestra los años guardados que Yahoo ya no trae.
- BB, MUX e IREN figuran como acciones ordinarias (no ADR).
- Pruebas: `tests/test_v1548_historico.py`.

### v1.5.47 — Atrás · Inicio, Ideas con la estética de la tabla, estados financieros visuales
- **«← Atrás · ⌂ Inicio»** en azul en todas las páginas (fichas de empresa y ETF, Ideas, Mapa de Calor, Evalúa tu Portfolio, Quiénes Somos). «Atrás» vuelve a la página anterior del sitio (historial del navegador, `SCRIPT_ATRAS`); si se entró directo, va a la página madre. Reemplaza «← Volver a…» y «Volver al inicio» (`nav_html` en ui/marca.py).
- **Ideas de Inversión**: tablas con la estética de la principal (títulos celestes centrados, explicación al pasar el mouse, orden al tocar el título con `?orden=&dir=`), columnas Valoración, Puntaje de calidad y Dividend Yield; en Dividendos Altos, columna «Tipo» (Empresa / ETF); tipografía de la app.
- **Estados Financieros**: subsolapas Estado de Resultados · Balance · Estado de Flujo de Efectivo · Ratios Financieros; en cada una, 6 gráficos de barras (4 años + últimos 12 meses, con explicación y referencia) y la tabla debajo (`ui/estados_visual.py`, `tab_estados_parte`).
- Barra de mercados: título, número y variación centrados.
- Datos: `paquetes_yahoo.json` (estados de las 323) y `fichas.json` (323) del 08/11/2026.
- Pruebas: `tests/test_v1547_nav_estados.py`.

### v1.5.46 — Competidores de un vistazo, Ideas más arriba y cache nuevo
- **Competidores** (decisión de Guille, 08/11/2026): Empresa · Ventas (crecimiento anual, 3 años) · EPS (crecimiento anual, 3 años) · Margen operativo · ROIC · Deuda neta / EBITDA · Dividend Yield · Score de calidad · Valoración. Se sacan P/E, EV/EBITDA, P/FCF y capitalización. Los números van centrados y se pintan contra el propio grupo: verde el mejor tercio, rojo el peor. Salen de los estados guardados (`data/paquetes_yahoo.json`, `metricas_competidor` en ui/ficha.py).
- **Ideas de Inversión**: orden Reyes · Aristócratas · Aspirantes · Dividendos Altos · Fundamentales Fuertes; el título y «Volver al inicio» en la misma fila, mosaicos más compactos (entran casi enteros en la pantalla).
- **Cache** del 08/11/2026 con las 323 empresas (incluye la tanda 3).
- Decisiones confirmadas: corte de Dividendos Altos en 4%; la cita de la gerencia va en los informes nuevos (no se rehacen los anteriores).
- Pruebas: `tests/test_v1546_competidores.py`.

### v1.5.45 — Listas de Ideas de Inversión cargadas por Guille
- **Aristócratas (68), Reyes (60) y Aspirantes (414)**: listas completas al 08/11/2026 enviadas por Guille, guardadas enteras en `data/ideas_listas.json`; la app muestra solo las que tiene cargadas (hoy 26, 16 y 45). Si se suma un CEDEAR que está en una lista, aparece solo.
- **Aspirantes** = las de su lista que no son Aristócratas ni Reyes, ordenadas por rendimiento por dividendo (su lista no trae los años).
- **Dividendos Altos** se arma en el momento con el rendimiento de hoy (dividendo anual sobre el precio actual), en empresas y ETFs: si el precio sube, el rendimiento baja y puede salir de la lista. La columna Div. Yield de la tabla de ETFs también usa el precio de hoy.
- Aristócratas y Reyes muestran los años y además el Div. Yield de hoy.
- Pruebas: `tests/test_v1545_listas_guille.py`.

### v1.5.44 — Ideas de Inversión, Dividend Yield en ETFs y palabras de la gerencia
- **Ideas de Inversión** (`?pagina=ideas`, `ui/ideas.py`): cinco mosaicos con dibujo, título, texto y cantidad: Aristócratas del Dividendo (25+ años subiendo el dividendo y en el S&P 500), Reyes del Dividendo (50+ años), Aspirantes del Dividendo (10 a 24 años), Dividendos Altos (4% o más; única lista con ETFs) y Fundamentales Fuertes que podrían estar infravalorados (calidad Excelente o Muy buena según el Análisis Fundamental y valoración infravalorada o con tendencia). Al tocar uno se ve la lista. Las listas de años vienen de `data/ideas_listas.json` (con fuente y fecha; actualizar una vez por año, en febrero).
- **ETFs**: columna Div. Yield en la tabla (dato de Yahoo, ordenable).
- **Análisis Fundamental**: recuadro «En palabras de la gerencia» con una frase textual del CEO (o del directivo que habló) del último comunicado de resultados, con fuente; también en el PDF. Cargado en AMGN, ANET, SHOP, PFE, QCOM, MCD, NVO y COP. Regla nueva en el prompt.
- Pruebas: `tests/test_v1544_ideas_cita.py`.

### v1.5.43 — Más rápida, generar_cache que no se cuelga y arreglos visuales
- **generar_cache**: muestra el avance empresa por empresa; si una tarda más de 150 s la saltea y usa su dato anterior; si se traban 6 seguidas deja de pedir (Yahoo trabado) y usa el dato anterior para el resto; guarda el avance en `data/cache_parcial.json` y, si se corta, la próxima corrida del mismo día sigue desde ahí. Muestra la versión de Python.
- **Rapidez**: la barra de mercados ya no frena la página (si no está guardada, se reserva su lugar y se completa al final) y los precios de hoy se empiezan a bajar al mismo tiempo que la barra (antes, uno detrás del otro).
- **Mapa de calor**: el buscador va en la misma fila que el título y el interruptor Empresas | ETFs.
- **Noticias**: cada nota con el título arriba y, debajo, la etiqueta de la empresa y el medio con la hora; tres columnas del mismo ancho.
- **Calendario**: el buscador por ticker es una caja blanca chica con lupa (antes, una franja gris a todo el ancho).
- **Evalúa tu Portfolio**: sin la raya verde en el botón; en lugar de «Empresas · Exchange Traded Funds (ETFs)» va una casita «Volver al inicio» (también en Quiénes Somos e Ideas).
- **Logos**: ASML y SPCX se vuelven a bajar siempre por el dominio de la empresa. Subidos los logos nuevos (59), fichas y datos de Yahoo de los 96 ETFs.
- Pruebas: `tests/test_v1543_rapidez_visual.py`.

### v1.5.42 — 9 informes renovados con el último trimestre
- Renovados con el comunicado oficial de resultados de esta semana: ANET, SHOP, PFE, QCOM, MCD, NVO, COP y SONY (AMGN ya en la v1.5.41). Cada uno guardó su informe anterior, que se descarga desde la ficha.
- PBR se renueva después del 10/11/2026, cuando presente el tercer trimestre.
- Gráficos de empresas con estados en otra moneda (Novo, Sony, Petrobras…): el título dice la moneda real (coronas danesas, yenes, reales) en vez de «millones de dólares».

### v1.5.41 — Informes anteriores y ajustes del Análisis Fundamental
- **Informes anteriores**: al renovar un informe, el viejo se guarda entero (`data/analisis_anteriores.json`) y en PDF (`static/informes/<TICKER>_<aaaa-mm-dd>.pdf`). En la ficha, «informe anterior (fecha)» del recuadro «Desde el último análisis» va subrayado y en azul y descarga ese PDF; al final hay una lista «Informes anteriores» que se va acumulando. El PDF del informe actual también la lista (con link cuando la app tenga su dirección pública: `APP_URL` en `data/analisis_fundamental.py`).
- **Gráficos en el PDF**: no salían por un error interno (la letra negrita no estaba definida al dibujarlos). Arreglado.
- **% pegado al número** en todo el Análisis Fundamental (ficha y PDF): «8%», no «8 %».
- Se sacan «Calidad del Negocio: …» junto a «Conclusión» (ficha y PDF) y la línea «Los números son del día de descarga» del PDF.
- Prompt: registro un poco más técnico (medicamentos, no remedios; términos correctos explicados), año de los hechos significativos («Horizon (2023)») y % pegado.
- Amgen: informe renovado con el tercer trimestre de 2026 (comunicado del 03/11/2026).
- Pruebas: `tests/test_v1541_informes.py`.

### v1.5.40 — 30 ETFs más (sin CEDEAR)
- **Se cargan en la tabla de ETFs los 30 ETFs de la lista de Rava que no estaban**: EIDO, EWG, EWH, EWQ, EWT, EWU, EWW, EZA, EZU, INDA, MCHI, VWO (países y mercados), FXA, FXB, FXC, FXE, FXF, FXY, UUP (monedas), BNO, CPER, DBC, PALL, PPLT, UNG (materias primas) y BITO, BITQ, ETHE, FBTC, GBTC (cripto).
- **Ninguno tiene CEDEAR** (no figuran en la lista de BYMA, ni en los CEDEARs de Rava, ni en Balanz): en la tabla salen con la etiqueta «Sin CEDEAR: solo por mesa del broker» y sin ratio.
- **Categoría nueva: Monedas** (FXA, FXB, FXC, FXE, FXF, FXY, UUP), igual que la sección «Monedas y divisas» de Rava. Los demás entran en las categorías que ya existían.
- Sin torta de países en los que no tienen empresas adentro (monedas, materias primas, bitcoin y ether). Los de un solo país (Alemania, Francia, Reino Unido, Hong Kong, Taiwán, México, Sudáfrica, Indonesia, India, China) la muestran al 100 %.
- Descripciones, gestores y mercados: solo lo que se sabe seguro; web oficial y comisión quedan vacíos hasta correr `bajar_etfs_yahoo.bat` con los 30 tickers.
- Pruebas: `tests/test_v1540_etfs_rava.py`.

### v1.5.39 — HWM, VXX y ajustes a la Tanda 3
- **Tanda 3: quedan 58 empresas.** Se sacaron ELPC (Copel) y AXIA (Eletrobras), por pedido de Guille (07/11/2026): Rava no muestra ratio u operaciones de ellas.
- **HWM (Howmet): ratio 52:1**, dato de Guille (no figura en BYMA, Balanz ni Rava con un valor que cierre).
- **VXX** (iPath Series B S&P 500 VIX Short-Term Futures ETN, de Barclays) entra a la tabla de ETFs en una categoría nueva, **Volatilidad** (ícono propio). Es un ETN, no un ETF; sigue futuros del VIX de corto plazo, cobra 0,89% anual, ratio 5:1, y la descripción advierte el riesgo de crédito del emisor y la pérdida de valor por la renovación de contratos. Va en `SIN_PAISES`. Falta `bajar_etfs_yahoo.bat VXX` en la PC de Guille.
- BAK, PAC, SDA y URBN: Guille confirmó que están bien (solo están «desarbitrados»: su dólar implícito se aparta del resto). Se dejan como están.
- Quedan fuera por decisión de Guille: GOGLB y DJNJ3 (Rava), EA, y las que están en la app pero Rava no lista (AKO.B, HDB, DBA, DBB, ILIT, JMOM, REMX, WEAT se mantienen).
- Pruebas: `tests/test_v1537_tanda3.py` (58 empresas, HWM, VXX) y `tests/test_cobertura.py`.

### v1.5.38 — ratio de SBS y cruce con Rava
- **SBS (Sabesp): ratio 1:2**, según Rava (07/11/2026). Se comprobó con el dólar implícito que muestra Rava (1.671,88), igual que el resto.
- **Cruce de la lista completa de Rava (422 CEDEARs) contra la app:** todos los ratios cargados coinciden con Rava. KEEL (1:5), TRV (6:1) y EMBJ (1:1) también quedaron confirmados.
- **Sin cambios en lo demás:** HWM (Rava dice 1:1 con un dólar implícito de 31,94, que no cierra), ELPC y AXIA (sin ratio ni precio en Rava) siguen sin dato.

### v1.5.37 — Tanda 3: 60 empresas nuevas (cruzadas con la lista de Balanz)
- **Se suman 60 CEDEARs:** AAP, ABEV, AGRO (BYMA: ADGO), AEG, AKO-B (AKO.B), ARCO, ASR, BAK, BB, BBD, BIOX, BMNR, BSBR, CAAP, CAR, CLS, CX, E (Eni), ELPC (Copel, antes ELP), EMBJ (Embraer, antes ERJ), GGB, GLNG, GLOB, GPRK, HUT, IREN, JMIA, JOYY, KEEL (Keel Infrastructure, antes Bitfarms), KEP, KOF (KOFM), LAR, LND, MFG, MUX, NG, NMR, NOK (NOKA), ONDS, PAC, PBI, PKX (PKS), RIOT, SATL, SBS (Sabesp), SDA, SID, SPCE, SUZ, TS (TEN), TIMB, TV, TX (TXR), UGP, VIST, VIV, WB (WBO), XRX (XROX), TRV (Travelers, BYMA: TRVV) y AXIAY (AXIA Energia, ex Eletrobras; BYMA: AXIA).
- **Grupos:** los del Excel de Guille (06/11/2026). Cambios que él pidió: IREN → Pagos y datos, XRX → Industrial, KEEL → Hardware y servicios TI. EMBJ → Industrial; ELPC, SBS y AXIAY → Utilities; TRV → Bancos y seguros; E → Energía.
- **No se cargan** (decisión de Guille): BRFS, CAJ, CBRD, EBR, AOCA, AUY, FMCC, FNMA, HNPIY, SHPW, YZCA; además LFC, PTR, SNP, ORAN, TTM, PSO y TIIAY porque no figuran en la lista de Balanz. DJNJ3: descartado.
- **Sin ratio (no se inventa):** ELPC, SBS y AXIAY (símbolos nuevos que no están en el PDF de BYMA del 16/09). KEEL lleva el 1:5 del PDF, de antes del cambio de nombre: confirmar. HWM sigue pendiente (ratio). VXX pendiente (falta elegir su categoría de ETFs).
- **Cobertura contra Balanz:** se pasó la lista de CEDEARs de Balanz (415) contra la app; quedan por decidir 18 acciones que cotizan en Brasil o en Europa/Asia (ver `control_cobertura.py`).
- **Falta (en la PC de Guille):** `generar_cache.bat`, `bajar_fichas.bat`, `descargar_logos.bat` (y `descargar_logos.bat ASML SPCX`); hasta entonces las 60 no aparecen en la tabla. Varias tienen pérdidas o poca historia.
- Prueba nueva: `tests/test_v1537_tanda3.py`.

### v1.5.36 — celu: pantalla de inicio, «Aguarde» y logo de ASML
- **Inicio en el celu**: ahora muestra, igual que en la compu, el mosaico «Evalúa tu Portfolio» (tres tortas + tabla de empresas con su valoración, sin la columna Dividendo) y debajo el celular de Microsoft. Antes en el celu solo se veía el celular.
- **«Aguarde mientras se cargan los datos…»**: se veía tarde (o no se veía) en el celu porque la barra de dólares/índices espera hasta 8 s la primera vez. Ahora el aviso sale antes de la barra y se borra cuando ella está lista.
- **ASML**: `descargar_logos.py` lo baja por el dominio de la empresa (como SPCX), porque la fuente anterior traía el logo con fondo negro. Hay que correr `descargar_logos.bat ASML SPCX` y subir `static/logos/`.
- Prueba: `tests/test_v1536_inicio_celu.py`.

### v1.5.35 — noticias: columnas con distinto ancho
- Panel de Noticias del Día: Locales (trae menos notas) más angosta y Estados Unidos / Resto del mundo más anchas, así entran todas las notas sin que se aplaste ninguna; en pantallas de poca altura las letras y el espaciado se achican un poco.

### v1.5.34 — calendario de cuadraditos, globitos hacia abajo, índices solo con %, menú que se cierra
- **Calendario Financiero** (franja negra): se despliega desde arriba a todo el ancho y ahora es un calendario de cuadraditos: una solapa por mes (noviembre, diciembre, enero), cada día es un cuadrado con las empresas que presentan resultados (botones que llevan a su ficha; borde punteado = fecha estimada) o los eventos económicos. Hoy va en verde. En el celular vuelve a ser una lista (`calendario_grilla_html`, `economico_grilla_html` en `ui/calendario.py`).
- **Noticias y Calendario** llegan casi hasta el pie de la pantalla (antes quedaba un hueco abajo).
- **Títulos de la tabla** (Empresa, Precio, Cap. Bursátil…): la explicación al pasar el mouse ahora sale HACIA ABAJO (globito propio, `css_ayudas` en `ui/tabla_visual.py`; antes era el de Streamlit, que salía hacia arriba). Vale para empresas y ETFs.
- **Barra de mercados:** los índices muestran solo el porcentaje del día (sin la variación en puntos).
- **Menú de las tres rayitas:** Quiénes Somos, Nuestras Redes, Abrí una Cuenta, Contactanos y Comentarios se abren con un toque y se guardan con otro (cada ítem tiene su etiqueta de «abrir» y de «cerrar»).
- **Mapa de Calor:** letra más chica y fina (antes, negrita pesada), y más aire entre el buscador y el título para que no se toquen.
- Prueba nueva: `tests/test_v1534_calendario_menu.py`.

### v1.5.33 — menú lateral simplificado y nombres nuevos en la franja negra
- **Franja negra:** «Mapa de Calor · Noticias del Día · Calendario Financiero · Ideas de Inversión · Evalúa tu Portfolio». Con los nombres más largos, en pantallas de 901 a 1340 px la franja se compacta (logo y letras más chicas) para que entren todos los íconos; en el celular los botones siguen en una fila que se desliza.
- **Menú de las tres rayitas:** quedan solo Quiénes Somos, Nuestras Redes, Abrí una Cuenta, Contactanos y Comentarios (ya a la vista, sin el desplegable «Sobre Nosotros») y la versión. Noticias, Calendario, Mapa, Ideas y Evalúa tu Portfolio se sacaron (ya están en la franja).
- **Fair Value (decisión de Guille, 05/11/2026):** por ahora no se toca: sigue contra la mediana de la industria. Se ve más adelante (en especial las 9 empresas que quedan con todos los métodos en el piso).

### v1.5.32 — resumen de FISV y «Volver» + buscador en una fila
- **FISV sin resumen:** Yahoo no trae el perfil de FISV (ticker nuevo de Fiserv). Se agregó `data/fichas_manuales.json` (datos cargados a mano con su fuente: formulario 10-K 2025 de Fiserv) y `data/fichas.py` lo usa para completar SOLO lo que falta (lo de Yahoo nunca se pisa), así que `bajar_fichas.bat` puede rehacer `fichas.json` sin perderlo. Ahora las 265 empresas tienen resumen.
- **Buscador encimado en las fichas de empresa y de ETF:** flotaba a una altura fija y, según la pantalla, quedaba sobre otra cosa. Ahora «← Volver…» y el buscador van juntos en una sola fila (`render_fila_volver` en app.py, `.st-key-fila_volver` en `ui/marca.py`): si el «Volver» se corre, el buscador se corre con él. En el celular quedan uno debajo del otro.

### v1.5.31 — logo equivocado de SPCX
- Con SPCX, parqet devolvía el logo de «AXS» (el ticker SPCX era de un ETF viejo). Se sacó ese archivo (la app muestra las iniciales hasta que haya uno bueno) y `descargar_logos.py` ahora baja los tickers de `SOLO_POR_DOMINIO` (SPCX) solo por el dominio de la empresa (spacex.com). `descargar_logos.bat` acepta tickers: `descargar_logos.bat SPCX`.

### v1.5.30 — datos de las 265 empresas y «Mapa de Calor» en la franja negra
- Datos nuevos de los `.bat` de Guille (05/11/2026): `data/cache_datos.json` (265 empresas), `data/fichas.json` (265 fichas) y los logos (`static/logos`, 265 PNG).
- «Mapa de Calor» pasa a la franja negra, a la izquierda de Noticias (y sigue en el menú de las tres rayitas). Se escribe con las dos mayúsculas.
- El mapa se achicó (ancho máximo 1.120 px y más bajo) para que entre entero en la pantalla de una compu.

### v1.5.29 — mapa de calor, variación del día, noticias en 3 columnas, buscador en su lugar
- **Variación del día junto al precio** (pedido de Guille): «+1,2%» en verde / «-0,8%» en rojo, contra el cierre anterior. Va al lado del precio en la ficha de empresa y de ETF, y debajo del precio en las tablas de empresas y ETFs. Sale de la misma bajada de precios de hoy (Yahoo: la barra anterior de los 5 días; Stock Analysis de respaldo: el «+x (y%)» de la página). Si la fuente no la trae no se muestra nada (nunca se inventa). Código: `data/precios_vivos.py` (`var_dia`), `ui/tabla_visual.py` (`var_html`).
- **Mapa de calor** (`?pagina=mapa`, menú de las tres rayitas → «Mapa de calor»): empresas (tamaño = capitalización, grupo = sector) o ETFs (tamaño = AUM, grupo = categoría), coloreados por la variación de hoy (rojo/gris/verde, tope en ±3%). Se calcula acá (treemap «squarified») y se dibuja con HTML puro, sin librerías de gráficos; versión de compu y versión de celular. Cada recuadro abre la ficha. Tamaño suavizado (potencia 0,6) para que se vean las chicas; la nota al pie lo dice. Código: `ui/mapa_calor.py`.
- **Noticias**: el panel se despliega desde arriba, cubre casi todo el ancho y muestra los tres bloques en 3 columnas (en el celular siguen apilados).
- **Buscador** de las fichas y demás pantallas: vuelve a su lugar (a la izquierda, junto a «Volver»), ya no al extremo derecho.
- `config/mercados.py`: LAC (Lithium Americas, Canadá/NYSE) es acción ordinaria, no ADR (lo marcó `bajar_fichas`).
- Prueba nueva: `tests/test_v1529_variacion_mapa.py`.

### v1.5.28 — noticias sin pie y sin lista de medios
- Pedido de Guille: el recuadro «Noticias Calientes del día» ya no lleva el párrafo del pie («Fuentes: … Es información, no una recomendación…») ni la lista de medios al lado del título de cada bloque (Locales, Estados Unidos, Resto del mundo). Cada nota sigue nombrando su medio junto a la hora. Si un bloque no responde, el mensaje es genérico, sin nombres de medios.

### v1.5.27 — noticias: el tema del día abre cada bloque; diagnóstico de fuentes
- **Problema (pantalla de Guille del 04/11):** la victoria demócrata dominaba el día y ninguna nota de ese tema abría los bloques. La comparación de palabras de la v1.5.24 no la veía: «tras las elecciones en EEUU» (Ámbito), «resultados electorales» (CNBC) y «triunfo de los demócratas a medio plazo» (SCMP) comparten una sola palabra.
- **Arreglo (`ui/noticias.py`):** lista de temas grandes (`_TEMAS`: elecciones, Fed y tasas, inflación, aranceles, petróleo, guerra, empleo, cierre de gobierno) con las palabras que los nombran en castellano e inglés. `tema_del_dia`: el que nombran más medios distintos (mínimo 2) en las últimas 24 h de todos los bloques. Cada bloque abre con su mejor nota sobre ese tema (`_elegir_por_tema`); si el bloque no tiene ninguna, queda la tendencia por palabras de siempre. Sigue valiendo una nota por ticker y por historia y el tope de 2 por medio.
- **Diagnóstico:** con `?debug=1` aparece «Noticias: n de m fuentes respondieron» con cada fuente (✅/❌). Sirve para saber qué medios bloquean al servidor (en la captura de Guille, Locales salió solo con Ámbito).
- Prueba nueva: `tests/test_v1527_tema.py`.

### v1.5.26 — Tanda 2: 50 empresas nuevas
- **Se suman 50 CEDEARs** (SPCX, HOOD, MSTR, CRWV, RBLX, RKLB, OKLO, NBIS, FSLR, XPEV, NIO, SE, TCOM, STNE, XP, PAGS, EFX, ZM, UPST, HIMS, PATH, AI, ETSY, TEM, ASTS, RGTI, B, KGC, HMY, GFI, PAAS, CDE, HL, MP, NXE, LAC, FMX, STLA, HMC, ERIC, PHG, NGG, GT, HOG, ANF, URBN, YELP, TRIP, XYZ, KB). Grupo de puntaje según el Excel de Guille (04/11/2026): lo amarillo quedó como se propuso y lo naranja se cambió como él lo dejó.
- **Grupos que cambiaron respecto de la propuesta:** CRWV → Software y nube; NBIS → Comunicación; STNE, PAGS y XYZ → Software y nube (Yahoo los ubica en Tecnología); EFX → Industrial; ASTS → Hardware y servicios TI; TRIP → Consumo Discrecional. UPST → Pagos y datos (inferido: su celda decía «Credit Services / Financial Services» sin nombrar el grupo; confirmar).
- Se cargaron: ratios (`data/cedears.csv`, del PDF de BYMA), industria en castellano (`config/industrias.py`, solo informativa), dominio para el logo (`ui/logos.py`), ADR o no (`config/mercados.py`), nombres para las noticias (`ui/noticias.py`) y la industria y región de Damodaran (`data/damodaran_mapa.py`, PROPUESTA como el resto). Cobertura de BYMA: 322 en la app, 77 pendientes (tanda 3 en adelante).
- **Falta (en la PC de Guille):** `generar_cache.bat`, `bajar_fichas.bat`, `descargar_logos.bat`; hasta entonces las 50 no aparecen en la tabla. Varias tienen pérdidas o poca historia (SPCX, CRWV, OKLO, RGTI, ASTS, NXE, MSTR…): pueden quedar con datos insuficientes.
- Prueba nueva: `tests/test_v1526_tanda2.py` (grupo de cada una, ratio, industria, logo, noticias, ADR).

### v1.5.25 — noticias: sin etiqueta de tendencia
- Se sacó la etiqueta naranja «Tendencia del día» (pedido de Guille): el dibujo de las notas queda como estaba; la tendencia sigue yendo primera en cada bloque. En Estados Unidos el rótulo nombra primero a Investing.com.

### v1.5.24 — noticias con varios medios y tendencia del día; industrias de Damodaran de la tanda 1
- **Noticias (pedido de Guille):** cada bloque junta varios medios y **abre con la tendencia del día**: la historia que cubren más medios distintos (hoy, por ejemplo, la victoria demócrata), haya o no empresas del screener. Cantidad: **3 notas en Locales, 5 en Estados Unidos y 5 en Resto del mundo**.
  - Locales: Ámbito, iProfesional y La Nación. Estados Unidos: CNBC, MarketWatch e Investing.com en español. Resto del mundo: CNBC (Mundo, Europa, Asia), BBC, The Guardian, DW y South China Morning Post. Quedaron afuera Yahoo Finance (el feed da error 404 y bloquea a los servidores), elEconomista, Euronews y Nikkei (sin fecha).
  - Después de la tendencia sigue la regla de siempre (empresas del screener, portada, más recientes), **una sola nota por empresa** (la más relevante) y **una sola nota por historia** (la misma noticia de dos medios, o de dos bloques, sale una vez). Con varios medios ninguno pasa de 2 notas por bloque, salvo que los otros no respondan: ahí lo llenan los que sí. Ámbito (Locales) y CNBC (Estados Unidos y mundo) quedan como respaldo conocido.
  - Cada nota nombra su medio; las de Investing.com en español no se traducen. La tendencia se detecta comparando palabras de los titulares (≥2 palabras importantes en común); no es perfecta, y si ninguna historia la cubren al menos 2 medios, no se marca tendencia. Se bajan hasta 19 feeds en paralelo (espera de 8 s por feed).
  - Se agregaron los nombres de las 49 empresas de la tanda 1 para que sus noticias cuenten como «del screener».
  - **Pendiente:** revisar los términos de uso de cada medio para mostrar título + link (igual que con el Excel). No se pudo probar en vivo desde el servidor de la app (acá no hay salida a internet); las 21 fuentes se probaron en la PC de Guille con `probar_fuentes_rss.bat`.
- **Damodaran:** las 49 empresas de la tanda 1 ya tienen su industria (propuesta, igual que el resto) y su región (BCS, LYG y VOD con Europa; AMX, BIDU y JD con emergentes; CCJ con Australia/Nueva Zelanda/Canadá). Prueba nueva: `tests/test_damodaran_mapa.py` (nombres exactos de la planilla, ninguna empresa sin industria).
- Pruebas nuevas: `tests/test_v1524_noticias.py` (40 controles con titulares reales del 04/11).

### v1.5.23 — calendario más simple y probador de fuentes de noticias
- **Calendario:** se sacó «Antes de la apertura / Después del cierre» de cada empresa (y el renglón que avisaba que faltaban esos horarios). Queda la empresa y la fecha. En la ficha de la empresa no se tocó.
- **Fuentes de noticias:** nuevo `probar_fuentes_rss.bat` (hay que correrlo en la PC de Guille): prueba unas 25 fuentes (Yahoo Finance, MarketWatch, Nasdaq, Seeking Alpha, Investing.com en inglés y español, BBC, The Guardian, Euronews, DW, Nikkei, SCMP, El País, Expansión, El Cronista, Infobae, iProfesional, La Nación, Reserva Federal, SEC y BCE) y deja `resultados_fuentes_rss.txt`. La app todavía usa Ámbito (local) y CNBC (Estados Unidos y resto del mundo): no se cambió ninguna fuente hasta ver los resultados.
- Por qué CNBC: en la v1.2.40 se descartó Bloomberg porque sus notas son de pago, y CNBC era una fuente con RSS gratis por sección (Mercados, Tecnología, Economía, Europa, Asia). No se comparó contra otras.

### v1.5.22 — la app vuelve a ser rápida (con 215 empresas)
- **Qué pasaba:** cada recarga mandaba al navegador ~2,1 MB de HTML. Con las 215 empresas, los logos (1,1 MB) y las fotos de «Quiénes somos» (0,3 MB) iban pegados dentro de la página, y se repetían en cada recarga. Además, cada 5 minutos la primera visita esperaba toda la bajada de precios de Yahoo.
- **Logos y fotos como archivos:** ahora salen de `static/logos/` y `static/marca/` (Streamlit las sirve en `app/static/...`, activado en `.streamlit/config.toml` con `enableStaticServing = true`). El navegador baja cada una una sola vez. **Las carpetas cambiaron de lugar:** `static/logos` → `static/logos` y las dos fotos → `static/marca`; `descargar_logos.bat` ya escribe en `static/logos`. Resultado: la página de empresas pasa de 2,07 MB a 0,86 MB de HTML (−58 %); la tabla, de 1,16 MB a 0,41 MB.
- **Precios en segundo plano (`data/swr.py`):** al vencer los 5 minutos se muestran YA los últimos precios y la bajada nueva se hace aparte (la usa la visita siguiente). Solo la primera vez después de prender la app se espera (hasta 15 s; si no llega, sale con los precios del cache). Una bajada vacía o fallida no pisa los últimos precios buenos. No cambia ningún cálculo.
- **Excel a pedido:** el archivo se arma recién al tocar el botón (antes se armaba en cada recarga: ~0,15 s).
- Nada cambia en el puntaje, las categorías ni los textos. Prueba nueva: `tests/test_v1522_rapidez.py` (18 controles, incluye un tope de peso de la página).

### v1.5.21 — control de cobertura de CEDEARs
- **Nuevo `control_cobertura.py`** (y `cobertura_byma.txt`): compara la lista oficial de BYMA (446) con lo que carga la app y, de cada CEDEAR que no está, dice por qué: pendiente de cargar (tanda 2, 3…) o no se carga con motivo (segundo ticker de una empresa, ya no cotiza, rusa, símbolo mal escrito, solo Brasil, otra bolsa). Hoy: 272 en la app, 127 pendientes, 47 con motivo, **0 sin motivo**.
- **Prueba** `tests/test_cobertura.py`: falla si algún CEDEAR de la lista no está cargado ni figura con su motivo. Se corre en cada tanda.

### v1.5.20 — fichas y logos de la tanda 1
- `data/fichas.json` con las 215 empresas (descripción, directivos, mercado; solo FISV sin descripción, como antes) y los 49 logos nuevos en `static/logos/`. Con esto la tanda 1 queda completa: puntaje (v1.5.18), ficha y logo.

### v1.5.19 — franja negra del inicio
- **Pantalla de inicio:** la franja queda con el logo a la izquierda y la luna, el toro y el menú a la derecha, sin Noticias, Calendario, Ideas ni Evalúa tu Portfolio (en el inicio los iconos se habían pegado al logo desde la v1.5.14).
- **Celular:** el logo va primero y a la derecha la luna, el toro y el menú (antes la luna quedaba a la izquierda del logo).

### v1.5.18 — cache del 03/11/2026 con las 215 empresas
- **Cache nuevo** (`data/cache_datos.json` + copia en `data/historial/`): las 49 empresas de la tanda 1 ya tienen puntaje, categoría y Fair Value. Stock Analysis aportó 212 de 215 (solo Yahoo: GEV, ALAB, SNDK).
- **Datos flojos a decidir por Guille:** MRNA y NTRA puntúan con una sola métrica (P/FCF de 305 y 538 veces); SNDK y ALAB tienen 1 o 2 años de historia en sus medianas. No se tocó el método.
- Pendiente de subir desde la PC de Guille: `data/fichas.json` nuevo y los 49 logos en `static/logos/`.

### v1.5.17 — arreglos de la tanda 1 (Bunge y ADR)
- **Bunge:** el ticker de Yahoo/NYSE es **BG** (BNG es el código de BYMA). Quedó `BG;BNG;5` en `data/cedears.csv` y BG en el grupo, la industria y el logo. Con «BNG» Yahoo no devolvía datos.
- **ADR:** AMX, BCS, BIDU, JD, LYG y VOD pasan a la lista de ADR. CCJ, GRMN, JCI, TEAM y BG son acciones ordinarias: nueva lista `NO_ADR` en `config/mercados.py` para que `bajar_fichas` no vuelva a avisar por ellas ni por las ya revisadas (ACN, AEM, ASML, AZN, LIN, MDT, MELI, NU, RACE, SHOP, SPOT).

### v1.5.16 — Tanda 1: 49 empresas nuevas
- **Se suman 49 CEDEARs** (lista BYMA), con el sector y la industria revisados por Guille: F, EBAY, CCL, LVS, DECK, JD, AVY, HSY, KMB, SYY, BG, BIIB, MRNA, CAH, NTRA, JCI, SNA, DAL, UAL, AAL, OXY, BKR, HAL, CCJ, NUE, MOS, DD, DOW, IP, IFF, DOCU, TWLO, TEAM, VRSN, HPQ, GLW, GRMN, SNDK, SWKS, ALAB, PINS, SNAP, ROKU, BIDU, WFC, BCS, LYG, AMX, VOD.
- **Sector e industria:** el grupo de puntaje sigue siendo `config/sectors.py`; en pantalla el sector (Tecnología, Financiero, Comunicación…) sale de `SECTOR_E_INDUSTRIA` y la industria de `config/industrias.py`. GRMN va en Hardware y servicios TI (Yahoo: Tecnología, instrumentos científicos y técnicos), SNDK también (hardware) y AVY en Consumo Discrecional (Yahoo: Consumer Cyclical, etiquetas y empaques).
- **EA no se carga:** salió de bolsa (compra de PIF y socios, agosto 2026).
- Ratios desde el PDF de BYMA (16/09/2026) en `data/cedears.csv`; logos en `ui/logos.py`.
- **Falta (en la PC de Guille):** `generar_cache.bat`, `bajar_fichas.bat`, `descargar_logos.bat`; hasta entonces las 49 no aparecen en la tabla. Sin industria de comparación asignada todavía (`data/damodaran_mapa.py`).

### v1.5.15 — tickers gemelos (ADR + acción local de Brasil)
- **Una sola ficha por empresa:** las 9 brasileñas que tienen dos CEDEARs en BYMA (ABEV/ABEV3, BBD/BBDC3, ITUB/ITUB3, PBR/PETR3, SID/CSNA3, SUZ/SUZB3, TIMB/TIMS3, VALE/VALE3, VIV/VIVT3) tienen una sola ficha (la del ADR). Debajo de «NYSE: PBR» va otra línea con el ticker local: «B3: PETR3».
- **Buscador:** escribir el ticker local (PETR3, VALE3…) abre la ficha de la empresa. Los pares viven en `data/gemelos.py`.
- Prueba: `tests/test_v157_mercados.py` (40 controles).

### v1.5.14 — franja negra nueva, fila de la tabla con buscador y Filtro, tabla más ancha (maqueta aprobada)
- **Franja negra:** en el medio, entre el logo y los iconos, van **Noticias, Calendario, Ideas y Evalúa tu Portfolio** (la última en rosa). El buscador ya no está en la franja. Noticias y Calendario abren su panel sin recargar la página (desde otras páginas llevan al inicio con el panel abierto). En el celular van en una fila deslizable debajo del logo.
- **Fila de la tabla (Empresas y ETFs):** interruptor Empresas | ETFs, buscador (lupita), botón **Filtro de Empresas / Filtro de ETFs** y Excel a la derecha. El Filtro se despliega debajo del botón, casi a todo el ancho, con los recuadros en hasta 4 columnas y más aire entre rótulos y pastillas. El menú lateral ya no repite el Filtro.
- **Más ancho:** la tabla (y las demás páginas) usan casi todo el ancho de la pantalla (28 px de margen en vez de 80 px).
- **Ficha de empresa / ETF:** «Volver» y la tarjeta suben pegados a la barra de mercados; el buscador flota a la derecha a la altura del «Volver».
- Pruebas: `tests/test_v157_mercados.py` (36 controles).

### v1.5.13 — texto del inicio
- **Inicio:** el texto vuelve a «Todos los CEDEARs de Acciones y ETFs en un solo lugar. Análisis de empresas y filtros para saber cuáles están baratas. **Todo Gratuito!**» (la página todavía no se mostró al público; la meta es cubrir los 446 CEDEARs de BYMA).
- Prueba: `tests/test_v157_mercados.py`.

### v1.5.12 — liquidez en Money Market, caución o cuenta remunerada
- **Liquidez:** cuando buena parte de la liquidez está en un fondo Money Market, una caución o una cuenta remunerada, la devolución ya no dice que es «plata quieta que no rinde»: aclara que paga un rendimiento y que conviene mirar si alcanza frente a la inflación. El efectivo puro mantiene el texto de siempre. Los textos generales dicen «la liquidez rinde poco y puede perder poder de compra frente a la inflación». Solo cambia la redacción.
- Prueba: `tests/test_v145_cartera.py`.

### v1.5.11 — la devolución dice dónde está la liquidez
- **Liquidez:** el apartado «Liquidez» de la evaluación ahora aclara en qué instrumentos está (por ejemplo «Adcap Money Market (16 %) y Efectivo USD (8 %)») y recuerda que los fondos Money Market, las cauciones y las cuentas remuneradas cuentan como liquidez. Solo cambia la redacción; no cambia ninguna cuenta.
- Prueba: `tests/test_v145_cartera.py`.

### v1.5.10 — interruptor Empresas | ETFs, texto nuevo del inicio y dólares alineados
- **Interruptor «Empresas | ETFs»** (opción B de la maqueta): arriba a la izquierda de la tabla, en la franja libre entre la barra de mercados y los títulos; el Excel (ícono) va a la derecha de la misma franja. La tabla en la que estás va en verde. En las tablas ya no hay botón de la otra tabla en la franja negra (en Quiénes somos, Evaluá tu Portfolio y las fichas queda como estaba). En el celular, el interruptor a la izquierda y el Excel a la derecha en una sola fila. Código: `_switch_tablas` (app.py) y `.st-key-sw_tablas` (ui/tabla_visual.py).
- **Barra de mercados:** los tres dólares vuelven a la misma altura que el resto (nombre arriba, valor abajo; sin tercera línea).
- **Inicio:** texto nuevo («Todos los CEDEARs de Acciones y ETFs que cotizan en Argentina en un solo lugar. Análisis de empresas y filtros para saber cuáles están baratas. **Todo Gratuito!**»), justificado y sin la línea de abajo del botón. La vista previa ahora es una **foto fija** (`FOTO` en `ui/inicio.py`, datos del 02/11/2026): no lee el caché ni se actualiza sola; se cambia a mano cuando se arme el score nuevo.
- Prueba: `tests/test_v157_mercados.py`.

### v1.5.9 — vista previa del inicio esmerilada y con empresas reales
- La vista previa de la pantalla de inicio (tortas, tabla y celular) va **un poco desenfocada** (`filter:blur(1.8px)`, sin clics ni selección y oculta para lectores de pantalla): se ve que es la app, pero no se lee al 100 %.
- En vez de «Empresa de ejemplo A/B/C» muestra **empresas reales con los datos que ya tiene la app** (`data/cache_datos.json`: nombre, sector, score, dividendo, valoración y barra con las mismas funciones de la tabla): Microsoft, Alphabet y Coca-Cola (`PREVIEW_TICKERS` en `ui/inicio.py`). No se inventa nada; si el caché no está, vuelve a las filas de ejemplo. Ojo: la valoración sale del caché; la tabla usa precios de hoy, así que la palabra puede diferir si el precio se movió.
- Prueba: `tests/test_v157_mercados.py` (27).

### v1.5.8 — barra más limpia y tablas más arriba
- **Barra de mercados:** los dólares ya no dicen «venta» (nombre y valor, centrados en el casillero); **un solo petróleo (Brent)**, el de referencia internacional (el crudo argentino se negocia contra Brent); puntita `›` en el borde derecho que avisa que la barra se desliza (en Chrome/Edge se apaga al llegar al final).
- **Tabla de Empresas y de ETFs:** sin la línea «Presioná en la empresa / el ETF…» ni el link de Excel arriba. Esa frase ahora está en un **signo de pregunta junto a «Empresa» y «ETF»** (se lee al pasar el mouse) y el **Excel es un ícono** (flecha hacia abajo + logo de Excel) que flota sobre el título, a la derecha de la tabla: ya no ocupa lugar y la tabla sube. En el celular el ícono queda chico, a la derecha, arriba de las tarjetas.
- Prueba: `tests/test_v157_mercados.py` (23).

### v1.5.7 — barra de mercados y pantalla de inicio nueva
- **Barra de mercados** (`ui/mercados.py`): franja fija debajo de la franja negra en todas las páginas, con dólar oficial, MEP y CCL (venta, de DolarApi), Merval, S&P 500, Nasdaq, Dow 30, Russell 2000, bono a 10 años, VIX, oro, petróleo WTI y Brent, Bitcoin, Euro Stoxx 50, DAX, FTSE 100 y CAC 40 (Yahoo Finance, con demora). Sin gráficos chicos y sin links; se desliza en el celular. Se actualiza cada 5 minutos en segundo plano; lo que no llega se oculta (nunca un error ni un número inventado). Respeta el modo oscuro.
- **Pantalla de inicio** (`ui/inicio.py`), según la maqueta aprobada: frase «No compres CEDEARs a ciegas. Conocelos antes de invertir.», el texto de Guille y **un solo botón «Comenzar»** (`?inicio=0`), con vista previa de la app (tortas, tabla con valoración y celular) con datos de ejemplo. Aparece solo con la URL pelada y antes de tocar «Comenzar»; el título TodoCedears y «Volver al Inicio» de Quiénes somos llevan a ella; «Volver a Empresas» y los links del menú van directo a la tabla.
- Prueba nueva: `tests/test_v157_mercados.py`.

### v1.5.6 — nombre del PDF
- El PDF de la evaluación se descarga como «Evaluación de Portfolio Laura.pdf» (con el nombre que puso la persona; sin nombre, «Evaluación de Portfolio.pdf»).

### v1.5.5 — «Esto es lo que leímos»: la persona confirma lo que se leyó antes de la evaluación
- **Nuevo paso en Evalúa tu Portfolio**: después de subir Excel, PDF o captura, aparece una tabla corta y editable con **ticker, país, monto invertido, moneda (pesos o dólares) y clase** (Renta Variable, Renta Fija, Oro, Criptomonedas, Liquidez). Se puede editar, borrar o agregar filas; el texto pide disculpas por lo engorroso y explica que es necesario para la precisión. Hasta tocar «Está todo bien, ver mi evaluación» no se analiza nada, y el botón queda gris si falta una moneda o una clase.
- Muestra la suma leída (US$ y $) para que la persona la compare con el total de su resumen, y avisa qué posiciones no se pueden ubicar por país. El país que la app ya conoce aparece completo.
- Si la clase no se toca, se conserva el tipo original (ON, bono, Money Market…) para que los avisos de renta fija sigan funcionando. Se eliminó la tabla solo-para-capturas y el cuadro de «moneda no encontrada».
- Texto del beta con «Renta Variable» en mayúscula.
- **Datos**: `cache_datos.json` y `fichas.json` del 02/11/2026; copias para el historial en `data/historial/` (cache del 22/10 y del 02/11).

### v1.5.4 — lectura correcta de los resúmenes de IOL y Balanz (caso real de una inversora), y frases nuevas
- **Causa del «98 % de Liquidez»**: el PDF de IOL no se leía (sus filas traen coma decimal y no llevan punto de miles: «772740,000»). Ahora `leer_pdf_info` lo reconoce (`_iol_filas`), controla que cantidad × cotización dé el importe, ignora las líneas de índices (MERVAL, BOVESPA…), lee el efectivo del encabezado y la suma coincide con el «Saldo Total Títulos Val.» del resumen.
- **Balanz**: la sección «Fondos» ya se reconoce; un Money Market cuenta como Liquidez y otros fondos piden aclarar el tipo.
- **Tickers de los brokers**: DISN = DIS, BRKB = BRK-B (de `data/cedears.csv`), PETR3 = PBR, VIST y B (Barrick) con sector y país, AO27 como bono argentino. Antes quedaban «sin ubicar».
- **Textos**: «Tené en cuenta que el programa no evalúa la calidad de cada empresa emisora: sería prudente mirar la calificación crediticia de cada una.»; «dosis chica(s)» pasa a «posición pequeña» (palabra prohibida en informes). Si una parte no se pudo ubicar por país, se avisa con su porcentaje (figura «Sin ubicar» en el gráfico).
- **Arreglo**: «Como no tenés Renta Variable, no hay sectores para analizar» ya no sale cuando el texto de arriba da un porcentaje (se mira lo invertido, no el total con liquidez).
- **Datos**: `data/etfs_yahoo.json` del 02/11/2026 (65 ETFs, incluye DBB, DBA, WEAT, JMOM, ILIT y REMX).
- Prueba nueva: `tests/test_v154_pdf_broker.py`.

### v1.5.3 — la evaluación con el mismo estilo que el resto del sitio, y texto ajustado
- **Formato**: tarjetas blancas sobre fondo claro, sin íconos ni barras de colores; tortas sin título ni texto adentro (y una porción chica, como 1 %, se dibuja con un mínimo para que se vea); los porcentajes van en negrita negra (ya no en rosa); las «Notas» teóricas van en cursiva y sin negrita; «Por qué:» hasta el final va en cursiva (ya no en verde). El PDF copia lo mismo.
- **Texto**: saludo solo «Hola Nombre.» (sin edad ni perfil); «Objetivo:» (en negrita sólo esa palabra); instrumentos siempre con mayúscula (Renta Variable, Renta Fija, Oro, Criptoactivos); sin «No tenés oro» (ahora «Sería importante considerar al Oro»); títulos «Diversificación Geográfica» y «Diversificación Sectorial».
- **Diversificación Sectorial** con dos tortas: supersectores (Defensivo / Sensible / Cíclico) y sectores GICS, empezando por los supersectores («… a expensas del sector tecnológico») y la nota de Morningstar.
- **Liquidez**: primero la base teórica y después lo que notamos.
- **Conclusiones**: sin negrita en la primera frase; nuevo apartado **«Lo que no tocaríamos:»** antes de «En orden de importancia te enumeramos qué ajustaríamos:»; «…para balancear la cartera».
- **Descarga**: botón «Descargar informe» en rosa; se sacó el archivo .json: la comparación con la evaluación anterior se hace subiendo el **PDF** anterior (el resumen viaja adentro del PDF, sin que se vea). Se sacó la frase «El PDF trae lo mismo que ves acá…».

### v1.5.2 — noticias más variadas, calendario en verde y textos de Evaluá tu Portfolio
- **Noticias**: una empresa no se repite en todo el cuadro (antes el control era por bloque y Intel salía una vez en cada uno). Entre *Estados Unidos* y *Resto del mundo* tiene que haber al menos una nota macro (Fed, inflación, tasas, empleo, aranceles, petróleo…); si no hay ninguna, quedan las de empresas. *Locales* reserva un lugar para el mercado argentino (Merval, bonos, riesgo país, acciones, ADRs) con los feeds de Ámbito que ya se usaban. Prueba: `tests/test_v152_noticias.py`.
- **Calendario Financiero**: el día «Hoy» va en verde (el rosa queda sólo para Evaluá tu Portfolio) y ya no se escribe «Horario a confirmar» en cada empresa; sólo se muestra el horario cuando se conoce.
- **Evaluá tu Portfolio**: sin pie de página (ni «Powered by», ni versión, ni «Developed by»); texto nuevo de presentación de la evaluación; nuevo texto del mosaico y del recuadro de *Conocé tu Rentabilidad*; se saca la leyenda «Elegí una de las dos opciones…» (el botón Comencemos se pone rosa al elegir).

### v1.5.1 — evaluación más legible y mapa del código
- Negritas en las ideas clave y los datos destacados en el color de la marca (`==dato==`); en los ajustes, la idea en negrita y «Por qué:» en verde. Tortas centradas. Más aire entre títulos y párrafos. «Perfil Agresivo» con mayúsculas. Sectores GICS confirmados.
- `CLAUDE.md`: mapa del código para que cada sesión arranque sin releer toda la app. Pruebas de la evaluación dentro del repo (`tests/`).

## v1.5.0 — devolución con la forma de escribir de Guille
- Estructura y tono de su modelo (Analisis_cartera_escrito_por_mi.docx): «Estimado {nombre} (edad - perfil).», «Todo inversor de éxito…», Objetivo como inversor (`CM.OBJETIVO_RESUMEN`, con su redacción), Estructura de tu cartera (torta del inversor), Diversificación geográfica (torta), Diversificación sectorial (torta), Liquidez, Conclusiones finales («En orden de importancia te enumeramos qué ajustaríamos», ajustes en positivo con «Por qué:») y despedida «Hasta aquí nuestro aporte… Abrazo grande y buenas inversiones.».
- En cada apartado: primero lo que notamos y después las bases teóricas, que van siempre. Sin malas noticias ni tono de reto (sin «te pasás», «te faltan», «Ojo», «demasiado»); párrafos sin íconos de alerta. Oro y cripto dentro de Estructura.
- Prueba de tono incluida en test_v149 (más de 19.000 chequeos sobre 70 carteras de todo tipo).

## v1.4.9 — objetivos por edad, columna País y pie sin fecha del cache
- `CM.OBJETIVOS`: objetivo y estrategia de cada grupo etario (diapositivas de Guille); van en la conclusión de Ponderaciones.
- Columna «País» (opcional) en el Excel: para lo que no es CEDEAR/empresa/ETF de la lista, el país declarado entra en la diversificación geográfica. Plantilla de ejemplo con País.
- Pie de página: ya no se muestra la fecha del cache («Datos al 22/10»). Solo «Datos al dd/mm/aaaa (hh:mm)» de los precios de hoy.
- Prueba con 70 carteras de todo tipo × 8 edades × 3 perfiles (solo efectivo, solo cripto, solo bonos, solo ETFs, 1 o 40 acciones, desconocidos…): sin errores. Arreglado: torta vacía con solo liquidez y la sugerencia de dónde sacar la plata cuando no sobra nada.

## v1.4.8 — Conocé tu Rentabilidad rehecha
- Primero se elige «Sé / No sé las fechas exactas de mis aportes y retiros» (sin opción por defecto), después «Comencemos» (gris hasta elegir); eso decide a qué página va. Hay un botón para volver y cambiar.
- Todo en dólares (no hay cotización histórica para convertir pesos). Filas de aportes y retiros con campos vacíos en gris claro (sin «None») y tipo Aporte/Retiro sin valor por defecto.
- Resultado: «Tu Rentabilidad Anualizada en Dólares fue / se encuentra en el rango entre…», Aportes, Retiros, Rendimiento sobre el capital invertido (US$ y %), Período analizado. Letra más grande.
- En la página de Portfolio/Rentabilidad se sacó el aviso legal, las fuentes y «Datos al… · Precios al…» del pie.

## v1.4.7 — devolución con la estructura de Guille
- Orden: Ponderaciones (tortas por grandes grupos; la teoría para edad y perfil va en la conclusión) → Diversificación geográfica (ahora con renta variable Y renta fija; bonos y ONs argentinos cuentan como emergentes; torta) → Diversificación sectorial (torta de los 3 supersectores; la estructura 20/30/50 con sus sectores y la guía de 20 a 30 empresas con 2 a 5 % van SIEMPRE en la conclusión; se marca si pasan de 5 %; solo sectores GICS, sin industrias) → Oro y Criptomonedas → Liquidez → Qué ajustaría («Ante todo tené en cuenta…», «Ideas para pensar», lo que ya hace bien y los ajustes numerados con el porqué).
- Se sacó «Pesos» (ahora «Ponderaciones»), el aviso largo del sitio, la privacidad y el pie de página del PDF. Aviso Legal único con el texto de Guille. Saludo final siempre. Texto justificado.

## v1.4.6 — textos de la evaluación y la rentabilidad
- Presentación nueva en ambas herramientas (evaluación y «Conocé tu Rentabilidad») con el botón «Comencemos» grande y rosa.
- Campos: Nombre (opcional), Edad (obligatorio), Perfil de Inversor (obligatorio). Instrucción de carga debajo; se sacó «pegar como texto». Casilla «Acepto…» con el deslinde de responsabilidad.
- El PDF/HTML se llama «Evaluación de tu Portfolio»; saludo: «Hola {nombre}. Gracias por tomarte el tiempo de evaluar tu cartera con nosotros…».

## v1.4.5 — "Evaluá tu Cartera de Inversiones" rehecha
- Entrada: texto de presentación + botón «Comencemos». Nombre opcional, edad y perfil obligatorios (sin perfil por defecto), tilde «Entendido» obligatoria; el botón «Análisis de Cartera de Inversión» queda gris hasta que esté todo y avisa qué falta.
- Más de un archivo (un broker por archivo): las posiciones repetidas se suman. Capturas de pantalla leídas con RapidOCR (opcional; si no está instalado, la app sigue sin esa opción) → tabla editable para corregir a mano antes de analizar. Se desaconseja la captura.
- Devolución con saludo y fecha, dos tortas por grandes grupos (referencia teórica por edad y la tuya; la liquidez NO entra en el 100%, es un extra con guía de 5–15 %), renta fija (soberanos AR / ONs / EE.UU.; no se opina sobre emisores), sectores, empresas y ETFs, geografía, liquidez, oro y cripto, beta aproximado (solo si hay dato; requiere correr generar_cache), conclusiones con reconocimiento del esfuerzo y ajustes ordenados. Sin nombres de autores.
- Comparación con una evaluación anterior: se baja un .json al final y se vuelve a subir la próxima vez (no se guarda nada en el servidor).
- Aviso legal (los dos textos hechos con su abogado, adaptados) + "puede cometer errores", informe personal no guardado, contacto. Va en pantalla y en el PDF (con nombre y membrete).
- `data/fetcher.py` guarda `beta`. `requirements.txt`: `rapidocr-onnxruntime` (si diera problemas al instalar, borrar esa línea: la app sigue andando sin capturas).
- Pendiente de Guille: el texto de «objetivo» por rango de edad (`CM.OBJETIVOS`).

## v1.4.4 (01/11/2026): valuación atada al precio del informe, rentabilidad con fechas y retiros, 6 ETFs nuevos

- **Valuación con el precio con el que se escribió el informe.** Cada análisis v4 guarda una "foto" (`valuacion.foto`: el precio, los múltiplos, el Fair Value y el margen de seguridad de ese día) y la sección Valuación se muestra siempre con esa foto: "Con el precio de X dólares al momento de escribir este informe (dd/mm/aaaa), …". El gráfico del PER marca "Al dd/mm" en lugar de "Hoy". El resto de la ficha (tiles, "Calidad y Precio Hoy") sigue con el precio del día. Los 139 informes existentes quedaron con la foto del caché del 22/10/2026 (el último juego completo de precios que usó quien escribió los textos). Los informes nuevos toman la foto solos al guardarlos (`generar_analisis_fundamental.py --agregar`), y el validador no deja guardar uno sin esa frase. `data/af_v4.py`: `tomar_foto`, `contexto(..., vivo=)`, `frase_margen(..., hoy=)`.
- **Una sola columna** otra vez en el informe (se sacaron las dos columnas de v1.4.3).
- **Menú:** más aire entre "Evalúa Gratis tu Portfolio" y "Sobre Nosotros".
- **Rentabilidad:** (1) con menos de un año ya no se pasa a "por año": se muestra lo que rindió en ese tiempo, diciendo cuánto fue (días, semanas o meses); (2) nueva opción "Con la fecha exacta de cada aporte y retiro" (tabla Fecha / Tipo / Monto, rendimiento por TIR con fechas; para períodos cortos, método Dietz modificado); (3) se puede cargar lo retirado también en la estimación; (4) el mensaje del rango se reescribió con palabras simples. `ui/cartera.py`: `rentabilidad_con_fechas`, `duracion_txt`, `rentabilidad_anual(..., retirado=)`.
- **ETFs nuevos:** DBB, DBA, WEAT (Materias Primas), JMOM (USA), ILIT y REMX (Minería), con íconos propios. El ratio del CEDEAR queda sin confirmar (vacío) hasta tenerlo. Para que se llenen NAV, comisión y tenencias: `bajar_etfs_yahoo.bat DBB DBA WEAT JMOM ILIT REMX`.

### v1.4.3 (01/11/2026): menú, modo oscuro en la franja y dos columnas

- **Modo oscuro/claro:** un solo ícono (luna / sol) en la franja negra, a la izquierda del toro. Se acuerda de la elección en el navegador (localStorage); `?tema=oscuro` arranca en oscuro. Se sacó el interruptor del menú.
- **Menú lateral:** "Evalúa Gratis tu Portfolio"; Quiénes Somos, Nuestras Redes, Abrí una Cuenta y Contactanos (sin acento) van dentro de un desplegable "Sobre Nosotros"; debajo, Comentarios y la versión. Se acabó el espacio vacío debajo de "Evalúa Gratis tu Portfolio".
- **Análisis Fundamental:** el resumen de arriba y los puntos A favor / En contra ahora van justificados (solo las fuentes quedan a la izquierda); se sacó la leyenda "Los números subrayados son del día... margen de seguridad..."; en pantallas anchas (desde 1100 px) el artículo se muestra en **dos columnas** (a prueba; en el celular sigue una).
- **Precios:** si Yahoo no responde, Stock Analysis pasa a cubrir hasta 200 empresas (antes 30) con hasta 75 segundos; el archivo guardado queda solo para lo que ninguna de las dos fuentes devuelva.

### v1.4.2 (01/11/2026): segunda tanda de pedidos de Guille sobre el Análisis Fundamental

- **Sin múltiplos extremos o raros.** Se sacaron de los informes los múltiplos agregados en la v1.4.1 que daban valores distorsionados (P/FCF de AMZN en 805 veces, y los de TSLA, PLTR y otros). Regla (`extremo()` en el parche y en el prompt): P/FCF fuera de 5 a 60 veces, EV/EBITDA fuera de 3 a 40, P/S fuera de 0,3 a 30, o más de 3 veces / menos de un tercio de su mediana. Los textos escritos a mano antes de la v1.4.1 (PLTR, CRWD, ARM, PANW, AMD, TSLA y algunos más) siguen usando sus múltiplos altos: quedan para revisar cuando Guille decida.
- **PDF del análisis**: con la tipografía de la app (Roboto Condensed, TTF en `assets/fuentes`, licencia Apache 2.0), texto justificado y más espacio entre el membrete, el título, el resumen, la introducción y los títulos de sección. El botón es "Descargar en PDF" con el ícono de PDF y va en la misma fila que la fecha ("Escrito el ..."); la fecha ya no se repite dentro del mosaico.
- **Texto justificado** en el artículo (y con corte de palabras en castellano en pantallas angostas); los puntos de A favor / En contra y las fuentes quedan alineados a la izquierda.
- **Noticias de la empresa:** primero el link a Yahoo Finance y después el de CNBC.
- **VALE:** Yahoo rotulaba "reales" a estados que están en dólares; ahora las Estados Financieros dicen "Cifras en dólares" (`data/moneda.py`, `MONEDA_ESTADOS_CORREGIDA`). Título de VALE sin repetir "hierro".
- **Modo oscuro:** interruptor "Modo oscuro" en el menú (las 3 rayitas), o `?tema=oscuro` en el link. Invierte la luminosidad de la página manteniendo los tonos y deja como están los logos, banderas y la franja de arriba (`ui/tema.py`). Dura mientras dure la sesión.
- El prompt v4 suma la regla de redacción (sin repetir palabras en una oración) y la de no usar múltiplos extremos.

### v1.4.1 (01/11/2026): mejoras al Análisis Fundamental pedidas por Guille

- **Fair Value al revés, con margen de seguridad.** La última oración de la valuación (los 139 análisis) ahora dice: "Según la valoración por múltiplos, el Fair Value se ubica en torno a X dólares: el precio de hoy está un N % por debajo de ese valor…". El porcentaje se mide sobre el Fair Value (margen = (Fair Value - precio) / Fair Value). De 15 a 25 %: "margen de seguridad aceptable"; 26 % o más: "gran margen de seguridad"; menos de 15 %: "margen de seguridad chico"; con el precio por encima del Fair Value: "sin margen de seguridad". Lo arma el código (`af_v4.frase_margen`), así que siempre está al día. La valuación explica en una línea qué es el margen de seguridad. La frase de la conclusión del v3 (`precio_vs_fv`) usa la misma regla.
- **El múltiplo que más corresponde al sector.** 100 de los 139 análisis abrían la valuación con el PER aunque en su sector pesan más otros múltiplos (los mismos con los que la app arma el Fair Value). Se agregó, con los números del día, el múltiplo propio del sector: EV/EBITDA y flujo libre (P/FCF) en energía, materiales, industriales, telecomunicaciones, salud, consumo y software; precio/ventas en semiconductores y hardware. Cada uno se explica (qué es, ejemplo con números, qué pasa si empeora, contra qué se compara). No se tocaron bancos, REITs ni eléctricas (ya usan P/B, FFO o la ganancia ajustada) ni COIN (su flujo de caja incluye plata de clientes). El prompt v4 pide esto para los análisis futuros.
- **PDF del análisis.** Botón "Descargar este análisis en PDF" arriba del Análisis Fundamental (`ui/af_pdf.py`, con reportlab, que ya estaba): título, resumen, texto, gráficos redibujados, valuación con los números del día, conclusión, a favor/en contra y fuentes, con el membrete de Finanzas para Médicos Argentina. Si falla, el botón no aparece y el resto sigue igual.
- **Etiquetas:** "Calidad y Precio Hoy" y "Calidad del Negocio".
- **Sin aclarar que no es excelente:** se sacó "no una excelente" de AMZN, MU, AMD, XOM, JNJ, PLTR, CSCO, ORCL, BAC y NEE (ahora "buena" o "muy buena" y listo). El validador y el prompt lo prohíben.

### v1.4.0 (01/11/2026): Análisis Fundamental nuevo, tanda 18

- Reescritas con el formato v4: HDB, IBN, INFY y COIN. Van 139 de 166.
- HDB e IBN: se agregó el cierre de año fiscal (marzo).
- Quedan para después: las 21 que publican en noviembre, DEO (publica a principios de noviembre), HON y FDX (separaron negocios y los datos todavía los mezclan), y SNOW, ADBE y NKE (publican en diciembre).

### v1.3.9 (01/11/2026): Análisis Fundamental nuevo, tanda 17

- Reescritas con el formato v4: AEM, SHW, MDLZ, ECL, CL, HWM, ORLY, SLB, PCAR, MMM, MRSH y BNY. Van 135 de 166.
- FDX queda para más adelante: separó FedEx Freight y los datos todavía mezclan negocios.

### v1.3.8 (01/11/2026): Análisis Fundamental nuevo, tanda 16

- Reescritas con el formato v4: SPOT, NEM, SBUX, PSX, EQNR, GSK, USB, ING, FCX, GM, PYPL y VALE. Van 123 de 166.
- HON queda para más adelante: separó su negocio aeroespacial y los datos todavía mezclan negocios.

### v1.3.7 (01/11/2026): Análisis Fundamental nuevo, tanda 15

- Reescritas con el formato v4: LMT, SPGI, WDC, BMY, BP, MO, PLD y ADP. Van 111 de 166.
- Las empresas que publican resultados en las próximas semanas se escriben después de su informe.

### v1.3.6 (01/11/2026): Análisis Fundamental nuevo, tanda 14

- Reescritas con el formato v4: SCCO, T, ACN, SONY, BA, UL, IBKR, BX, BBVA y RIO. Van 103 de 166.
- SONY queda para renovar con su próximo informe (sale el 05/11).

### v1.3.5 (01/11/2026): Análisis Fundamental nuevo, tanda 13

- Reescritas con el formato v4: WELL, TMUS, PBR, TJX, NOW, DHR, SCHW e ISRG. Van 93 de 166.
- PBR queda para renovar con su próximo informe (sale el 10/11).

### v1.3.4 (01/11/2026): Análisis Fundamental nuevo, tanda 12

- Reescritas con el formato v4: COP, NVO, PFE y DE. Van 85 de 166.

### v1.3.3 (01/11/2026): Análisis Fundamental nuevo, tanda 11

- Reescritas con el formato v4: VZ, QCOM, MCD, ABT y UNP. Van 81 de 166.
- QCOM y MCD quedan para renovar con su próximo informe (salen el 04/11).

### v1.3.2 (01/11/2026): Análisis Fundamental nuevo, tanda 10

- Reescritas con el formato v4: GILD, DIS, KLAC, PEP, ADI y SAN. Van 76 de 166.

### v1.3.1 (01/11/2026): Análisis Fundamental nuevo, tanda 9

- Reescritas con el formato v4: AXP, GEV, SIEGY, ANET, SHOP, CRM, C, TTE, MRVL y BHP. Van 70 de 166.
- ANET y SHOP quedan para renovar con su informe del 3T26 (salen el 03/11).

### v1.3.0 (31/10/2026): Análisis Fundamental nuevo, tanda 8

- Reescritas con el formato v4: TMO, CRWD, AMGN, MUFG, LIN, IBM, TM y ARM. Van 60 de 166.
- AMGN queda para renovar con su informe del 3T26 (sale el 03/11).

### v1.2.99 (31/10/2026): Análisis Fundamental nuevo, tanda 7

- Reescritas con el formato v4: DELL, NFLX, SAP, AZN, RTX, GS, TXN y BABA. Van 52 de 166.

### v1.2.98 (31/10/2026): Análisis Fundamental nuevo, tanda 6

- Reescritas con el formato v4: MA, ABBV, INTC, CVX y MRK (las que estaban pendientes porque la SEC no respondía; se leyeron los comunicados oficiales en otras fuentes). Van 44 de 166.
- Renovadas con su último informe: XOM (3T26) y ORCL (1T del año fiscal 2027), con la nota "Desde el último análisis".

### v1.2.97 (31/10/2026): Análisis Fundamental nuevo, tanda 5

- Reescritas con el formato v4: HD, CAT, HSBC, PM, GE, AMAT, SHEL, NVS, PANW, LRCX y MS. Van 39 de 166.
- Valuación del día: "por encima de el promedio" ahora sale "por encima del promedio".

### v1.2.96 (31/10/2026): Análisis Fundamental nuevo, tanda 4

- Reescritas con el formato v4: CSCO, KO, PG, UNH, ORCL y BAC. Van 28 de 166.
- Control de palabras prohibidas con límites de palabra ("vendé" ya no salta en "vendérselo").
- Pendientes de leer su informe oficial: MA, ABBV, INTC, CVX, MRK; XOM (renovar con el 3T26); ORCL (renovar con el 1T del año fiscal 2027).

### v1.2.95 (31/10/2026): Análisis Fundamental nuevo, tanda 3

- Reescritas con el formato v4: JNJ, ASML, PLTR y COST. Van 22 de 166.
- Pendientes de leer su informe del 3T26 (la SEC no respondió el 31/10): MA, ABBV, INTC, CVX; y XOM para renovar con el 3T26.

### v1.2.94 (31/10/2026): Análisis Fundamental nuevo, tanda 2

- Reescritas con el formato v4 y su último informe oficial: LLY, MU, WMT, JPM, AMD, V y XOM (más BRK-B de la v1.2.93). Van 19 de 166.
- XOM usa el informe del 2T26 (el del 3T26 salió el 30/10 y no se pudo leer todavía): se renueva en la próxima vuelta.

### v1.2.93 (29/10/2026): Análisis Fundamental nuevo, BRK-B y listas

- BRK-B reescrita con el formato v4 (informe del 2T26). El texto del análisis admite listas cortas (un párrafo con un ítem por línea que empieza con "- ").
- La tanda sigue cuando vuelva a estar disponible la lectura de páginas web (límite semanal de la herramienta, se renueva el 31/10).

### v1.2.92 (29/10/2026): Análisis Fundamental nuevo, tanda 1 (10 empresas)

- Reescritas con el formato v4 y su último informe oficial: NVDA, AAPL, GOOGL, MSFT, AMZN, TSM, META, AVGO, TSLA (más NEE de la v1.2.91). Resultados del 3T26 cuando ya estaban publicados (Alphabet, Microsoft, Amazon, Meta, Tesla, TSMC); en las demás, el último trimestre informado.
- Donde la ganancia contable está distorsionada (ganancias o pérdidas por inversiones en Alphabet, Amazon y NVIDIA; coberturas en NEE), la valuación usa una ganancia de referencia explicada en el texto.
- `mes_cierre_fiscal` (opcional): el PER histórico usa el precio del cierre de cada año fiscal (NVIDIA: enero; Apple: septiembre; Microsoft: junio). Si los estados están en otra moneda (TSMC: TWD), el PER histórico no se dibuja.

### v1.2.91 (29/10/2026): Análisis Fundamental nuevo (formato v4: un artículo con tesis)

- **Estilo nuevo, pedido por Guille**: el Análisis Fundamental pasa a ser un artículo con tesis (título con la idea central, fecha, resumen de 3 puntos, introducción con gancho desde la macro o la última noticia, 3 a 5 secciones con títulos que afirman algo, valuación, conclusión y pros y contras). Enseña: cada indicador clave dice qué es, qué pasa si empeora y cuál es un nivel sano. Pocas cifras por párrafo, siempre comparadas (con su historia, su industria, la guía de la empresa o la macro). Reglas en `data/prompt_analisis_fundamental_v4.txt`; validación y pantalla en `data/af_v4.py` y `ui/ficha.py` (`tiles_analisis_v4`).
- **Último informe oficial**: cada análisis se escribe leyendo el comunicado de resultados o el 10-Q/10-K/20-F más reciente (SEC u oficial). Cada dato tomado de ahí queda en «hechos» con su link y se muestra en Fuentes.
- **Valuación que no envejece**: los números del día van como marcadores (`{precio}`, `{per_ref}`, `{vs:per}`, `{ind:per}`, `{dy}`, `{bono10}`, `{fv}`, `{dist_fv}`, `{retorno}`...) que la app completa con el precio del día; se ven subrayados («dato del día»). Los múltiplos del día salen del caché ajustados por el precio en vivo. Si un marcador no se puede calcular, la oración no se muestra. Con `ganancia_ref` (ganancia ajustada que guía la empresa) el PER se calcula con esa ganancia cuando la contable está distorsionada. Bono a 10 años: Yahoo (^TNX), con respaldo en `data/macro_numeros.json`.
- **Gráficos**: el redactor elige 2 o 3 de una lista fija (`[[grafico:clave]]` en el texto) y la app los dibuja con los datos reales: ingresos, márgenes y ROE/ROIC contra el promedio de su industria, flujo libre, flujo contra inversión, deuda neta, cobertura de intereses (con líneas de «sano» y «alarma»), acciones, ganancia por acción, dividendo y PER histórico contra su mediana.
- **La calidad** se muestra junto a la Conclusión (no arriba). Los promedios de la industria no se nombran en el texto («el promedio de su industria»): Damodaran va en Fuentes. No se nombra a otros autores.
- `generar_analisis_fundamental.py --prompt4 TICKER` arma el prompt nuevo; `--agregar` valida los dos formatos. Los análisis del formato anterior se siguen mostrando hasta que se reescriban. Primer análisis nuevo: NEE.

### v1.2.90 (29/10/2026): sin Deuda / Patrimonio de la industria en Ratios Financieros

- **Corrección**: la columna «Industria» ya no muestra Deuda total / Patrimonio. El D/E de Damodaran (planilla de betas) usa el valor de MERCADO de las acciones; el de la empresa usa el patrimonio CONTABLE. No son comparables (en una empresa que vale 10 veces su patrimonio, el de mercado da 10 veces menos). Siguen margen bruto, operativo y neto, ROE y ROIC.

### v1.2.89 (29/10/2026): el promedio de la industria se compara con la región de cada empresa

- **Planillas regionales de Damodaran** cargadas en `data/damodaran/regiones.json` (Mercados Emergentes, Europa, Australia/Nueva Zelanda/Canadá y PER global). La columna «Industria» de Ratios Financieros usa la región de la empresa; la nota al pie dice con qué región se comparó.
- **Regiones** (`REGION` en `data/damodaran_mapa.py`): emergentes (VALE, ITUB, NU, PBR, HDB, IBN, INFY, BABA, NTES, PDD, MELI, TSM), Europa (21 empresas, entre ellas HSBC, SAP, ASML, NVS, SHEL), Australia/NZ/Canadá (AEM, SHOP, BHP). ACN, MDT y LIN se comparan con EE.UU.
- **Japón** (MUFG, TM, SONY): Damodaran no tiene planilla de Japón, así que se comparan con EE.UU. y la nota lo dice.
- **Australia/NZ/Canadá** solo trae márgenes y PER: ROE, ROIC y deuda/patrimonio quedan en blanco para BHP, AEM y SHOP. Nunca se completa con EE.UU.
- El archivo de PER global está cargado pero todavía no se usa. Primas por país, tasas, rating sintético, betas, WACC, detalle de deuda e histórico quedan para el DCF (decisión de Guille).

### v1.2.88 (29/10/2026): promedio de la industria (Damodaran) en Ratios Financieros

- **Ficha > Estados Financieros > Ratios Financieros**: columna nueva «Industria» con el promedio de la industria de EE.UU. de Damodaran (datos a enero de 2026) para margen bruto, operativo y neto, ROE, ROIC y deuda/patrimonio. En bancos, brokers y seguros sólo margen neto y ROE. Si no hay dato, queda en blanco. Debajo de la tabla se aclara la industria, la cantidad de empresas y la fuente («Damodaran, ene-2026»). Son promedios del conjunto, no un número ideal.
- **Tabla empresa -> industria** de Damodaran para las 166 empresas (`data/damodaran_mapa.py`), aprobada por Guille.
- **Datos cargados** en `data/damodaran/` (todos con la fuente y fecha): márgenes, P/B y ROE, PER, EV/EBITDA, P/S, costo de capital, betas, capex, crecimiento fundamental del EBIT, histórico de PER, EV/EBITDA y márgenes a fin de 2015 y 2020, primas de riesgo por país (julio 2026), tasas de impuesto por país, y la tabla de rating sintético (cobertura de intereses -> rating y spread). Todo lo de abajo se usa para el DCF y por ahora no se muestra: primas de riesgo, tasas, rating, histórico y betas.
- Pendiente (decisión de Guille): planillas regionales (Mercados Emergentes, Europa) para comparar a las empresas de fuera de EE.UU. con su región.

### v1.2.87 (29/10/2026): informe con «por qué», botón de confirmar, noticias locales y menú

- **Informe de cartera**: cada sugerencia de «Qué ajustaría» lleva su **Por qué** (oro: reaseguro contra la inflación y sostén en momentos de incertidumbre; emergentes → desarrollados: menos volatilidad; defensivas, sector, empresas grandes, liquidez, etc.) y, cuando mueve peso entre grupos, **cuántos puntos**. Los grupos nombran lo que los compone: «Renta fija 12 % (AO28 y VSCXO)», «Energía (PBR y CVX)».
- **Liquidez**: la frase pasó a «Se sugiere contemplar una liquidez del 10 al 15 % para aprovechar las oportunidades del mercado»; pasarse de ese rango se avisa como decisión a tomar a propósito.
- **Botón «Analizar mi cartera»**: antes de evaluar hay que confirmarlo (se vuelve a pedir si cambia el archivo o el texto).
- **Noticias locales**: 3 notas de Argentina, una de ellas la del dólar del día.
- **Menú**: «Ideas de inversión» antes que «Evaluá tu Portfolio», más compacto, y la línea «Versión de la app: vX · Powered by Claude AI».
- Pendiente (decisión de Guille): medias de sector con datos de Damodaran (no se pudo bajar desde el entorno de trabajo; hay que cargar sus planillas).

### v1.2.86 (29/10/2026): Evaluá tu Portfolio con dos mosaicos

- **Dos mosaicos lado a lado** (apilados en el celular): «Evaluá tu Cartera de Inversiones» (con el texto «Subí tus posiciones y recibí una evaluación gratuita…») y «Conocé tu Rentabilidad Anual». Se abren al tocarlos y se cierran al volver a tocar. Las dos secciones quedan armadas, así que no se pierde lo cargado al cambiar de mosaico.
- La opción «De a poco, parejo en el tiempo» pasó a llamarse «Aportes periódicos a lo largo del camino» (el cálculo no cambia).

### v1.2.85 (29/10/2026): menú ordenado, paneles compactos, buscador letra por letra, «Liquidez» aparte de la renta fija

- **Menú**: Quiénes somos, Nuestras Redes, Abrí una cuenta con nosotros, Contactános y Comentarios, todos juntos y en ese orden. «Quiénes somos» ahora es un panel desplegable más.
- **Paneles compactos**: los desplegables de cuenta, redes, contacto y quiénes somos tienen alto y ancho según su contenido (ya no ocupan toda la pantalla; en el celular sí van a pantalla completa).
- **Calendario y noticias**: sólo «Hoy» va en rosa viejo. Argentina en celeste y EE.UU. en azul marino. Solapas «Próximos Resultados Empresariales» y «Próximos Eventos Financieros». «Antes/Después del cierre» en texto común (sin negrita ni color).
- **Noticias sin relleno**: se descartan temas ajenos al mercado (Halloween, deportes, espectáculos, etc.) y se deja una sola nota de cotización del dólar por día. Puede haber menos de 5 notas.
- **Buscador**: filtra por el *comienzo* del ticker o del nombre y se angosta letra por letra. Cada empresa aparece en dos formas («TICKER · Nombre» y «Nombre · TICKER»).
- **Informe de Evaluá tu Portfolio**: el efectivo se llama **Liquidez** y ya no se mezcla con la renta fija. Las clases invertidas se comparan sobre lo invertido (sin contar la liquidez). Una liquidez de **10 a 15 %** se considera bien tolerada; arriba de 15 % se avisa y se sugiere un ajuste; debajo de 10 % es informativo. Para 70+ se mantiene su referencia propia de efectivo.

### v1.2.84 (29/10/2026): menú con paneles hacia el centro, logos en ETFs, ideal de 2 a 5 %, «Un vistazo rápido»
- **Menú lateral**: todas las entradas son títulos con la misma flechita «›». Filtro de Empresas / Filtro de ETFs, Noticias Calientes, Calendario Financiero, Nuestras Redes, Contactános, Abrí una cuenta y Comentarios se abren como **paneles hacia el centro** de la página (en el celular ocupan la pantalla, con «‹ Menú» para volver). Espacio visible entre Quiénes somos y el resto, y antes de Comentarios. **ESC** cierra el menú.
- **ETFs**: la tabla ahora muestra el logo del gestor al lado de cada ETF (se carga desde internet; si no está disponible aparece un ícono dibujado).
- Gráfico chico de valoración: «Más barata» / «Más cara» con mayúscula inicial.
- Buscador: al escribir «O» aparece Realty Income (orden por largo del ticker).
- «Evaluá tu Portfolio»: el peso ideal de cada empresa pasa a **2 a 5 %**, dicho como ideal de diversificación (una guía, no una obligación). Los ETFs no entran en esa regla.
- Ficha: el título «Resumen» pasa a **«Un vistazo rápido»**.
- Análisis Fundamental: nuevo estilo de lectura amena (como una charla con un amigo que sabe) y foto macro de hoy en `data/macro_actual.txt` (solo contexto verificado; los números de cada empresa salen únicamente del bloque de datos).
- Análisis Fundamental **completo: las 166 empresas** de la app tienen su análisis escrito en el estilo de Realty Income (negocio, foso, números, balance, gerencia, fortalezas, debilidades, qué vigilar, conclusión). Todos pasan el validador. Cuando Yahoo no trae un dato (o es inconsistente, por ejemplo deuda neta o EBITDA con cargos mezclados) el texto lo marca como «dato a verificar» en lugar de inventarlo; las empresas con balances en otra moneda (DKK, GBP, EUR, JPY, etc.) lo dicen en el texto.

### v1.2.83 (29/10/2026): menú lateral, tablas más arriba, "Evaluá tu Portfolio" con PDF y rentabilidad anual
- **Menú lateral (☰)**: a la derecha del toro; al pasar el mouse dice «MENU». Orden: Filtro, Noticias, Calendario (con solapas «Próximos resultados empresariales» y «Próximos eventos financieros»), Evaluá tu Portfolio, Ideas de inversión (sección en construcción); abajo, separado: Quiénes somos, redes y contacto; y más abajo Comentarios y la versión de la app. Lo que estaba arriba de la tabla se movió ahí, así que las tablas (Empresas y ETFs) quedan más arriba. Fuera del inicio, Filtro/Noticias/Calendario llevan al inicio con el menú abierto.
- Al lado de «TodoCedears» hay un solo botón: «Exchange Traded Funds (ETFs)» cuando estás en Empresas, y «Empresas» cuando estás en ETFs.
- Cabecera de las tablas en celeste suave (contrasta con la barra negra).
- **Evaluá tu Portfolio** (antes «Evaluá tu Cartera»): sin selector de moneda (se detecta sola: columna Moneda, símbolo $ / USD, título del archivo, bonos terminados en D/C; solo si algún monto no la dice se pregunta con una casilla), el ejemplo de edad sin negrita, nuevo subtítulo.
- **Lee PDFs** de resumen del broker (probado con Balanz: tablas por tipo de activo con valor en $, efectivo en pesos y dólares y dólar MEP del resumen como tipo de cambio sugerido). No se guardan datos personales: solo tickers y montos. Requiere `pypdf` (requirements.txt). PDFs escaneados (foto) no se pueden leer.
- Nueva solapa **«Conocé tu rentabilidad anual»**: fecha de inicio + dinero aportado + capital final → rentabilidad anualizada **estimada** (rango entre «todo al principio» y «aportes parejos en el tiempo»; nominal, sin inflación).
- Análisis fundamental de O (Realty Income) reescrito con el nuevo estilo (más amable, con lo que puede salir mal y qué vigilar). Datos Yahoo refrescados (paquetes, técnicos, ETFs).
- No hay contador de visitantes: requiere un servicio externo o cuenta; la versión de la app sí se muestra en el menú.

### v1.2.82 (28/10/2026): Tu Cartera entiende planillas pegadas desde Excel (compras repetidas, subtotales, sectores)
- Caso real: la planilla propia de Guille (Ticker, Sector, Capitalización, Fecha, #, Coste base, Capital invertido) pegada como texto no se entendía. Arreglado:
  - Al pegar tablas de Excel (con tabulaciones) se conservan las celdas vacías (antes se corrían las columnas).
  - Reconoce "Capital invertido" como monto (y avisa en pantalla que es lo que se pagó, no el valor de hoy, así que los porcentajes salen sobre ese costo).
  - Las filas sin ticker son otra compra del ticker de arriba, y las compras repetidas se suman (una empresa = una posición; así la regla de 3 a 5 % no se rompe).
  - Se ignoran subtotales, totales y títulos como "Posiciones cerradas" o "Resto del mundo"; "Renta Fija" como título de grupo vale más que una columna que no se entiende.
  - La columna "Sector" se usa como Tipo: Technology, Consumer Def, Energy, Healthcare, REIT, MLPs, Divis Emergentes... se leen como renta variable; "ETF EDIV" se limpia a "EDIV".
- Resultado con esa planilla: 63 posiciones, la suma del bloque de EE.UU. coincide al centavo con el total de la planilla (128.337,08).
- Tests: `test_v181.py` ahora 27 chequeos, con la planilla real como muestra (`cartera_guille.txt`).

### v1.2.81 (28/10/2026): Tu Cartera lee casi cualquier Excel/CSV y la barra pasa a rosa
- **Lector adaptable** (`ui/cartera.py: leer_tabla`, `leer_archivo_info`): ya no hace falta el formato de ejemplo. Busca el encabezado en las primeras 30 filas (se saltean títulos y datos de la cuenta), reconoce columnas por sus nombres (Ticker/Símbolo/Especie/Instrumento/Descripción; Monto/Valuación/Valorizado/Importe/Total…; Cantidad/Nominales × Precio/Último; Moneda; Tipo/Rubro), ignora precios de compra, resultados y variaciones, se saltea las filas de Total, usa los títulos de grupo ("Acciones", "Bonos") como Tipo, prefiere la columna en dólares si hay una en pesos y otra en dólares, limpia "AAPL - Apple Inc" a "AAPL", acepta solo porcentajes y archivos sin encabezado (ticker = primera columna, monto = primera columna numérica). `1.500` se lee como 1500 (punto de miles).
- Varias hojas: usa la que tiene más posiciones y lo avisa en pantalla. CSV: detecta codificación (UTF-8 / Windows) y separador (; , tab |). Se aceptan .xlsx, .xlsm, .xls (con `xlrd` en requirements), .csv, .tsv y .txt. Si no entiende el archivo, el mensaje dice qué necesita.
- Límite honesto: se probó con estructuras simuladas de brokers, no con archivos reales de cada uno; si un archivo trae algo muy raro, queda el Excel de ejemplo o pegar texto.
- Barra "Evaluá tu Cartera" en rosa suave con letras blancas; la tarjeta, los pasos, las etiquetas y la zona de carga siguen el mismo rosa.
- Tests: `test_v181.py` (17 chequeos) y los de cartera anteriores.

### v1.2.80 (28/10/2026): la conclusión del resumen es una foto del momento actual
- La "Conclusión:" del resumen del análisis ya no especula con el peor escenario ("si los clientes frenan…"): es una sola oración que retrata la empresa y su momento (calidad, foso, números), y si la empresa es mala lo dice con crudeza. El bear case y el bull case siguen más abajo (debilidades, fortalezas y Qué vigilar). El validador rechaza las hipótesis ("si pasa X…") en esa oración. Reescritas las conclusiones de los 4 ejemplos (también el cierre de la sección Conclusión).

### v1.2.79 (28/10/2026): calendario económico, pantalla de cartera simple, regla de 3 a 5 % por empresa, conclusión corta
- **Calendario económico**: el recuadro "Calendario" (entre Noticias y el Filtro) tiene dos solapas: "Resultados de empresas" (como antes) y "Economía", con solo el evento y la fecha de los próximos 60 días. Las fechas son las de los calendarios oficiales de la Reserva Federal (decisión de tasas), el BLS (inflación IPC y empleo de EE.UU.), el BEA (PIB y inflación PCE de EE.UU.) y el INDEC (inflación, actividad, comercio exterior, PIB y desempleo de Argentina). Se guardan en `data/calendario_economico.json` (no es una conexión en vivo: hay que actualizar el archivo; el INDEC publica su calendario por semestre, así que el de 2027 se carga cuando salga). Ya cargado: Fed, BLS y BEA hasta diciembre de 2027 e INDEC hasta diciembre de 2026.
- "Noticias Calientes del día" con mayúscula.
- **Evaluá tu Cartera**: la barra naranja es un click que abre su propia pantalla (`?pagina=cartera`). La pantalla tiene una sola tarjeta: edad, perfil, moneda de los montos y el Excel (con el "Excel de ejemplo" y, aparte, pegar como texto). Sin pasos ni explicaciones.
- **Regla de 3 a 5 % por empresa** en la evaluación: cada acción o CEDEAR debería pesar entre 3 % y 5 % de la cartera; la devolución lista las que pasan de 5 % y las que pesan menos de 3 %, y agrega el ajuste. Los ETFs, bonos, fondos, oro y efectivo no entran en esta regla.
- **Conclusión del resumen del análisis**: una sola oración (hasta 45 palabras) que cierra la idea (riesgo + consecuencia) sin explicar el porqué. Cambiados el prompt, el validador y los 4 ejemplos.

### v1.2.78 (28/10/2026): análisis sin "faltan datos", cierre de la idea, Qué vigilar con porqué, clientes, fuentes con 10-K/10-Q, detector de renovación
- **Pantalla**: la barra "Evaluá tu Cartera de Inversiones: subí tu Excel y recibí una evaluación gratuita." es más clara (durazno a amarillo suave, letra marrón); la tabla de ETFs va de punta a punta y ya no dice "59 ETFs"; la tarjeta de la empresa/ETF sube más; las solapas de la empresa van siempre en una sola línea (el tamaño de letra se ajusta al ancho de la pantalla).
- **Recuadro gris al bajar**: era la flechita de "hay más abajo", que al leer quedaba como una caja con sombra encima del texto. Ahora es chica, oscura y se ve solo al comienzo de la página.
- **Análisis fundamental**: (1) la "Conclusión:" del resumen cierra la idea: todo riesgo nombrado lleva su consecuencia; (2) "Qué vigilar" tiene la forma "INDICADOR: por qué importa y qué señal mirar"; (3) Fuentes: sale la línea "texto redactado con inteligencia artificial" y se agrega la base oficial (10-K y 10-Q de la SEC; 20-F y 6-K en empresas extranjeras) con link a los informes en EDGAR; (4) nuevo campo `clientes` (principales clientes, con links a las empresas de la app) y un párrafo "A quién le vende" en El negocio; (5) regla de datos que faltan: nunca bajan la calidad ni aparecen en el cuerpo (el validador rechaza "no hay datos...", "no se puede evaluar..." fuera de la conclusión); si falta un dato muy importante, solo la Conclusión dice "es recomendable investigar..." (cambiadas las guías de bancos y seguros, que provocaban eso en JPM); (6) las listas de "Ideal para / Menos adecuada para" empiezan con mayúscula; (7) "Calidad y PRECIO hoy".
- **`af_pendientes.py`** (nuevo): detector de análisis para renovar. Compara la "firma" de los estados de Yahoo con la que tenía el análisis al escribirse (cada análisis nuevo la guarda solo). Estados: renovar, esperar datos, viejo (más de 120 días) y sin análisis. `--json` para tareas programadas; `--sellar` para los análisis anteriores.
- Los 4 ejemplos (TJX, NVDA, JPM, O) reescritos con estas reglas; clientes tomados de los informes oficiales (10-K de NVIDIA: dos clientes directos con 22 % y 14 % de las ventas; 8-K de Realty Income a junio 2026: ningún inquilino pasa de 3,3 % del alquiler).

### v1.2.77 (28/10/2026): barra naranja "Evaluá tu Cartera", buscador corto, "Volver a Empresas"

- **Evaluá tu Cartera** sale de la franja negra y pasa a ser una barra naranja de punta a punta, en el mismo formato que Noticias, Calendario y Filtro (en el inicio de Empresas y en el de ETFs; cerrada al abrir). Adentro, los datos se cargan en 3 tarjetas: 1) edad y perfil, 2) moneda, 3) Excel/CSV o texto. La página `?pagina=cartera` sigue existiendo.
- Buscador de la franja: más corto (unos 15 caracteres) y con la lista de sugerencias más ancha.
- "← Volver al Inicio" de la página de empresa pasa a "← Volver a Empresas".

### v1.2.76 (28/10/2026): Evaluá tu Cartera más visual y con conversión de moneda, menú junto a Sobre Nosotros, páginas más compactas, conclusión en color

- **Evaluá tu Cartera** (antes "Tu Cartera") pasa a la franja negra, al lado de "Sobre Nosotros". La evaluación se ve con tarjetas: torta de la cartera, barras de pesos con indicador (en línea / te pasás / te faltan), barra apilada por país y por tipo de empresa, y los ajustes en pasos numerados (`ui/cartera_visual.py`).
- **Moneda:** columna opcional "Moneda" (USD / ARS) en el Excel, selector para los montos sin moneda y conversión automática a dólares con el CCL implícito de los CEDEARs de hoy (editable; si no se puede calcular, se escribe). El informe PDF y los porcentajes salen ya convertidos.
- Páginas de empresa, ETF y cartera: el contenido sube ~75 px (el "Volver" queda justo debajo de la franja en pantallas anchas).
- Análisis Fundamental: en el Resumen, "Conclusión:" va en negro y la oración, en el color de la calidad y con mayúscula inicial.

### v1.2.75 (28/10/2026): Tu Cartera con 4 bloques, renta fija argentina, membrete con los autores

- La devolución de Tu Cartera ahora son 4 bloques: **Pesos**, **Diversificación geográfica**, **Diversificación sectorial** y **Conclusiones y qué ajustaría** (con los ajustes ordenados). Se sacó "qué dice el screener". La geografía también ubica ETFs (por país o categoría) y acciones argentinas.
- Reconoce renta fija argentina por formato de ticker (Bonares y Globales, LECAP/BONCAP, LECER, Boncer, Discount/Par/Cuasipar, duales, dólar linked, Bonte, Provincia de Buenos Aires y Córdoba), acciones argentinas del panel líder (con su sector) y, por la columna Tipo o el nombre, obligaciones negociables, fondos, cauciones y cuentas remuneradas. Lo que no reconoce se lista y se pide el Tipo. Los Excel de brokers con Cantidad y Precio (sin Monto) también se leen.
- Membrete del informe: Finanzas para Médicos Argentina · Guillermo Di Palma AP 2372 y María Laura García.

### v1.2.74 (28/10/2026): carteras por edad completas, informe descargable, composición de ETFs con links, calendario por ticker, dividendos por defecto

- **Tu Cartera:** rangos <30, 30-39, 40-49, 50-59, 60-69 y 70+ (los de 30-39, 60-69 y 70+ con las tablas que pasó Guille; en 70+ la mitad es efectivo, cuentas remuneradas y cauciones). Botón "Descargar informe en PDF" con el membrete de Finanzas para Médicos Argentina (logo, nombre, fecha, cartera cargada, devolución y aviso legal); se arma en memoria y no se guarda nada (`ui/cartera_informe.py`, usa reportlab; sin reportlab baja un HTML imprimible).
- ETFs: en "Composición", las tenencias que están en TodoCedears son un link a la página de esa empresa.
- Calendario de Resultados: buscador por ticker (fecha, días que faltan y antes/después de la apertura). El Resumen de la empresa suma el horario a la fecha de resultados.
- Tabla: Dividend Yield viene elegido por defecto.

### v1.2.73 (28/10/2026): "Tu Cartera", logo del gestor en los ETFs, textos categóricos sin "modelo"

- **Tu Cartera** (botón nuevo junto a Empresas y ETFs, `?pagina=cartera`): la persona pone su edad y su perfil, sube su cartera en Excel o CSV (hay un Excel de ejemplo para descargar; también se puede pegar como texto) y recibe una orientación: en qué tipo de activo se pasa o le falta peso, cómo está su renta variable por geografía y por tipo de empresa (cíclico / sensible / defensivo), concentración y qué dice el screener de sus empresas. No se muestran las carteras de referencia (están en `data/carteras_modelo.py`, uso interno) y no se guarda nada. Lógica en `ui/cartera.py`; sin IA paga.
- ETFs: el icono es el logo de la empresa que los diseña (gestor), por favicon como los logos de empresas (`ui/etfs.py: DOMINIO_GESTOR`).
- Análisis fundamental: la conclusión del Resumen va sin color, en frase categórica; "Calidad y precio hoy" usa el precio y el Fair Value reales (calculados por código) y ya no dice "modelo" sino "por múltiplos".

### v1.2.72 (28/10/2026): Calendario de Resultados en la fila, conclusión en color de letra, "Ideal para inversores que…", filtros técnicos

- **Calendario de Resultados** (título con R mayúscula): ahora va **entre Noticias y Filtro, los tres en la misma fila** (el que se abre se ensancha), y muestra los **próximos 60 días**. Adentro dice "Próximos 60 días · N empresas".
- **Resumen**: se sacó la pastilla "Calidad del negocio" y el veredicto de arriba. La información quedó en una sola oración al final del Resumen, **"Conclusión: …"**, escrita **con las letras del color de la calidad** (verde oscuro Excelente, verde oliva Muy buena, ocre Buena, naranja Regular, rojo Pobre) para que el lector asocie el color con la conclusión.
- **Conclusión de abajo**: sin bloque de color. Texto + **"Ideal para inversores que…"** y **"Menos adecuada para inversores que…"** (campos nuevos `ideal_para` y `menos_ideal`, el validador los exige; el `veredicto` pasó a ser opcional y no se muestra) + la línea "Calidad y precio hoy" que arma el código. Se sacó "Del más al menos importante." de los puntos débiles.
- **Parámetros técnicos en el filtro** (información, no entran al puntaje ni son señales): RSI de 14 ruedas, precio contra el promedio de 50 y de 200 ruedas, distancia al máximo de 52 semanas, rendimiento 1 mes / 3 meses / en el año / 1 año y volumen relativo (5 días contra 3 meses). En Empresas son un grupo nuevo de pastillas ("Parámetros técnicos") de *Variables a ver en la tabla*: suman una columna y, con mínimo o máximo, filtran. En ETFs son campos de mínimo y máximo dentro de "Filtro de ETFs".
  - Los datos salen de `data/tecnicos.json`, que baja **`bajar_tecnicos.bat`** (14 meses de cierres y volumen de Yahoo, de a 20, con pausa; unos 2 a 4 minutos). Sin el archivo, las columnas quedan vacías y el filtro de ETFs avisa. Conviene correrlo una vez por semana y subir `data/tecnicos.json`. Los cálculos reusan los de la solapa Análisis Técnico (`ui/tecnico.py`).
- **Traducción**: Google rechazaba con "429 Too Many Requests" a partir del ETF n.º 50. Ahora hay pausa entre pedidos y, si igual rechaza, reintenta esperando 10, 30 y 60 segundos. Para los que quedaron en inglés: `bajar_etfs_yahoo.bat SMH ARKK CIBR IBB ICLN ITA XME GDX COPX`.
- Calendario: `bajar_paquetes_yahoo.bat` (v1.2.71 o posterior) guarda además `agenda.momento` ("antes" / "despues" de la apertura).

### v1.2.71 (28/10/2026): Análisis en 2 columnas con Score, flecha "hay más abajo", Calendario de resultados, noticias con color y traducción sin instalar nada

- **Análisis Fundamental (formato v3.1)**: el Resumen ahora son dos placas: a la izquierda el texto (con lo más importante en **negrita**, el foso nombrado con palabras y una frase que explica el riesgo de la IA, y cierra con "Conclusión: …" firme) y a la derecha el **Score de calidad** (0 a 100, en color, número en blanco; por ahora es el puntaje del modelo). Se sacó "Los números de un vistazo" (está en Estados Financieros). Orden: Resumen → El negocio → La ventaja competitiva → Puntos fuertes | Puntos débiles → **Entendiendo los números** (Los números, Deuda y solidez, Gerencia y uso del capital) → Qué vigilar → Conclusión (coloreada por calidad) → Fuentes. Texto justificado, con la misma letra que el resto de la app.
- **Conclusión que no se contradice con la valoración**: el texto escrito habla solo de la calidad del negocio; la línea "Calidad y precio hoy" la arma el código cruzando la calidad con la categoría de valoración vigente (`AF.cruce`), así nunca queda vieja. NVDA ahora es "Excelente".
- **Flecha ⌄** (`ui/flecha.py`): en todas las páginas, abajo al centro, aparece mientras quede contenido para ver; al tocarla baja casi una pantalla.
- **Calendario de resultados** (`ui/calendario.py`): recuadro en la home de empresas, "Próximos 30 días" agrupado por día (Hoy / Mañana), con logo, ticker (link a la ficha) y si reporta **antes de la apertura / después del cierre**. Las fechas salen de `agenda.resultados` de `paquetes_yahoo.json`. El horario se captura al correr `bajar_paquetes_yahoo.bat` (`yahoo_extra.momento_resultados`, a partir de la hora que informa Yahoo; si Yahoo no confirmó el horario no se muestra). Hasta entonces el recuadro lo avisa una sola vez.
- **Noticias**: Locales, Estados Unidos y Resto del mundo tienen cada una su color (celeste, azul, violeta) con borde de color en los titulares, para distinguirlas de los títulos.
- **Traducción sin instalar nada** (`data/traduccion.py`, solo librería estándar): prueba Google y MyMemory (y deep-translator si ya estuviera). Si falla, el aviso de `bajar_etfs_yahoo` ahora dice el motivo real.
- Pendiente: filtros técnicos para empresas y ETFs (a definir qué parámetros), Score de calidad definitivo.

### v1.2.70 (28/10/2026): Análisis Fundamental en formato único, estilo Pat Dorsey

- **Mismo formato para todas las empresas**: Resumen (abstract con la conclusión al final y la "Calidad del negocio" en color: Excelente / Muy buena / Buena / Regular / Pobre, con la escala de colores de la Valoración), Los números de un vistazo (una tabla armada por el programa), El negocio, La ventaja competitiva (foso), Los números, Deuda y solidez financiera, Gerencia y uso del capital, Puntos fuertes y débiles, Qué vigilar (reemplaza a "Tesis de inversión"), Conclusión (con el color de la calidad) y Fuentes.
- **Fuentes idénticas en todos los análisis** (las pone el código, `AF.FUENTES`): Yahoo Finance para estados, descripción, dividendos y directivos; foso y etapa estimados por TodoCedears; texto redactado con IA sin cifras de otras fuentes. Se eliminaron las cifras de Morningstar del ejemplo de TJX.
- **Perfiles automáticos** (`data/af_perfiles.py`): el programa elige solo el tipo de empresa (banco, seguros, mercados/gestoras, pagos y datos, REIT, utilities, energía, materiales, joven o con pérdidas, software, hardware, salud, consumo, general) más las capas "compounder" y "cíclica". El formato no cambia; cambian las filas de la tabla, el título de la sección de deuda y la guía de análisis (tomada de las listas de Dorsey) que recibe quien redacta.
- Prompt reescrito (`data/prompt_analisis_fundamental.txt`): voseo, sin analogías médicas, pocas cifras pero con su año, postura clara sobre la calidad sin recomendar.
- Validador v3 (`AF.validar`): exige calidad, veredicto, secciones, fortalezas, debilidades, "qué vigilar" y conclusión; rechaza menciones a Morningstar, "precio objetivo" o jerga interna.
- Ejemplos escritos: TJX, NVDA, JPM (banco) y O (REIT). `data/foso.json` pasó de 60 a 116 empresas (Modo lote del DCF).

### v1.2.69 (27/10/2026): categorías de ETFs nuevas (con apalancados e inversos) y Análisis Fundamental estilo TJX
- **Categorías de ETFs** (`data/etfs.csv`, en este orden): USA, Internacionales con USA, Internacionales no USA, USA según Sectores, Temáticos, Minería, Materias Primas, Criptomonedas, **Apalancados** e **Inversos**. "Commodities" se partió en **Minería** (XME, GDX, COPX, URA) y **Materias Primas** (GLD, SLV, USO, GSG, CORN, SOYB); "Especializados" pasó a **Temáticos**. Los nombres se cambian en la columna `categoria` del CSV (el orden de los filtros es el orden de aparición).
- **4 ETFs nuevos** (BYMA tiene CEDEAR de los cuatro): **TQQQ** y **SPXL** (apalancados 3x, ratio 25:1) y **SH** y **PSQ** (inversos -1x, ratio 8:1). Cada descripción advierte que se rebalancean todos los días y que en plazos largos el resultado puede alejarse mucho del índice. Íconos nuevos "apalancado" (flecha con 3x) e "inverso" (flecha hacia abajo). Ahora son 59 ETFs.
- **Análisis Fundamental estilo TJX** (la solapa se rehizo): Resumen → **Cuadro sinóptico** (8 puntos con etiqueta informativa Favorable / Mixto / A vigilar / Informativo, sin PASA / NO PASA) → **El negocio, su ventaja y sus riesgos** (negocio, foso, IA, competidores, gerencia y dividendos, caso bajista) → **8 mosaicos con la tabla por año** (ingresos y margen bruto, EBIT, EPS, acciones, flujo operativo, flujo libre y CAPEX, ROIC y ROE, salud financiera con deuda e intereses), CAGR, promedio contra último dato, "Mirada crítica" y conclusión → puntos fuertes → puntos débiles ordenados → tesis → conclusión → fuentes. Se mantiene el Score de calidad al final.
  - `data/af_tablas.py` arma **todas las tablas y cifras con el código** a partir de `estados` de `paquetes_yahoo.json` (no se tipea nada; una columna sin datos no se muestra; un TTM raro se avisa como "dato a verificar"). Hoy los 166 tienen los 8 puntos; la cobertura de intereses y la deuda de corto/largo plazo aparecen al volver a correr `bajar_paquetes_yahoo.bat`.
  - El **texto** ya no se genera con la API de Claude (no hace falta clave ni pago): se redacta aparte siguiendo `data/prompt_analisis_fundamental.txt` y se carga con `python generar_analisis_fundamental.py --agregar archivo.json`, que **valida el formato** (`AF.validar`). `--bloque TJX` muestra lo que ve quien redacta, `--prompt TJX` el prompt completo y `--estado` cuántas empresas tienen análisis. Se eliminó `generar_analisis_fundamental.bat`.
  - Ideas tomadas de un informe de Morningstar sobre TJX (estilo, no texto): bloque **Lo que dirían los optimistas / los pesimistas** (3 frases c/u, con el mecanismo) arriba, cada apartado arranca con su conclusión, se explica el mecanismo del foso, dónde se gana la plata, "Qué impulsa los resultados", "Gerencia y uso del capital", riesgo principal primero entre las debilidades, y los datos externos solo con fuente nombrada. El validador ahora exige `optimistas` y `pesimistas`.
  - Hay un análisis cargado de muestra: **TJX**. El resto muestra "Próximamente". Los análisis viejos (esquema de la v1.2.68) se siguen viendo con el formato anterior.
- **Calendario de earnings:** todavía no se hizo; las fechas de los 166 ya están en `paquetes_yahoo.json` (`agenda`).

### v1.2.68 (27/10/2026): Análisis Técnico, Análisis Fundamental automático, descripción de los ETFs
- **Solapa "Análisis Técnico y Rendimiento"** (Empresas y ETFs; reemplaza a "Gráfico y rendimiento"): arriba la tabla de rendimientos y el gráfico de siempre; abajo cuatro mosaicos (`ui/tecnico.py`) calculados con los cierres diarios de Yahoo, sin datos nuevos: **Rango de 52 semanas** (barrita, distancia al máximo y al mínimo, promedio de 52 semanas y hoy contra ese promedio), **Promedios móviles** (50 y 200 ruedas, dónde está el precio, cuál está arriba y último cruce: cruz dorada o de la muerte), **Impulso** (RSI de 14 ruedas y MACD 12-26-9) y **Riesgo** (volatilidad anual, caída máxima de 1 y 5 años). Cada fila explica con un ejemplo qué significa. Es información: sin puntaje, sin señales de compra o venta, no entra al Score. Si no alcanzan los datos (por ejemplo, menos de 200 cierres) la fila dice "—". Los cálculos se contrastaron con pandas (SMA, RSI de Wilder, MACD y volatilidad dan igual).
- **Solapa "Análisis Fundamental"** (con F mayúscula): ahora muestra **Resumen** (abstract), **Desarrollo y tesis de inversión** (el negocio, crecimiento y márgenes, ganancias por acción y acciones, caja y retorno sobre el capital, salud financiera, competidores, puntos fuertes, puntos débiles y riesgos, tesis) y **Conclusión**, más el riesgo de la IA a 10 años; el puntaje actual del modelo queda abajo (el Score de calidad se mantiene para más adelante). Sin análisis guardado: "Próximamente". Todo automático:
  - `data/analisis_fundamental.py` arma el bloque de datos de cada empresa (TTM + 4 años fiscales de `paquetes_yahoo.json`, descripción, foso y etapa) con las cifras, ratios y variaciones **calculados por el código**, y avisos cuando un dato falta o es raro (por ejemplo, un TTM de flujo de caja 2 veces el último año fiscal: "dato a verificar").
  - `data/prompt_analisis_fundamental.txt` es el prompt adaptado del de Guille: solo usa los años que hay (sin 2019-2021), intereses y deuda a fondo, sin dividendos ni EPS non-GAAP por ahora, **sin PASA / NO PASA, sin filtros de exclusión y sin los presets personales** (defensa, tamaño mínimo), sin avisos sobre eso, y con la parte cualitativa completa (negocio, indispensabilidad, riesgo de IA, competidores, fortalezas, debilidades, tesis).
  - `generar_analisis_fundamental.py` / `.bat` manda cada bloque a la API de Claude y guarda `data/analisis_fundamental.json` (hace falta `ANTHROPIC_API_KEY`; por defecto el modelo `claude-sonnet-5-5`, se cambia con `AF_MODELO`). `--bloque KO` muestra lo que ve el modelo sin llamar a la API; `--prompt KO` imprime el prompt completo. **No probado contra la API real** (desde acá no hay clave).
- **Intereses y deuda en los estados** (`data/yahoo_extra.py`): filas nuevas "Gasto por intereses", "Deuda de corto plazo", "Deuda de largo plazo" y "Deuda neta", y ratios "Cobertura de intereses", "Deuda neta / EBITDA", "Deuda de largo plazo / Patrimonio" y "Caja / deuda de corto plazo". Para tenerlos hay que volver a correr `bajar_paquetes_yahoo.bat`.
- **Descripción de los ETFs:** `bajar_etfs_yahoo.py` guarda la descripción de Yahoo y la traduce al castellano (`resumen_es`; el `.bat` instala deep-translator); el Resumen del ETF la muestra debajo de la frase corta, aclarando que viene de Yahoo (y, si no se pudo traducir, que está en inglés). Se completaron las frases de BBCA, BBAX, GSG, CORN y SOYB, que solo repetían el nombre.
- **Se sacó "Nuevo"** de la tabla de ETFs (y la fila "Novedad" del Resumen). Empresas no tenía esa etiqueta.
- **Composición vacía:** no es un error: sale de `data/etfs_yahoo.json`, que se carga al correr `bajar_etfs_yahoo.bat`.

### v1.2.67 (27/10/2026): tabla de ETFs igual a la de Empresas, íconos propios, solapa Composición, buscador que filtra
- **Tabla de ETFs:** títulos grises centrados y **ordenables** (ETF, Precio, Descripción, Categoría, Gestor, AUM, Comisión; flechita en la columna activa; los que no tienen el dato quedan al final; en el celular, selector "Ordenar por"), filas alternadas y celdas centradas, como Empresas. Sin orden elegido se ve el orden de `data/etfs.csv`. Se sacó el texto de introducción: lo que decía ("Un ETF es una canasta de activos...") sale al pasar el mouse por el título "ETF", y cada columna explica la suya.
- **Leyenda y Excel:** "Presioná en el ETF para información detallada." y "⬇ Descargar tabla en Excel" arriba de la tabla de ETFs (`ui/exportar.py: excel_etfs_bytes`, con los ETFs que se ven y en el orden elegido); el botón de Empresas pasa a decir igual ("Descargar tabla en Excel").
- **Empresas:** el título de la columna es "Cap. Bursátil" para que entre en una línea (el tooltip y el Excel siguen con el nombre completo).
- **Íconos de los ETFs** (`ui/etf_iconos.py`): 52 dibujos propios en SVG, estilo Bitcoin (círculo de color con un dibujo blanco): banderas dibujadas para EWJ, EWZ, FXI, EWY y BBCA; globos de colores para los internacionales; lingotes de oro, plata y cobre, átomo, maíz, soja, barril, escudo, chip, etc. La columna `icono` del CSV pasa a ser `svg:<nombre>`; si falta, se ven las iniciales.
- **Solapa "Composición"** (entre Resumen y Gráfico): principales tenencias, por sector y por tipo de activo (barras de un color distinto cada una) y por país (gráfico de torta). Yahoo no informa el país: hoy se muestra solo para los ETFs de un único país (columna nueva `pais` del CSV: Japón, Brasil, China, Corea del Sur y Canadá, 100 % por definición del índice); para el resto dice que todavía no hay desglose, y para oro, plata, petróleo, materias primas y cripto dice "No aplica". Si algún día el archivo de Yahoo trae la clave `paises` (lista de `{nombre, pct}`), la torta se arma sola.
- **Resumen del ETF:** se sacó la leyenda del "Ejemplo" de la comisión, "Dividendos" ya no va en negrita y se dejó de decir "cuota" (ahora "unidad"). "Qué tiene adentro" pasó a la solapa Composición.
- **Buscador de la franja:** `filter_mode="contains"`: al escribir quedan solo las opciones que contienen lo escrito (antes, el modo por defecto también dejaba las que tenían las letras sueltas y en orden). En Streamlit viejo sin esa opción cae al modo anterior.
- **IWDA sí tiene CEDEAR:** la nota de BYMA ("Nuevo CEDEAR de ETF habilitado en BYMA") y la ficha de Banco Comafi confirman ratio 24:1 (ISIN AR0352918277, código de Caja de Valores 8704). No figura en el PDF del 16/09/2026, por eso se agregó a mano en `data/byma_cedears.json` con su fuente.

### v1.2.66 (27/10/2026): lista oficial de BYMA guardada, ratios controlados, SGOV y SCHD fuera
- **Lista oficial de CEDEARs de BYMA:** `data/byma_cedears.json` guarda los 445 CEDEARs del PDF "CEDEARs Negociables en BYMA" (actualizado el 16/09/2026): símbolo, nombre, mercado y ratio; para los 59 de la planilla de nuevos CEDEARs (19/08) también ISIN, mercado de origen y monto máximo. `data/byma.py` lo lee (`cargar`, `ratio_oficial`, `controlar`). Es la base para ir sumando a la app los instrumentos que faltan (hoy hay 166 empresas y 55 ETFs; en BYMA hay 445 CEDEARs).
- **Control de ratios:** los 162 símbolos de `data/cedears.csv` que figuran en el PDF coinciden ratio por ratio. BNY y MRSH figuran en el PDF como BK y MMC (mismo ratio); NU no figura; HWM figura 1:1 pero el precio en pesos no es compatible con ese ratio, por eso sigue sin dato. Los 54 ratios de ETF (los 53 que había cargado más IVV) coinciden con el PDF.
- **IVV:** el PDF oficial dice 692:1 (el "IVW 692:1" de Rankia era un error de ticker). Cargado.
- **IWDA:** no figura en el PDF del 16/09 ni en la planilla; en la v1.2.67 se confirmó por la nota de BYMA y la ficha de Comafi (ver arriba).
- **SGOV y SCHD** sacados (no tienen CEDEAR): quedan 55 ETFs y se va la categoría "ETFs del exterior".
- Erratas del PDF anotadas en el JSON: XLU repetido (una fila con el nombre de CIBR), y ratios con formato de hora ("10:01", "5:01", "01:01").
- La **etapa** se ve en negrita igual que el foso (desde la v1.2.65).
- Lista de las 113 empresas que faltan para el foso: se entregó aparte como `LOTE_FOSO_FALTANTES.txt`, en 4 bloques por sector (de las 166 de la app solo 53 tienen foso; las otras 7 del archivo, RIVN, UPS, AAL, MRNA, F, DAL y NUE, no están en la app).

### v1.2.65 (27/10/2026): ratios y links oficiales de los ETFs, etapa de la empresa
- **Ratios de los CEDEARs de ETF:** cargados en `data/etfs.csv` (columna `ratio`) para 53 de los 57 ETFs, tomados de la tabla de Rankia "Listado de ratios de CEDEARs" (actualizada el 20/10/2026, dice estar sincronizada con BYMA de septiembre 2026) y, para BBCA, BBAX, GSG, CORN y SOYB, de la nota de BYMA publicada por DolarHoy (coinciden en GSG, CORN y SOYB). Sin ratio: **IVV** (en la tabla de Rankia el ratio 692:1 figura con el ticker IVW y el nombre "iShares Core S&P 500", que es IVV: no se cargó hasta confirmarlo), **IWDA** (no figura), **SGOV y SCHD** (no tienen CEDEAR). El precio en pesos solo se muestra si pasa el control de coherencia con el dólar implícito de las demás empresas; el ratio puede cambiar por eventos del ETF, así que conviene contrastarlo con la tabla de BYMA.
- **Links oficiales:** columna `web` completa para los 57 ETFs (páginas de iShares, State Street/SPDR, Invesco, Vanguard, VanEck, Global X, ARK, First Trust, Schwab, USCF, Teucrium, SPDR Gold y J.P. Morgan, obtenidas de los resultados de búsqueda de cada gestor). BBCA y BBAX apuntan a la ficha oficial en PDF (J.P. Morgan). El de IWM se armó con el número de producto de iShares (apareció en las páginas profesionales del mismo fondo) y no se pudo abrir desde acá: si alguno no abre, avisame.
- **Etapa de la empresa** ("En crecimiento", "Madura", "Cíclica o de materias primas", "En declive o dificultades", "Con pérdidas y creciendo"): se muestra en el Resumen, debajo del foso competitivo, con una explicación al pasar el mouse. Sale de `data/foso.json` (60 empresas por ahora).
- Los cinco ETF nuevos (BBCA, BBAX, GSG, CORN, SOYB) vuelven a tener como descripción el texto de la imagen original.

### v1.2.64 (26/10/2026): ETFs completos (tabla como la de empresas + página de cada ETF) y buscador con sugerencias
- **Buscador con sugerencias (todas las pantallas):** al escribir un ticker o parte del nombre aparecen las coincidencias, de empresas y de ETFs (los ETFs llevan "· ETF"); al elegir una se abre su página (`?empresa=` o `?etf=`) desde cualquier lugar (home, ETFs, ficha de empresa o de ETF, Quiénes somos). Ya no filtra la tabla por texto (para eso están los filtros).
- **Pantalla de ETFs = la de empresas:** mismas "Noticias calientes", caja "Filtro de ETFs" (categorías) y tabla. La franja dice "Exchange Traded Funds (ETFs)". En la home de empresas, "Filtro de empresas" pasó a "Filtro de Empresas".
- **Tabla de ETFs:** ETF (nombre completo y ticker, con link a su página), Precio (US$), Descripción, Categoría, Gestor, AUM y Comisión. Se sacó el Perfil (queda guardado en el CSV) y todas las banderas; "EE.UU."/"EEUU" → "USA". Se agregó URA (Global X Uranium ETF).
- **Página de cada ETF (`?etf=TICKER`):** encabezado con el ícono de lo que representa (emoji; dibujo propio para Bitcoin y Ethereum), nombre, mercado donde cotiza, precio en dólares y precio/ratio del CEDEAR. Solapas: **Resumen** (qué es + links: sitio del gestor / ficha oficial / Yahoo; datos: gestor, mercado, categoría, inicio, cómo se compra; cifras: precio, NAV, precio vs NAV, AUM, comisión anual con ejemplo en dólares, Distribución / Acumulación / Sin dividendos, rendimiento, dividendo anual, frecuencia y último pago, rango 52 semanas, beta; y "qué tiene adentro": principales tenencias, sectores y tipo de activo), **Gráfico y Rendimiento** (igual que empresas) y **Noticias**.
- **Datos:** `data/etfs.csv` ahora tiene nombre, gestor, mercado, icono, distribucion, ratio, simbolo, web y yahoo. Los datos de Yahoo de cada ETF (NAV, AUM, comisión, dividendos, tenencias, noticias) se piden en vivo y, lo que no responde desde la nube, se completa con `data/etfs_yahoo.json`, que baja `bajar_etfs_yahoo.bat` (3 a 5 minutos). Lo que no hay se muestra "—": nada se inventa.
- **Pendiente:** ratio y símbolo de BYMA de cada CEDEAR de ETF (columna `ratio` de `data/etfs.csv`; hasta entonces la página dice "ratio pendiente de confirmar" y no muestra precio en pesos) y el link oficial exacto de cada ETF (columna `web`; mientras tanto se muestra el sitio del gestor y una búsqueda de la ficha oficial).

### v1.2.63 (26/10/2026): tabla de ETFs
- **ETFs (`?tabla=etfs`, botón "ETFs" de la barra):** tabla con 56 ETFs: los del PDF "Ideas de Inversión · Especial ETFs · Agosto–Septiembre 2026" de Finanzas para Médicos Argentina (51) y los 5 nuevos CEDEARs de ETF (BBCA, BBAX, GSG, CORN, SOYB). Columnas: ETF (con bandera cuando corresponde), Descripción, Categoría y Perfil orientativo (Todos / Mod y Agr / Agr, con los colores del PDF; los 5 nuevos quedan sin perfil hasta que Guille lo defina). (v1.2.66: SGOV y SCHD se sacaron; IWDA lleva la etiqueta "Solo por mesa del broker".) La lupa de la barra filtra por ticker, descripción y categoría (sin importar mayúsculas ni tildes) y los botones de categoría filtran por grupo.
- **Cómo se completa:** los datos están en `data/etfs.csv` (una fila por ETF, separado con `;`, se abre y se guarda con Excel o con el Bloc de notas; también se lee con `,`). Columnas: ticker, descripcion, categoria, pais (para la bandera), perfil, acceso, nuevo, etiqueta. Para agregar un ETF, agregar una fila; no hay que tocar código.
- **Cambios de redacción respecto del PDF:** "Real State" → "Real Estate (inmobiliario)", "dividendendos" → "dividendos", "incluídos" → "incluidos", "se piensan están subvaluadas" → "se cree que están subvaluadas", "se esperan que aumentan" → "se espera que aumenten", "Petroleo" → "Petróleo" y, en EEM, se sacó "y Rusia" (Rusia ya no integra el índice de emergentes desde 2022).
- **Pendiente de confirmar:** en el PDF el ETF de Uranio figura con el ticker "XLY" (el mismo del sector Consumo Discrecional): no se cargó hasta saber cuál es.
- **Datos de Yahoo guardados:** `data/paquetes_yahoo.json` (26/10/2026, 166 empresas) ya está subido; sin fotos de CEO todavía (se agregan con `bajar_fotos_ceo.bat`).

### v1.2.62 (26/10/2026): directivos y accionistas se completan con el archivo aunque Yahoo conteste a medias
- **Directivos / Accionariado:** desde la nube Yahoo a veces contesta a medias (CAT, PM...: trae algún dato pero no la lista de directivos). Como la respuesta no estaba vacía, el archivo `data/paquetes_yahoo.json` no se usaba y la solapa decía "No disponible". Ahora cada campo vacío de "gobierno" (directivos, insiders, instituciones, mayores accionistas) se completa con el del archivo; lo que Yahoo sí contestó se respeta. Además, a la fecha del 26/10 `data/paquetes_yahoo.json` todavía no está subido a GitHub: sin ese archivo no hay nada que completar.

### v1.2.61 (26/10/2026): fotos del CEO (filtro más flexible), textos de las solapas
- **Foto del CEO:** con `resultados_fotos_ceo.txt` de Guille se vio que Wikipedia sí responde y que en 53 empresas la página correcta (nombre, empresa, cargo y foto) era descartada: el filtro exigía una URL exacta de la imagen. Ahora se acepta cualquier imagen servida por Wikipedia/Wikimedia (también `//host/...`). También se sacan los títulos pegados al nombre que manda Yahoo ("Ph.D.", "CPA", "J.D.", "M.B.A., P.Eng."), se acepta la inicial del segundo nombre (Robert **K.** Ortberg → Kelly Ortberg), "president" solo ya no cuenta como cargo (aceptaba a un prócer como CEO de AIG) y las palabras comunes de los nombres de empresas ("American", "Bank", "Group") no alcanzan para dar por buena una página. El diagnóstico muestra la URL cuando la rechaza.
- **Textos de las solapas** (Resumen, Gráfico y rendimiento, Valuación, Dividendos, Competidores, Noticias) con la redacción pedida por Guille.

### v1.2.60 (26/10/2026): Empresas / ETFs sin recargar, buscador en todas las páginas, precios con un decimal, fotos del CEO en un paso aparte
- **Empresas / ETFs:** ya no son links (recargaban toda la página): son botones de Streamlit que cambian de tabla dentro de la misma sesión (la URL cambia, la página no se recarga). Misma ubicación en la barra negra; abajo de la barra en el celular.
- **Buscador:** ahora está también en la página de ETFs, en la ficha de cada empresa y en Quiénes somos. Desde la ficha, buscar vuelve a la tabla de empresas con la búsqueda aplicada. En ETFs todavía no hay tabla para filtrar.
- **Precios:** en dólares con un decimal y punto (US$ 192.3; miles con coma: US$ 1,234.5; debajo de 1 dólar, dos decimales). El CEDEAR en pesos sigue como $ 15.050 (desde 100, sin decimales); por debajo de 100, un decimal con punto.
- **Foto del CEO:** `bajar_paquetes_yahoo` ahora cuenta por qué falla la foto en las tres primeras empresas. Nuevo `bajar_fotos_ceo.bat`: busca las fotos con lo que ya está en `data/paquetes_yahoo.json` (sin volver a Yahoo), con `requests` (certificados de certifi) y el respaldo de siempre; deja el detalle en `resultados_fotos_ceo.txt` y corta si Wikipedia no responde.
- **Noticias — fuentes nuevas (solo prueba):** `probar_fuentes_noticias.bat [canal ...]` mira si se pueden leer los titulares de otcfinancialmarkets.com y de canales públicos de Telegram (`t.me/s/canal`) y guarda `resultados_fuentes_noticias.txt`. La app todavía no usa esas fuentes.

### v1.2.59 (26/10/2026): datos de Yahoo guardados en un archivo, barra con Empresas / ETFs, tabla compacta, info en cada solapa
- **Datos de Yahoo guardados (`bajar_paquetes_yahoo.bat`):** Yahoo no responde seguido desde la nube de Streamlit (Directivos, Accionariado y Estados salían "No disponible"). El script se corre en la PC de Guille (20 a 30 minutos, una empresa por vez con pausa) y guarda dividendos, directivos, accionistas, calendario, estados financieros (con trimestres para el TTM) y la URL de la foto del CEO en `data/paquetes_yahoo.json` (subirlo a GitHub). La app pide primero a Yahoo en vivo y, **lo que no responde, lo completa con ese archivo** y lo avisa con la fecha. No cambia el cache ni los puntajes. Deja `resultados_paquetes_yahoo.txt`.
- **Barra negra:** después del título van el buscador y los links "Empresas" y "ETFs" (la activa va subrayada; por defecto Empresas), y a la derecha "Sobre Nosotros" y "Comentarios". **La tabla de ETFs todavía no existe:** `?tabla=etfs` muestra un cartel "estamos preparando la tabla".
- **Inicio:** el mismo aviso "Aguarde mientras se cargan los datos…" de la página de la empresa (mismo estilo, abajo de la barra) reemplaza a los carteles de Streamlit; la leyenda "Presioná en la empresa…" va en gris, como el link del Excel; "Noticias calientes del día" y "Filtro de empresas" van en el azul de los links.
- **Tabla más compacta:** cada fila es una sola línea: logo chico, nombre en negrita · ticker y la bandera al lado; "Sector · Industria" en una línea ("Sector e Industria" con I mayúscula); la columna Valoración se ensanchó para que no se parta en dos renglones.
- **Solapas:** cada una empieza con una explicación corta y educativa; en Estados Financieros, cada concepto y cada ratio tiene una nota al pasar el mouse. Se sacó de Dividendos el "precio en la recesión" (queda el comportamiento del dividendo). El pie del gráfico del Fair Value dice solo "Cada flecha es el precio…". "CEDEAR: $ 15.050 (Ratio 24:1)". "Valoración por Múltiplos". Foso competitivo en negrita. "Ver más" en negro. Texto de cierre de Quiénes somos actualizado.

### v1.2.58 (26/10/2026): noticias en 3 bloques, estados con TTM y ROIC, home más compacta
- **Noticias calientes del día, en 3 bloques de 5:** Locales (Ámbito), Estados Unidos (CNBC) y Resto del mundo (CNBC Mundo, Europa y Asia). Misma regla de orden de siempre (primero las que nombran empresas del screener, una por empresa, después portada y más recientes); una nota no aparece en dos bloques; los titulares en inglés se traducen. Si una fuente no responde, ese bloque lo dice y los otros siguen. Las fuentes se cambian en `config/ajustes.py` (`NOTICIAS_BLOQUES`; si no está, usa las de `ui/noticias.py`). **Los feeds de "Resto del mundo" no se pudieron probar en vivo** (el servidor de desarrollo no llega a CNBC).
- **Estados financieros:** el año más nuevo va a la izquierda y, si Yahoo trae los trimestres, la primera columna es "2026 (TTM)" (suma de los 4 últimos trimestres; en el balance, el último trimestre). Títulos: "Estado de Resultados", "Balance", "Estado de Flujo de Efectivo" y "Ratios Financieros" (con ROIC = resultado operativo × (1 − tasa de impuesto) ÷ capital invertido según Yahoo, y ROE). Se agregaron "Tasa de impuesto" y "Capital invertido".
- **Pestaña de la empresa:** títulos de cada recuadro más grandes y oscuros; "Precio en pesos" pasó a "CEDEAR:"; en Valuación, "Valoración por múltiplos" y "Precio estimado según múltiplos históricos" (se sacaron "Distancia entre ambos" y "Estimación según el modelo"); "Retorno en la recesión" pasó a "Precio de la acción en la recesión" (es el precio, no el dividendo); la tabla de Directivos va alineada a la izquierda.
- **Foto del CEO:** si Wikipedia fallaba una vez, la app guardaba "sin foto" un día entero; ahora un fallo no se guarda y se reintenta. Además prueba hasta tres búsquedas y acepta que la presentación nombre cualquiera de las dos primeras palabras de la empresa. Para ver por qué no sale una foto: `probar_foto_ceo.bat` (guarda `resultados_foto_ceo.txt`) o abrir la empresa con `?debug=1` al final de la dirección.
- **Inicio:** sin el "?" en Empresa; la leyenda "Presioná en la empresa para información detallada." queda fija (recuadro blanco, letra azul) en la misma fila que "Descargar la tabla en Excel"; los espacios entre bloques bajaron de 16 a 6 px, así las cajas y la tabla suben unos 100 px.

### v1.2.57 (26/10/2026): múltiplos por año, estados financieros, dividendo con valor al pasar el mouse
- **Valuación — múltiplos por año (estilo Morningstar):** tabla con cada múltiplo año por año (hasta ~5 años, es lo que da la fuente), más "Hoy" y "Mediana" con el dibujito. Los datos salen de `data/multiplos_anuales.json`, que se genera con `bajar_multiplos_anuales.bat` (más liviano que `generar_cache.bat`, no cambia ningún puntaje). Si el archivo no está, la tabla simplemente no aparece.
- **Estados financieros (pestaña nueva):** resultados, balance y flujo de caja, últimos 4 años fiscales, en forma resumida (no las ~80 filas), en la moneda en que la empresa informa; más ratios (márgenes, ROE, deuda/patrimonio, liquidez). Salen de Yahoo en la misma consulta que dividendos y directivos.
- **Dividendos:** el gráfico de dividendo anual muestra el valor al pasar el mouse por cada punto. Métricas de recesión 2007-09 (precio de la acción vs S&P 500 entre el 9/10/2007 y el 9/3/2009; dividendo 2009 vs 2007). Las ventas de esa época no están disponibles en la fuente.
- **Directivos y Accionariado:** una sola consulta a Yahoo por empresa (antes eran varias y se bloqueaba); si falla, no se guarda en memoria y se reintenta.
- **Detalles:** los explicativos ya no llevan línea de puntos y se iluminan al pasar el mouse; PEG en letra normal y sin "(informativo)"; en Competidores el nombre de la empresa queda a la izquierda.
- **Sigue sin probarse en vivo** (desde el servidor de desarrollo no se llega a Yahoo ni a Wikipedia): foto del CEO, directivos, accionariado, estados y recesión se probaron con datos simulados.
- **En espera:** análisis fundamental automático en cada earning (falta el prompt y definir la clave de API).

### v1.2.56 (26/10/2026): valuación con números grandes, métricas del dividendo y descripciones traducidas
- **Foto del CEO:** el chequeo era demasiado estricto (Yahoo escribe "Jen-Hsun Huang" y Wikipedia "Jensen Huang"; "Timothy" / "Tim"). Ahora coinciden el apellido y el comienzo del nombre de pila, y la página debe nombrar a la empresa y a un cargo. La foto va en una etiqueta `<img>` (más robusta que un fondo CSS). **Sigue sin probarse contra Wikipedia real.**
- **Descripciones en castellano:** las 165 descripciones de `data/fichas.json` están traducidas (traducción hecha por Claude, fiel al texto original; los nombres de segmentos y productos quedan como los usa la empresa). El traductor automático de la PC de Guille no logró traducir (ver `traducir_fichas.bat`, que ahora muestra el error real).
- **Valuación:** mosaico con números grandes (precio de hoy, Fair Value, distancia y categoría con su "?") y dos barras a la misma escala (precio y Fair Value) con la distancia entre ambas.
- **Dividendos:** payout de ganancias, payout de flujo de caja libre, deuda neta / EBITDA, racha de pagos y aumentos seguidos como números grandes; frecuencia y meses de pago; gráfico del dividendo anual por acción; "Crecimiento del dividendo" a 1, 3, 5 y 10 años. Todo sale de Yahoo (`yahoo_extra.metricas_dividendo`) y se omite si Yahoo no trae el dato.

### v1.2.55 (25/10/2026): foto del CEO, descripción plegable, traducción y Aviso legal
- **Descripción de la empresa** en dos renglones con difuminado y "Ver más ▾" / "Ver menos ▴" (`<details>`, sin JavaScript).
- **Foto del CEO** desde Wikipedia (`data/foto_ceo.py`): solo se usa si la página coincide con el nombre, nombra a la empresa y a un cargo directivo; si no, quedan las iniciales. Probado con datos simulados, **no contra Wikipedia real**.
- **Traducción:** `bajar_fichas.py` ahora traduce también las empresas ya bajadas que no tenían `descripcion_es` (antes las salteaba), muestra el error real si falla y usa MyMemory como respaldo (`ui/traducir.traducir_texto_largo`). Nuevo `traducir_fichas.bat`.
- **`data/fichas.json`** del 25/10/2026 (166 empresas, con beta y crecimientos).
- **Aviso legal:** el título pasa a "Aviso legal:" y el texto ocupa el ancho completo.

### v1.2.54 (25/10/2026): retoques de la página de empresa
- **Aviso de carga** bien visible (cartel azul con ruedita) mientras se prepara la información de la empresa; se borra solo al terminar.
- **Solapas** más grandes, en gris con la activa en oscuro y negrita (Streamlit las dibuja como `div role=tab`; los selectores anteriores no las alcanzaban).
- **Tipografía más grande** (contenido de las solapas, pie, aviso, leyendas). No cambia la tabla principal ni el nombre y el precio de la empresa.
- **Título TodoCedears** como texto en la fuente condensada (`TITULO_EN_FUENTE_CONDENSADA` en `config/ajustes.py`; `False` vuelve a la imagen).
- **Resumen:** capitalización, Dividend Yield, rango de 52 semanas (en texto, "US$ mín – US$ máx"), **Beta** y **Fecha de resultados (Earnings Date)** como filas del mismo estilo que EV, acciones, etc. (`yahoo_extra.bajar_agenda`; Yahoo en vivo, la beta también se guarda en `fichas.json`).
- **Dividendos:** "Últimos pagos" vuelve a ser la lista de antes, dentro del mosaico "Próximo pago" (con la ayuda punteada).
- **Directivos / Competidores:** la primera columna (nombre) alineada a la derecha.

### v1.2.53 (25/10/2026): refinamientos de la página de empresa
- **Carga:** mientras se traen los datos aparece "Aguarde mientras se cargan los datos...".
- **Resumen en tres mosaicos:** arriba, a todo el ancho, lo que hace la empresa (en castellano, texto justificado) con los links (Sitio web, SEC Filings, Relaciones con inversores, en ese orden; la última es una búsqueda en Google que usa el sitio de la empresa cuando se conoce); abajo a la izquierda los datos cualitativos y a la derecha los cuantitativos (capitalización, Dividend Yield sin mediana, rango de 52 semanas como en la tabla, EV, acciones, ingresos y crecimiento).
- **Traducción:** si `deep-translator` no está instalado, la descripción se traduce con MyMemory por oraciones (`ui/traducir.py`); si ninguno anda se ve el original. Lo seguro es correr `bajar_fichas.bat` (guarda `descripcion_es` en `data/fichas.json`).
- **Gráfico y rendimiento:** los rendimientos de todos los plazos van arriba del gráfico; se sacó la mención a Yahoo del pie del gráfico.
- **Valuación:** la categoría con su "?" y el Fair Value en una sola línea (sin el título "Valoración"); tabla de múltiplos centrada; las notas del dibujito y del "—" pasaron a ayudas (subrayado punteado) en los encabezados "Hoy vs. mediana" y "Fair Value".
- **Dividendos:** más compacto (Próximo pago | Trayectoria) y con años pagando, años de aumentos seguidos y crecimiento anual compuesto a 1, 3, 5 y 10 años según la historia disponible (`yahoo_extra.trayectoria_dividendos`; no se cuenta el primer año con pagos ni el año en curso, que pueden estar incompletos). La nota de fechas pasó a una ayuda en "Últimos pagos".
- **Competidores:** datos centrados, columna "Score de calidad" (hoy es el puntaje del screener) y el encabezado "Comparación contra empresas de la industria de los …, de mayor a menor capitalización."
- **Directivos y Accionariado** son ahora dos solapas. El CEO va en un mosaico a la izquierda con sus iniciales (Yahoo no da fotos y no se arriesga una foto equivocada); el resto del equipo, a la derecha.
- **Textos:** se sacaron las notas "Datos de Yahoo Finance" de las solapas (queda "Fuentes: Stock Analysis y Yahoo Finance." en el pie); descripción y aviso justificados.
- **Encabezado:** logo más grande (72 px), ticker más chico (15,5 px) y línea del precio en pesos del tamaño del ticker, sin negrita.

### v1.2.52 (25/10/2026): ficha de empresa rediseñada, Quiénes somos, aviso legal y pie
- **Quiénes somos:** texto nuevo (primera frase en negrita), foto nueva de Guillermo, el toro a la derecha del título, sin el nombre de la marca debajo del título; "← Volver al Inicio". Se sacó el párrafo de "Asesoría Financiera Integral" (no estaba en el texto nuevo; se puede volver a poner en `ui/quienes.py`).
- **Menú:** "Abrí una cuenta con nosotros"; los logos de Balanz e Inviu tienen el mismo ancho; WhatsApp enlaza a la comunidad (`ENLACES_MARCA["whatsapp"]`).
- **Resumen de la empresa (mosaico):** la descripción ocupa todo el ancho; abajo, a la izquierda los datos (nombre, CEO, sector, industria, foso, mercado, sede, empleados) y a la derecha capitalización, Dividend Yield (valor, mediana histórica y dibujito, igual que los múltiplos), rango de 52 semanas y cambio del precio (día, semana, mes y año); al final, gráfico básico de 10 años. Cada rótulo explica su tema al pasar el mouse.
- **Links:** "Relaciones con inversores" (búsqueda en Google: no se inventan direcciones) y "SEC Filings" (EDGAR por ticker; 10-K, o 20-F si es ADR).
- **Datos en vivo de Yahoo (nuevo, `data/historial_precios.py` y `fichas.ficha_en_vivo`):** el historial de precios (cierres diarios, 10 años, no es tiempo real) se pide al abrir la empresa; si la empresa no está en `data/fichas.json` (o sin descripción) se pide la ficha a Yahoo en el momento (se traduce con `deep-translator` si está). Si Yahoo no responde, la pantalla dice "no disponible": nunca se inventa un dato. **No se pudo probar contra Yahoo real desde el entorno de desarrollo** (probado con datos simulados).
- **Rango de 52 semanas:** barrita gris con el precio de hoy arriba y mínimo / medio / máximo abajo, más chica, en la tabla y en la ficha (`barra_52s_html`).
- **Múltiplos de la Empresa** (antes "Estadísticas de la empresa"): solo múltiplos. Perfil (EV, acciones, ingresos) y Crecimiento pasaron a un mosaico plegado "Tamaño y crecimiento"; la capitalización pasó al Resumen.
- **Encabezado de la empresa:** solo mercado y ticker, más grande. El "Dato al …" salió de debajo del precio y está en el pie.
- **Pie:** "Datos al … · Powered by Claude AI · vX" y "Developed by Finanzas para Médicos Argentina". **Aviso legal** nuevo (educativo, no es recomendación, datos de terceros, hacer el propio análisis, sin responsabilidad de los autores).
- **Tabla:** filas alternadas (sin tono propio en Valoración), flechitas de orden chicas en todos los títulos (la activa apunta según el orden), ayuda de Empresa solo con "Tocá el nombre…".
- **Descripción de Valoración** reescrita (dice que es un modelo basado en múltiplos, sin detalles del método).
- **Prueba estética:** fuente condensada Roboto Condensed (Apache 2.0, `assets/fuentes/`) para títulos, tickers y números (`FUENTE_NUMEROS` en `config/ajustes.py`; vacío = todo en Inter); puntaje en píldora gris suave; en Valoración el estado va en negrita y de color y el calificador (Significativamente / Moderadamente) más chico y gris debajo (solo escritorio).
- **Solapas en la página de la empresa (pedido del 25/10):** Resumen (descripción en castellano, EV, acciones, ingresos, crecimiento, 52 semanas, capitalización), Análisis fundamental (por ahora el puntaje del modelo; el Score de calidad y el resumen fundamental vienen después), Gráfico y rendimiento (selector 1D, 5D, 1M, 3M, YTD, 1A, 5A y MAX; gráfico interactivo de Altair con zoom y valor al pasar el mouse; retornos de todos los marcos), Valuación (categoría, múltiplos con Fair Value y distancia, línea de métodos), Dividendos (Dividend Yield contra la mediana, ex-fecha, fecha de pago, monto por acción y últimos pagos), Competidores (empresas del screener en la misma industria o sector, con sus métricas), Directivos y accionistas (Yahoo) y Noticias (titulares de Yahoo y links a CNBC y Yahoo Finance). Todo lo de Yahoo se pide en el momento (`data/yahoo_extra.py`, `data/historial_precios.py`) y, si no responde, dice "no disponible". **No probado contra Yahoo real.**
- **Fuente Roboto Condensed en TODA la app**, menos el título TodoCedears (`FUENTE_NUMEROS` en `config/ajustes.py`). La Valoración de la tabla lleva las dos líneas (calificador y estado) en color y negrita.
- **Lista maestra del 1/12:** `PENDIENTES_01-12.md`.
- **Sacado por ahora:** el aviso "Posible trampa de valor". Texto guardado para cuando exista el Score de calidad final (score de calidad bajo + infravalorada): *"Una empresa con score alto no garantiza que esté infravalorada. El precio bajo puede reflejar deterioro real del negocio no capturado por los múltiplos históricos. Investigá los fundamentales antes de tomar una decisión."*

### v1.2.51 (25/10/2026): sin técnico, foso, buscador y navegación
- **Puntaje = 100 % fundamental (opción C):** el rango de 52 semanas ya no entra al puntaje (`TECHNICAL_WEIGHT = 0` en `config/sectors.py`; antes 0,15 y premiaba estar cerca del mínimo). 39 de 166 empresas cambian de categoría, ninguna más de un escalón. El dato sigue en el caché y se ve como **barrita** (mínimo, máximo y marca del precio) en la tabla (variable "Posición en el rango de 52 semanas") y en la página de cada empresa. `rescorar_cache.py` vuelve a puntuar el caché sin bajar nada.
- **Los tres escenarios** (hoy con técnico / técnico invertido / sin técnico) quedaron guardados con los datos del 22/10 en `data/escenarios_tecnico_22-10-2026.csv` para medir el **1/12** cuál rindió mejor contra los retornos reales. No se muestran en la app. Con ~40 días no será concluyente; no ajustar nada mirando el resultado.
- **Foso competitivo** (Amplio / Estrecho / Ninguno) en el resumen de la empresa, sin rótulo extra. Sale del Modo lote del DCF: `foso_desde_lote.py Lote_DCF_*.xlsx` arma `data/foso.json` (hoy 53 de las 166 empresas); para cubrir el resto, correr el Modo lote con las que faltan y volver a correr el script.
- **Navegación:** tocar el título TodoCedears lleva al inicio; "Volver al inicio" en la página de una empresa (antes volvía con los filtros); tocar el toro abre "Quiénes somos".
- **Buscador:** sin el contador "0/40"; la lupa es un botón que envía la búsqueda (Enter también); la búsqueda mira TODAS las empresas aunque algún filtro (sector, categoría, métricas mínimas) las dejara afuera.

## v1.5.59 — Evaluá tu Portfolio por pasos
Misma pantalla, ordenada en 4 pasos numerados: 1 Completá tus datos · 2 Subí tus posiciones · 3 Chequeá tus posiciones (tabla «Esto es lo que leímos», ahora sin botón propio) · 4 Descargo de responsabilidad + botón «Análisis de Cartera de Inversión» (se habilita con todo completo y el descargo aceptado).

## v1.5.60 — Textos de Evaluá tu Portfolio
Subtítulos de los dos mosaicos y texto de presentación de la evaluación, con la redacción de Guille (10/11/2026).

## v1.5.61 — Lectura del Excel de IOL
Paso 2: la persona elige la moneda de los montos de su archivo (obligatorio; «Mixta» para revisarla fila por fila). Fondos «Money Market» = liquidez (se reconoce por la descripción). Si los «Porcentaje de tenencia» suman menos de 100, la diferencia se agrega como fila editable «Liquidez de la cuenta (estimada)».

## v1.5.64 — ETFs por región en Evaluá tu Portfolio
EEM, IEMG, VWO e ILF cuentan como emergentes; VEA, EFA, IEUR, EZU y BBAX como desarrollados (antes caían en «fuera de EE.UU., sin detalle»). La tabla del paso 3 muestra el país o la región de cada ETF (Mercados emergentes, Países desarrollados, Estados Unidos, Corea del Sur…); los temáticos y de materias primas quedan sin país.
