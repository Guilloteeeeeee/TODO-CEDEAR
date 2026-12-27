"""Pronósticos de los analistas para todas las empresas (Guille, 26/12/2026: «tenés que bajar los pronósticos de las 348, sí»)."""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)

import pandas as pd  # noqa: E402

import bajar_estimaciones as BE  # noqa: E402
import calibrar_dividendo as CD  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print(("OK  " if c else "MAL ") + t)


# --- la bajada pide todas; la moneda se reconoce solo en las que pagan
cache = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
todas, pagan = BE._empresas(), BE._empresas(solo_pagan=True)
chk(set(todas) == set(cache) and len(todas) == len(cache), f"se piden todas las empresas de la app ({len(todas)})")
chk(set(pagan) < set(todas) and all((cache[t].get("annual_dividend") or 0) > 0 for t in pagan), f"solo_pagan: {len(pagan)}")


# --- qué se guarda de cada una (con un Yahoo de mentira)
class Falso:
    earnings_estimate = pd.DataFrame({"avg": [0.2, 0.1, 1.21, 1.22], "low": [0, 0, 1.0, 0.9], "high": [1, 1, 1.3, 2.35], "yearAgoEps": [0.3, 0.7, 2.1, 1.21],
                                      "numberOfAnalysts": [27, 27, 39, 41], "currency": ["USD"] * 4}, index=["0q", "+1q", "0y", "+1y"])
    eps_trend = pd.DataFrame({"current": [0.2, 0.1, 1.21, 1.22], "90daysAgo": [0.4, 0.3, 1.68, 2.14]}, index=["0q", "+1q", "0y", "+1y"])
    revenue_estimate = pd.DataFrame({"avg": [1.0, 1.0, 42.0, 41.0], "yearAgoRevenue": [1.0, 1.0, 46.0, 42.0]}, index=["0q", "+1q", "0y", "+1y"])


class DosCuentas(Falso):
    """yfinance ≥ 1.9: distingue el pronóstico contable del ajustado y dice en qué fecha cierra el ejercicio"""
    earnings_estimate = Falso.earnings_estimate.assign(methodology="gaap")
    ajustada = Falso.earnings_estimate.assign(avg=[0.2, 0.1, 1.24, 1.25], yearAgoEps=[0.3, 0.7, 1.58, 1.24], numberOfAnalysts=[27, 27, 28, 29], methodology="normalized")

    class _analysis:
        _earnings_trend = {None: {"trend": [{"period": "0q", "endDate": "2027-02-28"}, {"period": "0y", "endDate": "2027-05-31"}]}}

    def get_earnings_estimate(self, methodology=None):
        return self.ajustada if methodology == "normalized" else self.earnings_estimate


class UnaSola(DosCuentas):
    ajustada = Falso.earnings_estimate.assign(methodology="normalized")      # Yahoo no tiene el ajustado y repite el contable (Toyota)


class SinTendencia(Falso):
    @property
    def eps_trend(self):
        raise RuntimeError("Yahoo no contestó")


from data import bolsas  # noqa: E402
real = bolsas.Ticker
try:
    bolsas.Ticker = lambda t: Falso()
    r = CD.estimacion_yahoo("X")
    chk((r["actual"], r["proximo"], r["analistas"]) == (1.21, 1.22, 41), "lo de siempre: este año, el próximo y cuántos analistas")
    chk((r["anterior"], r["bajo"], r["alto"], r["moneda"]) == (2.1, 0.9, 2.35, "USD"), "el último año cerrado, el más bajo y el más alto, y la moneda")
    chk(r["hace_90"] == {"actual": 1.68, "proximo": 2.14} and r["ventas"] == {"anterior": 46.0, "actual": 42.0, "proximo": 41.0}, "qué esperaban hace 90 días y las ventas")
    bolsas.Ticker = lambda t: SinTendencia()
    r = CD.estimacion_yahoo("X")
    chk(r["proximo"] == 1.22 and "hace_90" not in r, "si falta lo de más, el pronóstico no se pierde")
    chk("contable" not in r and "ajustado" not in r, "una versión vieja de yfinance no distingue las dos cuentas: no se inventan")
    bolsas.Ticker = lambda t: DosCuentas()
    r = CD.estimacion_yahoo("X")
    chk(r["contable"] == {"anterior": 2.1, "actual": 1.21, "proximo": 1.22, "analistas": 41} and r["ajustado"] == {"anterior": 1.58, "actual": 1.24, "proximo": 1.25, "analistas": 29}, "los dos pronósticos, cada uno en su cuenta")
    chk(r["cierre"] == "2027-05-31" and (r["actual"], r["proximo"]) == (1.21, 1.22), "a qué ejercicio corresponde, sin cambiar lo que usa el score de dividendos")
    bolsas.Ticker = lambda t: UnaSola()
    chk("ajustado" not in CD.estimacion_yahoo("X"), "si Yahoo repite el contable, es una sola cuenta")
