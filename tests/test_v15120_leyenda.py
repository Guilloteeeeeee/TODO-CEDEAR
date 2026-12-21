"""v1.5.120 (Guille, 12/12/2026): leyenda del Score de Seguridad del Dividendo (formato B).
Límite, Seguro y Muy seguro: «Lo que lo protege» + «Lo que lo pone en riesgo»; Inseguro y Muy inseguro: solo lo que lo pone en riesgo.
Primero lo que más pesa, 2 cosas por renglón; sin nada en riesgo: «Nada relevante con los datos de hoy.»"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import score_dividendo as S  # noqa: E402
from ui import ficha as F  # noqa: E402

OK = MAL = 0


def chk(nombre, cond):
    global OK, MAL
    if cond:
        OK += 1
    else:
        MAL += 1
        print("MAL:", nombre)


def var(clave, pts, mx, valor, **x):
    return dict(clave=clave, pts=pts, max=mx, valor=valor, principal=True, **x)


def v4(score, variables, pasos=(), techos=(), racha=12, corte=None, en_curso=False, tipo="general", avisos=()):
    return {"score": score, "tipo": tipo, "variables": list(variables), "pasos": list(pasos), "techos": list(techos), "avisos": list(avisos),
            "historial": {"racha": racha, "ultimo_corte": corte, "en_curso": en_curso, "congelamiento": 0, "ultimo_completo": 2025}}


# segura: protege ordenado por peso (cobertura 25 antes que deuda 15 y racha 10), 2 por renglón
s = v4(79, [var("cobertura", 25, 25, 10.72), var("fcf_payout", 10, 20, 78.6), var("deuda", 15, 15, 1.44), var("ventas", 10, 10, 3.7)],
       pasos=[("premio por racha", 10, "63 años")], racha=63)
ley = S.leyenda("KO", s)
chk("protege KO", ley["protege"] == "Su ganancia operativa cubre 10,7 veces los intereses de su deuda. Su deuda es baja: equivale a 1,4 años de lo que genera el negocio (EBITDA).")
chk("riesgo KO", ley["riesgo"] == "El dividendo se lleva el 79 % del efectivo libre que genera.")
# muy segura sin nada en riesgo
m = v4(99, [var("cobertura", 25, 25, 50.6), var("fcf_payout", 20, 20, 45.0)])
chk("sin riesgo", S.leyenda("MSFT", m)["riesgo"] == S.SIN_RIESGO == "Nada relevante con los datos de hoy.")
# insegura: sin «lo que lo protege»; recorte sin racha corta (no se repite)
i = v4(14, [var("cobertura", 10, 25, 4.0), var("fcf_payout", 20, 20, 30.0), var("ventas", 0, 10, -4.3)],
       pasos=[("recorte y racha corta", -30, "x")], racha=1, corte=2024)
li = S.leyenda("IFF", i)
chk("insegura sin protege", li["protege"] is None)
chk("insegura riesgo", li["riesgo"] == "Recortó el dividendo en 2024. Su ganancia operativa cubre solo 4 veces los intereses de su deuda.")
chk("sin racha corta con recorte", "años seguidos" not in li["riesgo"])
# frases puntuales
chk("racha corta 1 año", "Lleva solo 1 año subiendo el dividendo." in S.leyenda("X", v4(50, [var("cobertura", 25, 25, 9)], pasos=[("racha corta", -10, "")], racha=1))["riesgo"])
chk("recorte en curso", S.leyenda("X", v4(10, [var("cobertura", 25, 25, 9)], pasos=[("recorte", -25, "")], corte=2026, en_curso=True))["riesgo"].startswith("Está recortando"))
chk("cet1", S.leyenda("JPM", v4(80, [var("cet1", 25, 25, 13.94, requisito=11.5)], tipo="banco"))["protege"]
    == "Tiene capital de sobra: 13,9 % contra el 11,5 % que le exige el regulador.")
chk("deuda intermedia neutra", S.leyenda("X", v4(70, [var("deuda", 7, 15, 3.0)]))["riesgo"] == "Su deuda equivale a 3 años de lo que genera el negocio (EBITDA).")
chk("efectivo negativo", S.leyenda("X", v4(10, [var("fcf_payout", 0, 20, 999.0)]))["riesgo"] == "No genera efectivo libre para pagar el dividendo.")
chk("ventas comparables 2 años", "(últimos 2 años)" in S.leyenda("UL", v4(69, [var("ventas", 0, 10, -1.1)]))["riesgo"])
chk("sin puntaje", S.leyenda("XP", {"score": None}) is None)

# archivo de la app: todas las clasificables con riesgo; las inseguras sin protege; las demás con protege
d = S.cargar().get("datos") or {}
cl = {t: x for t, x in d.items() if x.get("clasificable")}
chk("archivo con leyenda", cl and all(x.get("riesgo") for x in cl.values()))
chk("inseguras sin protege", all(not x.get("protege") for x in cl.values() if x["score"] < 40))
chk("seguras con protege", all(x.get("protege") for x in cl.values() if x["score"] >= 40))
chk("2 por renglón", all(x["riesgo"].count(". ") <= 1 and (x.get("protege") or "").count(". ") <= 1 for x in cl.values()))
chk("no clasificable sin leyenda", all("riesgo" not in x for x in d.values() if not x.get("clasificable")))

# ficha
h = F.seguridad_html({"ticker": "KO", "nombre": "Coca-Cola"})
chk("ficha protege", "<b>Lo que lo protege:</b>" in h and "<b>Lo que lo pone en riesgo:</b>" in h)
ins = next((t for t, x in cl.items() if x["score"] < 40), None)
hi = F.seguridad_html({"ticker": ins})
chk("ficha insegura", "Lo que lo pone en riesgo" in hi and "Lo que lo protege" not in hi)
chk("ficha no clasificable", "sdv-ley" not in F.seguridad_html({"ticker": "XP"}))
chk("texto justificado", "text-align:justify" in F.CSS.split(".sdv-ley p{")[1].split("}")[0])

# frases de riesgo de cada categoría (Guille, 12/12/2026)
chk("frases de riesgo", [c[2] for c in S.CATEGORIAS] == ["Muy elevado riesgo de recorte", "Elevado riesgo de recorte", "Moderado riesgo de recorte",
                                                          "Poco riesgo de recorte", "Muy poco riesgo de recorte"])
chk("frase en la ficha", "Poco riesgo de recorte" in h)

# v1.5.121: foto de inicio con la columna «Seg. Div.» (foto B de Guille, 12/12/2026), desenfocada como siempre
from ui import inicio as I  # noqa: E402
hi = I.hero_html()
# v1.5.127 (estética nueva, Guille 20/12/2026): la vista previa ya no va desenfocada
chk("foto con Seg. Div. (21/12: solo el cuadradito con el número, sin el nombre de la categoría)", "Seg. Div." in hi and hi.count("ti-sd2") == 3 and ">79<" in hi and "Muy seguro" not in hi and "blur(1.8px)" not in I.CSS)
chk("foto con datos del 09/11", [f["sc"] for f in I.FOTO] == [68, 53, 36] and [f["sd"] for f in I.FOTO] == [99, 90, 79])

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
