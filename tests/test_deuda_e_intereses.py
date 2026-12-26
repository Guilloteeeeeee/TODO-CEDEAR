"""24/12/2026: deuda incompleta (Honda, Infosys, ADP), alquileres en rublos (Nebius), intereses de 12 meses que no cierran (Marvell, Novo, Toyota), norma
contable del último informe, medianas que no se pierden si Yahoo no contesta, y la frase «no tiene deuda financiera» solo en las que no tienen."""
import datetime as dt
import json
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
OK = MAL = 0


def chk(nombre, cond):
    global OK, MAL
    if cond:
        OK += 1
    else:
        MAL += 1
        print("MAL:", nombre)


from data import cache_seguro as CS, control_filas as CF, ev_ebitda as EV, medicion_ev as ME, sec as SEC, yahoo_limpio as YL  # noqa: E402
from data import score_dividendo as SD  # noqa: E402

F = lambda *fs: [pd.Timestamp(f) for f in fs]      # noqa: E731
N = float("nan")

# --- 1) la deuda de Honda: Yahoo trae solo la de corto plazo
hmc = pd.DataFrame({F("2026-03-31")[0]: [4915.5e9, 4915.5e9, N, 11156.7e9], F("2025-03-31")[0]: [4422.2e9, 4422.2e9, N, 9532.9e9],
                    F("2024-03-31")[0]: [4026.3e9, 4026.3e9, 6058.0e9, 8444.8e9]},
                   index=["Total Debt", "Current Debt", "Long Term Debt", "Total Non Current Liabilities Net Minority Interest"])
x = YL.deuda_a_medias(hmc)
chk("deuda sin la parte de largo plazo: queda vacía", all(pd.isna(x.loc["Total Debt", c]) for c in F("2026-03-31", "2025-03-31")))
chk("el año que trae las dos partes no se toca", x.loc["Total Debt", F("2024-03-31")[0]] == 4026.3e9)
y = YL.limpiar("balance_sheet", hmc, "HMC")
chk("Honda 2026: deuda del 20-F (13.479.863 + 326.944 de alquileres)", y.loc["Total Debt", F("2026-03-31")[0]] == 13806807e6)
chk("Honda 2023-2026: las cuatro del 20-F", [y.loc["Total Debt", c] / 1e6 for c in F("2025-03-31", "2024-03-31")] == [11774190, 10495963])
q = pd.DataFrame({F("2026-09-30")[0]: [N, N], F("2026-06-30")[0]: [N, N]}, index=["Total Debt", "Current Debt"])
chk("Honda: el trimestre lleva la corrección de «fin_12m»", YL.limpiar("quarterly_balance_sheet", q, "HMC").loc["Total Debt", F("2026-09-30")[0]] == 14235183e6)
broker = pd.DataFrame({F("2025-12-31")[0]: [19e6, 19e6, N, 25491e6], F("2023-12-31")[0]: [17e6, 17e6, 11347e6, 9000e6]}, index=hmc.index)
chk("un broker no se toca: su pasivo largo son títulos prestados", YL.deuda_a_medias(broker) is broker)
chk("sin deuda de largo plazo en ningún año, no se toca", YL.deuda_a_medias(hmc.drop(columns=F("2024-03-31"))).loc["Total Debt", F("2026-03-31")[0]] == 4915.5e9)

# --- 2) alquileres sumados a medias
FI = ["Total Debt", "Capital Lease Obligations", "Current Capital Lease Obligation", "Long Term Capital Lease Obligation",
      "Current Debt And Capital Lease Obligation", "Long Term Debt And Capital Lease Obligation", "Long Term Debt"]
c = F("2026-09-30")[0]
infy = pd.DataFrame({c: [516e6, 516e6, 374e6, 516e6, 374e6, 516e6, N]}, index=FI)
z = YL.alquileres_completos(infy)
chk("Infosys: 516 → 890 millones, deuda y alquileres", z.loc["Total Debt", c] == z.loc["Capital Lease Obligations", c] == 890e6)
abnb = pd.DataFrame({c: [2058e6, 63e6, 63e6, 236e6, 63e6, 1995e6, 1995e6]}, index=FI)
z = YL.alquileres_completos(abnb)
chk("Airbnb 2024: 2.058 → 2.294 y su deuda de largo plazo 2.231", (z.loc["Total Debt", c], z.loc[FI[5], c]) == (2294e6, 2231e6))
bien = pd.DataFrame({c: [890e6, 890e6, 374e6, 516e6, 374e6, 516e6, N]}, index=FI)
chk("lo que cierra no se toca", YL.alquileres_completos(bien) is bien)


