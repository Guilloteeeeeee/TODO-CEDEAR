"""v1.5.119 (Guille, 08/12/2026): Score de Seguridad del Dividendo en pantalla.
- data/score_dividendo.json (lo escribe calibrar_dividendo.score_para_la_app): solo las que pagan dividendo; categorías 0-19 ... 80-100 con «Límite».
- Tabla: columna «Seguridad del Dividendo» al final (después del Puntaje de calidad), caja chica en su color, guion sin puntaje; se ordena y se filtra.
- Ficha (solapa Dividendos): recuadro de la maqueta del 10/11/2026; si no paga, nada; si paga y no se clasifica, gris con guion y «No clasificable».
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd  # noqa: E402

from data import score_dividendo as SDV  # noqa: E402
from ui import estado as EST  # noqa: E402
from ui import exportar as EX  # noqa: E402
from ui import ficha as F  # noqa: E402
from ui import tabla_visual as TV  # noqa: E402

OK = MAL = 0


def chk(c, txt):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", txt)


# categorías
chk(SDV.NOMBRES == ["Muy inseguro", "Inseguro", "Límite", "Seguro", "Muy seguro"], "nombres de las categorías")
for s, n in ((0, "Muy inseguro"), (19, "Muy inseguro"), (20, "Inseguro"), (39, "Inseguro"), (40, "Límite"), (59, "Límite"), (60, "Seguro"),
             (79, "Seguro"), (80, "Muy seguro"), (99, "Muy seguro")):
    chk(SDV.categoria(s)[0] == n, f"categoría de {s}")
chk(SDV.categoria(None) is None, "sin puntaje, sin categoría")
from scoring import dividendo_v1 as V1  # noqa: E402
chk(all(V1.categoria(s) == SDV.categoria(s)[0] for s in range(100)), "mismas categorías que el score")

# armar el archivo
res = {"AAA": {"v4": {"score": 85}}, "BBB": {"v4": {"score": None, "motivo": "falta requisito"}}, "CCC": {"v4": {"score": None, "motivo": "no paga dividendo"}},
       "DDD": {"v4": {"error": "x"}}}
c = SDV.armar(res, "08/12/2026")
chk(set(c["datos"]) == {"AAA", "BBB"}, f"solo las que pagan ({list(c['datos'])})")
chk({k: c["datos"]["AAA"][k] for k in ("score", "categoria", "clasificable")} == {"score": 85, "categoria": "Muy seguro", "clasificable": True},
    "registro con puntaje (v1.5.120: más la leyenda)")
chk(c["datos"]["BBB"] == {"score": None, "categoria": "No clasificable", "clasificable": False}, "registro no clasificable")
with tempfile.TemporaryDirectory() as d:
    ruta = os.path.join(d, "s.json")
    SDV.escribir(res, "08/12/2026", ruta)
    chk(SDV.de("aaa", ruta)["score"] == 85 and SDV.de("CCC", ruta) is None, "lectura por ticker")

# archivo real
real = SDV.cargar()
chk(real.get("metodo") == "4.0" and real.get("fecha"), "archivo real con método y fecha")
d = real.get("datos") or {}
chk(len(d) >= 220 and sum(1 for x in d.values() if x["clasificable"]) >= 220, f"empresas con puntaje ({len(d)})")
chk(d.get("XP", {}).get("clasificable") is False, "XP no clasificable")
chk(all(set(x) <= {"score", "categoria", "clasificable", "protege", "riesgo", "cifras"} for x in d.values()) and all(set(x.get("cifras") or {}) <= {"fcf", "deuda", "aumentos", "aumentos_hasta", "eps", "crec"} for x in d.values()),
    "solo puntaje, categoría, si se clasifica, la leyenda y los cinco números que repite la ficha (24/12/2026; sin método ni pesos)")

# tabla
chk([c[0] for c in TV.COLUMNAS_BASE][-2:] == ["score_total", "seg_div"], "columna al final, después del Puntaje de calidad")
chk(dict((c[0], c[1]) for c in TV.COLUMNAS_BASE)["seg_div"] == "Seguridad del Dividendo", "título de la columna")
h = TV.celda_seguridad({"seg_div": 14})
chk("Muy inseguro" in h and "#c62828" in h and ">14<" in h, "caja chica con número, categoría y color")
chk(TV.celda_seguridad({"seg_div": None}) == '<div class="sdv-no">—</div>', "guion sin puntaje")
chk(TV.celda_seguridad({}) == '<div class="sdv-no">—</div>', "guion si no está la columna")
df = pd.DataFrame([{"ticker": "KO", "nombre": "Coca-Cola", "seg_div": 79.0, "seg_div_cat": "Seguro", "precio_actual": 60, "market_cap": 1e11,
                    "score_total": 50, "categoria": "Razonable"}])
ht = TV.html_tabla_visual(df)
chk("c-sdv" in ht and "<b>79</b>" in ht and "Seguro<" not in ht, "la fila lleva la celda: número y barrita, sin la palabra (Guille 21/12/2026)")
chk('"pre cap sdv"' in TV.CSS or "pre cap sdv" in TV.CSS, "en el celular va al lado de la capitalización")

# orden y filtro (app.py)
src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py"), encoding="utf-8").read()
chk('"score_total", "seg_div")' in src, "se puede ordenar por la columna")
chk('"seg_div_cats"' in src and 'key="flt_segdiv"' in src, "filtro por categoría")
chk("df = _con_seguridad_div(df)" in src, "la tabla toma el archivo")

# filtros en el link
def _val(cod):
    return EST.valores(EST.decodificar(cod), [], [], [], [], ["market_cap"])


chk(_val(EST.codificar(seg_div=["Seguro", "Muy seguro"])).get("flt_segdiv") == ["Seguro", "Muy seguro"], "las categorías elegidas viajan en el link")
chk("flt_segdiv" not in _val(EST.codificar()), "sin filtro, nada")

# Excel
cols = [c[0] for c in EX.columnas_excel()]
chk("Seguridad del Dividendo (0 a 100)" in cols and "Seguridad del Dividendo (categoría)" in cols, "columnas en el Excel")
fila = EX.filas(df)[0]
chk(79.0 in fila and "Seguro" in fila, "valores en el Excel")
chk("Seguridad del Dividendo (0 a 100)" not in [c[0] for c in EX.columnas_excel(visibles=["nombre", "score_total"])], "si se saca la columna, no va al Excel")

# ficha
hk = F.seguridad_html({"ticker": "KO", "nombre": "Coca-Cola"})
chk("Score de Seguridad del Dividendo" in hk and SDV.categoria(SDV.de("KO")["score"])[1] in hk, "recuadro con la frase de riesgo")
chk("sdv-flecha" in hk and "Actualizado al" not in hk and "no es una recomendación de inversión" in hk, "barra con flechita y aviso, sin la fecha de los datos (Guille 25/12/2026)")
hx = F.seguridad_html({"ticker": "XP", "nombre": "XP"})
chk("No clasificable" in hx and ">—<" in hx and SDV.GRIS in hx and "sdv-flecha" not in hx and "sdv-frase" not in hx, "no clasificable: gris con guion")
chk(F.seguridad_html({"ticker": "GOOG_NO_PAGA_X"}) == "", "si no paga, no va nada")
td = F.tab_dividendos({"ticker": "KO", "nombre": "Coca-Cola"}, None)
chk("Score de Seguridad del Dividendo" in td, "va en la solapa Dividendos")
for pal in ("peso", "pilar", "cobertura", "payout"):
    chk(pal not in hk.lower(), f"sin método en pantalla ({pal})")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
