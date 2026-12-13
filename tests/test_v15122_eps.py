"""v1.5.122 (Guille, 12/12/2026): ganancia por acción de 12 meses del resumen de Yahoo (info['trailingEps']) cuando los estados no la traen.
Solo empresas que presentan en dólares (en las demás Yahoo la da convertida con un tipo de cambio que no informa: pendiente de Guille). Fuente marcada."""
import copy
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import yahoo_extra as Y, historico as H  # noqa: E402

OK = MAL = 0


def chk(nombre, cond):
    global OK, MAL
    if cond:
        OK += 1
    else:
        MAL += 1
        print("MAL:", nombre)


def estados(moneda="USD", con_eps=False):
    filas = [("Ingresos", [100.0, 90.0, 80.0], "t"), ("Resultado neto", [14629e6, 13107e6, 10631e6], "t"),
             ("Resultado de operaciones continuas", [14629e6, 13107e6, 10631e6], "m")]
    if con_eps:
        filas.append(("Ganancia por acción (diluida)", [3.40, 3.04, 2.46], "eps"))
    return {"moneda": moneda, "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": filas}}


# Coca-Cola sin la fila (como viene desde el 08/12): se completa la columna de 12 meses, después del resultado de operaciones continuas
e = estados()
chk("completa", Y.completar_eps_ttm(e, {"trailingEps": 3.41, "financialCurrency": "USD"}))
f = e["resultados"]["filas"]
fila = next(x for x in f if x[0] == "Ganancia por acción (diluida)")
chk("valor de 12 meses", fila[1] == [3.41, None, None] and fila[2] == "eps")
chk("lugar de la fila", [x[0] for x in f][-1] == "Ganancia por acción (diluida)")
chk("fuente marcada", e["fuentes"]["Ganancia por acción (diluida)"]["2026 (TTM)"] == Y.FUENTE_EPS_RESUMEN)
# con el dato de los estados no se toca
e2 = estados(con_eps=True)
chk("no pisa", not Y.completar_eps_ttm(e2, {"trailingEps": 9.99, "financialCurrency": "USD"}) and e2["resultados"]["filas"][-1][1][0] == 3.40)
chk("sin fuente si no completó", "fuentes" not in e2)
# fila presente pero sin el dato de 12 meses: se completa solo esa celda
e3 = estados(con_eps=True)
e3["resultados"]["filas"][-1] = ("Ganancia por acción (diluida)", [None, 3.04, 2.46], "eps")
chk("completa la celda", Y.completar_eps_ttm(e3, {"epsTrailingTwelveMonths": 3.41, "financialCurrency": "USD"})
    and e3["resultados"]["filas"][-1][1] == [3.41, 3.04, 2.46])
# empresas que presentan en otra moneda: no se completan (Yahoo la da en dólares con un tipo de cambio que no informa)
for mon, fin in (("JPY", "JPY"), ("USD", "EUR"), ("EUR", None)):
    ex = estados(moneda=mon)
    chk(f"otra moneda {mon}/{fin}", not Y.completar_eps_ttm(ex, {"trailingEps": 21.93, "financialCurrency": fin}))
# sin columna de 12 meses o sin dato: nada
ex = estados()
ex["resultados"]["anios"] = [2025, 2024, 2023]
chk("sin columna TTM", not Y.completar_eps_ttm(ex, {"trailingEps": 3.41, "financialCurrency": "USD"}))
chk("sin trailingEps", not Y.completar_eps_ttm(estados(), {"financialCurrency": "USD"}))
chk("sin estados", not Y.completar_eps_ttm({}, {"trailingEps": 1.0}))

# el archivo histórico guarda la columna de 12 meses y no se molesta por la marca de fuente
e = estados()
Y.completar_eps_ttm(e, {"trailingEps": 3.41, "financialCurrency": "USD"})
try:
    reg = H.fusionar_estados({}, copy.deepcopy(e), "KO", hoy="2026-12-12")
    chk("archivo histórico guarda los 12 meses", (reg.get("ttm") or {}).get("resultados", {}).get("Ganancia por acción (diluida)") == 3.41)
except Exception as err:  # noqa: BLE001
    chk(f"archivo histórico ({err})", False)