def est(moneda="USD", **filas):
    e = {"moneda": moneda, "fin_12m": "2026-09-30", "resultados": {"anios": ["2026 (TTM)", 2025], "filas": []}, "balance": {"anios": [2025, 2024], "filas": []},
         "flujo": {"anios": ["2026 (TTM)", 2025], "filas": []}}
    for r, v in filas.items():
        g, rot = {"dt": ("balance", "Deuda total"), "dc": ("balance", "Deuda de corto plazo"), "dl": ("balance", "Deuda de largo plazo"),
                  "i": ("resultados", "Gasto por intereses")}[r]
        e[g]["filas"].append((rot, list(v), "m"))
    return e


val = lambda e, g, r: next(f[1] for f in e[g]["filas"] if f[0] == r)      # noqa: E731
sa = lambda **k: {"moneda": "USD", "fin_12m": "2026-09-30", "balance": {"Deuda total": {"anios": k}}}      # noqa: E731
e = est(dt=[9065.4, 3319.9], dc=[4769.5, 385.4], dl=[4295.9, 3319.9])
chk("ADP 2024: va la suma si Stock Analysis queda más cerca", CF.deuda_por_partes(e, sa(**{"2025": 9206.0, "2024": 3799.0})) == ["2024"] and abs(val(e, "balance", "Deuda total")[1] - 3705.3) < .01)
e = est(dt=[2884.2, 2477.2], dc=[962.3, 878.2], dl=[1921.9, 2477.2])
chk("Ferrari 2023: Stock Analysis confirma el total; la de largo plazo es lo que queda", CF.deuda_por_partes(e, sa(**{"2024": 2477.0})) == ["2024"]
    and val(e, "balance", "Deuda total")[1] == 2477.2 and abs(val(e, "balance", "Deuda de largo plazo")[1] - 1599.0) < .01)
e = est(dt=[None, 17.0], dc=[None, 17.0], dl=[215.3, 11347.0])
chk("BlackBerry: sin total, la suma de las partes; Interactive Brokers no (los títulos prestados no son deuda)", CF.deuda_por_partes(e, sa(**{"2024": 11616.0})) == ["2025", "2024"]
    and val(e, "balance", "Deuda total") == [215.3, 17.0] and val(e, "balance", "Deuda de largo plazo") == [215.3, None])

# --- 3) intereses de 12 meses
sec = lambda v, a: (lambda fin: {"Gasto por intereses": (v, {2025: a})})      # noqa: E731
e = est(i=[439.5, 202.6])
chk("Marvell: 439,5 → 216,4 (SEC)", CF._intereses_raros(e, None, sec(216.4, 202.6), "MRVL") and val(e, "resultados", "Gasto por intereses") == [216.4, 202.6])
e = est(i=[801.0, 259.0])
chk("NVIDIA: la SEC confirma el salto, no se toca", CF._intereses_raros(e, None, sec(801.0, 259.0), "NVDA") == [] and val(e, "resultados", "Gasto por intereses")[0] == 801.0)
e = est(i=[439.5, 202.6])
chk("si el año no coincide con la SEC, no se toca", CF._intereses_raros(e, None, sec(216.4, 150.0), "MRVL") == [])
e = est(i=[527740.0, 60293.0], moneda="JPY")
chk("Toyota: el renglón del semestre no son intereses, queda vacío", CF._intereses_raros(e, None, None, "TM") and val(e, "resultados", "Gasto por intereses")[0] is None)
chk("y Stock Analysis tampoco lo completa", "TM" in CF.SIN_INTERESES_SA)

