"""¿Cuánto aciertan los analistas y sirve usarlos para elegir? Medido con pronósticos reales (27/12/2026, preguntas de Guille). Los resultados, en LEEME.md.
Uso (desde la carpeta de la app): python auditoria/pronosticos/real_2_medir.py CARPETA   (la misma de real_1_bajar.py; usa también control_publicacion/sa.json)"""
import datetime as dt
import json
import os
import re
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, os.getcwd())
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from control_antes_de_publicar import num  # noqa: E402
from data import limpieza as LI  # noqa: E402

B = sys.argv[1]
leer = lambda r: json.load(open(r, encoding="utf-8"))  # noqa: E731
C = {r["ticker"]: r for r in leer("data/cache_datos.json")["data"]}
APP, OTRAS = leer("control_publicacion/sa.json"), {k: v for k, v in leer(os.path.join(B, "sa_otras.json")).items() if v.get("rat")}
EST = {True: leer("data/estimaciones_analistas.json")["datos"], False: leer(os.path.join(B, "est_otras.json"))}
MES = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
por = lambda x: f"{100 * x:+.0f}%"  # noqa: E731


def fecha(x):
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})", str(x or ""))
    return dt.date(int(m[3]), MES[m[1]], int(m[2])) if m else None


def tasa(i):
    p, x = i.get("Pretax Income") or {}, i.get("Income Tax Expense") or {}
    v = [num(x.get(c)) / num(a) for c, a in p.items() if num(a) and num(a) > 0 and num(x.get(c)) is not None and 0 <= num(x[c]) / num(a) <= LI.TASA_MAX]
    return float(np.median(v)) if len(v) >= 2 else LI.TASA_RESPALDO


# --- una fila por cierre: lo que ganó (sin lo de una sola vez) y lo que esperaban ganar en los 12 meses siguientes
F = []
for app, base in ((True, APP), (False, OTRAS)):
    for t, v in base.items():
        i, q = v.get("inc") or {}, v.get("rat") or {}
        if not q.get("Forward PE") or v.get("mon_inc") not in ("USD", "", None) or (app and (C[t].get("moneda_estados") or "USD") != "USD"):
            continue
        k, mi, pf = tasa(i), i.get("Minority Interest in Earnings") or {}, i.get("Preferred Dividends & Other Adjustments") or {}
        ni, sh, eb = i.get("Net Income to Common") or i.get("Net Income") or {}, i.get("Shares Outstanding (Diluted)") or {}, i.get("EBT Excluding Unusual Items") or {}
        for c in q.get("Period Ending") or {}:
            if str(c).startswith("FY"):
                n, e = num(ni.get(c)), num(eb.get(c))
                F.append(dict(app=app, t=t, fin=fecha(q["Period Ending"][c]), fpe=num(q["Forward PE"].get(c)), pe=num((q.get("PE Ratio") or {}).get(c)), ni=n, sh=num(sh.get(c)),
                              lim=e * (1 - k) + (num(mi.get(c)) or 0) - (num(pf.get(c)) or 0) if e is not None else n))
D = pd.DataFrame(F)
D = D[D.fin.notna()].sort_values(["app", "t", "fin"]).reset_index(drop=True)
D["eps"], D["epsi"] = D.lim / D.sh, D.ni / D.sh
D["fw"] = np.where((D.epsi > 0) & D.pe.notna(), D.epsi * D.pe / D.fpe, np.nan)
for c in ("eps", "fin"):
    D[c + "1"] = D.groupby(["app", "t"])[c].shift(-1)
seguido = pd.Series([isinstance(a, dt.date) and isinstance(b, dt.date) and 340 <= (b - a).days <= 390 for a, b in zip(D.fin, D.fin1)], index=D.index)
ult = D.groupby(["app", "t"]).tail(1).set_index(["app", "t"]).eps.to_dict()


def vara(a, t):
    """la ganancia del último año cerrado según los analistas ÷ la nuestra: 1 = miden lo mismo"""
    s, m = (EST[a].get(t) or {}).get("anterior"), ult.get((a, t))
    return s / m if s and m and s > 0 and m > 0 else np.nan


V = {k: vara(*k) for k in set(zip(D.app, D.t))}
D["d"] = [V[k] for k in zip(D.app, D.t)]
D["n"] = [(EST[a].get(t) or {}).get("analistas") or 0 for a, t in zip(D.app, D.t)]
D["esp"], D["paso"] = D.fw / D.eps - 1, D.eps1 / D.eps - 1
D["g"] = ((1 + D.esp) / D.d - 1).where(D.d.between(.4, 2.5))                    # lo que esperaban, llevado a nuestra vara
Z = D[(D.eps > 0) & D.esp.notna() & D.paso.notna() & seguido]
M = Z[(Z.d - 1).abs() <= .10]

print(f"1) ¿EXAGERAN? {len(Z)} casos de {Z.groupby('app').t.nunique().sum()} empresas, cierres de 2021 a 2025, a un año")
for nom, x in (("todas, cada una en su vara", Z), ("misma vara (hasta 10 % de diferencia)", M), ("   las de la app", M[M.app]), ("   las que no están", M[~M.app])):
    print(f"   {nom:40} {len(x):4} casos: esperaban {por(x.esp.median())}, pasó {por(x.paso.median())}; esperaban que bajara {100 * (x.esp < 0).mean():.0f}%, bajó {100 * (x.paso < 0).mean():.0f}%")
