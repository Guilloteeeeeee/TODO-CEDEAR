"""
24/12/2026 — Segundo registro de cada pago de dividendo (Stock Analysis), para completar los que Yahoo pierde (error de datos corregido e
informado; Guille 24/12/2026: «lo que se deba a errores corregilo directamente pero informame»).

El error: el historial de dividendos de Yahoo del papel que cotiza en EE.UU. perdió pagos (los de agosto a diciembre de 2025 en 26 empresas).
Johnson Controls figuraba «No subió el dividendo el último año» y Cemex «Recortó el dividendo en 2025»: los dos lo habían subido.

- `bajar_pagos_sa.py` baja la página de dividendos de cada empresa que paga y suma lo nuevo a data/historico/dividendos_sa.json
  ([fecha ex-dividendo, monto, fecha de pago, día en que se bajó]); lo guardado no se borra.
- `completar` agrega a los pagos de Yahoo en dólares los que faltan (orden de las fuentes de Guille: Yahoo primero, Stock Analysis completa).
  Solo donde los dos registros hablan de lo mismo: Stock Analysis da muchas empresas de afuera con el impuesto de su país ya descontado; en esas
  la relación entre los dos cambia de un pago a otro y no se completa nada (para ellas está el historial de su bolsa de origen).
"""
import datetime as _dt
import json as _json
import os as _os
from statistics import median as _median

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "historico", "dividendos_sa.json")
DIAS = 12                       # el mismo pago puede figurar con unos días de diferencia
RAZON = (0.94, 1.08)            # Yahoo ÷ Stock Analysis en los pagos que traen los dos (HSBC 1,01: Stock Analysis descuenta el cargo del ADR)
PAREJOS = 0.80                  # parte de los pagos en común que tiene que estar a 3 % o menos de esa relación
MIN_COMUNES = 3
VIEJOS = "2021-01-01"            # antes de esta fecha no se saca ningún pago de Yahoo
_CACHE = {}


def _f(v):
    return _dt.date.fromisoformat(str(v)[:10])


def cargar(ruta=None):
    r = ruta or RUTA
    if r not in _CACHE:
        try:
            with open(r, encoding="utf-8") as f:
                _CACHE[r] = _json.load(f).get("datos") or {}
        except (OSError, ValueError):
            _CACHE[r] = {}
    return _CACHE[r]


def _splits():
    if "splits" not in _CACHE:
        try:
            with open(_os.path.join(_os.path.dirname(RUTA), "splits.json"), encoding="utf-8") as f:
                _CACHE["splits"] = _json.load(f)
        except (OSError, ValueError):
            _CACHE["splits"] = {}
    return _CACHE["splits"]


def por_fecha(ticker, datos=None, splits=None, hoy=None):
    """{fecha ex-dividendo: monto total de ese día}, ajustado por los splits posteriores a la bajada; sin los pagos que todavía no llegaron."""
    x = (datos if datos is not None else cargar()).get(ticker) or {}
    sp = (splits if splits is not None else _splits()).get(ticker) or []
    h = hoy or _dt.date.today()
    out = {}
    for p in x.get("pagos") or []:
        ex, m, cap = p[0], float(p[1]), (p[3] if len(p) > 3 else None)
        if _f(ex) > h or m <= 0:
            continue
        for fs, k in sp:
            if cap and k and str(fs)[:10] > str(cap)[:10] and str(ex)[:10] < str(fs)[:10]:
                m /= float(k)
        out[ex] = out.get(ex, 0.0) + m
    return out