finally:
    bolsas.Ticker = real

# --- el archivo histórico guarda todo y solo agrega
h = {"KO": {"2026-11-10": {"actual": 3.34, "proximo": 3.53, "analistas": 25}}}
BE.archivar({"KO": {"actual": 3.35, "proximo": 3.53, "analistas": 27, "fecha": "2026-12-27", "anterior": 3.0, "ventas": {"actual": 50.0}, "base": "x"}}, h)
chk(h["KO"]["2026-11-10"] == {"actual": 3.34, "proximo": 3.53, "analistas": 25}, "lo viejo no se toca")
chk(h["KO"]["2026-12-27"] == {"actual": 3.35, "proximo": 3.53, "analistas": 27, "anterior": 3.0, "ventas": {"actual": 50.0}}, "se archiva lo nuevo, sin campos vacíos")

# --- los datos de verdad
d = json.load(open("data/estimaciones_analistas.json", encoding="utf-8"))["datos"]
hist = json.load(open("data/historico/estimaciones.json", encoding="utf-8"))
con = [t for t in cache if t in d]
chk(len(con) >= 0.95 * len(cache), f"hay pronóstico para {len(con)} de {len(cache)}; faltan {sorted(set(cache) - set(con))}")
chk(all(d[t].get("actual") is not None and d[t].get("proximo") is not None for t in con), "todas con los dos años")
chk(sum(bool(d[t].get("hace_90")) for t in con) >= 0.9 * len(con) and sum(bool(d[t].get("ventas")) for t in con) >= 0.9 * len(con), "y con lo que hace falta para tamizar")
chk(all(d[t]["fecha"] in hist.get(t, {}) for t in con), "todas archivadas con su fecha")
chk(sum(bool(d[t].get("contable") and d[t].get("ajustado")) for t in con) >= 0.85 * len(con) and sum(bool(d[t].get("cierre")) for t in con) >= 0.95 * len(con), "y con las dos cuentas y la fecha del ejercicio")

# --- el tamiz (propuesta, interno): las que acaban de cerrar su ejercicio no se descartan y cada cuenta va en su vara (27/12/2026, errores corregidos)
sys.path.insert(0, os.path.join(RAIZ, "auditoria", "pronosticos"))
import tamiz as T  # noqa: E402
pasan = {t: T.tamizar(t) for t in T.C}
chk(all(pasan[t][0] is not None for t in ("AAPL", "V", "COST", "DIS")), "Apple, Visa, Costco y Disney, que acaban de cerrar su ejercicio, se pueden calcular")
chk(all(pasan[t][0] is not None for t in ("PEP", "MDT", "ADI")), "Pepsi, Medtronic y Analog Devices no se contradicen: era una vara contra otra")
chk(T.aviso("NKE") and not T.aviso("KO") and not T.aviso("NVO"), "avisa Nike; no Coca-Cola ni Novo Nordisk (−2 %: con menos de 5 % no anticipa nada)")
chk(sum(g is not None for g, _, _ in pasan.values()) >= 230, f"pasan el tamiz {sum(g is not None for g, _, _ in pasan.values())} de {len(pasan)}")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
