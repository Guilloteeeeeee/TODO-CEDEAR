"""v1.5.127 (Guille 13/12/2026: «vamos por las 3 capas»): detector de reemplazos, cambios de más de 5 % contra el archivo y medición contra
Stock Analysis de las filas clave."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_filas as CF  # noqa: E402
from data import control_ventas as CV  # noqa: E402
from data import stockanalysis as SA  # noqa: E402
from data import yahoo_extra as YX  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


def fila(e, g, rot):
    t = e[g]
    return dict(zip(t["anios"], next(f for f in t["filas"] if f[0] == rot)[1]))


C = [pd.Timestamp("2025-12-31"), pd.Timestamp("2024-12-31")]
df = pd.DataFrame({C[0]: [100e9, 10e9, 8e9], C[1]: [90e9, 9e9, 7e9]}, index=["Operating Revenue", "Operating Income", "Net Income Common Stockholders"])
e = YX.analizar_estados({"income_stmt": df}, "USD")
chk(e["claves"]["resultados"] == {"Ingresos": "Operating Revenue", "Resultado operativo": "Operating Income",
                                  "Resultado neto": "Net Income Common Stockholders",
                                  "Resultado neto para accionistas comunes": "Net Income Common Stockholders"}, f"claves usadas: {e.get('claves')}")
chk("claves" not in e["resultados"], "las claves no van dentro de la tabla")

# capa 1: la bajada anterior usaba «Net Income»; ahora «Net Income Common Stockholders» → alerta
viejo = {"moneda": "USD", "claves": {"resultados": {"Resultado neto": "Net Income", "Ingresos": "Operating Revenue"}},
         "resultados": {"anios": [2025, 2024], "filas": [["Ingresos", [100e9, 90e9], "t"], ["Resultado neto", [8e9, 7e9], "t"],
                                                          ["Gastos operativos", [20e9, 19e9], "m"]]}}
al, cambiados, en_reemplazo = CF.capa1("XX", e, viejo, "08/12/2026")
al += CF.completar_faltantes("XX", e, viejo, "08/12/2026")
chk(any(a["tipo"] == "fila de Yahoo cambiada" and "«Net Income»" in a["detalle"] for a in al), f"capa 1 clave cambiada: {al}")
chk(fila(e, "resultados", "Gastos operativos") == {2025: 20e9, 2024: 19e9}, "capa 1: fila que dejó de venir → último dato bueno")
chk(any(a["tipo"] == "fila de Yahoo faltante" for a in al), "capa 1: alerta de fila faltante")
chk("dato anterior (08/12/2026)" in e["fuentes"]["Gastos operativos"][2025], "capa 1: fuente marcada")

# capa 2: resultado neto 2025 pasa de 8.000 a 9.000 millones (+12,5 %) → queda lo guardado + alerta
arch = {"anios": {"2025": {"moneda": "USD", "resultados": {"Ingresos": 100e9, "Resultado neto": 9e9, "Resultado operativo": 10.2e9,
                                                          "Gasto por intereses": 0.10e9}},
                  "2024": {"moneda": "USD", "fuente": "SEC", "resultados": {"Resultado neto": 1e9}}}}
e2 = {"moneda": "USD", "resultados": {"anios": [2025, 2024], "filas": [["Ingresos", [100e9, 90e9], "t"], ["Resultado neto", [8e9, 7e9], "t"],
                                                                       ["Resultado operativo", [10e9, 9e9], "t"],
                                                                       ["Gasto por intereses", [0.2e9, 0.1e9], "m"]]}}
reg2 = {}
al = CF.capa2("XX", e2, arch, reg2)
chk(fila(e2, "resultados", "Resultado neto")[2025] == 8e9 and any("Resultado neto 2025" in a["detalle"] and "queda Yahoo" in a["detalle"] for a in al)
    and reg2["XX|2025|Resultado neto"]["estado"] == CV.PENDIENTE, f"capa 2 (regla 14/12): queda Yahoo, pendiente de la SEC: {al}")
chk(fila(e2, "resultados", "Resultado operativo")[2025] == 10e9, "capa 2: cambio de 2 % no se toca")
chk(fila(e2, "resultados", "Gasto por intereses")[2025] == 0.2e9, "capa 2: cambio chico en plata (0,1 % de las ventas) no se avisa")
chk(fila(e2, "resultados", "Resultado neto")[2024] == 7e9, "capa 2: los años que vinieron de la SEC no se comparan")
chk(fila(e2, "resultados", "Ingresos")[2025] == 100e9, "capa 2: las ventas tienen su propio control")

# capa 3: medición
sa_est = {"moneda": "USD", "resultados": {"Resultado neto": {"anios": {2025: 8.1e9, 2024: 5e9}}},
          "flujo": {"Inversión en activos fijos (CAPEX)": {"anios": {2025: -2e9}}}}
e3 = {"moneda": "USD", "resultados": {"anios": [2025, 2024], "filas": [["Resultado neto", [8e9, 7e9], "t"]]},
      "flujo": {"anios": [2025], "filas": [["Inversión en activos fijos (CAPEX)", [-2.05e9], "m"]]}}
med = CF.capa3_medir("XX", e3, sa_est)
cmp_ = {(m["fila"], m["anio"]): m["coincide"] for m in med if "coincide" in m}
chk(cmp_ == {("Resultado neto", 2025): True, ("Resultado neto", 2024): False, ("Inversión en activos fijos (CAPEX)", 2025): True}, f"capa 3: {cmp_}")
chk(fila(e3, "resultados", "Resultado neto")[2024] == 7e9, "capa 3 no cambia datos")
r = CF.resumen_medicion(med)
chk(any(x.startswith("Resultado neto: 2 años comparados, 50 %") for x in r), f"resumen: {r}")
chk(CF.capa3_medir("XX", e3, {"moneda": "JPY"})[0]["nota"].startswith("Stock Analysis en JPY"), "capa 3: moneda distinta")

# lectura de las filas de Stock Analysis (tabla ya armada)
tabla = {"Operating Cash Flow": {"FY 2025": "7,408", "FY 2024": "6,805"}, "Operating Cash Flow Growth": {"FY 2025": "8.86%"},
         "Capital Expenditures": {"FY 2025": "-2,112"}, "Common Dividends Paid": {"FY 2025": "-8,779"}}
orig = SA._parse_page
SA._parse_page = lambda html, kw: tabla
try:
    f = SA.leer_filas_sa("<html>Financials in millions USD</html>", "flujo")
finally:
    SA._parse_page = orig
chk(f["Flujo de efectivo operativo"]["anios"] == {2025: 7408e6, 2024: 6805e6}, f"SA flujo operativo (sin «Growth»): {f.get('Flujo de efectivo operativo')}")
chk(f["Inversión en activos fijos (CAPEX)"]["anios"][2025] == -2112e6 and f["Dividendos pagados"]["anios"][2025] == -8779e6, f"SA capex y dividendos: {f}")

# ganancia por acción anual de Stock Analysis: se descarta si no cierra con resultado neto ÷ acciones (PBR: Yahoo dice reales y está en dólares)
est = {"moneda": "BRL", "resultados": {"anios": [2024], "filas": [("Resultado neto", [7.5e9], "t")]}}
h = YX.completar_por_accion_sa(est, {"country": "Brazil"}, {"moneda": "BRL", "anios": {2024: 2.84}, "acciones": {"anios": {2024: 12.9e9}}}, "PBR")
chk(YX._celda(est, "resultados", YX.EPS_ROT, 2024) is None and "descartado" in h[0], f"PBR descartado: {h}")
est = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Resultado neto", [13.1e9], "t")]}}
h = YX.completar_por_accion_sa(est, {"country": "United States"}, {"moneda": "USD", "anios": {2025: 3.04}, "acciones": {"anios": {2025: 4.31e9}}}, "KO")
chk(YX._celda(est, "resultados", YX.EPS_ROT, 2025) == 3.04, "KO cierra y se usa")

# estados que Yahoo rotula en reales pero vienen en dólares (VALE): se reconocen con Stock Analysis × tipo de cambio
est = {"moneda": "BRL", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Ingresos", [41.4e9, 38.403e9], "t")]}}
chk(YX.estados_en_dolares(est, {"ingresos": {"anios": {2025: 213.595e9}}}, 0.1798), "VALE: estados en dólares aunque diga BRL")
chk(not YX.estados_en_dolares({"moneda": "JPY", "resultados": {"anios": [2025], "filas": [("Ingresos", [48e12], "t")]}},
                              {"ingresos": {"anios": {2025: 48.1e12}}}, 0.0065), "Toyota: estados en yenes de verdad")
chk(YX._sa_a_dolares({"anios": {2025: 100.0}, "ttm": 10.0}, 0.2) == {"anios": {2025: 20.0}, "ttm": 2.0}, "Stock Analysis pasado a dólares")
chk(YX.completar_eps_ttm(est, {"trailingEps": 0.16, "financialCurrency": "BRL"}, forzar_usd=True)
    and YX._celda(est, "resultados", YX.EPS_ROT, "2026 (TTM)") == 0.16, "VALE: ganancia de 12 meses del resumen de Yahoo (dólares)")
from data import control_ventas as CV  # noqa: E402
e = {"moneda": "BRL", "resultados": {"anios": [2025], "filas": [("Ingresos", [38.403e9], "t")]}}
reg = {"VALE|2025|Ingresos": {"ticker": "VALE", "anio": 2025, "moneda": "BRL", "yahoo": 38.403e9, "sa": 213.595e9, "estado": CV.PENDIENTE}}
CV.revisar("VALE", e, {"anios": {"2025": {"moneda": "BRL", "resultados": {"Ingresos": 213.595e9}}}}, {"anios": {2025: 213.595e9 * 0.18}}, "BRL", reg)
chk(fila(e, "resultados", "Ingresos")[2025] == 38.403e9 and not reg, "VALE: el parche viejo en reales se cierra y queda Yahoo")

# correcciones a mano del archivo (NIO 2021, XRX 2018), aunque no exista el registro de parches
reg = CV.leer("/no/existe.json")
arch = {"NIO": {"anios": {"2021": {"moneda": "CNY", "resultados": {"Ingresos": 58e6}}}}}
chk(CV.aplicar_al_archivo(arch, reg) == 1 and arch["NIO"]["anios"]["2021"]["resultados"]["Ingresos"] == 36136e6, "NIO 2021 corregido a 36.136 millones")
# acciones de 12 meses cuando Stock Analysis no tiene columna de 12 meses (año fiscal recién cerrado: ADBE)
est = {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2026, 2025], "filas": [("Resultado neto", [None, 7e9, 6e9], "t")]}}
YX.completar_por_accion_sa(est, {"country": "United States"}, {"moneda": "USD", "anios": {}, "acciones": {"anios": {2026: 430e6, 2025: 445e6}}},
                           "ADBE", usd_por_unidad=1.0)
chk(YX._celda(est, "resultados", YX.ACC_ROT, "2026 (TTM)") == 430e6, "ADBE: acciones de 12 meses = último año fiscal")

# regla del 14/12 — Yahoo cambió el nombre del dato (clave distinta de la bajada anterior) → Stock Analysis hasta la SEC
nuevo = {"moneda": "USD", "claves": {"flujo": {"Flujo de efectivo operativo": "Cash Flow From Continuing Operating Activities"}},
         "flujo": {"anios": [2025], "filas": [["Flujo de efectivo operativo", [5e9], "t"]]}}
ant = {"claves": {"flujo": {"Flujo de efectivo operativo": "Operating Cash Flow"}}, "flujo": {"anios": [2025], "filas": [["Flujo de efectivo operativo", [7e9], "t"]]}}
al, camb, reemp = CF.capa1("YY", nuevo, ant)
reg3 = {}
al += CF.capa2("YY", nuevo, {"anios": {"2025": {"moneda": "USD", "flujo": {"Flujo de efectivo operativo": 7e9}}}}, reg3,
               {"moneda": "USD", "flujo": {"Flujo de efectivo operativo": {"anios": {2025: 7.05e9}}}}, camb, reemp)
chk(fila(nuevo, "flujo", "Flujo de efectivo operativo")[2025] == 7.05e9 and reg3["YY|2025|Flujo de efectivo operativo"]["estado"] == CV.PENDIENTE,
    f"nombre cambiado → Stock Analysis hasta la SEC: {reg3}")
# la SEC resuelve una fila que no es ventas (flujo operativo)
CV.resolver_con_sec("YY", {"2025": {"moneda": "USD", "flujo": {"Flujo de efectivo operativo": 7.0e9}}}, reg3, hoy="15/12/2026")
chk(reg3["YY|2025|Flujo de efectivo operativo"]["valor_final"] == 7.05e9 and "Stock Analysis (confirmado" in reg3["YY|2025|Flujo de efectivo operativo"]["estado"],
    "la SEC confirma a Stock Analysis en el flujo operativo")
# fila que la SEC no informa (Caja): queda Yahoo y se marca para revisar a mano
e4 = {"moneda": "USD", "balance": {"anios": [2025], "filas": [["Caja e inversiones de corto plazo", [20e9], "t"]]}}
reg4 = {}
al = CF.capa2("ZZ", e4, {"anios": {"2025": {"moneda": "USD", "balance": {"Caja e inversiones de corto plazo": 10e9}}}}, reg4)
chk(fila(e4, "balance", "Caja e inversiones de corto plazo")[2025] == 20e9 and reg4["ZZ|2025|Caja e inversiones de corto plazo"]["estado"] == CV.MANUAL
    and "revisar a mano" in al[0]["tipo"], f"caja: queda Yahoo, revisar a mano: {al}")
# la SEC confirma lo guardado
reg5 = {"QQ|2025|Resultado neto": {"ticker": "QQ", "anio": 2025, "fila": "Resultado neto", "moneda": "USD", "guardado": 9e9, "yahoo": 8e9, "sa": None,
                                   "estado": CV.PENDIENTE}}
CV.resolver_con_sec("QQ", {"2025": {"moneda": "USD", "resultados": {"Resultado neto": 9.01e9}}}, reg5)
chk(reg5["QQ|2025|Resultado neto"]["valor_final"] == 9e9 and "guardado" in reg5["QQ|2025|Resultado neto"]["estado"], "la SEC confirma lo guardado")

# blindaje de la ganancia por acción (Guille 14/12)
def _est(neto, comun=None):
    filas = [("Resultado neto", [neto], "t")]
    if comun is not None:
        filas.append(("Resultado neto para accionistas comunes", [comun], "m"))
    return {"moneda": "USD", "resultados": {"anios": [2025], "filas": filas}}
# Occidental: 1,61 por acción común; el resultado total da 2,33 pero el de los comunes cierra → entra sin marca
e = _est(2.33e9 * 1.0e9 / 1.0e9, comun=1.61e9)
h = YX.completar_por_accion_sa(e, {"country": "United States"}, {"moneda": "USD", "anios": {2025: 1.61}, "acciones": {"anios": {2025: 1.0e9}}}, "OXY", 1.0)
chk(YX._celda(e, "resultados", YX.EPS_ROT, 2025) == 1.61 and h == ["2025"], f"OXY: cierra con el resultado de los comunes: {h}")
# ganancia chica: −0,02 contra −0,018 → diferencia de centavos, entra
e = _est(-18e6)
YX.completar_por_accion_sa(e, {"country": "United States"}, {"moneda": "USD", "anios": {2025: -0.02}, "acciones": {"anios": {2025: 1.0e9}}}, "CRWD", 1.0)
chk(YX._celda(e, "resultados", YX.EPS_ROT, 2025) == -0.02, "CRWD: diferencia de centavos, entra")
# GM: 3,27 contra 2,77 → entra a confirmar con la SEC
e = _est(2.77e9)
h = YX.completar_por_accion_sa(e, {"country": "United States"}, {"moneda": "USD", "anios": {2025: 3.27}, "acciones": {"anios": {2025: 1.0e9}}}, "GM", 1.0)
chk(YX._celda(e, "resultados", YX.EPS_ROT, 2025) == 3.27 and "a confirmar" in h[0] and "a confirmar con la SEC" in e["fuentes"][YX.EPS_ROT][2025],
    f"GM: entra a confirmar: {h}")

# EBITDA de la app = resultado operativo + depreciación y amortización (Coca-Cola 2025)
d = {"resultados": {"anios": [2025], "filas": [("Resultado operativo", [14.911e9], "t"), ("EBITDA", [18.483e9], "m")]},
     "flujo": {"anios": [2025], "filas": [("Depreciación y amortización", [1.050e9], "m")]}}
YX.ebitda_propio(d)
chk(fila(d, "resultados", "EBITDA")[2025] == 15.961e9 and d["claves"]["resultados"]["EBITDA"] == "cuenta de la app", "KO: EBITDA 15.961")
arch = {"KO": {"anios": {"2022": {"resultados": {"Resultado operativo": 12.04e9, "EBITDA": 13.38e9}, "flujo": {"Depreciación y amortización": 1.26e9}}}}}
chk(CF.ebitda_en_archivo(arch) == 1 and arch["KO"]["anios"]["2022"]["resultados"]["EBITDA"] == 13.30e9, "archivo: EBITDA rehecho con la cuenta de la app")

# valuación: EV/EBITDA con el mismo EBITDA (Coca-Cola, 4 trimestres que suman 15.961)
import pandas as pd
from data import fetcher as FE
cols = [pd.Timestamp(f"2025-{m:02d}-28") for m in (12, 9, 6, 3)]
class _TK:
    quarterly_income_stmt = pd.DataFrame([[3.7e9, 3.8e9, 3.6e9, 3.811e9]], index=["Operating Income"], columns=cols)
    quarterly_cashflow = pd.DataFrame([[0.26e9, 0.26e9, 0.26e9, 0.27e9]], index=["Depreciation And Amortization"], columns=cols)
r = {"market_cap": 300e9, "ev_ebitda_actual": 20.0}
FE._ev_ebitda_app(r, {"totalDebt": 45e9, "totalCash": 15e9}, FE._ebitda_app_12m(_TK()))
chk(abs(r["ebitda_12m"] - 15.961e9) < 1 and abs(r["ev_ebitda_actual"] - round(330e9 / 15.961e9, 3)) < 1e-9 and "cuenta de la app" in r["ev_ebitda_fuente"],
    f"EV/EBITDA con el EBITDA de la app: {r}")
r = {"market_cap": 300e9, "ev_ebitda_actual": 20.0}
FE._ev_ebitda_app(r, {}, None)
chk(r["ev_ebitda_actual"] == 20.0 and r["ev_ebitda_fuente"].startswith("Yahoo"), "sin trimestres: queda Yahoo, marcado")
inc = pd.DataFrame([[14.911e9]], index=["Operating Income"], columns=[pd.Timestamp("2025-12-31")])
cf = pd.DataFrame([[-1.05e9]], index=["Depreciation And Amortization"], columns=[pd.Timestamp("2025-12-31")])
chk(FE._ebitda_app(inc, cf, pd.Timestamp("2025-12-31")) == 15.961e9, "año: resultado operativo + depreciación del flujo")

# medición de la opción C: «as reported» de Yahoo contra la SEC (Coca-Cola 2025: 13.762 oficial, 14.911 el que usamos hoy)
reg = {"anios": {"2025": {"moneda": "USD", "resultados": {"Resultado operativo": 14.911e9, "Resultado operativo oficial": 13.762e9}},
                 "2024": {"moneda": "USD", "resultados": {"Resultado operativo": 12.0e9}}}}
sec = {"2025": {"moneda": "USD", "resultados": {"Resultado operativo": 13.762e9}}, "2024": {"moneda": "USD", "resultados": {"Resultado operativo": 9.992e9}}}
m = CF.medir_oficial(sec, reg)
chk(m == [("2024", None, 12.0e9, 9.992e9, None, False), ("2025", 13.762e9, 14.911e9, 13.762e9, True, False)], f"medición oficial: {m}")
txt = "\n".join(CF.texto_oficial({"KO": m}, ["SIEGY"]))
chk("coincide con la SEC en 1 (100 %)" in txt and "SIEGY" in txt, "resumen de la medición oficial")
chk("Resultado operativo oficial" in [f[0] for f in YX.ESTADOS["resultados"][1]], "fila oficial en los estados (oculta)")

# bancos, opción A (Guille 15/12): ventas antes de provisiones = Stock Analysis + provisiones cuando Yahoo no cierra
reg = {"NU|2025|Ingresos": {"ticker": "NU", "anio": 2025, "fila": "Ingresos", "moneda": "USD", "estado": "Stock Analysis (viejo)", "valor_final": 6991.2e6}}
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [10627e6], "t")]}}
al = CV.revisar("NU", e, {}, {"anios": {2025: 6991.2e6}}, "USD", reg, hoy="15/12/2026", sa_provisiones={"anios": {2025: -4204.9e6}})
chk(abs(fila(e, "resultados", "Ingresos")[2025] - 11196.1e6) < 1 and reg["NU|2025|Ingresos"].get("banco") and len(al) == 1,
    f"NU: ventas antes de provisiones 11.196,1: {fila(e, 'resultados', 'Ingresos')} {al}")
reg2 = {}
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [113097e6], "t")]}}
al = CV.revisar("BAC", e, {}, {"anios": {2025: 107422e6}}, "USD", reg2, sa_provisiones={"anios": {2025: 5675e6}})
chk(fila(e, "resultados", "Ingresos")[2025] == 113097e6 and not reg2 and not al, "BAC: Yahoo cierra con Stock Analysis + provisiones, queda Yahoo")

# flujo libre coherente en la misma columna (HON 12 meses: 1.520 de Yahoo contra 1.947 − 980 = 967)
d = {"flujo": {"anios": ["2026 (TTM)", 2025], "filas": [("Flujo de efectivo operativo", [1947e6, 6408e6], "t"),
     ("Inversión en activos fijos (CAPEX)", [-980e6, -986e6], "m"), ("Flujo de efectivo libre", [1520e6, 5422e6], "t")]}}
h = YX.fcf_coherente(d)
chk(h == ["2026 (TTM)"] and fila(d, "flujo", "Flujo de efectivo libre")["2026 (TTM)"] == 967e6 and fila(d, "flujo", "Flujo de efectivo libre")[2025] == 5422e6,
    f"HON: flujo libre de 12 meses = 967: {h}")

# valuación: hoy y la mediana con la misma cuenta; la ficha muestra los años que armaron la mediana (Guille 15/12)
r = {"market_cap": 72.28e9, "p_fcf_actual": 50.0}
FE._pfcf_app(r, 967e6)
chk(r["p_fcf_actual"] == round(72.28e9 / 967e6, 2) and "operativo − CAPEX" in r["p_fcf_fuente"], f"P/FCF de hoy con flujo libre de la app: {r}")
r = {"market_cap": 10e9, "p_fcf_actual": 50.0}
FE._pfcf_app(r, -5e8)
chk(r["p_fcf_actual"] is None, "flujo libre negativo: sin P/FCF")
cf = pd.DataFrame([[6408e6, 6097e6], [-986e6, -871e6], [9999e6, 9999e6]], index=["Operating Cash Flow", "Capital Expenditure", "Free Cash Flow"],
                  columns=[pd.Timestamp("2025-12-31"), pd.Timestamp("2024-12-31")])
bal = pd.DataFrame([[600e6, 600e6]], index=["Ordinary Shares Number"], columns=cf.columns)
hist = pd.DataFrame({"Close": [200.0, 180.0]}, index=pd.to_datetime(["2025-12-30", "2024-12-30"]))
an = {}
FE._calc_pfcf_history(cf, bal, hist, 600e6, {}, anios=an)
chk(set(an) <= {"2025", "2024"} and (not an or abs(an.get("2025", 0) - round(200 / (5422e6 / 600e6), 2)) < 0.05), f"años de la mediana con operativo − CAPEX: {an}")
from ui import ficha as FI
sa = {"per": {"2025": 30.0}, "ev_ebitda": {"2025": 15.0}}
fila_c = {"fuentes": {"per": "Stock Analysis", "ev_ebitda": "Yahoo"}, "historia_anual": {"ev_ebitda": {"2025": 12.0, "2024": 11.0}}}
chk(FI.anuales_coherentes(fila_c, sa) == {"per": {2025: 30.0}, "ev_ebitda": {2025: 12.0, 2024: 11.0}}, "ficha: años de la misma fuente que la mediana")
# 22/12/2026: el año venía como texto en el cache y como número en multiplos_anuales.json: la solapa Valuación (y las que siguen) se cortaba en 261 empresas
import json as _js
from data import multiplos_anuales as _MA
_an, _mal = _MA.cargar()[0], []
for _r in _js.load(open("data/cache_datos.json", encoding="utf-8"))["data"]:
    try:
        FI.tab_valuacion(_r, {}, anuales=_an.get(_r["ticker"]))
    except Exception as _e:  # noqa: BLE001
        _mal.append((_r["ticker"], str(_e)))
chk(not _mal, f"la solapa Valuación se dibuja en todas las empresas: {_mal[:3]}")

# prueba de la valuación EV/EBITDA propia (Guille 15/12): mide, no cambia datos
import datetime as _dtt
from data import medicion_ev as ME


def _f(val, ini, fin, form="10-K", filed="2026-02-01"):
    d = {"val": val, "end": fin, "form": form, "filed": filed}
    if ini:
        d["start"] = ini
    return d


def _flujo(vals):
    return [_f(v, f"{a}-01-01", f"{a}-12-31", filed=f"{a + 1}-02-01") for a, v in vals.items()]


def _inst(vals):
    return [_f(v, None, f"{a}-12-31", filed=f"{a + 1}-02-01") for a, v in vals.items()]


anios = range(2016, 2026)
facts = {"facts": {"us-gaap": {
    "DepreciationDepletionAndAmortization": {"units": {"USD": _flujo({a: 1000 + a for a in anios})}},
    "OperatingIncomeLoss": {"units": {"USD": _flujo({a: 5000 for a in anios})}},
    "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": _inst({a: 300 for a in anios})}},
    "ShortTermInvestments": {"units": {"USD": _inst({a: 200 for a in anios})}},
    "LongTermDebt": {"units": {"USD": _inst({a: 4000 for a in anios})}},
    "FinanceLeaseLiability": {"units": {"USD": _inst({a: 100 for a in anios if a >= 2019})}},
    "OperatingLeaseLiability": {"units": {"USD": _inst({a: 900 for a in anios if a >= 2019})}},
    "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": _flujo({a: 50 for a in anios})}},
    "MinorityInterest": {"units": {"USD": _inst({a: 700 for a in anios})}},
}}}
reg = {"anios": {str(a): {"moneda": "USD", "resultados": {"Resultado operativo": 5000, "Acciones promedio (diluidas)": 50},
                          "balance": {"Caja e inversiones de corto plazo": 500, "Deuda total": 4100, "Deuda por arrendamientos": 100},
                          "flujo": {"Depreciación y amortización": 1000 + a}} for a in (2022, 2023, 2024, 2025)}}
for a in (2018, 2019, 2020, 2021):
    reg["anios"][str(a)] = {"moneda": "USD", "fuente": "SEC", "resultados": {"Resultado operativo": 5000}}
m = ME.medir(facts, reg, mcap=7000, hoy=_dtt.date(2026, 12, 15))
chk(m["norma"] == "US GAAP" and m["depreciacion"]["coinciden"] == 4 and m["depreciacion"]["comun"] == 4, f"depreciación SEC = Yahoo: {m['depreciacion']}")
chk(m["caja"]["caja + inversiones de corto plazo"] == (4, 4) and m["caja"]["solo caja"] == (4, 0), f"caja: {m['caja']}")
chk(m["deuda"]["yahoo_incluye"] == "con alquileres financieros", f"deuda de Yahoo con alquileres financieros: {m['deuda']}")
chk(m["minoritaria"]["pct_cap"] == 10.0, f"minoritaria: {m['minoritaria']}")
chk(m["mediana"]["completos"] == list(range(2016, 2026)) and m["mediana"]["solo_yahoo"] == [2022, 2023, 2024, 2025], f"años completos: {m['mediana']}")
ifrs = {"facts": {"ifrs-full": {k: v for k, v in {
    "AdjustmentsForDepreciationAndAmortisationExpense": {"units": {"EUR": _flujo({a: 1000 + a for a in anios})}},
    "ProfitLossFromOperatingActivities": {"units": {"EUR": _flujo({a: 5000 for a in anios})}},
    "CashAndCashEquivalents": {"units": {"EUR": _inst({a: 500 for a in anios})}},
    "Borrowings": {"units": {"EUR": _inst({a: 4000 for a in anios})}},
    "LeaseLiabilities": {"units": {"EUR": _inst({a: 600 for a in anios if a >= 2019})}},
    "AdjustedWeightedAverageShares": {"units": {"shares": _flujo({a: 50 for a in anios})}},
    "Assets": {"units": {"EUR": _inst({a: 1 for a in anios})}}}.items()}}}
reg2 = {"anios": {str(a): {"moneda": "EUR", "resultados": {"Resultado operativo": 5000, "Acciones promedio (diluidas)": 50},
                           "balance": {"Caja e inversiones de corto plazo": 500, "Deuda total": 4600},
                           "flujo": {"Depreciación y amortización": 1000 + a}} for a in (2022, 2023, 2024, 2025)}}
m2 = ME.medir(ifrs, reg2, hoy=_dtt.date(2026, 12, 15))
chk(m2["norma"] == "IFRS" and m2["deuda"]["yahoo_incluye"] == "con todos los alquileres", f"IFRS con alquileres: {m2['deuda']}")
chk(m2["mediana"]["completos"] and min(m2["mediana"]["completos"]) >= 2019, f"IFRS sin años anteriores a 2019: {m2['mediana']}")
chk(any("Prueba de la valuación EV/EBITDA" in x for x in ME.texto({"AAA": m, "BBB": m2}, {"AAA"})), "texto de la prueba")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
