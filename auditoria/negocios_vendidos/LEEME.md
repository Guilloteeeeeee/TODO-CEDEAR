# Negocios vendidos o separados, REIT y Constellation (28/12/2026; Guille: «Ok, encárgate de todo esto», «reits, ok»). APLICADO en la v1.5.145 (28/12/2026, a la tarde: «cómo lo soluciono OK», «REIT OK», «OK, hacelo entonces»)
Los programas apuntan a las carpetas del contenedor de esa charla (/home/claude/vendidos28, main_scr): hay que cambiarlas. La SEC no contesta www.sec.gov/Archives sin un mail de contacto; data.sec.gov sí.

## 1) P/E de los años en que el negocio vendido todavía estaba adentro
**Problema:** valor en bolsa CON el negocio ÷ ganancia vuelta a presentar SIN él: el P/E habitual queda alto y la empresa parece barata.
**Respuesta conocida (2_casos.py, 3_medir.py; 48 ejercicios de 22 empresas de EE.UU. que ya se separaron, valor separado de 5 % o más):** contra lo que el mercado pagó por lo que quedó, llevado al cierre con el S&P 500, último ejercicio antes de separarse:
| Manera | Se pasa (mediana) | Error típico |
|---|---|---|
| como está hoy | +33 % | 33 % |
| restar los dólares del primer día | +2 % | 17 % |
| **restar la proporción** (vendido ÷ total) | +3 % | **13 %** |
| usar la ganancia total del año | −6 % | 36 % |
Placebo (proporción de otra empresa): error medio 0,33, entre 0,22 y 0,47; con la propia, 0,18.
**Revisor (ceguera parcial: vio los mensajes de Guille, no los números):** la misma recomendación. Seguridad alta en que como está hoy está mal cuando el negocio era grande; media-alta en que la proporción gana a los dólares; **no demostrado** que sea mejor que descartar esos años. Precisión, ±15 % por ejercicio. Pidió: proporción solo de lo repartido; multiplicar descuentos si hubo dos; no usar años con ganancia ≤ 0; y tratar aparte las ventas cobradas en plata.
**Venta en plata (aritmética, sin casos para probar):** repartida → proporción con el precio neto de impuestos; a pagar deuda → valor entero ÷ (ganancia que quedó + interés neto que se ahorra).
**Valores oficiales:** Corebridge 77,7 % × 647,6 M × 20,06 (2022) y 52,2 % × 622,5 M × 21,66 (2023), 10-K; Solventum 172.709.505 × 69,10 (S-4 y cierre del 1/4/2024), deuda 8.303 y caja 996; Kenvue 1.914,9 M, 9,5 % = 4.300 M al 23/8/2023 (informe anual de J&J); JCI 8.100 en total, 6.700 suyos, 5.000 netos (23/7/2024); OxyChem 9.700, unos 8.000 netos (2/1/2026); Aegon 4.900 M€ (27/10/2022).
**El mismo problema está en el EV/EBITDA** (JCI, MMM, J&J): se resta lo vendido con su deuda neta y, si estaba sumada, su depreciación. El P/FCF no: el flujo de esos años es el total.
| | Hoy | Con la corrección | Categoría |
|---|---|---|---|
| JCI | 60,5 (FV 158) | 54,7 a 55,8 (149 a 151) | Moderadamente Infravalorada → Razonable |
| OXY | 58,7 (61) | 53,4 a 56,6 (55 a 58) | Moderadamente Infravalorada → Razonable |
| AIG | 74,7 (102) | 66,6 (91) | Significativamente → Moderadamente Infravalorada |
| MMM | 30,5 (141) | 26,2 (132) | Moderadamente → Significativamente Sobrevalorada |
| AEG | 46,9 (8,35) | 36,3 a 37,8 (7,4 a 7,5) | Razonable → Moderadamente Sobrevalorada |
J&J ya no cambia por esto (23,6 → 23,4). Con el valor de lo vendido 25 % más chico o más grande, las cinco quedan en la misma categoría. Las otras 20 de las 26: estimado, no cambian de categoría.
**La contradicción del 23/12:** en 3M se puso bien el valor en bolsa entero de 2022, pero la ganancia ya venía sin Solventum. En HON y DD se usan valor y ganancia sin lo separado. Regla única propuesta: valor y ganancia de la misma empresa.
**Propuesta:** registro con el valor de lo vendido y su documento, aviso en el mail cuando aparezca un caso nuevo, y prueba.