# --- 4) alquileres financieros: solo en la moneda en que la empresa presenta hoy
nb = {"caja": {"2023": [1e9, "RUB"], "2025": [3.7e9, "USD"]}, "alquileres_financieros": {"2023": [31697e6, "RUB"]}, "alquileres_financieros_ultimo": ["2023-12-31", 31697e6, "RUB"]}
chk("Nebius: los rublos no se suman como dólares", EV.alquiler_financiero(nb, fecha="2026-09-30") == 0 and EV.alquiler_financiero(nb, 2023) == 0)
am = {"caja": {"2025": [1e9, "USD"]}, "alquileres_financieros": {"2025": [9e9, "USD"]}, "alquileres_financieros_ultimo": ["2026-09-30", 14e9, "USD"]}
chk("Amazon: los suyos sí", EV.alquiler_financiero(am, fecha="2026-09-30") == 14e9 and EV.alquiler_financiero(am, 2025) == 9e9)
chk("un dato de hace años no sirve para hoy", EV.alquiler_financiero({**am, "alquileres_financieros_ultimo": ["2019-12-31", 14e9, "USD"]}, fecha="2026-09-30") == 0)
v = EV.leer_sec()
chk("Toyota, Honda, Sony, Agnico y Gold Fields: IFRS", {t: v[t]["norma"] for t in ("TM", "HMC", "SONY", "AEM", "GFI")} == dict.fromkeys(("TM", "HMC", "SONY", "AEM", "GFI"), "IFRS"))
hecho = lambda f, form: {"units": {"JPY": [{"filed": f, "form": form, "val": 1, "end": f}]}}      # noqa: E731
fa = {"facts": {"us-gaap": {f"C{i}": hecho("2014-06-20", "20-F") for i in range(9)}, "ifrs-full": {"A": hecho("2026-06-18", "20-F"), "B": hecho("2026-06-18", "20-F")}}}
chk("manda la norma del último informe anual, no la cantidad de renglones", ME.norma(fa) == "IFRS")

# --- 5) años viejos con otra definición
reg = lambda y, r="Gasto por intereses", g="resultados": {"anios": {str(a): {g: {r: x}} for a, x in y.items()}}      # noqa: E731
fo = {str(a): {"moneda": "USD", "resultados": {"Gasto por intereses": x}} for a, x in {2020: 5051, 2021: 4593, 2022: 4593, 2023: 7613, 2024: 1115, 2025: 1254}.items()}
chk("Ford: los intereses viejos suman su financiera", SEC.otra_definicion(fo, reg({2022: 1282, 2023: 1318, 2024: 1136, 2025: 1333}), "F") == ["Gasto por intereses"])
chk("si no salta en la unión, los años viejos quedan", SEC.otra_definicion({**fo, "2021": {"moneda": "USD", "resultados": {"Gasto por intereses": 1200}}},
                                                                           reg({2022: 1282, 2024: 1136}), "F") == [])
chk("Toyota: CAPEX viejo sin los autos que alquila", "Flujo de efectivo libre" in SEC.otra_definicion({}, {"anios": {}}, "TM"))
with open("data/historico/estados.json", encoding="utf-8") as f:
    arch = json.load(f)
chk("NIO: las ventas viejas se siguen viendo", "Ingresos" not in (arch["NIO"].get("otra_definicion") or []))

# --- 6) la mediana no se pierde si Yahoo no manda los precios viejos
ant = {"GOOGL": {"ticker": "GOOGL", "historia_anual": {"ev_ebitda": {"2025": 24.7, "2024": 17.4, "2023": 17.1}}, "ev_ebitda_mediana": 17.4, "fuentes": {"ev_ebitda": "Yahoo", "per": "Stock Analysis"},
                 "per_mediana": 23.8}}
r = [{"ticker": "GOOGL", "precio_actual": 290.0, "historia_anual": {"ev_ebitda": {}}, "ev_ebitda_mediana": None, "per_mediana": None}]
av = CS.conservar_medianas(r, ant, "2026-12-24")
chk("Alphabet: queda la mediana anterior, con aviso", r[0]["ev_ebitda_mediana"] == 17.4 and r[0]["anios_historia"]["ev_ebitda"] == 3 and len(av) == 1 and av[0]["tipo"] == "mediana")
chk("la de Stock Analysis tiene su propio respaldo", r[0]["per_mediana"] is None)
r2 = [{"ticker": "GOOGL", "precio_actual": 290.0, "historia_anual": {"ev_ebitda": {}}, "ev_ebitda_mediana": None}]
chk("después de 45 días ya no se conserva", CS.conservar_medianas(r2, {"GOOGL": {**ant["GOOGL"], "mediana_conservada": {"ev_ebitda": "2026-10-01"}}}, "2026-12-24") == [] and r2[0]["ev_ebitda_mediana"] is None)
lim = {"GOOGL": {**ant["GOOGL"], "ev_ebitda_mediana": 15.0, "limpieza": {"ev_ebitda": {"hoy": 18.0, "mediana": 17.4, "historia": {"2025": 24.7, "2024": 17.4, "2023": 17.1}}}}}
r3 = [{"ticker": "GOOGL", "precio_actual": 290.0, "historia_anual": {}, "ev_ebitda_mediana": None}]
CS.conservar_medianas(r3, lim, "2026-12-24")
chk("vuelve la de antes de la limpieza (la limpieza se hace después)", r3[0]["ev_ebitda_mediana"] == 17.4)

