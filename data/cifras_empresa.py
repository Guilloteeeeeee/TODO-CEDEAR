"""
25/12/2026 — Empresas que se valoran con las cifras ajustadas que publica la propia empresa (data/cifras_empresa.json).

El caso: E.ON (redes eléctricas de Alemania) tiene contratos de compra y venta de energía que la contabilidad la obliga a anotar a su valor de mercado. Su
ganancia contable sube y baja miles de millones por eso (517 millones en 2023, 4.531 en 2024, 1.734 en 2025) mientras el negocio gana casi lo mismo
(3.068, 2.856 y 3.022). Con las cifras contables la app la mostraba barata (P/E 11,4 contra 18,6 y 78,9 puntos) y es al revés: con la ganancia ajustada, que
es la que usa la empresa para fijar su dividendo, cotiza a 16,2 veces y su costumbre es 10,3.

Es la misma idea que las escisiones grandes (data/escisiones_proforma.json) y el FFO de los REIT: el número lo publica la empresa y queda la cuenta y la fuente.
Equatorial (Brasil) publica solo la ganancia ajustada: el P/E va con esa y el EV/EBITDA queda como siempre.
`aplicar` pone los múltiplos en la fila; `deshacer` la vuelve a lo de antes, así se puede correr dos veces. Se renueva cada trimestre; con más de `AVISO` días
avisa por mail y con más de `VIGENCIA` deja de usarse.
"""
import datetime as _dt
import json as _json
import os as _os
from statistics import median as _median

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "cifras_empresa.json")
AVISO, VIGENCIA, MIN_ANIOS = 200, 400, 3
FUENTE = "cifras ajustadas de la empresa (data/cifras_empresa.json)"


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return _json.load(f).get("empresas") or {}
    except (OSError, ValueError):
        return {}


def multiplos(d, precio):
    """{"per": (hoy, mediana, {año: v}), "ev_ebitda": (…), "ev_sobre_cap": v} con el precio en la moneda de los estados. Los montos, en millones. Lo que la empresa
    no publica (sin «ebitda» en «hoy») no va: ese múltiplo queda con la cuenta de siempre."""
    cap = float(precio) * d["acciones"]
    h, per, ev = d["hoy"], {}, {}
    for a, x in d["anios"].items():
        c = x["precio"] * x["acciones"]
        if x.get("neto"):
            per[a] = round(c / x["neto"], 2)
        if x.get("ebitda") and x.get("deuda_neta") is not None:
            ev[a] = round((c + x["deuda_neta"]) / x["ebitda"], 2)
    med = lambda v: round(_median(v.values()), 2) if len(v) >= MIN_ANIOS else None      # noqa: E731
    m = {}
    if h.get("neto"):
        m["per"] = (round(cap / h["neto"], 2), med(per), per)
    if h.get("ebitda") and h.get("deuda_neta") is not None:
        m["ev_ebitda"] = (round((cap + h["deuda_neta"]) / h["ebitda"], 2), med(ev), ev)
        m["ev_sobre_cap"] = round((cap + h["deuda_neta"]) / cap, 4)
    return m


def deshacer(fila):
    g = fila.get("cifras_empresa")
    if isinstance(g, dict):
        for c, v in (g.get("antes") or {}).items():
            fila[c] = v
    if "cifras_empresa" in fila:
        fila["cifras_empresa"] = None


def aplicar(fila, hoy=None, empresas=None):
    """Pone en la fila el P/E y el EV/EBITDA con las cifras de la empresa. True si los puso."""
    from data import control_e2 as E2
    d = (empresas if empresas is not None else leer()).get(str(fila.get("ticker") or "").upper())
    p, fx = fila.get("precio_actual"), E2._usd_por_moneda(fila)
    if not d or not p or not fx or p != p:
        return False
    dias = ((hoy or _dt.date.today()) - _dt.date.fromisoformat(d["cargado"])).days
    if dias > AVISO:
        fila["alertas_ev"] = list(fila.get("alertas_ev") or []) + [f"cifras de la empresa cargadas hace {dias} días: renovar data/cifras_empresa.json"
                                                                   + (" (ya no se usan)" if dias > VIGENCIA else "")]
    if dias > VIGENCIA:
        return False
    m = multiplos(d, float(p) / fx)
    antes = {c: fila.get(c) for c in ("per_actual", "per_mediana", "ev_ebitda_actual", "ev_ebitda_mediana", "historia_anual", "anios_historia", "ev_sobre_cap")}
    hist, anios = dict(fila.get("historia_anual") or {}), dict(fila.get("anios_historia") or {})
    for x in ("per", "ev_ebitda"):
        if x in m:
            fila[f"{x}_actual"], fila[f"{x}_mediana"], hist[x] = m[x]
            anios[x] = len(m[x][2])
    fila.update(historia_anual=hist, anios_historia=anios, ev_sobre_cap=m.get("ev_sobre_cap", fila.get("ev_sobre_cap")), cifras_empresa={"antes": antes, "hasta": d["hasta"], "fuente": FUENTE})
    return True