def completar(ticker, pagos, datos=None, splits=None, hoy=None):
    """Los pagos de Yahoo [[fecha, monto], …] más los que solo tiene Stock Analysis, en la unidad de Yahoo. Sin datos o si los dos registros no
    son comparables, devuelve los de Yahoo tal cual."""
    sa = por_fecha(ticker, datos, splits, hoy)
    if not sa or not pagos:
        return pagos
    y = sorted([str(f)[:10], float(m)] for f, m in pagos if m)
    usados, comunes, faltan = set(), [], []
    for ex in sorted(sa):
        cerca = [p for p in y if abs((_f(p[0]) - _f(ex)).days) <= DIAS and p[0] not in usados]
        if cerca:
            p = min(cerca, key=lambda q: abs((_f(q[0]) - _f(ex)).days))
            usados.add(p[0])
            comunes.append(p[1] / sa[ex])
        elif ex > y[0][0]:
            faltan.append(ex)
    from data import bolsas
    minimo = 1 if bolsas.es(ticker) else MIN_COMUNES       # 25/12/2026: las que solo cotizan en su bolsa; a Natura Yahoo le perdió 2022 y 2024 (cambio de papel) y tienen un pago en común
    if not faltan or len(comunes) < minimo:
        return pagos
    r = _median(comunes)
    if not RAZON[0] <= r <= RAZON[1] or sum(1 for c in comunes if abs(c / r - 1) <= 0.03) < PAREJOS * len(comunes):
        return pagos
    return sorted([[f, m] for f, m in y] + [[ex, round(sa[ex] * r, 5)] for ex in faltan if _parecido(sa[ex] * r, ex, y)])


def _parecido(monto, fecha, pagos):
    """Un pago que falta entra si es del tamaño de los que lo rodean (hasta 6 veces más o menos): en 2023 Stock Analysis le anota a América Móvil un
    pago de 21,67 dólares por el cambio de su serie de acciones."""
    cerca = sorted(pagos, key=lambda p: abs((_f(p[0]) - _f(fecha)).days))[:6]
    med = _median(m for _, m in cerca)
    return med / 6 <= monto <= med * 6


def _historico(nombre):
    if nombre not in _CACHE:
        try:
            with open(_os.path.join(_os.path.dirname(RUTA), nombre), encoding="utf-8") as f:
                _CACHE[nombre] = _json.load(f)
        except (OSError, ValueError):
            _CACHE[nombre] = {}
    return _CACHE[nombre]


def completar_local(ticker, pagos, locales=None, monedas=None, hoy=None):
    """Los pagos en dólares más los que solo figuran en la bolsa de origen (Tokio, Madrid, San Pablo…): monto en su moneda × tipo de cambio de esa
    semana × la relación que sale de los pagos que traen los dos (así no hace falta saber cuántas acciones tiene el ADR). Es para mostrar el
    total de cada año en dólares; el score mide esas empresas en su propia moneda."""
    from data import moneda_dividendo as MD
    x = (locales if locales is not None else _historico("dividendos_locales.json").get("datos") or {}).get(ticker) or {}
    if not pagos or not x.get("ok") or not x.get("pagos"):
        return pagos
    ser = (((monedas if monedas is not None else _historico("monedas.json").get("monedas")) or {}).get(x.get("moneda")) or {}).get("usd_por_unidad") or {}
    sem = sorted((_f(f), float(v)) for f, v in ser.items() if v)
    if not sem:
        return pagos
    h = hoy or _dt.date.today()
    y = sorted([str(f)[:10], float(m)] for f, m in pagos if m)
    usados, comunes, faltan = set(), [], []
    for f, m in x["pagos"]:
        d = _f(f)
        tc = MD._tc_semanal(sem, d)
        if not m or not tc or d > h or str(f)[:10] < y[0][0]:
            continue
        cerca = [p for p in y if abs((_f(p[0]) - d).days) <= 25 and p[0] not in usados]
        if cerca:
            p = min(cerca, key=lambda q: abs((_f(q[0]) - d).days))
            usados.add(p[0])
            comunes.append((d, p[1] / (float(m) * tc)))
        else:
            faltan.append((d, float(m) * tc))
    r = desde = None
    if not faltan or not comunes:
        return pagos
    # los últimos 10 años; si en el medio cambió la relación entre los dos registros, los últimos 5 (24/12/2026: a Honda, que pasó de pagar 4 veces por año a 2,
    # le faltaban los tres últimos pagos)
    for dias in (3650, 1825):
        c = [q for d, q in comunes if (h - d).days < dias]
        if len(c) >= 4 and sum(1 for q in c if abs(q / _median(c) - 1) <= 0.08) >= 0.7 * len(c):
            r, desde = _median(c), (h - _dt.timedelta(days=dias)).isoformat()
            break
    if r is None:                                                                      # pocos pagos en común: las acciones por ADR de la tabla, si el último cierra
        try:                                                                           # con ella (KEPCO: paga una vez por año y Yahoo tiene uno solo desde 2005)
            from data import adr as _ADR
            n = _ADR.relacion(ticker)
        except Exception:  # noqa: BLE001
            n = None
        ult = max(comunes)
        from data import bolsas
        if n and bolsas.es(ticker):                                                    # 25/12/2026: el certificado y la acción son los de data/bolsas.py (Nissan: a Yahoo le
            ult = (ult[0], n)                                                          # faltan los pagos de 2015 en adelante del ADR)
        elif len([1 for d, q in comunes if (h - d).days < 3650]) >= 4 or not n or (h - ult[0]).days > 1825 or abs(ult[1] / n - 1) > 0.05:
            return pagos
        r, desde = ult[1], (h - _dt.timedelta(days=3650)).isoformat()
    desde = min(desde, y[-1][0])
    libres = [p for p in y if p[0] not in usados]
    out = [[f, m] for f, m in y]
    for d, m in sorted(faltan):
        # el mismo pago con otra fecha: el ADR de HDFC corta el dividendo hasta 3 meses después que Bombay
        if any(0 < (_f(f) - d).days <= 100 and abs(v / (m * r) - 1) <= 0.25 for f, v in libres):
            continue
        if any(abs((_f(f) - d).days) <= 25 and abs(v / (m * r) - 1) <= 0.25 for f, v in y):      # ya está (la bolsa de origen lo trae dos veces)
            continue
        if d.isoformat() >= desde and _parecido(m * r, d.isoformat(), y):
            out.append([d.isoformat(), round(m * r, 5)])
    return sorted(out)


