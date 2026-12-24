"""
Control obligatorio antes de publicar (Guille, 23/12/2026: «dejo estos controles como paso obligatorio antes de cada publicación. Esto sí»).

Compara la valoración con fuentes independientes y escribe `resultados_control.txt`. No cambia ningún dato. Uso:
    python control_antes_de_publicar.py            baja de nuevo Stock Analysis y la SEC (unos 20 minutos)
    python control_antes_de_publicar.py --guardado usa lo bajado (carpeta control_publicacion/, no se sube a GitHub)

1) Identidad: el P/E de Stock Analysis contra su propia capitalización ÷ ganancia, en las 322 y en todos los años (encontró a Embraer).
2) SEC: P/E, P/FCF y mediana del P/E recalculados con los balances oficiales (empresas de estados en dólares).
3) Puntaje rehecho con Stock Analysis en crudo: dónde cambia dos o más categorías.
4) Datos viejos: empresas que ya presentaron un balance más nuevo que el de la app.
Todo lo que aparece en la lista necesita una explicación escrita antes de publicar. FRENA si hay errores de identidad sin explicar.
"""
import copy
import datetime as dt
import json
import os
import re
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
CARPETA = os.path.join(AQUI, "control_publicacion")
CATS = ["PODRÍA ESTAR INFRAVALORADA", "TENDENCIA A INFRAVALORADA", "PARECE BIEN VALUADA", "TENDENCIA A SOBREVALORADA", "PODRÍA ESTAR SOBREVALORADA"]
RAT = {"per": "PE Ratio", "p_fcf": "P/FCF Ratio", "p_b": "PB Ratio", "ev_ebitda": "EV/EBITDA Ratio"}
SEC = {"ni": ["NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLoss", "ProfitLoss"],
       "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
       "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsToAcquireOtherPropertyPlantAndEquipment"]}
# Diferencias de identidad ya estudiadas, cada una con su porqué y hasta cuándo vale. Tener «algún ajuste» no alcanza como explicación.
EXPLICADAS = {
    ("CDE", "Current"): ("emitió acciones para comprar New Gold en marzo de 2026 (642 → 1.023 millones): el P/E por acción usa el promedio del año y la capitalización, las de hoy", "2027-06-30"),
    ("LAR", "Current"): ("causa sin averiguar; no afecta: la app no usa su P/E (el negocio opera a pérdida, va con valor estimado)", "2027-06-30"),
    ("BX", "Current"): ("varias clases: la ganancia es de la clase que cotiza y la capitalización suma todas", "2099-12-31"),
    ("SYY", "Current"): ("compró Jetro Restaurant Depot con acciones el 16/12/2026 (data/fusiones.json)", "2027-12-31"),
}
_d = dt.date.fromisoformat


def num(x):
    return float(x.replace(",", "").replace("%", "")) if isinstance(x, str) and re.match(r"^-?[\d,.]+%?$", x) else None


def _leer(n):
    try:
        with open(os.path.join(CARPETA, n), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _guardar(n, d):
    os.makedirs(CARPETA, exist_ok=True)
    with open(os.path.join(CARPETA, n), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)


def bajar_sa(tickers):
    from data import limpieza as L, stockanalysis as SA
    out = {}
    for t in tickers:
        b = f"https://stockanalysis.com/stocks/{t.lower().replace('-', '.')}/financials/"
        try:
            h1 = SA._fetch_html(b + "income-statement/", None)
            time.sleep(SA.REQUEST_DELAY)
            h2 = SA._fetch_html(b + "ratios/", None)
            time.sleep(SA.REQUEST_DELAY)
            m = re.search(r"Financials in millions ([A-Z]{3})", re.sub(r"<[^>]+>", "", h1 or ""))
            out[t] = {"inc": L._tablas(h1), "rat": L._tablas(h2), "mon_inc": m[1] if m else ""}
        except Exception as e:  # noqa: BLE001
            out[t] = {"error": str(e)[:80]}
    _guardar("sa.json", out)
    return out


def bajar_sec(tickers):
    import requests
    try:
        with open(".sec_contacto", encoding="utf-8") as f:
            contacto = f.read().strip()
    except OSError:
        contacto = "finanzas.medicos@gmail.com"
    with open("data/sec_company_tickers.json", encoding="utf-8") as f:
        cik = {v["ticker"]: v["cik_str"] for v in json.load(f).values()}

    def uno(t):
        for _ in range(3):
            try:
                r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[t]:010d}.json", headers={"User-Agent": f"TodoCedears {contacto}"}, timeout=60)
                if r.status_code == 404:
                    return t, None
                if r.status_code == 200:
                    u = r.json()["facts"].get("us-gaap") or {}
                    return t, {n: {x: [(y.get("start"), y["end"], y["val"], y["filed"]) for y in (u[x]["units"].get("USD") or []) if y["end"] >= "2020-06"]
                                   for x in cs if x in u} for n, cs in SEC.items()}
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)
        return t, None
    with ThreadPoolExecutor(4) as ex:
        d = dict(ex.map(uno, [t for t in tickers if t in cik]))
    _guardar("sec.json", d)
    return d