# --- 7) frases del score de dividendos
var = lambda k, p, m, x, **o: {"clave": k, "pts": p, "max": m, "valor": x, **o}      # noqa: E731
v4 = lambda s, vs, **o: {"score": s, "tipo": "general", "variables": vs, "historial": {"racha": 5}, "pasos": [], **o}      # noqa: E731
chk("298 veces no es «no tiene deuda»", SD.leyenda("NVDA", v4(79, [var("cobertura", 25, 25, 298.5)]))["protege"] == "Su ganancia operativa cubre 298 veces los intereses de su deuda.")
chk("sin deuda ni intereses, sí", SD.leyenda("GRMN", v4(79, [var("cobertura", 25, 25, 99.0)]))["protege"] == "No tiene deuda financiera.")
chk("Paccar: se dice de quién es la deuda", SD.leyenda("PCAR", v4(79, [var("cobertura", 25, 25, 99.0)], notas=["cobertura del negocio sin su financiera (2026)"]))["protege"]
    == "Su negocio de camiones no tiene deuda: la que figura es la de su financiera.")
chk("las otras con financiera y sin deuda en el negocio: no se dice nada", SD.leyenda("XXX", v4(79, [var("cobertura", 25, 25, 99.0)], notas=["cobertura del negocio sin su financiera (2026)"]))["protege"] is None)
chk("Toyota: el flujo de la frase es sin su financiera, y la ficha no lo repite como si fuera el de la empresa entera",
    SD.leyenda("TM", v4(80, [var("fcf_payout", 20, 20, 36.9)], notas=["flujo libre del negocio sin su financiera (x)"]))["protege"]
    == "El dividendo usa solo el 37 % del efectivo libre que genera, sin contar su financiera."
    and "fcf" not in SD.cifras(v4(80, [var("fcf_payout", 20, 20, 36.9)], notas=["flujo libre del negocio sin su financiera (x)"])))
chk("pérdidas acumuladas: sin porcentajes negativos", SD.leyenda("VRSN", v4(79, [var("re_ta", 0, 10, -224.2)]))["riesgo"] == "Arrastra pérdidas acumuladas en su balance.")
chk("«1 vez», no «1 veces»", SD.leyenda("IP", v4(0, [var("cobertura", 0, 25, 1.0)]))["riesgo"] == "Su ganancia operativa cubre solo 1 vez los intereses de su deuda.")
chk("dividendo más grande que el efectivo libre, con el número", "(1.305 %)" in SD.leyenda("IP", v4(0, [var("fcf_payout", 0, 20, 1305.3)]))["riesgo"])
with open("data/score_dividendo.json", encoding="utf-8") as f:
    pub = json.load(f)["datos"]
with open("data/paquetes_yahoo.json", encoding="utf-8") as f:
    paq = json.load(f)["datos"]
mal = []
for t, d in pub.items():
    if "o tiene deuda financiera" in str(d.get("protege")):
        b = {f[0]: f[1] for f in paq[t]["estados"]["balance"]["filas"]}
        deuda, alq = next((v for v in b.get("Deuda total") or [] if v is not None), 0), next((v for v in b.get("Deuda por arrendamientos") or [] if v is not None), 0)
        if deuda - alq > 0.02 * max(1, deuda):
            mal.append(t)
chk(f"a ninguna con deuda se le dice que no tiene {mal}", not mal)

# --- 8) gráficos: números que entran arriba de su barra
from ui import estados_visual as V  # noqa: E402
chk("billones desde los diez billones", V._escala([43205e9])[1] == "billones" and V._escala([9999e9])[1] == "miles de millones" and V._fmt(43205e9, "$", 1e12) == "43,2")
chk("por acción y veces sin decimales desde 100", V._fmt(-1177.93, "ps") == "-1.178" and V._fmt(298.5, "x") in ("298x", "299x") and V._fmt(12.34, "ps") == "12,34")

# --- 9) los datos guardados
hm = {f[0]: f[1] for f in paq["HMC"]["estados"]["balance"]["filas"]}
chk("Honda guardada con su deuda completa", hm["Deuda total"][:2] == [14235183e6, 13806807e6])
with open("data/cache_datos.json", encoding="utf-8") as f:
    cache = {r["ticker"]: r for r in json.load(f)["data"]}
chk("Honda y Nebius valuadas con la deuda corregida", 14 < cache["HMC"]["ev_ebitda_actual"] < 21 and 40 < cache["NBIS"]["ev_ebitda_actual"] < 65)
print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
