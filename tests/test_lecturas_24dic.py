"""24/12/2026: errores de lectura corregidos al controlar el nivel de cada dato (no solo su relación con la mediana).
1) SEC: Eni usa un rótulo de la norma de EE.UU. para otra cosa; Embraer trae el saldo del 1.º de enero; Ternium cargó 1.950 por 1,95.
2) Petrobras: los estados vienen en dólares aunque Yahoo diga reales. 3) Netflix y Baidu: la depreciación de Yahoo trae las series adentro.
4) Fusiones: valor en bolsa con todas las acciones aunque Yahoo todavía no las cuente."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd  # noqa: E402

from data import capitalizacion as CAP, ev_ebitda as EV, moneda as M, sec as SEC, yahoo_limpio as YL  # noqa: E402

ok = mal = 0


def chk(c, txt):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", txt)


def f(end, val, filed, accn, start=None, form="20-F"):
    return {k: v for k, v in dict(end=end, val=val, filed=filed, accn=accn, start=start, form=form).items() if v is not None}


ene = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"EUR": [f("2017-12-31", 44e6, "2019-04-05", "A", "2017-01-01")]}}},
                 "ifrs-full": {"Assets": {"units": {"EUR": [f("2017-12-31", 114928e6, "2019-04-05", "A")]}},
                               "ProfitLossAttributableToOwnersOfParent": {"units": {"EUR": [f("2017-12-31", 3374e6, "2019-04-05", "A", "2017-01-01")]}}}}}
chk(SEC.anuales(ene, "Resultado neto")[2017][0] == 3374e6, "Eni 2017: 3.374 millones, no el rótulo de EE.UU. con 44")
usa = {"facts": {"us-gaap": {"Assets": {"units": {"USD": [f("2017-12-31", 5e9, "2018-02-05", "B", form="10-K")]}},
                             "NetIncomeLoss": {"units": {"USD": [f("2017-12-31", 7e8, "2018-02-05", "B", "2017-01-01", "10-K")]}}}}}
chk(SEC.anuales(usa, "Resultado neto")[2017][0] == 7e8, "una empresa de EE.UU. sigue leyendo us-gaap")
emb = {"facts": {"ifrs-full": {"Assets": {"units": {"USD": [f("2017-01-01", 1719.8e6, "2019-04-12", "C"), f("2017-12-31", 11936.2e6, "2018-03-23", "D"),
                                                           f("2017-12-31", 11974.6e6, "2019-04-12", "C")]}},
                               "ProfitLoss": {"units": {"USD": [f("2017-12-31", 264e6, "2018-03-23", "D", "2017-01-01")]}}}}}
chk(SEC.anuales(emb, "Activo total")[2017][0] == 11974.6e6, "Embraer 2017: el saldo del cierre, no el del 1.º de enero")
tx = {"facts": {"ifrs-full": {"DilutedEarningsLossPerShare": {"units": {"USD/shares": [
    f("2020-12-31", 0.40, "2022-03-30", "E", "2020-01-01"), f("2021-12-31", 1950.0, "2022-03-30", "E", "2021-01-01"),
    f("2020-12-31", 0.40, "2023-03-30", "G", "2020-01-01"), f("2021-12-31", 1.95, "2023-03-30", "G", "2021-01-01"), f("2021-12-31", 1.95, "2024-03-28", "H", "2021-01-01")]}}}}}
chk(SEC.anuales(tx, "Ganancia por acción (diluida)")[2021][0] == 1.95, "Ternium 2021: 1,95")
chk(2021 not in SEC.por_informe(tx).get("2022-03-30", {}) and SEC.por_informe(tx)["2022-03-30"][2020] == 0.40, "el informe con 1.950 no mide la base")
chk(SEC.errores_de_escala({"2024": {2022: 50.0, 2023: 60.0}, "2023": {2022: 1.0}}) == set(), "un split de 50 a 1 no es un error de escala")
chk(SEC.errores_de_escala({"2020": {2018: 787.6, 2017: 490.4}, "2021": {2018: 7.876, 2017: 4.904}}) == set(), "Rio Tinto: un informe entero en centavos no es un error")
anf = {"facts": {"us-gaap": {"Assets": {"units": {"USD": [f("2019-02-02", 2385.6e6, "2019-04-01", "J", form="10-K"), f("2019-02-03", 3557.7e6, "2020-03-31", "K", form="10-K"),
                                                         f("2019-02-02", 2385.6e6, "2020-03-31", "K", form="10-K")]}},
                             "NetIncomeLoss": {"units": {"USD": [f("2019-02-02", 7e7, "2019-04-01", "J", "2018-02-04", "10-K")]}}}}}
chk(SEC.anuales(anf, "Activo total")[2019][0] == 2385.6e6, "Abercrombie: el saldo del cierre (2 de febrero), no el del día siguiente")

for t, m, r in (("PBR", "BRL", "USD"), ("VALE", "BRL", "USD"), ("EMBJ", "BRL", "USD"), ("ITUB", "BRL", "BRL"), ("TM", "JPY", "JPY")):
    chk(M.moneda_estados(t, m) == r, f"{t}: moneda de los estados {r}")
ctx = M.decidir_contexto({"symbol": "PBR", "currency": "USD", "financialCurrency": "BRL", "country": "Brazil"}, 16.0, 1.05e11, 9.2e10,
                         descargar=lambda *a, **k: None)
chk(ctx["fin_cur"] == "USD" and ctx["fxr"] == 1.0 and not ctx["fx_anio"], f"Petrobras no se convierte: {ctx}")

c = pd.to_datetime(["2025-12-31", "2024-12-31"])
df = pd.DataFrame([[1e10] * 2, [1.6756e10, 1.563e10]], index=["Operating Cash Flow", "Depreciation And Amortization"], columns=c)
s = {"depreciacion": {"us-gaap:DepreciationDepletionAndAmortization": {"2025": [333.4e6, "USD"], "2024": [328.9e6, "USD"]}},
     "ttm_depreciacion": {"us-gaap:DepreciationDepletionAndAmortization": {"valor": 392.2e6}}}
x = YL.sin_contenidos("NFLX", "cashflow", df, s).loc["Depreciation And Amortization"].tolist()
chk(x == [333.4e6, 328.9e6], f"Netflix: la depreciación que informa a la SEC {x}")
chk(YL.sin_contenidos("NFLX", "quarterly_cashflow", df, s).loc["Depreciation And Amortization"].iloc[0] == 392.2e6 / 4, "trimestre: un cuarto de 12 meses")
chk(YL.sin_contenidos("KO", "cashflow", df, s) is df, "las demás no se tocan")
for t, concepto in YL.CONTENIDOS.items():
    d = ((EV.leer_sec().get(t) or {}).get("depreciacion") or {}).get(concepto) or {}
    chk(len(d) >= 4, f"{t}: la SEC trae su depreciación ({concepto})")

reg = json.load(open(CAP.RUTA_FUSIONES, encoding="utf-8"))
chk(CAP.acciones_despues("NG", reg) == 682.76e6 and not CAP.incluye("NG", CAP.fusion("NG", "2026-08-31", reg), 438.8e6, reg), "NovaGold: 682,8 millones de acciones")
chk(CAP.acciones_despues("KO", reg) is None, "sin fusión registrada")

from data import control_filas as CF  # noqa: E402
n = {"moneda": "CNY", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Resultado neto", [None, 33294e6], "m")]},
     "flujo": {"anios": ["2026 (TTM)", 2025], "filas": [("Inversión en activos fijos (CAPEX)", [None, -500e6], "m"), ("Dividendos pagados", [None, -900e6], "m")]}}
h = CF.completar_12m(n, {"moneda": "CNY", "resultados": {"Resultado neto": {"ttm": 9146e6, "anios": {2025: 33290e6}}},
                         "flujo": {"Inversión en activos fijos (CAPEX)": {"ttm": 610e6, "anios": {2025: 500e6}}, "Dividendos pagados": {"ttm": 700e6, "anios": {2025: 300e6}}}})
chk(n["resultados"]["filas"][0][1][0] == 9146e6 and n["flujo"]["filas"][0][1][0] == -610e6, f"12 meses vacíos: los de Stock Analysis, con el signo de Yahoo {n}")
chk(n["flujo"]["filas"][1][1][0] is None and len(h) == 2, "si el año no coincide, queda vacío")
n = {"moneda": "CNY", "flujo": {"anios": ["2026 (TTM)", 2025], "filas": [("Flujo de efectivo operativo", [40444e6, 18991e6], "m"), (CF.CAPEX, [None, -14184e6], "m"),
                                                                        ("Flujo de efectivo libre", [26260e6, 4807e6], "t")]}}
CF.completar_12m(n, {"moneda": "CNY", "flujo": {CF.CAPEX: {"ttm": -25557e6, "anios": {2025: -17394e6}}}})
chk(n["flujo"]["filas"][2][1][0] == 14887e6, f"JD: flujo libre con el CAPEX de los mismos 12 meses {n['flujo']['filas'][2][1][0]}")

n = {"moneda": "USD", "_dudoso": ["flujo", "resultados"], "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Resultado neto", [301e6, -779e6], "m"), ("Gasto por intereses", [1300e6, 313e6], "m")]},
     "flujo": {"anios": ["2026 (TTM)", 2025], "filas": [("Flujo de efectivo operativo", [2646e6, 560e6], "m"), ("Inversión en activos fijos (CAPEX)", [-330e6, -388e6], "m"),
                                                        ("Flujo de efectivo libre", [2316e6, 172e6], "m")]}}
sa_dd = {"moneda": "USD", "resultados": {"Resultado neto": {"ttm": 301e6, "anios": {}}, "Gasto por intereses": {"ttm": -199e6, "anios": {2025: -313e6}}},
         "flujo": {"Flujo de efectivo operativo": {"ttm": 903e6, "anios": {}}, "Inversión en activos fijos (CAPEX)": {"ttm": -336e6, "anios": {}}}}
import copy  # noqa: E402
n2 = copy.deepcopy(n)
CF.arbitrar_12m(n2, None)
chk(n2["flujo"]["filas"][0][1][0] is None and n2["flujo"]["filas"][2][1][0] is None, "DuPont sin Stock Analysis: vacío antes que mal")
CF.arbitrar_12m(n, sa_dd)
v = {f[0]: f[1][0] for f in n["flujo"]["filas"]}
chk(v["Flujo de efectivo operativo"] == 903e6 and v["Flujo de efectivo libre"] == 573e6 and "_dudoso" not in n, f"DuPont: flujo de 12 meses de Stock Analysis {v}")
chk(n["resultados"]["filas"][1][1][0] == 199e6, "los intereses, con el signo de la app")

# los datos publicados
b = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
chk((b["PBR"].get("ev_ebitda_actual") or 0) < 6, f"Petrobras: EV/EBITDA {b['PBR'].get('ev_ebitda_actual')}")
chk((b["NFLX"].get("ev_ebitda_actual") or 0) > 12, f"Netflix: EV/EBITDA {b['NFLX'].get('ev_ebitda_actual')}")
P = json.load(open("data/paquetes_yahoo.json", encoding="utf-8"))
P = P.get("datos") or P
fl = P["NFLX"]["estados"]["flujo"]
da = next(v for r, v, _ in fl["filas"] if r == "Depreciación y amortización")
chk(all(v is None or v < 1e9 for v in da), f"Netflix en la ficha: depreciación {da}")
print(f"OK {ok}  MAL {mal}")
sys.exit(1 if mal else 0)
