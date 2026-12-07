"""v1.5.95: diseño nuevo del PDF de la evaluación (maqueta de Guille del 01/12/2026): encabezado con «Evaluación de tu Portfolio» y solo la fecha, «Hola X» sin
punto, Renta Variable / Renta Fija / Oro / Cripto en tarjetas sin «en un», «Desarrollados No USA», «Estados Unidos (USA)», «Sensibilidad de la cartera (Beta)»,
v1.5.96: «Sensibilidad del Portfolio (Beta)», lo positivo sin rótulo, tarjetas del mismo alto, encabezado espejado. «Punto a favor:» en vez de «Lo que no tocaríamos», pie con solo «Finanzas para Médicos Argentina» y ningún marcador crudo a la vista."""
import re  # noqa: E401
import io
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
etfs = C.etfs_con_yahoo({C.clave_tk(e["ticker"]): e for e in DE.cargar()})


def P(t, m, tipo=""):
    return {"ticker": t, "monto": m, "tipo": tipo, "moneda": "usd"}


# la cartera de Jorge (la misma de test_v1593)
rv = {"NVDA": 7560, "MSFT": 5000, "AMD": 4200, "IREN": 3090, "MU": 3240, "KO": 4500, "META": 3600, "PG": 2400, "JNJ": 1500, "GOOGL": 2000, "AMZN": 1800,
      "PEP": 1500, "XOM": 1700, "JPM": 1800, "V": 1500, "SPY": 9000, "VEA": 3500, "IEMG": 2400, "QQQ": 2000}
pos = [P(t, m) for t, m in rv.items()] + [P("AL30", 15000, "Renta fija"), P("GD30", 9000, "Renta fija"), P("GLD", 3000), P("IBIT", 4000)]
res = C.analizar(pos, 65, "Conservador", emp, etfs)
sec = dict(C.devolucion(res, 65, "Conservador", "Jorge"))
est = sec["Estructura de tu cartera"]
chk(sum(1 for x in est if C.tarjeta(x)) >= 4, "Renta Variable, Renta Fija, Oro y Cripto van en tarjetas")
chk(any(C.tarjeta(x) and C.tarjeta(x)[0] == "rv" for x in est) and any(C.tarjeta(x) and C.tarjeta(x)[0] == "rf" for x in est), "hay tarjeta de Renta Variable y de Renta Fija")
chk(not any(" en un ==" in x or " en un " in x.replace("**", "") and "%" in x for x in est), "sin «en un» antes del %")
chk(C.TIT_BETA == "Sensibilidad del Portfolio (Beta)" and C.TIT_BETA in sec, "título del beta")
chk("Desarrollados No USA" in C.NOM_GEO.values() and "Estados Unidos (USA)" in C.NOM_GEO.values(), "nombres de regiones")
concl = " ".join(sec["Conclusiones finales"])
chk("**Invertís en ETFs**, lo cual resuelve buena parte de la diversificación." in concl and "Punto a favor" not in concl and "Lo que no tocaríamos" not in concl, "lo positivo sin rótulo, redacción de Guille")
chk(any(x == "##Comparada con la cartera de referencia para tu edad y perfil de riesgo, esto es lo que vemos:" for x in sec["Conclusiones finales"]), "frase de Guille antes de la lista")
chk(C.saludo("Jorge", 65, "Conservador")[0] == "Hola Jorge", "saludo sin punto")

pdf = CI.pdf_informe(res, 65, "Conservador", nombre="Jorge")
chk(pdf[:4] == b"%PDF" and pdf.count(b"%PDF-") == 1, "sale un PDF (uno solo, aunque se arme en dos vueltas)")
try:
    from pypdf import PdfReader
    rd = PdfReader(io.BytesIO(pdf))
    tx = "\n".join(p.extract_text() for p in rd.pages)
    chk("[[tarjeta" not in tx and "**" not in tx and "==" not in tx, "ningún marcador crudo en el PDF")
    chk("Fecha del análisis" not in tx and "Evaluación de tu Portfolio" in tx, "encabezado: título y solo la fecha")
    chk("Evaluación educativa y automática" not in tx and "Finanzas para Médicos Argentina" in tx, "pie con solo Finanzas para Médicos Argentina")
    chk("Hola Jorge" in tx and "Hola Jorge." not in tx, "saludo sin punto en el PDF")
    chk("Sensibilidad del Portfolio (Beta)" in tx and "Sensibilidad al mercado" not in tx, "título del beta en el PDF")
    chk("Invertís en ETFs" in tx and "Punto a favor" not in tx and "Abrazo grande." in tx and "Aviso Legal:" in tx, "conclusiones, cierre y aviso")
    chk(bool(rd.metadata.get("/Subject")), "el resumen sigue viajando dentro del PDF")
except ImportError:
    print("(sin pypdf: no se revisa el texto del PDF)")

h = CV.visual_html(res, 65, "Conservador", "Jorge", "01/12/2026", None)
chk("[[tarjeta" not in h and "cv-tj" in h, "pantalla: tarjetas sin marcador crudo")
hh = CI.html_informe(res, 65, "Conservador", nombre="Jorge").decode("utf-8")
chk("Fecha del análisis" not in hh and "[[tarjeta" not in hh, "HTML de respaldo")

# v1.5.96: tarjetas del mismo alto, encabezado espejado y sin huecos grandes al pie de las páginas
try:
    import pypdf  # noqa: F401
    pags = [p.extract_text() for p in rd.pages]
    # v1.5.97: los gráficos no se achican; el aire que sobra se reparte, así que ninguna hoja (salvo la última) termina con un hueco grande
    for k, pg in enumerate(rd.pages[:-1]):
        ys = []
        pg.extract_text(visitor_text=lambda t, cm, tm, fd, fs: ys.append(tm[5]) if t.strip() and tm[5] > 40 else None)
        chk(ys and min(ys) < 125, f"la hoja {k + 1} llega hasta abajo (último texto a {min(ys or [0]):.0f} pt del borde)")
    chk(re.search(r"Nota \d+:", tx) is not None, "hay notas (numeradas, 07/12)")
    chk("Aviso Legal:" not in pags[-1] or "Abrazo grande." in pags[-1], "el aviso legal no queda solo")
except ImportError:
    pass
print(f"OK {ok} MAL {bad}")
sys.exit(1 if bad else 0)
