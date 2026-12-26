"""25/12/2026: errores que encontraron los dos revisores que controlaron el manual y la lista de errores de la v1.5.141."""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd  # noqa: E402

from data import control_filas as CF, control_ventas as CV, paquetes_yahoo as PY, score_dividendo as SDV, yahoo_extra as YX  # noqa: E402
from scoring import dividendo as SD  # noqa: E402
from scoring.engine import CATEGORIAS, puntaje_entero  # noqa: E402
from ui import estados_visual as EV, ficha as F, tabla_visual as TV  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL", t)


P = PY.cargar()[0]
with open("data/cache_datos.json", encoding="utf-8") as f:
    C = json.load(f)["data"]


def fila(t, g, r):
    x = P[t]["estados"][g]
    return next((dict(zip(x["anios"], f[1])) for f in x["filas"] if f[0] == r), {})


# 1) El puntaje que se muestra no cruza de categoría al redondear (Riot, 69,9: decía «70» y «Moderadamente»)
def cat(s):
    return next(c[1] for c in CATEGORIAS if s >= c[0])


chk([puntaje_entero(x) for x in (69.9, 70, 57.6, 58.2, 41.8, 29.6, 99.7, 0, None)] == ["69", "70", "57", "58", "41", "29", "100", "0", "—"], "redondeo dentro de la categoría")
chk(all(cat(float(puntaje_entero(r["score_total"]))) == r["categoria"] for r in C if r.get("score_total") is not None), "en las 322, el número que se ve cae en la categoría que se ve")
chk(">69<" in TV._t_puntaje(69.9, True) and ">70<" in TV._t_puntaje(70, True) and ">79<" in TV._t_puntaje(79), "la tabla usa ese número")

# 2) Bancos, aseguradoras y brókers: sin margen operativo, ROIC ni deuda neta / EBITDA en Competidores, como dice el pie de la tabla
fin = [t for t in P if P[t].get("estados") and EV.familia(t, P[t]["estados"]) == "financiera"]
m = {t: F.metricas_competidor(P[t]["estados"], t) for t in fin}
chk(len(fin) > 30 and all(x["mop"] is None and x["roic"] is None and x["dne"] is None for x in m.values()), "financieras sin esos tres números (Interactive Brokers, ROIC de 146 %)")
chk("Retorno sobre el capital invertido (ROIC)" in F.SIN_FINANCIERAS, "tampoco en la tabla de Ratios")
chk(EV.familia("MRSH", P["MRSH"]["estados"]) == "general" and F.metricas_competidor(P["MRSH"]["estados"], "MRSH")["mop"] > .15, "Marsh es corredora de seguros, no aseguradora: su margen va")

# 3) El método no se ve: los pesos salieron del globito del gráfico de métodos
r = next(x for x in C if x["ticker"] == "KO")
h = F.linea_precios_html(r)
chk("precio que resulta de su múltiplo histórico" in h and "peso" not in re.sub(r"[Pp]esos argentinos", "", h).lower(), "gráfico de métodos sin pesos")

# 4) Leyenda del score: en singular
chk(SDV._anios(1.02) == "1 año" and SDV._anios(1.1) == "1,1 años" and SDV._ultimos(1) == "último año" and SDV._ultimos(3) == "últimos 3 años", "1 año, no «1 años»")
with open("data/score_dividendo.json", encoding="utf-8") as f:
    D = json.load(f)["datos"]
chk(not any(re.search(r"(?<![\d,])1 años", str(x.get(k) or "")) for x in D.values() for k in ("protege", "riesgo")), "ninguna leyenda guardada dice «1 años»")

