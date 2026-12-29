"""
Limpieza de lo extraordinario (Guille, 22/12/2026: «limpieza de lo extraordinario, todo OK»).

La misma regla que el resultado operativo del EBITDA (E1, 19/12/2026), llevada a la ganancia del P/E: en un período (12 meses o año fiscal) en que la
ganancia informada se aleja más de 25 % de la ganancia sin lo que pasa una sola vez (ventas de activos, pérdidas de valor, juicios, reestructuraciones,
inversiones), ese período va con la limpia. Los períodos sin extraordinarios quedan con el dato de siempre. Igual en el dato de hoy y en los años de la
mediana. En el EV/EBITDA, lo mismo con el resultado operativo de Stock Analysis (sin cargos) cuando el que usa la app se aleja más de 25 %.

- Ganancia limpia = «EBT Excluding Unusual Items» (Stock Analysis) × (1 − tasa de impuestos habitual de la empresa) + minoritarios − preferidas.
  Tasa habitual = mediana de sus tasas de cada período (entre 0 y 85 %, por las petroleras noruegas y británicas); con menos de 2, 21 %.
- P/E limpio = capitalización del período (Stock Analysis) ÷ ganancia limpia. Pérdida limpia = sin P/E ese período.
- La empresa que acaba de cerrar su año no trae columna de 12 meses: hoy = su último año fiscal.
- Resultado operativo negativo con ganancia positiva: sin P/E ese período (el negocio pierde; la ganancia viene de otra cosa). Guille 22/12/2026.
- P/FCF: no se limpia (Stock Analysis no separa lo extraordinario de la caja).
- No se toca lo que decidió Guille a mano para ese múltiplo (promedio, mediana, corregir en data/revision_e2.json), las escisiones en etapa 2 ni NO_LIMPIAR.

Datos: data/limpieza_sa.json (lo renueva generar_cache.py; si una página no responde queda el último dato bueno).
La fila guarda lo de antes en fila["limpieza"][métrica] = {"hoy", "mediana", "anios_n", "periodos"}: aplicar dos veces da lo mismo.
"""
import datetime as _dt
import json
import os
import re
import statistics as _st
import time

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "limpieza_sa.json")
UMBRAL = 0.25
TASA_RESPALDO, TASA_MAX = 0.21, 0.85
MIN_ANIOS, ULTIMOS = 3, 5
VAIVEN, MIN_VAIVEN = 0.03, 4      # aviso de ganancia que cambia mucho de un año a otro: 3 % del valor en bolsa por año, con 4 ejercicios o más
NO_LIMPIAR = {"TCOM": "Stock Analysis reparte la ganancia de sus inversiones en dos renglones y la limpia da pérdida (Guille, 22/12/2026)"}
# Errores de Stock Analysis confirmados contra el informe oficial: {empresa: {período: {fila: (lo que trae mal, lo que va)}}}. Si la página cambia y ya no trae
# el número malo, vale el de ella.
# J&J 2023 (28/12/2026): puso el juicio del talco como ganancia de 11.500 millones; fue una pérdida de 7.152 (comunicado del 23/01/2024, «Litigation related»). Su propia
# cuenta con la cifra oficial: 15.062 antes de impuestos + 798 reestructuraciones − 117 ventas de activos + 1.295 pérdidas de valor + 7.152 juicios = 24.190 (decía 5.851,
# con un resultado operativo de 23.664). El P/E de 2023 salía 74,5.
CORREGIDO = {"JNJ": {"2023": {"EBT Excluding Unusual Items": (5851.0, 24190.0)}}}
FILAS_INC = ("Revenue", "Operating Income", "EBT Excluding Unusual Items", "Pretax Income", "Income Tax Expense", "Minority Interest in Earnings",
             "Preferred Dividends & Other Adjustments", "Net Income to Common", "Net Income", "Gross Margin", "Revenue Growth")
FILAS_RAT = ("PE Ratio", "PS Ratio", "EV/Sales Ratio")
SIN_EXTRA = ("Revenue", "Operating Income", "Net Income to Common", "Net Income")      # lo que se guarda de las que no informan extraordinarios


