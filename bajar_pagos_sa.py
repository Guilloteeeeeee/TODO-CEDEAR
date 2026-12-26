"""
24/12/2026 — Baja de Stock Analysis los últimos pagos de dividendo de cada empresa que paga (unos 5 minutos) y los suma a
data/historico/dividendos_sa.json (data/pagos_sa.py). Completa los pagos que Yahoo pierde; no cambia el cache ni los puntajes.

Uso (desde la carpeta del proyecto):
    python bajar_pagos_sa.py            (todas)
    python bajar_pagos_sa.py JCI CX     (solo esas)
Se corre solo al final de bajar_historico.bat (una vez por mes).
"""
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from data import pagos_sa as PS  # noqa: E402
from data import stockanalysis as SA  # noqa: E402


def main(tickers=None):
    with open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8") as f:
        filas = json.load(f)["data"]
    pagan = [r["ticker"] for r in filas if (r.get("annual_dividend") or 0) > 0]
    pedidos = {t.upper() for t in tickers or []}
    todos = [r["ticker"] for r in filas if r["ticker"] in pedidos] if pedidos else pagan      # las pedidas van aunque hoy no paguen (Natura)
    import requests
    s, nuevos, mal = requests.Session(), {}, []
    print(f"Pagos de dividendos de {len(todos)} empresas en Stock Analysis (no cierres la ventana)...")
    for i, t in enumerate(todos, 1):
        ps = PS.leer_pagina(SA._fetch_html(f"https://stockanalysis.com/stocks/{t.lower().replace('-', '.')}/dividend/", s), t)
        if ps:
            nuevos[t] = ps
        else:
            mal.append(t)
        if i % 25 == 0:
            PS.archivar(nuevos)
            print(f"  {i}/{len(todos)}")
        time.sleep(SA.REQUEST_DELAY)
    PS.archivar(nuevos)
    print(f"Listo: {len(nuevos)} empresas" + (f"; sin datos (queda lo anterior): {', '.join(mal[:30])}" if mal else ""))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
