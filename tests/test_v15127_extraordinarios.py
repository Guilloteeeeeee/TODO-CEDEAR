"""v1.5.127 (Guille 19/12/2026):
- E1: si en un período el resultado operativo oficial («as reported») se aleja más de 25 % del «Operating Income» de Yahoo (un cargo o una ganancia
  de una sola vez), en ese período va el de Yahoo, con alerta: valuación (dato de hoy y años de la mediana), ficha, score y archivo.
- B1: la ficha, el score y el archivo usan la familia de la valuación (ev_ebitda.elegir_familia); familia Yahoo sin el dato de Yahoo en un período
  → el oficial (blindaje), con alerta.
- La cobertura de intereses del score usa el mismo resultado operativo."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import datetime as dt
import pandas as pd
from data import ev_ebitda as EV, yahoo_extra as YX, control_filas as CF

ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", m)


M = 1e6
A = [pd.Timestamp(f"{a}-12-31") for a in (2025, 2024, 2023, 2022)]
Q = [pd.Timestamp(x) for x in ("2026-09-30", "2026-06-30", "2026-03-31", "2025-12-31")]
HOY = dt.date(2026, 12, 19)


def df(filas, cols):
    return pd.DataFrame([v for v in filas.values()], index=list(filas), columns=cols)


# --- la regla ---
chk(EV.extraordinario(-2362 * M, 11699 * M), "Gilead 12 meses: extraordinario")
chk(EV.extraordinario(4798 * M, -5024 * M), "Boeing (ganancia de una sola vez): extraordinario")
chk(not EV.extraordinario(13762 * M, 14911 * M), "Coca-Cola 2025 (−7,7 %): no")
chk(not EV.extraordinario(1250 * M, 1000 * M), "25 % justo: no")
chk(EV.extraordinario(1251 * M, 1000 * M), "más de 25 %: sí")
chk(not EV.extraordinario(None, 1000 * M) and not EV.extraordinario(1000 * M, None), "sin uno de los dos: no se compara")
chk(EV.extraordinario(5 * M, 0.0) and not EV.extraordinario(0.0, 0.0), "Yahoo en cero")

# --- resultado_operativo (lo usan la ficha, el score y el archivo) ---
s, x, r = EV.resultado_operativo({"TTM": 11699, 2025: 100, 2024: 90}, {"TTM": -2362, 2025: 98, 2024: None}, "oficial")
chk(s == {"TTM": 11699, 2025: 98, 2024: None} and list(x) == ["TTM"] and r == [], f"oficial con E1: {s} {x}")
s, x, r = EV.resultado_operativo({"TTM": None, 2025: 100}, {"TTM": 120, 2025: 300}, "yahoo")
chk(s == {"TTM": 120, 2025: 100} and r == ["TTM"] and not x, f"familia Yahoo: respaldo con el oficial y sin E1: {s} {r}")

# --- valuación: dato de hoy y años de la mediana ---
inc = df({"Total Operating Income As Reported": [1000 * M, 1000 * M, 400 * M, 1000 * M], "Operating Income": [1050 * M, 1050 * M, 1050 * M, 1050 * M]}, A)
cf = df({"Depreciation And Amortization": [200 * M] * 4}, A)
bal = df({"Total Debt": [600 * M] * 4, "Cash Cash Equivalents And Short Term Investments": [300 * M] * 4, "Ordinary Shares Number": [100 * M] * 4}, A)
# trimestre de junio con un cargo enorme en el oficial (como Gilead)
qi = df({"Total Operating Income As Reported": [260 * M, -2000 * M, 260 * M, 260 * M], "Operating Income": [270 * M] * 4}, Q)
qc = df({"Depreciation And Amortization": [50 * M] * 4}, Q)
qb = df({"Total Debt": [600 * M], "Cash Cash Equivalents And Short Term Investments": [300 * M], "Ordinary Shares Number": [100 * M]}, Q[:1])
idx = pd.date_range("2019-01-01", "2026-12-01", freq="MS")
hist = pd.DataFrame({"Close": [100.0] * len(idx)}, index=idx)
mc = 100 * 100 * M
r = EV.valuacion("XX", inc, bal, cf, qi, qc, qb, hist, mc, sec={}, precio_hoy=100.0, hoy=HOY)
ev = mc + 300 * M
chk(r["familia"] == "oficial", f"familia oficial: {r['familia']}")
chk(r["actual"] is not None and abs(r["actual"] - ev / (4 * 320 * M)) < 0.01, f"hoy con Yahoo (4 × 270 + 200): {r['actual']}")
chk("extraordinario" in (r.get("fuente_actual") or ""), f"fuente marcada: {r.get('fuente_actual')}")
chk(any("extraordinario en los últimos 12 meses" in a and "25 %" in a for a in r["alertas"]), f"alerta de hoy: {r['alertas']}")
chk("2023" in (r["detalle"].get("extraordinarios") or {}), f"2023 (400 contra 1050) con Yahoo: {r['detalle'].get('extraordinarios')}")
chk(abs(r["anios"]["2023"] - ev / (1250 * M)) < 0.01 and abs(r["anios"]["2025"] - ev / (1200 * M)) < 0.01, f"años: {r['anios']}")
chk(any("esos años de la mediana van con el de Yahoo" in a and "2023" in a for a in r["alertas"]), "alerta de los años")
# sin extraordinario: todo con el oficial, sin alertas nuevas
qi_ok = df({"Total Operating Income As Reported": [260 * M] * 4, "Operating Income": [270 * M] * 4}, Q)
inc_ok = df({"Total Operating Income As Reported": [1000 * M] * 4, "Operating Income": [1050 * M] * 4}, A)
r2 = EV.valuacion("XX", inc_ok, bal, cf, qi_ok, qc, qb, hist, mc, sec={}, precio_hoy=100.0, hoy=HOY)
chk(abs(r2["actual"] - ev / (4 * 310 * M)) < 0.01 and not any("extraordinario" in a for a in r2["alertas"]), f"sin extraordinario: {r2['actual']}")
# un cargo que deja el oficial negativo ya no borra el dato de hoy (N2 solo si el de Yahoo también es negativo)
chk(not r["detalle"].get("ebitda_negativo"), "con E1 no cae en N2")

# B1 (respaldo): familia Yahoo (casi nunca tiene el oficial trimestral) y a Yahoo le falta un año → el oficial de ese año, con alerta
inc_y = df({"Total Operating Income As Reported": [1000 * M, 1000 * M, 1000 * M, 1000 * M],
            "Operating Income": [1050 * M, float("nan"), 1050 * M, 1050 * M]}, A)
qi_y = df({"Total Operating Income As Reported": [float("nan"), float("nan"), 260 * M, float("nan")], "Operating Income": [270 * M] * 4}, Q)
r3 = EV.valuacion("XX", inc_y, bal, cf, qi_y, qc, qb, hist, mc, sec={}, precio_hoy=100.0, hoy=HOY)
chk(r3["familia"] == "yahoo", f"familia Yahoo: {r3['familia']} {r3['detalle'].get('familia')}")
chk(abs(r3["anios"]["2024"] - ev / (1200 * M)) < 0.01, f"2024 con el oficial: {r3['anios']}")
chk(any("Yahoo no trae su resultado operativo en 2024" in a for a in r3["alertas"]), f"alerta del respaldo: {r3['alertas']}")
# respaldo en los 12 meses: Yahoo sin un trimestre de su resultado operativo, el oficial completo
qi_y2 = df({"Total Operating Income As Reported": [260 * M] * 4, "Operating Income": [270 * M, float("nan"), 270 * M, 270 * M]}, Q)
v, f, al = EV.doce_meses("yahoo", qi_y2, qc, inc_y, cf, {}, None, {})
chk(v == 4 * 310 * M and "oficial" in f, f"12 meses de respaldo con el oficial: {v} {f}")

# --- ficha: los estados con la familia de la valuación y E1 por columna ---
d = {"resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [
        ("Resultado operativo", [1080 * M, 1050 * M, 1050 * M], "m"), ("Resultado operativo oficial", [-1220 * M, 1000 * M, 1000 * M], "m")]},
     "flujo": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [("Depreciación y amortización", [200 * M, 200 * M, 200 * M], "m")]}}
YX.ebitda_propio(d, "oficial")
eb = dict(zip(d["resultados"]["anios"], next(f[1] for f in d["resultados"]["filas"] if f[0] == "EBITDA")))
chk(eb == {"2026 (TTM)": 1280 * M, 2025: 1200 * M, 2024: 1200 * M}, f"ficha con E1 en los 12 meses: {eb}")
chk(d["fuentes"]["familia_ebitda"] == "oficial" and any("extraordinario" in a for a in d["fuentes"].get("alertas_ebitda", [])), "alerta en la ficha")
chk("extraordinario" in d["fuentes"]["EBITDA"]["2026 (TTM)"], "fuente de la celda marcada")
# B1: la familia de la valuación manda aunque Yahoo traiga el oficial por año (SBS, AMX)
d2 = {"resultados": {"anios": [2025, 2024], "filas": [("Resultado operativo", [1050 * M, 1050 * M], "m"),
                                                       ("Resultado operativo oficial", [1070 * M, 1060 * M], "m")]},
      "flujo": {"anios": [2025, 2024], "filas": [("Depreciación y amortización", [200 * M, 200 * M], "m")]}}
YX.ebitda_propio(d2, "yahoo")
eb2 = next(f[1] for f in d2["resultados"]["filas"] if f[0] == "EBITDA")
chk(eb2 == [1250 * M, 1250 * M] and d2["fuentes"]["familia_ebitda"] == "yahoo", f"ficha con la familia Yahoo: {eb2}")
# sin familia: la regla de antes (oficial si está en el último año)
d3 = {"resultados": {"anios": [2025], "filas": [("Resultado operativo", [1050 * M], "m"), ("Resultado operativo oficial", [1070 * M], "m")]},
      "flujo": {"anios": [2025], "filas": [("Depreciación y amortización", [200 * M], "m")]}}
YX.ebitda_propio(d3)
chk(d3["fuentes"]["familia_ebitda"] == "oficial", "sin familia: la regla de antes")
# familia de la valuación desde los estados de Yahoo (la misma función que usa la valuación)
fam, mot = YX.familia_valuacion({"income_stmt": inc_y, "q_income_stmt": qi_y}, None, HOY)
chk(fam == "yahoo" and "casi nunca" in mot, f"familia_valuacion: {fam} {mot}")
fam, mot = YX.familia_valuacion({"income_stmt": inc_ok, "q_income_stmt": qi_ok}, None, HOY)
chk(fam == "oficial", f"familia_valuacion oficial: {fam} {mot}")

# --- archivo: E1 por año y familia de la valuación ---
arch = {"XX": {"anios": {
    "2025": {"resultados": {"Resultado operativo": 1050 * M, "Resultado operativo oficial": 400 * M, "EBITDA": 1.0}, "flujo": {"Depreciación y amortización": 200 * M}},
    "2024": {"resultados": {"Resultado operativo": 1050 * M, "Resultado operativo oficial": 1000 * M, "EBITDA": 1.0}, "flujo": {"Depreciación y amortización": 200 * M}},
    "2014": {"fuente": "SEC", "resultados": {"Resultado operativo": 900 * M, "EBITDA": 1.0}, "flujo": {"Depreciación y amortización": 100 * M}}}},
    "YY": {"anios": {
    "2025": {"resultados": {"Resultado operativo": 1050 * M, "Resultado operativo oficial": 1070 * M, "EBITDA": 1.0}, "flujo": {"Depreciación y amortización": 200 * M}}}}}
CF.ebitda_en_archivo(arch, {"XX": "oficial", "YY": "yahoo"})
a = arch["XX"]["anios"]
chk(a["2025"]["resultados"]["EBITDA"] == 1250 * M and a["2024"]["resultados"]["EBITDA"] == 1200 * M and a["2014"]["resultados"]["EBITDA"] == 1000 * M,
    f"archivo con E1: {[a[k]['resultados']['EBITDA'] for k in a]}")
chk(arch["YY"]["anios"]["2025"]["resultados"]["EBITDA"] == 1250 * M, "archivo con la familia Yahoo")

# --- score de dividendos: EBITDA y cobertura con el mismo resultado operativo ---
from scoring import dividendo_v4 as V4
src = open(V4.__file__, encoding="utf-8").read()
chk("EV.resultado_operativo(op, ofi, fam)" in src and 'est.get("familia_ebitda")' in src, "score: familia de la valuación y E1")
chk("op_e.get(k) if op_e.get(k) is not None else op.get(k)" in src, "cobertura con el mismo resultado operativo")
src_c = open(os.path.join(os.path.dirname(V4.__file__), "..", "calibrar_dividendo.py"), encoding="utf-8").read()
chk("familia_ebitda=fam_e" in src_c, "calibrar_dividendo pasa la familia")

# --- otra definición (Guille 19/12): E1 en 3 o más de los últimos 5 años → la empresa entera con Yahoo ---
inc_d = df({"Total Operating Income As Reported": [1300 * M, 1300 * M, 1300 * M, 1000 * M], "Operating Income": [1000 * M] * 4}, A)
n, anios_d = EV.otra_definicion(inc_d, {})
chk(n == 3 and anios_d == [2025, 2024, 2023], f"otra definición: {n} {anios_d}")
fam, mot, al = EV.elegir_familia("oficial", qi_ok, inc_d, {}, HOY)
chk(fam == "yahoo" and "otra definición" in mot and "3 de los últimos 5" in mot, f"familia Yahoo por otra definición: {fam} {mot}")
# Disney: Yahoo sin el oficial, el de la SEC por año (+27, +31, +43 %)
inc_dis = df({"Operating Income": [13832 * M, 11914 * M, 8992 * M, float("nan")]}, A)
sec_dis = {"oficial": {"2025": [17551 * M, "USD"], "2024": [15601 * M, "USD"], "2023": [12863 * M, "USD"], "2022": [12121 * M, "USD"]}}
n, anios_d = EV.otra_definicion(inc_dis, sec_dis)
chk(n == 3, f"Disney con la SEC: {n} {anios_d}")
chk(EV.elegir_familia("oficial", qi_ok, inc_dis, sec_dis, HOY)[0] == "yahoo", "Disney → Yahoo")
# 2 años no alcanzan (cargos sueltos): sigue el oficial con E1 por período
inc_2 = df({"Total Operating Income As Reported": [1300 * M, 1300 * M, 1000 * M, 1000 * M], "Operating Income": [1000 * M] * 4}, A)
chk(EV.elegir_familia("oficial", qi_ok, inc_2, {}, HOY)[0] == "oficial", "2 de 5: sigue el oficial")
r4 = EV.valuacion("XX", inc_d, bal, cf, qi_ok, qc, qb, hist, mc, sec={}, precio_hoy=100.0, hoy=HOY)
chk(r4["familia"] == "yahoo" and abs(r4["actual"] - ev / (4 * 320 * M)) < 0.01 and abs(r4["anios"]["2025"] - ev / (1200 * M)) < 0.01,
    f"valuación toda con Yahoo: {r4['actual']} {r4['anios']}")
fam, mot = YX.familia_valuacion({"income_stmt": inc_d, "q_income_stmt": qi_ok}, None, HOY)
chk(fam == "yahoo", "la ficha y el score siguen a la valuación")

# 27/12/2026 (error corregido): Yahoo sin el último trimestre y la SEC con él. Son otros 12 meses: ganar 40 % más en el trimestre nuevo no es un extraordinario (AVGO, MU, DELL)
Q_V = [pd.Timestamp(x) for x in ("2026-07-31", "2026-04-30", "2026-01-31", "2025-10-31")]
qi_v = df({"Total Operating Income As Reported": [260 * M] * 4, "Operating Income": [270 * M] * 4}, Q_V)
qc_v = df({"Depreciation And Amortization": [50 * M] * 4}, Q_V)
qb_v = df({"Total Debt": [600 * M], "Cash Cash Equivalents And Short Term Investments": [300 * M], "Ordinary Shares Number": [100 * M]}, Q_V[:1])
sec_v = {"ttm_oficial": {"valor": 1500 * M, "fin": "2026-10-31", "motivo": None}}
r5 = EV.valuacion("XX", inc_ok, bal, cf, qi_v, qc_v, qb_v, hist, mc, sec=sec_v, precio_hoy=100.0, hoy=HOY)
chk("sin el último trimestre" in (r5.get("fuente_actual") or "") and abs(r5["actual"] - ev / (1700 * M)) < 0.01, f"SEC con el trimestre nuevo: {r5['actual']} {r5.get('fuente_actual')}")
chk("extraordinario_hoy" not in r5["detalle"], "otros 12 meses: no se comparan")

# 27/12/2026 (Guille, ARM «B»): un año con un EV/EBITDA muy alto (ARM 2024, 466 veces) cuenta en la mediana, igual que en el P/E; el tope es 2.000
v, m = EV.ev_ebitda_anio({"operativo": 111 * M, "da": 162 * M, "deuda": 0, "mino": 0, "pref": 0, "caja": 2923 * M, "acciones": 1028 * M}, 125.0)
chk(v is not None and 400 < v < 500, f"ARM 2024 cuenta: {v} {m}")
v, m = EV.ev_ebitda_anio({"operativo": 1 * M, "da": 0, "deuda": 0, "mino": 0, "pref": 0, "caja": 0, "acciones": 100 * M}, 50.0)
chk(v is None and "fuera de rango" in m, f"5.000 veces no cuenta: {v} {m}")
# Berkshire (Guille 27/12/2026): con la ganancia operativa que publica, no con la contable
from data import cifras_empresa as CE
b = CE.multiplos(CE.leer()["BRK-B"], 587.84)
chk(b["per"][0] == 26.44 and b["per"][1] == 22.1 and len(b["per"][2]) == 5 and "ev_ebitda" not in b, f"Berkshire: {b}")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
