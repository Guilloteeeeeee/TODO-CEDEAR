"""La valoración con lo que esperan los analistas (27/12/2026, propuesta de Guille; config/ajustes.VALORACION_CON_ANALISTAS), encendida y apagada.
Que el puntaje, la categoría, el Fair Value, la zona, la tabla de múltiplos y la frase de cada una de las 348 digan lo mismo, y que con la llave apagada no cambie nada."""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
from config import ajustes  # noqa: E402

ENCENDIDA = ajustes.VALORACION_CON_ANALISTAS is True      # la prueba mira las dos posiciones de la llave, esté como esté en la app
ajustes.VALORACION_CON_ANALISTAS = False
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scoring import engine as E  # noqa: E402
from data import precio_justo as PJ  # noqa: E402

ok = mal = 0


def ver(cond, msg):
    global ok, mal
    if cond:
        ok += 1
    else:
        mal += 1
        print("MAL:", msg)


def limpiar(o):
    if isinstance(o, float) and np.isnan(o):
        return None
    if isinstance(o, dict):
        return {k: limpiar(v) for k, v in o.items()}
    return [limpiar(v) for v in o] if isinstance(o, list) else o


def puntuar(filas):
    return {r["ticker"]: r for r in limpiar(E.score_dataframe(pd.DataFrame(filas)).replace({float("nan"): None}).to_dict(orient="records"))}


cache = json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]
antes = puntuar([{k: v for k, v in r.items() if k not in ("adelanto", "sin_adelanto")} for r in cache])
ver(all("adelanto" not in r and "sin_adelanto" not in r for r in antes.values()), "con la llave apagada no se guarda nada nuevo")

ajustes.VALORACION_CON_ANALISTAS = True
from ui import ficha as F  # noqa: E402
from ui.numeros import ar  # noqa: E402

ver(F.CON_ANALISTAS, "la ficha lee la llave")
con = puntuar(cache)
ver(all(((con if ENCENDIDA else antes)[r["ticker"]]["score_total"], (con if ENCENDIDA else antes)[r["ticker"]]["fair_value"]) == (r["score_total"], r["fair_value"]) for r in cache),
    "el caché guardado está puntuado con la llave como está en la app")
dos = puntuar(list(con.values()))
ver(all((con[t]["score_total"], con[t]["fair_value"], con[t]["categoria"]) == (dos[t]["score_total"], dos[t]["fair_value"], dos[t]["categoria"]) for t in con),
    "volver a puntuar da lo mismo")