# 5) ING: los ingresos y la ganancia, de la misma contabilidad (la que publica el banco)
ing = fila("ING", "resultados", "Ingresos")
chk([round(ing[a] / 1e6) for a in (2025, 2024, 2023, 2022)] == [22903, 22554, 22674, 18891] and abs(ing["2026 (TTM)"] / 23732e6 - 1) < 0.2, f"ING: ingresos que publica el banco ({ing})")
chk("ING" in CV.SA_OTRA_DEFINICION and "ventas caen" not in str(D["ING"].get("riesgo")), "ING: no dice que sus ventas caen")
est = {"moneda": "EUR", "resultados": {"anios": [2026, 2025], "filas": [["Ingresos", [24000e6, 22903e6], "m"]]}}
reg = dict(CV.correcciones())
al = CV.revisar("ING", est, {"anios": {"2025": {"moneda": "EUR", "resultados": {"Ingresos": 25763e6}}}}, {"anios": {2026: 30000e6, 2025: 25763e6}}, "EUR", reg, sa_provisiones={"anios": {2026: 1000e6, 2025: 1000e6}})
chk(est["resultados"]["filas"][0][1] == [24000e6, 22903e6] and not al, f"ING: un año nuevo queda con Yahoo ({est['resultados']['filas'][0][1]})")

# 6) Avis: la misma cuenta en todas las columnas (depreciación más intereses de sus autos)
i, c, b = (fila("CAR", "resultados", k) for k in ("Ingresos", "Costo de ventas", "Utilidad bruta"))
chk(all(abs(i[a] - c[a] - b[a]) < 1e6 for a in i if None not in (i[a], c[a], b[a])) and round(c[2024] / 1e6) == 3917, f"Avis cierra en todos los años ({c})")
e = {"resultados": {"anios": [2025], "filas": [["Ingresos", [45684.0], "m"], ["Costo de ventas", [28370.0], "m"], ["Utilidad bruta", [16295.0], "m"], ["Gastos operativos", [7879.0], "m"], ["Resultado operativo", [8416.0], "m"]]}}
chk(CF.bruta_que_cierra(e, "DE") == [], "Deere: sus otros ingresos (2 %) entran en el total y no en la utilidad bruta, como los informa")

# 7) El ROIC de 12 meses sigue con el promedio de los 4 trimestres (el 40 % que pone Yahoo cuando no puede calcular la tasa no se usa)
q = pd.DataFrame({pd.Timestamp(x): {"Total Revenue": 100.0, "Operating Revenue": 100.0, "Tax Rate For Calcs": t_, "Net Income": 5.0} for x, t_ in
                  (("2026-09-30", .2), ("2026-06-30", .3), ("2026-03-31", .2), ("2025-12-31", .1))})
y = pd.DataFrame({pd.Timestamp("2026-09-30"): {"Total Revenue": 400.0, "Operating Revenue": 400.0, "Tax Rate For Calcs": .4, "Net Income": 20.0}})
for crit in ("yahoo", "suma"):
    s, _f = YX._ttm_flujo(q, y, crit)
    chk(abs(s["Tax Rate For Calcs"] - .2) < 1e-9, f"tasa del ROIC de 12 meses, criterio {crit}: {s['Tax Rate For Calcs']}")
gev = fila("GEV", "ratios", "Retorno sobre el capital invertido (ROIC)")
chk(abs(next(iter(gev.values())) - .155) < .01, f"GE Vernova: ROIC de 15,5 % ({next(iter(gev.values()))})")

# 8) Dividendo anual de las que pagan desparejo: el interruptor vuelve a la definición de Guille del 07/12 (último pago × frecuencia)
desp = [(f"{a}-{mm}-10", v) for a in (2023, 2024, 2025, 2026) for mm, v in (("03", .10), ("06", .18), ("09", .12), ("12", .35))]
antes = SD.DESPAREJO_SUMA
try:
    SD.DESPAREJO_SUMA = True
    a1 = SD.analizar_dividendos(desp, hoy=dt.date(2026, 12, 20))
    SD.DESPAREJO_SUMA = False
    a2 = SD.analizar_dividendos(desp, hoy=dt.date(2026, 12, 20))
finally:
    SD.DESPAREJO_SUMA = antes
chk(abs(a1["anual_actual"] - .75) < 1e-9 and abs(a2["anual_actual"] - 1.40) < 1e-9 and a2["anual_pagado"] == a1["anual_pagado"], f"las dos definiciones ({a1['anual_actual']}, {a2['anual_actual']})")

