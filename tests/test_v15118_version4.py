"""v1.5.118: Score de Seguridad del Dividendo, versión 4.0 (Método final del 07/12/2026; scoring/dividendo_v4.py) y registro de correcciones."""
import datetime as dt
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", m)


from data import registro_dividendos as RD  # noqa: E402
from scoring import dividendo as SD  # noqa: E402
from scoring import dividendo_v1 as V1  # noqa: E402
from scoring import dividendo_v4 as V4  # noqa: E402

AN = ["2026 (TTM)", 2025, 2024, 2023, 2022]


def est(ebit=500.0, inte=50.0, ebitda=700.0, neto=(300.0,) * 5, ventas=(1200, 1150, 1100, 1050, 1000), fcf=400.0, divp=-150.0,
        deuda=1500.0, caja=500.0, at=5000.0, rr=2500.0, tes=0.0, eps=4.0):
    f = lambda v: [v] * 5  # noqa: E731
    return {"resultados": {"anios": AN, "filas": [["Ingresos", list(ventas), "t"], ["Resultado operativo", f(ebit), "t"], ["EBITDA", f(ebitda), "m"],
                                                  ["Gasto por intereses", f(inte), "m"], ["Resultado neto", list(neto), "t"],
                                                  ["Ganancia por acción (diluida)", f(eps), "eps"]]},
            "balance": {"anios": AN, "filas": [["Deuda total", f(deuda), "m"], ["Caja e inversiones de corto plazo", f(caja), "m"],
                                               ["Activo total", f(at), "t"], ["Ganancias retenidas", f(rr), "m"], ["Acciones en tesorería", f(tes), "m"]]},
            "flujo": {"anios": AN, "filas": [["Flujo de efectivo libre", f(fcf), "t"], ["Dividendos pagados", f(divp), "m"]]}}


def subas(desde=2005, hasta=2025, v0=1.0, paso=0.05):
    return {a: round(v0 + paso * (a - desde), 4) for a in range(desde, hasta + 1)}


REG = {}       # registro vacío para los casos sintéticos


def e(tasa=None, **k):
    # sin "recortes": la serie se lee sola (con la lista de recortes de la lectura de pagos, solo cuentan los que esa lectura marcó)
    h = {"ultimo_completo": 2025, "recorte_en_curso": False, "tasa": tasa if tasa is not None else subas(),
         "anual_actual": 1.5, "pagado_12m": 1.5, "extra_12m": 0.0}
    base = {"ticker": "X", "grupo": "Industrial", "dividendo_anual": 1.5, "estados": est(), "historial": h, "registro": REG,
            "estimacion": {"actual": 4.0, "proximo": 4.0, "fecha": "2026-11-01"}, "mes_cierre": 12, "hoy": dt.date(2026, 11, 16),
            "fuente_historial": "dolares", "industria": "Beverage (Soft)"}
    base.update(k)
    return base


def v(r, clave):
    return next((x for x in r["variables"] if x["clave"] == clave), None)


def pasos(r):
    return {p[0]: p[1] for p in r.get("pasos", [])}


# 1) empresa sana con 20 años de subas: base 100, +5 de aspirante, tope 99; la versión 4 es la de siempre y la 3 sigue disponible
r = V1.calcular(e())
chk(r.get("version") == "4.0" and r["score"] == 99 and pasos(r).get("premio por racha") == 5, f"sana: {r['score']} {r.get('pasos')}")
chk(V1.calcular_v3(e()).get("score") is not None and "version" not in V1.calcular_v3(e()), "la versión 3 sigue disponible")
chk(r["categoria"] == "Muy seguro" and V4.categoria(80) == "Muy seguro" and V4.categoria(79) == "Seguro" and V4.categoria(59) == "Límite",
    "categorías 0-19 / 20-39 / 40-59 / 60-79 / 80-100")

# 2) bordes: el valor exacto de un corte va a la gris; prueba ácida eliminada; payout futuro de generales crítico más de 75 %
chk(V4.zona(5.0, 5.0, 2.0, (25, 10, 0), False) == 10 and V4.zona(2.0, 5.0, 2.0, (25, 10, 0), False) == 10, "cobertura 5,0 y 2,0: gris")
chk(V4.zona(75.0, 55, 75, (15, 7, 0), True) == 7 and V4.zona(75.1, 55, 75, (15, 7, 0), True) == 0, "payout futuro 75 % gris, 75,1 % crítico")
chk(v(r, "acida") is None and sum(x["max"] for x in r["variables"]) == 95, "generales sobre 95 puntos, sin prueba ácida")

