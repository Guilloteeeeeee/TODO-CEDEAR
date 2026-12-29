# Qué dicen los libros de las reglas que la app ya usa (28/12/2026)
Pedido de Guille: «Tenés razón con la biblioteca. ESTO DEBERIA SER CON TODO!». Primera pasada. Nada de esto cambia la app: lo que no coincide lo decide él.
Casi todo se leyó en resúmenes o extractos; dice «página» donde se leyó la página entera (con un resumen automático).

| Regla de la app | Qué dicen | Veredicto |
|---|---|---|
| Comparar cada múltiplo con la mediana propia | CFA Institute, programa 2025 y 2026, nivel II, «Market-Based Valuation» (página): el valor de referencia puede ser la mediana o el promedio histórico de la misma empresa | Respaldada como método. La prueba propia del 23/12 dice que no anticipa la suba |
| Juntar varios múltiplos | Yoo, Review of Accounting and Finance, 2006: combinar múltiplos históricos acerca más al precio que usar uno solo; sumados al de la ganancia esperada, no agregan nada | Respaldada. Los pesos de cada grupo son propios: él los saca con una regresión |
| Sin P/E cuando pierde plata | CFA Institute (misma página): con ganancia negativa el P/E no sirve para ordenar | Respaldada |
| Valorar por ventas a las que pierden | CFA Institute (misma página): el precio sobre ventas no refleja bien a las que pierden ni las diferencias de costos | Respaldada a medias: por eso el tope de la app (solo categorías moderadas) |
| **Cíclicas: P/E de hoy contra su mediana** | **CFA Institute (misma página): hay que normalizar la ganancia a la mitad del ciclo (promedio del ciclo entero, o ROE promedio × valor libro). McKinsey, «How to value cyclical companies» (página): ganancia normalizada, ni la del pico ni la del piso, y dos escenarios. Molodovsky, Financial Analysts Journal, 1995 (reedición)** | **No coincide: la app no normaliza. Probado el 28/12: normalizar tampoco acierta más (ver `auditoria/prueba_historica/LEEME.md`)** |
| Score de dividendos: caja, deuda, intereses, tamaño | Benito y Young, Banco de Inglaterra, 2001: poca caja, mucha deuda, muchos intereses y tamaño chico van con más recortes | Respaldadas las variables. Los cortes y los puntos, sin buscar todavía |
| Carteras modelo: 75 % EE.UU. / 20 / 5 | Vanguard, 2026: EE.UU. pesa 62 % del MSCI ACWI; el asesor mediano de EE.UU. tenía 76,9 % | Es una postura, no la neutral. Para un argentino EE.UU. no es la bolsa de su casa |

## Cíclicas, con los datos de la app (semiconductores, materiales y energía)
75 se valoran por múltiplos; 24 figuran baratas y 15 de esas 24 tienen un resultado operativo de 12 meses del doble o más que su promedio de los últimos cuatro años: BAK, SKHY, PAAS, CDE, HL, NVDA, KGC, NEM, AEM, GFI, B, UGP, VIST, PSX y FSLR (ocho de las 15 son mineras de oro o plata). Es el caso que describen los libros: en el pico el P/E parece bajo. No todas están en un pico: NVIDIA puede ser un nivel nuevo (el segundo escenario de McKinsey). La leyenda de la 1.5.144 avisa cuando la ganancia es muy baja; nada avisa cuando es muy alta. Es una cuenta, no una prueba: falta medir si normalizar acierta más.

## Para el Score de Calidad (antes de diseñarlo)
Asness, Frazzini y Pedersen, «Quality Minus Junk», Review of Accounting Studies, 2019 (rentabilidad, crecimiento y seguridad); Novy-Marx, «The Quality Dimension of Value Investing» (ganancia bruta ÷ activos) y con Medhat, 2025 (la rentabilidad explica casi todo); Piotroski, 2000 (F-score); Hou y otros, NBER w26060 (los rehacen).

## Sin buscar todavía
Ventana de 5 años (Anderson y Brooks, Universidad de Reading, promedian 8 años de ganancia: la página no abrió), umbral de 25 % de lo extraordinario, tope de 2.000 veces, forma de la curva y cortes de las categorías, cortes del score de dividendos, 20/30/50 por supersector, cantidad de posiciones, edad y perfil de las carteras modelo.

