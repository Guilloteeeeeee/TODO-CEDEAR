# Tareas programadas de TodoCedears

Las corre Claude solo, en la nube, en las fechas de abajo. El detalle de cada una está en esta carpeta: así se corrige acá y no hay que tocar la tarea.

| Tarea | Cuándo | Instructivo |
|---|---|---|
| Lo que esperan los analistas (mueve la valoración si `VALORACION_CON_ANALISTAS` está encendida) | día 14 de cada mes, 18:26 | `renovacion_pronosticos.md` |
| Datos del score de dividendos | 28 de febrero, mayo, agosto y noviembre, 17:43 | `renovacion_dividendos.md` |
| Valor estimado, escisiones y cifras ajustadas | 2 de marzo, junio, septiembre y diciembre, 17:19 | `renovacion_valor_estimado.md` |
| Alertas de datos (mail diario, solo si hay algo nuevo) | todos los días, 8:37 | en la propia tarea |
| Recordatorio de lo que corre Guille en su PC | día 1 de cada mes, 8:37 | en la propia tarea |
| Tabla de cobertura de intereses de Damodaran | 15 de enero, 9:32 | en la propia tarea |

Las tres primeras publican solas los **datos** si pasan todos los controles (`publicar_datos.md`; Guille, 25/12/2026, punto 14: «ok»; la mensual, 28/12/2026) y el mail le cuenta qué cambió.

## Texto de las tres tareas (por si hay que volver a crearlas)

Las tres dicen lo mismo, cambia el instructivo (`renovacion_pronosticos.md`, `renovacion_dividendos.md` o `renovacion_valor_estimado.md`):

> RENOVACIÓN TRIMESTRAL para Guille (app TodoCedears): [qué renueva]. Esta corrida no habla con él en vivo: el resumen final ES el mail que le llega, así que tiene que poder leerse solo.
>
> 1) Conseguí los repos: add_repo con owner Guilloteeeeeee, repo SCREENER-CEDEAR y access "push"; clonalo en /home/claude/screener-cedear (si ya está, git pull). Para el paso de publicar, lo mismo con TODO-CEDEAR en /home/claude/todo-cedear.
>
> 2) Leé CLAUDE.md y después tareas/[instructivo], y hacé TODO lo que dice ese archivo, en su orden. Si el archivo no está en main, buscalo en la rama que lo tenga (git fetch --all; git branch -r) y decilo en el mail.
>
> 3) Publicar: seguí tareas/publicar_datos.md. Guille aprobó el 25/12/2026 (su punto 14: «¿por qué esperaría mi OK? ¿acaso no es información que debería estar en la app?» y «14 ok») que las renovaciones de DATOS se publiquen solas si pasan todas las pruebas y el control obligatorio. Si algo frena, no publiques nada y contale en el mail qué frenó, con los números.
>
> 4) El mail, en castellano rioplatense, con voseo, simple, con subtítulos y emojis, con las partes que pide el instructivo y cerrando con «Conclusión resumen» en dos o tres renglones.
>
> Reglas que valen siempre: cada número con su documento o fuente; si no lo podés verificar, dejá el anterior y decilo. No inventes datos ni fechas. No cambies métodos, escalas, pesos, textos, código ni APP_VERSION: si algo obliga a cambiarlos, proponelo en el mail. No recomiendes inversiones. Si no pudiste abrir el repo o los documentos, decilo tal cual y no cambies nada.