# --- empresas que presentan en otra moneda: Stock Analysis por acción × acciones por ADR (Guille 12/12/2026: «si dale») ---
from data import stockanalysis as SA  # noqa: E402
HTML = ("<html><body><p>Financials in millions JPY. Fiscal year is April - March.</p><table>"
        "<tr><th>Fiscal Year</th><th>TTM</th><th>FY 2026</th><th>FY 2025</th><th>FY 2024</th></tr>"
        "<tr><td>Revenue</td><td>48,000,000</td><td>47,000,000</td><td>45,000,000</td><td>40,000,000</td></tr>"
        "<tr><td>EPS (Basic)</td><td>345.10</td><td>296.00</td><td>360.20</td><td>366.50</td></tr>"
        "<tr><td>EPS (Diluted)</td><td>344.07</td><td>295.25</td><td>359.56</td><td>365.94</td></tr>"
        "<tr><td>EPS Growth</td><td>12.5%</td><td>-17.9%</td><td>-1.7%</td><td>103.9%</td></tr></table></body></html>")
sa = SA.leer_eps(HTML)
chk("Stock Analysis: moneda", sa.get("moneda") == "JPY")
chk("Stock Analysis: diluida de 12 meses", sa.get("ttm") == 344.07)
chk("Stock Analysis: años", sa.get("anios", {}).get(2026) == 295.25 and sa["anios"].get(2024) == 365.94)
# página general de Stock Analysis (como llegó el 12/12/2026): el rótulo viene pegado a su subtítulo y hay una fila «EPS Growth»
HTML_GEN = ("<p>Financials in millions JPY.</p><table><tr><th>Fiscal Year</th><th>TTM</th><th>FY 2026</th><th>FY 2025</th></tr>"
            "<tr><td>Net Income Net Income Growth</td><td>4,311,118</td><td>3,848,098</td><td>4,765,086</td></tr>"
            "<tr><td>Earnings Per Share EPS Growth</td><td>344.07</td><td>295.25</td><td>359.56</td></tr>"
            "<tr><td>EPS Growth</td><td>-2.97%</td><td>-17.89%</td><td>-1.74%</td></tr></table>")
sg = SA.leer_eps(HTML_GEN)
chk("página general: rótulo pegado", sg.get("ttm") == 344.07 and sg["anios"].get(2025) == 359.56 and sg.get("moneda") == "JPY")
chk("Stock Analysis sin frase de moneda = USD", SA.leer_eps(HTML.replace("Financials in millions JPY.", "")).get("moneda") == "USD")
chk("Stock Analysis sin fila", SA.leer_eps("<html><table><tr><th>x</th><th>TTM</th></tr><tr><td>Revenue</td><td>1</td></tr></table></html>") == {})
# acciones por ADR: Toyota 21,93 USD por ADR, 344,07 JPY por acción, 1 JPY = 0,00641 USD → 9,94 → 10
chk("ADR Toyota = 10", Y.acciones_por_adr(21.93, 344.07, 0.00641) == 10)
chk("ADR Itaú = 1 aunque el tipo de cambio difiera 12 %", Y.acciones_por_adr(0.81, 4.29, 0.168 * 1.12) == 1)
chk("ADR que no cierra", Y.acciones_por_adr(15.0, 1.0, 1.0) is None)
# completar Toyota
eT = estados(moneda="JPY")
ok, det = Y.completar_eps_ttm_sa(eT, {"trailingEps": 21.93, "financialCurrency": "JPY"}, sa, 0.00641)
filaT = next(x for x in eT["resultados"]["filas"] if x[0] == "Ganancia por acción (diluida)")
chk("Toyota completada por ADR", ok and abs(filaT[1][0] - 3440.7) < 0.01 and filaT[1][1] is None)
chk("Toyota fuente", eT["fuentes"]["Ganancia por acción (diluida)"]["2026 (TTM)"].startswith("Stock Analysis (344.07 JPY por acción × 10 acciones por ADR)"))
chk("no en dólares", not Y.completar_eps_ttm_sa(estados(), {"trailingEps": 3.41}, sa, 1.0)[0])
chk("moneda distinta", not Y.completar_eps_ttm_sa(estados(moneda="EUR"), {"trailingEps": 4.95}, sa, 1.17)[0])
chk("no pisa a Yahoo", not Y.completar_eps_ttm_sa(estados(moneda="JPY", con_eps=True), {"trailingEps": 21.93}, sa, 0.00641)[0])
chk("sin Stock Analysis", not Y.completar_eps_ttm_sa(estados(moneda="JPY"), {"trailingEps": 21.93}, {}, 0.00641)[0])
chk("ADR que no cierra no se usa", not Y.completar_eps_ttm_sa(estados(moneda="JPY"), {"trailingEps": 70.0}, sa, 0.00641)[0])

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
