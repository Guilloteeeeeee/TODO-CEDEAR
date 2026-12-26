"""24/12/2026 — Errores corregidos en los estados financieros (Guille: «lo que se deba a errores corregilo directamente pero informame»):
las provisiones de los bancos sumadas dos veces a los ingresos, los 12 meses con otra definición que los años, la columna de 12 meses rota por una
escisión y las fichas que no se refrescaban nunca."""
import datetime as dt
import json
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", m)


from data import control_ventas as CV, stockanalysis as SA, yahoo_extra as YE  # noqa: E402

# 1) en los bancos la página trae primero «Revenues Before Loan Losses»: hay que leer «Revenue» y sumarle las provisiones una sola vez
html = "Financials in millions USD"
tabla = {"Revenues Before Loan Losses": {"TTM": 193000, "FY 2025": 182447}, "Provision for Loan Losses": {"TTM": 14500, "FY 2025": 14212},
         "Revenue": {"TTM": 178500, "FY 2025": 168235}, "Revenue Growth (YoY)": {"TTM": 3.1, "FY 2025": 2.9}}
ing = SA.leer_fila_anual(html, tabla, ("revenue", "total revenue"), ("growth",))
prov = SA.leer_fila_anual(html, tabla, ("provision for loan", "provision for credit"))
chk(ing["anios"][2025] == 168235e6 and ing["ttm"] == 178500e6, f"JPMorgan: la fila «Revenue» y no la de arriba ({ing})")
chk(abs(CV._sa_comparable(None, ing["anios"][2025], prov["anios"][2025]) - 182447e6) < 1, "Revenue + provisiones = ingresos antes de provisiones")
chk(CV._sa_comparable(None, 130907e6, -9256e6) == 121651e6, "provisiones liberadas (2021): se restan, como en el informe del banco")
chk(CV._provisiones({"ttm": 5.0, "anios": {2021: -9.0, 2022: 6.0}})["anios"][2021] == -9.0, "un año negativo entre positivos: se liberaron")
chk(CV._provisiones({"ttm": None, "anios": {2025: -4204.9}})["anios"][2025] == 4204.9, "todas negativas: es un costo (Nu)")
chk(SA.leer_fila_anual(html, {"Total Revenue": {"FY 2025": 5}}, ("revenue", "total revenue"), ("growth",))["anios"][2025] == 5e6, "«Total Revenue» también vale")
chk(SA.leer_fila_anual(html, {"Revenue Growth (YoY)": {"FY 2025": 5}}, ("revenue", "total revenue"), ("growth",)) == {}, "el crecimiento no es la fila de ventas")


# 2) los 12 meses, con la misma definición que el último año
def est(fy, ttm, fuente, moneda="USD"):
    return {"moneda": moneda, "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [("Ingresos", [ttm, fy, fy * 0.95], "t")]},
            "fuentes": {"Ingresos": {2025: fuente}} if fuente else {}}


def fila(e, nombre="Ingresos"):
    return next(x[1] for x in e["resultados"]["filas"] if x[0] == nombre)


e = est(75182e6, 48041e6, CV.BANCO, "BRL")
hizo = CV.doce_meses("BSBR", e, {"ttm": 47500e6}, "BRL", {"ttm": 28200e6})
chk(hizo and fila(e)[0] == 75700e6, f"Santander Brasil: 12 meses antes de provisiones, como el año ({fila(e)})")
chk("Yahoo daba" in json.dumps(e["fuentes"], ensure_ascii=False), "queda anotado de dónde sale y cuánto daba Yahoo")
e = est(100e6, 98e6, "")
chk(not CV.doce_meses("KO", e, {"ttm": 50e6}, "USD"), "si el año es de Yahoo, los 12 meses quedan con Yahoo")
e = est(100e6, 60e6, "Stock Analysis (corrección a mano)")
chk(not CV.doce_meses("X", e, {"ttm": 105e6}, "BRL"), "otra moneda: no se toca")
chk(CV.doce_meses("XP", e, {"ttm": 105e6}, "USD") and fila(e)[0] == 105e6, "corrección a mano desde Stock Analysis: los 12 meses también")
e = est(100e6, 104.5e6, "Stock Analysis (corrección a mano)")
chk(not CV.doce_meses("X", e, {"ttm": 105e6}, "USD"), "si ya coinciden (menos de 2 %), no se toca")
e = est(75182e6, 48041e6, CV.BANCO, "BRL")
chk(not CV.doce_meses("BSBR", e, {"ttm": 47500e6}, "BRL", None), "banco sin las provisiones de 12 meses: no se inventa")


