"""Pregunta de Guille (27/12/2026): «¿y ajustar los múltiplos que usamos para los diferentes sectores a lo que estiman los analistas?» (múltiplos adelantados).
Mide con los datos de hoy qué parte del puntaje se podría, en cuántas empresas y qué cambiaría; y la alternativa: usar el P/E adelantado como segunda opinión.
No toca la app. Uso: python auditoria/pronosticos/adelantados.py   (usa control_publicacion/sa.json, que baja control_antes_de_publicar.py)"""
import collections
import json
import math
import os
import statistics as st
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
from control_antes_de_publicar import num  # noqa: E402

C = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
SA = json.load(open("control_publicacion/sa.json", encoding="utf-8"))
puntos = lambda q: 100 / (1 + math.exp(-4 * (q - 1)))  # noqa: E731 — la misma escala de la app
franja = lambda s: 5 if s >= 70 else 4 if s >= 58 else 3 if s >= 42 else 2 if s >= 30 else 1  # noqa: E731


def adelantado(t):
    """(P/E con la ganancia que esperan, su mediana en los últimos cierres) o None"""
    q = ((SA.get(t) or {}).get("rat") or {}).get("Forward PE") or {}
    h, a = [num(v) for k, v in q.items() if str(k).startswith("FY") and num(v) and 0 < num(v) < 300][:5], num(q.get("Current"))
    return (a, st.median(h)) if a and a > 0 and len(h) >= 3 else None


def usados(r):
    return {k: q for k, q in (r.get("detalle") or {}).items() if q.get("estado") == "ok" and q.get("score") is not None and q.get("peso")}


comunes = {t: r for t, r in C.items() if not r.get("por_ventas") and not r.get("valor_especial") and usados(r)}
peso = collections.Counter()
for r in comunes.values():
    u = usados(r)
    for k, q in u.items():
        peso[k] += q["peso"] / sum(x["peso"] for x in u.values()) / len(comunes)
print(f"{len(comunes)} empresas con múltiplos; cuánto pesa cada uno en promedio:", {k: f"{100 * v:.0f}%" for k, v in peso.most_common()})
print("Yahoo publica pronósticos de ganancia y de ventas; no de EBITDA, flujo libre ni patrimonio: solo el P/E se podría pasar a adelantado.")
con_per = {t: r for t, r in comunes.items() if "per" in usados(r)}
se_puede = {t: adelantado(t) for t in con_per if adelantado(t)}
print(f"Usan P/E {len(con_per)}; con P/E adelantado hoy y su historia {len(se_puede)}")
sin = collections.Counter(("EE.UU., " if con_per[t].get("pais") == "United States" else "de afuera, ") + ("financieras y utilities" if con_per[t].get("sector") in ("Finanzas", "Utilities") or
      con_per[t].get("grupo_valuacion") in ("Bancos", "Seguros, brokers y gestoras", "Utilities") else "resto") for t in con_per if t not in se_puede)
print("   sin historia adelantada:", dict(sin))
cambian = []
for t, (a, m) in se_puede.items():
    u = usados(C[t])
    w = sum(q["peso"] for q in u.values())
    antes, desp = (sum(q["peso"] * (x if k == "per" else q["score"]) for k, q in u.items()) / w for x in (u["per"]["score"], puntos(m / a)))
    if franja(antes) != franja(desp):
        cambian.append((t, round(antes), round(desp)))
print(f"Si el P/E fuera adelantado cambiarían de categoría {len(cambian)} de {len(se_puede)}: {sum(d > a for _, a, d in cambian)} hacia más barata y {sum(d < a for _, a, d in cambian)} hacia más cara")
print("\nSEGUNDA OPINIÓN: las que dicen lo contrario con la ganancia que esperan, cada P/E contra su propia historia")
for nom, inicio, sirve in (("baratas por lo que ganaron, no por lo que esperan", "INFRAVALORADA", lambda a, m: a >= m), ("caras por lo que ganaron, no por lo que esperan", "SOBREVALORADA", lambda a, m: a <= m)):
    x = [t for t in se_puede if inicio in str(C[t]["categoria"])]
    y = sorted((t for t in x if sirve(*se_puede[t])), key=lambda t: -abs(math.log(se_puede[t][0] / se_puede[t][1])))
    print(f"  {nom}: {len(y)} de {len(x)}")
    for t in y:
        p = C[t]["detalle"]["per"]
        print(f"    {t:6} puntaje {C[t]['score_total']:.0f}; P/E {p['actual']:.1f} contra {p['mediana']:.1f}; con lo que esperan {se_puede[t][0]:.1f} contra {se_puede[t][1]:.1f}")
