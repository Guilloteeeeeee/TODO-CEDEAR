"""
v1.5.125 — Control del dividendo anual del cache (Guille, 13/12/2026).

Regla de Guille: se calcula dividendo anual ÷ precio y se compara con el rendimiento que publica Yahoo. Si se separan MÁS DE MEDIO PUNTO
(«2,00 contra 2,50 = 0,5 puntos: cierra; recién no cierra si se separan más de medio punto»), el dividendo de Yahoo no cierra: lo reemplaza
el de Stock Analysis y se avisa por mail. Si Stock Analysis no lo trae, queda el último dato bueno (el del cache anterior), también con aviso.
"""
import datetime as _dt
import json as _json
import os as _os

TOLERANCIA_PUNTOS = 0.5
RUTA_MANUALES = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "dividendos_manuales.json")


def manuales(hoy=None, ruta=None):
    """{ticker: {"dividendo", "hasta", "motivo", "fuente"}} de los dividendos confirmados a mano que siguen vigentes (Guille 22/12/2026)."""
    try:
        with open(ruta or RUTA_MANUALES, encoding="utf-8") as f:
            d = _json.load(f).get("datos") or {}
    except (OSError, ValueError):
        return {}
    h = str(hoy or _dt.date.today().isoformat())[:10]
    return {t: x for t, x in d.items() if x.get("dividendo") is not None and h <= str(x.get("hasta") or "")}


def aplicar_manual(fila, x):
    """Pone el dividendo confirmado a mano y su rendimiento con el precio de la fila (0 = suspendido: sin rendimiento)."""
    fila["annual_dividend"] = x["dividendo"]
    p = fila.get("precio_actual")
    fila["dividend_yield_actual"] = round(x["dividendo"] / p, 4) if (x["dividendo"] and p and p > 0) else None
    if isinstance(fila.setdefault("fuentes", {}), dict):
        fila["fuentes"]["annual_dividend"] = fila["fuentes"]["dividend_yield"] = "a mano: " + str(x.get("fuente", ""))


def no_cierra(dividendo, precio, rend_yahoo_pct):
    """(True, calculado %) si dividendo ÷ precio y el rendimiento de Yahoo se separan más de medio punto."""
    if not dividendo or not precio or rend_yahoo_pct is None or precio <= 0:
        return False, None
    calc = dividendo / precio * 100
    return abs(calc - rend_yahoo_pct) > TOLERANCIA_PUNTOS, calc


def revisar(filas, fetch_sa, anterior=None):
    """`filas`: lista de dicts del cache (se modifican). `fetch_sa(ticker)` → {"dividendo"} o {"error"}. `anterior`: {ticker: fila del cache
    anterior}. Devuelve las alertas ({ticker, tipo, detalle})."""
    alertas = []
    a_mano = manuales()
    for r in filas:
        if r.get("ticker") in a_mano:
            aplicar_manual(r, a_mano[r["ticker"]])
            continue
        t, d, p, y = r.get("ticker"), r.get("annual_dividend"), r.get("precio_actual"), r.get("dy_yahoo_publicado")
        malo, calc = no_cierra(d, p, y)
        if not malo:
            continue
        base = f"Yahoo: dividendo {d:g} ÷ precio {p:g} = {calc:.2f} % y Yahoo publica {y:.2f} % (se separan {abs(calc - y):.2f} puntos)"
        sa = fetch_sa(t) or {}
        if sa.get("dividendo") is not None:
            r["annual_dividend"], r["dividendo_yahoo"] = sa["dividendo"], d      # el de Yahoo queda para data/rendimiento.py (Stock Analysis puede venir neto)
            if not isinstance(r.get("fuentes"), dict):
                r["fuentes"] = {}
            r["fuentes"]["annual_dividend"] = f"Stock Analysis (Yahoo no cerraba: {d:g})"
            if r["fuentes"].get("dividend_yield") == "Yahoo":            # 24/12/2026 (error corregido): cambiaba el dividendo y no el rendimiento
                r["dividend_yield_actual"] = round(sa["dividendo"] / p, 4) if sa["dividendo"] else None      # (Carnival: 0,80 dólares y 1,95 %)
            alertas.append({"ticker": t, "tipo": "dividendo anual", "detalle": base + f"; se usa el de Stock Analysis: {sa['dividendo']:g}"})
            continue
        viejo = ((anterior or {}).get(t) or {}).get("annual_dividend")
        if viejo is not None:
            r["annual_dividend"] = viejo
        alertas.append({"ticker": t, "tipo": "dividendo anual", "detalle": base + f"; Stock Analysis no lo trae ({sa.get('error', 'sin dato')}); "
                        + (f"queda el último dato bueno: {viejo:g}" if viejo is not None else "no hay dato anterior")})
    return alertas
