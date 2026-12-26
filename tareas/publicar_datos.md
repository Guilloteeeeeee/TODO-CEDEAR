# Publicar solo datos (tareas programadas)

Guille, 25/12/2026, punto 14: «¿Por qué esperaría mi OK? ¿Acaso no es información que debería estar en la app?» y «14 ok». Las renovaciones trimestrales de **datos** se publican solas si pasan los controles, y el mail le cuenta qué cambió. Todo lo demás (código, textos, diseño, metodología, versiones) sigue necesitando su sí expreso.

1. **Solo datos.** El cambio toca únicamente los archivos de `data/` que nombra el instructivo de la tarea, más `data/score_dividendo.json` y `data/cache_datos.json`. Si para que cierre hubo que tocar código, un texto o una prueba, no se publica: se avisa.
2. **Mismo código en los dos lados.** Conseguí también el repo TODO-CEDEAR (add_repo, access «push», en `/home/claude/todo-cedear`). `APP_VERSION` tiene que ser la misma en los dos `app.py` y `diff -rq --exclude=data --exclude=.git --exclude=control_publicacion screener-cedear todo-cedear` no tiene que marcar ningún `.py` distinto. Si difieren, hay trabajo sin publicar: dejá los datos en `main` de SCREENER-CEDEAR, no toques TODO-CEDEAR y decilo.
3. **Pruebas y control.** `python correr_pruebas.py` (todas en verde) y `python control_antes_de_publicar.py` completo (unos 20 minutos).
   - Si dice **PASA**: `git pull --rebase`, commit de esos archivos en SCREENER-CEDEAR, `git push origin HEAD:main`; copiá **solo esos mismos archivos** a TODO-CEDEAR, commit y push. Comprobá en GitHub que el último commit de los dos repos es el tuyo.
   - Si dice **FRENA**: no publiques nada. Subí los datos a una rama `renovacion-AAAA-MM-DD` de SCREENER-CEDEAR y poné en el mail, arriba de todo, qué frenó, con los números.
4. No subas `APP_VERSION`, no armes zip, no uses `git push --force`.
5. Si CLAUDE.md dice que la app se publica desde otro lugar (cuando el código pase a privado), seguí lo que diga ahí.
6. El mail dice en una línea si quedó publicado en la app o por qué no.
