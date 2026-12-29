# Prueba histórica de la valuación y del dividendo

Internas: no van en pantalla. 140 empresas de EE.UU. que hoy están en la app, 2012-2025, con lo que se sabía en cada fecha (balances de la SEC en su primera
presentación, precios mensuales de Yahoo). Uso: `python valuacion_bajar.py CARPETA`, `valuacion_bt.py CARPETA`, y después los demás.

## Valuación contra la propia historia (23/12/2026)
`valuacion_an.py`, `valuacion_rev.py`: el puntaje contra la historia propia no anticipa el retorno a 1, 3 ni 5 años (correlación −0,01 / −0,08 / −0,07). El múltiplo
recupera cerca de la mitad de la distancia, pero en las baratas la ganancia cae y en las caras sube.

## ¿Sirve comprar por debajo del valor intrínseco? (pregunta de Guille, 25/12/2026)
`valor_intrinseco_1.py` arma los casos; `_2` compara con lo que la empresa ganó después; `_3` con lo que se podía calcular ese día; `_4` controla que no sea casualidad.
Rendimiento anual mediano a 5 años, por tercios de cada año (10 años de compra, 2012-2021):

| Grupo | Arriba | Abajo | Gana el de arriba |
|---|---|---|---|
| Ganancia que tuvo de verdad 5 años después ÷ precio pagado | 18,3 % | 5,2 % | 10 de 10 |
| Calidad (rentabilidad, caja, margen estable, deuda, crecimiento) | 15,1 % | 10,3 % | 10 de 10 |
| Barata contra su historia (el puntaje de la app) | 11,3 % | 13,4 % | 4 de 10 |
| Valor por descuento de flujos simple ÷ precio | 11,2 % | 10,7 % | 5 de 10 |
| Valor según empresas parecidas ÷ precio | 11,7 % | 13,0 % | 4 de 10 |

- Floja y barata contra su historia: 9,9 % por año y 23 % de los casos con pérdida. Muy buena y barata 13,4 %; muy buena y cara 16,1 %.
- Sin tecnología ni comunicación: calidad 13,5 % contra 8,5 %. Contra la mediana de su sector: 13,3 % contra 11,7 % (7 de 10 años).
- Límites: empresas que sobrevivieron; años en que ganaron las caras que crecían; ventanas de 5 años que se pisan; la calidad es una medida armada para esta prueba,
  sin ajustar, y no el Score de Calidad.
- Conclusión: el principio del valor intrínseco se cumple, pero «barata contra su historia» no lo estima. Lo que se puede saber al comprar y sirvió es la calidad.
  Es el fundamento del Score de Calidad (próximo paso) y de un valor intrínseco propio con lo que esperan ganar los analistas, para probar antes de mostrarlo.

## Segunda prueba: con empresas que NO están en la app (26/12/2026, preguntas de Guille: «¿cómo logramos "por debajo de lo que vale"?» y «probá la lista»)
**Por qué:** las 140 de arriba son empresas que hoy conocemos porque les fue bien. Eso infla la calidad y castiga lo barato. Se repitió con 317 empresas elegidas por su
tamaño a mediados de 2011 (las 700 más grandes de EE.UU. de ese momento, menos las de la app y las 242 que ya no cotizan con su símbolo).
Scripts `otras_1` a `otras_6` + `otras_medidas.py`: `python auditoria/prueba_historica/otras_1_universo.py CARPETA` y después los demás, en orden (unos 5 minutos).
Un segundo cálculo, hecho aparte con otro código desde los datos crudos, dio lo mismo (0,2 puntos de diferencia en la lista de las 317; hasta 1,5 en los grupos chicos).

100 dólares repartidos en partes iguales, compras de junio de 2012 a 2021, 5 años, con dividendos (B = las 317):

| Qué se compró | Por año | 100 dólares a los 5 años |
|---|---|---|
| El tercio que más ganó 5 años después para lo que costaba (imposible saberlo ese día) | 17,6 % | 225 |
| Muy buenas (tercio de arriba) y baratas contra su historia | 13,9 % | 191 |
| El S&P 500 | 13,5 % | 188 |
| Lista «Fundamentales Fuertes»: buenas (dos tercios) y baratas (puntaje de 58 o más) | 12,5 % | 180 |
| Todas | 11,6 % | 173 |
| Flojas y baratas (la trampa) | 10,5 % | 165 |
| Flojas y caras | 9,1 % | 154 |
| El tercio que menos ganó después | 4,0 % | 122 |

