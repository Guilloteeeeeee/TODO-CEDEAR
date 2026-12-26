"""
Valoración por ventas de las empresas que pierden dinero (Guille, 23/12/2026). Solo entra cuando la empresa pierde y ningún múltiplo de su grupo sirve.

EV/Ventas de hoy contra la mediana de sus últimos 5 años (Stock Analysis), con la misma escala de puntaje que las demás métricas. Filtros y respaldo:
- valor de la empresa (EV) y no precio ÷ ventas: incluye la deuda (Damodaran, Investment Valuation, cap. 20: «a more robust multiple»).
- margen bruto positivo: el margen es lo que más explica un múltiplo de ventas (mismo capítulo: «the key determinant of revenue multiples is the profit margin»).
- ventas que no caen: el múltiplo sube con el crecimiento; con las ventas en caída, el múltiplo de los años buenos no sirve de vara.
- 3 años de historia: regla propia de la app desde la v1.2.28 (MIN_ANIOS_MEDIANA_PROPIA); no hay un mínimo en la bibliografía.
- ventas de más de VENTAS_MIN = 325 millones de dólares por año (Guille, 23/12/2026): por debajo está el tramo más chico de Mauboussin (The Base Rate
  Book, 2016), donde el crecimiento es mucho más disperso.
- cripto afuera (CRIPTO): valen por sus monedas (mNAV), no por sus ventas.
- como máximo un escalón de «razonablemente valuada» (TOPE): las ventas son el múltiplo menos preciso (Liu, Nissim y Thomas, 2002).
- Fair Value (Guille, 25/12/2026: «¿no se puede estimar un Fair Value igual con ese dato?»): el precio que deja al EV/Ventas en su mediana, después de la
  deuda, con el MISMO tope que el puntaje. Sin tope, NIO daba 16 dólares con la acción a 2,66.
"""
import math as _m
import statistics as _st

VENTAS_MIN = 325.0             # ventas de los últimos 12 meses
VENTAS_MIN_ANIO = 100.0        # años de la mediana: solo se descartan los que casi no tenían ventas (con 325 también salía RKLB, que hoy vende 882)
MIN_ANIOS, ULTIMOS = 3, 5
TOPE = (30.0, 69.9)            # moderadamente sobrevalorada … moderadamente infravalorada
CRIPTO = ("BMNR", "MSTR", "HUT", "IREN", "RIOT", "KEEL")


def datos(fila, x):
    """{"hoy", "mediana", "anios"} si pasa los filtros, o {"motivo": …} si no."""
    from data import control_e2 as E2
    inc, rat = (x or {}).get("inc") or {}, (x or {}).get("rat") or {}
    if fila.get("ticker") in CRIPTO:
        return {"motivo": "cripto: vale por sus monedas"}
    ev = rat.get("EV/Sales Ratio") or {}
    v = (inc.get("Revenue") or {}).get("hoy")
    if not v or not ev.get("hoy"):
        return {"motivo": "sin ventas"}
    if v * (E2.usd_de_sa(fila, x) or 1.0) < VENTAS_MIN:
        return {"motivo": "ventas muy chicas"}
    if ((inc.get("Gross Margin") or {}).get("hoy") or 0) <= 0:
        return {"motivo": "margen bruto negativo"}
    if ((inc.get("Revenue Growth") or {}).get("hoy") or 0) < 0:
        return {"motivo": "ventas en caída"}
    # años comparables: los que ya tenían ventas de más de VENTAS_MIN_ANIO
    fx = E2.usd_de_sa(fila, x) or 1.0
    an = [a for a in sorted((k for k in ev if k != "hoy"), reverse=True)[:ULTIMOS]
          if ev[a] and ev[a] > 0 and ((inc.get("Revenue") or {}).get(a) or 0) * fx >= VENTAS_MIN_ANIO]
    if len(an) < MIN_ANIOS:
        return {"motivo": "menos de 3 años de historia comparable"}
    from data import limpieza as LI
    hoy = ev["hoy"] * LI.al_dia(fila, x)                                     # 25/12/2026: al día del precio
    cap = fila.get("market_cap")
    # EV ÷ capitalización: cuánto del valor de la empresa es de los accionistas (para pasar del múltiplo al precio de la acción)
    e = round(hoy * v * fx * 1e6 / cap, 4) if isinstance(cap, (int, float)) and cap == cap and cap > 0 else None
    return {"hoy": round(hoy, 3), "mediana": round(_st.median([ev[a] for a in an]), 3), "anios": len(an), "ev_cap": e}


def puntaje(fila, score_metrica):
    """(puntaje con tope, datos) o (None, None)."""
    d = fila.get("ventas_ev")
    if not isinstance(d, dict) or not d.get("mediana"):
        return None, None
    s = score_metrica(d["hoy"], d["mediana"], "ev_ventas")
    return (None, None) if s is None else (round(min(max(s, TOPE[0]), TOPE[1]), 1), d)


def _razon(s):
    """mediana ÷ múltiplo de hoy que da el puntaje `s` (la inversa de engine._score_metrica: 100 ÷ (1 + e^(−4 × (razón − 1))))."""
    return 1.0 + _m.log(s / (100.0 - s)) / 4.0


def referencia(d):
    """La mediana con que se compara: la de la empresa, pero sin alejarse del múltiplo del día de los datos más que el tope del puntaje (TOPE). Así el Fair
    Value, que queda fijo hasta los próximos datos, y la categoría, que se mueve con el precio, dicen siempre lo mismo."""
    h, m = float(d["hoy"]), float(d["mediana"])
    return h * min(max(m / h, _razon(TOPE[0])), _razon(TOPE[1]))


def fair_value(precio, d):
    """Precio de la acción que deja al EV/Ventas en su `referencia`, después de la deuda. d = {"hoy", "mediana", "ev_cap"} con ese precio. None si falta algo."""
    try:
        p, h, e = float(precio), float(d["hoy"]), float(d["ev_cap"])
        if not (p > 0 and h > 0 and e > 0 and float(d["mediana"]) > 0) or any(x != x for x in (p, h, e)):
            return None
        fv = p * (1.0 + e * (referencia(d) / h - 1.0))
    except (KeyError, TypeError, ValueError):
        return None
    return round(fv, 2) if fv > 0 else None
