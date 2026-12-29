"""28/12/2026 (Guille: «cómo lo soluciono OK», «REIT OK», «OK, hacelo entonces»): negocios vendidos (data/negocios_vendidos.py), P/FFO de los REIT con el precio de cada fecha
(data/reit.py), Constellation con la ganancia que publica (data/cifras_empresa.json) y los años que muestra la ficha. Uso: python tests/test_negocios_vendidos.py"""
import copy, datetime as dt, json, os, sys
from statistics import median
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ); os.chdir(RAIZ)
from data import cache_seguro as CS, cifras_empresa as CE, limpieza, negocios_vendidos as NV, reit as RT
from ui import ficha as F

ok = mal = 0


def ver(nombre, cond, extra=""):
    global ok, mal
    if cond:
        ok += 1
    else:
        mal += 1
        print("MAL", nombre, extra)


R = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
REG = NV.leer()
EMP = REG["empresas"]

# 1) la cuenta: es la de CRSP (precio ÷ (1 + repartido ÷ lo que quedó)) escrita de otra manera
rep, queda = 11.934, 52.027
ver("igual que CRSP", abs(20 / (1 + rep / queda) - 20 * (1 - rep / (rep + queda))) < 1e-9)
ver("P/E del año", NV.per_del_anio(25.87, 0.107) == 23.1)
e = {"proporcion": 0.2, "deuda_neta": 10, "depreciacion": 1, "anios": {"2022": {"bolsa": 100, "total": 140}}}
ver("EV/EBITDA sin lo vendido, su deuda y su depreciación", NV.ev_del_anio(10, e, "2022") == round((140 - 20 - 10) / (14 - 1), 2))
ver("EV/EBITDA sin ese año", NV.ev_del_anio(10, e, "2021") is None and NV.ev_del_anio(None, e, "2022") is None)

# 2) respuesta conocida: 48 ejercicios de empresas que ya se separaron. Contra lo que el mercado pagó por lo que quedó (llevado al cierre con el S&P 500)
casos = [c for c in json.load(open("auditoria/negocios_vendidos/casos.json", encoding="utf-8"))]
err = {"como estaba": [], "restando la proporción": []}
for c in {(c["empresa"], c["negocio_separado"]): c for c in sorted(casos, key=lambda c: -c["ejercicios_antes"])}.values():      # el último ejercicio antes de separarse
    v, d, cap = c["valor_del_negocio_separado_primer_dia"], c["valor_en_bolsa_de_la_empresa_despues_de_separarse"], c["valor_en_bolsa_al_cierre"]
    if not (v and d and cap) or v / (v + d) < 0.05:
        continue
    verdad = d * c["sp500_al_cierre"] / c["sp500_en_la_separacion"]
    err["como estaba"].append(abs(cap / verdad - 1)); err["restando la proporción"].append(abs(cap * (1 - v / (v + d)) / verdad - 1))
a, b = median(err["como estaba"]), median(err["restando la proporción"])
ver("la proporción se acerca más que dejarlo como estaba", b < 0.6 * a and b < 0.16 and len(err["como estaba"]) >= 15, (round(a, 3), round(b, 3), len(err["como estaba"])))

# 3) el registro
for t, d in EMP.items():
    ver(f"{t}: documentos", d["fuentes"] and all(u.startswith("https://www.sec.gov/") for u in d["fuentes"]))
    ver(f"{t}: proporciones creíbles", all(0.05 <= p <= 0.6 for p in d["proporcion"].values()), d["proporcion"])
    ver(f"{t}: ningún año posterior a la salida", all(int(y) <= int(d["salida"][:4]) for y in d["proporcion"]))
ver("ninguna está en los dos lados", not set(EMP) & set(REG["mirados"]["empresas"]))
faltan = [t for t, r in R.items() if r.get("per_continuas") is True and not r.get("escision_proforma") and t not in EMP and t not in REG["mirados"]["empresas"]]
ver("todas las que van con la ganancia del negocio que sigue están registradas o miradas", not faltan, faltan)

# 4) aplicar y deshacer, dos veces
for t in EMP:
    f = copy.deepcopy(R[t]); NV.deshacer(f); limpio = copy.deepcopy(f)
    ver(f"{t}: se ajusta", NV.aplicar(f, REG))
    m1 = (f["per_mediana"], f["ev_ebitda_mediana"], f["historia_anual"])
    ver(f"{t}: baja la mediana", f["per_mediana"] < limpio["per_mediana"], m1)
    ver(f"{t}: el P/E de hoy no se toca", f["per_actual"] == limpio["per_actual"] and f["ev_ebitda_actual"] == limpio["ev_ebitda_actual"])
    NV.deshacer(f); ver(f"{t}: deshacer", {k: v for k, v in f.items() if k != "negocio_vendido"} == {k: v for k, v in limpio.items() if k != "negocio_vendido"})
    NV.aplicar(f, REG); ver(f"{t}: dos veces da lo mismo", m1 == (f["per_mediana"], f["ev_ebitda_mediana"], f["historia_anual"]))