def ttm_sec(o):
    """(cierre, 12 meses, {cierre fiscal: valor}): último año + lo que va del año − el mismo período del año anterior."""
    mejor = None
    for vs in o.values():
        m = {}
        for s, e, v, f in vs:
            if s and ((s, e) not in m or f >= m[(s, e)][1]):
                m[(s, e)] = (v, f)
        an = {e: v[0] for (s, e), v in m.items() if 350 <= (_d(e) - _d(s)).days <= 380 and v[0]}
        if not an:
            continue
        u = max(an)
        h, val = u, an[u]
        c = [(s, e, v[0]) for (s, e), v in m.items() if e > u and abs((_d(s) - _d(u)).days) <= 10]
        if c:
            s, e, v = max(c, key=lambda z: z[1])
            p = [y[0] for (a, b), y in m.items() if abs((_d(b) - _d(e)).days + 365) <= 12 and abs((_d(a) - _d(s)).days + 365) <= 12]
            if p:
                h, val = e, an[u] + v - p[0]
        if mejor is None or h > mejor[0]:
            mejor = (h, val, an)
    return mejor


def motivo(r, m):
    """Ajuste aprobado que explica una diferencia, o ''."""
    x = []
    lim = r.get("limpieza") if isinstance(r.get("limpieza"), dict) else {}
    if lim.get(m):
        x.append("sin lo extraordinario")
    if m == "per" and r.get("per_continuas") is True:
        x.append("ganancia del negocio que sigue")
    if r.get("escision_proforma") is True or r.get("escision_etapa") in (1, 2):
        x.append("escisión")
    if r.get("fusion_registrada"):
        x.append("fusión")
    from data.capitalizacion import VARIAS_CLASES
    if r.get("ticker") in VARIAS_CLASES or r.get("ticker") == "IBKR":
        x.append("varias clases de acciones")
    if m == "ev_ebitda":
        x.append("EBITDA y EV propios")
    if r.get("cap_corregida"):
        x.append("capitalización corregida")
    return ", ".join(x)


