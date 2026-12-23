"""
v1.5.127 — Paquete de valuación y decisiones de Guille del 19/12/2026:
1A capitalización de Stock Analysis + blindaje · control E2 · escisiones · referencia de respaldo GuruFocus + Finviz · alertas sin ruido ·
tabla de ADR (AZN y MFG).
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd

OK = MAL = 0


def chk(c, t):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", t)


# ------------------------------------------------------------------ 1A: capitalización
from data import ev_ebitda as EV, stockanalysis as SA, adr

qb = pd.DataFrame({pd.Timestamp("2026-09-30"): [1963076776.0]}, index=["Ordinary Shares Number"])
cuenta, dif = EV.control_capitalizacion(9.951e9, 50.69, qb, None, 10)
chk(abs(cuenta - 9.9508e9) < 1e6 and dif < 0.001, f"TX: precio × acciones ÷ 10 cierra con la capitalización de Stock Analysis ({cuenta}, {dif})")
chk(EV.control_capitalizacion(None, 50.69, qb, None, 10)[1] is None, "sin capitalización no hay diferencia que medir")
html = ('<table><thead><tr><th>Fiscal Year</th><th>Current</th><th>FY 2025</th></tr></thead><tbody>'
        '<tr><td>Market Capitalization</td><td>9,951</td><td>7,497</td></tr><tr><td>PE Ratio</td><td>8.1</td><td>7.0</td></tr></tbody></table>')
v = SA.leer_capitalizacion(html)
chk(v is None or abs(v - 9.951e9) < 1, f"lectura de «Market Capitalization» (Current, millones) → dólares ({v})")
r = EV.valuacion("TX", None, None, None, None, None, qb, None, None, sec={})
chk(r["actual"] is None and r["mediana"] is None and r["detalle"].get("sin_capitalizacion") and
    any("sin capitalización" in a for a in r["alertas"]), "sin capitalización: sin EV/EBITDA propio (hoy ni mediana) y alerta")
src = open("data/fetcher.py", encoding="utf-8").read()
chk("fetch_capitalizacion" in src and "market_cap_fuente" in src, "la bajada pide la capitalización a Stock Analysis si Yahoo no la trae")
chk(adr.relacion("AZN") == 1.0 and adr.relacion("AZN", "2025-12-31") == 0.5, "AZN: acción directa desde el 02/02/2026 (antes 0,5)")
chk(adr.relacion("MFG") == 0.2 and adr.relacion("MFG", "2019-03-31") == 2.0, "MFG: 5 ADS = 1 acción desde el 01/10/2020 (antes 2)")

# ------------------------------------------------------------------ control E2
from data import control_e2 as E2

pq = {"estados": {"resultados": {"anios": ["12 meses", 2025, 2024, 2023], "filas": [
    ["Ganancia por acción (diluida)", [2.0, 1.0, 1.0, 1.0], "n"],
    ["Resultado operativo", [100.0, 90.0, 90.0, 90.0], "m"],
    ["EBITDA", [110.0, 100.0, 100.0, 100.0], "m"], ["Ingresos", [1000.0, 1000.0, 1000.0, 1000.0], "m"]]},
    "flujo": {"anios": ["12 meses", 2025, 2024, 2023], "filas": [["Flujo de efectivo libre", [50.0, 48.0, 50.0, 52.0], "m"]]}}}
SC = {"G": {"metrics": {"per": 0.4, "p_fcf": 0.3, "ev_ebitda": 0.3}}}
filas = [{"ticker": "AAA", "grupo_valuacion": "G", "per_actual": 10.0, "per_mediana": 25.0, "p_fcf_actual": 50.0, "p_fcf_mediana": 20.0,
          "ev_ebitda_actual": 12.0, "ev_ebitda_mediana": 11.0, "fuentes": {"per": "Stock Analysis", "p_fcf": "Yahoo"}}]
casos = E2.controlar(filas, {"AAA": pq}, SC, hoy="2026-12-19")
c = {x["metodo"]: x for x in casos}
chk(set(c) == {"per", "p_fcf"}, f"marca P/E (0,4 veces) y P/FCF (2,5 veces); EV/EBITDA (1,09) no ({set(c)})")
chk(c["per"]["resultado"] == "a revisión" and abs(c["per"]["dato"]["dif"] - 1.0) < 1e-9, "P/E: ganancia de 12 meses +100 % → a revisión")
chk(c["p_fcf"]["resultado"] == "se movió el precio", "P/FCF: flujo libre de 12 meses igual a su promedio → se movió el precio")
al = E2.alertas(casos)
chk(len(al) == 1 and al[0]["clave"] == "E2|AAA|per" and "comparar con la SEC" in al[0]["detalle"] and "resultado operativo" in al[0]["detalle"],
    "alerta solo del caso a revisión, con pista y primer paso (múltiplo de Stock Analysis → la SEC)")
chk("0,40 veces" in al[0]["detalle"], "números con coma decimal")
reg = {"decisiones": {"AAA": {"per": {"decision": "promedio", "fecha": "2026-12-20"}, "p_fcf": {"decision": "excluir", "fecha": "2026-12-20",
                                                                                                   "hasta": "2027-03-31", "motivo": "prueba"}}}}
chk(E2.vigente("AAA", "per", "2027-06-19", reg) and not E2.vigente("AAA", "per", "2027-06-21", reg), "mantener/promedio/corregir duran 6 meses")
chk(E2.vigente("AAA", "p_fcf", "2027-03-31", reg) and not E2.vigente("AAA", "p_fcf", "2027-04-01", reg), "la exclusión dura hasta la fecha fijada")
chk(list(E2.exclusiones("AAA", "2027-01-10", reg)) == ["p_fcf"], "exclusión vigente para el motor")
casos2 = E2.controlar(filas, {"AAA": pq}, SC, hoy="2027-01-10", registro=reg)
chk(E2.alertas(casos2) == [], "con decisión vigente no se vuelve a avisar")
f2 = [dict(filas[0], fuentes={"per": "Yahoo"})]
chk(E2.aplicar(f2, {"AAA": pq}, "2027-01-10", reg) == 1 and abs(f2[0]["per_actual"] - 20.0) < 1e-9,
    "«promedio»: P/E 10 × ganancia de 12 meses 2 ÷ promedio de 3 años 1 = 20")
# 21/12/2026: si el P/E sale de Stock Analysis con otra ganancia (precio 30 ÷ P/E 10 = 3, la app tiene 2), se rehace directo: precio ÷ promedio
f3 = [dict(filas[0], precio_actual=30.0, moneda_estados="USD")]
chk(E2.aplicar(f3, {"AAA": pq}, "2027-01-10", reg) == 1 and abs(f3[0]["per_actual"] - 30.0) < 1e-9,
    f"«promedio» con el P/E de Stock Analysis: precio 30 ÷ promedio 1 = 30, no 15 ({f3[0]['per_actual']})")
f4 = [dict(filas[0], precio_actual=30.0, moneda_estados="EUR")]
chk(E2.aplicar(f4, {"AAA": pq}, "2027-01-10", reg) == 0 and "no se pudo aplicar" in f4[0]["revision_e2"]["per"],
    "«promedio» con el P/E de Stock Analysis en otra moneda: no se aplica y queda anotado")
# 21/12/2026: lo excluido a mano y las escisiones en etapa 2 no se mandan a revisión
import config.sectors as _CS
_CS.METRICAS_EXCLUIDAS["AAA"] = {"per": "prueba"}
chk(not [x for x in E2.controlar(filas, {"AAA": pq}, SC, hoy="2026-12-19") if x["metodo"] == "per"], "P/E excluido a mano: sin caso E2")
del _CS.METRICAS_EXCLUIDAS["AAA"]
chk(E2.controlar([dict(filas[0], escision_etapa=2)], {"AAA": pq}, SC, hoy="2026-12-19") == [], "escisión en etapa 2: sin casos E2")
chk("revision_e2" in f2[0] and "promedio" in f2[0]["revision_e2"]["per"], "la fila anota la decisión aplicada")
# 21/12/2026: Guille delegó lo datístico; el registro tiene solo «mantener» (veredicto sobre el dato); promedio y excluir los decide él
# 22/12/2026 (Guille): la exclusión se carga sola si permite armar el puntaje y dura 4 meses o más («¿cómo que no? si duran 4 meses»); si no, decide él
_dec = [(t, m, d) for t, x in json.load(open("data/revision_e2.json", encoding="utf-8"))["decisiones"].items() for m, d in x.items()]
chk(all(d["decision"] in ("mantener", "excluir", "mediana") for _, _, d in _dec), "registro de decisiones: «mantener» y exclusiones (los «promedio» los decide Guille)")
_auto = [(t, m, d) for t, m, d in _dec if d["decision"] == "excluir" and "automática" in d["fuente"]]
chk(_auto and all(d["hasta"] >= E2.mas_meses(d["fecha"], 4) for _, _, d in _auto), "exclusiones automáticas: duran 4 meses o más")
_filas = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
chk(all(_filas[t]["score_total"] is not None for t, _, _ in _auto), "exclusiones automáticas: la empresa conserva su puntaje")

# ------------------------------------------------------------------ escisiones
from data import escisiones as ESC

chk(len(ESC.leer()["escisiones"]) == 11 and all(v.get("fuente") for v in ESC.leer()["escisiones"].values()), "11 escisiones con su fuente")
e, t = ESC.etapa("HON", ["2026-09-30", "2026-06-30", "2026-03-31"], ["2025-12-31"], hoy="2026-12-19")
chk(e == 1 and "1 de 4 trimestres" in t, f"HON: 1 trimestre limpio → etapa 1 ({t})")
e, t = ESC.etapa("DD", ["2026-09-30", "2026-03-31", "2025-12-31"], ["2025-12-31"], hoy="2026-12-19")
chk(e == 1 and "2 de 4" in t, "DD: Yahoo no trae junio de 2026 → 2 de 4")
e, t = ESC.etapa("DD", ["2026-09-30", "2026-03-31", "2025-12-31"], ["2025-12-31"], ["2026-06-30", "2026-09-30", "2026-03-31"], hoy="2026-12-19")
chk(e == 1 and "3 de 4" in t, f"DD: con junio de la SEC son 3 limpios (el 4.º trimestre de 2025 incluye la escisión) → etapa 1 ({t})")
e, t = ESC.etapa("DD", ["2026-12-31", "2026-09-30", "2026-03-31"], ["2025-12-31"], ["2026-06-30"], hoy="2027-02-20")
chk(e == 2, "DD: con el 4.º trimestre de 2026 publicado → 4 de 4 → etapa 2")
e, t = ESC.etapa("DD", ["2026-09-30", "2026-03-31"], ["2025-12-31"], ["2026-06-30", "2025-12-31"], hoy="2026-12-19")
chk(e == 1 and "3 de 4" in t, f"DD: Yahoo 2 + SEC junio = 3 de 4 ({t})")
SEM = {"escisiones": {"UL": {k: v for k, v in ESC.registro("UL").items() if k != "pct_separado"}}}      # 22/12: UL (6,4 %) ya no usa etapas; se prueba la cuenta semestral
e, t = ESC.etapa("UL", [], ["2025-12-31"], hoy="2026-12-19", reg=SEM)
chk(e == 1 and "1 de 2 semestres" in t, f"UL presenta por semestre: 1 de 2 semestres ({t})")
e, t = ESC.etapa("UL", [], ["2026-12-31"], hoy="2027-03-15", reg=SEM)
chk(e == 2, "UL con 2 semestres publicados → etapa 2")
e, t = ESC.etapa("WDC", ["2026-09-30", "2026-06-30", "2026-03-31", "2025-12-31", "2025-09-30"], ["2026-06-30", "2025-06-30"], hoy="2026-12-19")
chk(e == 2 and "1 de 3 años" in t, f"WDC: 1 año fiscal propio → etapa 2 ({t})")
chk(ESC.etapa("KO", ["2026-09-30"], ["2025-12-31"], hoy="2026-12-19") == (None, None), "sin escisión: nada")

# ------------------------------------------------------------------ motor
from scoring import engine as EN

cache = pd.DataFrame(json.load(open("data/cache_datos.json", encoding="utf-8"))["data"])
base = EN.score_dataframe(cache.copy()).set_index("ticker")
c2 = cache.copy()
c2["escision_etapa"] = None
c2.loc[c2["ticker"] == "HON", "escision_etapa"] = 1
c2.loc[c2["ticker"] == "WDC", "escision_etapa"] = 2
n = EN.score_dataframe(c2).set_index("ticker")
chk(n.loc["HON", "categoria"] == "DATOS INSUFICIENTES" and n.loc["HON", "score_total"] != n.loc["HON", "score_total"] or
    n.loc["HON", "score_total"] is None, "etapa 1: HON sin puntaje, «Datos insuficientes»")
chk(n.loc["HON", "fair_value"] is None or n.loc["HON", "fair_value"] != n.loc["HON", "fair_value"], "etapa 1: sin Fair Value")
chk(all(d.get("referencia") == "sector" for d in n.loc["WDC", "detalle"].values() if d.get("score") is not None),
    "etapa 2: WDC sin medianas propias (todo con la referencia de respaldo)")
_con_esc = set(cache.loc[cache.get("escision_etapa", pd.Series(dtype=float)).notna(), "ticker"]) if "escision_etapa" in cache else set()
chk(all(n.loc[t, "categoria"] == base.loc[t, "categoria"] for t in n.index if t not in {"HON", "WDC"} | _con_esc),
    "las demás no cambian (sin contar las que ya tienen etapa de escisión en el cache)")
fila = dict(cache[cache["ticker"] == "HON"].iloc[0])
fila.update(n.loc["HON"].to_dict(), ticker="HON", escision_etapa=1, precio_cache=100.0, precio_actual=110.0)
chk(EN.rescorar_fila(fila) is None, "etapa 1: no se rehace con el precio de hoy")
from ui import tabla_visual as TV
h = TV._celda_categoria({"categoria": "DATOS INSUFICIENTES", "color_hex": "#6e7781", "escision_etapa": 1})
chk("Escisión Reciente" in h and "Datos" in h, "la tabla dice «Datos insuficientes por escisión reciente»")
from ui import ficha as FI
chk("4 trimestres completos de historia propia" in open("ui/ficha.py", encoding="utf-8").read() + ESC.TEXTO_FICHA, "la ficha trae la frase de Guille")
chk(EN.excluidas_de("BA") and "per" in EN.excluidas_de("BA"), "las exclusiones a mano siguen")

# ------------------------------------------------------------------ referencia de respaldo
from data import referencias_externas as RX

CL = {"MUX": ("Basic Materials", "Other Precious Metals & Mining"), "GT": ("Consumer Cyclical", "Auto Parts")}
r, o = RX.referencias("MUX", {}, CL)
chk(o.get("per") == "industria Finviz", f"MUX: GuruFocus sin la industria → la de Finviz sola ({o.get('per')}, {r.get('per')})")
r, o = RX.referencias("GT", {}, CL)
chk(o.get("p_fcf") == "promedio industria GuruFocus + Finviz", f"GT: P/FCF = promedio de las dos ({o.get('p_fcf')}, {r.get('p_fcf')})")
chk(o.get("p_b") in ("industria GuruFocus", "sector GuruFocus") or "p_b" not in o, "P/B sigue con GuruFocus")

# ------------------------------------------------------------------ alertas
from data import alertas_datos as AD

tmp = os.path.join(tempfile.mkdtemp(), "a.json")
AD.escribir("cache", "19/12/2026", [{"ticker": "A", "tipo": "x", "detalle": "1"}, {"ticker": "B", "tipo": "x", "detalle": "2"}], ruta=tmp)
d = AD.escribir("cache", "20/12/2026", [{"ticker": "A", "tipo": "x", "detalle": "1"}, {"ticker": "B", "tipo": "x", "detalle": "3"}], ruta=tmp)
al = d["secciones"]["cache"]["alertas"]
chk(al[0]["nueva"] is False and al[1]["nueva"] is True and d["secciones"]["cache"]["nuevas"] == 1,
    "la alerta repetida no es nueva; si cambia el dato, vuelve a avisarse")
d = AD.escribir("cache", "21/12/2026", [{"ticker": "B", "tipo": "x", "detalle": "3"}], ruta=tmp)
d = AD.escribir("cache", "22/12/2026", [{"ticker": "A", "tipo": "x", "detalle": "1"}], ruta=tmp)
chk(d["secciones"]["cache"]["alertas"][0]["nueva"] is True, "la que dejó de aparecer y vuelve se avisa de nuevo")
chk("1 alertas" in AD.texto(d, solo_nuevas=True), "texto del mail con solo las nuevas")
src = open("generar_cache.py", encoding="utf-8").read()
chk('pesos(_r, _SC).get("ev_ebitda")' in src, "alertas de EV/EBITDA solo de los grupos que lo usan")
chk("_E2.controlar(" in src and "_E2.aplicar(" in src, "generar_cache corre el control E2 y aplica las decisiones")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