# 9) Informes: los ingresos del texto son los de la ficha
with open("data/analisis_fundamental.json", encoding="utf-8") as f:
    AF = json.load(f)["datos"]
for t, a, txt in (("WELL", 2025, "10.838 M"), ("BNY", 2025, "20.080 M"), ("DE", 2025, "45.684 M"), ("IBKR", 2025, "6.209 M"), ("BX", 2025, "14.450 M")):
    v = f"{fila(t, 'resultados', 'Ingresos')[a] / 1e6:,.0f}".replace(",", ".") + " M"
    chk(v == txt and txt in json.dumps(AF[t], ensure_ascii=False), f"{t}: {v} en la ficha, {txt} en el informe")

# 10) Rentabilidad con pérdida: el texto usa cada número en su lugar, y nada le habla al visitante de los programas de Guille
with open("app.py", encoding="utf-8") as f:
    app = f.read()
chk('al_inicio, de_a_poco = r["anual_inicio"], r["anual_parejo"]' in app and "{_fmt_num(al_inicio, 1)}" in app and "{_fmt_num(de_a_poco, 1)}" in app, "rentabilidad con pérdida")
import re as _re  # noqa: E402
en_pantalla = "\n".join(l.split("#")[0] for l in app.splitlines())
chk(not _re.search(r"st\.(info|warning|caption|error|markdown)\([^)]*\.bat", en_pantalla), "la app no le nombra los .bat al visitante")

# 11) Precio vs fundamentales del negocio: nada cae más de 100 %; si hoy pierde, lo dice
from ui import precio_vs as PV  # noqa: E402
pts = [("Dic 2024", 10.0, {"eps": 2.0, "vps": 10.0, "fps": 1.0}), ("Dic 2025", 8.0, {"eps": 1.0, "vps": 9.0, "fps": .5}), ("Hoy", 5.0, {"eps": -8.0, "vps": 8.0, "fps": .2})]
c = PV.cambios(pts, "eps")
chk(c == [0.0, -.5, PV.NEGATIVO] and PV._fmt_dato(c[-1], "Ganancia por acción") == "negativa" and PV._fmt_dato(-1.0, "Flujo libre por acción") == "negativo", f"la ganancia negativa va al piso ({c})")
t1 = PV._lectura(pts, PV.cambios(pts, "precio"), c, "Ganancia por acción")
t2 = PV._lectura(pts, PV.cambios(pts, "precio"), PV.cambios(pts, "vps"), "Ventas por acción")
chk("pasó a ser negativa" in t1 and "%" not in t1.split("ganancia")[1], t1)
chk("El negocio cayó menos que el precio" in t2 and "creció" not in t2, t2)

# 12) El P/E sin lo extraordinario va al día del precio (la limpieza puede ser de hasta 5 días antes)
from data import limpieza as LI  # noqa: E402
x = {"rat": {"PE Ratio": {"hoy": 20.0}, "PS Ratio": {"hoy": 2.0}}, "cap": {"hoy": 100e9}}
f1 = {"per_actual": 22.0, "fuentes": {"per": "Stock Analysis"}, "market_cap": 111e9, "ps_actual": 2.2}
chk(abs(LI.al_dia(f1, x) - 1.10) < 1e-9 and abs(LI.al_dia(dict(f1, per_actual=None), x) - 1.11) < 1e-9 and LI.al_dia(dict(f1, per_actual=None, market_cap=180e9), x) == 1.0,
    "cuánto se movió el valor en bolsa desde la limpieza")
cl = next(r for r in C if r["ticker"] == "CL")
chk(abs(cl["per_actual"] / (cl["limpieza"]["per"]["hoy"] * 2053 / 3009.42) - 1) < .01 or cl["limpieza"]["per"]["dato"]["ttm"] < 3000, f"Colgate: P/E limpio con el precio del día ({cl['per_actual']})")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
