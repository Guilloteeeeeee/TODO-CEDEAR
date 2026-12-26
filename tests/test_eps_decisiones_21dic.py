"""Decisiones de Guille del 21/12/2026 sobre la ganancia por acción: (a) BSBR con relación 1 para Stock Analysis, (c) error grosero de Yahoo en
los 12 meses → Stock Analysis, (d) ING y MUFG con Yahoo, regla del error grosero opción A (la SEC antes de descartar), y las correcciones de
ventas de AEG 2022 y PAC 2025."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_ventas as CV  # noqa: E402
from data import yahoo_extra as yx  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


def est(mon, neto=None, eps=None, acc=None):
    filas = [("Ingresos", [1, 1, 1], "m"), (yx.EPS_ROT, [None, None, None], "eps"), (yx.ACC_ROT, [None, None, None], "n")]
    if neto is not None:
        filas.append(("Resultado neto para accionistas comunes", [None, neto, neto], "m"))
    return {"moneda": mon, "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": filas}}


# (a) BSBR: relación 1 para Stock Analysis
chk(yx.unidad_sa("BSBR", {"trailingEps": 0.31, "country": "Brazil"}, {"ttm": 3.42}, 0.176112)[0] == 1.0, "BSBR = 1 para Stock Analysis")

# (d) ING y MUFG: 12 meses con Yahoo
e = est("EUR")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 2.73, "country": "Netherlands"}, {"ttm": 3.04, "moneda": "EUR"}, 1.06689, ticker="ING")
chk(ok and det == "Yahoo" and abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - 2.73 / 1.06689) < 1e-9, f"ING 12 meses con Yahoo ({det})")

# (c) error grosero de Yahoo (TV: −84,85 contra −0,57) → Stock Analysis, con aviso en la fuente
e = est("MXN")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": -84.85, "country": "Mexico"}, {"ttm": -2.31, "moneda": "MXN"}, 0.0497315, ticker="TV")
chk(ok and "error grosero de Yahoo" in det and abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - (-2.31 * 5)) < 1e-9, f"TV con Stock Analysis ({det})")
e = est("MXN")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 15.45, "country": "Mexico"}, {"ttm": 10.55, "moneda": "MXN"}, 0.0497315, ticker="FMX")
chk(ok and "error grosero de Yahoo" in det, f"FMX con Stock Analysis ({det})")
# ganancia contra pérdida (SONY): sigue sin resolverse (pendiente de decisión: total u operaciones continuas)
e = est("JPY")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 1.37, "country": "Japan"}, {"ttm": -22.67, "moneda": "JPY"}, 0.0061921, ticker="SONY")
chk(not ok and "pérdida" in det, "SONY sigue sin resolverse")
# diferencia chica (KEP, +15 %): sigue «no cierra»
e = est("KRW")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 2.47, "country": "South Korea"}, {"ttm": 7665.59, "moneda": "KRW"}, 0.000742391, ticker="KEP")
chk(ok and "decisión de Guille del 22/12/2026" in det, f"KEP: queda la de Stock Analysis (Guille 22/12/2026) ({det})")
# sin esa decisión, la misma diferencia sigue «no cierra»… salvo que Stock Analysis dé lo mismo que el resultado neto ÷ acciones (dos contra uno, 24/12/2026)
e = {"moneda": "KRW", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [["Resultado neto", [4921048e6, 1.0], "t"]]}}
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 4.6, "country": "South Korea"}, {"ttm": 7665.59, "moneda": "KRW"}, 0.000742391, ticker="KB")
chk(not ok and det.startswith("no cierra"), f"otra con esa diferencia sigue «no cierra» ({det})")
e = {"moneda": "KRW", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [["Resultado neto", [4921048e6, 1.0], "t"]]}}
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 4.6, "country": "South Korea"}, {"ttm": 7665.59, "moneda": "KRW", "acciones": {"ttm": 642e6}}, 0.000742391, ticker="KB")
chk(ok and "cierra con el resultado neto" in det, f"dos contra uno: Stock Analysis y el resultado neto ({det})")

# opción A: la SEC confirma a Stock Analysis (SATL 2025: −0,18 contra resultado ÷ acciones −0,04)
sa = {"moneda": "USD", "anios": {2025: -0.18, 2024: -1.28}, "acciones": {"anios": {2025: 100e6, 2024: 100e6}}}
yx.SEC_EPS = lambda t: {2025: (-0.18, "USD"), 2024: (-1.28, "USD")}
e = est("USD", neto=-4e6)
h = yx.completar_por_accion_sa(e, {"country": "United States"}, sa, "SATL")
chk(any("2025 confirmado por la SEC" in x for x in h) and abs(yx._celda(e, "resultados", yx.EPS_ROT, 2025) + 0.18) < 1e-9, f"SATL 2025 entra ({h})")
chk("confirmado por la SEC" in str(e["fuentes"][yx.EPS_ROT][2025]), "fuente marcada")
# la SEC no confirma → descartado como antes, con el número de la SEC
yx.SEC_EPS = lambda t: {2025: (-0.04, "USD")}
e = est("USD", neto=-4e6)
h = yx.completar_por_accion_sa(e, {"country": "United States"}, sa, "SATL")
chk(any("2025 descartado" in x and "la SEC da -0.04" in x for x in h) and yx._celda(e, "resultados", yx.EPS_ROT, 2025) is None, f"sin confirmación: descartado ({h})")
# sin consulta (en la app): la regla de antes
yx.SEC_EPS = None
e = est("USD", neto=-4e6)
h = yx.completar_por_accion_sa(e, {"country": "United States"}, sa, "SATL")
chk(any(x.startswith("2025 descartado") and "SEC" not in x for x in h), f"sin consulta: como antes ({h})")

# (d) ING anual: resultado neto de Yahoo ÷ acciones, aunque Stock Analysis traiga otra norma
sa_ing = {"moneda": "EUR", "anios": {2025: 2.78, 2024: 1.65}, "acciones": {"anios": {2025: 2989.7e6, 2024: 3228.7e6}}}
yx.SEC_EPS = lambda t: {2025: (2.78, "EUR")}
e = est("EUR", neto=6327e6)
yx.completar_por_accion_sa(e, {"country": "Netherlands"}, sa_ing, "ING")
chk(abs(yx._celda(e, "resultados", yx.EPS_ROT, 2025) - 6327 / 2989.7) < 1e-6 and e["fuentes"][yx.EPS_ROT][2025] == "Yahoo", "ING 2025 = 2,12 de Yahoo")
yx.SEC_EPS = None

# ventas: AEG 2022 y PAC 2025
r = CV.leer()
chk(r["AEG|2022|Ingresos"]["valor_final"] == 14287000000.0 and r["PAC|2025|Ingresos"]["valor_final"] == 41408540000.0, "correcciones de AEG 2022 y PAC 2025")
chk(r["XP|2025|Ingresos"]["valor_final"] == 17773000000.0 and r["NU|2025|Ingresos"]["valor_final"] == 11196100000.0, "XP y NU 2025 siguen")

# PAC: Stock Analysis usa otra definición de ventas → no se compara (Guille 21/12)
est_pac = {"moneda": "MXN", "resultados": {"anios": [2025, 2024], "filas": [("Ingresos", [41408540000.0, 33614374000.0], "m")]}}
sa_v = {"anios": {2025: 32526e6, 2024: 26782e6}}
chk(CV.revisar("PAC", est_pac, {}, sa_v, "MXN", {}) == [], "PAC no avisa por Stock Analysis")
chk(len(CV.revisar("ASR", est_pac, {}, sa_v, "MXN", {})) == 2, "otra empresa sigue comparando con Stock Analysis")

# BSBR: Yahoo × 2 solo para el control; entra Stock Analysis × 1 (3,42 reales por ADR)
e = est("BRL")
ok, det = yx.completar_eps_ttm_sa(e, {"trailingEps": 0.31, "country": "Brazil"}, {"ttm": 3.42, "moneda": "BRL"}, 0.176112, ticker="BSBR")
chk(ok and abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - 3.42) < 1e-9, f"BSBR cierra con Yahoo × 2 y entra 3,42 ({det})")

# opción 2 (umbral B): ganancia de las operaciones continuas
chk(yx.discontinuadas_pesan(-1386183e6, 1252205e6) and not yx.discontinuadas_pesan(10e6, 11160e6) and not yx.discontinuadas_pesan(None, 5e9),
    "umbral de 5 % (SONY sí, IBM no)")
e = {"moneda": "JPY", "resultados": {"anios": ["2026 (TTM)", 2026, 2025], "filas": [
    (yx.EPS_ROT, [-22.67, -54.36, 187.92], "eps"), (yx.ACC_ROT, [5.95e9, 6.0e9, 6.07e9], "n"),
    (yx.CONT_ROT, [1252205e6, 1030893e6, 1067431e6], "m"), (yx.DISC_ROT, [-1386183e6, -1357758e6, 74169e6], "m")]}}
h = yx.eps_continuas(e)
chk(abs(yx._celda(e, "resultados", yx.EPS_ROT, "2026 (TTM)") - 1252205e6 / 5.95e9) < 1e-6, f"SONY 12 meses = continuas ÷ acciones ({h})")
chk(abs(yx._celda(e, "resultados", yx.EPS_ROT, 2025) - 1067431e6 / 6.07e9) < 1e-6, "2025: discontinuadas de 7 % → continuas")
chk("con discontinuadas era -22.67" in str(e["fuentes"][yx.EPS_ROT]["2026 (TTM)"]), "la total queda escrita en la fuente")
chk(yx.eps_continuas(e) == [], "no se hace dos veces")
e2 = {"moneda": "USD", "resultados": {"anios": [2025], "filas": [(yx.EPS_ROT, [5.0], "eps"), (yx.ACC_ROT, [100e6], "n"),
      (yx.CONT_ROT, [500e6], "m"), (yx.DISC_ROT, [10e6], "m")]}}
chk(yx.eps_continuas(e2) == [] and yx._celda(e2, "resultados", yx.EPS_ROT, 2025) == 5.0, "discontinuadas de 2 %: queda la total")

# 21/12/2026 (error de lectura, OK de Guille): BSBR, el control anual se hace con el resultado neto total ÷ units (1 común + 1 preferida)
eb = {"moneda": "BRL", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": [
      ["Resultado neto", [12797015000.0, 12766035000.0], "t"],
      ["Resultado neto para accionistas comunes", [6228547000.0, 6197567000.0], "m"]]}}
sab = {"moneda": "BRL", "ttm": 3.42, "anios": {2025: 3.42}, "acciones": {"ttm": 3744e6, "anios": {2025: 3804e6}}}
yx.completar_por_accion_sa(eb, {"trailingEps": 0.31, "country": "Brazil"}, sab, "BSBR", usd_por_unidad=0.176112)
chk(yx._celda(eb, "resultados", yx.EPS_ROT, 2025) == 3.42, f"BSBR 2025: entra la de Stock Analysis por unit ({yx._celda(eb, 'resultados', yx.EPS_ROT, 2025)})")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