## 2) REIT (O, PLD, WELL): el P/FFO de Stock Analysis está mal hecho (5_reit.py)
Comprobado al centavo: el de «hoy» usa el precio del cierre del trimestre (30/9) y los de los años viejos, precios descontados por dividendos. El rendimiento por dividendo está bien en todas.
| | Hoy | A) precio corregido, mismo FFO | B) además, el FFO que publica la empresa |
|---|---|---|---|
| O | 51,0 (60,6) | 52,1 (61,2) | 52,2 (61,3) |
| PLD | 47,0 (129) | 51,2 (135) | 53,7 (138) |
| WELL | 9,2 (114) | 8,9 (111) | 15,7 (153) |
Ninguna cambia de categoría. FFO de la empresa: O (normalizado) 3,39 / 4,06 / 4,09 / 4,12 / 4,27 y 4,33; PLD (core) 4,15 / 5,16 / 5,61 / 5,56 / 5,81 y 6,17; WELL (normalizado) 3,21 / 3,35 / 3,64 / 4,32 / 5,29 y 6,19 (2021 a 2025 y 12 meses). Propuesta: B.

## 3) Constellation (CEG): caso como E.ON
La ganancia «sin extraordinarios» de Stock Analysis saca lo que ganan sus fondos para desmantelar centrales y deja el gasto que lo compensa: P/E de 102 en 2023 y 2025. La empresa publica 6,28 (2023), 8,67 (2024), 9,39 (2025) y 12,64 en 12 meses (2,30 + 10,34). P/E 18,6 / 25,8 / 37,6, mediana 25,8 contra 22,2 de hoy: puntaje 73,2 → 56,4, Fair Value 451 → 299, Significativamente Infravalorada → Razonable. Comunicados del 18/2/2025, 24/2/2026 y 9/11/2026.

## 4) J&J 2023, error de Stock Analysis: corregido (`limpieza.CORREGIDO`)
Juicio del talco cargado como ganancia de 11.500; fue una pérdida de 7.152. P/E 2023 74,5 → 18,0; puntaje 30,8 → 23,6; Fair Value 204 → 181. Pruebas en verde y control en PASA. **Sin publicar todavía** (mirar TRASPASO_27-12.md). Es el único con ese error entre las 348.

## 5) Qué dice la bibliografía (28/12/2026, a pedido de Guille: «apoyémonos en la información disponible»)
Leído en la página o documento, salvo donde dice «extracto» (solo lo que mostró el buscador).
- **Por qué pasa:** la norma obliga a volver a presentar los años anteriores sin el negocio vendido: ASC 205-20-45-3 (guía de Deloitte, https://dart.deloitte.com/USDART/home/codification/presentation/asc205-20/roadmap-disposals-long-lived-assets-discontinued-operations/chapter-7-presentation-disclosure-requirements-for/7-3-income-statement-presentation-discontinued; extracto). El valor en bolsa de esos años no se vuelve a presentar.
- **El múltiplo tiene que comparar lo mismo arriba y abajo:** Damodaran, «A tangled web of values» (https://aswathdamodaran.substack.com/p/a-tangled-web-of-values-enterprise-13-06-29; extracto).
- **Un negocio discontinuado se cuenta aparte, por lo que vale:** Koller, Goedhart y Wessels, «Valuation» (McKinsey), capítulo del valor de la empresa al valor por acción (https://www.academia.edu/42955951/VALUATION_Koller; extracto).
- **Cómo se comparan precios de antes y después de un reparto:** CRSP, «Factor to Adjust Price» = valor de lo repartido ÷ precio que quedó, el primer día (https://leiq.bus.umich.edu/docs/crsp_factor_adjustment.pdf; extracto). Precio ÷ (1 + ese factor) es lo mismo que precio × (1 − proporción): la solución elegida.
- **Lo que no se encontró:** una regla escrita para las ventas cobradas en plata. El artículo de McKinsey sobre múltiplos (https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/the-times-for-multiples-five-situations-when-multiples-need-more-than-a-second-look) trata las compras, no las ventas. Se usa el mismo principio, con lo cobrado neto de impuestos.
- **REIT:** Nareit creó el FFO en 1991 para corregir la depreciación contable de los edificios y para armar un múltiplo parecido al P/E (White Papers de 2002 y 2018, https://www.reit.com/sites/default/files/2002_FFO_White_Paper.pdf; extracto).

## 6) Cómo quedó aplicado (los números de arriba eran de la mañana)
Una sola regla para las ventas en plata (proporción neta de impuestos) y para los repartos. JCI 55,5 (FV 150), OXY 54,7 (56), AIG 66,6 (91), MMM 26,0 (131), AEG 36,3 (7,41), JNJ 23,4 (180); O 52,2 (61), PLD 53,1 (137), WELL 15,7 (153); CEG 53,3 (290: el P/E pesa la mitad porque tiene 3 años). Las otras 45 que van con la ganancia del negocio que sigue figuran en «mirados»: en unas lo vendido ya no estaba en la bolsa de esos años y en otras no alcanza para cambiarlas de categoría (estimado con lo que ganaba lo vendido; las más afectadas, Kimberly-Clark y Danaher, 2 a 4 puntos). Falta cargarlas con documento.