def main(guardado=False):
    import pandas as pd
    from data import control_e2 as E2
    from scoring.engine import score_dataframe
    with open("data/cache_datos.json", encoding="utf-8") as f:
        filas = json.load(f)["data"]
    b = {r["ticker"]: r for r in filas}
    sa = (_leer("sa.json") if guardado else None) or bajar_sa(list(b))
    sec = (_leer("sec.json") if guardado else None) or bajar_sec(list(b))
    out, frena = [f"CONTROL ANTES DE PUBLICAR — {dt.datetime.now():%d/%m/%Y %H:%M} — {len(b)} empresas"], []

    # 1) identidad
    spot = {}
    for r in filas:
        q = re.search(r"Estados en ([A-Z]{3}) convertidos a USD \(fx spot ([\d.]+)", r.get("moneda_nota") or "")
        if q:
            spot[q[1]] = float(q[2])
    with open("data/historico/monedas.json", encoding="utf-8") as f:
        MON = json.load(f)["monedas"]

    def fx_de(mon, fin):
        """Tipo de cambio promedio de los 12 meses hasta el cierre (el que corresponde a la ganancia) y el del cierre."""
        serie = (MON.get(mon) or {}).get("usd_por_unidad") or {}
        v = [y for k, y in serie.items() if 0 <= (fin - _d(k)).days <= 366]
        u = [y for k, y in serie.items() if 0 <= (fin - _d(k)).days <= 20]
        return [z for z in (st.mean(v) if v else None, u[-1] if u else None) if z]
    raras, n = [], 0
    for t, r in b.items():
        x = sa.get(t) or {}
        cap, pe, ni = ((x.get("rat") or {}).get(k) or {} for k in ("Market Capitalization", "PE Ratio", "_"))
        ni = (x.get("inc") or {}).get("Net Income to Common") or (x.get("inc") or {}).get("Net Income") or {}
        m = re.search(r"([A-Z]{3})\s*$", x.get("mon_inc") or "")
        fx = 1.0 if not m or m[1] == "USD" else spot.get(m[1])
        for c, v in cap.items():
            v, p, g = num(v), num(pe.get(c)), num(ni.get("TTM" if c == "Current" else c))
            if not (v and p and g and g > 0 and fx):
                continue
            n += 1
            fxs = [fx]
            if fx != 1.0 and c != "Current":
                k = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4})\s*$", ((x.get("rat") or {}).get("Period Ending") or {}).get(c) or "")
                fxs = (fx_de(m[1], dt.datetime.strptime(k[1], "%b %d, %Y").date()) if k else []) or [fx]
            qs = [v / (g * z) for z in fxs]
            if not any(0.87 <= q / p <= 1.15 for q in qs):
                raras.append((t, c, p, qs[0]))
    out.append(f"\n1) IDENTIDAD DEL P/E: {n} períodos controlados, {len(raras)} no cierran")
    for t, c, p, q in raras:
        r, a = b[t], ((b[t].get("detalle") or {}).get("per") or {}).get("actual")
        bien = c == "Current" and a and abs(a / q - 1) < 0.1
        ex = EXPLICADAS.get((t, c))
        mot = "ya corregido en la app" if bien else (ex[0] if ex and str(dt.date.today()) <= ex[1] else "")
        if not mot:
            frena.append(f"{t} {c}: Stock Analysis {p:.1f}, su propia cuenta {q:.1f}")
        out.append(f"   {t:6} {c:8} Stock Analysis {p:7.1f}  cuenta {q:7.1f}  app {a}  {mot or '*** SIN EXPLICAR'}")

    # 2) SEC
    comp = {"per": [], "p_fcf": [], "mediana P/E": []}
    for t, o in sec.items():
        r = b.get(t)
        if not o or not o.get("ni") or not r or (r.get("moneda_estados") or "USD") != "USD" or not r.get("market_cap"):
            continue
        det, mc = r.get("detalle") or {}, r["market_cap"] / (r.get("fusion_factor") or 1)
        hoy = _d(str(r.get("fecha_dato") or dt.date.today())[:10])
        ni, ocf, cx = (ttm_sec(o.get(k) or {}) for k in ("ni", "ocf", "capex"))
        dato = lambda m, c="actual": _n((det.get(m) or {}).get(c))   # noqa: E731
        if ni and (hoy - _d(ni[0])).days < 200:
            if dato("per"):
                comp["per"].append((t, dato("per"), mc / ni[1] if ni[1] > 0 else None))
            caps = {k[5:]: num(v) for k, v in (((sa.get(t) or {}).get("rat") or {}).get("Market Capitalization") or {}).items()}
            per = ((sa.get(t) or {}).get("rat") or {}).get("Period Ending") or {}
            caps = {str(per.get(k, ""))[-4:]: num(v) for k, v in (((sa.get(t) or {}).get("rat") or {}).get("Market Capitalization") or {}).items() if k != "Current"}
            y = [caps[e[:4]] * 1e6 / v for e, v in sorted(ni[2].items()) if v > 0 and caps.get(e[:4])][-5:]
            if dato("per", "mediana") and (det.get("per") or {}).get("referencia") == "propia" and len(y) >= 3:
                comp["mediana P/E"].append((t, dato("per", "mediana"), st.median(y)))
        if ocf and cx and ocf[0] == cx[0] and (hoy - _d(ocf[0])).days < 200 and dato("p_fcf"):
            f = ocf[1] - cx[1]
            comp["p_fcf"].append((t, dato("p_fcf"), mc / f if f > 0 else None))
    out.append("\n2) CONTRA LA SEC")
    for k, v in comp.items():
        mal = [z for z in v if not z[2] or abs(z[1] / z[2] - 1) > 0.15]
        sin = [z for z in mal if not motivo(b[z[0]], "per" if "P/E" in k else k)]
        out.append(f"   {k}: {len(v)} comparables, {len(v) - len(mal)} coinciden, {len(mal) - len(sin)} con un ajuste aprobado (este control no prueba que alcance), {len(sin)} para mirar")
        out += [f"      {t:6} app {a:8.1f}  SEC {q and round(q, 1)}" for t, a, q in sin]

    # 3) puntaje en crudo
    F, usa = copy.deepcopy(filas), {}
    for r in F:
        q = (sa.get(r["ticker"]) or {}).get("rat") or {}
        for m, k in RAT.items():
            d = (r.get("detalle") or {}).get(m) or {}
            if _n(d.get("score")) is None or d.get("referencia") != "propia":
                continue
            x = q.get(k) or {}
            v = [z for z in [num(x[c]) for c in x if c.startswith("FY")][:5] if z and 0 < z < 2000]
            if num(x.get("Current")) and num(x["Current"]) > 0 and len(v) >= 3:
                r[f"{m}_actual"], r[f"{m}_mediana"] = num(x["Current"]), st.median(v)
                usa.setdefault(r["ticker"], []).append(m)
        r["historia_anual"] = {}
    d = {r["ticker"]: r for r in score_dataframe(pd.DataFrame(F)).to_dict(orient="records")}
    g = {t: abs(CATS.index(d[t]["categoria"]) - CATS.index(b[t]["categoria"])) for t in usa if d[t]["categoria"] in CATS and b[t]["categoria"] in CATS}
    out.append(f"\n3) PUNTAJE CON STOCK ANALYSIS EN CRUDO: {len(g)} comparables, {sum(v == 0 for v in g.values())} la misma categoría, "
               f"{sum(v == 1 for v in g.values())} a un escalón, {sum(v > 1 for v in g.values())} más lejos")
    for t in sorted(k for k, v in g.items() if v > 1):
        out.append(f"   {t:6} app {b[t]['score_total']:5}  crudo {d[t]['score_total']:5}  {'; '.join(sorted({motivo(b[t], m) for m in usa[t]} - {''})) or '*** SIN EXPLICAR'}")

    # 4) datos viejos: el múltiplo de Stock Analysis que guardó la app contra el de ahora
    viejas = []
    for t, r in b.items():
        q = (sa.get(t) or {}).get("rat") or {}
        a, h = _n(r.get("p_fcf_actual")), num((q.get("P/FCF Ratio") or {}).get("Current"))
        if a and h and str((r.get("fuentes") or {}).get("p_fcf", "")).startswith("Stock Analysis") and not r.get("ajuste_fusion") and abs(a / h - 1) > 0.25:
            viejas.append(f"{t} ({a:.0f} → {h:.0f})")
    out.append(f"\n4) P/FCF GUARDADO QUE YA CAMBIÓ MÁS DE 25 % (balance nuevo): {len(viejas)} {', '.join(viejas)}")
    out.append("\n" + ("FRENA: hay errores sin explicar\n   " + "\n   ".join(frena) if frena else "PASA: ningún error de identidad sin explicar."))
    txt = "\n".join(out)
    with open("resultados_control.txt", "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    print(txt)
    return 1 if frena else 0


def _n(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else None


if __name__ == "__main__":
    sys.exit(main("--guardado" in sys.argv))
