"""Guille 22/12/2026 (BSBR, opción A): Yahoo no divide la capitalización por las acciones por ADR. Números reales del 21-22/12/2026."""
import json
import os
import sys

import pandas as pd

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from data import ev_ebitda as EV  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", t)


def bal(acc):
    return pd.DataFrame({pd.Timestamp("2026-09-30"): [acc]}, index=["Ordinary Shares Number"])


llamadas = []


def sa(v):
    def f():
        llamadas.append(v)
        return v
    return f


c = EV.capitalizacion_por_adr(35.08e9, 4.685, bal(7487.7e6), None, 2, sa(17.542e9))
chk(c and abs(c - 17.54e9) < 0.01e9, "BSBR: precio × acciones ÷ 2")
chk(EV.capitalizacion_por_adr(35.08e9, 4.685, bal(7487.7e6), None, 2, sa(35.0e9)) is None, "sin la confirmación de Stock Analysis queda Yahoo")
chk(EV.capitalizacion_por_adr(35.08e9, 4.685, bal(7487.7e6), None, 2, sa(None)) is None, "sin dato de Stock Analysis queda Yahoo")
llamadas.clear()
chk(EV.capitalizacion_por_adr(12.903e9, 10.05, bal(641.96e6), None, 0.5, sa(12.9e9)) is None, "KEP: la de Yahoo está bien")
chk(EV.capitalizacion_por_adr(141.725e9, 84.0, bal(448.6e6), None, 1, sa(36.932e9)) is None, "IBKR (no es ADR): no se toca")
chk(EV.capitalizacion_por_adr(13.001e9, 9.01, bal(43288.6e6), None, 10, sa(13.355e9)) is None, "CX (CPO): no se toca")
chk(EV.capitalizacion_por_adr(None, 4.685, bal(7487.7e6), None, 2, sa(17.5e9)) is None, "sin capitalización de Yahoo sigue la regla del 19/12")
chk(not llamadas, "Stock Analysis se consulta solo cuando hace falta")
fila = next(r for r in json.load(open(os.path.join(R, "data", "cache_datos.json"), encoding="utf-8"))["data"] if r["ticker"] == "BSBR")
chk(fila["market_cap"] < 25e9, "BSBR en el cache: ya no está al doble")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