f = {"ticker": "ZZZ", "per_continuas": True}; NV.aplicar(f, REG); NV.aplicar(f, REG)
ver("caso nuevo: un aviso, uno solo", len(f["alertas_ev"]) == 1 and "vendió o separó" in f["alertas_ev"][0])
f = {"ticker": "ZZZ", "per_continuas": False}; ver("sin negocio vendido, sin aviso", not NV.aplicar(f, REG) and not f.get("alertas_ev"))
f = dict(copy.deepcopy(R["JCI"]), per_continuas=None); NV.deshacer(f); f["per_continuas"] = None
ver("si la app deja de usar la ganancia del negocio que sigue, no se ajusta y avisa", not NV.aplicar(f, REG) and any("revisar" in x for x in f["alertas_ev"]))
# si Yahoo no manda los precios viejos, queda la mediana anterior SIN el ajuste (se vuelve a poner después): si no, entraría dos veces
nueva = {"ticker": "JCI", "precio_actual": 140.0, "historia_anual": {}, "per_mediana": None, "ev_ebitda_mediana": None, "escision_etapa": R["JCI"].get("escision_etapa")}
CS.conservar_medianas([nueva], {"JCI": R["JCI"]}, "2026-12-29")
ver("mediana conservada, sin el ajuste adentro", nueva["per_mediana"] == R["JCI"]["negocio_vendido"]["antes"]["per_mediana"], nueva["per_mediana"])
ver("la fila anterior no se toca", R["JCI"]["negocio_vendido"] is not None)

# 5) lo decidido: contra su historia, sin lo que esperan los analistas (esa parte la mira test_con_analistas.py)
import pandas as pd
from config import ajustes as AJ
from scoring import engine as E
llave, AJ.VALORACION_CON_ANALISTAS = AJ.VALORACION_CON_ANALISTAS, False
HISTORIA = {r["ticker"]: r for r in E.score_dataframe(pd.DataFrame([{k: v for k, v in r.items() if k not in ("adelanto", "sin_adelanto")} for r in R.values()])).to_dict(orient="records")}
AJ.VALORACION_CON_ANALISTAS = llave
for t, cat, desde, hasta in (("JCI", "PARECE BIEN VALUADA", 53, 58), ("OXY", "PARECE BIEN VALUADA", 52, 58), ("AIG", "TENDENCIA A INFRAVALORADA", 64, 69), ("MMM", "PODRÍA ESTAR SOBREVALORADA", 24, 29),
                             ("AEG", "TENDENCIA A SOBREVALORADA", 34, 39), ("CEG", "PARECE BIEN VALUADA", 50, 57.9)):
    ver(f"{t}: {cat}", HISTORIA[t]["categoria"] == cat and desde <= HISTORIA[t]["score_total"] <= hasta, (HISTORIA[t]["categoria"], HISTORIA[t]["score_total"]))

# 6) REIT: el precio de hoy, el de cada cierre y el FFO de la empresa
D = RT.leer()
for t in ("O", "PLD", "WELL"):
    r, d = R[t], D[t]
    ver(f"{t}: P/FFO de hoy con el precio de hoy", abs(r["p_ffo_actual"] * d["ffo_12m"] / r["precio_actual"] - 1) < 0.002)
    ver(f"{t}: cinco años", len(d["valuacion"]["anios"]) == 5 and r["anios_historia"]["p_ffo"] == 5)
    ver(f"{t}: el FFO del último año es el que ya estaba cargado", d["valuacion"]["anios"][str(d["anio"])]["ffo"] == d["ffo_anual"])
    f = copy.deepcopy(r); RT.deshacer(f); viejo = f["p_ffo_actual"]
    ver(f"{t}: Stock Analysis usaba otro precio", abs(viejo / r["p_ffo_actual"] - 1) > 0.03)
    ver(f"{t}: vencido, vuelve Stock Analysis y avisa", not RT.aplicar(f, D, dt.date(2027, 6, 1)) and f["p_ffo_actual"] == viejo and any("renovar data/ffo_reit.json" in x for x in f["alertas_ev"]))
ver("Welltower sin P/AFFO", R["WELL"]["p_affo_actual"] is None)

# 7) Constellation: por acción, con lo que publica
m = CE.multiplos(CE.leer()["CEG"], 280.655)
ver("CEG: P/E", m["per"][0] == 22.2 and m["per"][1] == 25.8 and "ev_ebitda" not in m, m)

# 8) la ficha: los años que muestra son los que arman la mediana que usa (error corregido: Johnson Controls, Berkshire y ocho más mostraban los de otra fuente)
AN = json.load(open("data/multiplos_anuales.json", encoding="utf-8"))["datos"]
SE_SABE = {("XYZ", "p_fcf"): "su mediana cuenta 2022, 7.387 veces; la prueba deja afuera lo que pasa de 2.000", ("AKO-B", "per"): "Stock Analysis no publica sus años", ("AKO-B", "p_fcf"): "Stock Analysis no publica sus años"}
for t, r in R.items():
    o = F.anuales_coherentes(r, AN.get(t) or {})
    for m in ("per", "ev_ebitda", "p_fcf", "p_ffo", "p_affo", "p_b"):
        d = (r.get("detalle") or {}).get(m)
        if not isinstance(d, dict) or d.get("score") is None or d.get("referencia") != "propia" or (t, m) in SE_SABE:
            continue
        ys = o.get(m) or {}
        v = [ys[y] for y in sorted(ys, reverse=True)[:5] if isinstance(ys[y], (int, float)) and 0 < ys[y] < 2000]
        ver(f"{t} {m}: los años cuadran con la mediana", len(v) >= 3 and abs(median(v) / r[m + "_mediana"] - 1) <= 0.03, (v, r[m + "_mediana"]))

# 9) la limpieza vuelve a dar lo mismo con todo junto
from config.sectors import SECTOR_CONFIG
from data import paquetes_yahoo
P = paquetes_yahoo.cargar()[0] or {}
filas = [copy.deepcopy(R[t]) for t in (*EMP, "O", "PLD", "WELL", "CEG", "BRK-B")]
limpieza.aplicar(filas, P, SECTOR_CONFIG)
for f in filas:
    r = R[f["ticker"]]
    ver(f"{f['ticker']}: volver a aplicar no cambia nada", all(f.get(c) == r.get(c) for c in ("per_actual", "per_mediana", "ev_ebitda_mediana", "p_ffo_mediana", "p_affo_mediana", "historia_anual")))

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
