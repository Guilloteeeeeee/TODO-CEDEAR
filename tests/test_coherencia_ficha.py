# -*- coding: utf-8 -*-
"""24/12/2026: lo que muestra una solapa de la ficha tiene que coincidir con lo que muestran las otras. Con los datos guardados, sin internet."""
import json
import os
import re
import sys

import pandas as pd

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ".")
ok = mal = 0


def chk(t, c):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print("OK " if c else "MAL", t)


import control_coherencia as K                      # noqa: E402
from data import cifras as CI                       # noqa: E402
from data import fetcher as FE                      # noqa: E402
from data import moneda as MO                       # noqa: E402
from data import paquetes_yahoo as PQ               # noqa: E402
from data import score_dividendo as SDV             # noqa: E402
from ui import ficha as FI                          # noqa: E402

C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
F = json.load(open("data/fichas.json", encoding="utf-8"))["datos"]
P, _ = PQ.cargar()
A, S = K.H.leer("estados.json", {}), K.H.leer("splits.json", {})
E = {t: K.estados_en_pantalla(t, P, A, S) for t in C}
txt = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace("&#36;", "$").replace("&nbsp;", " "))      # noqa: E731

# ---- Resumen: ingresos y valor de empresa en dólares
r = CI.ingresos(C["TM"], E["TM"])
chk(f"Toyota: los ingresos van en dólares y no en yenes ({r[0] / 1e9:,.0f} mil millones)", 200e9 < r[0] < 500e9 and r[1])
chk("Vale, Petrobras y Embraer informan en dólares: no se convierten", all(MO.moneda_estados(t, "BRL") == "USD" for t in ("VALE", "PBR", "EMBJ"))
    and 80e9 < CI.ingresos(C["PBR"], E["PBR"])[0] < 160e9 and 6e9 < CI.ingresos(C["EMBJ"], E["EMBJ"])[0] < 12e9)
h = txt("".join(FI._tiles_resumen(C["TM"], F["TM"], "NYSE", None, E["TM"])))
chk("en la pantalla de Toyota no queda ninguna cifra en billones (T)", "Ingresos (12 meses)" in h and "Valor de empresa (EV)" in h and not re.search(r"\$ [\d.,]+T", h))
raros = [t for t, x in C.items() if CI.ev(x) and not .3 < CI.ev(x) / x["market_cap"] < 10 and t not in ("BAK", "BIOX", "SID", "XRX")]      # muy endeudadas
chk(f"valor de empresa entre 0,3 y 10 veces el valor en bolsa (salvo las muy endeudadas): {raros}", not raros)
chk("los bancos y las aseguradoras no muestran valor de empresa", all(CI.ev(C[t]) is None for t in ("JPM", "BAC", "MUFG", "HSBC")))
x = dict(C["KO"], precio_cache=C["KO"]["precio_actual"], precio_actual=C["KO"]["precio_actual"] * 1.1, market_cap=C["KO"]["market_cap"] * 1.1)
chk("con el precio 10 % arriba, el valor de empresa sube solo lo que sube la bolsa (la deuda no cambia)",
    abs((CI.ev(x) - CI.ev(C["KO"])) - .1 * C["KO"]["market_cap"]) < 1e6)
malos = []
for t in C:
    g, s = CI.ingresos(C[t], E[t]), CI._fila(E[t], "resultados", "Ingresos")
    ps, cap = C[t].get("ps_actual"), K._capitalizacion(C[t])
    if g and ps and cap and not .5 < g[0] / (cap / ps) < 2 and t not in ("IBKR", "XP", "AEG", "BBAS3"):     # IBKR: solo la clase A; XP y AEG: ver PENDIENTES; BBAS3: las provisiones son la mitad
        malos.append(t)
chk(f"los ingresos en dólares cierran con el P/S en todas: {malos}", not malos)