# ------------------------------------------------------------------------------------------------------------------------- lectura
def _num(x):
    if x is None:
        return None
    try:
        v = float(str(x).replace(",", "").replace("%", "").strip())
    except ValueError:
        return None
    return v if v == v else None


def _periodo(c):
    """«TTM» / «Current» → «hoy»; «FY 2025» → «2025»; el resto, None."""
    c = str(c).strip()
    if c in ("TTM", "Current"):
        return "hoy"
    m = re.match(r"FY\s*(20\d\d)", c)
    return m.group(1) if m else None


def _tablas(html_pagina):
    import html as _h
    out = {}
    for tb in re.findall(r"<table.*?</table>", html_pagina or "", re.S):
        filas = [[re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<t[hd].*?</t[hd]>", tr, re.S)]
                 for tr in re.findall(r"<tr.*?</tr>", tb, re.S)]
        filas = [f for f in filas if f]
        if filas:
            for f in filas[1:]:
                out.setdefault(f[0], dict(zip(filas[0][1:], f[1:])))
    return out


def compacto(inc, rat):
    """{"inc": {fila: {"hoy": v, "2025": v}}, "rat": {...}} con solo las filas que usa la cuenta. None si falta la fila principal."""
    def corto(tabla, filas):
        o = {}
        for f in filas:
            d = {_periodo(c): _num(v) for c, v in (tabla.get(f) or {}).items() if _periodo(c)}
            if any(v is not None for v in d.values()):
                o[f] = d
        return o
    a, b = corto(inc or {}, FILAS_INC), corto(rat or {}, FILAS_RAT)
    if not a.get("EBT Excluding Unusual Items"):      # sin la fila: la empresa no tuvo extraordinarios (AAPL, NFLX) o la página no respondió
        # 25/12/2026 (Anthropic): «sin» guarda igual las filas que dicen si pierde dinero (antes no quedaba nada y la app no se enteraba)
        return {"inc": {}, "rat": {}, "sin": {f: a[f] for f in SIN_EXTRA if a.get(f)}} if a.get("Revenue") else None
    anios = sorted(k for k in a["EBT Excluding Unusual Items"] if k != "hoy")
    if "hoy" not in a["EBT Excluding Unusual Items"] and anios:        # cerró el año hace poco: hoy = último año fiscal
        for d in a.values():
            if d.get(anios[-1]) is not None:
                d["hoy"] = d[anios[-1]]
    c = {"inc": a, "rat": b}
    return c


def per_adelantado(rat):
    """{"hoy", "2025", …}: el P/E con la ganancia que esperaban los analistas en cada cierre (fila «Forward PE»), para la segunda opinión (data/adelantado.py)."""
    d = {_periodo(c): _num(v) for c, v in ((rat or {}).get("Forward PE") or {}).items() if _periodo(c)}
    return {k: v for k, v in d.items() if v}


def capitalizaciones(rat):
    """{cierre del año fiscal (y «hoy»): dólares} de la fila «Market Capitalization» (data/capitalizacion.py)."""
    o = {}
    for c, v in ((rat or {}).get("Market Capitalization") or {}).items():
        m, n = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4})\s*$", str(((rat or {}).get("Period Ending") or {}).get(c) or "")), _num(v)
        if str(c).strip() == "Current" and n:
            o["hoy"] = n * 1e6
        elif str(c).startswith("FY") and m and n:
            o[_dt.datetime.strptime(m[1], "%b %d, %Y").date().isoformat()] = n * 1e6
    return o


def _moneda(h):
    from data import stockanalysis as SA
    m = SA._MONEDA_SA.search(str(h or ""))
    return m.group(1) if m else None


