"""v1.5.125 (Guille 13/12/2026): tabla fija de ADR, acciones diluidas y ganancia por acción de cada año desde Stock Analysis,
último dato bueno y archivo de alertas."""
import copy
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import adr as ADR  # noqa: E402
from data import alertas_datos as AD  # noqa: E402
from data import stockanalysis as SA  # noqa: E402
from data import yahoo_extra as yx  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


# --- tabla fija ---
t = json.load(open(ADR.RUTA, encoding="utf-8"))
chk(all(r.get("url") and r.get("doc") and r.get("n") for r in t["tabla"].values()), "cada relación tiene su fuente")
chk(ADR.relacion("TM") == 10 and ADR.relacion("SONY") == 1 and ADR.relacion("PKX") == 0.25 and ADR.relacion("VOD") == 10, "relaciones del 20-F")
chk(ADR.relacion("EMBJ") == 1 and ADR.relacion("EMBJ", "2026-11-13") == 4 and ADR.relacion("EMBJ", "2026-11-16") == 1, "Embraer: 4 hasta el 13/11, 1 desde el 16/11")
chk(ADR.relacion("KO") is None and yx.unidad_adr("KO", "United States") == (1.0, "empresa de EE.UU."), "EE.UU. = 1")
chk(yx.unidad_adr("ING", "Netherlands") == (1.0, "tabla de ADR") and not ADR.pendiente("ING"), "ING confirmada (14/12): 1 acción por ADR")
chk(yx.unidad_adr("ZZZZ", "Netherlands")[0] is None, "de afuera sin tabla: sin relación")

# --- Stock Analysis: acciones diluidas ---
H = ("<html><body><p>Financials in millions MXN.</p><table><tr><th>Fiscal Year</th><th>TTM</th><th>FY 2025</th><th>FY 2024</th></tr>"
     "<tr><td>EPS (Diluted)</td><td>11.56</td><td>11.30</td><td>10.80</td></tr>"
     "<tr><td>Shares Outstanding (Diluted)</td><td>2,101</td><td>2,101</td><td>2,100</td></tr></table></body></html>")
sa = SA.leer_eps(H)
chk(sa["acciones"]["ttm"] == 2101e6 and sa["acciones"]["anios"][2024] == 2100e6, "acciones de Stock Analysis en unidades")


def est_base():
    return {"moneda": "MXN", "resultados": {"anios": ["2026 (TTM)", 2025, 2024, 2023], "filas": [
        ("Ingresos", [1, 1, 1, 1], "m"), (yx.EPS_ROT, [None, None, 113.0, 92.9], "eps"), (yx.ACC_ROT, [None, None, 210e6, 210e6], "n")]}}


e = est_base()
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 6.3, "country": "Mexico"}, sa, 0.0545, ticker="KOF")
chk(ok and abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - 115.6) < 1e-6 and "tabla de ADR" in det, f"12 meses × 10 de la tabla ({det})")
e = est_base()
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 9.0, "country": "Mexico"}, sa, 0.0545, ticker="KOF")
chk(not ok and det.startswith("no cierra") and "9 dólares" in det and "%" in det, f"control con los números ({det})")
e = est_base()
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": -1.0, "country": "Mexico"}, sa, 0.0545, ticker="KOF")
chk(not ok and "pérdida" in det, "ganancia contra pérdida no cierra")
ok, det = yx.completar_eps_ttm_sa(est_base(), {"trailingEps": 6.3, "country": "Netherlands"}, {**sa, "moneda": "MXN"}, 0.0545, ticker="ZZZZ")
chk(not ok and "tabla de ADR" in det, "sin relación en la tabla: no se completa")

e = est_base()
h = yx.completar_por_accion_sa(e, {"country": "Mexico"}, sa, "KOF")
chk(h == ["acciones 2026 (TTM)", "2025"], f"completa 12 meses y el año vacío, no el que trae Yahoo ({h})")
chk(yx._celda(e, "resultados", yx.ACC_ROT, 2025) == 210.1e6 and abs(yx._celda(e, "resultados", yx.EPS_ROT, 2025) - 113.0) < 1e-6,
    "año 2025: acciones ÷ 10 y ganancia × 10, juntas")
chk(yx._celda(e, "resultados", yx.EPS_ROT, 2024) == 113.0, "2024 de Yahoo queda")
chk("Stock Analysis" in str(e["fuentes"][yx.ACC_ROT]["2026 (TTM)"]), "fuente marcada")
e = est_base()
chk(yx.completar_por_accion_sa(e, {"country": "Mexico"}, {**sa, "moneda": "USD"}, "KOF") == ["acciones 2026 (TTM)"], "otra moneda: solo las acciones de 12 meses")

HB = ("<p>Financials in millions USD.</p><table><tr><th>Fiscal Year</th><th>TTM</th><th>FY 2025</th></tr>"
      "<tr><td>EPS (Diluted)</td><td>3.9</td><td>3.8</td></tr><tr><td>Basic Shares Outstanding</td><td>7,700</td><td>7,800</td></tr>"
      "<tr><td>Diluted Shares Outstanding</td><td>7,750</td><td>7,850</td></tr></table>")
chk(SA.leer_eps(HB)["acciones"] == {"ttm": 7750e6, "anios": {2025: 7850e6}}, "bancos y REIT: «Diluted Shares Outstanding»")

# --- último dato bueno ---
viejo = {"moneda": "MXN", "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [
    (yx.EPS_ROT, [14.5, 14.2, 113.0], "eps"), (yx.ACC_ROT, [1.3e9, 210e6, 210e6], "n")]}}
nuevo = {"moneda": "MXN", "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [(yx.EPS_ROT, [115.6, None, None], "eps")]}}
h = yx.ultimo_dato_bueno(nuevo, viejo, "08/12/2026")
chk(yx._celda(nuevo, "resultados", yx.EPS_ROT, "2026 (TTM)") == 115.6, "lo nuevo no se pisa")
chk(yx._celda(nuevo, "resultados", yx.ACC_ROT, "2026 (TTM)") == 1.3e9 and yx._celda(nuevo, "resultados", yx.EPS_ROT, 2025) == 14.2
    and yx._celda(nuevo, "resultados", yx.ACC_ROT, 2025) == 210e6, f"lo que falta queda con el dato anterior ({h})")
chk(str(nuevo["fuentes"][yx.EPS_ROT][2025]).startswith("dato anterior (08/12/2026)"), "fuente: dato anterior")

# --- alertas ---
with tempfile.TemporaryDirectory() as d:
    r = os.path.join(d, "a.json")
    AD.escribir("paquetes", "13/12/2026", [{"ticker": "SONY", "tipo": "x", "detalle": "no cierra"}], ruta=r)
    AD.escribir("cache", "13/12/2026", [], ruta=r)
    x = AD.leer(r)
    chk(set(x["secciones"]) == {"paquetes", "cache"} and "SONY: x: no cierra" in AD.texto(x), "alertas por sección")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
