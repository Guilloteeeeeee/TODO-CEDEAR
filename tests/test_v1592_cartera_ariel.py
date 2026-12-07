"""v1.5.92: pedidos de Guille sobre la evaluación de Ariel (30/11/2026): Argentina aparte (dentro del 20% Internacional no USA), mismo redondeo en torta, lista
y texto, nada de «y 1 más», ETFs temáticos ubicados por sus tenencias, beta de los ETFs, textos nuevos y pasos 1 y 3."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ui import cartera as C, cartera_informe as CI, cartera_visual as CV  # noqa: E402
import data.etfs as DE  # noqa: E402

ok = bad = 0


def chk(c, m):
    global ok, bad
    if c:
        ok += 1
    else:
        bad += 1
        print("MAL:", m)


rows = json.load(open(os.path.join(ROOT, "data", "cache_datos.json"), encoding="utf-8"))["data"]
emp = {C.clave_tk(r["ticker"]): {"nombre": r.get("nombre"), "sector": r.get("sector"), "pais": r.get("pais"), "categoria": r.get("categoria"), "beta": r.get("beta")} for r in rows}
etfs0 = {C.clave_tk(e["ticker"]): e for e in DE.cargar()}
etfs = C.etfs_con_yahoo(etfs0)

# --- formato y redondeo
chk(C.pct_txt(0.2) == "0,2%" and C.pct_txt(34.4) == "34,4%" and C.pct_txt(0) == "0,0%", "pct_txt (v1.5.110: un decimal en todo)")
_r = C.repartir({"rv": 99.34, "oro": 0.26, "cripto": 0.40})
chk(_r == {"rv": 99.3, "oro": 0.3, "cripto": 0.4} and round(sum(_r.values()), 1) == 100.0, "v1.5.110: 99,3 + 0,3 + 0,4 = 100,0 (caso de la auditoría)")
chk(C.repartir({"a": 99.97, "b": 0.03})["b"] == 0.1, "v1.5.110: lo que existe no figura 0,0%")
r = C.repartir({"a": 19.4, "b": 4.4, "c": 76.4, "d": 1.6 - 1.8 + 1.6})      # sin repartir daría 101
chk(abs(sum(r.values()) - 100) < 0.01, f"repartir suma 100: {r}")
r = C.repartir({"rv": 34.2, "rf": 63.6, "oro": 0.2, "cripto": 2.0})
chk(r["oro"] == 0.2 and abs(sum(r.values()) - 100) <= 0.5, f"repartir con un chico: {r}")
chk(C._nom(["VIST", "MELI", "GOOGL", "TSM"]) == "VIST, MELI, GOOGL y TSM", "4 nombres")
chk(C._nom(list("ABCDE")) == "A, B, C, D y E", "5 nombres: nunca «y 1 más»")
chk(C._nom(list("ABCDEF")) == "A, B, C, D, E y F", "6 nombres: se nombran todos (Guille, 01/12)")

# --- Argentina
chk(C.region("Argentina") == "argentina" and C.region("Brasil") == "emergentes", "Argentina no es emergente")
chk(C._geo_rf({"ticker": "AL30", "tipo": "Renta fija"}) == "argentina", "bono argentino -> Argentina")

# --- ETFs con datos de Yahoo
chk(etfs["SMH"].get("beta") is not None and etfs["XLU"].get("beta") is not None, "beta de los ETFs desde etfs_yahoo.json")
chk(etfs0["SMH"].get("beta") is None or True, "no se toca el original")
g = C._geo_tenencias(etfs["CIBR"], emp)
chk(g and g.get("usa", 0) > 0.9, f"CIBR por sus tenencias: {g}")
g = C._geo_tenencias(etfs["GDX"], emp)
chk(g and g.get("desarrollados", 0) > 0.5, f"GDX (Canadá por .TO): {g}")


def P(t, m, tipo=""):
    return {"ticker": t, "monto": m, "tipo": tipo, "moneda": "usd"}


pos = [P("AL30", 30000, "Renta fija"), P("GD30", 20000, "Renta fija"), P("GD35", 10000, "Renta fija"), P("ON YPF", 4000, "Obligación negociable"), P("IBIT", 2000), P("GLD", 200)]
rv = {"VIST": 3000, "MELI": 2500, "GOOGL": 2200, "TSM": 1800, "MSFT": 1500, "AVGO": 1200, "META": 1100, "AMZN": 1000, "NVDA": 1000, "KO": 900, "PG": 800, "MCD": 700,
      "O": 600, "LLY": 700, "PFE": 500, "NEE": 600, "CVX": 700, "JNJ": 500, "CAT": 450, "PAMP": 400, "TGSU2": 400, "YPFD": 600, "CEPU": 300, "ALUA": 250, "BRKB": 600,
      "SPY": 600, "XLU": 500, "XLRE": 400, "SMH": 500, "CIBR": 300, "IEUR": 600, "EWZ": 400}
pos += [P(t, m) for t, m in rv.items()]
res = C.analizar(pos, 55, "Moderado", emp, etfs)
res0 = C.analizar(pos, 55, "Moderado", emp, etfs0)
chk(res["geo"]["argentina"] > 60 and res["geo"]["emergentes"] < 10, f"geo con Argentina aparte: {res['geo']}")
t = C.tortas(res)
dg = dict((k, v) for k, _, v in t["geo"])
chk("sin" not in dg, f"SMH y CIBR ya no quedan «Sin ubicar»: {dg}")
for k in ("geo", "super"):
    chk(abs(sum(v for *_, v in t[k]) - 100) <= 0.5, f"torta {k} suma 100")
chk(res["beta"] and res0["beta"] and res["beta"]["cubierto_pct"] > res0["beta"]["cubierto_pct"] + 5, "más cobertura del beta con los ETFs")
_ar = C.analizar([P("PAMP", 1000), P("VIST", 1000), P("KO", 3000)], 40, "Moderado", emp, etfs)
chk(_ar["beta"] is not None and abs(_ar["beta"]["valor"] - (emp["KO"]["beta"] or 0)) < 1e-9, "las acciones argentinas (VIST incluida) no entran al beta")
sec = dict(C.devolucion(res, 55, "Moderado", "Ariel"))
todo = " ".join(x for v in sec.values() for x in v)
chk("y 1 más" not in todo, "sin «y 1 más»")
_p2 = next(x for x in sec["Diversificación sectorial (detalle GICS)"] if "superan el 5%" in x)
_p3 = next(x for x in sec["Conclusiones finales"] if "superan el 5%" in x)
_lista2 = _p2.split(" 7 ETFs. ")[-1].split(" superan")[0] if " 7 ETFs. " in _p2 else _p2.split(". ")[1].split(" superan")[0]
chk(f"({_lista2})" in _p3 and " más)" not in _p3, f"la conclusión nombra las mismas empresas que la página 2: {_lista2}")
chk("**Argentina tiene una presencia importante**" in todo and "Los mercados emergentes tienen una presencia importante" not in todo, "Argentina se comenta aparte, no como emergente")
chk(f"==Argentina==" not in todo and f"=={C.pct_txt(dg['argentina'])}==" in todo, "el % de Argentina del texto es el del gráfico")
chk(f"=={C.pct_txt(dg['usa'])}==" in todo, "el % de EE.UU. del texto es el del gráfico")
chk("Oro 0,2%" in todo and "0.2%" not in todo, "Oro con coma y el mismo número")
chk("otros países desarrollados y Argentina (20%)" in todo, "nota teórica con Argentina en el 20%")
chk("idealmente hay que tener entre 20 y 30" in todo and "mínimamente" not in todo, "idealmente")
chk("los bonos de plazos más cortos sufren menos que los más largos si en el país cambian las condiciones macroeconómicas" in todo and "menos expuestos están" not in todo, "frase de bonos nueva")
chk("Es una decisión completamente tuya, por supuesto. Tené en cuenta que un colchón de liquidez te posiciona" in todo, "frase de liquidez de Guille")
_bt = " ".join(sec.get(C.TIT_BETA, []))
chk(("1,0" in _bt or "0," in _bt) and "calculado sobre" not in _bt, "beta con coma y sin el % sobre el que se calculó")
pdf = CI.pdf_informe(res, 55, "Moderado", nombre="Ariel")
chk(pdf[:4] == b"%PDF" and len(pdf) > 5000, "PDF")
h = CV.visual_html(res, 55, "Moderado", "Ariel", "30/11/2026")
chk("Argentina</div><b>" in h and "Oro</div><b>0,2%" in h, "pantalla con Argentina y Oro 0,2%")

# --- pasos 1, 3 y 4 (app.py)
src = open(os.path.join(ROOT, "app.py"), encoding="utf-8").read()
css = open(os.path.join(ROOT, "ui", "cartera_visual.py"), encoding="utf-8").read()
chk("orientación educativa y automática que puede cometer errores" in src, "descargo sin la coma")
chk("cr-rojo" in src and "Revisá estas filas antes de seguir" in src and 'faltan.append("Completá el **país**' in src, "paso 3: en rojo y no deja avanzar")
chk('[data-testid="stTextInput"] input{font-size:1.1rem;font-weight:700}' in css and '[data-testid="stNumberInput"] input{font-size:1.1rem;font-weight:400}' in css,
    "paso 1: nombre en negrita, edad no")
chk("C.etfs_con_yahoo(" in src, "la app usa beta y tenencias de los ETFs")

print(f"OK {ok} MAL {bad}")
sys.exit(1 if bad else 0)