def sin_repetidos(ticker, pagos, datos=None, locales=None, hoy=None):
    """Saca los pagos que Yahoo anota de más: el mismo pago dos veces (HDFC 2023, con la fecha de Bombay y con la del ADR; Hecla junio de 2023) o lo
    que no es un dividendo (el derecho de suscripción de National Grid de 2024, la escisión de América Móvil de 2022). Un pago se saca solo si no
    está en Stock Analysis y, además, tampoco le corresponde ninguno de la bolsa de origen (o, sin bolsa de origen, si repite a otro cercano)."""
    sa = por_fecha(ticker, datos, None, hoy)
    if not sa or not pagos:
        return pagos
    y = sorted([str(f)[:10], float(m)] for f, m in pagos if m)
    desde, libres_sa, en_sa = min(sa), sorted(sa), set()
    for ex in libres_sa:
        cerca = [p for p in y if abs((_f(p[0]) - _f(ex)).days) <= DIAS and p[0] not in en_sa]
        if cerca:
            en_sa.add(min(cerca, key=lambda q: abs((_f(q[0]) - _f(ex)).days))[0])
    x = (locales if locales is not None else _historico("dividendos_locales.json").get("datos") or {}).get(ticker) or {}
    loc = sorted(str(f)[:10] for f, m in x.get("pagos") or [] if m) if x.get("ok") else []
    de_loc = set()
    for f in loc:                                                   # cada pago de la bolsa de origen se queda con uno en dólares
        cerca = [p for p in y if abs((_f(p[0]) - _f(f)).days) <= 10 and p[0] not in de_loc]
        mejor = min(cerca, key=lambda q: abs((_f(q[0]) - _f(f)).days)) if cerca else None
        if mejor is None or (mejor[0] not in en_sa and mejor[0] >= desde):
            # HDFC: el ADR corta el dividendo hasta 3 meses después; vale el que figura en Stock Analysis, si no es el de otro pago
            otros = [p for p in y if 0 < (_f(p[0]) - _f(f)).days <= 100 and p[0] in en_sa and p[0] not in de_loc
                     and not any(g != f and abs((_f(p[0]) - _f(g)).days) <= 12 for g in loc)]
            mejor = min(otros, key=lambda q: _f(q[0])) if otros else mejor
        if mejor:
            de_loc.add(mejor[0])
    dias = sorted((_f(b_) - _f(a_)).days for a_, b_ in zip(libres_sa, libres_sa[1:]))
    mensual = bool(dias) and _median(dias) < 45

    def repite(p, tope):
        return any(q[0] != p[0] and abs((_f(q[0]) - _f(p[0])).days) <= tope and abs(q[1] / p[1] - 1) <= 0.08 for q in y)
    out = []
    for p in y:
        if p[0] in en_sa or mensual:
            out.append(p)
        elif loc and p[0] >= loc[0] and p[0] not in de_loc and (p[0] >= desde or (p[0] >= VIEJOS and repite(p, 100))):
            continue
        elif not loc and p[0] >= desde and repite(p, 45):
            continue
        else:
            out.append(p)
    return out