# ---- El EBITDA de 12 meses con el que se valúa es el que muestra la ficha (Vodafone, 25/12/2026: 20.205 contra 16.911 millones). Quedan afuera las que la
# valuación toma de la SEC con un trimestre más que Yahoo y las que usan el último año fiscal (o su depreciación)
_lejos = []
for t, r in C.items():
    res = ((P.get(t) or {}).get("estados") or {}).get("resultados") or {}
    f = next((x[1] for x in res.get("filas") or [] if x[0] == "EBITDA"), None)
    fuente = str(r.get("ev_ebitda_fuente") or "")
    limpio = (r.get("limpieza") or {}).get("ev_ebitda") or {}                    # si lo extraordinario está en los 12 meses, la valuación va con el limpio (Lojas Renner)
    e = (limpio.get("dato") or {}).get("ttm") if "hoy" in (limpio.get("periodos") or []) else None
    e = e if e and f and f[0] and abs(f[0] / e - 1) <= 0.02 else r.get("ebitda_12m")
    if f and f[0] and e and str(res["anios"][0]).endswith("(TTM)") and "último trimestre" not in fuente and "último año fiscal" not in fuente:
        if abs(f[0] / e - 1) > 0.02 and t != "ROST":              # Ross: la SEC (3.910) y Yahoo (4.082) lo publican distinto
            _lejos.append((t, round(e / 1e6), round(f[0] / 1e6)))
chk(f"el EBITDA de la valuación es el de la ficha: {_lejos}", not _lejos)

# ---- Dividendos: el payout de flujo de caja es el del score de arriba
for t in ("MSFT", "KO", "WMT"):
    reg = SDV.de(t)
    h = txt(FI.tab_dividendos(C[t], P[t]["dividendos"], None))
    n = f"{reg['cifras']['fcf']:.0f}%"
    chk(f"{t}: el payout de flujo de caja es {n} en las dos partes de la pantalla", f"Payout de flujo de caja {n}" in h)
chk("Microsoft ya no muestra 972 %", "972%" not in txt(FI.tab_dividendos(C["MSFT"], P["MSFT"]["dividendos"], None)))
chk("con flujo libre negativo no se muestra ningún payout de flujo", "Payout de flujo de caja" not in txt(FI.tab_dividendos(C["TM"], P["TM"]["dividendos"], None)))

# ---- Yahoo contesta a medias: los pagos sí, las fechas y el payout no → se completa con lo guardado
vivo = {"dividendos": dict(P["KO"]["dividendos"], ex_fecha=None, pago_fecha=None, metricas={"payout_eps": None, "payout_fcf": None, "deuda_neta_ebitda": None})}
res, usadas = PQ.completar(vivo, P["KO"])
chk("las fechas y el payout que faltan salen del archivo guardado", res["dividendos"]["ex_fecha"] and res["dividendos"]["metricas"]["payout_eps"] and "dividendos" in usadas)

# ---- P/E de las que informan por semestre: 12 meses de Yahoo y no el último año fiscal
f = ["Net Income Continuous Operations", "Net Income Discontinuous Operations"]
anual = pd.DataFrame({pd.Timestamp("2026-03-31"): [3243e6, None], pd.Timestamp("2025-03-31"): [2830e6, 200e6]}, index=f)
ttm = pd.DataFrame({pd.Timestamp("2026-09-30"): [3969e6, None]}, index=f)
chk("sin trimestres, los 12 meses de Yahoo", FE._discontinuadas(anual, None, 5, ttm)["ttm"][1] == 3969e6)
chk("si los 12 meses de Yahoo son más viejos que el último año, no se usan",
    FE._discontinuadas(anual, None, 5, ttm.rename(columns={pd.Timestamp("2026-09-30"): pd.Timestamp("2025-09-30")}))["ttm"][1] is None)
chk(f"National Grid: P/E {C['NGG']['per_actual']} (Stock Analysis 15,9)", abs(C["NGG"]["per_actual"] - 15.9) < .3)
q = [t for t, x in C.items() if x.get("per_continuas") and K.multiplos(x, E[t]).get("P/E") and abs(K.multiplos(x, E[t])["P/E"][0] / K.multiplos(x, E[t])["P/E"][1] - 1) > .1
     and t != "STNE"]                              # STNE: mediana de 3 años (decisión de Guille, 22/12/2026)
chk(f"el P/E de las operaciones continuas usa los 12 meses en todas: {q}", not q)
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
