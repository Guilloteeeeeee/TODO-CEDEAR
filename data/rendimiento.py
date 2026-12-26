"""
24/12/2026 — Rendimiento por dividendo de HOY en bruto (error de lectura corregido e informado; Guille 24/12/2026: «todo lo que sean
correcciones… y que se deban a errores corregilos directamente pero informame»).

El error: Stock Analysis publica el rendimiento de hoy de muchas empresas de afuera con el impuesto de su país ya descontado (Novartis:
3,08 dólares en vez de 4,74, el 35 % que retiene Suiza) o con pagos de menos (Itaú), y los rendimientos de los años anteriores en bruto. La app
comparaba el dato neto de hoy con una mediana en bruto (la empresa parecía más cara de lo que es) y mostraba menos dividendo del que se paga.

La regla:
1. El dato de Stock Analysis queda mientras no sea más de 10 % menor que el dividendo anual en bruto (así siguen todas las de EE.UU. y las que
   pagan desparejo y Yahoo informa mal: HSBC, Ternium, Barrick, PACCAR con su extraordinario).
2. Si es más de 10 % menor, va el bruto: el dividendo anual que informa Yahoo (orden de las fuentes de Guille: Yahoo primero).
3. Yahoo multiplica el último pago por la cantidad de pagos del año. Donde los pagos son desparejos se pasa (Nomura, Mizuho, Ambev, BHP):
   si es más de 10 % mayor que lo pagado de verdad en los últimos 12 meses, va lo pagado (el mayor entre el historial de Yahoo del papel que
   cotiza en EE.UU. y el de la bolsa de origen, porque a cualquiera de los dos le pueden faltar pagos).
4. Si Stock Analysis no publica el rendimiento y Yahoo informa menos que lo pagado en 12 meses con pagos desparejos (Andina), va lo pagado.
5. Si Stock Analysis y Yahoo coinciden y los dos se quedan cortos contra lo pagado en 12 meses acá y en la bolsa de origen (Andina, desde que la app
   encuentra su página en Stock Analysis), va lo pagado.
6. Las que solo cotizan en la bolsa de su país (y SK hynix, con ADR nuevo): siempre lo pagado en los últimos 12 meses en esa bolsa.
El rendimiento total (dividendo + recompras) se corrige con la misma diferencia. La mediana no se toca: ya venía en bruto.
"""
import datetime as _dt
import json as _json
import os as _os

TOLERANCIA = 0.10                  # 10 % entre el dato de Stock Analysis y el bruto (y entre Yahoo y lo pagado)
SA = "Stock Analysis"
_AQUI = _os.path.dirname(_os.path.abspath(__file__))
_SUB = {"GBp": ("GBP", 100.0), "GBX": ("GBP", 100.0), "ILA": ("ILS", 100.0), "ZAc": ("ZAR", 100.0), "ZAC": ("ZAR", 100.0)}


PAGADO = "lo pagado en los últimos 12 meses en su bolsa"


def _de_su_bolsa(ticker):
    from data import bolsas
    return bolsas.es(ticker) or ticker in bolsas.PREVIA