def completos(ticker, pagos, hoy=None):
    """Los pagos de Yahoo en dólares sin los repetidos y con todo lo que le falta: primero Stock Analysis, después la bolsa de origen."""
    return completar_local(ticker, completar(ticker, sin_repetidos(ticker, pagos, hoy=hoy), hoy=hoy), hoy=hoy)


def archivar(nuevos, hoy=None, ruta=None):
    """Suma `nuevos` ({ticker: [[ex, monto, pago], …]}) al archivo sin borrar lo guardado. Un pago que ya está se actualiza."""
    hoy = str(hoy or _dt.date.today().isoformat())[:10]
    d = dict(cargar(ruta))
    for t, ps in nuevos.items():
        if not ps:
            continue
        desde = min(p[0] for p in ps)
        viejos = [p for p in (d.get(t) or {}).get("pagos") or [] if p[0] < desde]       # la página trae los últimos ~20: lo anterior queda
        d[t] = {"act": hoy, "pagos": viejos + sorted([p[0], p[1], p[2] if len(p) > 2 else None, hoy] for p in ps)}
    r = ruta or RUTA
    with open(r + ".tmp", "w", encoding="utf-8") as f:
        _json.dump({"fecha": hoy, "datos": d}, f, ensure_ascii=False, separators=(",", ":"))
    _os.replace(r + ".tmp", r)
    _CACHE.pop(r, None)
    return d


_MESES = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def leer_pagina(html, ticker=None):
    """[[fecha ex-dividendo, monto, fecha de pago], …] de la página de dividendos de Stock Analysis; None si no está la tabla. Las de otra bolsa
    (data/bolsas.py) vienen en su moneda y se pasan a dólares con el tipo de cambio de la fecha de corte."""
    import re
    from bs4 import BeautifulSoup
    from data import bolsas
    otra = bolsas.es(ticker)

    def fecha(x):
        m = re.match(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", (x or "").strip())
        return f"{m[3]}-{_MESES[m[1]]:02d}-{int(m[2]):02d}" if m and m[1] in _MESES else None
    for tb in BeautifulSoup(html or "", "html.parser").find_all("table"):
        filas = [[c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])] for tr in tb.find_all("tr")]
        if not filas or not any("Cash" in c for c in filas[0]):
            continue
        i = next(k for k, c in enumerate(filas[0]) if "Cash" in c)
        out = []
        for f in filas[1:]:
            ex = fecha(f[0]) if f else None
            if otra:
                v = bolsas.sa_a_dolares(ticker, bolsas.monto(f[i]) if len(f) > i else None, ex, por_accion=True) if ex else None
                if v:
                    out.append([ex, round(v, 6), fecha(f[-1])])
                continue
            m = re.search(r"\$\s*([\d.,]+)", f[i]) if len(f) > i else None
            if m and ex:
                out.append([ex, float(m[1].replace(",", "")), fecha(f[-1])])
        return out
    return None
