"""
Datos extra de Yahoo Finance para las solapas de la pagina de una empresa (v1.2.52): grafico intradia (1D y 5D), dividendos, directivos, accionistas y
noticias. Todo se pide en el momento (la app lo guarda en memoria un rato), con tope de tiempo, y si Yahoo no responde devuelve None / {} / []: la pagina
dice "no disponible" y nunca se inventa un dato. Los analizadores (`analizar_*`) no tocan la red y se prueban con datos simulados.
"""
import time
import datetime as _dt
import math
import threading


def _con_tope(fn, timeout):
    res = {}

    def _run():
        try:
            res["v"] = fn()
        except Exception:  # noqa: BLE001
            res["v"] = None

    h = threading.Thread(target=_run, daemon=True)
    h.start()
    h.join(timeout)
    return res.get("v")


def _num(x):
    try:
        v = float(x)
        return v if v == v and abs(v) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _fecha(x):
    """Fecha desde un numero de Unix (segundos), un datetime o una fecha; None si no se puede."""
    try:
        if x is None:
            return None
        if isinstance(x, _dt.datetime):
            return x.date()
        if isinstance(x, _dt.date):
            return x
        v = float(x)
        return _dt.datetime.fromtimestamp(v, _dt.timezone.utc).date() if v > 0 else None
    except (TypeError, ValueError, OSError, OverflowError):
        return None


# --- grafico intradia -------------------------------------------------------------------------------------------------
def bajar_intradia(ticker, marco, timeout=12.0, obtener=None):
    """[(datetime, cierre)] del ultimo dia (1D, cada 5 minutos) o de los ultimos 5 dias (5D, cada 30 minutos); None si Yahoo no responde."""
    per, inter = ("1d", "5m") if marco == "1D" else ("5d", "30m")

    def _pedir():
        if obtener is not None:
            return obtener(ticker, per, inter)
        import yfinance as yf
        h = yf.Ticker(str(ticker)).history(period=per, interval=inter, auto_adjust=False)
        if h is None or h.empty or "Close" not in h:
            return None
        return [(i.to_pydatetime() if hasattr(i, "to_pydatetime") else i, c) for i, c in zip(h.index, h["Close"])]

    v = _con_tope(_pedir, timeout)
    if not v:
        return None
    pts = [(f, _num(c)) for f, c in v]
    pts = [(f, c) for f, c in pts if c and c > 0]
    return pts if len(pts) >= 2 else None


# --- dividendos -------------------------------------------------------------------------------------------------------
def trayectoria_dividendos(serie, hoy=None):
    """De los pagos historicos [(fecha, monto)] saca, por anio calendario: cuantos anios hace que paga, cuantos anios seguidos viene aumentando el total anual
    y el crecimiento anual compuesto (CAGR) a 1, 3, 5 y 10 anios, segun la historia que haya. El anio en curso y el primero (suelen estar incompletos) no entran
    en las cuentas de crecimiento. Devuelve {} si no hay datos."""
    from datetime import date
    hoy = hoy or date.today()
    tot = {}
    for f, m in (serie or []):
        f, m = _fecha(f), _num(m)
        if f and m and m > 0:
            tot[f.year] = tot.get(f.year, 0.0) + m
    if not tot:
        return {}
    primero = min(tot)
    completos = sorted(y for y in tot if primero < y < hoy.year)       # anios enteros (sin el primero ni el actual)
    # anios seguidos pagando, contando para atras desde el ultimo anio con pagos
    ultimo = max(tot)
    seguidos = 0
    y = ultimo
    while y in tot:
        seguidos += 1
        y -= 1
    d = {"primer_anio": primero, "anios_pagando": seguidos if ultimo >= hoy.year - 1 else 0, "anios_crece": 0, "cagr": {},
         "anuales": [(y, round(tot[y], 4)) for y in sorted(tot) if y < hoy.year][-20:]}
    ref = max((y for y in tot if y < hoy.year), default=None)          # ultimo anio completo: de ahi salen la frecuencia y los meses de pago
    if ref is not None:
        meses = sorted({_fecha(f).month for f, m in (serie or []) if _fecha(f) and _fecha(f).year == ref and _num(m) and _num(m) > 0})
        npag = sum(1 for f, m in (serie or []) if _fecha(f) and _fecha(f).year == ref and _num(m) and _num(m) > 0)
        d["pagos_anio"] = npag
        d["meses_pago"] = meses
    if not completos:
        return d
    fin = completos[-1]
    racha, y = 0, fin
    while y in tot and (y - 1) in tot and (y - 1) > primero and tot[y] > tot[y - 1] * 1.0005:
        racha += 1
        y -= 1
    # el primer anio con pagos no se compara (puede estar incompleto), asi que la racha cuenta aumentos entre anios completos
    d["anios_crece"] = racha
    for n in (1, 3, 5, 10):
        ini = fin - n
        if ini in tot and ini > primero and tot[ini] > 0 and tot[fin] > 0:
            d["cagr"][n] = (tot[fin] / tot[ini]) ** (1.0 / n) - 1
    d["anio_base"] = fin
    return d


def metricas_dividendo(info):
    """Del `info` de Yahoo: payout de ganancias (dividendos / ganancias), payout de flujo de caja libre (dividendos / FCF) y deuda neta / EBITDA.
    Cada una es None si Yahoo no trae lo necesario. Los payout son fracciones (0.47 = 47 %)."""
    info = info or {}
    tasa, acc = _num(info.get("dividendRate")), _num(info.get("sharesOutstanding"))
    eps = _num(info.get("trailingEps"))
    payout = _num(info.get("payoutRatio"))
    if payout is None and tasa and eps and eps > 0:
        payout = tasa / eps
    fcf = _num(info.get("freeCashflow"))
    payout_fcf = (tasa * acc) / fcf if (tasa and acc and fcf and fcf > 0) else None
    deuda, caja, ebitda = _num(info.get("totalDebt")), _num(info.get("totalCash")), _num(info.get("ebitda"))
    dn_ebitda = (deuda - (caja or 0.0)) / ebitda if (deuda is not None and ebitda and ebitda > 0) else None
    if payout is not None and payout < 0:
        payout = None
    return {"payout_eps": payout, "payout_fcf": payout_fcf, "deuda_neta_ebitda": dn_ebitda}


def analizar_dividendos(info, serie):
    """info: dict `info` de Yahoo; serie: [(fecha, monto)] de pagos pasados. Devuelve {'ex_fecha', 'pago_fecha', 'monto', 'tasa_anual', 'ultimos',
    'trayectoria'}. La fecha de pago y la ex-fecha son las ultimas que informa Yahoo: puede ser ya pasada si la empresa todavia no anuncio la siguiente."""
    info = info or {}
    ultimos = sorted(((_fecha(f), _num(m)) for f, m in (serie or [])), key=lambda x: (x[0] is None, x[0]), reverse=True)
    ultimos = [(f, m) for f, m in ultimos if f and m and m > 0]
    tray = trayectoria_dividendos(serie)
    ultimos = ultimos[:8]
    monto = _num(info.get("lastDividendValue")) or (ultimos[0][1] if ultimos else None)
    d = {"ex_fecha": _fecha(info.get("exDividendDate")), "pago_fecha": _fecha(info.get("dividendDate")), "monto": monto,
         "tasa_anual": _num(info.get("dividendRate")), "ultimos": ultimos, "trayectoria": tray, "metricas": metricas_dividendo(info)}
    return d if (d["monto"] or d["ex_fecha"] or d["tasa_anual"] or ultimos) else {}


def bajar_dividendos(ticker, timeout=12.0, obtener=None):
    def _pedir():
        if obtener is not None:
            return obtener(ticker)
        import yfinance as yf
        tk = yf.Ticker(str(ticker))
        info = tk.info or {}
        try:
            serie = [(i.date(), v) for i, v in tk.dividends.items()]
        except Exception:  # noqa: BLE001
            serie = []
        return info, serie

    v = _con_tope(_pedir, timeout)
    return analizar_dividendos(*v) if v else {}


# --- beta y fecha de resultados ---------------------------------------------------------------------------------------
def _ny_offset_horas(utc):
    """Diferencia (en horas) entre Nueva York y UTC en ese momento: -4 con horario de verano (2do domingo de marzo al 1ro de noviembre), -5 el resto. Sin depender de tzdata."""
    y = utc.year

    def domingo(mes, n):
        d = _dt.date(y, mes, 1)
        d += _dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
        return d
    ini = _dt.datetime.combine(domingo(3, 2), _dt.time(7))       # 2:00 hora local = 7:00 UTC
    fin = _dt.datetime.combine(domingo(11, 1), _dt.time(6))      # 2:00 hora local de verano = 6:00 UTC
    u = utc.replace(tzinfo=None)
    return -4 if ini <= u < fin else -5


def momento_resultados(ts):
    """'antes' / 'despues' de la apertura segun la hora (Nueva York) del numero de Unix que informa Yahoo; None si no se puede saber
    (hora de mediodia = Yahoo todavia no confirmo el horario). Antes: hasta las 10:00. Despues: desde las 16:00."""
    try:
        v = float(ts)
        if v <= 0:
            return None
        u = _dt.datetime.fromtimestamp(v, _dt.timezone.utc)
        h = u + _dt.timedelta(hours=_ny_offset_horas(u))
        hh = h.hour + h.minute / 60.0
        if hh < 10:
            return "antes"
        if hh >= 16:
            return "despues"
    except (TypeError, ValueError, OSError, OverflowError):
        pass
    return None


