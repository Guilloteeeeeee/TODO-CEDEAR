"""24/12/2026 — Errores corregidos en los dividendos (Guille: «lo que se deba a errores corregilo directamente pero informame»):
pagos que Yahoo pierde o repite, extraordinarios contados como recorte, dividendo anual de las que pagan desparejo y rendimiento neto de impuestos."""
import datetime as dt
import json
import os
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", m)


from data import historico as H, paquetes_yahoo, pagos_sa as PS, registro_dividendos as RD, rendimiento as R, yahoo_extra as YE  # noqa: E402
from scoring import dividendo as SD  # noqa: E402

HOY = dt.date(2026, 12, 24)
cap = "2026-12-24"

# 1) pagos que Yahoo pierde: los completa Stock Analysis solo si los dos registros hablan de lo mismo
y = [["2025-03-24", 0.37], ["2025-06-23", 0.37], ["2026-03-16", 0.40], ["2026-06-15", 0.40]]
sa = {"X": {"pagos": [["2025-03-24", 0.37, None, cap], ["2025-06-23", 0.37, None, cap], ["2025-09-22", 0.40, None, cap], ["2025-12-22", 0.40, None, cap],
                      ["2026-03-16", 0.40, None, cap], ["2026-06-15", 0.40, None, cap], ["2027-01-10", 0.45, None, cap]]}}
c = PS.completar("X", y, sa, {}, HOY)
chk([p[0] for p in c if p not in y] == ["2025-09-22", "2025-12-22"], f"entran los dos que faltan y no el que todavía no se pagó ({c})")
neto = {"X": {"pagos": [[f, round(m * k, 4), None, cap] for (f, m), k in zip(y, (0.65, 0.70, 0.65, 0.85))] + [["2025-09-22", 0.26, None, cap]]}}
chk(PS.completar("X", y, neto, {}, HOY) == y, "si Stock Analysis lo da neto de impuestos, no se completa nada")
raro = {"X": {"pagos": sa["X"]["pagos"][:2] + [["2025-09-22", 21.67, None, cap]] + sa["X"]["pagos"][4:6]}}
chk(len(PS.completar("X", y, raro, {}, HOY)) == 4, "un monto disparatado no entra (América Móvil 2023)")
chk(PS.por_fecha("X", {"X": {"pagos": [["2026-01-05", 1.0, None, "2026-02-01"]]}}, {"X": [["2026-06-01", 4.0]]}, HOY) == {"2026-01-05": 0.25}, "ajusta por un split posterior a la bajada")

# 2) pagos de más: el mismo dos veces o algo que no es un dividendo
HD = json.load(open("data/historico/dividendos.json", encoding="utf-8"))
f = lambda t: {p[0] for p in PS.sin_repetidos(t, HD[t], hoy=HOY)}  # noqa: E731
chk("2023-05-12" not in f("HDB") and "2023-08-14" in f("HDB"), "HDFC 2023: queda uno solo")
chk("2024-05-31" not in f("NGG") and "2024-06-07" in f("NGG"), "National Grid 2024: el derecho de suscripción no es un dividendo")
chk("2022-09-28" not in f("AMX"), "América Móvil 2022: la escisión no es un dividendo")
chk(len(PS.sin_repetidos("KO", HD["KO"], hoy=HOY)) == len(HD["KO"]), "Coca-Cola: no se saca nada")
chk(not {"2026-01-20", "2026-02-06"} & f("BNY"), "Bank of New York: los dos pagos de 0,051 no son suyos")

# 3) lo que muestra la ficha: el total de cada año
P = paquetes_yahoo.cargar()[0]
an = lambda t: dict(P[t]["dividendos"]["trayectoria"]["anuales"])  # noqa: E731
chk(an("TM")[2025] > 6, f"Toyota 2025: los dos pagos ({an('TM')[2025]})")
chk(abs(an("JCI")[2025] - 1.54) < 0.01, f"Johnson Controls 2025: 1,54 ({an('JCI')[2025]})")
chk(an("NGG")[2024] < 4, f"National Grid 2024 sin el derecho de suscripción ({an('NGG')[2024]})")
chk(abs(an("BABA")[2025] - 2.0) < 0.01, "Alibaba 2025: la ficha muestra el total pagado, con el extraordinario")
d = YE.analizar_dividendos({"lastDividendValue": 3.457}, [(dt.date.fromisoformat(a), b) for a, b in HD["TM"]], ticker="TM")
chk(d["ultimos"][0][0].year == 2026 and abs(d["monto"] - d["ultimos"][0][1]) < 1e-9, f"Toyota: el último pago es de 2026 ({d['ultimos'][0]})")

