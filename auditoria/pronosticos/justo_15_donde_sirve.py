"""28/12/2026. Dónde acierta más la propuesta (la baja y la suba enteras) y si lo que cambiaría hoy se parece a lo que se probó.
Uso: python auditoria/pronosticos/justo_15_donde_sirve.py CARPETA_DE_DATOS [caché puntuado con VALORACION_CON_ANALISTAS = True]
El segundo archivo se hace en una copia de la app (git archive), con la llave en True y python rescorar_cache.py. Resultado en LEEME.md."""
import sys, os, json
CACHE_ENCENDIDO = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = sys.argv[:2]
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), "."]
import justo_10_medida as M
from justo_10_medida import *
J.PESO.update({g: {k: w for k, w in v.items() if k != "peg"} for g, v in J.PESO.items()})
X = M.compras(); X = X[X.g1.notna()].reset_index(drop=True)
Z = np.array([J.nota(q, J.PESO[q.sec], fr=(0, 1.0)) for q in X.assign(esp=X.g1).itertuples()])
D = X.copy(); D[["app", "tal", "baja", "toda", "v", "va"]] = Z
v, a, t = L(D.v), L(D.app), L(D.toda); g = 1 + D.g1.values
pc = lambda x: round(100 * float(np.mean(x)), 1)
print("todas", len(D), "app", pc(a == v), "toda", pc(t == v))
for d, h in ((0, .95), (.95, 1.1), (1.1, 1.25), (1.25, 1.4), (1.4, 99)):
    m = (g >= d) & (g < h); print(f"esperan ganancia x {d} a {h}: n {m.sum()} app {pc((a == v)[m])} toda {pc((t == v)[m])}")
s = (D.sec == "Semiconductores").values
for n, m in (("semiconductores", s), ("… con suba de 40 % o más", s & (g >= 1.4)), ("el resto", ~s)):
    print(n, m.sum(), "app", pc((a == v)[m]), "toda", pc((t == v)[m]))
m = (a == 0) & (t == 2); print("salta de cara a barata:", m.sum(), "| de verdad fue barata, razonable, cara:", [int((v[m] == k).sum()) for k in (2, 1, 0)]); print(D[m][["t", "y", "app", "toda", "v"]].round(0).to_string(index=False))
if CACHE_ENCENDIDO:
    R = json.load(open(CACHE_ENCENDIDO))["data"]; h = [(r["grupo_valuacion"], x) for r in R if isinstance(r.get("adelanto"), dict) and (x := r["adelanto"]["crece"].get("per"))]
    print("hoy, esperan 40 % o más:", round(100 * np.mean([x >= 1.4 for _, x in h]), 1), "% de", len(h), "| en la prueba", pc(g >= 1.4), "%")
    c = [x for q, x in h if q == "Semiconductores"]; print("semiconductores hoy:", len(c), "con 40 % o más:", sum(x >= 1.4 for x in c), "mediana", round(float(np.median(c)), 2))