def analizar_agenda(info, calendario=None):
    """{'beta': float, 'resultados': (fecha, fecha_hasta o None)} con lo que Yahoo informe (info['beta'], calendario['Earnings Date'] o info['earningsTimestamp...']).
    Si Yahoo da un rango de fechas (aun no confirmada) se devuelven las dos. {} si no hay nada."""
    info = info or {}
    fechas = []
    cal = calendario if isinstance(calendario, dict) else {}
    ed = cal.get("Earnings Date")
    for f in (ed if isinstance(ed, (list, tuple)) else [ed]):
        f = _fecha(f)
        if f:
            fechas.append(f)
    if not fechas:
        for k in ("earningsTimestampStart", "earningsTimestamp", "earningsTimestampEnd"):
            f = _fecha(info.get(k))
            if f and f not in fechas:
                fechas.append(f)
    fechas = sorted(set(fechas))
    d = {}
    beta = _num(info.get("beta"))
    if beta is not None:
        d["beta"] = beta
    if fechas:
        d["resultados"] = (fechas[0], fechas[-1] if fechas[-1] != fechas[0] else None)
        # v1.2.71: antes o despues de la apertura (solo si Yahoo da un unico dia y una hora concreta)
        if len(fechas) == 1:
            for k in ("earningsTimestamp", "earningsTimestampStart"):
                m = momento_resultados(info.get(k))
                if m and _fecha(info.get(k)) in (fechas[0], fechas[0] - _dt.timedelta(days=1), fechas[0] + _dt.timedelta(days=1)):
                    d["momento"] = m
                    break
    return d


def bajar_agenda(ticker, timeout=12.0, obtener=None):
    def _pedir():
        if obtener is not None:
            return obtener(ticker)
        import yfinance as yf
        tk = yf.Ticker(str(ticker))
        info = tk.info or {}
        try:
            cal = tk.calendar
        except Exception:  # noqa: BLE001
            cal = None
        return info, cal

    v = _con_tope(_pedir, timeout)
    return analizar_agenda(*v) if v else {}


# --- directivos y accionistas -----------------------------------------------------------------------------------------
def analizar_gobierno(info, tenedores=None, mayores=None):
    """{'directivos': [{nombre, cargo, edad, pago}], 'insiders': %, 'instituciones': %, 'principales': [{nombre, pct}]} (los que Yahoo informe)."""
    info = info or {}
    dirs = []
    for o in (info.get("companyOfficers") or [])[:10]:
        nom = str(o.get("name") or "").strip()
        if nom:
            dirs.append({"nombre": nom, "cargo": str(o.get("title") or "").strip(), "edad": _num(o.get("age")), "pago": _num(o.get("totalPay"))})
    ins, inst = _num(info.get("heldPercentInsiders")), _num(info.get("heldPercentInstitutions"))
    princ = []
    for t in (tenedores or [])[:10]:
        nom = str(t.get("nombre") or "").strip()
        if nom:
            princ.append({"nombre": nom, "pct": _num(t.get("pct"))})
    d = {"directivos": dirs, "insiders": ins, "instituciones": inst, "principales": princ}
    return d if (dirs or ins is not None or inst is not None or princ) else {}


def bajar_gobierno(ticker, timeout=15.0, obtener=None):
    def _pedir():
        if obtener is not None:
            return obtener(ticker)
        import yfinance as yf
        tk = yf.Ticker(str(ticker))
        info = tk.info or {}
        ten = []
        try:
            h = tk.institutional_holders
            for _, r in h.iterrows():
                p = r.get("pctHeld", r.get("% Out"))
                ten.append({"nombre": r.get("Holder"), "pct": p})
        except Exception:  # noqa: BLE001
            pass
        return info, ten

    v = _con_tope(_pedir, timeout)
    return analizar_gobierno(*v) if v else {}


# --- noticias ---------------------------------------------------------------------------------------------------------
def analizar_noticias(crudo, maximo=8):
    """[{titulo, fuente, link, fecha}] desde lo que devuelve yfinance (formato viejo o nuevo); solo links http(s)."""
    out = []
    for n in crudo or []:
        c = n.get("content") if isinstance(n.get("content"), dict) else n
        tit = str(c.get("title") or "").strip()
        url = ""
        for k in ("canonicalUrl", "clickThroughUrl"):
            u = c.get(k)
            if isinstance(u, dict) and u.get("url"):
                url = str(u["url"])
                break
        url = url or str(c.get("link") or c.get("url") or "")
        if not tit or not url.startswith(("http://", "https://")):
            continue
        prov = c.get("provider")
        fuente = str(prov.get("displayName") if isinstance(prov, dict) else (c.get("publisher") or "")).strip()
        f = _fecha(c.get("providerPublishTime"))
        if f is None and c.get("pubDate"):
            try:
                f = _dt.date.fromisoformat(str(c["pubDate"])[:10])
            except ValueError:
                f = None
        out.append({"titulo": tit, "fuente": fuente, "link": url, "fecha": f})
    return out[:maximo]


def bajar_noticias(ticker, timeout=10.0, obtener=None):
    def _pedir():
        if obtener is not None:
            return obtener(ticker)
        import yfinance as yf
        return yf.Ticker(str(ticker)).news

    v = _con_tope(_pedir, timeout)
    return analizar_noticias(v) if v else []


# --- estados financieros ----------------------------------------------------------------------------------------------
# (rotulo en castellano, [claves de Yahoo en orden de preferencia], tipo) ; tipo: "m" = monto en moneda, "eps" = por accion, "n" = cantidad, "t" = total (negrita)
ESTADOS = {
    "resultados": ("income_stmt", [
        ("Ingresos", ["Total Revenue", "Operating Revenue"], "t"),
        ("Costo de ventas", ["Cost Of Revenue"], "m"),
        ("Utilidad bruta", ["Gross Profit"], "t"),
        ("Gastos operativos", ["Operating Expense", "Total Expenses"], "m"),
        ("Resultado operativo", ["Operating Income", "Total Operating Income As Reported"], "t"),
        ("Resultado operativo oficial", ["Total Operating Income As Reported"], "m"),   # v1.5.127: medición para la opción C del EBITDA (Guille 15/12), oculta
        ("EBITDA", ["EBITDA", "Normalized EBITDA"], "m"),
        ("Gasto por intereses", ["Interest Expense", "Interest Expense Non Operating"], "m"),
        ("Resultado antes de impuestos", ["Pretax Income"], "m"),
        ("Impuesto a las ganancias", ["Tax Provision"], "m"),
        ("Tasa de impuesto", ["Tax Rate For Calcs"], "pct"),
        ("Resultado neto", ["Net Income", "Net Income Common Stockholders"], "t"),
        ("Resultado de operaciones continuas", ["Net Income From Continuing Operation Net Minority Interest", "Net Income Continuous Operations"], "m"),   # v1.5.88: score de dividendos v1 (freno por pérdida)
        ("Resultado de operaciones discontinuadas", ["Net Income Discontinuous Operations"], "m"),   # Guille 21/12/2026 (opción 2): negocios vendidos o separados, oculta
        ("Resultado neto para accionistas comunes", ["Net Income Common Stockholders", "Diluted NI Availto Com Stockholders"], "m"),   # v1.5.127: control de la ganancia por acción (Guille 14/12)
        ("Ganancia por acción (diluida)", ["Diluted EPS"], "eps"),
        ("Acciones promedio (diluidas)", ["Diluted Average Shares"], "n")]),
    "balance": ("balance_sheet", [
        ("Caja e inversiones de corto plazo", ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"], "m"),
        ("Cuentas por cobrar", ["Accounts Receivable", "Receivables"], "m"),
        ("Inventarios", ["Inventory"], "m"),
        ("Activo corriente", ["Current Assets"], "t"),
        ("Propiedad, planta y equipo (neto)", ["Net PPE"], "m"),
        ("Plusvalía (goodwill)", ["Goodwill"], "m"),
        ("Activo total", ["Total Assets"], "t"),
        ("Pasivo corriente", ["Current Liabilities"], "t"),
        ("Deuda de corto plazo", ["Current Debt And Capital Lease Obligation", "Current Debt"], "m"),
        ("Deuda de largo plazo", ["Long Term Debt And Capital Lease Obligation", "Long Term Debt"], "m"),
        ("Deuda total", ["Total Debt"], "m"),
        ("Deuda neta", ["Net Debt"], "m"),
        ("Pasivo total", ["Total Liabilities Net Minority Interest"], "t"),
        ("Patrimonio neto", ["Stockholders Equity", "Common Stock Equity"], "t"),
        ("Ganancias retenidas", ["Retained Earnings"], "m"),           # score de dividendos v1 (no se muestran en la ficha)
        ("Acciones en tesorería", ["Treasury Stock"], "m"),
        ("Deuda por arrendamientos", ["Capital Lease Obligations"], "m"),   # v1.5.74: deuda financiera = deuda total − alquileres
        ("Participación minoritaria", ["Minority Interest"], "m"),   # v1.5.127 (Guille 15/12): EV con la fórmula completa, oculta
        ("Acciones preferidas", ["Preferred Stock Equity", "Preferred Stock"], "m"),   # v1.5.127 (Guille 15/12): EV con la fórmula completa, oculta
        ("Capital invertido (según Yahoo)", ["Invested Capital"], "m")]),
    "flujo": ("cashflow", [
        ("Flujo de efectivo operativo", ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], "t"),
        ("Inversión en activos fijos (CAPEX)", ["Capital Expenditure"], "m"),
        ("Flujo de efectivo libre", ["Free Cash Flow"], "t"),
        ("Flujo de efectivo de inversión", ["Investing Cash Flow"], "m"),
        ("Flujo de efectivo de financiamiento", ["Financing Cash Flow"], "m"),
        ("Recompra de acciones", ["Repurchase Of Capital Stock"], "m"),
        ("Dividendos pagados", ["Cash Dividends Paid", "Common Stock Dividend Paid"], "m"),
        ("Intereses pagados", ["Interest Paid Supplemental Data"], "m"),
        ("Depreciación y amortización", ["Depreciation And Amortization", "Depreciation Amortization Depletion"], "m")]),   # v1.5.118: EBITDA = resultado operativo + amortizaciones (score de dividendos 4.0)
}


