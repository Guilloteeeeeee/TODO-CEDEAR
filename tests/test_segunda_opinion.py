# -*- coding: utf-8 -*-
"""Segunda opinión (Guille, 27/12/2026): los múltiplos con lo que esperan los analistas para los próximos 12 meses. Es otra lectura: no toca el puntaje, la categoría
ni el Fair Value. Reglas con casos armados, los datos guardados, y dos controles contra fuentes independientes."""
import datetime as dt
import json
import os
import statistics as st
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ".")
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", str(t)[:700])


import calcular_adelantados as K      # noqa: E402
from data import adelantado as AD, adr, paquetes_yahoo as PY      # noqa: E402
from config import ajustes as _AJ      # noqa: E402
_AJ.VALORACION_CON_ANALISTAS = False      # la segunda opinión es para cuando los analistas no están adentro de la valoración
from ui import ficha as F      # noqa: E402
APAGADA = _AJ.SEGUNDA_OPINION is False and F.SEGUNDA_OPINION is False      # en la app está apagada (28/12/2026); acá se enciende para probarla

C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
A = AD.cargar()
est, sa = K._leer("estimaciones_analistas.json")["datos"], K._leer("limpieza_sa.json")["datos"]
paq, cif, mon = PY.cargar()[0], K._leer("cifras_empresa.json")["empresas"], K._leer("historico", "monedas.json")
HOY = dt.date.fromisoformat(A["fecha"])

# ---------------------------------------------------------------------------------------------------------------------- 1) las reglas
f12 = (HOY - dt.timedelta(days=88)).isoformat()
cierre = (HOY + dt.timedelta(days=4)).isoformat()
FILA = {"ticker": "X", "precio_actual": 100.0, "per_actual": 20.0, "market_cap": 1e11, "moneda_estados": "USD", "ev_sobre_cap": 1.1, "score_total": 60.0,
        "detalle": {"per": {"estado": "ok", "score": 60, "peso": 0.5, "actual": 20.0, "mediana": 22.0, "referencia": "propia"},
                    "ev_ebitda": {"estado": "ok", "score": 60, "peso": 0.5, "actual": 11.0, "mediana": 12.0, "referencia": "propia"}}}
ANIOS = ["2026 (TTM)", 2025, 2024, 2023, 2022]
EST = {"fin_12m": f12, "resultados": {"anios": ANIOS, "filas": [["Ganancia por acción (diluida)", [5.0, 4.8, 4.6, 4.4, 4.2], "m"], ["EBITDA", [1e10, 9.6e9, 9.2e9, 8.8e9, 8.4e9], "m"],
                                                                 ["Tasa de impuesto", [20.0] * 5, "p"]]},
       "flujo": {"anios": ANIOS, "filas": [["Depreciación y amortización", [2e9] * 5, "m"]]}, "balance": {"anios": ANIOS, "filas": []}}


def emp(aj=None, con=None, h90=None, ventas=None, prox=None, sa_=None, fila=None, est_=None):
    e = {"fecha": HOY.isoformat(), "cierre": cierre, "moneda": "USD", "proximo": prox, "ajustado": aj, "contable": con, "hace_90": {"proximo": h90} if h90 else {}, "ventas": ventas or {}}
    est1 = est_ or EST
    return AD.Empresa(fila or FILA, est1, AD.ganancia_limpia(est1), e, sa_)


