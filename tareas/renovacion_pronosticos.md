# Renovación mensual: lo que esperan los analistas

Guille, 28/12/2026: «Como ahora mueven la valoración, los renovaría solos una vez por mes. Sí, ok; si no, con cada earning». El día 14 cae después de la mayoría de los balances (enero-febrero, abril-mayo, julio-agosto, octubre-noviembre), así que sirve para las dos cosas.

Solo datos: `data/estimaciones_analistas.json`, `data/historico/estimaciones.json`, `data/adelantos.json`, `data/score_dividendo.json` y `data/cache_datos.json`. No cambies código, textos, métodos ni `APP_VERSION`.

1) `pip install -U "yfinance>=1.9,<2"` (los dos pronósticos de Yahoo, el contable y el ajustado, hacen falta: mezclarlos fue un error de diciembre de 2026). Anotá la categoría, el puntaje y el Fair Value de las 348 antes de empezar.

2) `python bajar_estimaciones.py` (todas, unos 10 a 15 minutos). Mirá `resultados_estimaciones.txt`. Si Yahoo no contestó en más de 20 empresas, esperá una hora y corré solo esas (`python bajar_estimaciones.py T1 T2…`). Las que no respondan conservan el pronóstico anterior, que se usa hasta 130 días. En `data/historico/estimaciones.json` solo se agrega: no borres nada.

3) `python rehacer_score.py`: rehace el Score de Seguridad del Dividendo, `data/adelantos.json` (lo que cambia la ganancia en 12 meses, contado desde el último balance de cada una) y vuelve a puntuar el caché. No baja precios: lo que cambie de categoría cambia por el pronóstico (o por el score del dividendo, en las que usan ese múltiplo).

4) Mirá los saltos antes de publicar. En cada empresa cuyo cambio esperado (`g` en `data/adelantos.json`) se movió más de 25 puntos contra el mes pasado, o que pasó de cara a barata o al revés: abrí el pronóstico en Stock Analysis y fijate que diga lo mismo. Si no, es un error de lectura (otra moneda, otra acción por ADR, otro ejercicio): dejá el pronóstico anterior de esa empresa y contalo.
   Si más de 40 empresas cambian de categoría de un mes al otro, no publiques: es más probable que Yahoo haya cambiado algo. Contalo con números.

5) `python correr_pruebas.py` y seguí `tareas/publicar_datos.md` (pruebas en verde y control completo en PASA).

6) Si en `config/ajustes.py` `VALORACION_CON_ANALISTAS` está en False, hacé lo mismo: los pronósticos quedan archivados y al día para el score del dividendo, y la valoración no se mueve. Decilo en una línea.

7) El resumen final, corto, en castellano rioplatense, con voseo, simple, con subtítulos y emojis:
   - 📥 **los que se consiguieron y los que no, siempre los dos** (Guille, 28/12/2026: «avisá aquellos que se consigan y aquellos que no se consigan, como hiciste recién»): «Se consiguieron 344 de 348. No se consiguieron 4: Bioceres (BIOX), …», con el nombre de cada una, la fecha del pronóstico que le queda (o «nunca tuvo») y, si se sabe, el porqué (ningún analista la sigue, o Yahoo no contestó). Si alguna que el mes pasado se consiguió ahora no, marcala con ⚠️;
   - 🔁 qué empresas cambiaron de categoría: antes → después y por qué, en una línea cada una («los analistas esperaban +12 %, ahora +4 %»). Si son más de 15, el total y las 15 que más se movieron;
   - 🔎 lo que revisaste a mano y lo que dejaste con el pronóstico anterior;
   - 🚀 si quedó publicado en la app o qué frenó;
   - «Conclusión resumen» en dos o tres renglones.

8) Cómo se sabe que funcionó: `data/estimaciones_analistas.json` queda con la fecha de la corrida, y cada empresa con la suya. El recordatorio del día 1 mira esa fecha: con más de 40 días avisa arriba de todo que esta tarea falló. Ensayo del 28/12/2026 desde la nube, en una copia aparte: 344 de 348 en 7 minutos (sin pronóstico: BIOX, BSBR, SDA y LND), 342 iguales a los del día anterior.

No inventes datos ni fechas. No recomiendes inversiones.