def bajar(ticker, session=None):
    from data import stockanalysis as SA
    base = f"https://stockanalysis.com/stocks/{ticker.lower().replace('-', '.')}/financials/"
    pags, mon = [], None
    for p in ("income-statement/", "ratios/"):
        time.sleep(SA.REQUEST_DELAY)
        h = SA._fetch_html(base + p, session)
        mon = mon or _moneda(h)
        pags.append(_tablas(h))
    c = compacto(*pags)
    if c is not None:
        from data import bolsas
        c["cap"] = {k: v for k, v in ((k, bolsas.sa_a_dolares(ticker, v, None if k == "hoy" else k)) for k, v in capitalizaciones(pags[1]).items()) if v}
        c["mon"] = mon or "USD"                       # 24/12/2026: la moneda en que Stock Analysis publica (Petrobras presenta en dólares y acá está en reales)
        c["pea"] = per_adelantado(pags[1])
    return c


def corregir(ticker, x):
    """Aplica CORREGIDO a lo bajado de una empresa (dos veces da lo mismo)."""
    for per, filas in CORREGIDO.get(ticker, {}).items():
        for f, (mal, va) in filas.items():
            d = ((x or {}).get("inc") or {}).get(f) or {}
            if d.get(per) == mal:
                d[per] = va
    return x


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"datos": {}}


def renovar(tickers, fecha, ruta=None, session=None, bajar_uno=bajar, dias=0):
    """Baja lo de cada empresa y guarda el archivo; la que no responde conserva su último dato bueno. Las que se bajaron hace menos de `dias` días no
    se vuelven a pedir. Devuelve (bajadas, sin respuesta)."""
    import datetime as _dt
    d = leer(ruta)
    datos, bien, mal = d.setdefault("datos", {}), [], []
    for t in tickers:
        f = (datos.get(t) or {}).get("fecha")
        if f and dias and (_dt.date.fromisoformat(fecha) - _dt.date.fromisoformat(f)).days < dias:
            continue
        try:
            x = bajar_uno(t, session)
        except Exception:  # noqa: BLE001
            x = None
        if x:
            x["fecha"] = fecha
            datos[t] = corregir(t, x)
            bien.append(t)
        else:
            mal.append(t)
            if len(mal) >= 15 and not bien:       # Stock Analysis no responde: queda todo lo anterior
                break
    if bien:
        d["_leeme"] = "Datos de Stock Analysis para la limpieza de lo extraordinario (data/limpieza.py)."
        tmp = (ruta or RUTA) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, ruta or RUTA)
    return bien, mal


# ------------------------------------------------------------------------------------------------------------------------- la cuenta
def tasa(x):
    pt, tx = x["inc"].get("Pretax Income") or {}, x["inc"].get("Income Tax Expense") or {}
    v = [tx[c] / a for c, a in pt.items() if a and a > 0 and tx.get(c) is not None and 0 <= tx[c] / a <= TASA_MAX]
    return _st.median(v) if len(v) >= 2 else TASA_RESPALDO


def ganancias(x):
    """{período: (informada, limpia)} en millones de la moneda de los estados."""
    i, k = x["inc"], tasa(x)
    n = i.get("Net Income to Common") or i.get("Net Income") or {}
    mi, pf = i.get("Minority Interest in Earnings") or {}, i.get("Preferred Dividends & Other Adjustments") or {}
    return {c: (n.get(c), v * (1 - k) + (mi.get(c) or 0) - (pf.get(c) or 0))
            for c, v in i["EBT Excluding Unusual Items"].items() if v is not None}


def pierde(x, con_limpia=True):
    """True si la empresa pierde dinero hoy: resultado operativo negativo o ganancia de 12 meses negativa sin lo extraordinario. None sin datos."""
    if x and not x.get("inc") and x.get("sin"):           # Stock Analysis no le informa extraordinarios: la ganancia informada es la que vale
        s = x["sin"]
        v = [(s.get("Operating Income") or {}).get("hoy"), (s.get("Net Income to Common") or s.get("Net Income") or {}).get("hoy")]
        return any(n < 0 for n in v if n is not None) if any(n is not None for n in v) else None
    if not (x and x.get("inc")):
        return None
    op, g = (x["inc"].get("Operating Income") or {}).get("hoy"), ganancias(x).get("hoy")
    g = g[1 if con_limpia else 0] if g else None          # TCOM: la limpia no sirve, va la informada
    return bool((op is not None and op < 0) or (g is not None and g < 0))


