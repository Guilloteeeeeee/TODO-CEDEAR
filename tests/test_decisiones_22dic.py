"""Guille 22/12/2026: SWKS (suspendido) y CAAP (0,91) a mano, Eni con la ganancia del negocio que sigue y el «promedio» del P/FCF con su fuente real."""
import json
import os
import sys

import pandas as pd

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
os.chdir(R)
from data import control_dividendo as CD, control_e2 as E2, yahoo_extra as yx  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", t)


# --- dividendos confirmados a mano
m = CD.manuales("2026-12-22")
chk(m["SWKS"]["dividendo"] == 0 and m["CAAP"]["dividendo"] == 0.9079 and all(x.get("fuente") for x in m.values()), "SWKS 0 y CAAP 0,9079, con fuente")
chk("SWKS" not in CD.manuales("2027-06-23"), "vencido: vuelve el control automático")
cache = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
chk(not cache["SWKS"]["annual_dividend"] and cache["SWKS"]["dividend_yield_actual"] is None, "SWKS sin dividendo en el cache")
chk(abs(cache["CAAP"]["annual_dividend"] - 0.9079) < 1e-6 and abs(cache["CAAP"]["dividend_yield_actual"] - 0.9079 / cache["CAAP"]["precio_actual"]) < 1e-3, "CAAP 0,91 y su rendimiento con el precio del día")
chk("SWKS" not in json.load(open("data/score_dividendo.json", encoding="utf-8"))["datos"], "SWKS sin Score de Seguridad del Dividendo (no paga)")

# --- Eni: los negocios vendidos solo vienen en los trimestres
cols = [pd.Timestamp(x) for x in ("2026-09-30", "2026-06-30", "2026-03-31", "2025-12-31")]
q = pd.DataFrame([[3205., 3319., 1071., 90.], [1333., 2615., -183., 90.], [1872., 704., 1254., None]], columns=cols,
                 index=["Net Income", "Net Income From Continuing Operation Net Minority Interest", "Net Income Discontinuous Operations"])
an = pd.DataFrame([[2608.], [2608.]], columns=[pd.Timestamp("2025-12-31")], index=list(q.index[:2]))
d = yx._con_ttm(an, q, True)
chk(d.loc["Net Income Discontinuous Operations"].iloc[0] == 3830, "la fila de negocios vendidos llega a los 12 meses")
e = json.load(open("data/paquetes_yahoo.json", encoding="utf-8"))["datos"]["E"]["estados"]
chk(abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - 2.57) < 0.01, "Eni: 2,57 euros por ADR en 12 meses")

# --- «promedio» en P/FCF
fl = {"estados": {"flujo": {"anios": ["2026 (TTM)", 2025, 2024, 2023], "filas": [["Flujo de efectivo libre", [8.244e6, 57.415e6, 198.334e6, 46.991e6], "m"]]}}}
reg = {"decisiones": {"HIMS": {"p_fcf": {"decision": "promedio", "fecha": "2026-12-22"}}}}
base = {"ticker": "HIMS", "p_fcf_actual": 99.73, "market_cap": 3164567552.0, "fuentes": {"p_fcf": "Stock Analysis"}, "p_fcf_fuente": "cuenta de la app: …"}
f = dict(base)
E2.aplicar([f], {"HIMS": fl}, "2026-12-22", reg)
chk(abs(f["p_fcf_actual"] - 31.36) < 0.05, f"HIMS: capitalización ÷ promedio = 31,4 ({f['p_fcf_actual']})")
f = dict(base, moneda_estados="EUR", moneda_nota="Estados en EUR convertidos a USD (fx spot 1.06998). Actuales…")
E2.aplicar([f], {"HIMS": fl}, "2026-12-22", reg)
chk(abs(f["p_fcf_actual"] - 31.36 / 1.06998) < 0.05, "en otra moneda, con el tipo de cambio de la fila")
f = dict(base, moneda_estados="EUR", moneda_nota=None)
E2.aplicar([f], {"HIMS": fl}, "2026-12-22", reg)
chk(f["p_fcf_actual"] == 99.73 and "no se pudo" in f["revision_e2"]["p_fcf"], "sin tipo de cambio no se aplica")
# --- STNE: mediana de 3 años en el P/E y sin P/FCF; ETSY se mantiene
rg = json.load(open("data/revision_e2.json", encoding="utf-8"))["decisiones"]
chk(rg["STNE"]["per"]["decision"] == "mediana" and rg["STNE"]["p_fcf"]["decision"] == "excluir" and rg["ETSY"]["per"]["decision"] == "mantener", "STNE y ETSY")
pq = {"estados": {"resultados": {"anios": ["2026 (TTM)", 2025, 2024, 2023], "filas": [["Ganancia por acción (diluida)", [1.0, 7.28, 6.74, 0.14], "eps"]]}}}
f = {"ticker": "AAA", "per_actual": 100.0, "fuentes": {"per": "Yahoo"}}
E2.aplicar([f], {"AAA": pq}, "2026-12-22", {"decisiones": {"AAA": {"per": {"decision": "mediana", "fecha": "2026-12-22"}}}})
chk(abs(f["per_actual"] - 100 / 6.74) < 0.01, "mediana de los 3 últimos años fiscales")
chk(5.5 < cache["STNE"]["per_actual"] < 6.5 and cache["STNE"]["score_total"] is not None, "STNE: P/E cerca de 6 (mediana de 3 años, con el precio del día) y con puntaje")
# --- la tarjeta de la tabla llega hasta el último renglón
from ui import estilo  # noqa: E402
chk('[data-testid="stMarkdownContainer"]:has(>.tn){margin-bottom:0!important}' in open("ui/estilo.py", encoding="utf-8").read().replace("{{", "{").replace("}}", "}"), "último renglón sin cortar")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