# 3) racha corta: menos de 7 años de subas resta 10; con recorte, la mayor completa más la mitad de la menor
t3 = subas(2019, 2025)                          # 6 años de subas (2020-2025)
r = V1.calcular(e(tasa=t3))
chk(pasos(r).get("racha corta") == -10, f"racha de 6 años: −10 ({r.get('pasos')})")
t = subas(2010, 2025)
t[2021] = t[2020] * 0.8                          # recorte en 2021 (hace 4 años) y después sube: racha 4
for a in range(2022, 2026):
    t[a] = t[a - 1] * 1.05
r = V1.calcular(e(tasa=t))
chk(pasos(r).get("recorte y racha corta") == -30, f"recorte −25 + racha −10 → −30 ({r.get('pasos')})")

# 4) congelamiento: 3 años quietos que no vienen de un recorte → techo 79 y sin premio; quietos después de un recorte = recorte simple
t = subas(2000, 2025)
for a in (2019, 2020, 2021):
    t[a] = t[2018]
for a in range(2022, 2026):
    t[a] = t[a - 1] * 1.05
h = V4.historial(e(tasa=t))
chk(h["congelamiento"] == 3, f"3 años de congelamiento ({h['congelamiento']})")
t2 = dict(subas(2000, 2025))
t2[2019] = t2[2018] * 0.7
for a in (2020, 2021, 2022):
    t2[a] = t2[2019]
h2 = V4.historial(e(tasa=t2))
chk(h2["congelamiento"] == 0 and h2["ultimo_corte"] == 2019, "quietos después de un recorte: recorte simple, sin congelamiento")

# 5) errático (ejemplo del método): 1,00 · 1,10 · 0,90 · 1,10 · 1,10 · 0,90 · 1,10 · 1,10 · 0,90 · 1,10 · 1,10
serie = [1.00, 1.10, 0.90, 1.10, 1.10, 0.90, 1.10, 1.10, 0.90, 1.10, 1.10]
chk(V4.historial(e(tasa={2015 + i: x for i, x in enumerate(serie)}))["erratico"], "errático: sube y baja sin tendencia")
serie = [1.00, 1.10, 0.95, 1.10, 1.15, 1.20, 1.05, 1.20, 1.25, 1.30, 1.35]
chk(not V4.historial(e(tasa={2015 + i: x for i, x in enumerate(serie)}))["erratico"], "dos tropiezos con 8 de 10 subas: recorte simple")

# 6) suspensión: hasta 3 años, fechada en el último año sin pago; más de 3 años, historia nueva
t = subas(2010, 2025)
t[2020] = t[2021] = t[2022] = 0.0
h = V4.historial(e(tasa=t))
chk(h["ultimo_corte"] == 2022 and h["historia_nueva_desde"] is None, f"suspensión 2020-2022 fechada en 2022 ({h['ultimo_corte']})")
t = subas(2005, 2025)
for a in range(2012, 2017):
    t[a] = 0.0
h = V4.historial(e(tasa=t))
chk(h["historia_nueva_desde"] == 2017 and h["ultimo_corte"] is None, "5 años sin pagar: historia nueva desde 2017")

# 7) variable principal faltante → No clasificable; secundaria faltante → techo 79
r = V1.calcular(e(estados=est(), estimacion=None))
chk(r["score"] == 79 and any("falta: payout_futuro" in x for x in r["techos"]), f"sin estimación: techo 79 ({r['score']} {r['techos']})")
r = V1.calcular(e(grupo="Bancos y seguros", cet1=12.0, cet1_requisito=None))
chk(r["score"] is None and not r["clasificable"] and "cet1" in r["motivo"], "banco sin requisito de CET1: No clasificable")
r = V1.calcular(e(grupo="Bancos y seguros", cet1=12.0, cet1_requisito=10.5))
chk(v(r, "cet1")["pts"] == 10, "CET1 = requisito + 1,5 exacto: gris")
r = V1.calcular(e(grupo="Bancos y seguros", cet1=12.1, cet1_requisito=10.5))
chk(v(r, "cet1")["pts"] == 25 and sum(x["max"] for x in r["variables"]) == 70, "CET1 más de requisito + 1,5: seguro; bancos sobre 70")

# 8) para pasar de 79 todas las variables tienen que estar en zona segura (ventas 2 % → gris → techo 79)
r = V1.calcular(e(estados=est(ventas=(1061, 1040, 1020, 1000, 980))))
chk(r["score"] == 79 and any("no todas" in x for x in r["techos"]), f"ventas en gris: techo 79 ({r['score']})")

