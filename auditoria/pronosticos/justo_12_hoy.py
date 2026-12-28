# Se corre desde la raíz: python auditoria/pronosticos/justo_12_hoy.py <carpeta de trabajo>
"""Las empresas de la app HOY, contando nada, una parte o toda la suba que esperan los analistas (la baja, siempre entera; la suba no cuenta si en 90 días bajaron su pronóstico más de 10 %).
Deja <carpeta>/hoy.json (la página de los engranajes y la planilla) y dice cuáles cambian de etiqueta."""
import collections, contextlib, io, json, sys
S = sys.argv[1]; sys.path.insert(0, "."); __file__ = "tests/test_precio_justo.py"
src = open(__file__, encoding="utf-8").read()
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src[:src.index("# ----------------------------------------------------------------------------------------------------------- 1)")], "t", "exec"))
PARTES = [round(.05 * i, 2) for i in range(21)]; lado = lambda s: 2 if s >= 58 else 1 if s >= 42 else 0; cinco = lambda s: 4 if s >= 70 else 3 if s >= 58 else 2 if s >= 42 else 1 if s >= 30 else 0
E, sin = {}, {}
for t, r in C.items():
    if r.get("valor_especial") is True:
        sin[t] = "valor estimado"; continue
    e = emp(t); c = {m: q[0] for m, q in e.crecimientos(cruda=True).items()}; b = bool(e.lo_bajaron()) and r.get("por_ventas") is not True; u = PJ.valuar(r, c, 1.0) if c else None
    if not u:
        sin[t] = "menos de 3 analistas" if e.n < AD.MIN_ANALISTAS else "sin un cálculo en el que confiar"; continue
    v = {str(p): PJ.valuar(r, c, 0.0 if b else p) for p in PARTES}
    E[t] = {"px": r["precio_actual"], "app": [r["score_total"], r["fair_value"]], "un": u["en_un_anio"], "sin_regla": [u["score"], u["fair_value"]], "n": e.n, "bajaron": b, "crece": c, "med": e.tres_mediciones(),
            "g": e.ventas() if r.get("por_ventas") is True else e.ffo if e.ffo is not None else e.ganancia(cruda=True), "que": "ventas" if r.get("por_ventas") is True else "ffo" if e.ffo is not None else "ganancia",
            "desde": str(e.desde), "partes": {k: [q["score"], q["fair_value"]] for k, q in v.items()}}
M = {}
for p in PARTES:
    m = collections.defaultdict(list)
    for t, d in E.items():
        a, b = lado(d["app"][0]), lado(d["partes"][str(p)][0])
        if a != b: m[f"{a}{b}"].append(t)
    M[str(p)] = {"lado": sum(map(len, m.values())), "categoria": sum(cinco(d["app"][0]) != cinco(d["partes"][str(p)][0]) for d in E.values()), "cuales": {k: sorted(v) for k, v in m.items()}}
json.dump({"empresas": E, "sin": sin, "cambian": M}, open(S + "/hoy.json", "w"), ensure_ascii=False)
print(len(E), "con pronóstico;", collections.Counter(sin.values()))
for p in ("0.0", "0.1", "0.25", "0.5", "0.75", "1.0"): print(f"cuenta {float(p):.0%} de la suba: cambian de lado {M[p]['lado']}, de categoría {M[p]['categoria']}", {k: len(v) for k, v in M[p]["cuales"].items()})
print("con toda la suba (0 = cara, 1 = razonable, 2 = barata):", M["1.0"]["cuales"])