def _las_del_pe(x, con_limpia=True):
    """{período: ganancia} con la que se hace el P/E: la informada, o la limpia cuando se aleja más de 25 %."""
    x = x or {}
    if (x.get("inc") or {}).get("EBT Excluding Unusual Items"):
        return {k: (b if con_limpia and b is not None and se_aleja(a, b) else a) for k, (a, b) in ganancias(x).items()}
    s = x.get("sin") or {}
    return dict(s.get("Net Income to Common") or s.get("Net Income") or {})


def ganancia_contra_normal(x, con_limpia=True):
    """Ganancia de 12 meses ÷ la de un año normal suyo (mediana de los años con ganancia entre los 5 últimos: los que forman su P/E histórico), sin lo extraordinario
    cuando lo informado se aleja, como el P/E. None si hoy pierde o si no llega a 3 años con ganancia. Guille, 28/12/2026: la leyenda «ganancia muy baja que amplifica
    artificialmente el múltiplo» va en todas las que tengan ese problema (`ficha._ganancia_baja`)."""
    g = _las_del_pe(x, con_limpia)
    ys = [g[k] for k in sorted((k for k in g if k != "hoy"), reverse=True)[:ULTIMOS] if g[k] is not None and g[k] > 0]
    return round(g["hoy"] / _st.median(ys), 3) if (g.get("hoy") or 0) > 0 and len(ys) >= MIN_ANIOS else None


def vaiven(fila, x, filas=None, paquete=None, propias=None):
    """Cuánto cambia la ganancia de un año a otro: promedio de los cambios (sin signo) entre sus últimos 5 ejercicios ÷ su valor en bolsa. Desde `VAIVEN` (3 %) la ficha
    avisa que la valoración es menos confiable (`ficha.aviso_vaiven`). La ganancia es la misma con la que se hace el P/E. None: menos de 4 ejercicios, sin valor en bolsa, o
    un REIT (no se valora por su ganancia). Guille, 28/12/2026 («hacelo y pasame»); medición y bibliografía: auditoria/prueba_historica/LEEME.md y panel_9.py."""
    from data import cifras_empresa as CE, control_e2 as E2
    if "REITs" in (fila.get("grupo_valuacion"), fila.get("sector")):
        return None
    t, mc = fila.get("ticker"), _num(fila.get("market_cap"))
    propia = (propias if propias is not None else CE.leer()).get(t)
    if propia and fila.get("cifras_empresa") and len(propia["anios"]) >= MIN_VAIVEN:      # E.ON, Bayer, Berkshire…: la ganancia que publica la empresa, contra su propio valor en bolsa (misma moneda)
        g, hoy, pe = {k: a.get("neto") for k, a in propia["anios"].items()}, (propia.get("hoy") or {}).get("neto"), _num(fila.get("per_actual"))
        base = hoy * pe if hoy and pe and hoy > 0 else None
    else:
        g, usd = _las_del_pe(x, t not in NO_LIMPIAR), E2.usd_de_sa(fila, x, filas)
        base = mc / 1e6 / usd if mc and usd else None
        if not [k for k in g if k != "hoy"]:               # Stock Analysis no la trajo (Apple, Netflix…): la de los estados guardados
            r = ((paquete or {}).get("estados") or {}).get("resultados") or {}
            n = next((f[1] for f in r.get("filas") or [] if f[0] == "Resultado neto"), None) or []
            g = {str(a): v / 1e6 for a, v in zip(r.get("anios") or [], n) if not isinstance(a, str) and v is not None}
            usd = E2._usd_por_moneda(fila)
            base = mc / 1e6 / usd if mc and usd else None
    ys = [g[k] for k in sorted(k for k in g if k != "hoy")[-ULTIMOS:] if g[k] is not None]
    if len(ys) < MIN_VAIVEN or not base or base <= 0:
        return None
    return round(sum(abs(b - a) for a, b in zip(ys, ys[1:])) / (len(ys) - 1) / base, 4)


def se_aleja(informado, limpio, umbral=UMBRAL):
    if informado is None or limpio is None:
        return False
    return (informado > 0) != (limpio > 0) or abs(informado - limpio) > umbral * abs(limpio)