_MARCA_TTM = "TTM|"
# v1.5.73 (Guille 17/11/2026, captura de Eli Lilly en Yahoo): en estas filas cada columna toma la primera clave de Yahoo que tenga dato (Yahoo a veces
# trae «Interest Expense» en unos años y «Interest Expense Non Operating» en otros: Eli Lilly). En el resto de las filas se sigue usando una sola clave
# para toda la fila (no mezclar definiciones entre años).
# v1.5.127 (Guille 16/12/2026, caso GOOGL): la depreciación también va celda por celda. Yahoo a veces manda «Depreciation And Amortization»
# con un solo año (GOOGL: solo 2022) y «Depreciation Amortization Depletion» completa; las dos dan el mismo número en 1.145 de 1.156 años.
POR_CELDA = {"Gasto por intereses", "Intereses pagados", "Depreciación y amortización"}
SUMA_PARCIAL = {"Net Income Discontinuous Operations"}


def _col_ttm(q, flujo):
    """Serie con la columna "ultimos 12 meses" armada con los trimestres de Yahoo (df `q`, columnas = fechas, la mas nueva primero).
    flujo=True (resultados y flujo de efectivo): suma de los 4 ultimos trimestres (promedio para acciones y tasas); flujo=False (balance): el ultimo trimestre.
    Devuelve (serie, fecha) o (None, None) si no hay trimestres suficientes (4 seguidos: entre 240 y 300 dias de punta a punta)."""
    try:
        cols = list(q.columns)
        if not cols or not hasattr(cols[0], "year"):
            return None, None
        if not flujo:
            return q.iloc[:, 0], cols[0]
        if len(cols) < 4 or not (240 <= (cols[0] - cols[3]).days <= 300):
            return None, None
        c4 = q.iloc[:, :4]
        res = c4.sum(axis=1, min_count=4)
        for r in [r for r in c4.index if str(r) in SUMA_PARCIAL]:   # Guille 21/12/2026: trimestre sin negocio vendido = vacío (= 0)
            res[r] = c4.loc[r].astype(float).sum(min_count=1)
        prom = [r for r in c4.index if str(r) in ("Diluted Average Shares", "Basic Average Shares", "Tax Rate For Calcs")]
        for r in prom:
            res[r] = c4.loc[r].astype(float).mean(skipna=False)
        return res, cols[0]
    except Exception:  # noqa: BLE001
        return None, None


def _CLAVES_POR_CELDA():
    return [k for _, filas in ESTADOS.values() for rot, claves, _t in filas if rot in POR_CELDA for k in claves]


def _ttm_yahoo(df):
    """v1.5.73: la columna de los ultimos 12 meses que arma Yahoo (tk.ttm_income_stmt / tk.ttm_cashflow) -> (serie, fecha) o (None, None)."""
    try:
        if df is None or df.empty:
            return None, None
        c = list(df.columns)[0]
        return (df.iloc[:, 0], c) if hasattr(c, "year") else (None, None)
    except Exception:  # noqa: BLE001
        return None, None


def _con_ttm(anual, trimestral, flujo, ttm_yahoo=None):
    """Copia del df anual con una columna "TTM|<fecha del ultimo trimestre>" al comienzo (si hay trimestres y son mas nuevos que el ultimo anio fiscal).
    v1.5.73: manda la suma de los 4 trimestres; donde falta (un trimestre sin dato), se usa el dato de 12 meses que publica Yahoo (ttm_yahoo), si es
    del mismo trimestre. Si no hay trimestres, se usa solo el de Yahoo."""
    try:
        if anual is None or (trimestral is None and ttm_yahoo is None):
            return anual
        serie, fecha = _col_ttm(trimestral, flujo) if trimestral is not None else (None, None)
        ty, fy = _ttm_yahoo(ttm_yahoo) if flujo else (None, None)
        if ty is not None:
            if serie is None:
                serie, fecha = ty, fy
            elif abs((fy - fecha).days) <= 20:
                serie = serie.combine_first(ty)
        if serie is None or (fecha - list(anual.columns)[0]).days < 30:
            return anual
        df = anual.copy()
        # filas de intereses que solo vienen en los trimestres o en el dato de 12 meses (otra clave de Yahoo): se agregan para la columna TTM
        # 22/12/2026 (Eni, error de lectura informado): lo mismo con el resultado de los negocios vendidos si la primera venta es de este año
        # (los años fiscales no traen la fila y se perdía: la ganancia de 12 meses quedaba con las discontinuadas adentro)
        extra = [k for k in dict.fromkeys(_CLAVES_POR_CELDA() + sorted(SUMA_PARCIAL)) if k in serie.index and k not in df.index]
        if extra:
            df = df.reindex(list(df.index) + extra)
        df.insert(0, _MARCA_TTM + fecha.strftime("%Y-%m-%d"), serie.reindex(df.index))
        return df
    except Exception:  # noqa: BLE001
        return anual


def _tabla_estado(df, filas, max_anios=4):
    """df de yfinance (filas = conceptos, columnas = fechas) -> {'anios': ['2026 (TTM)', 2025, 2024, ...], 'filas': [(rotulo, [valores], tipo)]}.
    Desde la v1.2.58 el mas nuevo va primero (a la izquierda); la columna TTM (ultimos 12 meses), si existe, va al comienzo."""
    try:
        todas = list(df.columns)
        ttm = [c for c in todas if isinstance(c, str) and c.startswith(_MARCA_TTM)]
        anuales = [c for c in todas if not (isinstance(c, str) and c.startswith(_MARCA_TTM))]
        anuales = sorted(anuales, key=lambda c: c, reverse=True)[:max_anios]
        cols = ttm[:1] + anuales
        etiquetas = [(f"{c[len(_MARCA_TTM):len(_MARCA_TTM) + 4]} (TTM)" if c in ttm else (c.year if hasattr(c, "year") else int(str(c)[:4]))) for c in cols]
    except Exception:  # noqa: BLE001
        return {}
    out, usadas = [], {}                                  # v1.5.127: qué fila de Yahoo se usó para cada rótulo (detector de reemplazos)
    for rot, claves, tipo in filas:
        if rot in POR_CELDA:
            presentes = [k for k in claves if k in df.index]
            vals = [next((v for v in (_num(df.loc[k][c]) for k in presentes) if v is not None), None) for c in cols]
            if any(v is not None for v in vals):
                out.append((rot, vals, tipo))
            continue
        for k in claves:
            if k in df.index:
                vals = [_num(df.loc[k][c]) for c in cols]
                if any(v is not None for v in vals):
                    out.append((rot, vals, tipo))
                    usadas[rot] = k
                    break
    return {"anios": etiquetas, "filas": out, "claves": usadas} if out else {}


def _ratio(a, b):
    return (a / b) if (a is not None and b not in (None, 0)) else None


def capital_invertido(cap, deuda, patrimonio):
    """v1.5.52: el capital invertido que informa Yahoo, salvo que venga roto. A veces la columna de 12 meses trae solo una parte (ASML: 1.963 millones,
    que es solo su deuda, contra 22.064 de patrimonio: daba un ROIC de 642%). Como el capital invertido es deuda + patrimonio, si con patrimonio
    positivo da menos del 90% del patrimonio, se usa deuda + patrimonio."""
    if patrimonio is not None and patrimonio > 0 and deuda is not None and (cap in (None, 0) or cap < 0.9 * patrimonio):
        return deuda + patrimonio
    return cap


def operativo_unico(est, familia=None):
    """Guille 22/12/2026 («ficha, ok»): la ficha muestra el mismo resultado operativo con el que se hace el EBITDA (ebitda_propio: el oficial, o el de
    Yahoo según la familia de la valuación y E1), así resultado operativo + depreciación = EBITDA, y rehace con él margen operativo y cobertura de
    intereses (el ROIC lo rehace reparar_roic). Devuelve una copia; los datos guardados no cambian (los usan el score y los controles)."""
    import copy
    from data import ev_ebitda as EV
    try:
        fam = familia or ((est or {}).get("fuentes") or {}).get("familia_ebitda")      # estados_completos no conserva `fuentes`
        t = (est or {}).get("resultados") or {}
        fof, fya = _fila_res(est, OFICIAL_ROT), _fila_res(est, "Resultado operativo")
        if fam not in ("oficial", "yahoo") or not fof or not fya:
            return est
        an = t["anios"]
        serie, _x, _r = EV.resultado_operativo(dict(zip(an, fya[1])), dict(zip(an, fof[1])), fam)
        nuevo = {a: (serie.get(a) if serie.get(a) is not None else y) for a, y in zip(an, fya[1])}
        if nuevo == dict(zip(an, fya[1])):
            return est
        e = copy.deepcopy(est)
        e["resultados"]["filas"] = [(f[0], [nuevo[a] for a in an], *f[2:]) if f[0] == "Resultado operativo" else f for f in e["resultados"]["filas"]]
        ing, inte = (dict(zip(an, (_fila_res(e, r) or [None, []])[1])) for r in ("Ingresos", "Gasto por intereses"))
        rat = e.get("ratios") or {}
        den = {"Margen operativo": ing, "Cobertura de intereses (resultado operativo / intereses)": {k: abs(v) if v is not None else None for k, v in inte.items()}}
        rat["filas"] = [(f[0], [(_ratio(nuevo.get(a), den[f[0]].get(a)) if _ratio(nuevo.get(a), den[f[0]].get(a)) is not None else v)
                                for a, v in zip(rat["anios"], f[1])], *f[2:]) if f[0] in den else f for f in rat.get("filas") or []]
        return e
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        return est


