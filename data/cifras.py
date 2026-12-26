"""
Cifras del Resumen de la ficha con las mismas cuentas que el resto de la app (24/12/2026, error corregido).

Hasta la v1.5.140 los «Ingresos (12 meses)» y el «Valor de empresa (EV)» salían de data/fichas.json tal como los da Yahoo: en las empresas de afuera vienen en
la moneda del país (Toyota: 52 billones de yenes mostrados como dólares) y en el EV Yahoo suma el valor en dólares con la deuda en la otra moneda. Además
esa bajada es más vieja que la de los balances. Ahora:

- Ingresos: los de la solapa Estados Financieros (12 meses o, si todavía no hay, el último año fiscal), pasados a dólares.
- EV: el de la app (regla de Guille del 15 y 16/12/2026: `ev_sobre_cap` = EV ÷ valor en bolsa) con el valor en bolsa de hoy. Sin ese dato (bancos, seguros)
  o con una fusión reciente sin balance conjunto, no hay EV.
- Crecimiento a 3 años de los ingresos y de la ganancia por acción: con los años fiscales de los Estados.
"""
import re


def _n(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def fx_de(row):
    """Dólares por unidad de la moneda de los estados (`moneda_nota` del cache); 1 si están en dólares; None si no se sabe."""
    if (row.get("moneda_estados") or "USD") == "USD":
        return 1.0
    m = re.search(r"fx spot ([\d.]+)", str(row.get("moneda_nota") or ""))
    return float(m.group(1)) if m else None


def _fila(estados, parte, nombre):
    p = (estados or {}).get(parte) or {}
    anios = [str(a) for a in p.get("anios") or []]
    for f in p.get("filas") or []:
        if f[0] == nombre:
            return list(zip(anios, [_n(v) for v in f[1]]))
    return []


def ingresos(row, estados):
    """(dólares, son_12_meses) o None."""
    fx = 1.0 if ((estados or {}).get("moneda") or "USD") == "USD" else fx_de(row)
    if not fx:
        return None
    for a, v in _fila(estados, "resultados", "Ingresos")[:2]:
        if v:
            return v * fx, "TTM" in a
    return None


def ev(row):
    """Valor de la empresa con el precio de hoy, en dólares, o None: valor en bolsa de hoy + (deuda y demás − caja) del último balance."""
    k, mc = _n(row.get("ev_sobre_cap")), _n(row.get("market_cap"))
    if not k or not mc or (_n(row.get("fusion_factor")) or 1.0) != 1.0:
        return None
    p0, p1 = _n(row.get("precio_cache")), _n(row.get("precio_actual"))
    antes = mc * p0 / p1 if p0 and p1 else mc                  # valor en bolsa del día de la bajada: la deuda neta sale de ahí
    v = mc + antes * (k - 1)
    return v if v > 0 else None


def crecimiento_3a(estados, parte, nombre):
    """Crecimiento anual compuesto entre el último año fiscal y tres años antes (fracción); None si falta un año o alguno no es positivo."""
    s = [(int(a), v) for a, v in _fila(estados, parte, nombre) if a.isdigit() and v is not None]
    if not s:
        return None
    ult, v1 = max(s)
    v0 = dict(s).get(ult - 3)
    return (v1 / v0) ** (1 / 3) - 1 if (v0 and v0 > 0 and v1 > 0) else None
