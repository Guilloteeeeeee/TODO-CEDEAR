"""25/12/2026 — Tanda 4: las 26 empresas y los 5 ETFs que pidió Guille («carga todos esos cedears»). La puerta única de las que no cotizan en Nueva York
(data/bolsas.py), las cifras ajustadas de la propia empresa (data/cifras_empresa.py), el rendimiento por dividendo de las que solo cotizan en su bolsa, Anthropic, y
los errores que aparecieron al revisarlas una por una."""
import copy
import datetime as dt
import json
import os
import sys
import tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
os.chdir(R)
import pandas as pd  # noqa: E402
from config.sectors import TICKER_TO_SECTOR  # noqa: E402
from data import adr, alertas_datos as AD, bolsas as B, cache_seguro as CS, cifras_empresa as CE, control_filas as CF, historico as H, pagos_sa as PS  # noqa: E402
from data import registro_dividendos as RG, rendimiento as RD  # noqa: E402
from ui import etfs as UE, ficha as FI  # noqa: E402
from ui.numeros import ar  # noqa: E402
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print("OK " if c else "MAL", t)


N26 = "SKHY SMSN HHPD NEC1 PCRF NSAN DTEA ADS BAS BAYN EOAN MBG BSN BBAS3 BPA11 HAPV3 LREN3 MGLU3 NATU3 PRIO3 RENT3 WEGE3 ANT B3SA3 RDOR3 EQTL3".split()
C = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
F = json.load(open("data/fichas.json", encoding="utf-8"))["datos"]
P = json.load(open("data/paquetes_yahoo.json", encoding="utf-8"))["datos"]

# ---- Están las 26, completas, con Fair Value, y las 348 también («NO PUEDE NO TENER FAIR VALUE»)
chk(all(t in C and t in F and P.get(t, {}).get("estados") and t in TICKER_TO_SECTOR for t in N26), "las 26 con cache, ficha, estados y sector")
chk(all(FI.industria_de(t) for t in N26) and all(F[t].get("descripcion_es") and F[t].get("ceo") or t in ("MGLU3", "B3SA3") for t in N26), "industria, descripción en castellano y CEO")
sin = [t for t, r in C.items() if not r.get("fair_value") or r.get("score_total") is None]
chk(not sin, f"ninguna de las {len(C)} sin Fair Value ni categoría: {sin}")
chk(all(r.get("pais") for r in C.values()), "ninguna sin país (Agnico Eagle había quedado vacío)")

# ---- La puerta única: el símbolo de BYMA es de OTRA empresa en Yahoo y en Stock Analysis
chk(B.simbolo("BAS") == "BAS.DE" and B.simbolo("BSN") == "BN.PA" and B.simbolo("BPA11") == "BPAC11.SA" and B.simbolo("KO") == "KO", "cada una con su símbolo de Yahoo")
chk(B.url_sa("https://stockanalysis.com/stocks/ads/financials/") == "https://stockanalysis.com/quote/etr/ADS/financials/" and "stocks/ko/" in B.url_sa("https://stockanalysis.com/stocks/ko/ratios/"),
    "y su página de Stock Analysis")
r = B.registro("SMSN")
i = B.convertir_info({"currentPrice": 80000.0, "marketCap": 5e14, "sharesOutstanding": 6e9, "trailingEps": 5000.0, "beta": 1.1, "companyOfficers": [{"name": "X", "totalPay": 5.099e9}, {"name": "Y"}]},
                     "SMSN", r, 0.00075)
chk(i["currentPrice"] == 80000 * .00075 * 25 and i["marketCap"] == 5e14 * .00075 and i["sharesOutstanding"] == 6e9 / 25 and i["beta"] == 1.1 and i["currency"] == "USD",
    "Samsung: precio por certificado de 25 acciones, valor en bolsa en dólares")
