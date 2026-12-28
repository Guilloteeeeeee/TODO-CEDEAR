# Se corre desde la raíz: python auditoria/pronosticos/engranajes/5_textos.py <carpeta de trabajo, con aciertos.json, hoy.json, datos.json e index.html>
"""Los números escritos a mano en los párrafos de la página, contra los datos: si se rehace la prueba y cambia uno, acá salta."""
import json, re, sys
S = sys.argv[1]; A = json.load(open(S + "/aciertos.json")); H = json.load(open(S + "/hoy.json")); D = json.load(open(S + "/datos.json"))
t = open(S + "/index.html", encoding="utf-8").read(); t = t[t.index("<main>") - 6000:t.index('<script type="application/json"')]; t = re.sub(r"<[^>]+>", "", t).replace("\u00a0", " "); t = re.sub(r"\s+", " ", t)
c = lambda z, k: round(100 * z[k] / z["n"]); f = lambda v, d=0: f"{v:.{d}f}".replace(".", ",").replace("-", "−"); T, E, Y, M, C = A["total"], A["esp"], A["por_anio"], A["mudanzas"], H["cambian"]["1.0"]["cuales"]; ok = mal = 0
def hay(x):
    global ok, mal
    b = x in t; ok += b; mal += not b
    if not b: print("MAL no está:", x)
hay(f"acierta {c(T,'x100')} de cada 100 veces. La app de hoy, {c(T,'app')}."); hay(f"va de {A['marg']['x100'][1]:.0f} a {A['marg']['x100'][2]:.0f}")
hay(f"los aciertos suben de {c(E['0'],'app')} a {c(E['0'],'x100')}."); hay(f"suben de {c(E['3'],'app')} a {c(E['3'],'x100')}. Esperaban +{E['3']['esp']} % y pasó +{E['3']['paso']} %")
hay(f"por {f(A['toda_contra']['x25'][0],1)} de cada 100, con un intervalo de {f(A['toda_contra']['x25'][1],1)} a {f(A['toda_contra']['x25'][2],1)}"); hay(f"acertarías {A['siempre_cara']:.0f} de cada 100")
hay(f"Son {T['n']:,} compras de {T['emp']} empresas".replace(",", ".")); K = A["casillas"]; peor = [(z["x100"], z["app"]) for z in K.values() if z["x100"] < z["app"]]
hay(f"iguala o supera a la app en {len(K)-len(peor)} de los {len(K)}. En los otros dos queda a una o dos compras: {peor[0][0]} aciertos contra {peor[0][1]}, y {peor[1][0]} contra {peor[1][1]}.")
z = A["caras_suben"]; hay(f"De {z['n']} que la app daba por caras"); hay(f"un año después {z['v'][0]+z['v'][1]} no lo eran: {z['v'][0]} estaban baratas y {z['v'][1]} razonables"); hay(f"apenas caras, {A['tercios'][2]} de cada 100 no lo eran; entre las muy caras, {A['tercios'][0]}.")
hay(f"De las {A['rescate']['x100'][0]} caras que rescató, {A['rescate']['x100'][1]} no lo eran. Y de las {M['12']['n']} que pasó de razonables a baratas, solo una terminó cara"); assert M["12"]["v"][2] == 1
hay("; ".join(f"{y}, {c(Y[y],'app')} y {c(Y[y],'x100')}" for y in ("2022", "2023", "2024", "2025"))); hay(f"acertó {100*A['tal']['tal']/T['n']:.0f} de cada 100 y la app {100*A['tal']['app']/T['n']:.0f}")
hay(f"fue de {A['error_analistas']['semis'][1]:.0f} %, contra {A['error_analistas']['resto'][1]:.0f} % en el resto"); n = H["cambian"]["1.0"]["lado"]; hay(f"Las {n} que cambian hoy")
for k, q in (("02", "De cara a barata"), ("01", "De cara a razonable"), ("12", "De razonable a barata"), ("21", "De barata a razonable"), ("10", "De razonable a cara")):
    hay(f"{q} ({len(C[k])}):"); i = t.index(f"{q} ({len(C[k])}):"); l = t[i:t.index(".", i)].split(":")[1]; m = len(re.split(r", | y ", l.strip())); ok += m == len(C[k]); mal += m != len(C[k])
    if m != len(C[k]): print("MAL", q, m, len(C[k]), l)
s = [m for m in H["sin"].values() if m != "valor estimado"]; hay(f"Las {len(s)} que siguen contra su historia"); hay("Seis tienen menos de 3 analistas"); assert sum(m.startswith("menos") for m in s) == 6; hay(f"A las otras {len(s)-6} no se les")
print("OK", ok, "MAL", mal)
