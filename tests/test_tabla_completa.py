"""La persona ve TODAS las empresas al abrir la tabla (24/12/2026).
Error de las v1.5.138 a v1.5.140: las 20 con valor estimado (data/valor_especial.py) tienen puntaje pero ninguna métrica, y el filtro de «métricas mínimas» las
dejaba fuera de la tabla. Esta prueba abre la app de verdad (sin internet) y cuenta las filas dibujadas, así atrapa cualquier otra causa parecida."""
import json
import os
import re
import sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
os.chdir(R)
import config.ajustes as AJ  # noqa: E402
AJ.PRECIOS_VIVOS = False
from ui import mercados, noticias  # noqa: E402
mercados.obtener = lambda *a, **k: []
noticias.iniciar_descarga = lambda *a, **k: None
from streamlit.testing.v1 import AppTest  # noqa: E402
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print("OK " if c else "MAL", t)


def tickers_en_pantalla(**parametros):
    at = AppTest.from_file(os.path.join(R, "app.py"), default_timeout=120)
    for k, v in parametros.items():
        at.query_params[k] = v
    at.run()
    todo = "".join(str(m.value) for m in at.markdown if 'class="tv2 tn' in str(m.value) or "tv2-row" in str(m.value))      # solo la tabla (el calendario también enlaza empresas)
    return {re.sub(r"&.*", "", t) for t in re.findall(r'href="\?empresa=([^"&]+)', todo)}, todo, at


base = [r["ticker"] for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]]
vistos, todo, at = tickers_en_pantalla(inicio="0")
chk(not at.exception, "la tabla abre sin errores")
faltan = sorted(set(base) - vistos)
chk(not faltan, f"la tabla muestra las {len(base)} empresas (faltan {len(faltan)}: {', '.join(faltan[:25])})")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