# 4) rendimiento de hoy en bruto
chk(R.elegir(3.083, 4.74, 4.773) == (4.74, True), "Novartis: neto de impuestos → el bruto de Yahoo")
chk(R.elegir(3.730, 2.00, 3.75) == (3.75, False), "HSBC: Yahoo multiplica el último pago por 4; queda Stock Analysis (3,75)")
chk(R.elegir(3.407, 3.96, 3.44) == (3.44, False), "BHP: Yahoo se pasa y Stock Analysis coincide con lo pagado")
chk(R.elegir(0.0727, 0.14, 0.095) == (0.095, True), "AmBev: ni el neto ni el último pago × 2: lo pagado en 12 meses")
chk(R.elegir(2.12, 2.12, None) == (2.12, False), "Coca-Cola: no cambia")
fila = {"ticker": "X", "precio_actual": 100.0, "dividend_yield_actual": 0.021, "annual_dividend": 3.23, "rend_total_actual": 0.05, "fuentes": {"dividend_yield": "Stock Analysis", "rend_total": "Stock Analysis"}}
r1 = R.corregir([fila], lambda t: None, HOY, {}, {})
chk(r1 == [("X", 0.021, 0.0323)] and fila["rend_total_actual"] == 0.0613 and fila["dividendo_anual_app"] == 3.23, f"cambia el rendimiento y el total por la misma diferencia ({fila})")
chk(R.corregir([fila], lambda t: None, HOY, {}, {}) == [] and fila["dividend_yield_actual"] == 0.0323, "correrlo dos veces da lo mismo")
C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
chk(all(abs(x["dividendo_anual_app"] / x["precio_actual"] / x["dividend_yield_actual"] - 1) < 0.12 for x in C.values() if x.get("dividendo_anual_app") and x.get("dividend_yield_actual")),
    "en toda la app, dividendo anual ÷ precio = rendimiento")
chk(C["NVS"]["dividend_yield_actual"] > 0.028, f"Novartis en la tabla: {C['NVS']['dividend_yield_actual']}")

# 5) lectura de los recortes
q = lambda a, m, meses=(3, 6, 9, 12): [[f"{a}-{x:02d}-15", v] for x, v in zip(meses, m)]  # noqa: E731
ntes = sum((q(a, m) for a, m in ((2021, [.5] * 4), (2022, [.40, .32, .36, .43]), (2023, [.27, .46, .52, .49]), (2024, [1.08, .49, .43, .43]), (2025, [1.22, .67, .57, .57]))), [])
h = SD.analizar_dividendos(ntes, hoy=dt.date(2026, 1, 20))
chk(2024 not in h["recortes"], f"pagos desparejos: 2024 pagó más que 2023, no es recorte ({h['recortes']})")
dow = sum((q(a, [.70] * 4) for a in range(2019, 2025)), []) + q(2025, [.70, .70, .35, .35]) + q(2026, [.35, .35, .35])
h = SD.analizar_dividendos(dow, hoy=dt.date(2026, 11, 20))
chk(2025 in h["recortes"] and not h["recorte_en_curso"] and h["anual_actual"] == 1.40, f"Dow: el recorte fue en 2025, no este año ({h['recortes']}, {h['recorte_en_curso']})")
corte = sum((q(a, [.50] * 4) for a in range(2019, 2026)), []) + q(2026, [.50, .25, .25])
chk(SD.analizar_dividendos(corte, hoy=dt.date(2026, 11, 20))["recorte_en_curso"], "un recorte de este año se sigue viendo")
chk(2023 in SD.analizar_dividendos(sum((q(a, [.50] * 4) for a in range(2018, 2023)), []) + sum((q(a, [.30] * 4) for a in (2023, 2024, 2025)), []), hoy=dt.date(2026, 1, 20))["recortes"], "un recorte de verdad sigue siendo recorte")
desp = sum((q(a, [.10, .45, .10, .10]) for a in range(2020, 2027)), [])
chk(abs(SD.analizar_dividendos(desp, hoy=dt.date(2026, 12, 20))["anual_actual"] - 0.75) < 1e-9, "paga desparejo: el año es la suma de los 4 pagos, no el último × 4")
sube = sum((q(a, [.25] * 4) for a in range(2020, 2026)), []) + q(2026, [.25, .25, .25, 1.0])
chk(SD.analizar_dividendos(sube, hoy=dt.date(2026, 12, 20))["anual_actual"] == 4.0, "una suba fuerte y única sigue siendo el último pago × 4")
empieza = [["2025-12-10", .14], ["2026-03-10", .14], ["2026-06-10", .14], ["2026-09-10", .14]]
chk(abs(SD.analizar_dividendos(empieza, hoy=dt.date(2026, 11, 20), sigue_pagando=True)["anual_actual"] - .56) < 1e-9, "PayPal: recién empieza y ya paga por trimestre")