def reparar_roic(est):
    """Rehace la fila de ROIC de unos estados ya guardados (los de data/paquetes_yahoo.json se armaron antes de este arreglo). Devuelve una copia."""
    try:
        rat = (est or {}).get("ratios") or {}
        filas = rat.get("filas") or []
        rot = "Retorno sobre el capital invertido (ROIC)"
        if not any(f[0] == rot for f in filas):
            return est

        def serie(clave, r):
            t = est.get(clave) or {}
            for f in t.get("filas", []):
                if f[0] == r:
                    return dict(zip(t["anios"], f[1]))
            return {}
        ope, tasa, imp, ebt = (serie("resultados", x) for x in ("Resultado operativo", "Tasa de impuesto", "Impuesto a las ganancias", "Resultado antes de impuestos"))
        cap, deu, pat = (serie("balance", x) for x in ("Capital invertido (según Yahoo)", "Deuda total", "Patrimonio neto"))
        nuevos = []
        for a, viejo in zip(rat["anios"], next(f[1] for f in filas if f[0] == rot)):
            o, c, t = ope.get(a), capital_invertido(cap.get(a), deu.get(a), pat.get(a)), tasa.get(a)
            if t is None:
                t = _ratio(imp.get(a), ebt.get(a))
            if o is None or c in (None, 0) or t is None or not (0 <= t <= 0.6):
                nuevos.append(viejo)
            else:
                nuevos.append(o * (1 - t) / c)
        filas2 = [[f[0], nuevos, f[2]] if f[0] == rot else f for f in filas]
        return {**est, "ratios": {**rat, "filas": filas2}}
    except Exception:  # noqa: BLE001
        return est


_SEC_EV = None


def _sec_ev(ticker):
    """Datos de la SEC del EV/EBITDA (data/historico/ev_sec.json), leídos una sola vez por corrida."""
    global _SEC_EV
    if _SEC_EV is None:
        try:
            from data import ev_ebitda as EV
            _SEC_EV = EV.leer_sec() or {}
        except Exception:  # noqa: BLE001
            _SEC_EV = {}
    return _SEC_EV.get(str(ticker).upper()) if ticker else None


def familia_valuacion(dfs, ticker=None, hoy=None):
    """B1 (Guille 19/12/2026): la familia del resultado operativo (oficial / Yahoo) con la MISMA regla que la valuación (ev_ebitda.elegir_familia),
    para que la ficha, el score y el archivo usen el mismo EBITDA. -> (familia, motivo) o (None, None) si no hay estados."""
    try:
        from data import ev_ebitda as EV
        inc = (dfs or {}).get("income_stmt")
        if inc is None or getattr(inc, "empty", True):
            return None, None
        sec = _sec_ev(ticker)
        fam, motivo, _al = EV.elegir_familia(EV.familia(inc, sec), (dfs or {}).get("q_income_stmt"), inc, sec, hoy or _dt.date.today())
        return fam, motivo
    except Exception:  # noqa: BLE001
        return None, None


def analizar_estados(dfs, moneda=None, ticker=None):
    """dfs: {'income_stmt', 'balance_sheet', 'cashflow'} anuales y, si hay, 'q_income_stmt', 'q_balance_sheet', 'q_cashflow' (trimestrales, para la columna TTM).
    Devuelve {'moneda', 'resultados', 'balance', 'flujo', 'ratios'}: la columna TTM y los ultimos 4 anios fiscales (el mas nuevo primero); los ratios se
    calculan con esas cifras. {} si no hay nada."""
    d = {"moneda": moneda}
    dfs = dfs or {}
    for clave, (fuente, filas) in ESTADOS.items():
        df = dfs.get(fuente)
        if df is not None:
            df = _con_ttm(df, dfs.get("q_" + fuente), flujo=(fuente != "balance_sheet"), ttm_yahoo=dfs.get("t_" + fuente))
        t = _tabla_estado(df, filas) if df is not None else {}
        if t:
            cl = t.pop("claves", None)
            if cl:
                d.setdefault("claves", {})[clave] = cl
            d[clave] = t
    ingresos_desde_bruta(d, dfs.get("income_stmt"))       # v1.5.127
    fam, motivo = familia_valuacion(dfs, ticker)          # v1.5.127 (Guille 19/12, B1): la misma familia que la valuación
    if fam:
        d.setdefault("fuentes", {})["familia_motivo"] = motivo
    ebitda_propio(d, fam)                                 # v1.5.127 (Guille 14/12: «mismo EBITDA para todo»)
    fcf_coherente(d)                                      # v1.5.127: flujo libre = operativo − CAPEX de la misma columna (HON, DD)
    calcular_ratios(d)
    return d if len(d) > 1 else {}


# --- v1.5.127 (13/12/2026): ventas («Total Revenue») ---------------------------------------------------------------------------------------
# Diagnóstico del 13/12 (diagnostico_ventas.txt, yfinance 1.7.0): Yahoo ya no entrega la fila «Total Revenue» en ninguna empresa, solo
# «Operating Revenue», que en muchas es otra cosa (solo la línea principal: pasajes en las aerolíneas, autos en NIO; o las ventas brutas: Philip
# Morris con impuestos al tabaco, Visa antes de incentivos, Novo antes de descuentos). La utilidad bruta y el costo de ventas de Yahoo siguen
# saliendo de las ventas verdaderas: su suma da exacto el «Total Revenue» de la página de Yahoo (PM 2025 27.282 + 13.366 = 40.648; NIO 2025
# 11.916 + 75.572 = 87.488; Visa 2025 32.145 + 7.855 = 40.000; Delta 15.312 + 48.052 = 63.364; Altria 14.542 + 5.597 = 20.139; 12 meses de PM
# 29.220 + 13.918 = 43.138 = info['totalRevenue']). Donde no hay utilidad bruta (bancos, aseguradoras) queda lo de antes, con el control de ventas.
TOTAL_REVENUE = "Total Revenue"
FUENTE_ING_BRUTA = "Yahoo (utilidad bruta + costo de ventas; Yahoo no trae «Total Revenue»)"


def _fila_res(d, rot):
    t = d.get("resultados") or {}
    return next((f for f in t.get("filas") or [] if f[0] == rot), None)


def ingresos_desde_bruta(d, df_anual=None):
    """Si Yahoo no trae «Total Revenue», las ventas de cada columna = utilidad bruta + costo de ventas (las dos de Yahoo, misma columna).
    Marca la fuente solo donde cambia el número. Devuelve la lista de columnas cambiadas."""
    hechos = []
    try:
        if df_anual is not None and TOTAL_REVENUE in df_anual.index and df_anual.loc[TOTAL_REVENUE].notna().any():
            return hechos
    except Exception:  # noqa: BLE001
        pass
    t = d.get("resultados") or {}
    anios = t.get("anios") or []
    fb, fc = _fila_res(d, "Utilidad bruta"), _fila_res(d, "Costo de ventas")
    if not anios or fb is None or fc is None:
        return hechos
    for i, a in enumerate(anios):
        b, c = fb[1][i], fc[1][i]
        if b is None or c is None or c < 0 or b + c <= 0:
            continue
        v = b + c
        fi = _fila_res(d, "Ingresos")
        actual = fi[1][i] if fi is not None else None
        if actual is not None and abs(v / actual - 1) <= 0.001:
            continue
        _poner(d, "resultados", "Ingresos", a, v, FUENTE_ING_BRUTA + (f" (Operating Revenue daba {actual / 1e6:,.0f} millones)".replace(",", ".") if actual is not None else ""), "t")
        hechos.append(a)
    return hechos


FUENTE_EBITDA = "cuenta de la app: resultado operativo + depreciación y amortización (Guille 14/12/2026; oficial desde el 16/12/2026)"
OFICIAL_ROT = "Resultado operativo oficial"
DA_ROT = "Depreciación y amortización"


FUENTE_FCF = "cuenta de la app: flujo operativo − CAPEX de la misma columna (Yahoo traía otro período)"


def fcf_coherente(d):
    """v1.5.127 (error evidente, informado a Guille 15/12): en la columna de 12 meses Yahoo puede traer el flujo libre de otro período que el
    flujo operativo y el CAPEX de la misma columna (HON: libre 1.520 con operativo 1.947 − CAPEX 980 = 967, que es lo que da Stock Analysis).
    Si no cierra (más de 1 %), el flujo libre pasa a ser operativo − CAPEX de esa columna. Devuelve las columnas corregidas."""
    fl = d.get("flujo") or {}
    anios = fl.get("anios") or []
    filas = {f[0]: f[1] for f in fl.get("filas") or []}
    ocf, cap, fcf = filas.get("Flujo de efectivo operativo"), filas.get("Inversión en activos fijos (CAPEX)"), filas.get("Flujo de efectivo libre")
    hechos = []
    if not (ocf and cap and fcf):
        return hechos
    for i, a in enumerate(anios):
        o, c, f = ocf[i], cap[i], fcf[i]
        if o is None or c is None:
            continue
        v = o - abs(c)
        if f is None or abs(f - v) > 0.01 * max(abs(v), abs(f), 1):
            _poner(d, "flujo", "Flujo de efectivo libre", a, v, FUENTE_FCF, "t")
            hechos.append(a)
    return hechos