v3 = lambda a, b, c, n=10: {"anterior": a, "actual": b, "proximo": c, "analistas": n}      # noqa: E731
x = emp(aj=v3(6.0, 6.0, 6.6), con=v3(4.8, 5.0, 5.75), prox=6.6)
m = x.tres_mediciones()
# el último trimestre publicado terminó hace 88 días: de los 12 meses que siguen, uno de cada cuatro es del ejercicio que está por cerrar
chk(abs(m["ajustada"] - 0.075) < 0.004 and abs(m["contable"] - 0.112) < 0.004 and "cruzada" in m, m)
z = emp(aj=v3(6.0, 6.0, 9.0), con=v3(4.8, 5.0, 20.0), prox=9.0)
z.tres_mediciones = lambda: {"ajustada": 0.83, "contable": 2.33, "cruzada": 1.47}
chk(z.ganancia() == 0.83, "no coinciden pero van para el mismo lado: la más chica")
# con los trimestres informados la cuenta es exacta (Gilead, 27/12/2026: en junio anotó un gasto de una sola vez y el año da −0,99; para los tres meses que quedan esperan +1,18)
gi = {"anterior": 8.15, "actual": -0.9934, "proximo": 10.12402, "informados": {"2025-12-31": 1.86, "2026-03-31": 2.03, "2026-06-30": -6.75, "2026-09-30": 2.55}}
chk(abs(AD.doce_meses(gi, "2026-12-31", dt.date(2026, 9, 30)) - (-0.9934 + 2.17 + 0.75 * 10.12402)) < 0.05, "12 meses exactos: lo que falta del ejercicio y la parte del que viene")
kl = {"anterior": 3.76, "actual": 5.77002, "proximo": 7.04866, "informados": {"2025-12-31": 0.885, "2026-03-31": 0.94, "2026-06-30": 1.05, "2026-09-30": 1.22}}
chk(abs(AD.ya_pasados(kl, "2027-06-30", "2026-09-30") - 4.095) < 1e-9 and 1.44 < AD.doce_meses(kl, "2027-06-30", dt.date(2026, 9, 30)) / 4.095 < 1.53, "KLA: cuatro trimestres informados contra los cuatro que siguen")
chk(AD.ya_pasados({k: v for k, v in kl.items() if k != "informados"}, "2027-06-30", "2026-09-30") > 4.2, "sin los trimestres, por el tiempo")
chk(abs(x.ganancia() - sorted(m.values())[1]) < 1e-9, "de tres mediciones, la del medio")
chk(emp(aj=v3(6.0, 6.0, 6.6, 2), con=v3(4.8, 5.0, 5.75, 2), prox=6.6).ganancia() is None, "con dos analistas no hay medición")
chk(emp(aj=v3(6.0, 6.0, 6.6), con=v3(4.8, 5.0, 5.75), prox=6.6, h90=7.5).ganancia() == 0.0, "si en 90 días lo bajaron más de 10 %, no se cuenta la suba")
chk(emp(aj=v3(6.0, 6.0, 4.8), con=v3(4.8, 5.0, 4.0), prox=4.8, h90=6.0).ganancia() < -0.14, "la baja se cuenta entera, aunque la vengan bajando")
chk(emp(con=v3(4.8, 5.0, 15.0), prox=15.0).ganancia() is None, "con un solo cálculo, un cambio de más de 60 % no se usa")
chk(abs(emp(ventas={"anterior": 1e10, "actual": 5e10, "proximo": 5.2e10}, aj=v3(6, 6, 6.6), prox=6.6).ventas() - 0.04) < 0.005, "ventas: la más prudente (Yahoo trae un trimestre como si fuera el año)")
m = x.multiplos()
g = x.ganancia()
chk(abs(m["per"]["ade"] - 20 / (1 + g)) < 0.01 and m["per"]["mediana"] < 22, "sin historia publicada: el P/E ÷ el cambio, y la mediana ÷ lo que suele crecer")
esperado = 1 + min(x.en_dolares()[1], x.ajustada()[1], key=abs) / 0.8 / 1e10
chk(abs(11.0 / m["ev_ebitda"]["ade"] - esperado) < 0.01, f"EBITDA + el cambio de la ganancia antes de impuestos: {11.0 / m['ev_ebitda']['ade']:.3f} contra {esperado:.3f}")
y = emp(aj=v3(6.0, 6.0, 6.6), con=v3(4.8, 5.0, 5.75), prox=6.6, sa_={"hoy": 15.0, "2025": 16.0, "2024": 14.0, "2023": 15.0}).multiplos()["per"]
chk(abs(y["ade"] - 100 / (0.252 * 6.0 + 0.748 * 6.6)) < 0.2 and y["mediana"] == 15.0, f"con historia publicada: precio ÷ lo esperado contra su mediana: {y}")
chk(emp(aj=v3(6, 6, 6.6), prox=6.6, sa_={"hoy": 5.0, "2025": 8.0, "2024": 13.0, "2023": 52.0, "2022": 283.0, "2021": 43.5}).verdadero() is None, "una historia que no se parece a sí misma no sirve (Natura)")
chk(emp(aj=v3(6, 6, 6.6), prox=6.6, fila=dict(FILA, escision_proforma=True)).multiplos() == {}, "escisión con números propios: sin segunda opinión")
o = {"HSBC": {"analistas": 2, "contable": v3(1, 1, 1, 2), "fecha": "2026-12-27", "origen": {"simbolo": "HSBA.L", "contable": v3(1, 1, 1, 13)}}}
chk(AD.pronostico(o["HSBC"])[0].get("simbolo") == "HSBA.L" and AD.pronostico(o["HSBC"])[1] == 13, "va el pronóstico de la bolsa con más analistas")
chk(AD.bolsa_de_origen("HSBC") == "HSBA.L" and AD.bolsa_de_origen("KO") is None and AD.bolsa_de_origen("WEGE3") is None, "bolsa de origen")

