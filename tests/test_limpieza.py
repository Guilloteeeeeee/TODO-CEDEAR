"""22/12/2026 (Guille: «limpieza de lo extraordinario, todo OK»): data/limpieza.py — P/E y EV/EBITDA sin lo que pasa una sola vez."""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.sectors import SECTOR_CONFIG  # noqa: E402
from data import control_e2 as E2, limpieza as L, paquetes_yahoo as P  # noqa: E402
from ui import ficha as FI  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print(("OK  " if c else "MAL ") + t)


def tabla(cols, **filas):
    return {k.replace("_", " "): dict(zip(cols, v)) for k, v in filas.items()}


COL = ["TTM", "FY 2025", "FY 2024", "FY 2023"]
INC = {"Revenue": dict(zip(COL, ["1,000"] * 4)), "EBT Excluding Unusual Items": dict(zip(COL, ["100", "100", "100", "100"])),
       "Pretax Income": dict(zip(COL, ["20", "100", "100", "100"])), "Income Tax Expense": dict(zip(COL, ["5", "25", "25", "25"])),
       "Net Income": dict(zip(COL, ["15", "75", "75", "75"]))}
RAT = {"PE Ratio": dict(zip(["Current"] + COL[1:], ["100", "20", "18", "16"])), "PS Ratio": dict(zip(["Current"] + COL[1:], ["1.5", "1.5", "1.35", "1.2"]))}
x = L.compacto(INC, RAT)
fila = {"ticker": "PRUEBA", "grupo_valuacion": "Industrial", "per_actual": 100.0, "per_mediana": 18.0, "anios_historia": {"per": 3},
        "fuentes": {"per": "Stock Analysis"}}
f = copy.deepcopy(fila)
L.aplicar([f], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(f["per_actual"] == 20.0, "cargo de una sola vez en los 12 meses: P/E 100 → 20 (1.500 ÷ 75)")
chk(f["per_mediana"] == 18.0 and f["limpieza"]["per"]["periodos"] == ["hoy"], "sin extraordinarios en los años: la mediana no se toca")
g = copy.deepcopy(f)
L.aplicar([g], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(g == f, "aplicarla dos veces da lo mismo")
f2 = copy.deepcopy(f)
L.aplicar([f2], {}, SECTOR_CONFIG, {}, {"decisiones": {}})
chk(f2["per_actual"] == 100.0, "sin los datos de Stock Analysis vuelve al dato de siempre")
f3 = copy.deepcopy(fila)
L.aplicar([f3], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {"PRUEBA": {"per": {"decision": "promedio", "fecha": "2026-12-22"}}}}, hoy="2026-12-22")
chk(f3 == fila, "lo que decidió Guille a mano no se toca")
f4 = dict(copy.deepcopy(fila), escision_etapa=2)
L.aplicar([f4], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(f4["per_actual"] == 100.0, "escisión en etapa 2: no se toca")
chk(not L.se_aleja(100, 85) and L.se_aleja(100, 70) and L.se_aleja(-1, 10), "umbral de 25 % y signo distinto")
y = L.compacto({k: {c: v for c, v in d.items() if c != "TTM"} for k, d in INC.items()}, RAT)
chk(y["inc"]["Net Income"]["hoy"] == 75.0, "sin columna de 12 meses: hoy = último año fiscal")
nor = {"inc": {"Pretax Income": {"a": 100, "b": 100}, "Income Tax Expense": {"a": 72, "b": 70}}, "rat": {}}
chk(L.tasa(nor) == 0.71, "tasa alta de las petroleras noruegas: se respeta")

with open(os.path.join("data", "cache_datos.json"), encoding="utf-8") as fh:
    B = {r["ticker"]: r for r in json.load(fh)["data"]}
chk("limpieza" not in B["TCOM"] or not B["TCOM"]["limpieza"], "TCOM queda como está (Guille)")
for t, tope in (("VALE", 10), ("MRK", 25), ("PFE", 12), ("GM", 12)):
    chk((B[t]["per_actual"] or 0) < tope and "hoy" in B[t]["limpieza"]["per"]["periodos"], f"{t}: P/E de hoy sin los cargos ({B[t]['per_actual']})")
chk(B["LAC"]["score_total"] is None, "LAC sin puntaje (planilla aprobada)")
c2 = copy.deepcopy(list(B.values()))
L.aplicar(c2, P.cargar()[0] or {}, SECTOR_CONFIG)
chk(all(a["per_actual"] == b["per_actual"] and a["per_mediana"] == b["per_mediana"] and a["ev_ebitda_actual"] == b["ev_ebitda_actual"]
        for a, b in zip(c2, B.values())), "el cache guardado ya está limpio (rehacerlo no cambia nada)")
an = FI.anuales_coherentes(B["MRK"], {"per": {2023: 999.0}})
chk(an["per"].get(2023) != 999.0, "ficha: los años que se muestran son los que armaron la mediana limpia")
print(f"\nOK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
