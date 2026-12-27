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