- **La lista** le sacó 1 punto por año a comprar todas (8 de 10 años; a 3 años, empate), pero sin sus 5 mejores compras queda igual que todas: puede ser casualidad. En las de la
  app dio 18,4 % contra 16,6 %, y ahí hay trampa. La calidad de los informes no se puede saber para 2012: se usó una con números (acierta a separar Excelente y Muy buena del resto
  en 74 % de los pares).
- **Por qué rinde poco:** a los 5 años, la mitad de las empresas de la lista ganaba menos que el día de la compra (54 % en A, 50 % en B); en el conjunto, 1 de cada 3. Barata contra su
  historia suele querer decir que el mercado ya espera que gane menos. Pedir además que el resultado venga creciendo no lo arregló.
- **Barata contra cara (la app):** +2,0 puntos por año en B, −1,2 en A (el segundo cálculo dio +1,1 y −1,7); juntas +0,8, que puede ser casualidad. Corrige lo de arriba: «las baratas rinden menos» valía solo para las de la app.
- **Calidad:** el tercio de arriba le gana al de abajo en los dos grupos (A 15,0 contra 11,8 %; B 10,2 contra 8,0 %, empresa típica). Es lo único que separó en los dos.
- **Cinco fórmulas de valor intrínseco con los balances de ese día** (sin crecer; con crecimiento; con crecimiento según la calidad; fórmula mágica; Novy-Marx): ninguna separó con claridad
  en los dos grupos. La mejor, la fórmula mágica (calidad + precio): +1 punto por año.
- **Cuánto hay que acertar:** con la ganancia de 5 años después y un error de ±50 %, el tercio barato rinde 14,5 % contra 6,1 % (B). El problema no es el error, es que el error se parezca al del
  mercado: la proyección hecha con el pasado no sabe más que el precio (acertó dentro de ±30 % en 1 de cada 3).