def _mediana(d):
    v = [d[k] for k in sorted((k for k in d if k != "hoy"), reverse=True)[:ULTIMOS] if d[k] and 0 < d[k] < 2000]
    return (_st.median(v), len(v)) if len(v) >= MIN_ANIOS else (None, len(v))


def _original(fila, metrica):
    """Lo que tenía la fila antes de la limpieza (si ya se había aplicado, lo guardado)."""
    g = (fila.get("limpieza") or {}).get(metrica) if isinstance(fila.get("limpieza"), dict) else None
    if g:
        return g["hoy"], g["mediana"], g["anios_n"], dict(g.get("historia") or {})
    h = (fila.get("historia_anual") or {}).get(metrica) if isinstance(fila.get("historia_anual"), dict) else None
    n = (fila.get("anios_historia") or {}).get(metrica) if isinstance(fila.get("anios_historia"), dict) else None
    return _num(fila.get(f"{metrica}_actual")), _num(fila.get(f"{metrica}_mediana")), n, {str(k): v for k, v in (h or {}).items()}


def _salida(nuevo, tocados, dato, med, n, propia):
    """(hoy, mediana, años, {año: múltiplo}, períodos limpiados, dato de abajo) o None si no hay nada extraordinario. Si lo extraordinario está
    solo en los 12 meses, la mediana queda la de siempre."""
    if not tocados:
        return None
    if tocados == ["hoy"]:
        anios, m, cuantos = propia, med, n
    else:
        anios = {k: y for k, y in nuevo.items() if k != "hoy"}
        m, cuantos = _mediana(nuevo)
    ult = [dato[k] for k in sorted((k for k in dato if k != "hoy" and dato[k] is not None), reverse=True)[:3]]
    prom = sum(ult) / 3 if len(ult) == 3 else None
    ttm = dato.get("hoy")
    abajo = {"ttm": ttm, "prom": prom, "mediana": sorted(ult)[1] if prom is not None else None,
             "dif": ttm / prom - 1 if (ttm is not None and prom and prom > 0) else None, "anios": []}
    return nuevo.get("hoy"), m, cuantos, anios, sorted(tocados, reverse=True), abajo


def al_dia(fila, x):
    """25/12/2026 (error corregido): cuánto se movió el valor en bolsa entre el día en que se bajó la limpieza (hasta 5 días antes, generar_cache.py) y el del precio de
    la fila. El P/E limpio «de hoy» se hacía con el valor viejo y la app lo tomaba como del día (Colgate: 25,3 y es 25,7; pasaba en unas 45). Con el P/E informado de los
    dos días, que es la cuenta más pareja; si no hay, con la capitalización, si no la contradice el precio ÷ ventas. 1 si no se puede medir."""
    rat, fu = x.get("rat") or {}, fila.get("fuentes") or {}
    v = lambda r: _num((rat.get(r) or {}).get("hoy"))                      # noqa: E731
    hoy, ps, cap = _original(fila, "per")[0], _num(fila.get("ps_actual")), _num((x.get("cap") or {}).get("hoy"))
    if hoy and v("PE Ratio") and str(fu.get("per", "")).startswith("Stock Analysis") and not fila.get("per_continuas") and not fila.get("fusion_registrada"):
        k = hoy / v("PE Ratio")
        return k if 0.7 <= k <= 1.43 else 1.0
    if _num(fila.get("market_cap")) and cap:
        k = fila["market_cap"] / cap
        b = ps / v("PS Ratio") if (ps and v("PS Ratio") and v("PS Ratio") >= 0.5) else None
        if 0.85 <= k <= 1.18 and (b is None or abs(k / b - 1) <= 0.06):
            return k
    return 1.0


