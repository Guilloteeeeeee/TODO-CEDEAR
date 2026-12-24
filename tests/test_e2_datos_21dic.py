"""Errores de datos y de lectura encontrados en la revisión del control E2 (21/12/2026, Guille: «lo datístico resolvelo vos»):
medianas de P/E, P/FCF y P/B de la app por capitalización (SNDK, AKO-B, KEP), sin P/E estimado con pérdida (AAL, INTC, MSTR…),
SEC cuando Yahoo está atrasado un trimestre (NVDA, MU) y el registro de los 58 «mantener»."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_e2 as E2  # noqa: E402
from data import ev_ebitda as EV  # noqa: E402
from data import fetcher as F  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


# ------------------------------------------------------------------ medianas por capitalización (split 8 a 1 sin ajustar en el balance)
fin = pd.Timestamp("2026-06-30")
idx = pd.date_range("2020-01-31", "2026-12-31", freq="ME")
hist = pd.DataFrame({"Close": [5.0] * len(idx)}, index=idx)          # precio ya ajustado por el split (Yahoo)


class TK:
    def history(self, **_):
        return hist
    quarterly_balance_sheet = pd.DataFrame({pd.Timestamp("2026-09-30"): [100.0]}, index=["Ordinary Shares Number"])


balance0 = pd.DataFrame({fin: [100.0, 1000.0]}, index=["Ordinary Shares Number", "Stockholders Equity"])   # acciones antes del split
income0 = pd.DataFrame({fin: [200.0]}, index=["Net Income Common Stockholders"])
cashflow0 = pd.DataFrame({fin: [300.0, -50.0]}, index=["Operating Cash Flow", "Capital Expenditure"])
res = {"market_cap": 8000.0, "precio_actual": 10.0}                   # 800 acciones después del split × 10
m = F._medianas_por_capitalizacion(TK(), res, {}, income0, balance0, cashflow0)
# k = 8000 ÷ (10 × 100) = 8; capitalización al cierre = 5 × 100 × 8 = 4.000
chk(m["per"] == {"2026": 20.0}, f"P/E del año = 4.000 ÷ 200 = 20 (la cuenta vieja daba 5 ÷ 2 = 2,5) ({m['per']})")
chk(m["p_fcf"] == {"2026": 16.0}, f"P/FCF = 4.000 ÷ (300 − 50) = 16 ({m['p_fcf']})")
chk(m["p_b"] == {"2026": 4.0}, f"P/B = 4.000 ÷ 1.000 = 4 ({m['p_b']})")
m2 = F._medianas_por_capitalizacion(TK(), {"market_cap": None}, {}, income0, balance0, cashflow0)
chk(m2 == {"per": {}, "p_fcf": {}, "p_b": {}}, "sin capitalización: sin medianas")
inc_perd = pd.DataFrame({fin: [-50.0]}, index=["Net Income Common Stockholders"])
chk(F._medianas_por_capitalizacion(TK(), res, {}, inc_perd, balance0, cashflow0)["per"] == {}, "año con pérdida: sin P/E de ese año")

# ------------------------------------------------------------------ sin P/E estimado con pérdida
src = open(os.path.join(os.path.dirname(F.__file__), "fetcher.py"), encoding="utf-8").read()
chk('info.get("forwardPE")' not in src, "el P/E de hoy ya no cae en el estimado de los analistas (forwardPE)")
chk('result["per_actual"] = _safe_float(info.get("trailingPE")' in src, "P/E de hoy = solo el de los últimos 12 meses")

# ------------------------------------------------------------------ Yahoo atrasado un trimestre → los 12 meses de la SEC
cols = [pd.Timestamp(x) for x in ("2026-07-31", "2026-04-30", "2026-01-31", "2025-10-31")]
qi = pd.DataFrame([[60.0, 50.0, 40.0, 30.0]], index=["Total Operating Income As Reported"], columns=cols)
sec = {"ttm_oficial": {"valor": 239.0, "fin": "2026-10-25"}}
v, f = EV._op_12m("oficial", qi, EV._trimestres(qi), sec)
chk(v == 239.0 and "sin el último trimestre" in f, f"SEC con 12 meses más nuevos que el último trimestre de Yahoo ({v}, {f})")
v, f = EV._op_12m("oficial", qi, EV._trimestres(qi), {"ttm_oficial": {"valor": 239.0, "fin": "2026-08-01"}})
chk(v == 180.0 and f == "Yahoo", "SEC del mismo trimestre: quedan los 4 trimestres de Yahoo")
v, f = EV._op_12m("yahoo", qi.rename(index={"Total Operating Income As Reported": "Operating Income"}), EV._trimestres(qi), sec)
chk(f == "Yahoo", "familia Yahoo: no se mezcla con el oficial de la SEC")

# ------------------------------------------------------------------ el control no mira medianas que el motor no usa (menos de 3 años)
SC = {"G": {"metrics": {"per": 1.0}}}
fila = {"ticker": "ZZZ", "grupo_valuacion": "G", "per_actual": 10.0, "per_mediana": 40.0, "anios_historia": {"per": 2}}
chk(E2.controlar([fila], {}, SC) == [], "mediana de 2 años (el motor usa la referencia de respaldo): sin caso E2")
chk(len(E2.controlar([dict(fila, anios_historia={"per": 3})], {}, SC)) == 1, "mediana de 3 años: sí se controla")

# ------------------------------------------------------------------ registro de la revisión
r = E2.leer()
dec = [(t, mm, d) for t, x in r["decisiones"].items() for mm, d in x.items()]
_mant = [d for _, _, d in dec if d["decision"] == "mantener" and d["fecha"] == "2026-12-21"]     # 22/12/2026: además hay exclusiones por la regla de Guille (test_v15127_paquete.py)
chk(len(_mant) == 52, f"52 «mantener» del 21/12 (53 menos Embraer, corregido el 23/12) ({len(_mant)})")
chk(E2.vigente("MU", "per", "2027-06-20", r) and not E2.vigente("MU", "per", "2027-06-22", r), "duran 6 meses (hasta el 21/06/2027)")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