# 6) el score con los datos verdaderos
import calibrar_dividendo as K  # noqa: E402
est = json.load(open("data/estimaciones_analistas.json", encoding="utf-8"))["datos"]
ts = ["HSBC", "SAP", "INFY", "KB", "NMR", "BABA", "JD", "CX", "JCI", "DOW", "KO", "ABEV"]
res = K.calcular_todo(ts, C, P, H.leer("estados.json", {}), H.leer("splits.json", {}), HD, H.leer("precios_mensuales.json", {}), est)
hv = {t: res[t]["v4"]["historial"] for t in ts}
for t, uc in (("HSBC", 2020), ("KB", 2020), ("SAP", None), ("INFY", None), ("BABA", None), ("JD", None), ("CX", None), ("JCI", None), ("DOW", 2025), ("KO", None)):
    chk(hv[t]["ultimo_corte"] == uc and not hv[t]["en_curso"], f"{t}: último recorte {uc} ({hv[t]['ultimo_corte']}, en curso {hv[t]['en_curso']})")
chk(hv["NMR"]["ultimo_corte"] < 2026, "Nomura: los 10 yenes por los 100 años no hacen un recorte en 2026")
chk(hv["SAP"]["racha"] >= 15, f"SAP: años seguidos de aumentos ({hv['SAP']['racha']})")
pay = {v["clave"]: v["valor"] for v in res["HSBC"]["v4"]["variables"]}["eps_payout"]
chk(45 < pay < 53, f"HSBC reparte cerca de la mitad de lo que gana, no el 26 % ({pay:.0f} %)")
chk(all(x.get("motivo") and x.get("fuentes") for x in RD.cargar()["pagos"]) and all(x.get("tipo") for x in RD.cargar()["pagos"]), "cada corrección tiene motivo, fuente y tipo")
fal = [r for r in RD.cargar()["pagos"] if r["serie"] == "dolares" and not any(p[0] == r["fecha"] and abs(p[1] - r["valor_original"]) < 1e-6 for p in HD[r["ticker"]])]
chk(not fal, f"las correcciones en dólares siguen encontrando su pago ({[(r['ticker'], r['fecha']) for r in fal]})")

# 24/12/2026 (Andina): Stock Analysis y Yahoo coinciden entre sí y los dos se quedan cortos contra lo pagado en 12 meses, acá y en Santiago
from data import rendimiento as _RD  # noqa: E402
import datetime as _dtt  # noqa: E402
_f = [{"ticker": "AKO-B", "precio_actual": 27.3, "dividend_yield_actual": 0.04, "annual_dividend": 1.07, "fuentes": {"dividend_yield": "Stock Analysis"}}]
_loc = {"AKO-B": {"moneda": "CLP", "pagos": [["2026-05-08", 112.2], ["2026-08-24", 56.1], ["2026-10-23", 40.15], ["2026-12-11", 56.1]]}}
_mon = {"CLP": {"usd_por_unidad": {"2026-12-01": 0.00099}}}
_pg = lambda t: [["2026-05-08", 0.751], ["2026-08-21", 0.364], ["2026-10-23", 0.247], ["2026-12-11", 0.325]]      # noqa: E731
_RD.corregir(_f, _pg, _dtt.date(2026, 12, 24), _loc, _mon)
chk(_f[0]["dividend_yield_actual"] == 0.0618 and _f[0]["dividendo_anual_app"] == 1.687, f"Andina: 6,18 % y no 4 % ({_f[0]['dividend_yield_actual']})")
_f = [{"ticker": "KO", "precio_actual": 94.0, "dividend_yield_actual": 0.0225, "annual_dividend": 2.12, "fuentes": {"dividend_yield": "Stock Analysis"}}]
_RD.corregir(_f, _pg, _dtt.date(2026, 12, 24), _loc, _mon)
chk(_f[0]["dividend_yield_actual"] == 0.0225, "Coca-Cola no se toca")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
