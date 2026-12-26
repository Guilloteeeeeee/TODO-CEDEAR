"""
Qué hizo el dividendo en la recesión de 2007 a 2009, para la solapa Dividendos (24/12/2026, error corregido).

Se comparaban los totales de 2007 y 2009 en dólares: en las empresas de afuera una devaluación parecía un recorte (GSK pasó de 64 a 75 peniques y la ficha
decía «Recortó»; lo mismo FEMSA, ICICI, National Grid y Pacífico). Regla de Guille para los recortes: se mide en la moneda en que la empresa fija el
dividendo. Sale de los pagos en la bolsa de origen (data/historico/dividendos_locales.json) y, si no están, de los del ADR al tipo de cambio de cada pago.
"""
import functools

@functools.lru_cache(maxsize=1)
def _archivos():
    from data import historico as H
    return (H.leer("dividendos_locales.json", {}) or {}).get("datos") or {}, H.leer("monedas.json", {}) or {}


def _total(pagos, anio):
    return sum(float(m) for f, m in pagos or [] if m and int(str(f)[:4]) == anio)


def dividendo(ticker, pagos, moneda_estados=None, pais=None, archivos=None):
    """-> {"dividendo": 'aumento' | 'igual' | 'recorte' | 'no_pagaba' | None (sin historia), "moneda": "USD", "GBP"…}. `pagos`: los del ADR en dólares."""
    from data import historial_precios as HP, moneda_dividendo as MD, registro_dividendos as RD
    t = str(ticker or "").upper()
    serie = [[str(f)[:10], m] for f, m in pagos or [] if m]
    mon, medida, convertida = MD.moneda(t, moneda_estados, pais) or "USD", "USD", False
    if mon != "USD":
        locales, monedas = archivos or _archivos()
        loc = locales.get(t) or {}
        propia = RD.corregir_pagos(t, MD.sin_consolidacion(t, loc["pagos"]), "local") if loc.get("ok") and loc.get("pagos") else []
        if not propia or str(propia[0][0])[:4] > "2007":
            propia, convertida = MD.convertir(serie, mon, monedas)[0] or [], True
        if propia and min(str(f)[:4] for f, _ in propia) <= "2007":
            a, b = _total(propia, 2007), _total(propia, 2009)
            # con pagos convertidos, menos de 5 % puede ser solo el tipo de cambio (la tolerancia del score): queda la lectura en dólares
            if not (convertida and a > 0 and abs(b / a - 1) <= MD.TOLERANCIA_CONVERTIDO):
                serie, medida = propia, mon
    if not serie or min(str(f)[:4] for f, _ in serie) > "2007":
        return {"dividendo": None, "moneda": medida}
    return {"dividendo": HP.dividendo_recesion([(2007, _total(serie, 2007)), (2009, _total(serie, 2009))]), "moneda": medida}