# 9) frenos: pérdida aislada y cubierta → 39; pérdida repetida → 19; colapso de solvencia (cobertura < 1,5) → 19
r = V1.calcular(e(estados=est(neto=(-50.0, -50.0, 300.0, 300.0, 300.0))))
chk(r["score"] == 39 and pasos(r).get("freno") == 39, f"pérdida aislada y cubierta: 39 ({r['score']} {r.get('pasos')})")
r = V1.calcular(e(estados=est(neto=(-50.0, -50.0, -10.0, 300.0, 300.0))))
chk(r["score"] == 19, f"pérdida repetida: 19 ({r['score']})")
r = V1.calcular(e(estados=est(ebit=70.0)))
chk(r["score"] <= 19 and pasos(r).get("freno") == 19, f"cobertura 1,4: freno 19 ({r['score']})")

# 10) bloque de ciclo: −10 a las industrias de la lista (rótulo de Damodaran de la app)
r = V1.calcular(e(industria="Steel"))
chk(pasos(r).get("bloque de ciclo") == -10, "acero: −10")
chk("Precious Metals" in V4.CICLICAS and "Telecom. Equipment" in V4.CICLICAS, "lista de industrias cíclicas")

# 11) extraordinarios: un pago que sobra y se aleja de la mediana es extraordinario; uno parecido (corrido o empresa nueva) no
chk(SD._sobrantes([("2025-02-01", 0.33), ("2025-05-01", 0.33), ("2025-08-01", 0.33), ("2025-11-01", 0.33), ("2025-12-19", 1.40)], 4) == [("2025-12-19", 1.40)],
    "PACCAR: el pago de 1,40 es extraordinario")
chk(SD._sobrantes([("2025-11-19", 0.14), ("2026-03-04", 0.14), ("2026-06-04", 0.14)], 1) == [], "PayPal: pagos iguales, ninguno extraordinario")
pagos = [(f"{a}-{m:02d}-15", 0.25 if a < 2025 else 0.27) for a in range(2020, 2026) for m in (3, 6, 9, 12)] + [("2024-12-20", 1.0)]
hh = SD.analizar_dividendos(pagos, hoy=dt.date(2026, 1, 10))
chk(abs(hh["extra"][2024] - 1.0) < 1e-6 and hh["extra"][2023] == 0 and abs(hh["anual_actual"] - 1.08) < 1e-6, f"extraordinario de 2024 y dividendo anual 0,27 × 4 ({hh['extra']} {hh['anual_actual']})")
semi = [("2024-06-01", 45.0), ("2024-12-01", 50.0), ("2025-06-01", 45.0), ("2025-12-01", 50.0)]
chk(SD.analizar_dividendos(semi, hoy=dt.date(2026, 2, 1))["anual_actual"] == 95.0, "semestral con anticipo y final distintos: los 2 últimos (45 + 50)")

# 12) registro de correcciones (data/registro_dividendos.json)
reg = RD.cargar()
chk(RD.corregir_pagos("AVGO", [["2018-03-21", 0.35], ["2018-09-18", 0.175]], "dolares") == [["2018-03-21", 0.175], ["2018-09-18", 0.175]], "Broadcom 2018 corregido")
chk(RD.corregir_pagos("RIO", [["2009-07-08", 5.708], ["2010-02-24", 0.45]], "dolares") == [["2010-02-24", 0.45]], "Rio Tinto: el derecho de suscripción se borra")
chk(RD.en_curso("HON") and RD.variable_declarada("ITUB") and RD.variable_declarada("BBD") and RD.tipo("BX") == "administradora", "decisiones de Guille")
chk(RD.puntos_calificacion("S&P", "AA-") == 25 and RD.puntos_calificacion("S&P", "A-") == 10 and RD.puntos_calificacion("S&P", "BBB+") == 0
    and RD.puntos_calificacion("AM Best", "A++") == 25, "escalas de calificación")
kof = V4.historial(e(ticker="KOF", registro=reg, fuente_historial="local"))
chk(kof["estados"].get(2024) == "suba" and kof["ultimo_corte"] is None and kof["fuente"] == "registro", f"KOF: 2024 no es recorte ({kof['estados']})")
deo = V4.historial(e(ticker="DEO", registro=reg))
chk(deo["estados"].get(2024) == "suba" and deo["en_curso"], f"Diageo: 2024 suba informada por la empresa, recorte en curso en 2026 ({deo['estados']})")
hmc = V4.historial(e(ticker="HMC", registro=reg, fuente_historial="local"))
chk(hmc["ultimo_corte"] == 2021, f"Honda por ejercicio: recorte en el ejercicio 2021 ({hmc['ultimo_corte']})")
fp = json.load(open("data/financieras_propias.json", encoding="utf-8"))["datos"]
chk(fp["GM"]["ebit"] == 1666e6 and fp["F"]["ebit"] < 0 and fp["HMC"]["ebit"] < 0 and fp["CAT"]["intereses"] == 547e6,
    "financieras propias con cargos especiales (Guille 07/12/2026)")
