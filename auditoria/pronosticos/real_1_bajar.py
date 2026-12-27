"""Pronósticos REALES de años viejos (27/12/2026): Stock Analysis publica el P/E adelantado de cada cierre de los últimos 5 ejercicios («Forward PE»). Con el P/E
del mismo día sale cuánto esperaban los analistas que cambiara la ganancia. Este script baja esas páginas para las empresas que NO están en la app (las de la app
ya las baja control_antes_de_publicar.py en control_publicacion/sa.json) y, de Yahoo, cuántos analistas las siguen y los dos pronósticos de hoy.
Uso (desde la carpeta de la app): python auditoria/pronosticos/real_1_bajar.py CARPETA
CARPETA = la de la prueba histórica (../prueba_historica/LEEME.md), con x4.pkl. Escribe ahí sa_otras.json y est_otras.json. Tarda unos 40 minutos y se puede cortar y seguir."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.getcwd())
import pandas as pd  # noqa: E402
import yfinance as yf  # noqa: E402

import calibrar_dividendo as CD  # noqa: E402
from data import bolsas, limpieza as L, stockanalysis as SA  # noqa: E402

B = sys.argv[1]
Y = pd.read_pickle(os.path.join(B, "x4.pkl"))
T = sorted(Y[(~Y.app) & (Y.y >= 2021)].t.unique())
bolsas.Ticker = yf.Ticker                                  # símbolos de EE.UU. tal cual: varios existen en BYMA con otro significado


def leer(n):
    try:
        return json.load(open(os.path.join(B, n), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def escribir(n, d):
    json.dump(d, open(os.path.join(B, n), "w", encoding="utf-8"), ensure_ascii=False)


sa, est = leer("sa_otras.json"), leer("est_otras.json")
for i, t in enumerate(T):
    if not (sa.get(t) or {}).get("rat"):
        b = f"https://stockanalysis.com/stocks/{t.lower().replace('-', '.')}/financials/"
        try:
            h1 = SA._fetch_html(b + "income-statement/", None)
            time.sleep(SA.REQUEST_DELAY)
            h2 = SA._fetch_html(b + "ratios/", None)
            time.sleep(SA.REQUEST_DELAY)
            m = re.search(r"Financials in millions ([A-Z]{3})", re.sub(r"<[^>]+>", "", h1 or ""))
            sa[t] = {"inc": L._tablas(h1), "rat": L._tablas(h2), "mon_inc": m[1] if m else ""}
        except Exception as e:  # noqa: BLE001
            sa[t] = {"error": str(e)[:80]}
    if not est.get(t):
        try:
            est[t] = CD.estimacion_yahoo(t)
        except Exception as e:  # noqa: BLE001
            print(t, type(e).__name__, str(e)[:80], flush=True)
    if i % 20 == 0:
        escribir("sa_otras.json", sa)
        escribir("est_otras.json", est)
        print(i, "de", len(T), t, flush=True)
escribir("sa_otras.json", sa)
escribir("est_otras.json", est)
print("listo: con P/E adelantado", sum("Forward PE" in (x.get("rat") or {}) for x in sa.values()), "de", len(T))