def _n(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def _leer(nombre):
    try:
        with open(_os.path.join(_AQUI, "historico", nombre), encoding="utf-8") as f:
            return _json.load(f)
    except (OSError, ValueError):
        return {}


def _fecha(v):
    try:
        return _dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def suma_12m(pagos, hoy=None):
    """Suma de los pagos [[fecha, monto], …] de los últimos 365 días; None si no hay ninguno."""
    h = hoy or _dt.date.today()
    s = [float(m) for f, m in (pagos or []) if _n(m) and _fecha(f) and 0 <= (h - _fecha(f)).days < 365]
    return sum(s) if s else None


def pagado_local(ticker, hoy=None, locales=None, monedas=None):
    """Lo pagado en los últimos 12 meses en la bolsa de origen, en dólares por ADR (pagos × último tipo de cambio guardado × acciones por
    ADR de la tabla). None sin historial, sin tipo de cambio o sin relación conocida."""
    from data import adr
    locales = (locales if locales is not None else _leer("dividendos_locales.json").get("datos")) or {}
    monedas = (monedas if monedas is not None else _leer("monedas.json").get("monedas")) or {}
    x = locales.get(ticker) or {}
    from data import registro_dividendos as RG
    pagos = RG.corregir_pagos(ticker, x.get("pagos") or x.get("dividendos"), "local", solo_errores=True)      # 25/12/2026: Banco do Brasil, dos pagos el mismo día
    n = adr.relacion(ticker)
    s = suma_12m(pagos, hoy)
    if not s or not n:
        return None
    m, div = _SUB.get(x.get("moneda"), (x.get("moneda"), 1.0))
    if m == "USD":
        return s / div * n
    ser = (monedas.get(m) or {}).get("usd_por_unidad") or {}
    return s / div * float(ser[max(ser)]) * n if ser else None


def pagado_en_su_bolsa(ticker, pagos=None, hoy=None, locales=None, monedas=None):
    """25/12/2026: lo pagado en los últimos 12 meses por una empresa que solo cotiza en la bolsa de su país (data/bolsas.py) o cuyo ADR es nuevo (SK hynix): los
    pagos de esa bolsa al tipo de cambio de hoy, más los que solo registra Stock Analysis (Lojas Renner, el de diciembre). En dólares por unidad del CEDEAR."""
    from data import pagos_sa as PS
    h = hoy or _dt.date.today()
    s = pagado_local(ticker, h, locales, monedas) or 0.0
    loc = ((locales if locales is not None else _leer("dividendos_locales.json").get("datos") or {}).get(ticker) or {}).get("pagos") or []
    fechas = [_fecha(f) for f, m in loc if _fecha(f)]
    try:
        otros = PS.completos(ticker, pagos(ticker), h) if pagos else None
    except Exception:  # noqa: BLE001
        otros = None
    for f, m in otros or []:
        d = _fecha(f)
        if d and _n(m) and 0 <= (h - d).days < 365 and not any(abs((d - x).days) <= 25 for x in fechas):
            s += float(m)
    return s or None


def elegir(sa_usd, yahoo_usd, pagado_usd):
    """(dividendo anual en bruto, True si reemplaza al de Stock Analysis), los tres en dólares por acción o ADR. None sin con qué comparar."""
    s, a, t = _n(sa_usd), _n(yahoo_usd), _n(pagado_usd)
    if not s or not a or s <= 0 or a <= 0:
        return None
    if abs(s / a - 1) <= TOLERANCIA:
        return a, False
    if s > a:                                                     # pagos desparejos o extraordinarios: Stock Analysis suma los 12 meses
        return (t if t and abs(t / s - 1) <= 0.05 else s), False
    g = t if (t and t >= 0.95 * s and a > (1 + TOLERANCIA) * t) else a
    return g, s < (1 - TOLERANCIA) * g


def corregir(filas, pagos=None, hoy=None, locales=None, monedas=None):
    """`filas`: dicts del cache (se modifican). `pagos(ticker)` → [[fecha, monto en dólares por ADR], …] de Yahoo, o None; se pide solo para las
    que no coinciden. Pone `dividendo_anual_app` (el dividendo anual que corresponde al rendimiento que se muestra) y, si el de Stock Analysis
    venía neto, corrige `dividend_yield_actual` y `rend_total_actual`. Devuelve [(ticker, antes, después)]. Se puede correr dos veces."""
    out = []
    locales = locales if locales is not None else (_leer("dividendos_locales.json").get("datos") or {})
    monedas = monedas if monedas is not None else (_leer("monedas.json").get("monedas") or {})
    for r in filas:
        p, y, a = _n(r.get("precio_actual")), _n(r.get("dividend_yield_actual")), _n(r.get("annual_dividend"))
        fu = r.get("fuentes") if isinstance(r.get("fuentes"), dict) else {}
        if p and p > 0 and _de_su_bolsa(r.get("ticker")) and not str(fu.get("dividend_yield") or "").startswith("a mano"):
            # 25/12/2026: en las que solo cotizan en su bolsa, Yahoo anualiza el último pago (Magazine Luiza 0,03 reales; pagó 0,08) y Stock Analysis arrastra
            # extraordinarios de hace más de un año (Rede D'Or: 11,7 %; pagó 1,9 %). Va lo pagado en 12 meses; sin pagos, el que ya aprobó y todavía no pagó (Prio)
            s = pagado_en_su_bolsa(r.get("ticker"), pagos, hoy, locales, monedas)
            nuevo = round(s / p, 4) if s else (round(a / p, 4) if a else None)
            rt = _n(r.get("rend_total_actual"))
            if rt is not None and fu.get("rend_total", SA) == SA:
                r["rend_total_actual"] = round(rt + (nuevo or 0) - (y or 0), 4)
            r["annual_dividend"] = r["dividendo_anual_app"] = round(s, 6) if s else a
            r["dividend_yield_actual"] = nuevo
            r["fuentes"] = dict(fu, dividend_yield=PAGADO if s else "Yahoo", rend_total=PAGADO if rt is not None else fu.get("rend_total"))
            if (y or 0) != (nuevo or 0):
                out.append((r.get("ticker"), y, nuevo))
            continue
        if not p or not y or p <= 0 or y <= 0:
            r["dividendo_anual_app"] = None
            continue
        if fu.get("dividend_yield") != SA:                         # Yahoo, a mano o ya corregida: el rendimiento es dividendo anual ÷ precio
            if fu.get("dividend_yield") == "Yahoo" and a:
                # 4. Sin Stock Analysis y con pagos desparejos, Yahoo también puede quedarse corto (Andina: 1,07 dólares contra 1,69 pagados en 12 meses)
                try:
                    lista = pagos(r.get("ticker")) if pagos else None
                except Exception:  # noqa: BLE001
                    lista = None
                doce = [float(m) for f, m in (lista or []) if _n(m) and _fecha(f) and 0 <= ((hoy or _dt.date.today()) - _fecha(f)).days < 365]
                if len(doce) >= 2 and sum(doce) > (1 + TOLERANCIA) * a and max(doce) > 1.25 * min(doce):
                    nuevo = round(sum(doce) / p, 4)
                    r["dividend_yield_actual"], r["dividendo_anual_app"] = nuevo, round(sum(doce), 4)
                    r["fuentes"] = dict(fu, dividend_yield=f"en bruto: lo pagado en 12 meses (Yahoo informa {a:g} dólares por año)")
                    out.append((r.get("ticker"), y, nuevo))
                    continue
            if not (_n(r.get("dividendo_anual_app")) and fu.get("dividend_yield")):
                r["dividendo_anual_app"] = a or round(y * p, 4)
            continue
        a = _n(r.get("dividendo_yahoo")) or a                      # si el control del dividendo ya puso el de Stock Analysis, se compara contra el de Yahoo (Ambev)
        t = None
        if a and abs(y * p / a - 1) > TOLERANCIA:
            try:
                en_dolares = suma_12m(pagos(r.get("ticker")) if pagos else None, hoy)
            except Exception:  # noqa: BLE001
                en_dolares = None
            loc = pagado_local(r.get("ticker"), hoy, locales, monedas)
            if loc and not 0.4 <= loc / a <= 2.5:                 # la acción de la bolsa de origen no es la que representa el ADR
                loc = None
            t = max([v for v in (en_dolares, loc) if v] or [0]) or None
        elif a:
            # 5. Stock Analysis y Yahoo coinciden entre sí pero los dos se quedan cortos contra lo pagado en 12 meses, en la bolsa de origen y en la de
            # EE.UU., con pagos desparejos (Andina: 1,09 y 1,07 dólares contra 1,69 pagados)
            loc = pagado_local(r.get("ticker"), hoy, locales, monedas)
            if loc and (1 + TOLERANCIA) * max(a, y * p) < loc <= 2.5 * a:
                try:
                    lista = pagos(r.get("ticker")) if pagos else None
                except Exception:  # noqa: BLE001
                    lista = None
                doce = [float(m) for f, m in (lista or []) if _n(m) and _fecha(f) and 0 <= ((hoy or _dt.date.today()) - _fecha(f)).days < 365]
                if len(doce) >= 2 and sum(doce) > (1 + TOLERANCIA) * max(a, y * p) and max(doce) > 1.25 * min(doce):
                    nuevo = round(sum(doce) / p, 4)
                    rt = _n(r.get("rend_total_actual"))
                    if rt is not None and fu.get("rend_total", SA) == SA:
                        r["rend_total_actual"] = round(rt + nuevo - y, 4)
                    r["dividend_yield_actual"], r["dividendo_anual_app"] = nuevo, round(sum(doce), 4)
                    r["fuentes"] = dict(fu, dividend_yield=f"en bruto: lo pagado en 12 meses (Stock Analysis da {y * 100:.2f} % y Yahoo informa {a:g} dólares por año)")
                    out.append((r.get("ticker"), y, nuevo))
                    continue
        e = elegir(y * p, a, t)
        if e is None:
            r["dividendo_anual_app"] = a or round(y * p, 4)
            continue
        g, cambia = e
        r["dividendo_anual_app"] = round(g, 4)
        if not cambia:
            continue
        nuevo = round(g / p, 4)
        rt = _n(r.get("rend_total_actual"))
        if rt is not None and fu.get("rend_total", SA) == SA:
            r["rend_total_actual"] = round(rt + nuevo - y, 4)
        r["dividend_yield_actual"] = nuevo
        r["fuentes"] = dict(fu, dividend_yield=f"en bruto: {'lo pagado en 12 meses' if g != a else 'dividendo anual de Yahoo'} "
                                               f"(Stock Analysis lo da neto de impuestos: {y * 100:.2f} %)")
        out.append((r.get("ticker"), y, nuevo))
    return out


def pagos_yahoo(ticker):
    """Pagos del último año del papel que cotiza en EE.UU., en bruto (Yahoo). Solo en las bajadas."""
    from data import bolsas
    h = bolsas.Ticker(ticker).history(period="13mo", auto_adjust=False, actions=True)
    d = h["Dividends"] if h is not None and "Dividends" in h else None
    return [[i.date().isoformat(), float(v)] for i, v in d.items() if v and v > 0] if d is not None else None