for nom, x in (("esperaban una baja de más de 5 %", Z[Z.esp < -.05]), ("el resto", Z[Z.esp >= -.05]), ("esperaban de −5 a 0 %", Z[Z.esp.between(-.05, 0)]), ("misma vara: esperaban subir más de 10 %", M[M.esp > .10])):
    print(f"   {nom:40} {len(x):4} casos: esperado {por(x.esp.median())}, pasó {por(x.paso.median())}; ganó menos {100 * (x.paso < 0).mean():.0f}%")

print("\n2) ¿QUÉ PARTE CREERLES? Error típico (y sesgo) según la parte que se les cree, misma vara")
for nom, x in (("si esperan que suba", M[M.esp > 0]), ("si esperan que baje", M[M.esp < 0])):
    x, o = x[x.eps1 > 0], []
    for m in (0, .5, .75, 1, 1.25):
        e = np.log(x.eps1 / (x.eps * (1 + m * x.esp).clip(lower=.05)))
        o.append(f"{100 * m:.0f}%: {100 * (np.exp(e.abs().median()) - 1):.1f} ({100 * (np.exp(e.median()) - 1):+.1f})")
    print(f"   {nom} ({len(x)} casos): " + " · ".join(o))

print("\n3) ¿CUÁNTOS ANALISTAS HACEN FALTA? (la cantidad de hoy)")
x = Z[(Z.eps1 > 0) & Z.g.notna()].assign(e=lambda q: np.log((q.fw / q.d) / q.eps1), nada=lambda q: np.log(q.eps / q.eps1))
for a, b in ((1, 2), (3, 4), (5, 9), (10, 19), (20, 99)):
    q = x[x.n.between(a, b)]
    print(f"   {a} a {b}: {len(q)} casos, {q.t.nunique()} empresas; error típico {100 * (np.exp(q.e.abs().median()) - 1):.0f}% (suponiendo que gana lo mismo que el año anterior, {100 * (np.exp(q.nada.abs().median()) - 1):.0f}%)")

print("\n4) ¿SIGUEN BAJANDO? Entre hace 90 días y hoy (hace falta el pronóstico de hace 30 días: solo con dos_app.json y dos_otras.json en CARPETA)")
R = []
for n in ("dos_app.json", "dos_otras.json"):
    try:
        for v in leer(os.path.join(B, n)).values():
            q = ((v or {}).get("def") or {}).get("+1y") or {}
            if None not in (q.get("avg"), q.get("h30"), q.get("h90")) and min(q["avg"], q["h30"], q["h90"]) > 0 and (q.get("n") or 0) >= 3:
                R.append((q["h30"] / q["h90"] - 1, q["avg"] / q["h30"] - 1))
    except (OSError, ValueError):
        pass
if R:
    p, u = np.array(R).T
    for nom, m in (("bajaron más de 10 %", p < -.10), ("bajaron de 1 a 10 %", (p >= -.10) & (p < -.01)), ("casi igual", abs(p) <= .01), ("subieron", p > .01)):
        print(f"   entre hace 90 y 30 días {nom:22} {int(m.sum()):3} empresas; en los últimos 30 volvieron a bajar {100 * (u[m] < -.001).mean():.0f}% (cambio mediano {100 * np.median(u[m]):+.1f}%)")

# --- ¿sirve para elegir? Compras de cada 30 de junio, con el pronóstico del cierre anterior
Y = pd.read_pickle(os.path.join(B, "x4.pkl"))
W = Y[Y.y.between(2022, 2025)].copy()
K = {(r.app, r.t, r.fin): r for r in D.itertuples()}


def busca(a, t, f):
    f = dt.date.fromisoformat(f)
    return next((K[(a, t, f + dt.timedelta(days=k))] for k in range(-10, 11) if (a, t, f + dt.timedelta(days=k)) in K), None)


H = [busca(a, t, f) for a, t, f in zip(W.app, W.t, W.fin)]
for c in ("g", "esp", "paso", "lim"):
    W[c] = [getattr(z, c) if z is not None else np.nan for z in H]
W = W[W.g.notna()]
cien = lambda x, c: 100 * (1 + x.dropna(subset=[c]).groupby("y")[c].mean().mean())  # noqa: E731
print(f"\n5) EL AVISO «esperan que gane menos» en las baratas contra su historia (compras de junio de 2022 a 2025)")
q = W[W.score >= 58]
for nom, m in (("con aviso", q.g < 0), ("sin aviso", q.g >= 0)):
    print(f"   {nom}: {int(m.sum())} compras; después ganaron menos {100 * (q[m].paso.dropna() < 0).mean():.0f}%; 100 dólares → {cien(q[m], 'r1'):.0f} a un año, {cien(q[m], 'r3'):.0f} a tres")
print("\n6) ¿ELEGIR POR LO ESPERADO ELIGE MEJOR? El tercio más barato de cada junio")
W["ya"] = W.lim * 1e6 / W.cap
W["ade"] = W.ya * (1 + W.esp)
x = W[W.ya.between(0, .5, inclusive="neither")]
print(f"   {len(x)} compras de {x.t.nunique()} empresas; comprar todas: {cien(x, 'r1'):.0f} a un año, {cien(x, 'r3'):.0f} a tres")
for c, nom in (("ya", "por lo ya ganado"), ("ade", "por lo esperado")):
    w = x.assign(q=x.groupby("y")[c].transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False)))
    print(f"   {nom}: las más baratas {cien(w[w.q == 2], 'r1'):.0f} a un año y {cien(w[w.q == 2], 'r3'):.0f} a tres; las más caras {cien(w[w.q == 0], 'r1'):.0f} y {cien(w[w.q == 0], 'r3'):.0f}")
