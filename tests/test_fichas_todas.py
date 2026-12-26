"""24/12/2026 — Arma TODAS las solapas de las 322 fichas con lo guardado y busca textos rotos y números que se contradicen en la misma pantalla.
Nació al leer las fichas de punta a punta para el manual: aparecieron errores que ningún control de cuentas veía («el PER quedó en 0,1» en Toyota,
«Próximo pago» con fecha pasada, ROE de +302 % en Boeing con pérdidas, Realty Income «creció 21,5 %»)."""
import ast
import collections
import datetime as dt
import html as H
import json
import os
import re
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", str(m)[:900])


from data import af_v4 as AF, fichas as FI, historial_precios as HP, historico as HI, moneda as MO, paquetes_yahoo as PQ, recesion as RC, \
    rendimiento as R, score_dividendo as SDV, yahoo_extra as YX, yahoo_limpio as YL, precios_vivos as PVI  # noqa: E402
from ui import ficha as F, precio_vs as PV  # noqa: E402

src = open("app.py", encoding="utf-8").read()
ns = {}
exec(compile(ast.Module([n for n in ast.parse(src).body if (isinstance(n, ast.FunctionDef) and n.name == "traducir_pais")
                         or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PAISES_ES")], []), "app", "exec"), ns)

cache = json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]
sd = SDV.cargar()["datos"]
for r in cache:
    r["pais"] = ns["traducir_pais"](r.get("pais"))
    r["seg_div"], r["seg_div_cat"] = (sd.get(r["ticker"]) or {}).get("score"), (sd.get(r["ticker"]) or {}).get("categoria")
df = pd.DataFrame(cache)
P = PQ.cargar()[0]
arch, sp, pm = HI.leer("estados.json", {}), HI.leer("splits.json", {}), HI.leer("precios_mensuales.json", {})
fich = json.load(open("data/fichas.json", encoding="utf-8"))["datos"]
ma = json.load(open("data/multiplos_anuales.json", encoding="utf-8"))
ma = ma.get("datos", ma)
af = json.load(open("data/analisis_fundamental.json", encoding="utf-8"))["datos"]
ROTO = re.compile(r"\bnan\b|\bNaN\b|\bNone\b|\binf\b|\bNaT\b|undefined|\{[a-z_]+\}|\bTrue\b|\bFalse\b|&amp;(?:nbsp|#36|lt|gt)|--")


def texto(h):
    h = re.sub(r"<style.*?</style>|<script.*?</script>|<svg.*?</svg>|<title>.*?</title>", " ", h, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h)))


errores, rotos, T, EST = [], [], {}, {}
for r in cache:
    t, f, paq = r["ticker"], fich.get(r["ticker"]) or {}, P.get(r["ticker"]) or {}
    est = paq.get("estados") or {}
    fam = (est.get("fuentes") or {}).get("familia_ebitda")
    est = escrito = HI.estados_completos(t, est, archivo=arch, splits=sp.get(t, []))
    if est:
        est = YX.reparar_roic(YX.ratios_completos(YX.operativo_unico(est, fam)))
        est = {**est, "moneda": MO.moneda_estados(t, est.get("moneda"))}
    EST[t] = est
    div, a, merc = paq.get("dividendos") or {}, af.get(t), FI.mercado_y_adr(t, f, None)[0]
    solapas = {
        "encabezado": lambda: F.encabezado_html(r, {}, f, None, None),
        "resumen": lambda: F.tab_resumen(r, f, merc, agenda=paq.get("agenda"), estados=est),
        "analisis": lambda: F.tab_analisis(r, af=a, estados=(AF.estados_del_informe(est, escrito) if a and AF.escrito_antes(a) else est),
                                           universo=set(df["ticker"]), historial=None, dividendos=div, bono10=4.5),
        "valuacion": lambda: F.tab_valuacion(r, f, anuales=ma.get(t)),
        "precio_vs": lambda: PV.precio_vs_html(t, est, (pm.get(t) or {}).get("m") or {}, r.get("precio_actual"), f.get("mes_cierre_fiscal")),
        "dividendos": lambda: F.tab_dividendos(r, div, div.get("recesion") or {"dividendo": HP.dividendo_recesion((div.get("trayectoria") or {}).get("anuales"))}),
        "competidores": lambda: F.tab_competidores(r, df, P),
        "directivos": lambda: F.tab_directivos(paq.get("gobierno"), None),
        "accionariado": lambda: F.tab_accionariado(paq.get("gobierno")),
        **{f"estados {k}": (lambda k=k: F.tab_estados_parte(est, k, ticker=t)) for k, _n, _c in F.PARTES_ESTADOS}}
    for n, arma in solapas.items():
        try:
            T[(t, n)] = x = texto(arma() or "")
        except Exception as e:  # noqa: BLE001
            errores.append(f"{t} {n}: {e!r}"[:140])
            continue
        rotos += [f"{t} {n}: …{x[max(0, m.start() - 30):m.end() + 20]}…" for m in ROTO.finditer(x)]
chk(not errores, f"todas las solapas se arman ({len(errores)}: {errores[:8]})")
chk(not rotos, f"sin textos rotos ({len(rotos)}: {rotos[:8]})")
chk(len(T) >= 322 * 13, f"322 fichas × 13 partes ({len(T)})")
# coma decimal y punto de miles en toda la ficha (un punto con una o dos cifras detrás es un decimal a la inglesa). Quedan afuera los textos: la
# descripción de la empresa (resumen, traducida de Yahoo) y el Análisis Fundamental
PUNTO = re.compile(r"(?<![\d.,/])\d{1,3}(?:,\d{3})*\.\d{1,2}(?![\d./])")
con_punto = [f"{t} {n}: …{x[max(0, m.start() - 25):m.end() + 12]}…" for (t, n), x in T.items() if n not in ("resumen", "analisis", "directivos") for m in PUNTO.finditer(x)]
chk(not con_punto, f"los números van con coma decimal ({len(con_punto)}: {con_punto[:12]})")

# --- el mismo número en dos lugares de la ficha
fuera = []
for r in cache:
    m = re.search(r"PER \(cuántos años de ganancia pagás\) (?:quedó casi igual, en|pasó de [\d,.]+ a) ([\d,]+)", T.get((r["ticker"], "precio_vs"), ""))
    lim = r.get("limpieza") if isinstance(r.get("limpieza"), dict) else {}
    pe = (lim.get("per") or {}).get("hoy") if isinstance(lim.get("per"), dict) else r.get("per_actual")
    if m and pe and not r.get("escision_proforma") and abs(float(m[1].replace(",", ".")) / pe - 1) > 0.35:
        fuera.append(f"{r['ticker']} gráfico {m[1]} ficha {pe:.1f}")
chk(len(fuera) <= 8, f"el PER del gráfico «precio contra fundamentales» es el de la valuación ({len(fuera)}: {fuera})")
hoy = dt.date.today()
futuro = []
for (t, n), x in T.items():
    m = re.search(r"(Próximo|Último) pago .*?ex-dividendo (\S+) Fecha de pago (\S+)", x) if n == "dividendos" else None
    if m:
        d = [dt.datetime.strptime(z, "%d/%m/%Y").date() if "/" in z else None for z in (m[2], m[3])]
        if (m[1] == "Próximo") != any(z and z >= hoy for z in d) or (d[0] and d[1] and d[1] < d[0]):
            futuro.append(f"{t} {m[0]}")
chk(not futuro, f"«Próximo pago» solo con fecha futura y el pago nunca antes que el corte ({futuro[:6]})")
contra = [t for t, d in sd.items() if ((d.get("cifras") or {}).get("aumentos") or 0) >= 1 and ((d.get("cifras") or {}).get("crec") or {}).get("1", 0) < -1]
chk(not contra, f"nadie dice «N años seguidos de aumentos» y «creció negativo» a la vez ({contra})")
roe = []
for t, e in EST.items():
    fil = lambda g, k: dict(zip((e.get(g) or {}).get("anios") or [], next((x[1] for x in (e.get(g) or {}).get("filas") or [] if x[0] == k), [])))  # noqa: E731
    pat, ro = fil("balance", "Patrimonio neto"), fil("ratios", "Retorno sobre el patrimonio (ROE)")
    roe += [t for a, v in ro.items() if v is not None and pat.get(a) is not None and pat[a] <= 0]
chk(not roe, f"sin ROE cuando el patrimonio es negativo ({sorted(set(roe))[:10]})")
chk("Aumentó" in T[("GSK", "dividendos")] and "en la moneda de la empresa" in T[("GSK", "dividendos")], "GSK: aumentó en la recesión (en libras)")
m = re.search(r"Payout de ganancias (\d+)%", T[("TM", "dividendos")])
chk(m and 24 <= int(m[1]) <= 36, f"Toyota reparte cerca de 29 % de lo que gana, no 14 % ({m and m[0]})")

# --- piezas
hd = HI.leer("dividendos.json", {})
o = YX.trayectoria_dividendos(YX.serie_completa("O", [tuple(x) for x in hd["O"]]), dt.date(2026, 12, 24))
chk(o["pagos_anio"] == 12 and 0.02 < o["cagr"][1] < 0.04, f"Realty Income: mensual y creció cerca de 3 % ({o['pagos_anio']}, {o['cagr'][1]:.3f})")
s = [(dt.date(y, m, 15), 1.0) for y in range(2015, 2026) for m in (3, 6, 9, 12)]
corrida = [p for p in s if p[0] != dt.date(2020, 12, 15)] + [(dt.date(2021, 1, 4), 1.0)]
c = collections.Counter(y for y, _f, _m in YX.anio_de_cada_pago(corrida))
chk(c[2020] == 4 and c[2021] == 4, f"un pago que cae el 4 de enero cuenta en el año al que le falta ({c[2020]}, {c[2021]})")
c = collections.Counter(y for y, _f, _m in YX.anio_de_cada_pago(s))
chk(all(c[y] == 4 for y in range(2015, 2026)), "sin pagos corridos no cambia nada")
w = YX.trayectoria_dividendos(YX.serie_completa("WDC", [tuple(x) for x in hd["WDC"]]), dt.date(2026, 12, 24))
chk(dict(w["anuales"]).get(2022) == 0 and w["pagos_anio"] == 4, f"Western Digital: años sin pagar en 0 y paga por trimestre ({w['anuales'][-5:]}, {w['pagos_anio']})")
chk(RC.dividendo("GSK", YX.serie_completa("GSK", [tuple(x) for x in hd["GSK"]]), "GBP", "United Kingdom") == {"dividendo": "aumento", "moneda": "GBP"},
    "recesión en libras")
chk(RC.dividendo("KO", YX.serie_completa("KO", [tuple(x) for x in hd["KO"]]), "USD", "United States") == {"dividendo": "aumento", "moneda": "USD"}, "recesión en dólares")
fila = [{"ticker": "AKO-B", "precio_actual": 28.85, "dividend_yield_actual": 0.0371, "annual_dividend": 1.07, "fuentes": {"dividend_yield": "Yahoo"}}]
R.corregir(fila, lambda t: [["2026-05-08", 0.751], ["2026-08-21", 0.364], ["2026-10-23", 0.247], ["2026-12-11", 0.325]], dt.date(2026, 12, 24), {}, {})
chk(abs(fila[0]["dividend_yield_actual"] - 0.0585) < 0.0002, f"Andina: rendimiento con lo pagado en 12 meses ({fila[0]['dividend_yield_actual']})")

# columnas que Yahoo publica a medio cargar
F4 = [pd.Timestamp(x) for x in ("2026-11-30", "2026-08-31", "2026-05-31", "2026-02-28", "2025-11-30")]
q = pd.DataFrame({k: [22e9, 19e9, 18e9, 17e9, 16e9] if k == "Total Revenue" else [None, 3e9, 3e9, 3e9, 3e9] for k in
                  ["Total Revenue", "Net Income", "Operating Income", "Tax Provision", "Pretax Income", "Gross Profit"]}, index=F4).T
q.loc["Diluted EPS"] = [1.6, 1.1, 1.1, 1.0, 1.0]
z = YL.limpiar("quarterly_income_stmt", q)
chk(list(z.columns)[0] == F4[1] and "Diluted EPS" not in z.index and "Total Revenue" in z.index, "Oracle: el trimestre con seis renglones no se usa todavía")
chk(YL.limpiar("ttm_income_stmt", q.iloc[:, :1]) is None, "los 12 meses con seis renglones tampoco")
chk(YL.limpiar("quarterly_income_stmt", q.iloc[:, 1:]).shape[1] == 4 and YL.limpiar("history", 5) == 5, "lo completo queda como viene")


class Falso:
    info = {"a": 1}
    quarterly_income_stmt = q


chk(YL.limpio(Falso()).info == {"a": 1} and list(YL.limpio(Falso()).quarterly_income_stmt.columns)[0] == F4[1]
    and getattr(YL.limpio(Falso()), "ttm_cashflow", None) is None, "el envoltorio pasa lo demás sin tocar")

# la ficha usa los estados guardados (controlados), no los de Yahoo en vivo
chk("bajar_paquete(ticker, estados=con_estados)" in src and src.count("_yx.bajar_paquete(ticker)") == 0, "app.py: estados siempre del archivo controlado")
tk = Falso()
tk.info = {"financialCurrency": "USD", "trailingEps": 1}
tk.dividends = pd.Series(dtype=float)
x = YX.bajar_paquete("XX", timeout=5, ticker_obj=tk, estados=False)
chk(x["info_ok"] and x["estados"] == {} and "sa" not in x, "sin estados: no pide balances ni Stock Analysis")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