# --------------------------------------------------------------------------------------------------------- 2) los datos guardados
D = A["datos"]
esp = [t for t, r in C.items() if r.get("valor_especial") is True]
# 27/12/2026 (noche): sin una ganancia medible no se deduce nada (las que pierden, las que ganan casi cero y las que se contradicen); antes eran 316
chk(len(D) + len(esp) >= 0.90 * len(C) and not set(D) & set(esp), f"segunda opinión en {len(D)}, más {len(esp)} con valor estimado, de {len(C)}")
op = {t: AD.de(C[t], hoy=HOY) for t in D}
chk(all(op.values()), [t for t in D if not op[t]])
raros = [(t, k, y) for t, x in D.items() for k, y in x["multiplos"].items() if y.get("ade") and not (0 < y["ade"] < 400 and 0 < y["mediana"] < 400 and (not y["hoy"] or k == "per" or 0.39 <= y["hoy"] / y["ade"] <= 2.51))]
chk(not raros, f"múltiplos imposibles: {raros[:5]}")
antes = {t: (r["score_total"], r["categoria"], r.get("fair_value")) for t, r in C.items()}
for t in C:
    AD.de(C[t], hoy=HOY)
chk(antes == {t: (r["score_total"], r["categoria"], r.get("fair_value")) for t, r in C.items()}, "no toca el puntaje, la categoría ni el Fair Value")
chk(all(o["categoria"] == C[t]["categoria"] for t, o in op.items() if abs(o["score"] - C[t]["score_total"]) < 10), "con menos de 10 puntos de diferencia, coinciden")
chk(all(C[t]["score_total"] and (AD.contradice(C[t], o) == "" or abs(o["score"] - C[t]["score_total"]) >= 10) for t, o in op.items()), "contradice solo con 10 puntos o más")
# al precio del día: si la acción sube 20 %, los múltiplos esperados también
r = dict(C["KO"], precio_actual=C["KO"]["precio_actual"] * 1.2, detalle={k: dict(q, actual=q["actual"] * 1.2) if q.get("actual") else q for k, q in C["KO"]["detalle"].items()})
chk(abs(AD.de(r, hoy=HOY)["valores"]["per"] / op["KO"]["valores"]["per"] - 1.2) < 0.001 and AD.de(r, hoy=HOY)["score"] < op["KO"]["score"], "sigue al precio del día")
chk(AD.de(C["KO"], hoy=HOY + dt.timedelta(days=AD.VIGENCIA + 1)) is None, "vencido el plazo, no se muestra")

# ------------------------------------------------------------------------------------------------------- 3) contra fuentes independientes
# a) el P/E adelantado de hoy contra el que publica Stock Analysis
d = []
for t in D:
    y, p = D[t]["multiplos"].get("per") or {}, (sa.get(t) or {}).get("pea") or {}
    if y.get("ade") and p.get("hoy") and len(p) > 3:
        d.append(abs(y["ade"] / p["hoy"] - 1))
