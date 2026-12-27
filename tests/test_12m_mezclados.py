"""24/12/2026: la columna de 12 meses sin mezclar perímetros, fechas ni definiciones (Hecla, Vodafone, Altria, Trip.com, IFF, Walmart, Boeing)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd  # noqa: E402
from data import capitalizacion as CAP, control_e2 as E2, control_filas as CF, ev_ebitda as EV, stockanalysis as SA, yahoo_extra as YE, yahoo_limpio as YL  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", t)


Q = [pd.Timestamp(x) for x in ("2026-09-30", "2026-06-30", "2026-03-31", "2025-12-31")]
A = [pd.Timestamp("2025-12-31")]


def df(filas, cols):
    return pd.DataFrame({c: [v[i] for v in filas.values()] for i, c in enumerate(cols)}, index=list(filas)) * 1e6


# 1) Hecla vendió una mina: en el trimestre del cierre Yahoo deja las ventas como «año − 9 meses» (683) y el costo y la utilidad bruta como se presentaron (448).
#    La SEC da la razón a la suma: resultado antes de impuestos 731 y no 812
A25 = df({"Total Revenue": [1423], "Cost Of Revenue": [801], "Gross Profit": [622]}, A)
q = df({"Total Revenue": [395, 334, 411, 683, 316], "Cost Of Revenue": [195, 154, 158, 200, 174], "Gross Profit": [200, 180, 253, 248, 142], "Operating Expense": [39, 33, 25, 20, 30],
        "Operating Income": [161, 147, 228, 228, 112], "Net Income": [150, 118, -19, 134, 101], "Net Income Continuous Operations": [150, 140, 140, 137, 100],
        "Net Income Discontinuous Operations": [None, -22, -159, -3, 1], "Interest Expense": [3, 3, 4, 4, 4]}, Q + [pd.Timestamp("2025-09-30")])
y = df({"Total Revenue": [1823], "Cost Of Revenue": [864], "Gross Profit": [959], "Operating Expense": [109], "Operating Income": [850], "Net Income": [383],
        "Net Income Continuous Operations": [606], "Interest Expense": [15]}, Q[:1])
cr, q2 = YL.criterio_12m(q, y, A25)
chk(cr == "suma" and q2.loc["Total Revenue", Q[3]] == 448e6 and q.loc["Total Revenue", Q[3]] == 683e6, f"Hecla: la suma, con las ventas del cuarto trimestre arregladas ({cr})")
s, f = YE._ttm_flujo(q2, y, cr)
chk(abs(s["Total Revenue"] - 1588e6) < 1 and abs(s["Total Revenue"] - s["Cost Of Revenue"] - s["Gross Profit"]) < 1 and abs(s["Operating Income"] - 764e6) < 1, "Hecla: la columna cierra")
chk(abs(s["Interest Expense"] - 15e6) < 1, "los intereses, siempre de los 12 meses de Yahoo")
info = {}
e, fu, al = EV.doce_meses("yahoo", q, df({"Depreciation And Amortization": [39, 37, 34, 39]}, Q), None, None, {}, None, info, y, None, cr, "suma")
chk(abs(info["op"] - 764e6) < 1, f"Hecla: el EV/EBITDA con el mismo resultado operativo que la ficha ({fu})")
# Occidental vendió su química pero cerró el año ya sin ella: las ventas son las creíbles → los 12 meses de Yahoo (la SEC da 24.716 millones de ventas)
qo = df({"Total Revenue": [6567, 8065, 5230, 5112, 5519], "Cost Of Revenue": [3420, 3427, 3333, 912, 3597], "Gross Profit": [3147, 4638, 1897, 840, 1922],
         "Net Income Discontinuous Operations": [0, 10, 2900, 100, 0]}, Q + [pd.Timestamp("2025-09-30")])
yo = df({"Total Revenue": [24974], "Cost Of Revenue": [13754], "Gross Profit": [11220], "Operating Expense": [3899], "Operating Income": [7321]}, Q[:1])
chk(YL.criterio_12m(qo, yo, df({"Total Revenue": [21593], "Cost Of Revenue": [14050], "Gross Profit": [7543]}, A))[0] == "yahoo", "Occidental: los 12 meses de Yahoo")
# sin negocio vendido: Yahoo (año + acumulado − acumulado anterior), que no depende de los renglones que falten en un trimestre
qb0 = df({"Total Revenue": [100, 100, 100, 100], "Interest Expense": [35, 35, 35, 35], "Cost Of Revenue": [60] * 4, "Gross Profit": [40] * 4}, Q)
yb0 = df({"Total Revenue": [400], "Interest Expense": [298], "Cost Of Revenue": [240], "Gross Profit": [160], "Operating Expense": [60], "Operating Income": [100]}, Q[:1])
chk(YL.criterio_12m(qb0, yb0)[0] == "yahoo", "Barrick: los 12 meses de Yahoo")
chk(YL.criterio_12m(qb0, df({"Total Revenue": [400], "Cost Of Revenue": [240], "Gross Profit": [100]}, Q[:1]))[0] == "suma", "si la columna de Yahoo no cierra (GeoPark), la suma")
chk(YL.criterio_12m(qb0, df({"Total Revenue": [400], "Cost Of Revenue": [240], "Gross Profit": [160]}, [pd.Timestamp("2026-06-30")]))[0] == "suma", "de otra fecha, la suma")
chk(YL.criterio_12m(q, y, A25, "HON")[0] == "yahoo", "las que separaron un negocio grande: Yahoo")
# 2) Boeing: a un trimestre le falta el resultado operativo → los 12 meses de Yahoo antes que el oficial de la SEC con la venta de Jeppesen
qb = df({"Total Revenue": [24188, 24560, 22217, 23948], "Operating Income": [139, None, 446, -815]}, Q)
yb = df({"Total Revenue": [94913], "Operating Income": [-165], "Total Operating Income As Reported": [9735]}, Q[:1])
chk(EV._op_12m("yahoo", qb, Q, {"ttm_oficial": {"valor": 9735e6, "fin": "2026-09-30"}}, yb)[0] == -165e6, "Boeing: −165 y no 9.735")
# 3) Amazon: al flujo de caja le falta un trimestre en el medio: nunca se suman 4 columnas con un hueco
qc = df({"Operating Cash Flow": [42422, 26032, 54459, 35525], "Capital Expenditure": [-77259, -44203, -39522, -35095], "Free Cash Flow": [-34837, -18171, 14937, 430]},
        [pd.Timestamp(x) for x in ("2026-09-30", "2026-03-31", "2025-12-31", "2025-09-30")])
yc = df({"Operating Cash Flow": [168300], "Capital Expenditure": [-215192], "Free Cash Flow": [-46892]}, Q[:1])
chk(YL._cuatro(qc) == [] and YL.criterio_flujo(qc, yc, "suma") == "yahoo", "Amazon: van los 12 meses de Yahoo (−46.892; la SEC da lo mismo)")


class _Tk:
    ticker, quarterly_income_stmt, ttm_income_stmt, income_stmt = "AMZN", None, None, None
    quarterly_cashflow, ttm_cashflow, cashflow = qc, yc, None


from data import fetcher as FE  # noqa: E402
chk(FE._fcf_app_12m(_Tk()) is None and abs(FE._fcf_ttm_yahoo(_Tk()) + 46892e6) < 1, "el P/FCF tampoco suma con un hueco")
# 4) Vodafone: gastos de 12 meses menores que sus propias partes
an = df({"Total Revenue": [40461], "Gross Profit": [12733], "Selling General And Administration": [8990], "Operating Expense": [8990], "Operating Income": [3743]}, A)
tv = df({"Total Revenue": [42705], "Gross Profit": [13555], "Selling General And Administration": [9683], "Operating Expense": [6400], "Operating Income": [7155]}, Q[:1])
g = YL.gastos_completos(an, tv)
chk(abs(g.loc["Operating Income", Q[0]] - 3872e6) < 1 and tv.loc["Operating Income", Q[0]] == 7155e6, "Vodafone: 3.872 y no 7.155 (y no toca el original)")
ag = df({"Total Revenue": [100], "Gross Profit": [70], "Selling General And Administration": [40], "Operating Expense": [35], "Operating Income": [35]}, A)
chk(YL.gastos_completos(ag, tv) is tv, "GSK: en el año también pasa (otros ingresos operativos): no se toca")
# 5) Altria: ventas sin el impuesto al tabaco, como las demás
mo = df({"Total Revenue": [23279], "Operating Revenue": [23279], "Cost Of Revenue": [5597], "Gross Profit": [14542], "Excise Taxes": [3140]}, A)
chk(abs(YL.sin_impuesto_al_consumo(mo).loc["Total Revenue", A[0]] - 20139e6) < 1, "Altria: 20.139 y no 23.279")
pm = df({"Total Revenue": [40648], "Operating Revenue": [93859], "Cost Of Revenue": [13366], "Gross Profit": [27282], "Excise Taxes": [53211]}, A)
chk(YL.sin_impuesto_al_consumo(pm) is pm, "Philip Morris ya viene sin el impuesto")
# 6) Trip.com: Yahoo va por junio y Stock Analysis por septiembre: no se completa con otro período
est = {"moneda": "CNY", "fin_12m": "2026-06-30", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [["Resultado neto", [None, 33294e6], "t"]]}}
sa = {"moneda": "CNY", "fin_12m": "2026-09-30", "resultados": {"Resultado neto": {"ttm": 9146e6, "anios": {2025: 33294e6}}}}
CF.completar_12m(est, sa)
chk(est["resultados"]["filas"][0][1][0] is None, "Trip.com: vacío antes que con el resultado de otros 12 meses")
CF.completar_12m(est, dict(sa, fin_12m="2026-06-30"))
chk(est["resultados"]["filas"][0][1][0] == 9146e6, "con la misma fecha sí se completa")
# 7) Walmart: el resultado neto ÷ acciones y Stock Analysis dan 2,62 y el resumen de Yahoo 2,76
w = {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2026], "filas": [["Resultado neto", [20900e6, 1.0], "t"], ["Ganancia por acción (diluida)", [2.76, 2.73], "eps"],
                                                                             ["Acciones promedio (diluidas)", [8000e6, 8000e6], "n"]]},
     "fuentes": {"Ganancia por acción (diluida)": {"2026 (TTM)": YE.FUENTE_EPS_RESUMEN}}}
YE.eps_ttm_contra_resultado(w, {"ttm": 2.62, "moneda": "USD"})
chk(w["resultados"]["filas"][1][1][0] == 2.62, f"Walmart: dos contra uno ({w['resultados']['filas'][1][1]})")
# 7 bis) Nike (27/12/2026): Yahoo contesta 1,78 o 1,91 según el momento, cruzados entre la ganancia por acción y el P/E; vale la que confirma Stock Analysis
def _nike(v):
    return {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2026], "filas": [["Resultado neto", [3093e6, 3108e6], "t"], ["Ganancia por acción (diluida)", [v, 2.10], "eps"],
                                                                                    ["Acciones promedio (diluidas)", [1484e6, 1481e6], "n"]]},
            "fuentes": {"Ganancia por acción (diluida)": {"2026 (TTM)": YE.FUENTE_EPS_RESUMEN}}}
for info in ({"trailingEps": 1.78, "currentPrice": 33.29, "trailingPE": 17.42932}, {"trailingEps": 1.91, "currentPrice": 33.29, "trailingPE": 18.702248}):
    nk = _nike(1.78)
    YE.eps_ttm_contra_resultado(nk, {"ttm": 1.91, "moneda": "USD"}, info)
    chk(nk["resultados"]["filas"][1][1][0] == 1.91, f"Nike: 1,78 → 1,91 ({info['trailingEps']} y P/E {info['trailingPE']:.1f})")
nk = _nike(1.78)
YE.eps_ttm_contra_resultado(nk, {"ttm": 1.91, "moneda": "USD"}, {"trailingEps": 1.78, "currentPrice": 33.29, "trailingPE": 18.70})
chk(nk["resultados"]["filas"][1][1][0] == 1.78, "si las dos lecturas de Yahoo dicen lo mismo, no se toca")
# 8) Petrobras: presenta en dólares y Stock Analysis publica en reales: el P/E no se rehace mal
fila = {"ticker": "PBR", "moneda_estados": "USD", "per_actual": 4.3, "fuentes": {"per": "Stock Analysis"}}
x = {"mon": "BRL", "inc": {"Net Income to Common": {"hoy": 140421.0}}, "cap": {"hoy": 106e9}}
otras = [{"moneda_estados": "BRL", "moneda_nota": "Estados en BRL convertidos a USD (fx spot 0.177)."}]
chk(abs(E2.usd_de_sa(fila, x, otras) - 0.177) < 1e-9 and CAP.per_de_hoy(fila, x, otras) == (None, None), "Petrobras: 4,3 cierra; antes daba 0,7")
# 9) una empresa que quedó con su dato anterior no frena las decisiones de Guille en las demás
r = [{"ticker": "AAA", "revision_e2": None, "per_actual": 2.9, "precio_actual": 10.0, "moneda_estados": "USD", "fuentes": {"per": "Stock Analysis"}}]
reg = {"AAA": {"per": {"decision": "excluir", "fecha": "2026-12-22", "hasta": "2027-06-30"}}}
try:
    E2.aplicar(r, {}, hoy="2026-12-24", registro=reg)
    chk(True, "")
except TypeError as ex:
    chk(False, f"la fila trae revision_e2 vacío: {ex}")
# 10) Andina: la dirección de Stock Analysis lleva punto
chk(SA._simbolo("AKO-B") == "ako.b" and SA._simbolo("BRK.B") == "brk.b", "ako.b")

# 11) los datos guardados: en ninguna ficha los 12 meses dejan de cerrar si el año cierra
P = json.load(open("data/paquetes_yahoo.json", encoding="utf-8"))["datos"]
# 9) Eni: a dos trimestres les falta la utilidad bruta; no se completa con la de los 12 meses de Yahoo, que habla de otra cuenta (con lo vendido adentro)
s = pd.Series({"Total Revenue": 89379e6, "Cost Of Revenue": 78969e6, "Operating Expense": 4676e6, "Operating Income": 4671e6})
y = pd.Series({"Total Revenue": 95830e6, "Cost Of Revenue": 83258e6, "Gross Profit": 12442e6, "Operating Expense": 5205e6, "Operating Income": 7237e6,
               "Pretax Income": 10444e6, "Net Income": 7685e6})
r = YL.sin_mezclar(s, y)
chk(r["Gross Profit"] == 9347e6 and r["Cost Of Revenue"] == 78969e6, f"Eni: utilidad bruta = gastos + resultado operativo ({r['Gross Profit']})")
chk(r["Pretax Income"] != r["Pretax Income"] and r["Net Income"] == 7685e6, "Eni: antes de impuestos vacío (otra cuenta) y resultado neto completado")
y2 = y.copy()
y2["Cost Of Revenue"], y2["Operating Expense"], y2["Operating Income"], y2["Total Revenue"] = 78969e6, 4676e6, 4671e6, 89379e6
chk(YL.sin_mezclar(s, y2)["Pretax Income"] == 10444e6, "si las dos cuentas dicen lo mismo, lo que falta se completa con Yahoo")
chk(YL._bruta(df({"Cost Of Revenue": [19491], "Gross Profit": [None], "Operating Expense": [1323], "Operating Income": [-199]}, Q[3:]), Q[3]) == 20615e6,
    "Eni: costo + utilidad bruta del cuarto trimestre = 20.615")

# 10) DuPont: el CAPEX de Yahoo suma lo que pagó por otras empresas; va el que informa la empresa
f = df({"Operating Cash Flow": [845], "Capital Expenditure": [-2063], "Capital Expenditure Reported": [-302], "Free Cash Flow": [-1218]}, A)
g = YL.limpiar("cashflow", f, "DD")
chk(g.loc["Capital Expenditure", A[0]] == -302e6 and g.loc["Free Cash Flow", A[0]] == 543e6, "DuPont: CAPEX informado y flujo libre rehecho")
chk(YL.limpiar("cashflow", f, "GM").loc["Capital Expenditure", A[0]] == -2063e6, "en las demás no se toca (General Motors suma los autos que alquila)")

# 11) 12 meses según la SEC (DuPont: 560 + 1.042 − 473) y uso cuando las dos cuentas de Yahoo no coinciden
import datetime as dt  # noqa: E402
from data import control_ventas as CV, sec as SEC  # noqa: E402
vs = [("2025-01-01", "2025-12-31", 560e6, "2026-02-17"), ("2026-01-01", "2026-09-30", 1042e6, "2026-11-03"), ("2025-01-01", "2025-09-30", 1260e6, "2025-11-06"),
      ("2025-01-01", "2025-09-30", 473e6, "2026-11-03")]
r = SEC.doce_meses(vs, dt.date(2026, 9, 30))
chk(r["última presentación"] == 1129e6 and r["presentación original"] == 342e6, f"DuPont: 12 meses según la SEC ({r})")
e = {"moneda": "USD", "fin_12m": "2026-09-30", "_dudoso": ["flujo"], "flujo": {"anios": ["2026 (TTM)", 2025], "filas": [
    ("Flujo de efectivo operativo", [2646e6, 560e6], "m"), ("Inversión en activos fijos (CAPEX)", [-336e6, -333e6], "m"), ("Flujo de efectivo libre", [2310e6, 227e6], "m")]}}
h = CF.arbitrar_12m(e, None, sec=lambda fin: {"Flujo de efectivo operativo": (1129e6, {2025: 560e6}), "Inversión en activos fijos (CAPEX)": (336e6, {2025: 333e6})})
v = {x[0]: x[1][0] for x in e["flujo"]["filas"]}
chk(v == {"Flujo de efectivo operativo": 1129e6, "Inversión en activos fijos (CAPEX)": -336e6, "Flujo de efectivo libre": 793e6}, f"DuPont: flujo de la SEC ({v})")

# 12) Interactive Brokers: el total son los ingresos netos de intereses, no «por contratos», que es solo su parte de comisiones
u = lambda x: {"units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "val": x, "form": "10-K", "accn": "a", "filed": "2026-02-27"}]}}      # noqa: E731
F = {"facts": {"us-gaap": {"RevenueFromContractWithCustomerExcludingAssessedTax": u(2440e6), "RevenuesNetOfInterestExpense": u(6205e6)}}}
chk(SEC.anuales(F, "Ingresos")[2025][0] == 6205e6, "Interactive Brokers: 6.205 y no 2.440")

# 13) Blackstone 2022: la SEC no había coincidido con ninguno; ahora Yahoo trae el número de la SEC y se cierra. Una corrección con fuente manda siempre
est = {"moneda": "USD", "resultados": {"anios": [2022], "filas": [("Ingresos", [8517.7e6], "m")]}}
reg = {"BX|2022|Ingresos": {"ticker": "BX", "anio": 2022, "fila": "Ingresos", "moneda": "USD", "yahoo": 7132.6e6, "sa": 8016e6, "sec": 8517.7e6,
                            "estado": "Yahoo (la SEC no coincide con ninguno: revisar a mano)", "valor_final": 7132.6e6}}
CV.revisar("BX", est, None, {"anios": {2022: 8016e6}}, "USD", reg)
chk(est["resultados"]["filas"][0][1][0] == 8517.7e6 and reg["BX|2022|Ingresos"]["estado"] == "Yahoo (confirmado por la SEC)", "Blackstone 2022: 8.518 y no 7.133")
est = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [100e6], "m")]}}
reg = {"ZZ|2025|Ingresos": {"ticker": "ZZ", "anio": 2025, "fila": "Ingresos", "moneda": "USD", "estado": "corrección a mano (prueba)", "valor_final": 200e6}}
CV.revisar("ZZ", est, None, {"anios": {2025: 100e6}}, "USD", reg)
chk(est["resultados"]["filas"][0][1][0] == 200e6 and reg, "la corrección con fuente queda aunque Yahoo y Stock Analysis coincidan entre sí")

# 14) Keel: las correcciones de los 12 meses valen solo mientras la columna termine en esa fecha
c = {"k": {"ticker": "KEEL", "anio": "2026 (TTM)", "fila": "Resultado neto", "moneda": "USD", "valor_final": -458e6, "estado": "corrección a mano", "fin_12m": "2026-09-30"}}
for fin, espera in (("2026-09-30", -458e6), ("2026-12-31", -338e6)):
    e = {"moneda": "USD", "fin_12m": fin, "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Resultado neto", [-338e6, -209e6], "m")]}}
    CF.corregir_a_mano("KEEL", e, c)
    chk(e["resultados"]["filas"][0][1][0] == espera, f"Keel, 12 meses a {fin}: {e['resultados']['filas'][0][1][0]}")

# 15) Bradesco: Yahoo da 0 en los dividendos pagados de años en que pagó
e = {"moneda": "BRL", "fin_12m": "2026-09-30", "flujo": {"anios": ["2026 (TTM)", 2025, 2024, 2023], "filas": [("Dividendos pagados", [0.0, 0.0, 0.0, None], "m")]}}
pg = [["2023-06-01", 0.1], ["2024-06-01", 0.1], ["2025-06-01", 0.1], ["2026-06-01", 0.1]]
CF.dividendos_en_cero(e, pg, 12, {"moneda": "BRL", "flujo": {"Dividendos pagados": {"anios": {2024: -6500e6}, "ttm": -9e9}}}, sec=lambda: {2025: (11834e6, "BRL")})
v = e["flujo"]["filas"][0][1]
chk(v == [None, -11834e6, -6500e6, None], f"Bradesco: SEC, Stock Analysis y sin dato ({v})")
e = {"moneda": "USD", "flujo": {"anios": [2024], "filas": [("Dividendos pagados", [0.0], "m")]}}
CF.dividendos_en_cero(e, [["2024-12-20", 0.25]], 12)
chk(e["flujo"]["filas"][0][1] == [0.0], "GE Vernova 2024: lo declarado en diciembre se pagó en enero; el 0 está bien")

# 16) Suzano y Sabesp: los «juros sobre capital próprio» son dividendos; y un dividendo pagado en positivo no existe
f = df({"Operating Cash Flow": [100], "Cash Dividends Paid": [0], "Interest Paid Cff": [-2208]}, A)
chk(YL.limpiar("cashflow", f, "SUZ").loc["Cash Dividends Paid", A[0]] == -2208e6 and YL.limpiar("cashflow", f, "UGP").loc["Cash Dividends Paid", A[0]] == 0, "Suzano: juros en su lugar")
f = df({"Operating Cash Flow": [100], "Cash Dividends Paid": [823]}, Q[:1])
x = YL.limpiar("ttm_cashflow", f, "SUZ").loc["Cash Dividends Paid", Q[0]]
chk(x != x, "Suzano: +823 de 12 meses se descarta")

# 17) ejercicios que cierran la primera semana de enero: son del año anterior (J&J 2020 cerró el 03/01/2021)
chk([SEC.anio_fiscal(x) for x in ("2021-01-03", "2022-01-02", "2023-12-31", "2026-01-31", "2023-01-01")] == [2020, 2021, 2023, 2026, 2022], "año fiscal de los cierres de enero")

# 18) intereses de 12 meses: primero la SEC; Weibo y NextEra no se completan con Stock Analysis
def _e():
    return {"moneda": "USD", "fin_12m": "2026-09-30", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Gasto por intereses", [None, 82e6], "m")]}}
sa = {"moneda": "USD", "resultados": {"Gasto por intereses": {"ttm": -115e6, "anios": {2025: -82e6}}}}
e1, e2, e3 = _e(), _e(), _e()
CF.completar_12m(e1, sa, ticker="WB"), CF.completar_12m(e2, sa, ticker="KO"), CF.completar_12m(e3, sa, ticker="KO", sec=lambda fin: {"Gasto por intereses": (90e6, {2025: 82e6})})
chk([x["resultados"]["filas"][0][1][0] for x in (e1, e2, e3)] == [None, 115e6, 90e6], f"intereses: {[x['resultados']['filas'][0][1][0] for x in (e1, e2, e3)]}")

# 19) los años viejos de la SEC no se muestran en las filas que miden otra cosa (General Motors: el CAPEX sin los autos que alquila)
from data import historico as H  # noqa: E402
CX = "Inversión en activos fijos (CAPEX)"
reg = {"anios": {"2021": {"moneda": "USD", "fuente": "SEC", "captura_acc": "2022-02-01", "resultados": {"Ingresos": 127e9}, "flujo": {CX: -7.5e9, "Flujo de efectivo operativo": 15e9}},
                 "2022": {"moneda": "USD", "resultados": {"Ingresos": 156.7e9}, "flujo": {CX: -21.2e9, "Flujo de efectivo operativo": 16e9}}}}
sa = {"2022": {"moneda": "USD", "resultados": {"Ingresos": 156.7e9}, "flujo": {CX: -9.2e9, "Flujo de efectivo operativo": 16e9}}}
reg["otra_definicion"] = SEC.otra_definicion(sa, reg)
chk(reg["otra_definicion"] == ["Flujo de efectivo libre", CX], f"General Motors: filas con otra definición ({reg['otra_definicion']})")
est = {"moneda": "USD", "resultados": {"anios": [2022], "filas": [("Ingresos", [156.7e9], "m")]},
       "flujo": {"anios": [2022], "filas": [(CX, [-21.2e9], "m"), ("Flujo de efectivo operativo", [16e9], "m")]}}
f = lambda m: {x[0]: x[1] for g in ("resultados", "flujo") for x in H.estados_completos("GM", est, archivo={"GM": reg}, splits=[], misma_definicion=m)[g]["filas"]}      # noqa: E731
chk(f(True)[CX] == [-21.2e9, None] and f(True)["Flujo de efectivo operativo"] == [16e9, 15e9] and f(True)["Ingresos"] == [156.7e9, 127e9], "la ficha deja vacío el CAPEX de 2021")
chk(f(False)[CX] == [-21.2e9, -7.5e9], "el score lo sigue viendo")
# Altria: ventas sin el impuesto al tabaco también en los años viejos
u2 = lambda x, a: {"start": f"{a}-01-01", "end": f"{a}-12-31", "val": x, "form": "10-K", "accn": str(a), "filed": f"{a + 1}-02-27"}      # noqa: E731
F = {"cik": 764180, "facts": {"us-gaap": {"RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [u2(26013e6, 2021)]}},
                                           "OtherCostOfOperatingRevenue": {"units": {"USD": [u2(4902e6, 2021)]}}}}}
chk(SEC.anuales(F, "Ingresos")[2021][0] == 21111e6, "Altria 2021: 21.111 millones")

raras = []
for t, d in P.items():
    res = ((d.get("estados") or {}).get("resultados")) or {}
    an, fi = res.get("anios") or [], {z[0]: z[1] for z in res.get("filas") or []}
    if not (an and isinstance(an[0], str)) or not all(k in fi for k in ("Ingresos", "Costo de ventas", "Utilidad bruta")):
        continue
    dif = [abs(v - c - b) / abs(v) if None not in (v, c, b) and v else None for v, c, b in zip(fi["Ingresos"], fi["Costo de ventas"], fi["Utilidad bruta"])]
    if len(dif) > 1 and dif[0] is not None and dif[1] is not None and dif[1] < 0.005 and dif[0] > 0.03:
        raras.append((t, round(dif[0], 3)))
# BrasilAgro: su utilidad bruta suma la ganancia por vender campos (52,9 millones de reales en estos 12 meses, 2,1 en el año) y sus ventas no
chk(set(t for t, _ in raras) <= {"GPRK", "LND"}, f"12 meses que no cierran y el año sí: {raras}")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