e = est(11196e6, 20987e6, "corrección a mano")
e["_ventas"] = {"Total Revenue": (20987e6, 15775e6), "Operating Revenue": (14475e6, 10627e6), "utilidad bruta + costo de ventas": (None, None)}
chk(CV.doce_meses("NU", e, {"ttm": 9103e6, "anios": {2025: 6991e6}}, "USD") and fila(e)[0] == 14475e6, f"Nu: el renglón parecido al del año, no el bruto ({fila(e)})")
chk("_ventas" not in e, "las candidatas no quedan guardadas")
e = est(431846e6, None, "")
e["_ventas"] = {"Total Revenue": (None, 431846e6), "Operating Revenue": (450840e6, 431846e6), "utilidad bruta + costo de ventas": (450840e6, 431846e6)}
chk(CV.doce_meses("PDD", e, {}, "USD") and fila(e)[0] == 450840e6, "PDD: «Total Revenue» vino vacío en el último trimestre; va el renglón que da lo mismo en el año")
e = est(2124e6, None, "")
e["_ventas"] = {"Total Revenue": (None, 2124e6), "Operating Revenue": (2186e6, 1972e6), "utilidad bruta + costo de ventas": (2353e6, 2125e6)}
chk(CV.doce_meses("JOYY", e, {}, "USD") and fila(e)[0] == 2353e6, "JOYY: utilidad bruta + costo de ventas, que coincide con el año")
e = est(100e6, 300e6, "")
e["_ventas"] = {"Total Revenue": (300e6, 250e6)}
chk(CV.doce_meses("X", e, {}, "USD") and fila(e)[0] is None, "ninguna definición coincide con la del año: 12 meses vacíos")


def est_eps(eps, neto, acc):
    return {"moneda": "USD", "fuentes": {YE.EPS_ROT: {"2026 (TTM)": YE.FUENTE_EPS_RESUMEN}},
            "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Resultado neto", [neto, 1e6], "m"), (YE.EPS_ROT, [eps, 0.1], "eps"), (YE.ACC_ROT, [acc, acc], "acc")]}}


e = est_eps(0.23, -2760e6, 5018e6)
YE.eps_ttm_contra_resultado(e, {"ttm": -0.55, "moneda": "USD"})
chk(YE._celda(e, "resultados", YE.EPS_ROT, "2026 (TTM)") == -0.55, "SpaceX: con pérdida no puede haber ganancia por acción positiva")
e = est_eps(-0.26, -40.8e6, 333e6)
chk(YE.eps_ttm_contra_resultado(e, {"ttm": -0.27, "moneda": "USD"}) is None, "Rigetti: Yahoo y Stock Analysis coinciden, no se toca")
e = est_eps(3.41, 14.6e9, 4300e6)
chk(YE.eps_ttm_contra_resultado(e, {"ttm": 3.4, "moneda": "USD"}) is None, "Coca-Cola: cierra, no se toca")


# 3) la suma de 4 trimestres contra los 12 meses de Yahoo
def tri(ventas, extra=None):
    f = [pd.Timestamp("2026-09-30"), pd.Timestamp("2026-06-30"), pd.Timestamp("2026-03-31"), pd.Timestamp("2025-12-31")]
    d = {"Total Revenue": ventas}
    d.update(extra or {})
    return pd.DataFrame(d, index=f).T


def doce(v, extra=None, fecha="2026-09-30"):
    d = {"Total Revenue": [v]}
    d.update({k: [x] for k, x in (extra or {}).items()})
    return pd.DataFrame(d, index=[pd.Timestamp(fecha)]).T