chk(round(i["companyOfficers"][0]["totalPay"] / 1e6, 1) == 3.8 and "totalPay" not in i["companyOfficers"][1], "las remuneraciones, en dólares (decía que el CEO de Samsung cobra 5.100 millones)")
chk(max((o.get("pago") or 0) for t in N26 for o in (P[t].get("gobierno") or {}).get("directivos") or []) < 3e7, "ninguna remuneración de más de 30 millones de dólares en las guardadas")
h = pd.DataFrame({"Close": [100.0, 110.0], "Dividends": [0.0, 5.0], "Volume": [1, 1]}, index=pd.to_datetime(["2026-01-02", "2026-01-05"]))
g = B.convertir_historial(h, B.registro("ADS"), {dt.date(2026, 1, 2): 1.1, dt.date(2026, 1, 5): 1.2})
chk(round(g["Close"].iloc[0], 6) == 110 and round(g["Close"].iloc[1], 6) == 132 and round(g["Dividends"].iloc[1], 6) == 6 and h["Close"].iloc[0] == 100, "historial: cada día con su tipo de cambio")
chk(B.relacion_conocida("SMSN") == 25 and B.relacion_conocida("KO") is None and adr.relacion("NSAN") == 2, "acciones por certificado")
chk(B.a_dolares({"ADS.DE": (200.0, "d", .01), "EURUSD=X": (1.1,)}, ["ADS"])["ADS"] == (200.0 * 1.1, "d", .01) or round(B.a_dolares({"ADS.DE": (200.0, "d", .01), "EURUSD=X": (1.1,)}, ["ADS"])["ADS"][0], 6) == 220,
    "precio de hoy en dólares, con la variación de su bolsa")

# ---- Cifras ajustadas que publica la empresa
E = CE.leer()
chk({"EOAN", "BAYN", "EQTL3", "BAS"} <= set(E) and all(len([1 for x in e["anios"].values() if x.get("neto")]) >= 3 and e["fuentes"] and e["cuenta"] for e in E.values()), "E.ON, Bayer, Equatorial y BASF con 3 años o más, cuenta y fuentes")
f0 = {k: v for k, v in C["EQTL3"].items()}
f = copy.deepcopy(f0)
CE.deshacer(f)
antes = copy.deepcopy(f)
hoy = dt.date(2026, 12, 25)
chk(CE.aplicar(f, hoy) and f["per_actual"] > 40 and 26 < f["per_mediana"] < 27 and f["ev_ebitda_actual"] == antes["ev_ebitda_actual"] and f["ev_sobre_cap"] == antes["ev_sobre_cap"],
    f"Equatorial: el P/E con su ganancia ajustada ({f['per_actual']}) y el EV/EBITDA de siempre")
CE.deshacer(f)
chk(all(f.get(k) == antes.get(k) for k in ("per_actual", "per_mediana", "historia_anual", "ev_ebitda_actual")), "deshacer la deja como estaba")
f = copy.deepcopy(antes)
chk(not CE.aplicar(f, hoy + dt.timedelta(days=CE.VIGENCIA + 1)) and f["per_actual"] == antes["per_actual"], "vencidas, no se usan")
chk(12 < C["BAS"]["per_mediana"] < 13 and C["BAS"]["score_total"] < 43, "BASF: la mediana del P/E es 12 y no 33 (Stock Analysis no saca la pérdida de Wintershall Dea)")
chk(C["EOAN"]["per_actual"] < 25 and C["EOAN"]["score_total"] < 40 and C["BAYN"]["score_total"] < 40, "E.ON y Bayer ya no salen baratas por la ganancia contable")

# ---- Rendimiento por dividendo de las que solo cotizan en su bolsa: lo pagado en 12 meses, sin extraordinarios viejos
chk(.015 < C["RDOR3"]["dividend_yield_actual"] < .025 and .008 < C["EQTL3"]["dividend_yield_actual"] < .013 and .035 < C["BBAS3"]["dividend_yield_actual"] < .045,
    "Rede D'Or (decía 11,7 %), Equatorial (4,5 %) y Banco do Brasil")
L = {"BBAS3": {"moneda": "BRL", "pagos": [["2026-09-02", 0.10527], ["2026-06-02", 0.14126]]}}
M = {"BRL": {"usd_por_unidad": {"2026-12-21": 0.2}}}
chk(abs(RD.pagado_local("BBAS3", hoy, L, M) - (0.13978 + 0.14126) * .2) < 1e-9, "Banco do Brasil: los dos pagos del 02/09/2026 (Yahoo anotó uno)")
s = RG.cargar()["series"]
chk(s["BBAS3"]["valores"]["2025"] < s["BBAS3"]["valores"]["2024"] * .4 and s["BPA11"]["valores"]["2025"] > s["BPA11"]["valores"]["2024"], "Banco do Brasil y BTG, por ejercicio")
D = json.load(open("data/score_dividendo.json", encoding="utf-8"))
D = D.get("datos") or D
chk("Recortó el dividendo en 2025" in D["BBAS3"]["riesgo"] and D["BBAS3"]["cifras"]["crec"]["1"] < -60, "Banco do Brasil lo recortó en 2025 (decía que había subido 21 %)")