chk(len(d) > 150 and st.median(d) < 0.08 and sum(v < 0.25 for v in d) / len(d) > 0.85, f"P/E adelantado contra Stock Analysis: {len(d)}, mediana {st.median(d):.3f}, a menos de 25 %: {sum(v < 0.25 for v in d) / len(d):.2f}")
# b) el EBITDA extrapolado contra el que los analistas pronostican directo (MarketScreener, leído el 27/12/2026: ejercicio cerrado, en curso y el que viene)
MS = {"NKE": (3558, 3182, 3039), "LRCX": (8762, 14750, 18145), "BMY": (18649, 17639, 18771), "TXN": (8022, 12296, 14870), "BABA": (113483, 175510, 230861),
      "ABT": (11735, 12986, 14468), "PFE": (28563, 23498, 24155)}
dif, sin = [], []
for t, (a, b, c) in MS.items():
    e = (paq.get(t) or {}).get("estados") or {}
    z = AD.Empresa(C[t], e, AD.ganancia_limpia(e, sa.get(t), cif.get(t)), est.get(t), (sa.get(t) or {}).get("pea"), adr.relacion(t), lambda q: K.usd_de(q, mon))
    v = dict(anterior=a, actual=b, proximo=c)
    directo = AD.doce_meses(v, z.e["cierre"], z.desde) / AD.ya_pasados(v, z.e["cierre"], z.est.get("fin_12m"))
    y = D[t]["multiplos"]["ev_ebitda"]
    dif.append(abs(y["hoy"] / y["ade"] / directo - 1))
    sin.append(abs(1 / directo - 1))
chk(st.median(dif) < 0.06 and st.median(dif) < st.median(sin) / 2, f"EBITDA extrapolado contra el directo: {[round(q, 2) for q in dif]}; sin adelantar: {[round(q, 2) for q in sin]}")

# --------------------------------------------------------------------------------------------------------------------- 4) en pantalla
fila = lambda t: dict(C[t])      # noqa: E731
chk(APAGADA, "en la app la segunda opinión está apagada")
chk(not [t for t in C if 'class="sg"' in F._tile_valoracion(fila(t)) or F._tile_segunda(fila(t)) or F.leyenda_menos_confiable(fila(t)) == F.LEYENDA_ANALISTAS], "apagada, no se ve en ninguna ficha")
F.SEGUNDA_OPINION = True
con = [t for t in op if AD.lado(C[t]["score_total"]) == "barata" and AD.contradice(C[t], op[t])]
for t in ("KO", "NKE", *con):
    h = F._tile_valoracion(fila(t))
    chk('class="sg"' in h and "Con lo que esperan los analistas" in h, f"{t}: recuadro")
    chk("Múltiplos con lo que esperan los analistas" in F._tile_segunda(fila(t)), f"{t}: tabla")
ley = [t for t in C if F.leyenda_menos_confiable(fila(t)) == F.LEYENDA_ANALISTAS]
chk(set(ley) <= set(con) and len(ley) >= 5, f"la leyenda, solo en las que parecen baratas y la segunda opinión no lo confirma: {ley}")
chk(not [t for t in ley if F.zona_de(fila(t))], "con leyenda no hay zona razonable")
for t in (*esp[:3], "BIOX"):
    chk('class="sg"' not in F._tile_valoracion(fila(t)) and F._tile_segunda(fila(t)) == "", f"{t}: sin segunda opinión, nada")
todo = F._tile_segunda(fila("NKE")) + F._tile_valoracion(fila("NKE")) + F.AYUDA_SEGUNDA
chk(not [w for w in ("peso", "ponder", "Stock Analysis", "Yahoo", "mediana de tres", "datos al") if w in todo], "sin método ni fuentes en pantalla")
c = {t: AD.contradice(C[t], o) for t, o in op.items()}
print(f"con segunda opinión {len(op)}; coinciden {sum(not v for v in c.values())}; leyenda en {len(ley)}: {', '.join(ley)}")
print("OK", ok, "MAL", mal)
sys.exit(1 if mal else 0)