def ebitda_propio(d, familia=None):
    """v1.5.127 (Guille 14/12/2026: el EBITDA de la app = resultado operativo + depreciación y amortización, el mismo para todo).
    Yahoo ya no entrega la fila «EBITDA» (la librería solo trae «Normalized EBITDA», que además suma ingresos de afuera de la operación:
    Coca-Cola 2025, 18.483 contra 15.961). El «Operating Income» de Yahoo ya deja afuera los cargos extraordinarios de la operación
    (Coca-Cola 2025: 14.911 contra 13.762 «as reported»). Donde falta la depreciación queda lo de Yahoo, marcado. Devuelve las columnas hechas.
    Guille 16/12 (opción C): el resultado operativo OFICIAL si la empresa lo presenta; si no (3A), el de Yahoo.
    Guille 19/12 (B1): `familia` = la de la valuación (ev_ebitda.elegir_familia); sin ella, oficial si Yahoo lo trae en el último año fiscal.
    E1: en un período donde el oficial se aleja más de 25 % del de Yahoo (extraordinario), ese período va con Yahoo; en la familia Yahoo, si a
    Yahoo le falta un período, va el oficial. Lo que se aplicó queda en fuentes['alertas_ebitda']."""
    from data import ev_ebitda as EV
    hechos = []
    t = d.get("resultados") or {}
    anios = t.get("anios") or []
    fof, fya = _fila_res(d, OFICIAL_ROT), _fila_res(d, "Resultado operativo")
    if familia not in ("oficial", "yahoo"):
        ult = next((i for i, a in enumerate(anios) if not isinstance(a, str)), None)
        familia = "oficial" if (fof is not None and ult is not None and fof[1][ult] is not None) else "yahoo"
    fu = d.setdefault("fuentes", {})
    fu["familia_ebitda"] = familia
    fu.pop("alertas_ebitda", None)
    serie, extra, resp = EV.resultado_operativo(dict(zip(anios, fya[1])) if fya else {}, dict(zip(anios, fof[1])) if fof else {}, familia)
    al = []
    if extra:
        al.append("extraordinario en el resultado operativo oficial (más de 25 % contra Yahoo), esas columnas van con el de Yahoo: "
                  + EV.texto_extraordinarios(extra))
    if resp:
        al.append("Yahoo no trae su resultado operativo en " + ", ".join(str(a) for a in resp) + ": esas columnas van con el oficial")
    if al:
        fu["alertas_ebitda"] = al
    fl = d.get("flujo") or {}
    da = dict(zip(fl.get("anios") or [], next((f[1] for f in fl.get("filas") or [] if f[0] == DA_ROT), [])))
    if not serie:
        return hechos
    for i, a in enumerate(anios):
        op, dep = serie.get(a), da.get(a)
        if op is None:
            if familia == "oficial":
                fu.setdefault("EBITDA", {})[a] = "sin EBITDA: falta el resultado operativo oficial de esa columna"
            continue
        if dep is None:
            fe = _fila_res(d, "EBITDA")
            if fe is not None and fe[1][i] is not None:
                fu.setdefault("EBITDA", {})[a] = "Yahoo (Normalized EBITDA: falta la depreciación para la cuenta de la app)"
            continue
        nota = " — resultado operativo de Yahoo (extraordinario en el oficial)" if a in extra else \
            (" — resultado operativo oficial (Yahoo no trae el suyo)" if a in resp else "")
        _poner(d, "resultados", "EBITDA", a, op + abs(dep), FUENTE_EBITDA + nota, "m")
        hechos.append(a)
    if hechos:
        d.setdefault("claves", {}).setdefault("resultados", {})["EBITDA"] = "cuenta de la app"
    return hechos


def calcular_ratios(d):
    """Los ratios de la ficha con las cifras de los estados `d` (se recalculan si después se corrige una cifra, por ejemplo las ventas).
    v1.5.127: separado de analizar_estados."""
    d.pop("ratios", None)

    def serie(clave, rot):
        t = d.get(clave) or {}
        for r, vals, _ in t.get("filas", []):
            if r == rot:
                return dict(zip(t["anios"], vals))
        return {}
    ing, bru, ope, net = (serie("resultados", x) for x in ("Ingresos", "Utilidad bruta", "Resultado operativo", "Resultado neto"))
    imp, ebt, tasa = serie("resultados", "Impuesto a las ganancias"), serie("resultados", "Resultado antes de impuestos"), serie("resultados", "Tasa de impuesto")
    fcf, pat, deu, ac, pc, cap = (serie("flujo", "Flujo de efectivo libre"), serie("balance", "Patrimonio neto"), serie("balance", "Deuda total"),
                                  serie("balance", "Activo corriente"), serie("balance", "Pasivo corriente"), serie("balance", "Capital invertido (según Yahoo)"))
    etiquetas = []
    for t in (d.get("resultados"), d.get("balance"), d.get("flujo")):
        for a in (t or {}).get("anios", []):
            if a not in etiquetas:
                etiquetas.append(a)
    # mas nuevo primero: la columna TTM (texto) adelante y despues los anios de mayor a menor
    anios = sorted([a for a in etiquetas if isinstance(a, str)]) + sorted([a for a in etiquetas if not isinstance(a, str)], reverse=True)

    def roic(a):
        o, c = ope.get(a), capital_invertido(cap.get(a), deu.get(a), pat.get(a))
        t = tasa.get(a)
        if t is None:
            t = _ratio(imp.get(a), ebt.get(a))
        if o is None or c in (None, 0) or t is None or not (0 <= t <= 0.6):
            return None
        return o * (1 - t) / c
    rat = []
    for rot, num, den in (("Margen bruto", bru, ing), ("Margen operativo", ope, ing), ("Margen neto", net, ing), ("Margen de flujo de efectivo libre", fcf, ing),
                          ("Retorno sobre el patrimonio (ROE)", net, pat)):
        vals = [_ratio(num.get(a), den.get(a)) for a in anios]
        if any(v is not None for v in vals):
            rat.append((rot, vals, "pct"))
    vals = [roic(a) for a in anios]
    if any(v is not None for v in vals):
        rat.append(("Retorno sobre el capital invertido (ROIC)", vals, "pct"))
    for rot, num, den in (("Deuda total / Patrimonio", deu, pat), ("Liquidez corriente (activo / pasivo corriente)", ac, pc)):
        vals = [_ratio(num.get(a), den.get(a)) for a in anios]
        if any(v is not None for v in vals):
            rat.append((rot, vals, "x"))
    # v1.2.68: intereses y deuda (claves para el Analisis Fundamental). Solo se calculan si Yahoo trae las dos cifras de cada cociente.
    ebitda, intereses = serie("resultados", "EBITDA"), serie("resultados", "Gasto por intereses")
    deu_cp, deu_lp, deu_neta, caja = (serie("balance", "Deuda de corto plazo"), serie("balance", "Deuda de largo plazo"), serie("balance", "Deuda neta"),
                                      serie("balance", "Caja e inversiones de corto plazo"))
    abs_ = lambda dic: {k: (abs(v) if v is not None else None) for k, v in dic.items()}  # noqa: E731
    for rot, num, den in (("Cobertura de intereses (resultado operativo / intereses)", ope, abs_(intereses)), ("Deuda neta / EBITDA", deu_neta, ebitda),
                          ("Deuda de largo plazo / Patrimonio", deu_lp, pat), ("Caja / deuda de corto plazo", caja, deu_cp)):
        vals = [_ratio(num.get(a), den.get(a)) for a in anios]
        if any(v is not None for v in vals):
            rat.append((rot, vals, "x"))
    if rat:
        d["ratios"] = {"anios": anios, "filas": rat}
    return d


# --- v1.5.122 (Guille, 12/12/2026): ganancia por acción de 12 meses del resumen de Yahoo -----------------------------------------------------
# Desde el 08/12/2026 yfinance ya no trae «Diluted EPS» ni «Diluted Average Shares» en los estados. La de 12 meses sigue en el resumen (info:
# trailingEps), en dólares y por ADR: en las empresas que presentan en dólares coincide con la de los estados (KO 3,41/3,40, JPM, NVS y HSBC iguales).
# En las que presentan en otra moneda Yahoo la da convertida a dólares con un tipo de cambio que no informa (volverla a su moneda difiere 1 a 12 %):
# esas quedan para la decisión de Guille (orden de fuentes: Yahoo → SEC → Stock Analysis; lo que no cierra va a Stock Analysis).
EPS_ROT = "Ganancia por acción (diluida)"
FUENTE_EPS_RESUMEN = "Yahoo (resumen, trailingEps)"


def completar_eps_ttm(estados, info, forzar_usd=False):
    """Si los estados no traen la ganancia por acción de 12 meses, la toma de info['trailingEps'] (solo estados en dólares). Marca la fuente en
    estados['fuentes'][rótulo][columna]. Devuelve True si completó."""
    res = (estados or {}).get("resultados") or {}
    anios = res.get("anios") or []
    ttm = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)
    if ttm is None:
        return False
    eps = _num((info or {}).get("trailingEps"))
    if eps is None:
        eps = _num((info or {}).get("epsTrailingTwelveMonths"))
    mon = (info or {}).get("financialCurrency") or estados.get("moneda")
    if eps is None or (not forzar_usd and ((mon or "USD") != "USD" or (estados.get("moneda") or "USD") != "USD")):
        return False
    i = anios.index(ttm)
    filas = res.setdefault("filas", [])
    fila = next((f for f in filas if f[0] == EPS_ROT), None)
    if fila is not None:
        if fila[1][i] is not None:
            return False
        vals = list(fila[1])
        vals[i] = eps
        filas[filas.index(fila)] = (EPS_ROT, vals, "eps")
    else:
        vals = [None] * len(anios)
        vals[i] = eps
        orden = [r for r, _c, _t in ESTADOS["resultados"][1]]
        pos = next((k for k, f in enumerate(filas) if f[0] in orden and orden.index(f[0]) > orden.index(EPS_ROT)), len(filas))
        filas.insert(pos, (EPS_ROT, vals, "eps"))
    estados.setdefault("fuentes", {}).setdefault(EPS_ROT, {})[ttm] = FUENTE_EPS_RESUMEN
    return True


# Empresas que presentan en otra moneda (Guille, 12/12/2026: «si dale»): la de 12 meses sale de Stock Analysis, que la da por acción común y en la
# moneda de los estados; se pasa a la unidad de Yahoo (por ADR) multiplicando por las acciones de cada ADR. Las acciones por ADR se reconocen
# comparando con la de Yahoo en dólares por ADR (trailingEps) al tipo de cambio de hoy, y se toma la relación posible más cercana; si ninguna queda
# a menos de 15 % no se usa (no cierra).
ADR_POSIBLES = (1, 2, 3, 4, 5, 6, 8, 10, 20, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 10)   # las mismas de scoring/dividendo_v4.ADR_RELACIONES
TOLERANCIA_ADR = 0.15
FUENTE_EPS_SA = "Stock Analysis"


def acciones_por_adr(eps_usd_adr, eps_local_accion, usd_por_unidad):
    """Acciones comunes por ADR (de ADR_POSIBLES) o None si ninguna cierra a menos de TOLERANCIA_ADR."""
    if not (eps_usd_adr and eps_local_accion and usd_por_unidad) or eps_usd_adr <= 0 or eps_local_accion <= 0:
        return None
    k = eps_usd_adr / (eps_local_accion * usd_por_unidad)
    mejor = min(ADR_POSIBLES, key=lambda r: abs(math.log(k / r)))
    return mejor if abs(k / mejor - 1) <= TOLERANCIA_ADR else None