def limpiar_per(fila, x):
    g, dia = ganancias(x), al_dia(fila, x)
    hoy, med, n, propia = _original(fila, "per")
    op = x["inc"].get("Operating Income") or {}
    pe, ps, v = x["rat"].get("PE Ratio") or {}, x["rat"].get("PS Ratio") or {}, x["inc"].get("Revenue") or {}
    base = dict(propia) if (propia and fila.get("per_continuas")) else {k: y for k, y in pe.items() if k != "hoy" and y}
    if hoy:
        base["hoy"] = hoy
    nuevo, tocados, dato = {}, [], {}
    for k in set(g) | set(base):
        inf, lim = g.get(k, (None, None))
        cap = pe[k] * inf if (pe.get(k) and inf and inf > 0) else (ps[k] * v[k] if (ps.get(k) and v.get(k)) else None)
        if k == "hoy" and cap:
            cap *= dia
        limpio = cap / lim if (cap and lim and lim > 0) else None
        raro = se_aleja(inf, lim)
        if raro and base.get(k) and lim and lim > 0 and not cap:
            raro = False                       # falta la capitalización de ese año: queda el dato de siempre
        if raro and fila.get("per_continuas") and base.get(k) and limpio and abs(limpio / base[k] - 1) <= UMBRAL:
            raro = False                       # la ganancia del negocio que sigue ya lo había limpiado
        if k == "hoy" and not raro and base.get(k) and not fila.get("per_continuas") and inf is not None and inf < 0:
            raro = True                        # pérdida, también sin lo extraordinario: sin P/E de hoy (Guille 21/12/2026)
        if op.get(k) is not None and op[k] < 0 and (base.get(k) or limpio):
            raro, limpio = True, None          # el negocio pierde y la ganancia viene de otra cosa: sin P/E (Guille 22/12/2026)
            # 24/12/2026 (error corregido): también si hoy no hay P/E informado y la limpieza lo «inventaba» (Mosaic: 179,8 con −24 millones de resultado operativo)
        if raro:
            tocados.append(k)
        dato[k] = lim if raro else inf
        y = limpio if raro else base.get(k)
        if y:
            nuevo[k] = round(y, 2)
    return _salida(nuevo, tocados, dato, med, n, propia)


def limpiar_ev(fila, x, paquete):
    from data import control_e2 as E2
    hoy, med, n, propia = _original(fila, "ev_ebitda")
    op, v = x["inc"].get("Operating Income") or {}, x["inc"].get("Revenue") or {}

    def ser(parte, f):
        a, b = E2.serie(paquete, parte, f)
        d = {str(k): y for k, y in b}
        d["hoy"] = a
        return d
    eb, da, vt = ser("resultados", "EBITDA"), ser("flujo", "Depreciación y amortización"), ser("resultados", "Ingresos")
    if not any(da.values()):
        da = ser("resultados", "Depreciación y amortización")
    base = {k: y for k, y in propia.items() if y}
    if hoy:
        base["hoy"] = hoy
    fx = E2._usd_por_moneda(fila) or 1.0
    nuevo, tocados, dato = dict(base), [], dict(eb)
    for k in op:
        ye = (_num(fila.get("ebitda_12m")) or eb.get("hoy")) if k == "hoy" else eb.get(k)
        if op[k] is None or not v.get(k) or da.get(k) is None or not vt.get(k) or ye is None:
            continue
        f = vt[k] / (v[k] * 1e6)                     # Stock Analysis (millones de su moneda) → moneda y unidad de los estados de la app
        limpio = op[k] * 1e6 * f + da[k]
        if not se_aleja(ye, limpio):
            continue
        ev = base[k] * ye if (base.get(k) and ye > 0) else None
        if ev is None and k == "hoy" and _num(fila.get("ev_sobre_cap")) and _num(fila.get("market_cap")):
            ev = fila["market_cap"] / (_num(fila.get("fusion_factor")) or 1) * fila["ev_sobre_cap"] / fx
        tocados.append(k)
        dato[k] = limpio
        nuevo.pop(k, None)
        if ev and limpio > 0 and ev / limpio <= 500:      # más de 500 no es creíble (RANGOS_PLAUSIBLES)
            nuevo[k] = round(ev / limpio, 3)
    return _salida(nuevo, tocados, dato, med, n, propia)