# ---- Los dos controles nuevos contra los analistas
import control_antes_de_publicar as K  # noqa: E402
EST = json.load(open("data/estimaciones_analistas.json", encoding="utf-8"))["datos"]
f = copy.deepcopy(C["EOAN"])
CE.deshacer(f)
f["detalle"] = dict(f["detalle"], per=dict(f["detalle"]["per"], actual=f["per_actual"]))
chk(K.control_analistas({"EOAN": f}, EST)[1] and not K.control_analistas(C, EST)[1], "control 14: ve a E.ON con la ganancia contable y hoy no queda ninguna sin explicar")
g = dict(C["BAS"], detalle={"per": {"actual": 20.5, "mediana": 32.8, "score": 90, "referencia": "propia"}})
SAF = {"BAS": {"rat": {"Forward PE": {"Current": "18.2", "FY 2025": "17.98", "FY 2024": "14.56", "FY 2023": "12.57", "FY 2022": "11.21"}}}}
chk(len(K.control_adelantado({"BAS": g}, SAF)) == 2 and len(K.control_adelantado({"BAS": C["BAS"]}, SAF)) == 1, "control 15: ve a BASF barata con la ganancia de Stock Analysis y cara con la de la empresa")

# ---- 26/12/2026: la valuación y la ficha trabajan con los mismos renglones
from data import yahoo_limpio as YL  # noqa: E402
Y = [pd.Timestamp(f"{y}-12-31") for y in (2025, 2024, 2023)]
I = pd.DataFrame([[3458.0, 2959.0, 2959.0], [500.0, 400.0, 300.0], [1.0, 1.0, 1.0]], index=["Operating Income", "Net Income", "Diluted EPS"], columns=Y)


class Falso:
    ticker, income_stmt, quarterly_income_stmt = "LREN3", I, I
    ttm_income_stmt = I[Y[:1]]


v = YL.limpio(Falso())
e = P["LREN3"]["estados"]["resultados"]
ficha = dict(zip(e["anios"], next(f[1] for f in e["filas"] if f[0] == "Resultado operativo")))
chk(v.income_stmt.loc["Operating Income", Y[0]] == ficha[2025] and v.ttm_income_stmt.loc["Operating Income", Y[0]] == ficha[e["anios"][0]]
    and v.quarterly_income_stmt.loc["Operating Income"].isna().all() and I.loc["Operating Income", Y[0]] == 3458, "Renner: la valuación usa el resultado operativo de la ficha")
chk(list(v.financials.index) == list(v.income_stmt.index) == ["Operating Income", "Net Income"], "«financials» es el mismo estado: también pasa por la limpieza")
chk(4.4 < C["LREN3"]["historia_anual"]["ev_ebitda"]["2025"] < 4.6 and 6 < C["LREN3"]["ev_ebitda_mediana"] < 7, "la mediana de Renner es 6,5 y no 3,8")
chk([c.year for c in YL.limpiar("income_stmt", I, "NATU3").columns] == [2025, 2024] and len(YL.limpiar("quarterly_income_stmt", I, "NATU3").columns) == 3
    and P["NATU3"]["estados"]["resultados"]["anios"][1:] == [2025, 2024], "Natura: sin 2022 y 2023, que son de otra empresa del grupo")
chk(K.moneda_bolsa("SMSN") == "KRW" and K.moneda_bolsa("DTEA") == "USD" and K.moneda_bolsa("NSAN") == "JPY" and K.moneda_bolsa("TM") == "USD", "control: Stock Analysis da el valor en bolsa en la moneda de esa bolsa")

# ---- Los pagos que Yahoo perdió
U = H.leer("dividendos.json", {})
n = PS.completos("NATU3", U["NATU3"], hoy)
chk({"2022-04-22", "2024-03-20"} <= {str(x[0])[:10] for x in n}, "Natura: vuelven los dividendos de 2022 y 2024")
chk(sum(1 for x in PS.completos("NSAN", U["NSAN"], hoy) if str(x[0])[:4] >= "2015") >= 10, "Nissan: los de Tokio de 2015 en adelante")