def _ttm_col(anios):
    return next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)


def _poner(estados, grupo, rot, col, valor, fuente, tipo):
    """Escribe una celda de los estados (crea la fila si no está, en su lugar) y marca su fuente en estados['fuentes'][rot][col]."""
    res = estados.setdefault(grupo, {})
    anios = res.get("anios") or []
    i = anios.index(col)
    filas = res.setdefault("filas", [])
    fila = next((f for f in filas if f[0] == rot), None)
    if fila is not None:
        vals = list(fila[1])
        vals[i] = valor
        filas[filas.index(fila)] = (rot, vals, fila[2] if len(fila) > 2 else tipo)
    else:
        vals = [None] * len(anios)
        vals[i] = valor
        orden = [r for r, _c, _t in ESTADOS[grupo][1]]
        pos = next((j for j, f in enumerate(filas) if f[0] in orden and rot in orden and orden.index(f[0]) > orden.index(rot)), len(filas))
        filas.insert(pos, (rot, vals, tipo))
    fu = estados.setdefault("fuentes", {}).setdefault(rot, {})
    if not isinstance(col, str):
        fu.pop(str(col), None)                            # v1.5.127: sin claves repetidas (texto y número) al guardar
    fu[col] = fuente


def _celda(estados, grupo, rot, col):
    res = (estados or {}).get(grupo) or {}
    anios = res.get("anios") or []
    fila = next((f for f in res.get("filas") or [] if f[0] == rot), None)
    return None if fila is None or col not in anios else fila[1][anios.index(col)]


def unidad_adr(ticker, pais=None):
    """v1.5.125: acciones por ADR para pasar lo de Stock Analysis (por acción común) a la unidad de Yahoo (por ADR).
    (n, origen) con la tabla fija data/adr_relaciones.json; empresas de EE.UU. = 1; de afuera sin tabla = (None, motivo)."""
    from data import adr as ADR
    n = ADR.relacion(ticker)
    if n:
        return n, "tabla de ADR"
    if not pais or pais == "United States":
        return 1.0, "empresa de EE.UU."
    return None, "no está en la tabla de ADR" + (" (pendiente de confirmar)" if ADR.pendiente(ticker) else "")


def _cierra(v_usd, eps_usd):
    return v_usd is not None and eps_usd not in (None, 0) and (v_usd > 0) == (eps_usd > 0) and abs(v_usd / eps_usd - 1) <= TOLERANCIA_ADR


def estados_en_dolares(estados, sa, usd_por_unidad):
    """v1.5.127: Yahoo rotula algunos estados en la moneda local pero las cifras están en dólares (VALE, PBR, EMBJ: dice BRL). Se reconoce
    comparando las ventas de Yahoo con las de Stock Analysis (que sí vienen en la moneda local): si Yahoo ≈ Stock Analysis × tipo de cambio y no
    ≈ Stock Analysis, las cifras de Yahoo están en dólares. VALE 2025: Yahoo 38.403 y Stock Analysis 213.595 reales × 0,18 = 38.400."""
    if not usd_por_unidad or not sa or (estados.get("moneda") or "USD") == "USD":
        return False
    ing = (sa.get("ingresos") or {}).get("anios") or {}
    for a in sorted((x for x in ing if isinstance(x, int)), reverse=True):
        y = _celda(estados, "resultados", "Ingresos", a)
        s = ing.get(a)
        if y and s and y > 0 and s > 0:
            return abs(y / (s * usd_por_unidad) - 1) <= 0.10 and abs(y / s - 1) > 0.5
    return False


def _sa_a_dolares(d, fx):
    """Multiplica por fx las cifras de un bloque de Stock Analysis {"ttm", "anios"} (o un dict de bloques)."""
    if not isinstance(d, dict):
        return d
    if "anios" in d or "ttm" in d:
        out = dict(d)
        out["anios"] = {a: (v * fx if v is not None else None) for a, v in (d.get("anios") or {}).items()}
        if d.get("ttm") is not None:
            out["ttm"] = d["ttm"] * fx
        return out
    return {k: _sa_a_dolares(v, fx) for k, v in d.items()}


# Decisiones de Guille del 21/12/2026 (ganancia por acción):
# - (a) BSBR: Stock Analysis ya da la ganancia por unit (= ADR): relación 1 para Stock Analysis (la tabla de 2 sigue para Yahoo y el score).
UNIDAD_SA_FIJA = {"BSBR": 1.0}
# - (d) ING y MUFG: la ganancia por acción con Yahoo (la norma que publica la empresa: NIIF-UE en ING, normas japonesas en MUFG); Stock
#   Analysis y la SEC usan la norma del informe para EE.UU. (NIIF-IASB / US GAAP). ING sin fuente anotada (pedido de Guille): se marca «Yahoo».
EPS_DE_YAHOO = {"ING", "MUFG"}
# - Regla del error grosero, opción A: antes de descartar la ganancia anual de Stock Analysis se consulta la SEC. SEC_EPS es una función
#   (ticker) -> {año: (ganancia por acción diluida, moneda)} que pone bajar_paquetes_yahoo.py (en la app queda en None: sin consulta).
SEC_EPS = None
EPS_SEC_TOLERANCIA = 0.05
# - BSBR (Guille 21/12/2026): el trailingEps de Yahoo viene por acción y el ADR tiene 2: para el CONTROL de los 12 meses se lo multiplica por 2
#   (el número que entra es el de Stock Analysis).
CONTROL_YAHOO_X = {"BSBR": 2.0}
# Error de lectura corregido (21/12/2026, OK de Guille): en BSBR cada unit (= 1 ADR) es 1 acción común + 1 preferida y el «resultado neto para
# accionistas comunes» de Yahoo deja afuera a las preferidas (la mitad). El control de la ganancia anual de Stock Analysis (por unit) se hace
# contra el resultado neto total ÷ units; si no, la daba como error grosero (3,42 contra 1,66) y descartaba los años.
NETO_TOTAL_POR_UNIT = {"BSBR"}


def unidad_sa(ticker, info, sa, usd_por_unidad, pais=None):
    """v1.5.127 (Guille 13/12: «PERFECTO»): acciones por ADR para pasar lo de Stock Analysis a la unidad de Yahoo. Algunas (BABA, BIDU, PDD, JD,
    KOF) Stock Analysis ya las da por ADR: si su número sin multiplicar cierra con la ganancia de Yahoo en dólares y multiplicado por la tabla no
    cierra, se usa 1. Devuelve (n, origen) como unidad_adr."""
    if str(ticker or "").upper() in UNIDAD_SA_FIJA:        # Guille 21/12/2026 (a)
        return UNIDAD_SA_FIJA[str(ticker).upper()], "Stock Analysis ya la da por unit = ADR (Guille 21/12/2026)"
    k, origen = unidad_adr(ticker, pais if pais is not None else (info or {}).get("country"))
    if k is None or k == 1:
        return k, origen
    eps_usd = _num((info or {}).get("trailingEps"))
    ttm = (sa or {}).get("ttm")
    if eps_usd is None or ttm is None or not usd_por_unidad:
        return k, origen
    if not _cierra(ttm * k * usd_por_unidad, eps_usd) and _cierra(ttm * usd_por_unidad, eps_usd):
        return 1.0, f"Stock Analysis ya la da por ADR (la tabla dice {k:g} acciones por ADR)"
    return k, origen


def completar_eps_ttm_sa(estados, info, sa, usd_por_unidad, ticker=None):
    """Si los estados están en otra moneda y no traen la ganancia de 12 meses, la completa con la de Stock Analysis (`sa` = fetch_eps_stockanalysis)
    × acciones por ADR. v1.5.125 (Guille 13/12): las acciones por ADR salen de la tabla fija; la cuenta con la ganancia de Yahoo en dólares queda
    como control y, si no cierra, no se usa y el motivo lleva los números. Devuelve (True, detalle) si completó, (False, motivo) si no."""
    res = (estados or {}).get("resultados") or {}
    anios = res.get("anios") or []
    ttm = _ttm_col(anios)
    mon = estados.get("moneda") or (info or {}).get("financialCurrency")
    if ttm is None or not mon or mon == "USD":
        return False, "sin columna de 12 meses o estados en dólares"
    if _celda(estados, "resultados", EPS_ROT, ttm) is not None:
        return False, "Yahoo ya la trae"
    if not sa or sa.get("ttm") is None:
        return False, "Stock Analysis no la trae" + (f" ({sa['error']})" if (sa or {}).get("error") else "")
    if sa.get("moneda") != mon:
        return False, f"moneda distinta: Stock Analysis {sa.get('moneda')}, Yahoo {mon}"
    eps_usd = _num((info or {}).get("trailingEps"))
    if ticker and str(ticker).upper() in EPS_DE_YAHOO and eps_usd is not None and usd_por_unidad:   # Guille 21/12/2026 (d)
        det = "Yahoo"
        _poner(estados, "resultados", EPS_ROT, ttm, eps_usd / usd_por_unidad, det, "eps")
        return True, det
    if ticker is None:                                    # sin ticker (pruebas viejas): la cuenta de antes
        k = (1.0 if eps_usd is None else None) if sa["ttm"] <= 0 else acciones_por_adr(eps_usd, sa["ttm"], usd_por_unidad)
        if k is None:
            return False, "no se pudo reconocer las acciones por ADR (no cierra)"
        origen = "cuenta"
    else:
        k, origen = unidad_sa(ticker, info, sa, usd_por_unidad, pais=(info or {}).get("country") or "extranjera")
        if k is None:
            return False, origen
        if eps_usd is not None:
            eps_usd = eps_usd * CONTROL_YAHOO_X.get(str(ticker).upper(), 1.0)   # Guille 21/12/2026 (BSBR)
        if eps_usd is not None and usd_por_unidad:
            v_usd = sa["ttm"] * k * usd_por_unidad
            if (v_usd > 0) != (eps_usd > 0):
                return False, (f"no cierra: Stock Analysis {sa['ttm']:g} {mon} por acción × {k:g} = {v_usd:.2f} dólares por ADR y Yahoo "
                               f"{eps_usd:g} dólares (uno es ganancia y el otro pérdida)")
            if eps_usd != 0 and abs(v_usd / eps_usd - 1) > TOLERANCIA_ADR:
                if max(abs(v_usd), abs(eps_usd)) / max(min(abs(v_usd), abs(eps_usd)), 1e-9) >= EPS_GROSERO:   # Guille 21/12/2026 (c)
                    det = (f"{FUENTE_EPS_SA} ({sa['ttm']:g} {mon} por acción × {k:g} acciones por ADR, {origen}; error grosero de Yahoo: "
                           f"{eps_usd:g} dólares contra {v_usd:.2f} de Stock Analysis)")
                    _poner(estados, "resultados", EPS_ROT, ttm, sa["ttm"] * k, det, "eps")
                    return True, det
                return False, (f"no cierra: Stock Analysis {sa['ttm']:g} {mon} por acción × {k:g} acciones por ADR × {usd_por_unidad:.6g} = "
                               f"{v_usd:.2f} dólares y Yahoo {eps_usd:g} dólares (diferencia {(v_usd / eps_usd - 1) * 100:+.0f} %)")
    det = f"{FUENTE_EPS_SA} ({sa['ttm']:g} {mon} por acción × {k:g} acciones por ADR, {origen})"
    _poner(estados, "resultados", EPS_ROT, ttm, sa["ttm"] * k, det, "eps")
    return True, det


