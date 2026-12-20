"""v1.5.125 (Guille 13/12/2026): control de las ventas de cada año: Yahoo cambia más de 5 % → Stock Analysis; si coincide con Yahoo se apaga;
si no, parche de Stock Analysis + mail, y la SEC confirma o desestima (sin SEC → Yahoo)."""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_ventas as CV  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


def est(v25, v24=37.9e9):
    return {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [("Ingresos", [99e9, v25, v24], "m")]}}


ARCH = {"anios": {"2025": {"moneda": "USD", "resultados": {"Ingresos": 40.648e9}}, "2024": {"moneda": "USD", "resultados": {"Ingresos": 37.9e9}}}}
ing = lambda e, a: dict(zip(e["resultados"]["anios"], e["resultados"]["filas"][0][1]))[a]  # noqa: E731

# Philip Morris: Yahoo pasa a 93.859 millones, Stock Analysis da lo guardado → parche + alerta
reg = {}
e = est(93.859e9)
al = CV.revisar("PM", e, ARCH, {"anios": {2025: 40.648e9, 2024: 37.9e9}}, "USD", reg, hoy="13/12/2026")
chk(ing(e, 2025) == 93.859e9 and "a confirmar con la SEC" in e["fuentes"]["Ingresos"][2025], "PM: mismo nombre → queda Yahoo hasta la SEC (regla 14/12)")
chk(len(al) == 1 and "SEC" in al[0]["detalle"] and "+131 %" in al[0]["detalle"], f"PM: una alerta con los números ({al})")
chk(reg["PM|2025|Ingresos"]["estado"] == CV.PENDIENTE and reg["PM|2025|Ingresos"]["yahoo"] == 93.859e9, "PM: caso pendiente de la SEC")
chk(ing(e, 2024) == 37.9e9, "2024 sin cambios")
# segunda bajada igual: sin alerta repetida
e2 = est(93.859e9)
chk(CV.revisar("PM", e2, ARCH, {"anios": {2025: 40.648e9}}, "USD", reg, hoy="14/12/2026") == [] and ing(e2, 2025) == 93.859e9, "sin alerta repetida")

# crecimiento real: Stock Analysis confirma a Yahoo → se apaga, sin alerta
reg2 = {}
e = est(44.0e9)
chk(CV.revisar("XX", e, ARCH, {"anios": {2025: 44.1e9}}, "USD", reg2) == [] and ing(e, 2025) == 44.0e9 and not reg2, "Yahoo confirmado: sin alerta")
# cambio chico (menos de 5 %): ni se mira
e = est(41.5e9)
chk(CV.revisar("XX", e, ARCH, {}, "USD", reg2) == [] and ing(e, 2025) == 41.5e9, "menos de 5 %: queda Yahoo")
# Stock Analysis sin el año: último dato bueno + alerta
e = est(93.859e9)
al = CV.revisar("XX", e, ARCH, {"anios": {}}, "USD", reg2)
chk(ing(e, 2025) == 93.859e9 and al and "queda Yahoo" in al[0]["detalle"], "sin Stock Analysis: queda Yahoo hasta la SEC (regla 14/12)")

# la SEC
for sec, estado, final in ((40.65e9, "Stock Analysis (confirmado por la SEC)", 40.648e9), (93.8e9, "Yahoo (confirmado por la SEC)", 93.859e9),
                           (60e9, CV.RED, 93.859e9)):          # regla del 14/12: la SEC no coincide con ninguno → queda Yahoo
    r = copy.deepcopy(reg)
    al = CV.resolver_con_sec("PM", {"2025": {"moneda": "USD", "resultados": {"Ingresos": sec}}}, r, hoy="15/12/2026")
    c = r["PM|2025|Ingresos"]
    chk(c["estado"] == estado and c["valor_final"] == final and al, f"SEC {sec}: {c['estado']}")
r = copy.deepcopy(reg)
CV.resolver_con_sec("PM", None, r, presenta=False)
chk(r["PM|2025|Ingresos"]["valor_final"] == 93.859e9 and "no presenta" in r["PM|2025|Ingresos"]["estado"], "sin SEC: Yahoo")
r = copy.deepcopy(reg)
chk(CV.resolver_con_sec("PM", {"2024": {"moneda": "USD", "resultados": {"Ingresos": 1}}}, r) == [] and r["PM|2025|Ingresos"]["estado"] == CV.PENDIENTE,
    "la SEC sin ese año: sigue pendiente")
# resuelto → la próxima bajada lo aplica, y el archivo y los paquetes también
r = copy.deepcopy(reg)
CV.resolver_con_sec("PM", {"2025": {"moneda": "USD", "resultados": {"Ingresos": 40.65e9}}}, r, hoy="15/12/2026")
e = est(93.859e9)
chk(CV.revisar("PM", e, ARCH, {}, "USD", r) == [] and ing(e, 2025) == 40.648e9, "resuelto: se aplica sin alerta")
arch = copy.deepcopy({"PM": ARCH})
arch["PM"]["anios"]["2025"]["resultados"]["Ingresos"] = 93.859e9
chk(CV.aplicar_al_archivo(arch, r) == 1 and arch["PM"]["anios"]["2025"]["resultados"]["Ingresos"] == 40.648e9, "archivo histórico corregido")
paq = {"PM": {"estados": est(93.859e9)}}
chk(CV.aplicar_resueltos(paq, r) == 1 and ing(paq["PM"]["estados"], 2025) == 40.648e9, "paquetes corregidos")

print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
