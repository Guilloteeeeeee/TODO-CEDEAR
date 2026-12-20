"""v1.5.127 (Guille 15-16/12/2026): valuación EV/EBITDA propia (data/ev_ebitda.py).
- Opción C (oficial «as reported»), 2A (SEC: 12 meses; trimestres vueltos a presentar → alerta), 3A (empresas sin resultado operativo: el de Yahoo).
- EV = capitalización + deuda (regla A) + minoritaria + preferidas − caja; sin deuda = cero.
- Mediana de los últimos 5 años fiscales: Yahoo + la SEC fila por fila solo si coincide (4A y 5A); con menos de 3 años, sin mediana.
- Stock Analysis ya no pisa el EV/EBITDA. Ficha y score: el EBITDA con el oficial."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from data import ev_ebitda as EV, stockanalysis as SA, yahoo_extra as YX, control_filas as CF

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


def df(filas, cols):
    return pd.DataFrame([v for v in filas.values()], index=list(filas), columns=cols)


inc = df({"Total Operating Income As Reported": [1000 * M] * 4, "Operating Income": [1100 * M] * 4}, A)
cf = df({"Depreciation And Amortization": [float("nan"), 200 * M, 200 * M, 200 * M], "Depreciation Amortization Depletion": [200 * M] * 4}, A)
bal = df({"Total Debt": [600 * M] * 4, "Capital Lease Obligations": [100 * M] * 4, "Cash Cash Equivalents And Short Term Investments": [300 * M] * 4,
          "Ordinary Shares Number": [100 * M] * 4}, A)
qi = df({"Total Operating Income As Reported": [260 * M] * 4, "Operating Income": [270 * M] * 4}, Q)
qc = df({"Depreciation And Amortization": [50 * M] * 4}, Q)
qb = df({"Total Debt": [600 * M], "Capital Lease Obligations": [100 * M], "Cash Cash Equivalents And Short Term Investments": [300 * M],
         "Ordinary Shares Number": [100 * M]}, Q[:1])
idx = pd.date_range("2019-01-01", "2026-12-01", freq="MS")
hist = pd.DataFrame({"Close": [100.0] * len(idx)}, index=idx)
mc = 100 * 100 * M          # precio 100 × 100 millones de acciones

# opción C: 4 trimestres del oficial + depreciación
chk(EV.familia(inc, {}) == "oficial", "familia oficial")
v, f, al = EV.doce_meses("oficial", qi, qc, inc, cf, {})
chk(v == 4 * 310 * M and al is None and f.startswith("oficial"), f"12 meses con el oficial: {v} {f}")
# 3A: sin oficial → el de Yahoo
inc3 = df({"Operating Income": [1100 * M] * 4}, A)
qi3 = df({"Operating Income": [270 * M] * 4}, Q)
chk(EV.familia(inc3, {}) == "yahoo", "familia Yahoo (3A)")
v, f, al = EV.doce_meses("yahoo", qi3, qc, inc3, cf, {})
chk(v == 4 * 320 * M and "no presenta" in f, f"3A: {v} {f}")
# 2A: Yahoo sin el oficial por trimestre → 12 meses de la SEC + depreciación de Yahoo
qi2 = df({"Operating Income": [270 * M] * 4}, Q)
sec2 = {"oficial": {"2025": [1000 * M, "USD"]}, "ttm_oficial": {"valor": 1050 * M, "fin": "2026-09-30", "motivo": None}}
v, f, al = EV.doce_meses("oficial", qi2, qc, inc, cf, sec2)
chk(v == 1050 * M + 200 * M and "SEC" in f and al is None, f"2A con la SEC: {v} {f}")
# 2A con trimestres vueltos a presentar (HON) → último año + alerta para ver a mano
sec2b = {"oficial": {"2025": [1000 * M, "USD"]}, "ttm_oficial": {"valor": None, "fin": "2026-09-30", "motivo": "trimestres vueltos a presentar"}}
v, f, al = EV.doce_meses("oficial", qi2, qc, inc, cf, sec2b)
chk(v == 1200 * M and "último año fiscal" in f and al and "vueltos a presentar" in al and "a mano" in al, f"HON: {v} {f} {al}")


# ttm_sec: 12 meses de la SEC y control de re-presentación
def hecho(val, ini, fin, form, filed):
    return {"val": val, "start": ini, "end": fin, "form": form, "filed": filed}


facts = {"facts": {"us-gaap": {"OperatingIncomeLoss": {"units": {"USD": [
    hecho(8000, "2025-01-01", "2025-12-31", "10-K", "2026-02-17"),
    hecho(7000, "2025-01-01", "2025-09-30", "10-Q", "2025-10-22"),
    hecho(7000, "2025-01-01", "2025-09-30", "10-Q", "2026-10-22"),
    hecho(7500, "2026-01-01", "2026-09-30", "10-Q", "2026-10-22")]}}}}}
t = EV.ttm_sec(facts)
chk(t["valor"] == 8500 and t["fin"] == "2026-09-30", f"12 meses de la SEC: {t}")
facts["facts"]["us-gaap"]["OperatingIncomeLoss"]["units"]["USD"][2]["val"] = 2563
t = EV.ttm_sec(facts)
chk(t["valor"] is None and "vueltos a presentar" in t["motivo"], f"HON re-presentado: {t}")

# deuda cero y regla A
chk(not EV.deuda_cero(bal, {}), "con deuda no es cero")
bal0 = df({"Total Debt": [100 * M] * 4, "Capital Lease Obligations": [100 * M] * 4, "Cash Cash Equivalents And Short Term Investments": [300 * M] * 4}, A)
chk(EV.deuda_cero(bal0, {}), "deuda total = alquileres → cero (Vertex)")
bal_isrg = df({"Cash Cash Equivalents And Short Term Investments": [300 * M] * 4}, A)
chk(EV.deuda_cero(bal_isrg, {"tiene_deuda_financiera": False}) and not EV.deuda_cero(bal_isrg, {"tiene_deuda_financiera": True}), "ISRG")
neto, det = EV.deuda_hoy(qb, bal, {"norma": "US GAAP", "alquileres_financieros_ultimo": ["2026-09-30", 40 * M, "USD"]}, False)
chk(det["deuda"] == 540 * M and neto == 240 * M, f"regla A US GAAP: total − alquileres + financieros: {det}")
neto, det = EV.deuda_hoy(qb, bal, {"norma": "IFRS"}, False)
chk(det["deuda"] == 600 * M, "regla A IFRS: deuda total de Yahoo")

# mediana de 5 años: 4 de Yahoo + 2021 de la SEC (coincide en todo)
anios = {str(a): [x, "USD"] for a, x in ((2025, 1000 * M), (2024, 1000 * M), (2023, 1000 * M), (2022, 1000 * M), (2021, 900 * M))}
sec = {"norma": "US GAAP", "oficial": anios, "depreciacion": {"us-gaap:DepreciationDepletionAndAmortization": {str(a): [200 * M, "USD"] for a in range(2021, 2026)}},
       "deuda": {"sin_prestamos_cp": {str(a): [500 * M, "USD"] for a in range(2021, 2026)}, "con_prestamos_cp": {}},
       "alquileres_financieros": {}, "caja": {str(a): [300 * M, "USD"] for a in range(2021, 2026)},
       "acciones": {str(a): [100 * M, "shares"] for a in range(2021, 2026)}, "minoritaria": {}, "preferidas": {}, "tiene_deuda_financiera": True}
r = EV.valuacion("XX", inc, bal, cf, qi, qc, qb, hist, mc, sec=sec, precio_hoy=100.0)
chk(r["anios_n"] == 5 and r["fuentes_anios"]["2021"] == "SEC", f"5 años con la SEC: {r['anios']} {r.get('fuentes_anios')} {r['detalle']}")
chk(r["anios"]["2025"] == round((10000 * M + 500 * M - 300 * M) / (1200 * M), 2), f"EV/EBITDA de un año: {r['anios']}")
chk(r["anios"]["2021"] == round((10000 * M + 200 * M) / (1100 * M), 2), "año de la SEC con el oficial de la SEC")
chk(r["actual"] == round((mc + 240 * M - 40 * M) / (1240 * M), 3) or r["actual"] == round((mc + 200 * M) / (1240 * M), 3), f"hoy: {r['actual']}")
# 2A: Yahoo no trae el oficial en ningún año pero la SEC da sus 12 meses (DIS) → los años salen del oficial de la SEC
sec_dis = dict(sec, ttm_oficial={"valor": 1050 * M, "fin": "2026-09-30", "motivo": None})
r = EV.valuacion("XX", inc3, bal, cf, qi2, qc, qb, hist, mc, sec=sec_dis, precio_hoy=100.0)
chk(r["familia"] == "oficial" and r["anios_n"] == 5 and r["anios"]["2025"] == round((10000 * M + 200 * M) / (1200 * M), 2), f"2A: {r['anios']} {r['detalle']}")
# 5A: la deuda de la SEC no coincide → 2021 no entra
sec_m = dict(sec, deuda={"sin_prestamos_cp": {str(a): [900 * M, "USD"] for a in range(2021, 2026)}, "con_prestamos_cp": {}})
r = EV.valuacion("XX", inc, bal, cf, qi, qc, qb, hist, mc, sec=sec_m, precio_hoy=100.0)
chk(r["anios_n"] == 4 and "deuda" in r["detalle"]["motivos"]["2021"], f"5A: {r['detalle']['motivos']}")
# 4A: la depreciación de la SEC no coincide → 2021 no entra
sec_d = dict(sec, depreciacion={"us-gaap:Depreciation": {str(a): [20 * M, "USD"] for a in range(2021, 2026)}})
r = EV.valuacion("XX", inc, bal, cf, qi, qc, qb, hist, mc, sec=sec_d, precio_hoy=100.0)
chk(r["anios_n"] == 4 and "da" in r["detalle"]["motivos"]["2021"], f"4A: {r['detalle']['motivos']}")
# 3A: los años de la SEC no entran (el resultado operativo de Yahoo no existe en la SEC)
r = EV.valuacion("XX", inc3, bal, cf, qi3, qc, qb, hist, mc, sec={k: v for k, v in sec.items() if k != "oficial"}, precio_hoy=100.0)
chk(r["familia"] == "yahoo" and r["anios_n"] == 4, f"3A: solo años de Yahoo: {r['anios']}")
# acciones del ADR: k = capitalización ÷ (precio × acciones) — 1 ADR = 10 acciones
r = EV.valuacion("XX", inc, bal, cf, qi, qc, qb, hist, mc / 10, sec=None, precio_hoy=100.0)
chk(abs(r["detalle"]["k_acciones"] - 0.1) < 1e-9 and r["anios"]["2025"] == round((1000 * M + 500 * M - 300 * M) / (1200 * M), 2), f"ADR: {r['anios']}")
# menos de 3 años: sin mediana
inc2 = df({"Total Operating Income As Reported": [1000 * M, 1000 * M]}, A[:2])
r = EV.valuacion("XX", inc2, bal[A[:2]], cf[A[:2]], qi, qc, qb, hist, mc, sec=None, precio_hoy=100.0)
chk(r["mediana"] is None and r["anios_n"] == 2, "menos de 3 años: sin mediana")

# Grupo 1 (Guille 16/12): casi nunca el oficial trimestral (ERIC, HON, SBS, TIMB) → Yahoo siempre, hoy y mediana
import datetime as dt
r = EV.valuacion("XX", inc, bal, cf, qi2, qc, qb, hist, mc, sec=None, precio_hoy=100.0, hoy=dt.date(2026, 12, 16))
chk(r["familia"] == "yahoo" and "Yahoo siempre" in r["detalle"]["familia"] and r["anios"]["2025"] == round((10000 * M + 200 * M) / (1300 * M), 2),
    f"grupo 1, sistemática: {r['detalle']['familia']} {r['anios']}")
# hueco suelto (3 de 4): hasta 6 meses el último año oficial; después Yahoo hasta que vuelva
qi_h = df({"Total Operating Income As Reported": [None, 260 * M, 260 * M, 260 * M], "Operating Income": [270 * M] * 4}, Q)
r = EV.valuacion("XX", inc, bal, cf, qi_h, qc, qb, hist, mc, sec=None, precio_hoy=100.0, hoy=dt.date(2026, 5, 1))
chk(r["familia"] == "oficial" and "último año oficial" in r["detalle"]["familia"] and "último año fiscal" in r["fuente_actual"], f"hueco < 6 meses: {r['detalle']['familia']}")
r = EV.valuacion("XX", inc, bal, cf, qi_h, qc, qb, hist, mc, sec=None, precio_hoy=100.0, hoy=dt.date(2026, 12, 16))
chk(r["familia"] == "yahoo" and any("hasta que vuelva" in a for a in r["alertas"]), f"hueco > 6 meses: {r['detalle']['familia']} {r['alertas']}")
# respaldo: sistemática y Yahoo sin los 4 trimestres → hasta 6 meses el último año oficial
qi_r = df({"Total Operating Income As Reported": [None] * 4, "Operating Income": [None, 270 * M, 270 * M, 270 * M]}, Q)
fam, mot, al = EV.elegir_familia("oficial", qi_r, inc, None, dt.date(2026, 4, 1))
chk(fam == "oficial" and "respaldo" in mot and al, f"respaldo < 6 meses: {fam} {mot}")
fam, mot, al = EV.elegir_familia("oficial", qi_r, inc, None, dt.date(2026, 12, 16))
chk(fam == "yahoo" and "respaldo" in mot and al, f"respaldo > 6 meses: {fam} {mot}")
# grupo 2 (opción A): el oficial de 4 trimestres + la depreciación del último año fiscal cuando Yahoo no trae la trimestral
qc_vacio = df({"Free Cash Flow": [1.0] * 4}, Q)
v, f, al = EV.doce_meses("oficial", qi, qc_vacio, inc, cf, {})
chk(v == 4 * 260 * M + 200 * M and "último año fiscal" in f and al is None, f"grupo 2 A: {v} {f}")
# «Reconciled Depreciation» trimestral si cierra con el año (AMX) y no si no cierra (BABA)
qi_rd = df({"Total Operating Income As Reported": [260 * M] * 4, "Reconciled Depreciation": [52 * M] * 4}, Q)
v, f, al = EV.doce_meses("oficial", qi_rd, qc_vacio, inc, cf, {})
chk(v == 4 * 260 * M + 208 * M and "estado de resultados" in f, f"AMX: {v} {f}")
qi_rd2 = df({"Total Operating Income As Reported": [260 * M] * 4, "Reconciled Depreciation": [5 * M] * 4}, Q)
v, f, al = EV.doce_meses("oficial", qi_rd2, qc_vacio, inc, cf, {})
chk(v == 4 * 260 * M + 200 * M and "último año fiscal" in f, f"BABA: {v} {f}")

# N2 (Guille 16/12): EBITDA de 12 meses negativo → sin EV/EBITDA de hoy, marcado para el fetcher
qi_neg = df({"Total Operating Income As Reported": [-500 * M] * 4}, Q)
r = EV.valuacion("XX", inc, bal, cf, qi_neg, qc, qb, hist, mc, sec=None, precio_hoy=100.0)
chk(r["actual"] is None and r["detalle"].get("ebitda_negativo") and any("negativo" in a for a in r["alertas"]), f"N2: {r['detalle']}")

# Stock Analysis no pisa el EV/EBITDA
res = {"ticker": "XX", "ev_ebitda_actual": 12.0, "ev_ebitda_mediana": 11.0}
SA.aplicar_stockanalysis(res, {"metricas": {"ev_ebitda": {"actual": 30.0, "historia": [20.0, 21, 22, 23, 24]}, "per": {"actual": 15.0, "historia": [14.0, 15, 16]}}})
chk(res["ev_ebitda_actual"] == 12.0 and res["ev_ebitda_mediana"] == 11.0 and res["per_mediana"] == 15.0, f"Stock Analysis fuera del EV/EBITDA: {res}")

# ficha y score: el EBITDA con el oficial (o el de Yahoo si la empresa no lo presenta)
d = {"resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [("Resultado operativo", [1100 * M, 1100 * M, 1100 * M], "t"),
                                                                    ("Resultado operativo oficial", [1000 * M, 1000 * M, None], "m")]},
     "flujo": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [(YX.DA_ROT, [200 * M] * 3, "m")]}}
YX.ebitda_propio(d)
e = dict(zip(d["resultados"]["anios"], next(f[1] for f in d["resultados"]["filas"] if f[0] == "EBITDA")))
chk(e["2026 (TTM)"] == 1200 * M and e[2025] == 1200 * M and e.get(2024) is None, f"EBITDA oficial, sin mezclar: {e}")
d = {"resultados": {"anios": [2025, 2024], "filas": [("Resultado operativo", [1100 * M, 1100 * M], "t")]},
     "flujo": {"anios": [2025, 2024], "filas": [(YX.DA_ROT, [200 * M] * 2, "m")]}}
YX.ebitda_propio(d)
e = dict(zip(d["resultados"]["anios"], next(f[1] for f in d["resultados"]["filas"] if f[0] == "EBITDA")))
chk(e == {2025: 1300 * M, 2024: 1300 * M}, f"EBITDA 3A con el de Yahoo: {e}")
arch = {"XX": {"anios": {"2025": {"resultados": {"Resultado operativo": 1100 * M, "Resultado operativo oficial": 1000 * M, "EBITDA": 5}, "flujo": {YX.DA_ROT: 200 * M}},
                         "2019": {"fuente": "SEC", "resultados": {"Resultado operativo": 900 * M, "EBITDA": 5}, "flujo": {YX.DA_ROT: 100 * M}}}}}
CF.ebitda_en_archivo(arch)
chk(arch["XX"]["anios"]["2025"]["resultados"]["EBITDA"] == 1200 * M and arch["XX"]["anios"]["2019"]["resultados"]["EBITDA"] == 1000 * M,
    f"archivo con el oficial: {arch}")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
