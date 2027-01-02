"""29/12/2026: cuántos títulos hay en un ADR se toma de la tabla y no por aproximación (Itaú, Vivo, Sabesp, Harmony, Bradesco, Santander Brasil, Femsa), y los pagos
de la bolsa de origen no se descartan por un pago chico cuando a Yahoo le faltan los del ADR (Vivo, Suzano, Embraer).
Correr: python tests/test_dividendo_siete.py"""
import json
import os
import sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.getcwd())
from data import moneda_dividendo as MD  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", t)


# 1. Títulos por ADR: 1 si el pago ya es del ADR; si no, la tabla con documento
chk(MD.titulos_por_adr("VIV", "convertido") == 1, "pagos del ADR convertidos: ya son por ADR")
chk(MD.titulos_por_adr("HMY", "dolares") == 1, "pagos del ADR en dólares: ya son por ADR")
chk(MD.titulos_por_adr("VIV", "local") == 2, "Vivo: 1 ADR = 2 acciones (la tabla)")
chk(MD.titulos_por_adr("FMX", "local", True) == 10, "Femsa: 1 ADR = 10 unidades BD (la tabla)")
chk(MD.titulos_por_adr("ITUB", "local", True) == 1, "Itaú: 1 ADR = 1 acción, no 0,2")
chk(MD.titulos_por_adr("BSBR", "local") == 1, "Santander Brasil: el título que paga es la unit y 1 ADR = 1 unit")

# 2. El puntaje que lee la app
sc = json.load(open("data/score_dividendo.json", encoding="utf-8"))
sc = sc.get("datos", sc)
esperado = {"ITUB": (54, "Límite"), "VIV": (70, "Seguro"), "FMX": (44, "Límite"), "BBD": (47, "Límite"), "BSBR": (42, "Límite"), "SBS": (52, "Límite"), "HMY": (55, "Límite"),
            "SUZ": (19, "Muy inseguro"), "EMBJ": (59, "Límite")}
for t, (p, c) in esperado.items():
    x = sc.get(t) or {}
    chk(x.get("score") is not None and abs(x["score"] - p) <= 1 and str(x.get("categoria", "")).lower().endswith(c.lower()), f"{t}: {p} {c} ({x.get('score')} {x.get('categoria')})")

# 3. Itaú: el dividendo del año es el promedio de 2025 y 2026 (opción B de Guille, 29/12/2026)
R = json.load(open("data/registro_dividendos.json", encoding="utf-8"))
chk("2.6891" in json.dumps(R["series"]["ITUB"]), "Itaú: (4,4493 + 0,9290) ÷ 2 = 2,6891")
chk(abs((4.4493 + 0.9290) / 2 - 2.6891) < 0.0002, "la cuenta de Itaú")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