chk(json.load(open("data/cet1_bancos.json", encoding="utf-8"))["datos"]["WFC"]["cet1"] == 10.03, "Wells Fargo: CET1 10,03 % del 10-Q")

# 13) con los datos del repositorio: casos que el Método final anticipa
# v1.5.118 (Guille 08/12/2026) ----------------------------------------------------------------------------------------------------
# a) dividendos pagados de 12 meses cargados a mano cuando Yahoo no los trae (registro), con vigencia de 200 días
REG_D = {"dividendos_pagados": {"X": {"periodo": "TTM", "hasta": "2026-09-30", "valor": 150.0}}}
ed = est(divp=None)
r = V1.calcular(e(estados=ed, registro=REG_D))
chk(v(r, "fcf_payout") and abs(v(r, "fcf_payout")["valor"] - 37.5) < 0.01, f"dividendos pagados del registro: 150 ÷ 400 ({v(r, 'fcf_payout')})")
chk(any("del registro" in n for n in r["notas"]), "nota de dividendos pagados del registro")
chk(not any(a["codigo"] == "dividendos_pagados_vencido" for a in r["alertas"]), "vigente: sin alerta")
r = V1.calcular(e(estados=ed, registro=REG_D, hoy=dt.date(2027, 6, 1)))
chk(any(a["codigo"] == "dividendos_pagados_vencido" for a in r["alertas"]), "más de 200 días: alerta para renovarlos")
r = V1.calcular(e(estados=est(divp=-100.0), registro=REG_D))
chk(abs(v(r, "fcf_payout")["valor"] - 25.0) < 0.01, "si Yahoo trae el dato, manda Yahoo")
chk(V1.calcular(e(estados=ed)).get("clasificable") is False, "sin dividendos pagados ni registro: No clasificable")
# b) utility sin FFO ÷ Deuda publicado: la cuenta de la app (flujo operativo ÷ deuda total), como en la versión 3
eu = est()
eu["flujo"]["filas"].append(["Flujo de efectivo operativo", [300.0] * 5, "t"])
r = V1.calcular(e(estados=eu, grupo="Utilities"))
fd = v(r, "ffo_deuda")
chk(fd and abs(fd["valor"] - 20.0) < 0.01 and fd["pts"] == 7.5 and fd.get("fuente") == "app", f"FFO ÷ Deuda de la app: 300 ÷ 1500 = 20 % ({fd})")
r = V1.calcular(e(estados=eu, grupo="Utilities", ffo_deuda_sp={"ffo_deuda": 12.0}))
chk(v(r, "ffo_deuda")["valor"] == 12.0 and v(r, "ffo_deuda").get("fuente") == "empresa", "el publicado por la empresa manda")
# c) volvió a pagar después de más de 3 años sin pagos: historia nueva (sin recorte en curso contra el nivel de antes)
hv = {"ultimo_completo": 2019, "recorte_en_curso": True, "tasa": subas(2005, 2019), "anual_actual": 0.6, "pagado_12m": 0.6, "extra_12m": 0.0}
r = V1.calcular(e(historial=hv, dividendo_anual=0.6))
chk(r["historial"]["historia_nueva_desde"] == 2026 and r["historial"]["ultimo_corte"] is None and r["historial"]["congelamiento"] == 0,
    f"historia nueva desde 2026 ({r['historial']['historia_nueva_desde']}, {r['historial']['ultimo_corte']})")
chk(pasos(r).get("racha corta") == -10 and "recorte" not in pasos(r), f"solo racha corta ({r['pasos']})")
hv3 = dict(hv, ultimo_completo=2023, tasa=subas(2005, 2023))
r = V1.calcular(e(historial=hv3, dividendo_anual=0.6))
chk(r["historial"]["ultimo_completo"] == 2023, "con 2 años sin dato no se completa nada")

