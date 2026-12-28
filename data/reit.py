"""
28/12/2026 — P/FFO y P/AFFO de los REIT (Realty Income, Prologis y Welltower) con el precio de cada fecha y el FFO que publica la empresa (Guille: «REIT OK»).

El problema, comprobado al centavo: el P/FFO «de hoy» de Stock Analysis usa el precio del cierre del trimestre (30/09) y no el del día, y el de los años viejos usa
precios descontados por los dividendos pagados después, más bajos que los que pagó la gente. Además, su FFO es el de la norma (Nareit), que se hunde con gastos de una sola vez:
Welltower 2025, 2,68 por acción contra 5,29 que publica la empresa.

Qué dice la bibliografía: Nareit creó el FFO en 1991 porque la ganancia contable descuenta una depreciación artificial de los edificios, y pensado para armar con el precio un
múltiplo parecido al P/E («White Paper» de 2002 y de 2018).

La cuenta: precio ÷ FFO por acción, hoy con los 12 meses y cada año con el precio del cierre. Los datos, en data/ffo_reit.json: «ffo_12m» y «hasta» son los mismos que usa el
score de dividendos, y «valuacion» trae los años. Con más de `VIGENCIA` días desde «hasta», vuelve Stock Analysis y avisa por mail.
"""
import datetime as _dt
import json as _json
import os as _os
from statistics import median as _median

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "ffo_reit.json")
VIGENCIA, MIN_ANIOS = 200, 3
FUENTE = "la app (precio de cada fecha ÷ lo que publica la empresa, data/ffo_reit.json)"


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return _json.load(f).get("datos") or {}
    except (OSError, ValueError):
        return {}


def multiplos(d, precio):
    """{"p_ffo": (hoy, mediana, {año: v}), "p_affo": (…)}; el P/AFFO, solo si hay AFFO por acción de 12 meses y de 3 años."""
    v, o = d.get("valuacion") or {}, {}
    for m, clave, doce in (("p_ffo", "ffo", d.get("ffo_12m")), ("p_affo", "affo", v.get("affo_12m"))):
        ys = {a: round(x["precio"] / x[clave], 2) for a, x in (v.get("anios") or {}).items() if x.get(clave)}
        if doce and len(ys) >= MIN_ANIOS:
            o[m] = (round(float(precio) / doce, 2), round(_median(ys.values()), 2), ys)
    return o


def deshacer(fila):
    g = fila.get("reit_propio")
    if isinstance(g, dict):
        for c, v in (g.get("antes") or {}).items():
            fila[c] = v
    if "reit_propio" in fila:
        fila["reit_propio"] = None


def aplicar(fila, datos=None, hoy=None):
    """Pone en la fila el P/FFO y el P/AFFO propios. True si los puso."""
    d, p = (datos if datos is not None else leer()).get(str(fila.get("ticker") or "").upper()), fila.get("precio_actual")
    if not d or not d.get("valuacion") or not p or p != p:
        return False
    dias = ((hoy or _dt.date.today()) - _dt.date.fromisoformat(d["hasta"])).days
    if dias > VIGENCIA:
        fila["alertas_ev"] = list(fila.get("alertas_ev") or []) + [f"el FFO cargado es de hace {dias} días: renovar data/ffo_reit.json (mientras tanto va el P/FFO de Stock Analysis)"]
        return False
    antes = {c: fila.get(c) for c in ("p_ffo_actual", "p_ffo_mediana", "p_affo_actual", "p_affo_mediana", "historia_anual", "anios_historia", "fuentes")}
    hist, anios, fu = (dict(fila.get(c) or {}) for c in ("historia_anual", "anios_historia", "fuentes"))
    for m, (h, med, ys) in multiplos(d, p).items():
        fila[m + "_actual"], fila[m + "_mediana"], hist[m], anios[m], fu[m] = h, med, ys, len(ys), FUENTE
    fila.update(historia_anual=hist, anios_historia=anios, fuentes=fu, reit_propio={"antes": antes, "hasta": d["hasta"]})
    return True