# ---- Pantalla
fila = dict(C["PRIO3"])
h1 = FI._tile_estadisticas(fila, F["PRIO3"], {"per": {"2024": 7.2, "2025": 44394.02}})
chk("44394" not in h1 and "44.394" not in h1 and "7,2x" in h1, "un año con ganancia casi nula no muestra un P/E de 44.394")
d = {"ex_fecha": "2026-09-23", "monto": 0.0439, "ultimos": [[dt.date(2026, 12, 23), 0.0439], [dt.date(2026, 9, 23), 0.0472]], "trayectoria": {}}
h2 = FI.tab_dividendos(fila, d)
chk("23/12/2026" in h2.split("Últimos pagos")[0] and "23/09/2026" not in h2.split("Últimos pagos")[0], "la última fecha de corte es la del último pago")
h3 = FI.tab_directivos({"directivos": [{"nombre": "Mr. Christian George Egan", "cargo": "President of Statutory Auditors", "edad": 50, "pago": None}, {"nombre": "Ana Paz", "cargo": "CFO"}]}, None, "Christian Egan")
chk("Statutory Auditors" not in h3 and ">CEO<" in h3 and FI.tab_directivos({"directivos": [{"nombre": "Ana Paz", "cargo": "CFO"}]}, None, "Christian Egan").count(">CEO<") == 0, "el CEO de B3, aunque Yahoo le ponga otro cargo")
chk(FI._monto_estado(797388.55, "eps", "KRW") == "797.388,55" and FI._pct_sig(11.269)[0] == "+1.126,9%", "punto de miles")
chk("0,0030" in UE._pago(0.003) and "0,14" in UE._pago(0.14), "un dividendo de ETF de menos de diez centavos, con cuatro decimales")
T = pd.DataFrame([dict(r, industria=FI.industria_de(t), sector_macro=str(FI.partes_sector(r["sector"])[0] or "")) for t, r in C.items()])
h4 = FI.tab_competidores(T[T.ticker == "HAPV3"].iloc[0], T, P)
chk("empresas del sector " in h4 and "de el sector" not in h4 and "empresas de la industria" in FI.tab_competidores(T[T.ticker == "KO"].iloc[0], T, P), "«del sector», no «de el sector»")
a = open("app.py", encoding="utf-8").read()
chk("guardados el" not in a and "Datos al" not in a.replace("«Datos al", ""), "ninguna leyenda con la fecha de los datos")
chk(ar("1,234.56") == "1.234,56", "coma decimal y punto de miles (Guille 25/12/2026)")

# ---- Bajadas de pocas empresas: no borran lo de las demás
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, "a.json")
    AD.escribir("paquetes", "01/01/2027", [{"ticker": "KO", "tipo": "x", "detalle": "1"}, {"ticker": "PEP", "tipo": "x", "detalle": "2"}], p)
    q = AD.escribir("paquetes", "02/01/2027", [{"ticker": "PEP", "tipo": "x", "detalle": "3"}], p, solo={"PEP"})["secciones"]["paquetes"]["alertas"]
    chk({(x["ticker"], x["detalle"]) for x in q} == {("KO", "1"), ("PEP", "3")} and q[0]["nueva"] is True, "alertas: queda la de Coca-Cola, sin avisar todavía")
    q = AD.escribir("paquetes", "03/01/2027", [], p)["secciones"]["paquetes"]["alertas"]
    chk(q == [], "una bajada completa sí las reemplaza")
    m = os.path.join(td, "m.json")
    CF.escribir_medicion([{"ticker": "KO", "fila": "a"}, {"ticker": "PEP", "fila": "a"}], "x", m)
    CF.escribir_medicion([{"ticker": "PEP", "fila": "b"}], "y", m, solo={"PEP"})
    chk([c["ticker"] + c["fila"] for c in json.load(open(m, encoding="utf-8"))["comparaciones"]] == ["KOa", "PEPb"], "medición: ídem")
    chk(H.foto_mensual("etfs", {"QLD": {"precio": 1.0, "dividendos": {"ultimo": {"fecha": dt.date(2026, 12, 23), "monto": .1}}}}, ("precio", "dividendos"), "2026-12", td) == 1
        and json.load(open(os.path.join(td, "fotos", "2026-12.json"), encoding="utf-8"))["etfs"]["QLD"]["dividendos"]["ultimo"]["fecha"] == "2026-12-23"
        and not [x for x in os.listdir(os.path.join(td, "fotos")) if x.endswith(".tmp")], "la foto del mes de los ETFs se guarda con las fechas de sus dividendos")
x = [{"ticker": "AEM", "pais": None, "sector_yf": float("nan"), "beta": None}]
chk(CS.conservar_fijos(x, {"AEM": {"pais": "Canada", "sector_yf": "Basic Materials", "beta": .6}}) == ["AEM"] and x[0]["pais"] == "Canada" and x[0]["beta"] == .6, "si Yahoo no manda el país, queda el anterior")

# ---- El bajador de logos no trae el de otra empresa
import descargar_logos as DL  # noqa: E402
DL._de_stock_analysis = lambda t: None
chk([a for a, _ in DL._fuentes("BAS")] == ["google"] and [a for a, _ in DL._fuentes("ANT")] == ["google"] and [a for a, _ in DL._fuentes("KO")][0] == "parqet", "logos: BAS, ADS y ANT por su dominio")
print(f"\nOK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
