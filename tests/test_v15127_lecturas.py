"""v1.5.127 (Guille 16/12/2026): lecturas corregidas.
- Depreciación de Yahoo celda por celda (caso GOOGL: «Depreciation And Amortization» llegó con un solo año y la otra fila completa).
- Deuda de la SEC año por año (las empresas cambian de rótulo: Broadcom), controlada contra la deuda financiera de Yahoo (regla 5A).
- Sin deuda = cero (11 empresas con deuda financiera cero en Yahoo; ISRG sin renglón en Yahoo y sin deuda financiera en la SEC).
- Depreciación de la SEC solo si coincide con Yahoo en todos los años en común (regla 4A)."""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from data import yahoo_extra as YE, fetcher as FE, medicion_ev as ME

ok = mal = 0


def chk(c, m):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", m)


nan = float("nan")
cols = [pd.Timestamp(f"{a}-12-31") for a in (2025, 2024, 2023, 2022)]
cf = pd.DataFrame([[nan, nan, nan, 13475e6], [21136e6, 15311e6, 11946e6, 13475e6]],
                  index=["Depreciation And Amortization", "Depreciation Amortization Depletion"], columns=cols)
filas = dict(YE.ESTADOS["flujo"][1] and [(r, (c, t)) for r, c, t in YE.ESTADOS["flujo"][1]])
t = YE._tabla_estado(cf, [("Depreciación y amortización",) + filas["Depreciación y amortización"]])
vals = dict(t["filas"][0][1:2] and zip(t["anios"], t["filas"][0][1]))
chk(vals == {2025: 21136e6, 2024: 15311e6, 2023: 11946e6, 2022: 13475e6}, f"GOOGL: depreciación año por año {vals}")
chk(FE._valor_primero(cf, FE.DA_FILAS, cols[0]) == 21136e6, "fetcher: depreciación de la segunda fila cuando la primera está vacía")
inc = pd.DataFrame([[100e9, 90e9, 80e9, 70e9]], index=["Operating Income"], columns=cols)
chk(FE._ebitda_app(inc, cf, cols[1]) == 90e9 + 15311e6, "EBITDA de la app con la depreciación de la segunda fila")


def _f(val, ini, fin, filed):
    d = {"val": val, "end": fin, "form": "10-K", "filed": filed}
    if ini:
        d["start"] = ini
    return d


M = 1e6        # cifras en millones, como las de verdad (el corte de «sin deuda» es 1 millón)


def flujo(v, k=M):
    return [_f(x * k, f"{a}-01-01", f"{a}-12-31", f"{a + 1}-02-01") for a, x in v.items()]


def inst(v):
    return [_f(x * M, None, f"{a}-12-31", f"{a + 1}-02-01") for a, x in v.items()]


anios = range(2016, 2026)
hoy = dt.date(2026, 12, 15)
base = {"OperatingIncomeLoss": {"units": {"USD": flujo({a: 5000 for a in anios})}},
        "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": inst({a: 500 for a in anios})}},
        "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": flujo({a: 50 for a in anios}, k=1)}},
        "Depreciation": {"units": {"USD": flujo({a: 300 for a in anios})}},
        "AmortizationOfIntangibleAssets": {"units": {"USD": flujo({a: 700 for a in anios})}}}


def reg(deuda=4000, alq=100, sin_renglon=False, da=1000):
    out = {"anios": {}}
    for a in (2022, 2023, 2024, 2025):
        b = {"Caja e inversiones de corto plazo": 500 * M}
        if not sin_renglon:
            b["Deuda total"] = (deuda + alq) * M
            b["Deuda por arrendamientos"] = alq * M
        out["anios"][str(a)] = {"moneda": "USD", "resultados": {"Resultado operativo": 5000 * M, "Acciones promedio (diluidas)": 50},
                                "balance": b, "flujo": {"Depreciación y amortización": da * M}}
    return out


# Broadcom: LongTermDebt hasta 2021, después largo + corto
f1 = {"facts": {"us-gaap": dict(base, LongTermDebt={"units": {"USD": inst({a: 4000 for a in range(2016, 2022)})}},
                                LongTermDebtNoncurrent={"units": {"USD": inst({a: 3500 for a in range(2022, 2026)})}},
                                LongTermDebtCurrent={"units": {"USD": inst({a: 500 for a in range(2022, 2026)})}})}}
m = ME.medir(f1, reg(), hoy=hoy)
chk(m["deuda_anual"]["coincide_todos"] and m["deuda_anual"]["anios_sec"] == list(range(2016, 2026)), f"deuda año por año: {m['deuda_anual']}")
chk(m["depreciacion"]["concepto"] == "us-gaap:Depreciation + AmortizationOfIntangibleAssets" and m["depreciacion"]["coinciden"] == 4,
    f"depreciación + amortización de intangibles: {m['depreciacion']}")
chk(m["mediana"]["completos"] == list(range(2016, 2026)), f"10 años con SEC que coincide: {m['mediana']}")
# 5A: deuda que no coincide (financiera propia) → los años viejos no entran
m = ME.medir(f1, reg(deuda=9000), hoy=hoy)
chk(not m["deuda_anual"]["coincide_todos"] and m["mediana"]["completos"] == [2022, 2023, 2024, 2025], f"5A: sin coincidencia solo Yahoo: {m['mediana']}")
# 4A: depreciación que no coincide (Netflix) → los años viejos no entran
m = ME.medir(f1, reg(da=16000), hoy=hoy)
chk(not m["mediana"]["sec_depreciacion"] and m["mediana"]["completos"] == [2022, 2023, 2024, 2025], f"4A: sin coincidencia solo Yahoo: {m['mediana']}")
# sin deuda: deuda total = alquileres (Vertex) y la SEC sin renglón de deuda → cero
f2 = {"facts": {"us-gaap": dict(base)}}
m = ME.medir(f2, reg(deuda=0, alq=2030), hoy=hoy)
chk(m["deuda_anual"]["sin_deuda"] and m["mediana"]["completos"] == list(range(2016, 2026)), f"sin deuda = cero: {m['deuda_anual']} {m['mediana']}")
# ISRG: Yahoo sin renglón de deuda y la SEC sin deuda financiera → cero
m = ME.medir(f2, reg(sin_renglon=True), hoy=hoy)
chk(m["deuda_anual"]["sin_deuda"] and "sin renglón" in m["deuda_anual"]["sin_deuda_motivo"], f"ISRG: {m['deuda_anual']}")
# Yahoo sin renglón pero la SEC con deuda → NO es cero
m = ME.medir(f1, reg(sin_renglon=True), hoy=hoy)
chk(not m["deuda_anual"]["sin_deuda"], "con deuda en la SEC no se cuenta como cero")
chk(any("año por año" in x for x in ME.texto({"AAA": m})), "texto de la prueba con la deuda año por año")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