def _pesos(fila, sector_config):
    """Métricas del grupo de la empresa. Una fila recién bajada todavía no trae `grupo_valuacion`: va el grupo de pantalla (los que se dividen por
    dentro usan P/E en todas sus partes y EV/EBITDA en todas o en ninguna)."""
    from config.sectors import TICKER_TO_SECTOR
    for g in (fila.get("grupo_valuacion"), fila.get("sector"), TICKER_TO_SECTOR.get(fila.get("ticker"))):
        if isinstance(g, str) and g in sector_config:
            return sector_config[g]["metrics"]
    return {"per": 1.0}


def aplicar(filas, paquetes, sector_config, datos=None, registro=None, hoy=None):
    """Limpia el P/E y el EV/EBITDA de las filas (antes de las decisiones del control E2 y del puntaje). Devuelve {ticker: {métrica: períodos}}."""
    from data import control_e2 as E2
    datos = datos if datos is not None else (leer().get("datos") or {})
    registro = registro if registro is not None else E2.leer()
    from data import capitalizacion as CAP, cifras_empresa as CE, escisiones as ESC, negocios_vendidos as NV, reit as RT, valor_ventas as VV
    hecho, propias, vendidos, ffo = {}, CE.leer(), NV.leer(), RT.leer()
    for r in filas:
        CE.deshacer(r)
        RT.deshacer(r)
        NV.deshacer(r)
        CAP.deshacer(r)
        ESC.deshacer(r)
        t, x = r.get("ticker"), datos.get(r.get("ticker"))
        _pe, _av = CAP.per_de_hoy(r, x, filas)
        if _pe:
            if isinstance(r.get("limpieza"), dict) and r["limpieza"].get("per"):
                r["limpieza"]["per"]["hoy"] = _pe
            else:
                r["per_actual"] = _pe
            r["alertas_ev"] = list(r.get("alertas_ev") or []) + [_av]
        # REIT: su ganancia no mide la caja (depreciación de los edificios); no se marcan
        r["pierde_dinero"] = False if "REITs" in (r.get("grupo_valuacion"), r.get("sector")) else pierde(x, t not in NO_LIMPIAR)
        r["ventas_ev"] = VV.datos(r, x) if r["pierde_dinero"] else None
        # 25/12/2026 (Guille, Boeing): el negocio pierde (resultado operativo de 12 meses negativo). Lo usa engine: sin historia propia, por ventas
        _op = (((x or {}).get("inc") or (x or {}).get("sin") or {}).get("Operating Income") or {}).get("hoy")
        r["negocio_a_perdida"] = bool(r["pierde_dinero"] and _op is not None and _op < 0)
        w = _pesos(r, sector_config)
        for m, cuenta in (("per", lambda: limpiar_per(r, x)), ("ev_ebitda", lambda: limpiar_ev(r, x, (paquetes or {}).get(t)))):
            a, md, n, h = _original(r, m)
            previo = isinstance(r.get("limpieza"), dict) and r["limpieza"].pop(m, None)
            if previo:                                             # vuelve a lo de antes de limpiar y cuenta de nuevo
                r[f"{m}_actual"], r[f"{m}_mediana"] = a, md
                r["anios_historia"] = dict(r.get("anios_historia") or {}, **{m: n})
                if h or (r.get("historia_anual") or {}).get(m):
                    r["historia_anual"] = {k: y for k, y in dict(r.get("historia_anual") or {}, **{m: h}).items() if y}
            dec = E2.vigente(t, m, hoy, registro)
            op_hoy = ((x or {}).get("inc") or {}).get("Operating Income", {}).get("hoy")
            if m == "per" and w.get(m) and r.get("escision_etapa") == 2 and a and op_hoy is not None and op_hoy < 0:
                r["limpieza"] = dict(r.get("limpieza") or {}, per={"hoy": a, "mediana": md, "anios_n": n, "historia": h, "periodos": ["hoy"],
                                                                 "dato": None, "fuente": "resultado operativo negativo: sin P/E de hoy"})
                r["per_actual"] = None                     # escisión en etapa 2 (LAR): no se limpia, pero con el negocio en pérdida tampoco hay P/E
                hecho.setdefault(t, {})[m] = ["hoy"]
                continue
            if not (x and x.get("inc")) or not w.get(m) or t in NO_LIMPIAR or (dec and dec["decision"] in ("promedio", "mediana", "corregir")):
                continue
            z = cuenta()
            if z and r.get("escision_etapa") == 2:         # escisión en etapa 2 (WDC): se limpia solo el dato de hoy; se compara con la industria (Guille 23/12/2026)
                z = (z[0], md, n, h, ["hoy"], z[5]) if "hoy" in z[4] else None
            if not z:
                continue
            r.setdefault("limpieza", {}) if isinstance(r.get("limpieza"), dict) else r.update({"limpieza": {}})
            r["limpieza"][m] = {"hoy": a, "mediana": md, "anios_n": n, "historia": h, "periodos": z[4], "dato": z[5], "fuente": "Stock Analysis (sin extraordinarios)"}
            r[f"{m}_actual"], r[f"{m}_mediana"] = z[0], z[1]
            r["anios_historia"] = dict(r.get("anios_historia") or {}, **{m: z[2]})
            if z[3]:
                r["historia_anual"] = dict(r.get("historia_anual") or {}, **{m: z[3]})
            hecho.setdefault(t, {})[m] = z[4]
        ESC.ajustar(r)
        CAP.ajustar_hoy(r, x)
        NV.aplicar(r, vendidos)              # 28/12/2026: años viejos sin el negocio que después vendió (valor en bolsa y ganancia de la misma empresa)
        RT.aplicar(r, ffo)                   # 28/12/2026: P/FFO y P/AFFO con el precio de cada fecha y el FFO que publica la empresa
        CE.aplicar(r, empresas=propias)      # 25/12/2026 (E.ON): las cifras ajustadas que publica la empresa mandan sobre las contables
        r["ganancia_vs_normal"] = None if r.get("cifras_empresa") else ganancia_contra_normal(x, t not in NO_LIMPIAR)
        r["vaiven_ganancia"] = vaiven(r, x, filas, (paquetes or {}).get(t), propias)
    return hecho