try:
    import calibrar_dividendo as C
    from data import historico as H, paquetes_yahoo as PY
    cache = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
    estim = json.load(open("data/estimaciones_analistas.json", encoding="utf-8"))["datos"]
    tks = ["AEG", "JNJ", "HMC", "F", "HOG", "TJX", "PCAR", "KOF", "CCL", "CDE", "GFI", "CEG", "LYG", "XP", "BSBR"]
    res = C.calcular_todo(tks, cache, PY.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {}), H.leer("dividendos.json", {}),
                          H.leer("precios_mensuales.json", {}), estim)
    s4 = {t: (res[t].get("v4") or {}).get("score") for t in tks}
    # con los datos del 19/12/2026 da 43 (payout futuro con 1 analista y sin ventas; para revisar con Guille): antes, con los del 08/12, 63
    # 21/12/2026: 35 (con las ventas de 2022-2025 que decidió Guille el 21/12 entra la variable de ventas: −5,1 % → 0 puntos)
    chk(s4["AEG"] == 35, f"Aegon con el payout en euros: 35 con los datos del 21/12 ({s4['AEG']})")
    chk(v(res["JNJ"]["v4"], "re_ta")["pts"] == 10, "J&J: ganancias retenidas con el renglón combinado, segura")
    chk(all(s4[t] is not None and s4[t] <= 19 for t in ("HMC", "F", "HOG")), f"Honda, Ford y Harley con resultado industrial negativo: 19 o menos ({s4})")
    chk(res["TJX"]["v4"]["historial"]["ultimo_corte"] == 2020, "TJX: suspensión de 2020")
    chk(any(n.startswith("sin extraordinarios") for n in res["PCAR"]["v4"]["notas"]), "PACCAR: sin el extraordinario de diciembre")
    # 08/12/2026: con las estimaciones nuevas las dos lecturas caen en la misma zona y la alerta ya no salta (depende de los datos)
    pf = v(res["KOF"]["v4"], "payout_futuro")
    # 13/12/2026 (v1.5.125): la ganancia de 12 meses ahora viene por ADR (Stock Analysis × 10 de la tabla de ADR) y la estimación se reconoce
    # como «dólares por acción» de esa unidad; el payout es el mismo (45 a 65 %)
    chk(pf and pf.get("base_estimacion") in ("dólares por ADR", "dólares por acción") and 45 < pf["valor"] < 65, f"Coca-Cola FEMSA: payout futuro en su moneda ({pf})")
    chk(all(v(res[t]["v4"], "fcf_payout") and v(res[t]["v4"], "fcf_payout")["valor"] is not None for t in ("CCL", "CDE", "GFI")),
        "Carnival, Coeur y Gold Fields con los dividendos pagados del registro")
    chk(s4["CCL"] == 56 and s4["CDE"] == 69, f"Carnival y Coeur con historia nueva desde 2026: 56 y 69 ({s4['CCL']}, {s4['CDE']})")
    chk(v(res["CEG"]["v4"], "ffo_deuda").get("fuente") == "app", "Constellation: FFO ÷ Deuda de la app")
    chk(v(res["LYG"]["v4"], "cet1")["pts"] == 10 and s4["BSBR"] is not None, "Lloyds en la zona gris del CET1; Santander Brasil con requisito")
    chk(s4["XP"] is None, "XP sin requisito: No clasificable (Guille 08/12/2026)")
    # 20/12/2026: Yahoo da la capitalización de BSBR al doble (acciones × precio del ADR, que son 2 acciones) → acciones por ADR de la tabla
    # 22/12/2026: la capitalización de BSBR ya viene corregida (opción A de Guille); el respaldo de la tabla se prueba con la de Yahoo al doble
    ep = v(res["BSBR"]["v4"], "eps_payout")
    chk(ep and 55 < ep["valor"] < 65, f"Santander Brasil: payout por ejercicio, 7.620 ÷ 12.766 millones = 60 % (no 139 %) ({ep})")
    doble = dict(cache, BSBR=dict(cache["BSBR"], market_cap=35080511488.0))
    r2 = C.calcular_todo(["BSBR"], doble, PY.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {}), H.leer("dividendos.json", {}),
                         H.leer("precios_mensuales.json", {}), estim)["BSBR"]["v4"]
    ep2 = v(r2, "eps_payout")
    chk(ep2 and 55 < ep2["valor"] < 65 and any("tabla" in n for n in r2["notas"]) and r2["score"] == s4["BSBR"],
        f"Santander Brasil: con la capitalización de Yahoo al doble, 2 acciones por ADR de la tabla y el mismo puntaje ({ep2})")
    c1 = json.load(open("data/cet1_bancos.json", encoding="utf-8"))["datos"]
    chk(all(c1[t].get("requisito") for t in ("HSBC", "BCS", "LYG", "SAN", "BBVA", "MUFG", "MFG", "NMR", "KB", "HDB", "ITUB", "BBD", "BSBR")),
        "requisito de CET1 de los 13 bancos")
except FileNotFoundError as ex:
    print("(sin datos del repositorio:", ex, ")")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