## Enlaces
https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2025/market-based-valuation-price-enterprise-value-multiples · https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/how-to-value-cyclical-companies · https://rpc.cfainstitute.org/research/financial-analysts-journal/1995/a-theory-of-priceearnings-ratios · https://ideas.repec.org/a/eme/rafpps/14757700610668958.html · https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2001/hard-times-or-great-expectations-dividend-omissions-and-dividend-cuts-by-uk-firms.pdf · https://www.vanguardinvestor.co.uk/articles/latest-thoughts/investing-success/am-i-too-exposed-to-the-us-and-does-it-matter · https://advisors.vanguard.com/insights/article/find-out-how-your-portfolios-stack-up · https://link.springer.com/10.1007/s11142-018-9470-2 · https://www.ivey.uwo.ca/media/3775548/novy-marx.pdf · https://afajof.org/management/viewp.php?n=155428 · https://www.nber.org/system/files/working_papers/w26060/w26060.pdf


# Segunda pasada (28/12/2026, a la noche)
Guille: «¿no es posible saber según lo publicado en la web?». Las páginas y los PDF se leyeron con un resumen automático; los DOI se comprobaron en Crossref.

## Los analistas en las recesiones
- FactSet, S&P 500: al empezar el año sobrestimaron la ganancia 36 % en 2001, 43 % en 2008, 29 % en 2009 y 27 % en 2020; en 25 años (2001-2025), 5,9 % de promedio. https://insight.factset.com/are-industry-analysts-overestimating-sp-500-eps-for-2027?hs_amp=true
- **Contra el método histórico (repetir la última ganancia), cuenta propia:** para 2008 esperaban +15 % (CNN, 2/1/2008, https://money.cnn.com/2008/01/02/markets/2008_predictions/index.htm) → repetir la de 2007 erraba 24 % y no 43 %; para 2020 esperaban +9,8 % (FactSet, 6/12/2019, https://go.factset.com/hubfs/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_120619.pdf) → 16 % y no 27 %. Es aproximado (fuentes distintas) y del índice entero, no empresa por empresa.
- [Loh y Stulz 2018](https://doi.org/10.1111/jofi.12611), 1983-2014: el error de los pronósticos sube de 14,8 % a unos 17,6 % en recesión (un trimestre adelante). Medido contra lo movidos que son esos meses, no empeoran.
- Falta: qué esperaban de cada empresa en 2007 y 2019. Stock Analysis arranca en diciembre de 2021. Camino sin probar: páginas viejas de Yahoo en web.archive.org (no está habilitado).

## ¿Comprar baratas según lo que esperan rinde más?
- [Gray y Vogel 2012](https://doi.org/10.3905/jpm.2012.39.1.112), EE.UU., 1982-2010: el quinto más barato por ganancia ESPERADA rindió 8,6 % por año; el mercado, 11,7 %; el más barato por EV/EBITDA publicado, 16,4 %. Promediar de 2 a 8 años tampoco mejora (P/E: 16,0 % con 1 año, 15,7 % con 5).
- Athanassakos (Ivey, nota de opinión sin años): las de P/E pasado bajo le ganaron a las altas por 9 puntos en la bolsa de Nueva York, 11,4 en Nasdaq y 6,2 en AMEX; con P/E esperado, 11,6, 2,4 y nada. https://www.ivey.uwo.ca/media/igfp4kcb/globe-pes-athanassakos.pdf
- Los dos comparan empresas entre sí, no cada una con su historia: no contestan justo lo de la app, pero avisan.
- A favor: [Liu, Nissim y Thomas 2002](https://doi.org/10.1111/1475-679X.00042) (la ganancia esperada acerca más al precio). En contra: [Bordalo y otros 2019](https://doi.org/10.1111/jofi.12833) (exageran en las que vienen creciendo rápido).

## Reglas que faltaban
| Regla de la app | Qué dicen | Veredicto |
|---|---|---|
| Mediana de 5 años | Graham y Dodd proponían 5, 7 o 10 años (Morningstar, https://www.morningstar.com/markets/improving-cape-10); Gray y Vogel no encuentran diferencia entre 1 y 8 | Respaldada |
| Carteras: 20 % cíclico, 30 % sensible, 50 % defensivo | MSCI ACWI, Morningstar, 25/5/2026: 30,0 / 54,6 / 15,4 | Postura propia, muy defensiva: más del triple que el mundo |
| Renta variable por edad (moderado: 65, 55, 50 y 30 %; 70 o más: 0) | Vanguard: 90 % hasta los 40, 50 % a los 65 y 30 % desde los 72 | Más prudente en todas las edades desde los 30 |
| Aviso con más de 40 posiciones | [Statman 1987](https://doi.org/10.2307/2330969): al menos 30 o 40 acciones; [Campbell y otros 2001](https://doi.org/10.1111/0022-1082.00318): hacen falta más que antes, cerca de 50 | Choca en parte: 40 es el piso de los libros, no el techo. Con ETFs adentro es distinto |
| Payout alto resta | CFA: de 40 a 60 % es lo habitual en grandes; más de 100 % no se sostiene (apuntes, https://analystnotes.com/cfa-study-notes-analysis-of-dividend-safety.html) | Respaldada la dirección; los cortes por sector son de SSD y de Guille |

**Sin buscar todavía:** (ver la tercera pasada, abajo).

# Tercera pasada (28/12/2026, cerca de las 19)
Guille: «seguí investigando todo lo que puedas». Buscadores: OpenAlex, Wiley y web. web.archive.org no se puede leer (bloqueado para el lector); pages.stern.nyu.edu no está habilitado en el entorno.

## ¿Cómo se anticipa la ganancia?
- [Azevedo, Bielstein y Gerhart 2020](https://doi.org/10.1007/s11156-020-00902-z) (leído entero por resumen automático; EE.UU., 1982-2014): combinar analistas + ganancia bruta + lo que hizo la acción baja el error medio de 0,057 a 0,046 a un año y de 0,076 a 0,070 a tres. En el error del medio los analistas solos ganan a un año (0,011 contra 0,015) y empatan a tres. Peso de los analistas: 0,96 a un año, 0,77 a tres.
- [Bradshaw y otros 2012](https://doi.org/10.1007/s11142-012-9185-8) (versión de 2010; 1983-2008): los analistas le ganan a repetir la ganancia, pero la ventaja se achica con el plazo y desaparece cerca de los dos años; peor en chicas y cuando esperan cambios grandes. A dos y tres años, lo más exacto fue estirar su pronóstico a un año.
- [Fama y French 2000](https://doi.org/10.1086/209638) (resumen): la rentabilidad vuelve al promedio cerca de 40 % por año. Probado con nuestros datos: solo, casi no ayuda a un año (+0,2) y algo a tres (+1,8 ± 1,3).
- En caídas, lo que pronostica la propia empresa mejora frente a los analistas ([2021](https://doi.org/10.1111/1475-679X.12367), resumen y conclusión). Sin probar: no tenemos esas guías guardadas.
- Cíclicas: Bagna y Cotta Ramusino 2017 (doi 10.5539/ibr.v10n12p246) trata justo el tema; el PDF no se pudo leer.

## Lo que esperaban por sector antes de cada golpe
- 2008: ningún sector con caída (consumo discrecional +17,1; financieras +25,6; materiales +3,2; energía +14; tecnología +18,6), The Leuthold Group en https://wealthmanagement.com/node/7440. No hay balances de la SEC en formato de datos antes de 2009: esa recesión no se puede probar empresa por empresa con la SEC.
- 2015: https://investing.com/analysis/s-p-500-2015-growth-estimates-by-sector-238980 (energía +6,9 el 1/10/2014 y −23,3 el 1/1/2015). 2020: https://go.factset.com/hubfs/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_122019.pdf (energía +21,4; industriales +14,8; materiales +13,4). También hay 130 industrias con su P/E del 2/1/2020: https://archive.yardeni.com/pub/mb_2020109_table1.pdf

## Las reglas que faltaban
| Regla de la app | Qué dicen | Veredicto |
|---|---|---|
| Cortes 58/42 y 70/30 (en precio: 7 % por debajo, 9 % por encima; 17 % y 27 %), iguales para todas | Morningstar pide más margen cuanto menos previsible es la empresa: 5 estrellas con 20 % de descuento en las más previsibles, 40 % en las de incertidumbre alta y 50 % en las de muy alta (https://advisor.morningstar.com/Enterprise/VTC/UpdatedEquityResearchDefinitions.pdf, https://morningstar.co.uk/uk/news/227180/what-is-the-morningstar-uncertainty-rating.aspx) | **Choca**: los nuestros se parecen a los que usa para las MÁS previsibles y se los aplicamos también a una minera |
| 25 % para tratar algo como extraordinario | No hay una norma que diga 25. La SEC (SAB 99, https://sec.gov/interps/account/sab99.htm) cuenta que se usa 5 % como regla práctica para decir si un error es importante, y que no alcanza con un número. [Rouen, So y Wang 2021](https://corpgov.law.harvard.edu/2021/11/24/core-earnings-new-data-and-evidence) sacan todo lo no habitual, sin umbral | Sin respaldo en el número; la dirección (limpiar) sí. Es prudente: solo toca lo grande |
| Tope de 2.000 veces | Damodaran (https://pages.stern.nyu.edu/~adamodar/pdfiles/eqnotes/relintro.pdf): sacar los valores extremos sesga, y recomienda la mediana | Respaldado: con mediana el tope casi no pesa |
| Curva del puntaje | No se encontró una curva publicada para pasar del múltiplo al puntaje (buscado en la web, 28/12) | Propia. Lo que importa son los cortes |

## Ganancia que cambia mucho (28/12/2026, para el aviso)
- [Dichev y Tang 2009](https://doi.org/10.1016/j.jacceco.2008.09.005) (resumen, y su medida según la discusión de Frankel y Litov): cuanto más varió la ganancia en 5 años (desvío de la ganancia ÷ activos), menos se puede anticipar, y los analistas no lo tienen del todo en cuenta.
- [Frankel y Litov 2009](https://doi.org/10.1016/j.jacceco.2008.11.008) (resumen): lo confirman, y no sirve para anticipar el rendimiento de la acción.
- [Donelson y Resutek 2014](https://doi.org/10.1007/s11142-014-9308-5) (resumen): lo que engaña a los analistas es la incertidumbre de lo que viene, no la variación pasada en sí. Matiza a los otros dos.

## Proyectar la ganancia 5 años (28/12/2026, idea de Guille)
- [Chan, Karceski y Lakonishok 2003](https://www.lsvasset.com/pdf/research-papers/Level+Persistence_of_Growth_Rates_FINAL.pdf) (leído hasta la tabla de persistencia): 1951-1998, crecer 5 años seguidos más que la mitad de las empresas pasó en 3,0 % de los casos contra 3,1 % por azar. Al quinto con mejor pronóstico a largo plazo le daban 22,4 % por año y creció 9,5 %.
- [Szakmary, Conover y Lancaster 2008](https://core.ac.uk/download/232758619.pdf) (original): los precios objetivo a 3-5 años de Value Line prometían 20,3 % por año y dieron 10,2 %, sin poder para anticipar.
- [Review of Accounting Studies, s11142-023-09812-6](https://link.springer.com/10.1007/s11142-023-09812-6) (original, 1998-2020): el crecimiento implícito en lo que esperan los analistas a 1, 2 y 3 años explica 25 a 27 % del crecimiento a 5 años; el pronóstico «de largo plazo», mucho menos.
- Phil Town, *Rule #1* (https://events.ruleoneinvesting.com/margin-of-safety-calculator): el método del Excel de Guille, a 10 años, con el menor entre el crecimiento histórico y el de los analistas, tope 15 %, tasa de 15 % y mitad de precio como margen.
- [Damodaran, «Growth and Value» 2008](https://pages.stern.nyu.edu/~adamodar/pdfiles/papers/growthorigins.pdf) (resumen de CXO Advisory): el crecimiento pasado no se repite.
- La regla completa de Town, paso a paso: AAII, https://www.aaii.com/journal/article/rule-1-stock-screening, y sus fórmulas de Excel, https://www.ruleoneinvesting.com/ExcelFormulas.pdf (leídas).
