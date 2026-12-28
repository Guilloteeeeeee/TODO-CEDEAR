# -*- coding: utf-8 -*-
"""TALLER (Guille, 27/12/2026): el Fair Value de la app con lo que esperan los analistas (data/precio_justo.py) y cómo se mide cuánto crecería la ganancia
(data/adelantado.py). La cuenta de su Excel, los controles con sus casos reales y que el color no contradiga al precio en ninguna de las 348."""
import json
import math
import os
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ".")
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", str(t)[:600])


import calcular_adelantados as K      # noqa: E402
from data import adelantado as AD, adr, limpieza as LI, paquetes_yahoo as PY, precio_justo as PJ      # noqa: E402

C = {r["ticker"]: r for r in K._leer("cache_datos.json")["data"]}
est, sa, cif = K._leer("estimaciones_analistas.json")["datos"], K._leer("limpieza_sa.json")["datos"], K._leer("cifras_empresa.json")["empresas"]
paq, mon, ind = PY.cargar()[0], K._leer("historico", "monedas.json"), K.lo_que_crece_su_industria()


def emp(t):
    r, x, e = C[t], sa.get(t) or {}, (paq.get(t) or {}).get("estados") or {}
    return AD.Empresa(r, e, AD.ganancia_limpia(e, x, cif.get(t), t not in LI.NO_LIMPIAR), est.get(t), x.get("pea"), adr.relacion(t), lambda m: K.usd_de(m, mon),
                      ind.get(t, 0.85), AD.ffo_esperado(t), x)


# ----------------------------------------------------------------------------------------------------------- 1) la cuenta, a mano
# Una empresa a 90 que por su historia vale 85 y que ganaría 18 % más (el ejemplo de Guille): en un año valdría 100, y hoy 100 ÷ 1,09 = 92
FILA = {"precio_actual": 90.0, "score_total": 44.4, "fair_value": 85.0, "dividend_yield_actual": 0.0, "detalle": {"per": {"actual": 18.0, "mediana": 17.0, "score": PJ.puntos(17 / 18)}},
        "fair_value_detalle": {"per": {"precio": 85.0, "peso": 0.4}}}
f = 100 / 85
a, b, c = (PJ.valuar(FILA, {"per": f}, p) for p in (PJ.PARTE, 0.5, 0.0))
chk(abs(a["en_un_anio"] - 100) < 0.01 and abs(a["fair_value"] - 100 / 1.09) < 0.01, f"su cuenta: 100 dentro de un año, {100 / 1.09:.2f} hoy: {a}")
chk(abs(b["fair_value"] - (85 + 100 / 1.09) / 2) < 0.01 and abs(c["fair_value"] - 85) < 0.01, "la mitad de la suba, y nada si la vienen bajando")
baja = [PJ.valuar(FILA, {"per": 0.8}, p)["fair_value"] for p in (1.0, 0.5, 0.0)]
chk(max(baja) - min(baja) < 1e-9 and abs(baja[0] - 85 * 0.8 / 1.09) < 0.01, "la baja cuenta entera siempre")
chk(PJ.valuar(FILA, {}, 0.5) is None, "sin nada para adelantar, nada")
chk(abs(PJ.puntos(1) - 50) < 1e-9 and abs(PJ.puntos(1 + math.log(70 / 30) / 4) - 70) < 1e-9, "la misma escala del puntaje")

