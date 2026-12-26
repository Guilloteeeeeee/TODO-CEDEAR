# -*- coding: utf-8 -*-
"""24/12/2026: las cuentas de cada columna de la ficha cierran entre sí y una fila no cambia de definición de un año a otro (Nu, XP, ICICI, Talen, Ferrari, Avis)."""
import copy
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import control_coherencia as CC  # noqa: E402
from data import control_filas as CF, historico as H, paquetes_yahoo as PY, yahoo_extra as YX, yahoo_limpio as YL  # noqa: E402

ok = mal = 0


def caso(cond, txt):
    global ok, mal
    if cond:
        ok += 1
    else:
        mal += 1
        print("MAL:", txt)


def fila(est, g, rot):
    d = est.get(g) or {}
    v = next((f[1] for f in d.get("filas") or [] if f[0] == rot), None)
    return dict(zip(d.get("anios") or [], v)) if v else {}


# 1) Tasa de impuesto: la cuenta que dice la explicación, vacía donde no significa nada
e = {"resultados": {"anios": ["2026 (TTM)", 2025, 2024, 2023, 2022], "filas": [
    ("Resultado antes de impuestos", [200.0, 100.0, -50.0, 100.0, 10.0], "m"), ("Impuesto a las ganancias", [50.0, 51.4, 5.0, -8.0, 40.0], "m"),
    ("Tasa de impuesto", [0.4, 0.25, 0.256, 0.258, 0.4], "pct")]}}
antes = copy.deepcopy(e)
t = fila(YX.tasa_efectiva(e), "resultados", "Tasa de impuesto")
caso(t == {"2026 (TTM)": 0.25, 2025: 0.514, 2024: None, 2023: None, 2022: None}, f"tasa de impuesto {t}")
caso(e == antes, "tasa_efectiva no cambia los datos guardados")
caso(not fila(YX.tasa_efectiva({"resultados": {"anios": [2025], "filas": [("Resultado antes de impuestos", [-5.0], "m"), ("Impuesto a las ganancias", [1.0], "m"),
                                                                       ("Tasa de impuesto", [0.4], "pct")]}}), "resultados", "Tasa de impuesto"), "sin ninguna tasa, la fila no va")
caso(YX.tasa_efectiva({}) == {} and YX.tasa_efectiva(None) is None, "sin estados no se cae")

# 2) Ingresos − costo = utilidad bruta: se rehace la que no cierra con el resultado operativo


def est(ing, cos, bru, gas, op):
    return {"resultados": {"anios": [2025], "filas": [("Ingresos", [ing], "t"), ("Costo de ventas", [cos], "m"), ("Utilidad bruta", [bru], "t"),
                                                    ("Gastos operativos", [gas], "m"), ("Resultado operativo", [op], "t")]}}


x = est(12008.0, 3131.0, 9533.0, 7299.0, 2234.0)              # Avis 2023: la utilidad bruta lleva al resultado operativo, el costo no
CF.bruta_que_cierra(x, "CAR")
caso(fila(x, "resultados", "Costo de ventas")[2025] == 2475.0 and fila(x, "resultados", "Utilidad bruta")[2025] == 9533.0, "Avis: se rehace el costo")
x = est(498.2, 301.0, 233.6, 62.3, 131.0)                     # GeoPark 12 meses: ingresos − costo − gastos da el operativo que informa
CF.bruta_que_cierra(x, "GPRK")
caso(abs(fila(x, "resultados", "Utilidad bruta")[2025] - 197.2) < 0.01 and fila(x, "resultados", "Costo de ventas")[2025] == 301.0, "GeoPark: se rehace la utilidad bruta")
x = est(771.0, 708.0, 312.0, 100.0, 200.0)
CF.bruta_que_cierra(x, "LND")
caso(fila(x, "resultados", "Utilidad bruta")[2025] == 312.0, "BrasilAgro queda como la informa")
x = est(100.0, 60.0, 41.0, 20.0, 21.0)
CF.bruta_que_cierra(x, "KO")
caso(fila(x, "resultados", "Utilidad bruta")[2025] == 41.0, "una diferencia de redondeo no se toca")

# 3) Deuda de largo plazo mayor que la total


def bal(c, l, t, dn=None, caja=None):
    return {"moneda": "USD", "balance": {"anios": [2023], "filas": [("Caja e inversiones de corto plazo", [caja], "m"), ("Deuda de corto plazo", [c], "m"), ("Deuda de largo plazo", [l], "m"),
                                                                ("Deuda total", [t], "m"), ("Deuda neta", [dn], "m")]}}


def sa(v):
    return {"moneda": "USD", "balance": {"Deuda total": {"anios": {2023: v}, "ttm": None}}}


