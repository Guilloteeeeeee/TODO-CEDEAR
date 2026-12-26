"""24/12/2026: dividendos de los ETFs. Error corregido: el «dividendo anual» y el rendimiento eran los de Yahoo (viejos), y la frecuencia salía de contar los pagos
de los 365 días anteriores a hoy: según el día entraban dos diciembres o ninguno."""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import etfs_yahoo as EY  # noqa: E402

ok = mal = 0


def chk(c, txt):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", txt)


HOY = dt.date(2026, 12, 24)
vwo = [("2025-03-21", .047), ("2025-06-20", .139), ("2025-09-19", .28), ("2025-12-19", 1.033), ("2026-06-18", .071), ("2026-09-18", .114)]
r = EY.analizar_dividendos(vwo, HOY)
chk(r["frecuencia"] == "Trimestral" and abs(r["total_12m"] - 1.218) < 1e-6, f"VWO paga cada tres meses: {r}")
dba = [("2022-12-19", .096), ("2023-12-18", .96), ("2024-12-23", 1.084), ("2025-12-22", .912)]
r = EY.analizar_dividendos(dba, HOY)
chk(r["frecuencia"] == "Anual" and r["total_12m"] == .912 and r["pagos_12m"] == 1, f"DBA paga cada diciembre: {r}")
ewy = [("2023-12-20", 1.651), ("2024-12-17", 1.298), ("2025-12-16", 2.037), ("2026-12-15", 16.082)]
r = EY.analizar_dividendos(ewy, HOY)
chk(r["total_12m"] == 16.082 and r.get("pago_unico"), f"EWY: reparto de una sola vez: {r}")
bito = [(f"2026-{m:02d}-01", .03) for m in range(1, 13)] + [("2026-12-23", .031)]
r = EY.analizar_dividendos(bito, HOY)
chk(r["frecuencia"] == "Mensual" and r["pagos_12m"] == 12 and not r.get("pago_unico"), f"BITO: 12 pagos aunque el de enero se adelante: {r}")
r = EY.analizar_dividendos([("2021-12-13", 2.879), ("2023-06-07", .08), ("2024-12-17", .399)], HOY)
chk(r["pagos_12m"] == 0 and r["frecuencia"] is None, f"INDA dejó de pagar: {r}")
chk(EY.analizar_dividendos([], HOY) == {}, "sin pagos")
x = EY.analizar({"regularMarketPrice": 734.44, "yield": .0103, "trailingAnnualDividendRate": 5.662},
                [("2025-12-19", 1.99), ("2026-03-20", 1.8), ("2026-06-18", 1.8), ("2026-09-18", 1.99), ("2026-12-18", 2.337)], hoy=HOY)
chk(abs(x["dividendo_anual"] - 7.927) < 1e-6 and abs(x["rendimiento"] - 7.927 / 734.44 * 100) < 1e-6, f"SPY: lo pagado en 12 meses: {x.get('dividendo_anual')}")

# los datos publicados: el dividendo anual es la suma de los pagos y el rendimiento sale de ahí
d = json.load(open("data/etfs_yahoo.json", encoding="utf-8"))["datos"]
for t, e in d.items():
    q = e.get("dividendos") or {}
    if q.get("total_12m") and e.get("precio"):
        chk(abs((e.get("dividendo_anual") or 0) - q["total_12m"]) < 1e-6 and abs(e["rendimiento"] - q["total_12m"] / e["precio"] * 100) < 1e-6,
            f"{t}: dividendo anual {e.get('dividendo_anual')} contra {q['total_12m']} pagado")
print(f"OK {ok}  MAL {mal}")
sys.exit(1 if mal else 0)