- **Si se valorara con la ganancia del año próximo** (simulado con la que tuvo de verdad + error; es una cota, no una prueba): 13,5 % contra 9,7 % en B y 18,4 % contra 15,2 % en A.
- **Lo que dicen los estudios:** 1963-2013, grandes de EE.UU., 1 dólar: mercado 111, baratas (precio contra patrimonio) 269, baratas y rentables 595 (Novy-Marx, «Quality Investing», tabla 9,
  https://mysimon.rochester.edu/novy-marx/research/QDoVI.pdf). Sobre usar la ganancia que esperan los analistas se contradicen: el P/E con esa ganancia fue la peor medida, 8,6 % por año contra
  11,7 % del mercado en 1982-2010 (Gray y Vogel, 2012, https://alphaarchitect.com/wp-content/uploads/2022/11/AAJPMFall12AnalyzingValuationMeasures.pdf); un valor intrínseco con esa ganancia y el
  patrimonio separó 27,8 puntos en 3 años (Haboub y otros, 1987-2015, https://arxiv.org/html/2506.00206v1). Los analistas exageran: 10 % a un año, 18 % a dos y 22 % a tres
  (McKinsey, https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/prophets-and-profits).
- **Límites:** faltan las 242 que desaparecieron (compradas o quebradas); las ventanas de 5 años se pisan (equivalen a 2 o 3 períodos independientes); fue una década buena para las caras de calidad.
- **Conclusión:** primero la calidad, después el precio. El valor intrínseco propio necesita la ganancia que viene, no la que pasó, y no se muestra hasta probarlo con los pronósticos que había en cada
  fecha (faltan esos datos: una idea sin comprobar son las páginas viejas de Yahoo guardadas en web.archive.org, bloqueado desde la nube al 26/12/2026).

## Las cíclicas: ¿conviene normalizar la ganancia, como piden los libros? (28/12/2026; Guille: «estudiemos este tema ahora»)
`ciclicas_1.py` y `ciclicas_2.py` (después de `otras_1` a `otras_3`). Compras del 30 de junio de 2012 a 2025 con lo que se sabía ese día; incluye la caída del petróleo de 2014-2016 y 2020. Materiales, energía y semiconductores: 672 compras de 70 empresas; 457 con los 3 ejercicios siguientes completos. «Acierta» = misma etiqueta (barata, razonable, cara) que con la ganancia promedio que tuvo de verdad en esos 3 ejercicios y su mismo P/E mediano.

| Cíclicas | Acierta | Al revés | Baratas − caras, por año a 3 años |
|---|---|---|---|
| La app de hoy | 42,0 | 28,7 | −7,1 ± 7,6 |
| Precio ÷ ventas (margen promedio) | 35,2 | 36,8 | −8,3 ± 7,5 |
| Precio ÷ patrimonio (ROE promedio) | 33,7 | 40,7 | −8,7 ± 7,1 |
| P/E con la ganancia normal | 42,0 | 34,1 | −6,6 ± 6,7 |
| Mitad y mitad | 38,1 | 32,2 | −10,0 ± 9,3 |
| Freno a las que ganan 2 veces su promedio | 39,8 | 25,8 | −9,1 ± 7,7 |

- ⚠️ **CORREGIDO el mismo día (sección siguiente):** esta prueba usaba el último ejercicio cerrado y no los últimos 12 meses, y era chica. Con 12 meses y todos los trimestres, las cíclicas aciertan 45 contra 39 del azar (P/E, 3 años): poco, pero parecido al resto.
- **El problema existe y es más grande de lo que se creía: en las cíclicas la etiqueta de la app no se distingue del azar.** 42,0 contra 40,3 sorteando entre empresas del mismo año (36,5 a 44,0). En el resto de las empresas sí: 45,7 contra 37,9 (36,6 a 39,3).
- **Después de figurar barata, la ganancia de los 3 ejercicios siguientes fue 30 % o más baja en 47 % de las cíclicas** (18 % en las caras). En el resto de las empresas, 36 % y 9 %.
- **La receta de los libros, hecha contra la historia propia, no lo arregla.** Con hasta 10 ejercicios da peor todavía (41,3 la app; 29,1 ventas; 26,0 patrimonio; 32,5 normal; 254 compras). Coincide con Gray y Vogel (2012): promediar de 2 a 8 años no mejora. Contradice al CFA y a McKinsey, que no la prueban con datos: hablan de cómo valorar, no de cuánto acierta. **Se frena: no se recomienda ningún cambio.**
- Respuesta conocida: con la ganancia verdadera del año siguiente, 64,6; sabiendo la de los 3 años, las baratas rinden 5,6 puntos más por año que la compra típica y las caras 7,8 menos. O sea: el aparato mide y el problema es no saber qué va a ganar.
- Posible explicación, sin probar: Damodaran advierte que el precio «normal» de una materia prima es una opinión y que lo más seguro es usar el de mercado. Si el oro no vuelve a su precio viejo, normalizar baja de más la ganancia.
- Revisadas a mano: FCX 2021, NEM 2020 y MU 2018 (bolsa, ganancia, ventas y promedio de los 3 años siguientes): cierran.
- Límites: solo empresas de EE.UU. que hoy existen (faltan las que quebraron, y eso favorece a las baratas); «barata − cara» casi nunca sale del margen; sin revisor propio todavía. **PRELIMINAR.**

## ¿Se puede anticipar la ganancia? Analistas, un modelo propio y los dos juntos (28/12/2026, a la noche; Guille: «creo que te falta agotar posibilidades»)
`panel_1.py` a `panel_7.py` (balances trimestrales de la SEC de 518 empresas de EE.UU., bajados aparte; 2011-2025). Cada fin de trimestre, lo publicado hasta ese día, 12 meses de verdad (no el último ejercicio). «Acierta» = misma etiqueta que con lo que vino en los 12 meses siguientes, con la cuenta y los pesos de la app (P/E, P/flujo libre y EV/EBITDA).
Modelo propio: aprende cada año solo con lo ocurrido hasta 16 meses antes; mira ganancia, márgenes, crecimiento, lo que hizo la acción y la materia prima. Yerra 1,22 contra 1,39 de repetir la ganancia (% del valor en bolsa).

| 2021-2025, 262 empresas, 3.235 casos | Acierta | Al revés | Dice barata: lo era / era cara |
|---|---|---|---|
| App de hoy | 50,4 | 15,7 | 61 / 23 |
| Analistas (la de Guille) | 57,3 (+6,9; 4,7 a 8,9; gana los 5 años) | 11,7 | 64 / 18 |
| Modelo propio, sin analistas | 55,8 (+5,4; 3,0 a 8,1; pierde en 2021) | 11,9 | 63 / 20 |
| Los dos, mitad y mitad | 57,4 (+7,0; 4,8 a 9,2; gana los 5 años) | 10,2 | 66 / 17 |
| Los dos, pidiendo 15 % de margen | 52 | 5,7 | 74 / 14 |
| App de hoy, pidiendo 15 % de margen | 48 | 10,3 | 66 / 21 |

- **Cíclicas** (682 casos, 59 empresas): app 55,9 / 16,3; analistas 62,9 / 10,4; los dos 62,5 / 8,5; los dos con 15 %: 57 / 4,3, y de las «baratas» lo eran 79 (hoy 61).
- **A tres años** (1.824): app 42,8 / 24,9; analistas 51,0 / 17,8; los dos 49,8 / 16,7.
- **Sin analistas, 2013-2025** (17.401 casos, 441 empresas): app 52,8 / 15,2; modelo 55,4 / 12,1 (+2,6 ± 1,6; gana 12 de 13 años). A tres años 45,2 contra 49,0. En cíclicas la mejora no sale del margen (+1,0 ± 2,8).
- **Después de «barata», la ganancia cayó más de 10 %** en 49 de 100 (app; después de «cara», 23), 38 (analistas; 34) y 37 (los dos; 37). El sesgo casi desaparece.
- **Justo antes de los dos golpes (`panel_5.py`), con lo que se había publicado ese día POR SECTOR** (Investing.com/Thomson Reuters para 2015, FactSet 20/12/2019 para 2020; ocho sectores sin número en 2019, con 9,6 % y probados con 3 y 13): empate con la app. 30/9/2014: 50 contra 51. 31/12/2014: 60 contra 62. 31/12/2019: 46 contra 45. **Pero llamaban baratas a más empresas: 135 contra 91 antes de la pandemia, y solo 36 de 100 lo eran** (35 en la app). Cíclicas: 42/44, 42/56 y 49/54 (41 a 50 empresas: muy pocas). Con el dato del sector se pierde más de la mitad de la mejora (52,9 contra 57,3 en 2021-2025), así que esto no es la prueba empresa por empresa.
- **Cuando la ganancia cayó más de 10 % y no lo esperaban** (676): app 45,4; analistas 38,2; los dos 40,4. Es el precio de usar pronósticos.
- **Ninguna sirve para elegir qué comprar:** baratas menos caras, 2013-2025, a un año −1,8 ± 5,8 (app) y −2,5 ± 5,8 (modelo). Sabiendo la ganancia futura, +11,7 ± 2,1.
- Probado y descartado: volver al margen habitual (+0,2 ± 1,3), seguir a la acción (+0,3 ± 1,3), regresión simple (+0,6 ± 1,3).
- **Controles:** pronóstico sorteado, 49,5 a 51,0 (la mejora desaparece); con la ganancia que vino de verdad, 79,8; a mano, Chevron, Nucor, J&J (revisor) y P&G. **Revisor independiente** (`revisor_panel_28-12/`; ceguera parcial: el CLAUDE.md le mostró cuál es la app y cuál la de Guille): mismo orden con código propio (50,5 / 57,1 / 56,9), margen por empresa y año, sin información del futuro. Sumar un pronóstico: seguridad alta en la dirección, media en el tamaño. Los dos juntos contra solo analistas: baja, empatan en acierto. El margen de 15 %: es otro corte, no otro método; la mitad de la mejora en errores graves viene de ahí.
- Encontró un error, ya corregido (los números de arriba son los corregidos): la deuda que faltaba en un trimestre se tomaba como cero (Deere, Chevron). El orden no cambió.
- **Límites:** solo empresas de EE.UU. que hoy existen; sin bancos, aseguradoras ni REIT; la muestra con analistas no tiene empresas con pérdida ni recesión; la ganancia está sin limpiar de extraordinarios (en la app sí); la «verdad» usa la misma mediana propia, así que mide si se anticipa la ganancia, no si la mediana es el valor correcto.
- **Lo que separa no es el sector, es lo previsible de la ganancia** (`panel_8.py`; cuánto se movió de un ejercicio a otro en 5 años contra el valor en bolsa, terciles de cada fecha). App de hoy, 2013-2025, 17.403 casos: en el tercio más previsible, al revés 9,6 % y de las «baratas» lo eran 73 de 100; en el menos previsible, 21,4 % y 53 (32 eran caras). Pedirles más margen solo a esas (7, 12 y 20 %) da casi lo mismo que pedir 13 % a todas (al revés 11,4 contra 11,7): lo útil es avisar cuánto confiar, no un corte distinto. Sin revisor propio: PRELIMINAR.
- **Nada de esto está en la app.** Decide Guille.

## El aviso de ganancia que cambia mucho (28/12/2026; Guille: «hacelo y pasame»)
`panel_9.py`. Se eligió la medida con 2013-2020 y se controló con 2021-2025. De seis medidas, la que mejor avisa es el cambio promedio de la ganancia entre ejercicios ÷ valor en bolsa: ordena bien 63 de cada 100 pares en 2013-2020 y 61 con analistas en 2021-2025 (50 = azar). La de Dichev y Tang (desvío ÷ activos), 54 y 51.

| Con 3 % o más, contra el resto | 2021-2025, analistas | 2013-2025, app de hoy |
|---|---|---|
| Decía barata y era cara | 26 contra 14 (+11,4; 5,0 a 18,4) | 32 contra 19 (+13,3; 9,7 a 16,9) |
| Decía razonable y lo era | 22 contra 38 (−15,7; −23,9 a −7,7) | 23 contra 35 (−11,7; −15,6 a −7,6) |
| Decía cara y era barata | **12 contra 12** (+0,1; −5,5 a +6,1) | 23 contra 16 (+6,4; 2,9 a 10,0) |

- **Sorteo:** la diferencia desaparece (0,0 a 0,8). **Bancos y aseguradoras** (71, solo con la historia, con sus pesos): baratas que eran caras, 18 contra 11 (+7,7; 1,8 a 13,7). Con analistas no hay prueba para ellas.
- **Revisor independiente** (leyó el CLAUDE.md, que se carga solo, pero no esta medición): confirmó la medida, sin datos del futuro en 2.548 casos contra la SEC y tres empresas a mano (Essex, Applied Materials, Lowe's). Encontró que en las «caras» con analistas no agrega nada: por eso el aviso no va ahí.
- **Lo flojo, dicho por el revisor:** es una señal débil; el 3 % no es un escalón (el error sube de a poco); entre un tercio y la mitad del efecto viene de que marca empresas con P/E bajo, y con analistas, descontado eso, ya no se puede asegurar que quede algo propio (+7,2; −0,8 a +13,9). La empresa marcada acierta casi tan seguido, pero cuando falla, falla por más (32 puntos contra 18).
- Detalle a corregir en `panel_1.py`: en 47 de 2.548 filas (1,8 %) la historia termina un ejercicio antes de lo que ya estaba publicado (CVS a marzo de 2016). No mira el futuro.

## ¿Y si el crecimiento se proyecta 5 años? (28/12/2026, a la noche; idea de Guille: «estilo DCF pero aplicado a múltiplos») — PRELIMINAR
`panel_10.py`. Ganancia proyectada a 5 años × P/E mediano propio, traída a hoy al 9 %. 11.340 casos de 435 empresas, 2013-2020, contra la ganancia que tuvieron 5 años después. No hay pronósticos de analistas de esos años: el primer año va con el pronóstico propio de `panel_2.py`.

| Cómo se proyecta | A menos de 30 % de lo que pasó | Al revés | Baratas menos caras, por año |
|---|---|---|---|
| Sin crecer (app de hoy) | 31 | 25,6 | −0,8 (−2,2 a +0,6) |
| Solo el año que viene (la propuesta) | 35 | 21,1 | −0,7 (−2,4 a +0,9) |
| Ese crecimiento repetido 5 años | 36 | 25,6 | +1,3 (−0,1 a +2,7) |
| CAGR de su historia, 5 años | 29 | 31,8 | +0,7 (−0,9 a +2,3) |
| Promedio de los dos | 37 | 25,0 | +1,5 (−0,1 a +3,0) |
| El menor de los dos, tope 15 % (Phil Town) | 32 | 23,8 | +2,0 (+0,5 a +3,7) |
| **El año que viene y después 6 % para todas** | **44** | **21,0** | −0,7 (−2,4 a +0,9) |

- **El crecimiento pasado no se repite:** quintos por lo que venían creciendo (−12, 1, 7, 15 y 31 % por año) → después crecieron 9, 6, 6, 6 y 5. Las que subieron todos los años pasaron de 17 a 7.
- **En las estables** (tercio de menos vaivén) «el año que viene y después 6 %» queda cerca en 56 de cada 100; en las inestables, 33.
- **Con analistas de verdad, a 3 años** (1.789 casos, 2021-2024): al revés 32 la app, 27 la propuesta, 38 el CAGR, 31 el promedio, 25 repetir 3 años lo que esperan y 25 «después 6 %».
- **Límites:** sin revisor; el 6 % sale de la misma muestra; ventanas que se pisan (menos de dos períodos independientes, los dos alcistas); sobrevivientes; siete variantes probadas a la vez, así que el +2,0 puede ser casualidad.
- Bibliografía en `auditoria/bibliografia/LEEME.md`. **Nada de esto está en la app.**

## El Sticker Price de Phil Town, tal cual (28/12/2026, 21:46; Guille: «antes de publicar, ¿probaste el Sticker Price en nuestra muestra?»)
`panel_11.py` (historia) y `town_hoy.py` (las 348 de hoy). Regla: crecimiento = el menor de sus propios crecimientos y del pronóstico, tope 15 %; ganancia × (1+g)^10 × P/E futuro (el menor entre 2 × g y su P/E habitual) ÷ 1,15^10; se compra a mitad de precio.

| 10.771 compras posibles, 417 empresas, 2013-2020, 5 años | Compras | Por año | Contra el S&P 500 |
|---|---|---|---|
| Todas | 10.771 | 10,1 | −3,3 (−4,2 a −2,4) |
| Debajo del Sticker Price | 28 | 13,7 | +0,9 (−5,5 a +8,6) |
| A mitad de precio (la señal de compra) | **0** | | |
| Con el crecimiento más alto de los cuatro, debajo | 2.197 | 10,1 | −3,7 (−5,4 a −2,1) |
| Ídem, a mitad de precio | 243 | 9,3 | −4,9 (−8,2 a −1,9) |
| La app de hoy dice barata | 2.843 | 10,0 | −4,2 (−5,6 a −2,8) |
| Con pronóstico propio dice barata | 3.252 | 10,1 | −3,8 (−5,2 a −2,5) |

- **Por qué casi nunca da compra:** con 15 % de crecimiento y 15 % de tasa los dos se anulan, y el Sticker Price es la ganancia de hoy × su P/E habitual (nunca más de 30): el Fair Value por P/E de la app de hoy. Con menos crecimiento, siempre menos: con 10 %, 12,8 veces la ganancia; con 5 %, 4.
- **A igual cantidad** (el quinto más barato de cada fecha), eran baratas con la ganancia que vino: Sticker Price 35 de 100, sorteo 31, app 55, con pronóstico 60. Ojo: el Sticker Price da más que cero solo en 23 % de los casos.
- **Hoy** (283 con P/E): 3 debajo (PDD, TSM, NVDA), 1 a mitad (PDD). Contra GuruFocus (143): mismo lado 38 %; app nueva 62 %.
- **La cartera que lleva la AAII con esta regla** desde 1998: 7,8 % por año sin dividendos (S&P 500, 7,0 %, calculado acá con Yahoo), con una empresa por mes en promedio y −54,4 % entre enero y septiembre de 2022 (S&P −24,8 %). https://www.aaii.com/journal/article/244928-2024-review-of-aaii-stock-screens-rule-1-rules
- A mano: Coca-Cola a diciembre de 2016, Apple a junio de 2013 y Ross a diciembre de 2014. Límites: 5 años de historia y no 10 (la AAII hace lo mismo), pronóstico propio y no de analistas, sobrevivientes, sin revisor. **No se adopta: no cambia la 1.5.146.**