def estados_limpios(ticker, estados, x=None):
    """(estados con la ganancia sin lo extraordinario, períodos tocados) para el Score de Seguridad del Dividendo. La misma regla de 25 %, medida con las
    dos cifras de Stock Analysis (informada contra limpia: así no se confunde con otra definición de ventas o de ganancia de los bancos) y llevada a
    la unidad de los estados de la app con su propio resultado neto. Resultado neto, ganancia por acción y operaciones continuas; las vendidas, 0."""
    import copy
    x = x if x is not None else (leer().get("datos") or {}).get(ticker)
    if not (x and x.get("inc")) or ticker in NO_LIMPIAR or not estados:
        return estados, []
    e = copy.deepcopy(estados)
    res = e.get("resultados") or {}
    filas = {f[0]: f[1] for f in res.get("filas") or []}
    neto, eps = filas.get("Resultado neto"), filas.get("Ganancia por acción (diluida)")
    cont, disc = filas.get("Resultado de operaciones continuas"), filas.get("Resultado de operaciones discontinuadas")
    g, tocados = ganancias(x), []
    for i, a in enumerate(res.get("anios") or []):
        p = "hoy" if isinstance(a, str) else str(a)
        inf, lim = g.get(p, (None, None))
        if not neto or neto[i] is None or not inf or not se_aleja(inf, lim):
            continue
        k = neto[i] / inf
        base = cont[i] if (cont and disc and cont[i] and disc[i] and abs(disc[i]) > 0.05 * abs(cont[i])) else neto[i]
        nuevo = lim * k
        if k <= 0 or not se_aleja(base, nuevo):          # la ganancia del negocio que sigue ya estaba limpia
            continue
        if eps and eps[i] is not None and base:
            eps[i] = eps[i] * nuevo / base
        neto[i] = nuevo
        if cont and cont[i] is not None:
            cont[i] = nuevo
        if disc and disc[i] is not None:
            disc[i] = 0
        tocados.append(p)
    return e, tocados
