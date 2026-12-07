"""v1.5.93: pedidos de Guille sobre la evaluación de Jorge (01/12/2026): sector principal con todas sus empresas por peso y arriba del gráfico de sectores,
nunca «y N más», «Para reducir el riesgo propio de cada empresa…», una sola lista en las conclusiones, sectores con mayúscula y leyenda de intención."""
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


# MSFT (Software) pesa más que MU y AMD (Semiconductores): antes salían agrupadas por industria
rv = {"NVDA": 7560, "MSFT": 5000, "AMD": 4200, "IREN": 3090, "MU": 3240, "KO": 4500, "META": 3600, "PG": 2400, "JNJ": 1500, "GOOGL": 2000, "AMZN": 1800,
      "PEP": 1500, "XOM": 1700, "JPM": 1800, "V": 1500, "SPY": 9000, "VEA": 3500, "IEMG": 2400, "QQQ": 2000}
pos = [P(t, m) for t, m in rv.items()] + [P("AL30", 15000, "Renta fija"), P("GD30", 9000, "Renta fija"), P("GLD", 3000), P("IBIT", 4000)]
res = C.analizar(pos, 65, "Conservador", emp, etfs)
sec = dict(C.devolucion(res, 65, "Conservador", "Jorge"))
f, f2, concl = sec["Diversificación sectorial"], sec["Diversificación sectorial (detalle GICS)"], sec["Conclusiones finales"]
todo = " ".join(x for v in sec.values() for x in v)

tec = [x for x in f if x.startswith("Dentro del supersector")]
chk(tec and "(NVDA, MSFT, AMD y MU)" in tec[0], f"Tecnología con sus empresas de mayor a menor peso: {tec}")
chk(not any(x.startswith("Dentro del supersector") for x in f2), "la oración de Tecnología va en el bloque de supersectores (arriba del gráfico de sectores)")
import re  # noqa: E402
chk(not re.search(r"\by \d+ más\b", todo), "nunca «y N más»")
chk(C._nom(list("ABCDEFGH")) == "A, B, C, D, E, F, G y H", "se nombran todos")
aj = [x for x in concl if "superan el 5%" in x]
chk(aj and aj[0].split(". ", 1)[1].startswith("Para reducir el riesgo propio de cada empresa") and "Si querés diversificar" not in todo, "punto de las que superan el 5%")
chk(not any(x.startswith("- ") for x in concl) and "##Lo que no tocaríamos:" not in concl and "Lo que no tocaríamos" not in " ".join(concl), "sin «Lo que no tocaríamos» suelto")
num = [x for x in concl if x[:2].rstrip(".").isdigit()]
chk(num and num[0].startswith("1. **Invertís en ETFs**"), "lo positivo va primero, dentro de la misma lista numerada")
chk("supersector Sensible" in todo and "supersector Defensivo" in todo and "supersector sensible" not in todo, "supersectores con mayúscula")
chk("a expensas del sector Tecnología" in todo and "tecnológico" not in todo, "sector con su nombre y mayúscula")
chk("(Consumo Básico, Salud y Servicios Públicos)" in todo and "consumo básico" not in todo, "sectores con mayúscula en el ajuste")
chk("La intención no es que cambies tus tenencias si tenés motivos para tenerlas" in C.AVISO_INICIO, "leyenda de intención al principio")
# beta: se comenta según el caso y según el perfil
bt = " ".join(sec[C.TIT_BETA]).replace("**", "")
chk(res["beta"]["valor"] > C.BETA_ALTO and "es más volátil que el mercado de referencia. Esto quiere decir que en las subas suele ganar más" in bt and "movediza" not in bt and re.search(r"__Nota \d+: El beta mide", bt) is not None, f"beta alto comentado: {bt[:200]}")
chk("Por definición, tu perfil de riesgo busca menos sobresaltos. Por eso sería prudente darle más lugar a empresas o ETFs más estables para que el Beta de tu cartera sea menor a 1." in bt, "texto de Guille para Conservador")
for _perf, _frase in (("Agresivo", "Si bien la naturaleza de tu perfil de riesgo permite más volatilidad"), ("Moderado", "Según tu perfil de riesgo, tu cartera debería buscar equilibrio entre crecimiento y estabilidad")):
    _r = C.analizar(pos, 45, _perf, emp, etfs)
    _t = " ".join(dict(C.devolucion(_r, 45, _perf, "X"))[C.TIT_BETA])
    chk(_frase in _t, f"texto del beta alto para {_perf}")
_b = C.analizar([P("KO", 4000), P("PG", 4000), P("JNJ", 3000), P("XLU", 2000)], 40, "Agresivo", emp, etfs)
_bt = " ".join(dict(C.devolucion(_b, 40, "Agresivo", "X"))[C.TIT_BETA]).replace("**", "")
chk(_b["beta"]["valor"] < C.BETA_BAJO and "menos volátil que el mercado de referencia" in _bt and "tranquila" not in _bt and "Según el objetivo para tu edad y perfil de riesgo" in _bt and "Si bien la naturaleza" not in _bt, "beta bajo con perfil agresivo")
_c = C.analizar([P("NVDA", 3000), P("AMD", 2000), P("KO", 2500), P("PG", 2500), P("JNJ", 2500), P("AL30", 9000)], 65, "Conservador", emp, etfs)
_cs = dict(C.devolucion(_c, 65, "Conservador", "X"))
chk(_c["beta"]["valor"] <= C.BETA_ALTO or any("para que el Beta de tu cartera sea menor a 1" in x for x in _cs["Conclusiones finales"]) or any("Sumar empresas defensivas" in x for x in _cs["Conclusiones finales"]),
    "beta alto en conservador: ajuste en las conclusiones (salvo que ya esté el de defensivas)")
chk(C.despedida("Jorge") == ("Hasta aquí nuestro aporte. Esperamos te sirva para tener otra mirada sobre tu portfolio. Si necesitás una consulta personalizada, contactanos.", "Abrazo grande."), "cierre nuevo de Guille")
chk(not re.search(r"[Nn]otamos|vemos que", todo), "sin «notamos» ni «vemos que» (Guille, 01/12)")
chk(any(x.startswith("Tu cartera tiene **las empresas del supersector Sensible sobreponderadas**") for x in f), "frase de supersectores nueva")
chk("El programa no evalúa la calidad de cada empresa emisora de los bonos corporativos (Obligaciones Negociables)" in C.devolucion(C.analizar([P("ON YPF", 1000, "Obligación negociable"), P("KO", 1000)], 50, "Moderado", emp, etfs), 50, "Moderado")[1][1][-1]
    or any("Obligaciones Negociables" in x for x in dict(C.devolucion(C.analizar([P("ON YPF", 1000, "Obligación negociable"), P("KO", 1000)], 50, "Moderado", emp, etfs), 50, "Moderado"))["Estructura de tu cartera"]), "frase de ONs")
pdf = CI.pdf_informe(res, 65, "Conservador", nombre="Jorge")
chk(pdf[:4] == b"%PDF", "PDF")
h = CV.visual_html(res, 65, "Conservador", "Jorge", "01/12/2026")
chk("Invertís en ETFs</b>" in h and "La intención no es que cambies" in h, "pantalla")

print(f"OK {ok} MAL {bad}")
sys.exit(1 if bad else 0)
