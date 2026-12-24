"""23/12/2026: capitalización verdadera de cada año y fusiones recientes (data/capitalizacion.py). Sin conexión."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import capitalizacion as CAP, limpieza as L
ok = mal = 0


def chk(n, c):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL", n)


# fusiones: el factor corre solo mientras el último balance sea anterior
chk("KMB antes del balance nuevo", abs(CAP.fusion("KMB", "2026-09-30") - 1.845) < 0.001)
chk("KMB con el balance de diciembre", CAP.fusion("KMB", "2026-12-31") == 1.0)
chk("sin fusión", CAP.fusion("KO", "2026-09-30") == 1.0)
c = CAP.fusion("SYY", "2026-09-26")
chk("Yahoo todavía no sumó las acciones de Sysco", not CAP.incluye("SYY", c, 484.8e6))
chk("Stock Analysis sí", CAP.incluye("SYY", c, 576.1e6))
reg = json.load(open(CAP.RUTA_FUSIONES, encoding="utf-8"))["fusiones"]
chk("cada fusión con documento de la SEC", all("sec.gov" in x["fuente"] and x["acciones_emitidas"] > 0 for x in reg.values()))
# múltiplos de hoy de Stock Analysis, ida y vuelta
f = {"ticker": "KMB", "fusion_registrada": 1.845, "precio_actual": 100.0, "p_fcf_actual": 32.12, "per_actual": 15.0, "fuentes": {"p_fcf": "Stock Analysis", "per": "Stock Analysis"}}
CAP.ajustar_hoy(f, {"cap": {"hoy": 61370e6}})
chk("P/FCF con las acciones de antes", abs(f["p_fcf_actual"] - 17.409) < 0.002 and f["per_actual"] == 15.0)
CAP.deshacer(f)
chk("se deshace", f["p_fcf_actual"] == 32.12 and f["ajuste_fusion"] is None)
# capitalización del año
d = {"CX": {"cap": {"2024-12-31": 8123e6, "hoy": 13414e6}}, "GE": {"cap": {"2023-12-31": 138911e6}}, "UL": {"cap": {"2024-12-31": 140e9}}, "TSM": {"cap": {"2024-12-31": 850e9}}}
chk("acciones al doble (Cemex 2024)", CAP.del_anio("CX", "2024-12-31", 16350e6, d) == (8123e6, True))
chk("diferencia chica: queda la de la app", CAP.del_anio("CX", "2024-12-31", 8500e6, d) == (8500e6, False))
chk("escisión grande: no se toca", CAP.del_anio("GE", "2023-12-31", 108e9, d) == (108e9, False))
chk("escisión chica: la verdadera", CAP.del_anio("UL", "2024-12-31", 131e9, d)[1])
chk("TSM: el ADR", CAP.del_anio("TSM", "2024-12-31", 1020e9, d) == (1020e9, False))
chk("cierre de otro año", CAP.del_anio("CX", "2023-12-31", 16350e6, d) == (16350e6, False))
chk("aviso de fusión sin registrar", CAP.aviso("X", [1.84, 1.83, 1.85]) and not CAP.aviso("X", [1.84]) and not CAP.aviso("X", [0.5, 0.49]))
# lectura
r = {"Period Ending": {"Current": "Dec '26 Dec 22, 2026", "FY 2025": "Dec '25 Dec 31, 2025"}, "Market Capitalization": {"Current": "62,104", "FY 2025": "33,485"}}
chk("lectura de la página", L.capitalizaciones(r) == {"hoy": 62104e6, "2025-12-31": 33485e6})
# cache
b = {x["ticker"]: x for x in json.load(open(os.path.join(os.path.dirname(CAP.AQUI), "data", "cache_datos.json"), encoding="utf-8"))["data"]}
chk("KMB: mediana del P/E sin las acciones de Kenvue", 20 < b["KMB"]["per_mediana"] < 24)
# P/E de hoy contra su propia cuenta (caso Embraer, 23/12/2026)
_f = {"ticker": "EMBJ", "per_actual": 9.63, "fuentes": {"per": "Stock Analysis"}, "moneda_estados": "BRL", "moneda_nota": "Estados en BRL convertidos a USD (fx spot 0.17686)."}
_x = {"inc": {"Net Income to Common": {"hoy": 2073.0}}, "cap": {"hoy": 14029e6}}
chk("Embraer: la cuenta, no el dato", abs(CAP.per_de_hoy(_f, _x)[0] - 38.26) < 0.1)
chk("si cierra, no se toca", CAP.per_de_hoy(dict(_f, per_actual=37.0), _x) == (None, None))
chk("Blackstone (varias clases) no se toca", CAP.per_de_hoy(dict(_f, ticker="BX"), _x) == (None, None))
chk("Embraer en el cache", 34 < b["EMBJ"]["per_actual"] < 42)
print("OK", ok, "MAL", mal)
sys.exit(1 if mal else 0)