# ------------------------------------------------------------------------------------------- 2) cuánto crecería la ganancia, con casos reales
g = {t: emp(t).ganancia(cruda=True) for t in ("BABA", "MU", "AMD", "CLS", "AVGO", "MUFG", "ING", "VIST", "GFI", "GLNG", "SIEGY", "NATU3", "NSAN", "NEE", "BRK-B", "HON", "KLAC", "TCOM", "CEG")}
chk(0.15 < g["BABA"] < 0.25, f"nunca más que lo que espera nadie: Alibaba {g['BABA']}")
chk(0.60 < g["MU"] < 0.80, f"los 12 meses del P/E, no los del trimestre anterior: Micron {g['MU']}")
chk(1.0 < g["AMD"] < 1.3, f"los 12 meses que siguen al último trimestre publicado, con lo que ya informó: AMD {g['AMD']}")
chk(g["CLS"] and g["AVGO"] and g["CLS"] > 0.6 and g["AVGO"] > 0.6, "un solo cálculo, confirmado por la segunda fuente o por las ventas")
chk(0.05 < g["MUFG"] < 0.16 and 0.1 < g["ING"] < 0.3, f"con la contabilidad de los analistas: {g['MUFG']}, {g['ING']}")
chk(0.3 < g["VIST"] < 0.7 and -0.1 < g["GFI"] < 0.4, f"pronóstico en pesos mexicanos y en rands: {g['VIST']}, {g['GFI']}")
chk(all(g[t] is None for t in ("SIEGY", "NATU3", "NSAN")), "es otra empresa, gana casi cero o hay un solo cálculo: no se usa")
chk(-0.1 < g["TCOM"] < 0.05 and 0 < g["CEG"] < 0.1 and g["GLNG"] < -0.3, f"si las tres se contradicen, la de la cuenta de los analistas, que es la que se probó: {g['TCOM']}, {g['CEG']}, {g['GLNG']}")
chk(g["NEE"] < -0.1 and g["BRK-B"] > -0.1, f"nadie espera lo que ya ganó (NextEra); la ajustada sola no es tope (Berkshire): {g['NEE']}, {g['BRK-B']}")
chk(0.1 < g["HON"] < 0.25, f"partida hace poco: de un ejercicio al otro, los dos sin el negocio separado: Honeywell {g['HON']}")

# ---------------------------------------------------------------------------------------------------------------------- 3) las 348
n, mal_fv, mal_s, color, sube, tope = 0, [], [], [], [], []
for t, r in C.items():
    if r.get("valor_especial") is True:
        continue
    e = emp(t)
    if e.n < AD.MIN_ANALISTAS:
        continue
    cr = {m: q[0] for m, q in e.crecimientos(cruda=True).items()}
    por_v = r.get("por_ventas") is True
    o, todo = PJ.valuar(r, cr, 0.0 if e.lo_bajaron() and not por_v else PJ.PARTE), PJ.valuar(r, cr, 1.0)
    if not o:
        continue
    n += 1
    if o["metodos"]:
        w = sum(x["peso"] for x in o["metodos"].values())
        if abs(sum(r["detalle"][m]["score"] * x["peso"] for m, x in o["metodos"].items()) / w - r["score_total"]) > 0.11:
            mal_s.append(t)
        if abs(sum(x["historia"] * x["peso"] for x in o["metodos"].values()) / w / r["fair_value"] - 1) > 0.005:
            mal_fv.append(t)
    p = r["precio_actual"]
    if (o["score"] >= 58 and o["fair_value"] < p) or (o["score"] < 42 and o["fair_value"] > p):
        color.append(t)
    if e.lo_bajaron() and not por_v and o["score"] > r["score_total"] + 0.05:
        sube.append(t)
    if o["fair_value"] > max(todo["fair_value"], r["fair_value"]) * 1.001:
        tope.append(t)
chk(n >= 295, f"empresas con pronóstico usable: {n}")
chk(not mal_s and not mal_fv, f"con las mismas piezas sale el puntaje y el Fair Value de hoy: {mal_s} {mal_fv}")
chk(not color, f"el color no contradice al Fair Value: {color}")
chk(not sube, f"si la vienen bajando, el puntaje no sube: {sube}")
chk(not tope, f"la propuesta nunca pasa de la historia ni de la cuenta entera: {tope}")
print(f"con pronóstico usable {n}")
print("OK", ok, "MAL", mal)
sys.exit(1 if mal else 0)
