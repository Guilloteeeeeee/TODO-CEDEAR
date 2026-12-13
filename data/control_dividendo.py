"""
v1.5.125 — Control del dividendo anual del cache (Guille, 13/12/2026).

Regla de Guille: se calcula dividendo anual ÷ precio y se compara con el rendimiento que publica Yahoo. Si se separan MÁS DE MEDIO PUNTO
(«2,00 contra 2,50 = 0,5 puntos: cierra; recién no cierra si se separan más de medio punto»), el dividendo de Yahoo no cierra: lo reemplaza
el de Stock Analysis y se avisa por mail. Si Stock Analysis no lo trae, queda el último dato bueno (el del cache anterior), también con aviso.
"""
TOLERANCIA_PUNTOS = 0.5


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
    for r in filas:
        t, d, p, y = r.get("ticker"), r.get("annual_dividend"), r.get("precio_actual"), r.get("dy_yahoo_publicado")
        malo, calc = no_cierra(d, p, y)
        if not malo:
            continue
        base = f"Yahoo: dividendo {d:g} ÷ precio {p:g} = {calc:.2f} % y Yahoo publica {y:.2f} % (se separan {abs(calc - y):.2f} puntos)"
        sa = fetch_sa(t) or {}
        if sa.get("dividendo") is not None:
            r["annual_dividend"] = sa["dividendo"]
            r.setdefault("fuentes", {})
            if isinstance(r["fuentes"], dict):
                r["fuentes"]["annual_dividend"] = f"Stock Analysis (Yahoo no cerraba: {d:g})"
            alertas.append({"ticker": t, "tipo": "dividendo anual", "detalle": base + f"; se usa el de Stock Analysis: {sa['dividendo']:g}"})
            continue
        viejo = ((anterior or {}).get(t) or {}).get("annual_dividend")
        if viejo is not None:
            r["annual_dividend"] = viejo
        alertas.append({"ticker": t, "tipo": "dividendo anual", "detalle": base + f"; Stock Analysis no lo trae ({sa.get('error', 'sin dato')}); "
                        + (f"queda el último dato bueno: {viejo:g}" if viejo is not None else "no hay dato anterior")})
    return alertas
