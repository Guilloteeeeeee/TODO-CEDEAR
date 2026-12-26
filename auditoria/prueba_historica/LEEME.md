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
