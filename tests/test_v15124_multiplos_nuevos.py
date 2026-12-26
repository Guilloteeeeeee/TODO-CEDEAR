"""v1.5.124 (Guille, 13/12/2026): múltiplos nuevos, grupos de valuación por dentro y dividendo solo si es seguro.
Uso: python tests/test_v15124_multiplos_nuevos.py  ->  "OK n MAL 0"."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
import config.sectors as S
from scoring import engine as E

ok = mal = 0


def chk(c, msg):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", msg)


# pesos
for g, cfg in S.SECTOR_CONFIG.items():
    chk(abs(sum(cfg["metrics"].values()) - 1) < 1e-9, f"los pesos de {g} suman 1")
chk("Bancos y seguros" not in S.SECTOR_CONFIG and "Software y nube" not in S.SECTOR_CONFIG, "Bancos y seguros y Software y nube quedan solo para mostrar")
chk(S.SECTOR_CONFIG["Minoristas"]["metrics"] == {"ev_ebitda": 0.60, "per": 0.40}, "Minoristas: EV/EBITDA 60 + P/E 40")
chk(S.SECTOR_CONFIG["Bancos"]["metrics"] == {"per": 0.45, "p_b": 0.35, "dividend_yield": 0.20}, "Bancos: P/E 45 + P/B 35 + dividendo 20")
grupos_pantalla = set(S.TICKER_UNIVERSE)
chk(all(S.grupo_valuacion("X", g, 20, "Banks - Regional") in S.SECTOR_CONFIG for g in grupos_pantalla), "todo grupo de pantalla tiene grupo de valuación")

# grupo de valuación
chk(S.grupo_valuacion("JPM", "Bancos y seguros", 12, "Banks - Diversified") == "Bancos", "banco → Bancos")
chk(S.grupo_valuacion("TRV", "Bancos y seguros", 10, "Insurance - Property & Casualty") == "Seguros, brokers y gestoras", "aseguradora → Seguros")
chk(S.grupo_valuacion("HD", "Consumo Discrecional", 24, "Home Improvement Retail") == "Minoristas", "Retail → Minoristas")
chk(S.grupo_valuacion("NKE", "Consumo Discrecional", 30, "Footwear & Accessories") == "Consumo Discrecional", "no minorista → Consumo Discrecional")
chk(S.grupo_valuacion("MSFT", "Software y nube", 39.9) == "Software maduro", "P/E < 40 → maduro")
chk(S.grupo_valuacion("XX", "Software y nube", 40) == "Software de alto crecimiento", "P/E 40 → alto crecimiento")
chk(S.grupo_valuacion("XX", "Software y nube", -5) == "Software de alto crecimiento", "pérdida → alto crecimiento")
chk(S.grupo_valuacion("XX", "Software y nube", None) == "Software de alto crecimiento", "sin P/E → alto crecimiento")
chk(S.grupo_valuacion("STNE", "Software y nube", 3) == "Pagos y datos", "STNE → Pagos y datos")
chk(S.grupo_valuacion("KO", "Consumo Básico", 27) == "Consumo Básico", "los demás grupos no cambian")

# dividendo solo si es seguro (metricas_de)
fila = {"dividend_yield_actual": 0.03, "dividend_yield_mediana": 0.03}
chk("dividend_yield" in S.metricas_de(fila, "Bancos"), "sin marca: el dividendo cuenta")
m = S.metricas_de({**fila, "sin_dividendo_seguridad": True}, "Bancos")
chk("dividend_yield" not in m and abs(sum(m.values()) - 1) < 1e-6, "con la marca: sale el dividendo y el resto suma 1")
import numpy as np
chk("dividend_yield" not in S.metricas_de({**fila, "sin_dividendo_seguridad": np.bool_(True)}, "Bancos"), "la marca también vale como numpy.bool_")
chk("dividend_yield" in S.metricas_de({**fila, "sin_dividendo_seguridad": float("nan")}, "Bancos"), "NaN no es marca")

# cache puntuado con la regla nueva
cache = json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]
c = {r["ticker"]: r for r in cache}
n = E.score_dataframe(pd.DataFrame(cache)).set_index("ticker")
chk(all(c[t]["categoria"] == n.loc[t, "categoria"] for t in n.index), "el cache ya está puntuado con los múltiplos nuevos")
chk(c["JPM"]["sector"] == "Bancos y seguros" and c["JPM"]["grupo_valuacion"] == "Bancos", "JPM: en pantalla Bancos y seguros, por dentro Bancos")
chk(all(c[t]["sector"] == "Pagos y datos" and c[t]["grupo_valuacion"] == "Pagos y datos" for t in ("STNE", "PAGS", "XYZ")),
    "v1.5.125: STNE, PAGS y XYZ en Pagos y datos, en pantalla y por dentro")
# v1.5.125: software maduro = P/E < 40 y resultado neto positivo en 3 de los últimos 5 años
chk(S.grupo_valuacion("TWLO", "Software y nube", 20, None, 1) == "Software de alto crecimiento", "P/E 20 pero ganancia en 1 de 5 años → alto crecimiento")
chk(S.grupo_valuacion("XX", "Software y nube", 20, None, 3) == "Software maduro", "3 de 5 años con ganancia alcanza")
chk(S.grupo_valuacion("XX", "Software y nube", 50, None, 5) == "Software de alto crecimiento", "5 de 5 años pero P/E 50 → alto crecimiento")
chk(S.grupo_valuacion("XX", "Software y nube", 20, None, None) == "Software maduro", "sin historia guardada: solo el P/E")
anios = E._anios_con_ganancia({"A": {"anios": {str(y): {"resultados": {"Resultado neto": v}} for y, v in
                                              zip(range(2019, 2026), (5, 5, -1, -1, 2, -3, 4))}},
                               "B": {"anios": {"2024": {"resultados": {"Resultado operativo": 1}}, "2025": {"resultados": {"Resultado neto": 1}}}}})
chk(anios == {"A": 2, "B": 1}, "se cuentan los últimos 5 años con resultados; un año sin resultado neto no suma")
madu = sorted(t for t, r in c.items() if r.get("grupo_valuacion") == "Software maduro")
chk(madu == ["ADBE", "CRM", "MSFT", "ORCL", "SAP", "VRSN", "ZM"], f"software maduro con el cache del 13/12: {madu}")
chk(all(c[t]["grupo_valuacion"] == "Software de alto crecimiento" for t in ("TWLO", "PATH", "MSTR")), "TWLO, PATH y MSTR pasan a alto crecimiento")
seg = json.load(open("data/score_dividendo.json", encoding="utf-8"))["datos"]
inseguras = {t for t, r in seg.items() if r.get("categoria") not in S.DIVIDENDO_SOLO_SI_SEGURO and t in c}
chk({t for t, r in c.items() if r.get("sin_dividendo_seguridad")} == inseguras, "la marca está justo en las que pagan y no son Seguro / Muy seguro")
chk(all(not ({"dividend_yield", "rend_total"} & set(c[t].get("detalle") or {})) for t in inseguras), "ninguna de esas usa el dividendo")
chk(c["T"]["sin_dividendo_seguridad"] and c["T"].get("dividend_yield_actual"), "AT&T: sin el dividendo en el cálculo, pero el dato sigue (la tabla lo muestra)")
chk(any(m in (c["KO"].get("detalle") or {}) for m in ("dividend_yield", "rend_total")), "Coca-Cola (segura): el dividendo cuenta")
chk(not any(r.get("sin_dividendo_seguridad") for t, r in c.items() if t not in seg), "las que no pagan dividendo no llevan la marca")

# precio de hoy: se puntúa con el grupo de valuación
r = dict(c["JPM"])
r["precio_cache"], r["precio_actual"] = r["precio_actual"], r["precio_actual"] * 1.05
res = E.rescorar_fila(r)
chk(res is not None and set(res["detalle"]) == set(c["JPM"]["detalle"]), "JPM con el precio de hoy usa los métodos de Bancos")
r = dict(c["T"])
r["precio_cache"], r["precio_actual"] = r["precio_actual"], r["precio_actual"] * 0.97
res = E.rescorar_fila(r)
chk(res is not None and "rend_total" not in res["detalle"] and "dividend_yield" not in res["detalle"], "AT&T con el precio de hoy sigue sin el dividendo")

# 24/12/2026: la tabla de pesos del README es la vigente (tenía la de octubre)
import re as _re  # noqa: E402
from config import sectors as _S  # noqa: E402
_N = {"EV/EBITDA": "ev_ebitda", "P/E": "per", "P/FCF": "p_fcf", "P/Book": "p_b", "PEG": "peg", "P/FFO": "p_ffo", "P/AFFO": "p_affo", "Dividendo": "dividend_yield"}
_leido = {}
for _l in open("README.md", encoding="utf-8").read().split("### Fuentes de datos")[0].splitlines():
    _g = _l.split("|")[1].strip() if _l.startswith("| ") else ""
    if _g in _S.SECTOR_CONFIG:
        _leido[_g] = {_N[a]: int(b) / 100 for a, b in _re.findall(r"([A-Za-z/]+) \((\d+)%\)", _l)}
chk(_leido == {k: dict(d["metrics"]) for k, d in _S.SECTOR_CONFIG.items()}, "README.md: la tabla de pesos no es la de config/sectors.py")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
