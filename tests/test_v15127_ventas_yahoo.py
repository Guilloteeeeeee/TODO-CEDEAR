"""v1.5.127 (13/12/2026): Yahoo dejó de traer «Total Revenue» (solo «Operating Revenue», otro número) → ventas = utilidad bruta + costo de
ventas de Yahoo; márgenes con esas ventas; red de seguridad de 5 % con la SEC; casos que se cierran cuando Yahoo y Stock Analysis vuelven a
coincidir; Stock Analysis que ya da la ganancia por ADR (BABA)."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_ventas as CV  # noqa: E402
from data import yahoo_extra as YX  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


C = [pd.Timestamp("2025-12-31"), pd.Timestamp("2024-12-31")]


def df(filas):
    return pd.DataFrame({c: [v[i] for v in filas.values()] for i, c in enumerate(C)}, index=list(filas))


def fila(e, rot):
    t = e["resultados"]
    return dict(zip(t["anios"], next(f for f in t["filas"] if f[0] == rot)[1]))


def ratio(e, rot):
    t = e["ratios"]
    return dict(zip(t["anios"], next(f for f in t["filas"] if f[0] == rot)[1]))


# Philip Morris (números del diagnóstico del 13/12): Operating Revenue 93.859 / 89.441, utilidad bruta 27.282 / 24.549, costo 13.366 / 13.329
pm = YX.analizar_estados({"income_stmt": df({"Operating Revenue": [93859e6, 89441e6], "Cost Of Revenue": [13366e6, 13329e6],
                                              "Gross Profit": [27282e6, 24549e6], "Operating Income": [14933e6, 13402e6]})}, "USD")
chk(fila(pm, "Ingresos") == {2025: 40648e6, 2024: 37878e6}, f"PM ventas = bruta + costo: {fila(pm, 'Ingresos')}")
chk(str(pm["fuentes"]["Ingresos"][2025]).startswith("Yahoo (utilidad bruta + costo de ventas"), "PM fuente marcada")
chk("93.859 millones" in pm["fuentes"]["Ingresos"][2025], f"PM la fuente dice lo que daba Operating Revenue: {pm['fuentes']['Ingresos'][2025]}")
chk(abs(ratio(pm, "Margen bruto")[2025] - 27282 / 40648) < 1e-9, "PM margen bruto con las ventas verdaderas (67 %, no 29 %)")
chk(abs(ratio(pm, "Margen operativo")[2025] - 14933 / 40648) < 1e-9, "PM margen operativo con las ventas verdaderas")

# Coca-Cola: Operating Revenue = bruta + costo → no cambia ni se marca
ko = YX.analizar_estados({"income_stmt": df({"Operating Revenue": [47941e6, 47061e6], "Cost Of Revenue": [18397e6, 18324e6],
                                              "Gross Profit": [29544e6, 28737e6]})}, "USD")
chk(fila(ko, "Ingresos") == {2025: 47941e6, 2024: 47061e6} and "Ingresos" not in (ko.get("fuentes") or {}), "KO sin cambios ni marca")

# Si Yahoo vuelve a traer «Total Revenue», manda esa fila
tr = YX.analizar_estados({"income_stmt": df({"Total Revenue": [40648e6, 37878e6], "Operating Revenue": [93859e6, 89441e6],
                                              "Cost Of Revenue": [13366e6, 13329e6], "Gross Profit": [27000e6, 24000e6]})}, "USD")
chk(fila(tr, "Ingresos") == {2025: 40648e6, 2024: 37878e6} and "Ingresos" not in (tr.get("fuentes") or {}), "con Total Revenue manda Total Revenue")

# Banco: sin utilidad bruta queda lo de antes
bk = YX.analizar_estados({"income_stmt": df({"Operating Revenue": [113097e6, 105856e6], "Net Income": [30e9, 27e9]})}, "USD")
chk(fila(bk, "Ingresos") == {2025: 113097e6, 2024: 105856e6}, "banco sin utilidad bruta: sin cambios")

# Red de seguridad: la SEC no coincide con ninguno → queda Stock Analysis + alerta (NIO 2022)
reg = {"NIO|2022|Ingresos": {"ticker": "NIO", "anio": 2022, "fila": "Ingresos", "moneda": "CNY", "guardado": 49268561000.0,
                             "yahoo": 45506581000.0, "sa": 49269000000.0, "estado": CV.PENDIENTE}}
reg["NIO|2022|Ingresos"]["guardado"] = 40e9
al = CV.resolver_con_sec("NIO", {"2022": {"moneda": "CNY", "resultados": {"Ingresos": 122687000.0}}}, reg, hoy="13/12/2026")
c = reg["NIO|2022|Ingresos"]
chk(c["estado"] == CV.RED and c["valor_final"] == 45506581000.0 and c["sec"] == 122687000.0, f"NIO: la SEC no coincide con nadie → Yahoo (regla 14/12): {c}")
chk(len(al) == 1 and al[0]["tipo"] == "ventas" and "123 millones" in al[0]["detalle"] and "49.269 millones" in al[0]["detalle"],
    f"NIO alerta con los números: {al}")

# Casos resueltos con la regla vieja («queda la SEC») pasan a la red al leer el registro
viejo = {"NIO|2023|Ingresos": {"ticker": "NIO", "anio": 2023, "moneda": "CNY", "sa": 55618000000.0, "sec": 167180000.0,
                               "estado": CV.SEC_NO_COINCIDE_VIEJO, "valor_final": 167180000.0}}
viejo["NIO|2023|Ingresos"]["yahoo"] = 49257000000.0
chk(CV.aplicar_red(viejo) == 1 and viejo["NIO|2023|Ingresos"]["valor_final"] == 49257000000.0, "registro viejo de NIO pasa a Yahoo (regla 14/12)")

# Altria: resuelto «Yahoo (confirmado por la SEC)» con 23.279; ahora Yahoo (bruta + costo) da 20.139 = Stock Analysis → se cierra, queda Yahoo
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [20139e6], "t")]}}
reg = {"MO|2025|Ingresos": {"ticker": "MO", "anio": 2025, "moneda": "USD", "yahoo": 23279e6, "sa": 20139e6, "estado": "Yahoo (confirmado por la SEC)",
                            "valor_final": 23279e6, "resuelto": "13/12/2026"}}
al = CV.revisar("MO", e, {"anios": {"2025": {"moneda": "USD", "resultados": {"Ingresos": 23279e6}}}}, {"anios": {2025: 20139e6}}, "USD", reg)
chk(fila(e, "Ingresos")[2025] == 20139e6 and not reg and not al, f"MO: Yahoo y Stock Analysis coinciden → se cierra el caso: {fila(e, 'Ingresos')} {reg}")

# NIO después de la red: Yahoo trae 49.269 = valor resuelto → queda
e = {"moneda": "CNY", "resultados": {"anios": [2022], "filas": [("Ingresos", [49268561000.0], "t")]}}
reg = {"NIO|2022|Ingresos": {"ticker": "NIO", "anio": 2022, "moneda": "CNY", "sa": 49269e6, "estado": CV.RED, "valor_final": 49269e6}}
CV.revisar("NIO", e, {"anios": {"2022": {"moneda": "CNY", "resultados": {"Ingresos": 122687000.0}}}}, {"anios": {2022: 49269e6}}, "CNY", reg)
chk(fila(e, "Ingresos")[2022] == 49268561000.0, "NIO 2022 queda en 49.269 millones")

# aplicar_resueltos cambia también el rótulo «parche hasta la SEC» aunque el número ya sea el mismo (PM)
paq = {"PM": {"estados": {"resultados": {"anios": [2025], "filas": [["Ingresos", [40648e6], "t"]]},
                          "fuentes": {"Ingresos": {"2025": "Stock Analysis (parche hasta la SEC; Yahoo daba 93.859 millones de USD)"}}}}}
reg = {"PM|2025|Ingresos": {"ticker": "PM", "anio": 2025, "estado": "Stock Analysis (confirmado por la SEC)", "valor_final": 40648e6, "resuelto": "13/12/2026"}}
CV.aplicar_resueltos(paq, reg)
fu = paq["PM"]["estados"]["fuentes"]["Ingresos"]
chk(list(fu) == [2025] and "confirmado por la SEC" in fu[2025], f"PM rótulo actualizado, una sola clave: {fu}")

# Stock Analysis que ya da la ganancia por ADR: BABA (tabla 8): 47,3 CNY × 0,1386 = 6,56 dólares ≈ Yahoo 6,77 → 1
info = {"trailingEps": 6.77, "country": "China"}
k, origen = YX.unidad_sa("BABA", info, {"ttm": 47.3}, 0.1386)
chk(k == 1.0 and "ya la da por ADR" in origen, f"BABA por ADR: {k} {origen}")
# Toyota (tabla 10): 344,07 JPY × 10 × 0,0068 = 23,4 dólares ≈ Yahoo 23,0 → sigue 10
k, origen = YX.unidad_sa("TM", {"trailingEps": 23.0, "country": "Japan"}, {"ttm": 344.07}, 0.0068)
chk(k == 10, f"Toyota sigue con la tabla: {k} {origen}")
# BABA completa la de 12 meses con 47,3 (sin multiplicar)
est = {"moneda": "CNY", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [("Ingresos", [1, 1], "t")]}}
ok_, det = YX.completar_eps_ttm_sa(est, info, {"ttm": 47.3, "moneda": "CNY"}, 0.1386, ticker="BABA")
chk(ok_ and fila(est, YX.EPS_ROT)["2026 (TTM)"] == 47.3, f"BABA ganancia de 12 meses por ADR: {ok_} {det}")

# «Para que el dato sirva tiene que coincidir con Stock Analysis» (Guille 13/12): año sin cambio contra el archivo pero lejos de Stock Analysis
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [52668e6], "t")]}}
reg = {}
al = CV.revisar("DAL", e, {"anios": {"2025": {"moneda": "USD", "resultados": {"Ingresos": 52668e6}}}}, {"anios": {2025: 63364e6}}, "USD", reg)
chk(fila(e, "Ingresos")[2025] == 52668e6 and reg["DAL|2025|Ingresos"]["estado"] == CV.PENDIENTE, "año lejos de Stock Analysis → queda Yahoo, pendiente de la SEC")
chk(al and "contra Stock Analysis" in al[0]["detalle"], f"alerta del año sin cambio: {al}")

# Banco (BAC 2025): Yahoo 113.097 = informe del banco; Stock Analysis 107.422 ya restadas las provisiones (5.675) → se suman y cierra
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [113097e6], "t")]}}
reg = {}
al = CV.revisar("BAC", e, {"anios": {"2025": {"moneda": "USD", "resultados": {"Ingresos": 113097e6}}}}, {"anios": {2025: 107422e6}}, "USD", reg,
                sa_provisiones={"anios": {2025: 5675e6}})
chk(fila(e, "Ingresos")[2025] == 113097e6 and not reg and not al, f"BAC: Stock Analysis + provisiones cierra con Yahoo: {reg} {al}")
# sin las provisiones no cierra → parche
e = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [("Ingresos", [113097e6], "t")]}}
CV.revisar("BAC", e, {}, {"anios": {2025: 107422e6}}, "USD", reg)
chk(fila(e, "Ingresos")[2025] == 113097e6 and reg, "BAC sin provisiones: queda Yahoo, pendiente de la SEC")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