ACC_ROT = "Acciones promedio (diluidas)"


EPS_TOLERANCIA_ABS = 0.05        # v1.5.127: centavos (ganancias chicas: −0,02 contra −0,02 redondeado no es una diferencia)
EPS_GROSERO = 2.0                 # v1.5.127: el doble o más = error de unidad o de moneda


def completar_por_accion_sa(estados, info, sa, ticker, usd_por_unidad=None):
    """v1.5.125 (Guille 13/12: «Tomarlas de Stock Analysis. SI»): Yahoo dejó de dar las acciones promedio diluidas y la ganancia por acción de
    cada año. Completa, solo donde Yahoo no trae nada:
      - acciones diluidas de 12 meses: las de Stock Analysis ÷ acciones por ADR;
      - cada año fiscal: ganancia por acción × acciones por ADR y acciones ÷ acciones por ADR, LAS DOS JUNTAS (el archivo histórico guarda las
        cifras por acción en bloque; mezclar fuentes en un año rompería el ajuste por splits).
    La ganancia de Stock Analysis viene en la moneda de los estados; si no coincide con la de Yahoo, no se usa. Devuelve lista de lo completado."""
    hechos = []
    if not sa or not ticker:
        return hechos
    mon = estados.get("moneda") or (info or {}).get("financialCurrency") or "USD"
    k, origen = unidad_sa(ticker, info, sa, usd_por_unidad) if usd_por_unidad else unidad_adr(ticker, (info or {}).get("country"))
    if k is None:
        return hechos
    res = estados.get("resultados") or {}
    anios = res.get("anios") or []
    acc = sa.get("acciones") or {}
    misma = sa.get("moneda") == mon
    det = f"{FUENTE_EPS_SA} (÷ {k:g} acciones por ADR, {origen})" if k != 1 else FUENTE_EPS_SA
    ttm = _ttm_col(anios)
    t_up = str(ticker).upper()
    de_yahoo = t_up in EPS_DE_YAHOO                       # Guille 21/12/2026 (d)
    k_sec = unidad_adr(ticker, (info or {}).get("country"))[0] or 1.0   # la SEC da por acción común: × acciones por ADR de la tabla
    sec_cache = {}

    def _sec(a):                                          # opción A (Guille 21/12/2026): la SEC antes de descartar
        if SEC_EPS is None or de_yahoo:
            return None
        if "d" not in sec_cache:
            try:
                sec_cache["d"] = SEC_EPS(t_up) or {}
            except Exception:  # noqa: BLE001
                sec_cache["d"] = {}
        x = sec_cache["d"].get(a)
        return x[0] * k_sec if x and x[1] == mon and x[0] is not None else None

    acc_ttm = acc.get("ttm")
    if acc_ttm is None and ttm:                           # v1.5.127: sin columna de 12 meses en Stock Analysis (ADBE, AVGO, DE: el último año
        try:                                              # fiscal acaba de cerrar y los 12 meses son ese año) → el último año fiscal
            ult = max(a for a in (acc.get("anios") or {}) if isinstance(a, int))
            if str(ult) == str(ttm).split()[0]:
                acc_ttm = acc["anios"][ult]
        except ValueError:
            pass
    if ttm and acc_ttm and _celda(estados, "resultados", ACC_ROT, ttm) is None:
        _poner(estados, "resultados", ACC_ROT, ttm, acc_ttm / k, det, "n")
        hechos.append(f"acciones {ttm}")
    for a in anios:
        if a == ttm or not isinstance(a, int):
            continue
        if _celda(estados, "resultados", EPS_ROT, a) is not None or _celda(estados, "resultados", ACC_ROT, a) is not None:
            continue                                      # Yahoo trae algo de ese año: no se mezcla
        eps, n_acc = (sa.get("anios") or {}).get(a), (acc.get("anios") or {}).get(a)
        if eps is None or n_acc is None or not misma:
            continue
        # v1.5.127: control de que cierre con las cifras de Yahoo del mismo año (resultado neto ÷ acciones). Así se descartan los casos en que
        # Yahoo rotula una moneda y presenta en otra (PBR y VALE: dice reales y está en dólares → la ganancia de Stock Analysis en reales daba 5
        # veces más) o Stock Analysis ya la da por ADR.
        # v1.5.127 (Guille 14/12, blindaje): Yahoo ya no manda la ganancia por acción (cambió el nombre) → entra Stock Analysis hasta que confirme
        # la SEC. Nuestra cuenta (resultado de los accionistas comunes ÷ acciones) ya no descarta: si no cierra, el dato entra «a confirmar»
        # y va al mail. Solo se descarta un error grosero (el doble o más, o signo distinto: unidad o moneda) → último dato bueno.
        neto = None if t_up in NETO_TOTAL_POR_UNIT else _celda(estados, "resultados", "Resultado neto para accionistas comunes", a)
        if neto is None:
            neto = _celda(estados, "resultados", "Resultado neto", a)
        fuente_eps = det.replace("÷", "×") if k != 1 else det
        valor = eps * k
        if de_yahoo:                                      # ING y MUFG: la ganancia de Yahoo (resultado neto ÷ acciones), no la de Stock Analysis
            if neto is None or not n_acc:
                continue
            valor, fuente_eps = neto / (n_acc / k), "Yahoo"
        elif neto is not None and n_acc:
            por_adr = neto / (n_acc / k)
            v = eps * k
            if por_adr and abs(v - por_adr) > EPS_TOLERANCIA_ABS and abs(v / por_adr - 1) > TOLERANCIA_ADR:
                s_adr = _sec(a)
                if s_adr is not None and (abs(v - s_adr) <= EPS_TOLERANCIA_ABS or (s_adr and abs(v / s_adr - 1) <= EPS_SEC_TOLERANCIA)):
                    fuente_eps += f" (confirmado por la SEC: {s_adr:.2f})"
                    hechos.append(f"{a} confirmado por la SEC ({v:.2f}; resultado ÷ acciones daba {por_adr:.2f})")
                else:
                    sec_txt = f"; la SEC da {s_adr:.2f}" if s_adr is not None else ("; la SEC no lo tiene" if SEC_EPS is not None else "")
                    if (v > 0) != (por_adr > 0) or max(abs(v), abs(por_adr)) / max(min(abs(v), abs(por_adr)), 1e-9) >= EPS_GROSERO:
                        hechos.append(f"{a} descartado (error grosero: {v:.2f} contra resultado ÷ acciones {por_adr:.2f}{sec_txt})")
                        continue
                    fuente_eps += f" (a confirmar con la SEC: no cierra con resultado ÷ acciones {por_adr:.2f}{sec_txt})"
                    hechos.append(f"{a} a confirmar ({v:.2f} contra resultado ÷ acciones {por_adr:.2f}{sec_txt})")
        _poner(estados, "resultados", EPS_ROT, a, valor, fuente_eps, "eps")
        _poner(estados, "resultados", ACC_ROT, a, n_acc / k, det, "n")
        hechos.append(str(a))
    return hechos


# Guille 21/12/2026, opción 2 (umbral B): cuando una empresa vende o separa un negocio, la app usa la ganancia del negocio que sigue (operaciones
# continuas), en toda la app (regla del 15/12). Cuenta como «vendió un negocio» el período en que el resultado de las discontinuadas pasa el 5 %
# de la ganancia de las continuas.
DISC_ROT = "Resultado de operaciones discontinuadas"
CONT_ROT = "Resultado de operaciones continuas"
DISC_UMBRAL = 0.05
FUENTE_CONT = "operaciones continuas (Guille 21/12/2026, opción 2)"


def discontinuadas_pesan(disc, cont):
    """True si el resultado de negocios vendidos o separados pasa el 5 % de la ganancia de las continuas (umbral B de Guille)."""
    if disc is None or cont is None or disc == 0:
        return False
    return abs(disc) > DISC_UMBRAL * abs(cont)