x = bal(878.2, 2477.2, 2477.2)
CF.deuda_por_partes(x, sa(2477.0))
caso(abs(fila(x, "balance", "Deuda de largo plazo")[2023] - 1599.0) < 0.01 and fila(x, "balance", "Deuda total")[2023] == 2477.2, "Ferrari 2023: lo que queda del total")
x = bal(203.0, 200.4, 203.0)
CF.deuda_por_partes(x, sa(203.5))
caso(fila(x, "balance", "Deuda de largo plazo")[2023] is None, "Lithium Argentina 2023: toda la deuda es de corto plazo")
x = bal(17.0, 11347.0, 17.0, dn=7611.0, caja=3753.0)
CF.deuda_por_partes(x, sa(11616.0))
caso(fila(x, "balance", "Deuda de largo plazo")[2023] is None and fila(x, "balance", "Deuda neta")[2023] == -3736.0, "Interactive Brokers: los títulos prestados no son deuda")
x = bal(100.0, 900.0, 900.0)
CF.deuda_por_partes(x, sa(1000.0))
caso(fila(x, "balance", "Deuda total")[2023] == 1000.0, "ADP: si Stock Analysis confirma la suma, va la suma")

# 4) Talen: las ventas con las que Yahoo arma la utilidad bruta
c = pd.Timestamp("2025-12-31")
df = pd.DataFrame({c: {"Total Revenue": 3952.0, "Operating Revenue": 4481.0, "Cost Of Revenue": 2569.0, "Gross Profit": 1912.0}})
caso(YL.sin_derivados("TLN", df).loc["Total Revenue", c] == 4481.0, "Talen sin el resultado no realizado de los derivados")
caso(YL.sin_derivados("VST", df).loc["Total Revenue", c] == 3952.0, "las demás no se tocan")

# 5) Nu: ingresos menos los intereses que paga, también en los 12 meses
m = YX._MARCA_TTM + "2026-09-30"
df = pd.DataFrame({m: {"Total Revenue": 20987.4, "Operating Revenue": 14475.4, "Interest Expense": 5774.2}, c: {"Total Revenue": 15774.7, "Operating Revenue": 10626.9, "Interest Expense": 4578.7}})
v = YX.ventas_candidatas(df).get("ingresos totales − intereses que paga")
caso(v and abs(v[0] - 15213.2) < 0.01 and abs(v[1] - 11196.0) < 0.01, f"Nu, 12 meses {v}")
df = pd.DataFrame({m: {"Total Revenue": 1000.0, "Interest Expense": 20.0}, c: {"Total Revenue": 900.0, "Interest Expense": 20.0}})
caso("ingresos totales − intereses que paga" not in YX.ventas_candidatas(df), "en una empresa común no se restan los intereses")

# 6) Los datos guardados
P, A, S = PY.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {})
E = {k: CC.estados_en_pantalla(k, P, A, S) for k in ("NU", "XP", "IBN", "RACE", "TLN", "CAR", "PG", "NMR", "IBKR", "TTE")}
r = {k: round(v / 1e6) for k, v in fila(E["NU"], "resultados", "Ingresos").items() if v}
caso([r.get(a) for a in (2025, 2024, 2023, 2022)] == [11196, 8682, 5992, 3244] and 2021 not in r, f"Nu: una sola definición {r}")
r = {k: round(v / 1e6) for k, v in fila(E["XP"], "resultados", "Ingresos").items() if v}
caso([r.get(a) for a in (2025, 2024, 2023, 2022)] == [17773, 16251, 14243, 12945] and 2021 not in r, f"XP: una sola definición {r}")
i = {k: fila(E["IBN"], "resultados", k) for k in ("Resultado antes de impuestos", "Impuesto a las ganancias", "Resultado neto")}
caso(abs(i["Resultado antes de impuestos"][2023] - i["Impuesto a las ganancias"][2023] - i["Resultado neto"][2023]) < 0.05 * i["Resultado neto"][2023], "ICICI 2023")
caso(abs(fila(E["PG"], "resultados", "Tasa de impuesto")[2023] - 0.197) < 0.001, "Procter & Gamble 2023: 19,7 %")
caso(abs(fila(E["TTE"], "resultados", "Tasa de impuesto")[2022] - 0.514) < 0.002, "TotalEnergies 2022: 51,4 %")
r = {k: v for k, v in fila(E["NMR"], "resultados", "Ingresos").items() if v}
caso(abs(r[2022] / 1363890e6 - 1) < 0.001, f"Nomura 2022: ingresos netos, como los años siguientes {r.get(2022)}")
for k, y in (("RACE", 2023), ("IBN", 2025)):
    b = {n: fila(E[k], "balance", n)[y] for n in ("Deuda de corto plazo", "Deuda de largo plazo", "Deuda total")}
    caso(abs(b["Deuda de corto plazo"] + b["Deuda de largo plazo"] - b["Deuda total"]) < 0.01 * b["Deuda total"], f"{k} {y}: la deuda por plazo suma el total")

# 7) El paso 13 del control, si está lo bajado de Stock Analysis
if os.path.exists(os.path.join("control_publicacion", "sa.json")):
    import control_antes_de_publicar as K
    with open("data/cache_datos.json", encoding="utf-8") as f:
        filas = {x["ticker"]: x for x in json.load(f)["data"]}
    _o, sin = K.control_cuentas(filas, K._leer("sa.json"), P)
    caso(not sin, f"cuentas que no cierran: {sin[:5]}")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