adelantos = PJ.cargar()
ver(len(adelantos) >= 290, f"empresas con adelanto: {len(adelantos)}")
usan = 0
for t, r in con.items():
    if r["score_total"] is None:
        continue
    det = {m: d for m, d in r["detalle"].items() if isinstance(d, dict)}
    usa, a = F.usa_analistas(r), r.get("adelanto")
    usan += usa
    igual = (r["score_total"], r["fair_value"], r["categoria"]) == (antes[t]["score_total"], antes[t]["fair_value"], antes[t]["categoria"])
    if not usa:
        ver(igual, f"{t}: no usa el pronóstico y cambió ({antes[t]['score_total']} → {r['score_total']})")
    if r.get("valor_especial") is True:
        ver(not usa and igual and F.frase_analistas(r) == "", f"{t}: el valor estimado no se toca")
    # el puntaje, la categoría y el color son los de la escala
    cat = next(c for c in E.CATEGORIAS if r["score_total"] >= c[0])
    ver((r["categoria"], r["color_hex"]) == (cat[1], cat[2]), f"{t}: categoría {r['categoria']} con {r['score_total']}")
    # el puntaje y el Fair Value son el promedio de los de cada múltiplo
    fvd = r.get("fair_value_detalle") or {}
    if fvd and r.get("por_ventas") is not True and r.get("valor_especial") is not True:
        w = sum(d["peso"] for d in fvd.values())
        ver(abs(sum(d["precio"] * d["peso"] for d in fvd.values()) / w - r["fair_value"]) <= 0.011 + 1e-4 * r["fair_value"], f"{t}: el Fair Value no es el promedio de sus métodos")
        if usa:
            ver(abs(sum(det[m]["score"] * d["peso"] for m, d in fvd.items()) / w - r["score_total"]) <= 0.11, f"{t}: el puntaje no es el promedio de sus métodos")
    for m, d in det.items():
        if d.get("esperado"):
            ver(abs(d["actual"] / d["esperado"] - a["crece"][m]) < 0.01, f"{t} {m}: esperado {d} {a}")
            if r.get("por_ventas") is not True:
                ver(abs(PJ.puntos(d["mediana"] / d["cuenta"]) - d["score"]) <= 0.06, f"{t} {m}: el dibujo y el puntaje no coinciden")
    # si vienen bajando su pronóstico, ningún múltiplo mejora
    if a and not a["parte"]:
        ver(all(det[m]["score"] <= antes[t]["detalle"][m]["score"] + 0.05 for m in a["crece"] if det[m].get("score") is not None) and r["fair_value"] <= antes[t]["fair_value"] + 0.02,
            f"{t}: lo vienen bajando y su valoración mejoró")
    # lo que se lee en la solapa
    h = F.tab_valuacion(r, None)
    texto = re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>", " ", h))
    fr = F.frase_analistas(r)
    ver((F.FV_PROYECTADO in h) == usa and (F.FV_HISTORICO in h) == (not usa and r.get("valor_especial") is not True), f"{t}: el rótulo del Fair Value no coincide con la cuenta")
    ver((f'<div class="n">{F.FV_ESPECIAL}</div>' in h) == (r.get("valor_especial") is True) and "Precio estimado" not in h, f"{t}: el rótulo de las de valor estimado")
    ver((h.count("Esperado por analistas <span class=\"fch-q\"") == 2) == bool(fr) and h.count(fr) == (2 if fr else h.count("")), f"{t}: la columna «Esperado por analistas» lleva su «?» con la frase, y nada más")
    ver("Con lo que esperan los analistas" not in h, f"{t}: quedó la segunda opinión")
    ver(not re.search(r"\bNone\b|\bnan\b|\{|\}", texto), f"{t}: texto roto")
    if a and usa:
        g = a["g"]
        ver(f"{abs(g) * 100:.0f}%" in fr if round(abs(g) * 100) else "igual" in fr, f"{t}: la frase dice {fr}")
        ver(("suba" in fr) == (round(g * 100) > 0) and ("baje" in fr) == (round(g * 100) < 0), f"{t}: la frase dice {fr} y es {g}")
    if not a:
        ver(fr == "", f"{t}: solo con historia no se dice nada (Guille, 28/12/2026)")
    if "no se cuenta" in fr:
        ver(not a["parte"] and a["g"] > 0, f"{t}: dice que no se cuenta y no corresponde")
    z = F.zona_de(r)
    if z:
        ver(z[0] <= r["fair_value"] <= z[1], f"{t}: el Fair Value {r['fair_value']} fuera de su zona {z}")
        px = float(r["precio_actual"])
        ver((z[0] <= px <= z[1]) == (42 <= r["score_total"] < 58) or min(abs(px / z[0] - 1), abs(px / z[1] - 1)) < 0.002, f"{t}: la zona y el color se contradicen")
ver(usan >= 270, f"usan el pronóstico: {usan}")
# el precio de hoy: con otro precio, el mismo Fair Value da otro color, y volver al precio del caché da lo mismo
for t in ("KLAC", "TRV", "PFE", "INTC", "RBLX", "O"):
    r = con[t]
    px = float(r["precio_actual"])
    s = [E.rescorar_fila(dict(r, precio_cache=px, precio_actual=px * z))["score_total"] for z in (0.8, 1.0, 1.25)]
    ver(s[0] >= s[1] >= s[2] and abs(s[1] - r["score_total"]) <= 0.05, f"{t}: con otro precio {s}")
ajustes.VALORACION_CON_ANALISTAS = ENCENDIDA
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