s, f = YE._ttm_flujo(tri([9.8e9, 9.7e9, 9.2e9, 17.9e9]), doce(37.7e9))
chk(abs(float(s["Total Revenue"]) - 37.7e9) < 1, f"Honeywell: la suma (46,6) no es el año; van los 12 meses de Yahoo ({s.to_dict()})")
s, f = YE._ttm_flujo(tri([12e9, 12e9, 11.5e9, 11.5e9], {"Net Income": [3e9, 3e9, 2.5e9, None]}), doce(47.1e9, {"Net Income": 11.6e9}))
chk(abs(float(s["Total Revenue"]) - 47e9) < 1 and float(s["Net Income"]) == 11.6e9, "sin escisión: la suma de trimestres, completada con Yahoo donde falta un trimestre")
s, f = YE._ttm_flujo(tri([1.7e9, 1.6e9, 1.6e9, -2.5e9]), None)
chk(s is None, "DuPont: un trimestre con ventas negativas y sin los 12 meses de Yahoo = sin columna de 12 meses")
s, f = YE._ttm_flujo(tri([1.7e9, 1.6e9, 1.6e9, 1.5e9]), None)
chk(s is not None and abs(float(s["Total Revenue"]) - 6.4e9) < 1, "sin los 12 meses de Yahoo y con trimestres sanos: la suma")
s, f = YE._ttm_flujo(tri([10e9, 10e9, 10e9, 10e9]), doce(30e9, fecha="2026-03-31"))
chk(abs(float(s["Total Revenue"]) - 40e9) < 1, "los 12 meses de Yahoo son de otra fecha: no se mezclan")

# 3 bis) la SEC confirma las ventas del último año con otra fuente: los 12 meses la siguen (Altria: con y sin el impuesto al tabaco)
_mo = {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [["Ingresos", [20634e6, 20139e6, 24018e6], "t"]]},
       "ventas_12m": {"anio": 2025, "candidatas": [["Yahoo (Operating Revenue)", 23100e6, 23279e6], ["Stock Analysis", 20634e6, 20139e6]]}}
_reg = {"k": {"ticker": "MO", "anio": 2025, "fila": "Ingresos", "moneda": "USD", "estado": "Yahoo (confirmado por la SEC)", "valor_final": 23279e6, "resuelto": "24/12/2026"}}
CV.aplicar_resueltos({"MO": {"estados": _mo}}, _reg)
chk(fila(_mo)[:2] == [23100e6, 23279e6], f"Altria: el año confirmado por la SEC y los 12 meses de la misma fuente ({fila(_mo)})")
CV.aplicar_resueltos({"MO": {"estados": _mo}}, _reg)
chk(fila(_mo)[:2] == [23100e6, 23279e6], "aplicarlo dos veces da lo mismo")

# 4) las fichas se vuelven a bajar cuando tienen más de 25 días
src = open("bajar_fichas.py", encoding="utf-8").read()
chk("FRESCA_DIAS = 25" in src and "and fresca(datos[t])" in src and '"act": hoy.isoformat()' in src, "bajar_fichas.py: ficha vieja = se baja de nuevo")

# 5) los datos guardados: ingresos de los bancos = Stock Analysis antes de provisiones; nada sumado dos veces
P = json.load(open("data/paquetes_yahoo.json", encoding="utf-8"))["datos"]
REF = {"JPM": 182447, "C": 85229, "BAC": 113097, "WFC": None}


def ventas(t, anio):
    e = P[t]["estados"]
    return fila(e)[[str(a) for a in e["resultados"]["anios"]].index(str(anio))]


for t, v in REF.items():
    if v:
        chk(abs(ventas(t, 2025) / 1e6 / v - 1) < 0.03, f"{t} 2025: {ventas(t, 2025) / 1e6:,.0f} contra {v:,}")
saltos = []
for t, d in P.items():
    e = d.get("estados") or {}
    res = e.get("resultados") or {}
    f = next((x[1] for x in res.get("filas") or [] if x[0] == "Ingresos"), None)
    if f and len(f) > 1 and isinstance(res["anios"][0], str) and f[0] and f[1] and "provisiones" in str((e.get("fuentes") or {}).get("Ingresos")):
        if not 0.7 < f[0] / f[1] < 1.5:
            saltos.append((t, round(f[0] / f[1], 2)))
chk(not saltos, f"bancos: los 12 meses y el último año hablan de lo mismo ({saltos})")
_mo = P["MO"]["estados"]
_v = fila(_mo)
chk(0.95 < _v[0] / _v[1] < 1.05, f"Altria guardada: los 12 meses con la misma definición que 2025 ({_v[0] / 1e6:,.0f} y {_v[1] / 1e6:,.0f})")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