def eps_continuas(estados):
    """En cada columna (12 meses y años) donde las discontinuadas pesan, la ganancia por acción pasa a ser la de las continuas: resultado de las
    continuas ÷ acciones diluidas de la misma columna (por ADR, en la moneda de los estados). La de antes (con discontinuadas) queda escrita en
    la fuente. No se vuelve a hacer sobre una columna ya pasada. Devuelve la lista de lo hecho."""
    hechos = []
    res = (estados or {}).get("resultados") or {}
    for col in res.get("anios") or []:
        disc, cont = _celda(estados, "resultados", DISC_ROT, col), _celda(estados, "resultados", CONT_ROT, col)
        if not discontinuadas_pesan(disc, cont):
            continue
        fu = _fuente_de((estados.get("fuentes") or {}), EPS_ROT, col)
        if FUENTE_CONT in fu:
            continue
        eps, acc = _celda(estados, "resultados", EPS_ROT, col), _celda(estados, "resultados", ACC_ROT, col)
        if not acc:                                       # sin acciones: las que salen de la ganancia total y el resultado para los accionistas
            neto = _celda(estados, "resultados", "Resultado neto para accionistas comunes", col)
            if neto is None:
                neto = _celda(estados, "resultados", "Resultado neto", col)
            acc = neto / eps if (neto and eps and (neto > 0) == (eps > 0)) else None
        if not acc or acc <= 0:
            hechos.append(f"{col}: sin acciones para la ganancia de las continuas (queda la total)")
            continue
        nuevo = cont / acc
        antes = f"; con discontinuadas era {eps:.2f}" if eps is not None else ""
        _poner(estados, "resultados", EPS_ROT, col, nuevo, f"{FUENTE_CONT}: continuas ÷ acciones{antes}", "eps")
        hechos.append(f"{col} {nuevo:.2f}" + (f" (con discontinuadas {eps:.2f})" if eps is not None else ""))
    return hechos


def _fuente_de(fuentes, rot, col):
    f = (fuentes or {}).get(rot) or {}
    return str(f.get(col) or f.get(str(col)) or "Yahoo")


def ultimo_dato_bueno(nuevo, viejo, fecha_vieja):
    """v1.5.125 (Guille 13/12: «el último dato bueno guardado, hasta resolverlo»): lo que ni Yahoo ni Stock Analysis resolvieron en la bajada
    nueva (ganancia por acción y acciones diluidas) se toma de la bajada anterior, misma columna, con la fuente «dato anterior (fecha)».
    Los años fiscales van en bloque (las dos filas de la bajada anterior). Devuelve la lista de lo que se tomó."""
    hechos = []
    if not nuevo or not viejo:
        return hechos
    anios = ((nuevo.get("resultados") or {}).get("anios")) or []
    anios_v = ((viejo.get("resultados") or {}).get("anios")) or []
    fv = (viejo.get("fuentes") or {})
    ttm = _ttm_col(anios)
    for a in anios:
        if a not in anios_v:
            continue
        if a == ttm:
            for rot, tipo in ((EPS_ROT, "eps"), (ACC_ROT, "n")):
                v = _celda(viejo, "resultados", rot, a)
                if _celda(nuevo, "resultados", rot, a) is None and v is not None:
                    _poner(nuevo, "resultados", rot, a, v, f"dato anterior ({fecha_vieja}): " + _fuente_de(fv, rot, a), tipo)
                    hechos.append(f"{'ganancia por acción' if rot == EPS_ROT else 'acciones'} {a}")
            continue
        if _celda(nuevo, "resultados", EPS_ROT, a) is not None or _celda(nuevo, "resultados", ACC_ROT, a) is not None:
            continue
        ve, va = _celda(viejo, "resultados", EPS_ROT, a), _celda(viejo, "resultados", ACC_ROT, a)
        if ve is None and va is None:
            continue
        for rot, v, tipo in ((EPS_ROT, ve, "eps"), (ACC_ROT, va, "n")):
            if v is not None:
                _poner(nuevo, "resultados", rot, a, v, f"dato anterior ({fecha_vieja}): " + _fuente_de(fv, rot, a), tipo)
        hechos.append(str(a))
    return hechos


_MEDIR_SA = False          # v1.5.127: lo prende bajar_paquetes_yahoo.py (la app publicada no baja los estados de Stock Analysis)


# --- un solo pedido a Yahoo por empresa ---------------------------------------------------------------------------------
def bajar_paquete(ticker, timeout=25.0, ticker_obj=None):
    """Todo lo de Yahoo que usan las solapas, con UN solo objeto Ticker y UN solo pedido de `info` (antes cada solapa pedia el suyo en paralelo y Yahoo
    cortaba algunos con 'demasiados pedidos'). Devuelve {'info_ok', 'dividendos', 'gobierno', 'agenda', 'noticias', 'estados'}; lo que no responde queda vacio."""
    vacio = {"info_ok": False, "dividendos": {}, "gobierno": {}, "agenda": {}, "noticias": [], "estados": {}}
    try:
        if ticker_obj is None:
            import yfinance as yf
            ticker_obj = yf.Ticker(str(ticker))
    except Exception:  # noqa: BLE001
        return vacio
    tk = ticker_obj
    info = _con_tope(lambda: tk.info or {}, timeout)
    if not info:
        info = _con_tope(lambda: tk.info or {}, timeout)       # un reintento
    info = info or {}
    out = dict(vacio)
    out["info_ok"] = bool(info)
    res = {}

    def tarea(nombre, fn):
        def _r():
            res[nombre] = _con_tope(fn, timeout)
        h = threading.Thread(target=_r, daemon=True)
        h.start()
        return h
    hilos = [
        tarea("serie", lambda: [(i.date(), v) for i, v in tk.dividends.items()]),
        tarea("tenedores", lambda: [{"nombre": r.get("Holder"), "pct": r.get("pctHeld", r.get("% Out"))} for _, r in tk.institutional_holders.iterrows()]),
        tarea("calendario", lambda: tk.calendar),
        tarea("noticias", lambda: tk.news),
        tarea("inc", lambda: tk.income_stmt),
        tarea("bal", lambda: tk.balance_sheet),
        tarea("cf", lambda: tk.cashflow),
        tarea("qinc", lambda: tk.quarterly_income_stmt),
        tarea("qbal", lambda: tk.quarterly_balance_sheet),
        tarea("qcf", lambda: tk.quarterly_cashflow),
        tarea("tinc", lambda: getattr(tk, "ttm_income_stmt", None)),      # v1.5.73: los 12 meses que publica Yahoo (respaldo de la suma)
        tarea("tcf", lambda: getattr(tk, "ttm_cashflow", None)),
    ]
    for h in hilos:
        h.join(timeout)
    try:
        out["dividendos"] = analizar_dividendos(info, res.get("serie") or [])
    except Exception:  # noqa: BLE001
        pass
    try:
        out["gobierno"] = analizar_gobierno(info, res.get("tenedores") or [])
    except Exception:  # noqa: BLE001
        pass
    try:
        out["agenda"] = analizar_agenda(info, res.get("calendario"))
    except Exception:  # noqa: BLE001
        pass
    try:
        out["noticias"] = analizar_noticias(res.get("noticias") or [])
    except Exception:  # noqa: BLE001
        pass
    try:
        out["estados"] = analizar_estados({"income_stmt": res.get("inc"), "balance_sheet": res.get("bal"), "cashflow": res.get("cf"),
                                          "q_income_stmt": res.get("qinc"), "q_balance_sheet": res.get("qbal"), "q_cashflow": res.get("qcf"),
                                          "t_income_stmt": res.get("tinc"), "t_cashflow": res.get("tcf")}, info.get("financialCurrency"),
                                         ticker=str(ticker))
        completar_eps_ttm(out["estados"], info)          # v1.5.122
    except Exception:  # noqa: BLE001
        pass
    try:
        from data import stockanalysis as SA
        mon = (out.get("estados") or {}).get("moneda")
        sa = SA.fetch_eps_stockanalysis(str(ticker)) if out.get("estados") else {}
        if out.get("estados") and not sa:                 # v1.5.127: un reintento (Stock Analysis a veces corta por muchos pedidos seguidos)
            time.sleep(5)
            sa = SA.fetch_eps_stockanalysis(str(ticker))
        fx = None
        en_dolares = False
        if mon and mon != "USD":                          # v1.5.122: las que presentan en otra moneda, desde Stock Analysis
            fx = _con_tope(lambda: _num(__import__("yfinance").Ticker(f"{mon}USD=X").fast_info["last_price"]), 10)
            en_dolares = estados_en_dolares(out["estados"], sa, fx)
            if en_dolares:                                # v1.5.127: Yahoo dice {mon} pero las cifras están en dólares (VALE, PBR, EMBJ)
                completar_eps_ttm(out["estados"], info, forzar_usd=True)
                out["eps_sa"] = f"estados en dólares aunque Yahoo diga {mon}: ganancia de 12 meses del resumen de Yahoo"
                out["estados_en_dolares"] = True
            else:
                ok, det = completar_eps_ttm_sa(out["estados"], info, sa, fx, ticker=str(ticker))
                out["eps_sa"] = det
        elif mon == "USD":
            fx = 1.0
        if not en_dolares:
            out["por_accion_sa"] = completar_por_accion_sa(out["estados"], info, sa, str(ticker), usd_por_unidad=fx)    # v1.5.125 / v1.5.127
        if out.get("estados"):
            out["eps_continuas"] = eps_continuas(out["estados"])         # Guille 21/12/2026, opción 2
        html_res = (sa or {}).pop("_html", None)
        if en_dolares and fx:                             # los controles comparan contra Stock Analysis pasado a dólares
            sa = dict(sa, ingresos=_sa_a_dolares(sa.get("ingresos"), fx), provisiones=_sa_a_dolares(sa.get("provisiones"), fx), moneda=mon)
        out["sa"] = sa                                    # v1.5.125: lo usa el control de ventas (no se guarda en el paquete)
        if out.get("estados") and _MEDIR_SA:              # v1.5.127 (capa 3): filas clave de los tres estados de Stock Analysis
            se = SA.fetch_estados_sa(str(ticker), html_resultados=html_res)
            if en_dolares and fx and se:
                se = {g: (_sa_a_dolares(v, fx) if g in ("resultados", "balance", "flujo") else v) for g, v in se.items()}
                se["moneda"] = mon
            out["sa_estados"] = se
    except Exception as e:  # noqa: BLE001
        out["eps_sa"] = f"error: {e}"
    return out
