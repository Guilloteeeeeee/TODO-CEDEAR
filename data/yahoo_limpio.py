"""
Los estados de Yahoo sin columnas a medio cargar ni filas por acción poco confiables (24/12/2026, error de datos corregido).

1. Columnas preliminares. El día que una empresa presenta, Yahoo publica primero una columna con seis renglones (ventas, ganancia por acción, acciones y
   dividendo) y el estado completo llega días después. La app armaba con eso los últimos 12 meses y borraba lo demás: Oracle, Accenture, Costco, Micron o
   Dell quedaban con las ventas y todo el resto vacío. Mientras a la columna más nueva le falte el renglón que define el estado, no se usa.
2. Ganancia por acción y acciones promedio. yfinance las sacó y las volvió a poner según la versión (la 1.7.0 no las trae, la 1.9.0 sí) y en las de
   afuera vienen en unidades que cambian de una columna a otra: Televisa −1.863 pesos por ADR, FEMSA 485 (son 98), Cemex 0,16 (son 0,47). La app las toma de
   donde Guille decidió el 12 y el 21/12/2026: resumen de Yahoo o Stock Analysis con la tabla de ADR, y las controla contra el resultado neto.
3. Depreciación con contenidos adentro. En Netflix, Yahoo suma a la depreciación la amortización de sus series y películas (16.422 millones en 2025) y la
   empresa la informa aparte (la depreciación es de 333 millones). Las series son el costo de lo que vende: con ellas adentro el EBITDA daba el doble
   (30.082 contra 13.660) y el EV/EBITDA la mitad (7,9 contra 16,8). Lo mismo Baidu con los contenidos de iQIYI (21.351 millones de yuanes contra 7.746).
   Se usa la depreciación que la empresa informa a la SEC. Se buscó en las 320 con datos de la SEC: son las únicas dos con más del doble de peso.
4. Últimos 12 meses. Qué conviene usar, la suma de 4 trimestres o los 12 meses que publica Yahoo, depende de si la empresa vendió un negocio
   (`criterio_12m`). Lo usan la ficha y la valuación.
5. Gastos de 12 meses incompletos. En Vodafone los gastos operativos daban 6.400 millones y solo los de venta y administración son 9.683: el resultado
   operativo quedaba en el doble (`gastos_completos`).
6. Ventas con el impuesto al consumo adentro. En las 13 empresas que lo informan aparte (Philip Morris, Ambev, TotalEnergies…) Yahoo da las ventas sin ese
   impuesto; en Altria, con él (23.279 millones contra 20.139 de 2025) y así no eran costo + utilidad bruta (`sin_impuesto_al_consumo`).
7. CAPEX con la compra de empresas adentro. En DuPont, Yahoo suma a la inversión en activos fijos lo que pagó por otras empresas (Spectrum y Donatelle:
   2.063 millones en 2023 contra 302 que informa a la SEC). Es la única entre las que tienen datos de la SEC (`sin_compra_de_empresas`).
8. Dividendos de Sabesp y Suzano puestos como intereses, y dividendos de 12 meses en positivo (`dividendos_en_su_lugar`).
9. Deuda sin la parte de largo plazo. En Honda, Yahoo da como deuda total solo la de corto plazo (4,9 billones de yenes; son 13,8): el EV/EBITDA daba 7,9 y es
   15. Una deuda así queda vacía y avisa (`deuda_a_medias`), y las correcciones con fuente entran también en la valuación (`corregido_a_mano`).
10. Alquileres sumados a medias (`alquileres_completos`).
11. Renglones que Yahoo da mal y la ficha ya toma de otra fuente (`DE_LA_FICHA`, 25/12/2026): el resultado operativo de Lojas Renner (Yahoo deja gastos afuera:
   3.458 millones de reales en 2025 contra 1.904) y la deuda de E.ON (Yahoo no trae ninguna). La valuación seguía con los de Yahoo: la mediana del
   EV/EBITDA de Renner daba 3,8 veces, armada con un EBITDA inflado, y el de hoy se comparaba contra eso (`como_la_ficha`).
12. Años de otra empresa (`DESDE`, 25/12/2026): la acción de Natura es, desde el 02/07/2025, la de Natura Cosméticos, que ese mes absorbió a la holding del
   grupo. Yahoo pone como 2022 y 2023 las cuentas de Natura Cosméticos sola, cuando era una parte del grupo (13.064 y 14.928 millones de reales de
   ventas; el grupo vendió 29.224 y 19.831), y desde 2024 las del grupo entero: parecía que las ventas habían saltado 42 %.
"""
import datetime as _dt
import math as _math

DEFINE = {"income_stmt": ("Net Income", "Net Income Common Stockholders", "Net Income Including Noncontrolling Interests"),
          "balance_sheet": ("Total Assets",),
          "cashflow": ("Operating Cash Flow", "Cash Flow From Continuing Operating Activities")}
POR_ACCION = ("Diluted EPS", "Basic EPS", "Diluted Average Shares", "Basic Average Shares")
CONTENIDOS = {"NFLX": "us-gaap:DepreciationDepletionAndAmortization", "BIDU": "us-gaap:Depreciation"}      # concepto de la SEC con la depreciación sin contenidos
DEPRECIACION = ("Depreciation And Amortization", "Depreciation Amortization Depletion", "Depreciation", "Reconciled Depreciation")
ALIAS = (("financials", "income_stmt"), ("incomestmt", "income_stmt"), ("balancesheet", "balance_sheet"), ("cash_flow", "cashflow"))
MIN_PARTE = 0.5                    # una columna con menos de la mitad de los renglones de las demás también está a medio cargar


def _tiene(df, col, filas):
    return any(f in df.index and df.loc[f, col] == df.loc[f, col] and df.loc[f, col] is not None for f in filas)


def sin_preliminares(df, clase):
    """`df` sin las columnas más nuevas que todavía no están completas. `clase`: income_stmt, balance_sheet o cashflow."""
    if df is None or getattr(df, "empty", True) or not hasattr(df, "columns"):
        return df
    filas = DEFINE.get(clase) or ()
    try:
        cols = list(df.columns)
        otras = [c for c in cols if _tiene(df, c, filas)]
        if not otras:                                      # ninguna columna trae el renglón (fondos, empresas raras): no se toca
            return df if len(cols) > 1 or df.iloc[:, 0].notna().sum() > 10 else df.iloc[:, 0:0]
        llenas = sorted(int(df[c].notna().sum()) for c in otras)
        normal = llenas[len(llenas) // 2]
        n = 0
        while n < len(cols) - 1 and (not _tiene(df, cols[n], filas) or df[cols[n]].notna().sum() < MIN_PARTE * normal):
            n += 1
        return df.iloc[:, n:] if n else df
    except Exception:  # noqa: BLE001
        return df


def sin_por_accion(df):
    if df is None or getattr(df, "empty", True) or not hasattr(df, "index"):
        return df
    fuera = [f for f in POR_ACCION if f in df.index]
    return df.drop(index=fuera) if fuera else df


def sin_contenidos(ticker, nombre, df, sec=None):
    """La depreciación de la empresa (SEC) en lugar de la de Yahoo, que le suma los contenidos. Por año, la de ese año; en los trimestres, un cuarto de los
    últimos 12 meses (en Netflix son 100 millones contra 4.500 de EBITDA). Sin dato de la SEC, la fila queda vacía: nunca la de Yahoo."""
    concepto = CONTENIDOS.get(str(ticker or "").upper())
    if not concepto or df is None or getattr(df, "empty", True):
        return df
    filas = [f for f in DEPRECIACION if f in df.index]
    if not filas:
        return df
    if sec is None:
        from data import ev_ebitda as EV
        sec = EV.leer_sec().get(str(ticker).upper()) or {}
    anios = {int(a): v[0] for a, v in ((sec.get("depreciacion") or {}).get(concepto) or {}).items() if v and v[0] is not None}
    t12 = ((sec.get("ttm_depreciacion") or {}).get(concepto) or {}).get("valor") or (anios[max(anios)] if anios else None)
    df = df.copy()
    for c in df.columns:
        if nombre.startswith("quarterly_"):
            v = None if t12 is None else t12 / 4
        elif nombre.startswith("ttm_"):
            v = t12
        else:
            v = anios.get(getattr(c, "year", None) or _dt.date.fromisoformat(str(c)[:10]).year)
        for f in filas:
            df.loc[f, c] = float("nan") if v is None else abs(v)
    return df


MEZCLA = 0.03                      # de las ventas de 12 meses


def _v(df, fila, c):
    try:
        v = df.loc[fila, c]
        v = v.iloc[0] if hasattr(v, "iloc") else v
        return None if v is None or v != v else float(v)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def cierra(df, c):
    """¿En esa columna las ventas son costo + utilidad bruta, y la utilidad bruta menos los gastos, el resultado operativo? (1 % de las ventas). None si
    faltan renglones."""
    r = [x for x in (_v(df, "Total Revenue", c), _v(df, "Operating Revenue", c)) if x]
    co, b, g, o = (_v(df, k, c) for k in ("Cost Of Revenue", "Gross Profit", "Operating Expense", "Operating Income"))
    if not r or co is None or b is None:
        return None
    t = 0.01 * max(abs(x) for x in r)
    if min(abs(x - co - b) for x in r) > t:
        return False
    return None if g is None or o is None else abs(b - g - o) <= t


def _columna_12m(q, ty):
    """La columna de los 12 meses de Yahoo, si terminan en la misma fecha que el último trimestre."""
    if ty is None or getattr(ty, "empty", True) or q is None or getattr(q, "empty", True):
        return None
    try:
        c = sorted(ty.columns, reverse=True)[0]
        return c if abs((c - sorted(q.columns, reverse=True)[0]).days) <= 20 else None
    except (TypeError, AttributeError, IndexError):
        return None


def _cuatro(q):
    """Los últimos 4 trimestres si son seguidos (entre 240 y 310 días de punta a punta); si falta uno en el medio (Amazon, Boeing: Yahoo no trae el flujo del
    segundo trimestre de 2026), []."""
    try:
        u = sorted(q.columns, reverse=True)[:4]
        return u if len(u) == 4 and 240 <= (u[0] - u[3]).days <= 310 else []
    except (TypeError, AttributeError):
        return []


def _bruta(q, x):
    """Costo de ventas + utilidad bruta. Si falta la utilidad bruta, gastos operativos + resultado operativo (Eni, dos trimestres)."""
    c, b, g, o = (_v(q, k, x) for k in ("Cost Of Revenue", "Gross Profit", "Operating Expense", "Operating Income"))
    if b is None and None not in (g, o):
        b = g + o
    return None if c is None or b is None else c + b


BLOQUE = ("Cost Of Revenue", "Gross Profit", "Operating Expense", "Operating Income", "Total Operating Income As Reported", "Pretax Income")


def sin_mezclar(suma, ty):
    """La suma de los 4 trimestres completada SIN mezclar dos cuentas (24/12/2026, Eni: costo y utilidad bruta de los 12 meses de Yahoo con las ventas de los
    trimestres). Lo que falta sale de las otras filas (utilidad bruta = gastos + resultado operativo…). De los 12 meses de Yahoo, solo si en las filas que
    traen los dos dicen lo mismo (2 % de las ventas); si no, queda vacío."""
    def n(s, k):
        x = s.get(k) if s is not None and k in s.index else None
        try:
            return None if x is None or x != x else float(x)
        except (TypeError, ValueError):
            return None
    out = suma.copy()
    for _ in range(2):
        v, c, b, g, o = (n(out, k) for k in ("Total Revenue", "Cost Of Revenue", "Gross Profit", "Operating Expense", "Operating Income"))
        if b is None and None not in (g, o):
            out["Gross Profit"] = b = g + o
        if g is None and None not in (b, o):
            out["Operating Expense"] = b - o
        if o is None and None not in (b, g):
            out["Operating Income"] = b - g
        if c is None and None not in (v, b):
            out["Cost Of Revenue"] = v - b
        if b is None and None not in (v, c) and g is None and o is None:
            out["Gross Profit"] = v - c
    v = abs(n(out, "Total Revenue") or n(out, "Operating Revenue") or n(ty, "Total Revenue") or 0)
    distintas = [k for k in BLOQUE if None not in (n(suma, k), n(ty, k)) and abs(n(suma, k) - n(ty, k)) > 0.02 * v]
    for k in BLOQUE:
        if n(out, k) is None and distintas and n(ty, k) is not None:
            out[k] = float("nan")
            ty = ty.drop(labels=[k])
    return out.combine_first(ty)


INTERESES = ("Interest Expense", "Interest Expense Non Operating")      # siempre los 12 meses de Yahoo: a los trimestres de varias les sobra o les falta un renglón


def _se_partio(ticker):
    """¿Está entre las que separaron un negocio grande y tienen números propios (data/escisiones_proforma.json: Honeywell, FedEx, DuPont, International Paper)?"""
    global _PARTIDAS
    if _PARTIDAS is None:
        import json
        import os
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "escisiones_proforma.json"), encoding="utf-8") as f:
                d = json.load(f)
            _PARTIDAS = {str(t).upper() for t in (d.get("empresas") or d.get("datos") or d) if not str(t).startswith("_")}
        except (OSError, ValueError):
            _PARTIDAS = set()
    return str(ticker or "").upper() in _PARTIDAS


_PARTIDAS = None


ANIO_YA_SEPARADO = {"KEEL"}        # su informe anual ya venía sin el negocio vendido: año + acumulado − acumulado anterior está bien (SEC: −354 millones)


def criterio_12m(q, ty, anual=None, ticker=None):
    """Con qué se arman los 12 meses: («suma», trimestres) o («yahoo», trimestres). 24/12/2026, controlado contra la SEC empresa por empresa.

    Yahoo (y Stock Analysis) calculan los 12 meses como año + acumulado − acumulado del año anterior. Está bien mientras los tres hablen de la misma empresa,
    y es más confiable que sumar trimestres, a los que a veces les falta un renglón (intereses de Barrick, de Pan American, de StoneCo). Pero cuando se vende un
    negocio, el acumulado anterior se vuelve a presentar SIN él y el año quedó CON él: el negocio vendido se cuenta dos veces. Hecla daba 1.823 millones de ventas
    (los cuatro trimestres presentados suman 1.588), Etsy 3.010 (2.874) e IFF −942 de resultado antes de impuestos (+148).
    - Sin negocio vendido en los últimos 4 trimestres → Yahoo, si su columna cierra.
    - Con negocio vendido → la suma. En el trimestre del cierre del año Yahoo deja las ventas como «año − 9 meses» y el costo y la utilidad bruta como se
      presentaron, o al revés (Occidental, que cerró el año ya sin su química): vale lo que se parece a los demás trimestres; si son las ventas, los 12 meses de
      Yahoo están bien.
    - Las que separaron un negocio grande (data/escisiones_proforma.json) → Yahoo: sus trimestres mezclan tres empresas distintas y la valuación usa sus
      números propios."""
    u = _cuatro(q) if q is not None and not getattr(q, "empty", True) else []
    c = _columna_12m(q, ty)
    if not u:
        return ("yahoo" if c is not None else "suma"), q
    vendido = any((_v(q, "Net Income Discontinuous Operations", x) or 0) != 0 for x in u)
    if c is None:
        return "suma", q
    if any((_bruta(q, x) or 1) <= 0 for x in u):
        return "yahoo", q                                     # un trimestre con ventas negativas (DuPont)
    if (_se_partio(ticker) or str(ticker or "").upper() in ANIO_YA_SEPARADO) and cierra(ty, c) is not False:
        return "yahoo", q
    if not vendido:
        return ("suma" if cierra(ty, c) is False else "yahoo"), q
    raros = [x for x in u if _v(q, "Total Revenue", x) and _bruta(q, x) is not None and abs(_v(q, "Total Revenue", x) - _bruta(q, x)) > 0.02 * abs(_v(q, "Total Revenue", x))]
    a = sorted(anual.columns, reverse=True)[0] if anual is not None and not getattr(anual, "empty", True) else None
    if not raros or (a is not None and cierra(anual, a) is False):
        return "suma", q
    todos = sorted(q.columns, reverse=True)[:5]
    otros = sorted(v for x in todos if x not in raros for v in [_v(q, "Total Revenue", x)] if v and v > 0)
    if not otros:
        return "suma", q
    medio = otros[len(otros) // 2]
    lejos = lambda v: abs(_math.log(v / medio)) if v and v > 0 else 9.0      # noqa: E731
    if any(lejos(_v(q, "Total Revenue", x)) < lejos(_bruta(q, x)) for x in raros):
        return "yahoo", q                                     # las ventas son las creíbles: el año ya venía sin el negocio vendido
    q = q.copy()
    for x in raros:
        q.loc["Total Revenue", x] = _bruta(q, x)
    return "suma", q


def criterio_flujo(q, ty, criterio):
    """El mismo criterio en el flujo de caja: con Yahoo, solo si su columna cierra (operativo − CAPEX = libre) o si a los trimestres les falta uno."""
    c = _columna_12m(q, ty)
    if c is None:
        return "suma"
    if q is None or getattr(q, "empty", True) or not _cuatro(q):
        return "yahoo"
    o, k, l = (_v(ty, x, c) for x in ("Operating Cash Flow", "Capital Expenditure", "Free Cash Flow"))
    if None not in (o, k, l) and abs(o + k - l) > 0.01 * abs(o):
        return "suma"
    return criterio


def gastos_completos(anual, ty):
    """Los 12 meses de Yahoo con los gastos operativos completos: si son menos que sus propias partes (venta y administración + investigación) y en el último
    año fiscal de la empresa eso no pasa, van las partes, y el resultado operativo se rehace. Devuelve una copia, o `ty` tal cual."""
    if anual is None or ty is None or getattr(anual, "empty", True) or getattr(ty, "empty", True):
        return ty
    try:
        def cuenta(df, c):
            v = abs(_v(df, "Total Revenue", c) or _v(df, "Operating Revenue", c) or 0)
            g, sg = _v(df, "Operating Expense", c), _v(df, "Selling General And Administration", c)
            return v, g, (None if sg is None else sg + (_v(df, "Research And Development", c) or 0))
        c, a = sorted(ty.columns, reverse=True)[0], sorted(anual.columns, reverse=True)[0]
        (v, g, p), (va, ga, pa), b = cuenta(ty, c), cuenta(anual, a), _v(ty, "Gross Profit", c)
        if None in (g, p, ga, pa, b) or not v or not va or p - g <= MEZCLA * v or pa - ga > 0.01 * va:
            return ty
        ty = ty.copy()
        ty.loc["Operating Expense", c], ty.loc["Operating Income", c] = p, b - p
        return ty
    except (TypeError, ValueError, IndexError, AttributeError):
        return ty


def sin_impuesto_al_consumo(df):
    """Donde las ventas de Yahoo son costo + utilidad bruta + impuesto al consumo, quedan sin el impuesto, como en las demás."""
    if df is None or getattr(df, "empty", True) or "Excise Taxes" not in getattr(df, "index", ()) or "Total Revenue" not in df.index:
        return df
    nuevo = None
    for c in df.columns:
        t, e, co, b = (_v(df, k, c) for k in ("Total Revenue", "Excise Taxes", "Cost Of Revenue", "Gross Profit"))
        if None in (t, e, co, b) or e <= 0.02 * abs(t) or abs(t - co - b - e) > 0.01 * abs(t):
            continue
        nuevo = df.copy() if nuevo is None else nuevo
        for k in ("Total Revenue", "Operating Revenue"):
            if k in nuevo.index:
                nuevo.loc[k, c] = co + b
    return df if nuevo is None else nuevo


VENTAS_SIN_DERIVADOS = {"TLN"}


def sin_derivados(ticker, df):
    """24/12/2026 (error corregido): a las ventas de Talen, Yahoo les suma el resultado no realizado de sus coberturas de energía (12 meses: 3.952 millones y no
    4.481; 2021: 928 y no 1.775), pero no se lo suma a la utilidad bruta ni al resultado operativo: el margen salía de dos cuentas distintas. Van las ventas con las
    que Yahoo arma esas dos («Operating Revenue» = utilidad bruta + costo), que son también las de Stock Analysis."""
    if str(ticker or "").upper() not in VENTAS_SIN_DERIVADOS or df is None or "Operating Revenue" not in getattr(df, "index", ()) or "Total Revenue" not in df.index:
        return df
    nuevo = df.copy()
    for c in nuevo.columns:
        o, b, co = (_v(df, k, c) for k in ("Operating Revenue", "Gross Profit", "Cost Of Revenue"))
        if None not in (o, b, co) and abs(o - b - co) <= 0.005 * abs(o):
            nuevo.loc["Total Revenue", c] = o
    return nuevo


COMPRAS_EN_CAPEX = {"DD"}


def sin_compra_de_empresas(ticker, df):
    """CAPEX = el que informa la empresa («Capital Expenditure Reported» de Yahoo) y flujo libre = operativo − ese CAPEX."""
    if str(ticker or "").upper() not in COMPRAS_EN_CAPEX or df is None or "Capital Expenditure Reported" not in getattr(df, "index", ()):
        return df
    nuevo = df.copy()
    for c in nuevo.columns:
        r, o = _v(df, "Capital Expenditure Reported", c), _v(df, "Operating Cash Flow", c)
        if r is None:
            continue
        nuevo.loc["Capital Expenditure", c] = r
        if o is not None and "Free Cash Flow" in nuevo.index:
            nuevo.loc["Free Cash Flow", c] = o - abs(r)
    return nuevo


JUROS_COMO_DIVIDENDO = {"SBS", "SUZ"}


def dividendos_en_su_lugar(ticker, nombre, df):
    """24/12/2026 (errores corregidos): 1) en Sabesp y Suzano, Yahoo pone los «juros sobre capital próprio», que son dividendos, como intereses pagados de la
    parte de financiación, y deja los dividendos en 0 (2025: 2.364 y 2.208 millones de reales; coincide con la SEC). 2) unos dividendos pagados en positivo no
    existen: en los 12 meses de Suzano salía +823; se descarta y queda la suma de los trimestres (1.385). Los trimestres no se tocan: ahí van corregidos."""
    d, j = "Cash Dividends Paid", "Interest Paid Cff"
    if df is None or getattr(df, "empty", True) or d not in getattr(df, "index", ()) or nombre.startswith("quarterly_"):
        return df
    nuevo = None
    for c in df.columns:
        x, k = _v(df, d, c), _v(df, j, c)
        if str(ticker or "").upper() in JUROS_COMO_DIVIDENDO and not x and k is not None and k < 0:
            y = k
        elif x is not None and x > 0 and nombre.startswith("ttm_"):
            y = float("nan")
        else:
            continue
        nuevo = df.copy() if nuevo is None else nuevo
        nuevo.loc[d, c] = y
    return df if nuevo is None else nuevo


DEUDA_CP = ("Current Debt And Capital Lease Obligation", "Current Debt")
DEUDA_LP = ("Long Term Debt And Capital Lease Obligation", "Long Term Debt")
FALTA_LARGO = (1.5, 50)            # pasivo no corriente contra la deuda informada (en un broker es mil veces más: son títulos prestados, no deuda que falte)


def deuda_a_medias(df):
    """Sin deuda total en las columnas donde Yahoo puso solo la de corto plazo: el total es igual a la de corto, la de largo viene vacía, en otra columna la
    empresa sí tiene deuda de largo plazo y el pasivo no corriente es bastante más que esa deuda."""
    if df is None or getattr(df, "empty", True) or "Total Debt" not in getattr(df, "index", ()):
        return df
    def parte(filas, c):
        return next((v for v in (_v(df, k, c) for k in filas) if v is not None), None)
    if not any((parte(DEUDA_LP, c) or 0) > 0 for c in df.columns):
        return df
    nuevo = None
    for c in df.columns:
        t, cp, nc = _v(df, "Total Debt", c), parte(DEUDA_CP, c), _v(df, "Total Non Current Liabilities Net Minority Interest", c)
        if t and cp and parte(DEUDA_LP, c) is None and abs(t - cp) <= 0.01 * t and nc and FALTA_LARGO[0] * t < nc < FALTA_LARGO[1] * t:
            nuevo = df.copy() if nuevo is None else nuevo
            nuevo.loc["Total Debt", c] = float("nan")
    return df if nuevo is None else nuevo


def alquileres_completos(df):
    """24/12/2026 (error corregido): en algunas columnas Yahoo suma como alquileres solo la parte de largo plazo (o solo la de corto) y a la deuda total le falta
    lo mismo: Infosys 516 millones (son 890), Alphabet 2024 22.574 (25.461), NVIDIA 2025, Airbnb 2024 2.058 (2.294). Se corrige solo si la cuenta cierra justo:
    deuda total = deuda de corto + deuda de largo − la parte que falta, o si la parte que falta tampoco está en la de su plazo."""
    if df is None or getattr(df, "empty", True) or "Capital Lease Obligations" not in getattr(df, "index", ()) or "Total Debt" not in df.index:
        return df
    def parte(filas, c):
        return next((v for v in (_v(df, k, c) for k in filas) if v is not None), None)
    nuevo = None
    for c in df.columns:
        a, ac, al, t = (_v(df, k, c) for k in ("Capital Lease Obligations", "Current Capital Lease Obligation", "Long Term Capital Lease Obligation", "Total Debt"))
        if not a or not ac or not al or not t:
            continue
        falta = al if abs(a - ac) <= 0.01 * a else ac if abs(a - al) <= 0.01 * a else None
        cp, lp = parte(DEUDA_CP, c), parte(DEUDA_LP, c)
        if falta is None or cp is None or lp is None:
            continue
        plazo = DEUDA_LP if falta == al else DEUDA_CP                       # la fila «con alquileres» y la fila sin ellos del plazo que falta
        con, sin = _v(df, plazo[0], c), _v(df, plazo[1], c)
        if abs(cp + lp - falta - t) <= 0.005 * (cp + lp):
            total = cp + lp
        elif abs(cp + lp - t) <= 0.005 * t and con is not None and con == sin:
            total = cp + lp + falta
        else:
            continue
        nuevo = df.copy() if nuevo is None else nuevo
        nuevo.loc["Capital Lease Obligations", c], nuevo.loc["Total Debt", c] = ac + al, total
        if total != cp + lp:
            nuevo.loc[plazo[0], c] = con + falta
    return df if nuevo is None else nuevo


CORREGIBLES = {"balance_sheet": {"Deuda total": ("Total Debt",), "Deuda por arrendamientos": ("Capital Lease Obligations",),
                                 "Deuda de corto plazo": DEUDA_CP, "Deuda de largo plazo": DEUDA_LP},
               "cashflow": {"Depreciación y amortización": DEPRECIACION}}


def corregido_a_mano(ticker, nombre, df, corr=None):
    """Las correcciones con fuente de data/correcciones_estados.json en los renglones que usa la valuación (deuda y depreciación), para que la valuación, la
    ficha y el score trabajen con el mismo dato (Guille, 15/12/2026). Las de un año van en los estados anuales; las de «fin_12m», en el balance del trimestre
    que cierra ese día y en los 12 meses del flujo."""
    clase = next((c for c in CORREGIBLES if nombre.endswith(c)), None)
    if df is None or getattr(df, "empty", True) or clase is None or not ticker:
        return df
    if corr is None:
        from data import control_ventas as CV
        corr = CV.correcciones()
    filas, nuevo = CORREGIBLES[clase], None
    for x in corr.values():
        if x.get("ticker") != str(ticker).upper() or x.get("fila") not in filas:
            continue
        fin = x.get("fin_12m")
        if fin:
            if not nombre.startswith("quarterly_" if clase == "balance_sheet" else "ttm_"):
                continue
            col = next((c for c in df.columns if str(c)[:10] == fin), None)
        elif nombre.startswith(("quarterly_", "ttm_")):
            continue
        else:
            col = next((c for c in df.columns if getattr(c, "year", None) == x.get("anio")), None)
        if col is None:
            continue
        nuevo = df.copy() if nuevo is None else nuevo
        estan = [f for f in filas[x["fila"]] if f in nuevo.index] or [filas[x["fila"]][0]]
        for f in estan:
            if f not in nuevo.index:
                nuevo.loc[f] = float("nan")
            nuevo.loc[f, col] = x["valor_final"]
    return df if nuevo is None else nuevo


# {empresa: {estado de Yahoo: {renglón de la ficha: filas de Yahoo que reemplaza}}}. El dato sale del paquete guardado (data/paquetes_yahoo.json).
DE_LA_FICHA = {"LREN3": {"income_stmt": {"Resultado operativo": ("Operating Income", "Total Operating Income As Reported")}},
               "EOAN": {"balance_sheet": {"Deuda total": ("Total Debt",)}}}


DESDE = {"NATU3": 2024}               # primer año fiscal que es de la empresa que cotiza hoy


def sin_anios_ajenos(ticker, nombre, df):
    """Los estados anuales sin los años anteriores a DESDE."""
    y = DESDE.get(str(ticker or "").upper())
    if not y or df is None or getattr(df, "empty", True) or nombre.startswith(("quarterly_", "ttm_")):
        return df
    return df[[c for c in df.columns if getattr(c, "year", 9999) >= y]]


def como_la_ficha(ticker, nombre, df, estados=None):
    """Los renglones de DE_LA_FICHA con el dato de la ficha: cada año, el suyo; los 12 meses (o el balance del trimestre que cierra ese día), los de la columna de
    12 meses. En los demás trimestres quedan vacíos, para que nadie sume cuatro trimestres del dato malo."""
    clase = next((c for c in ("income_stmt", "balance_sheet") if nombre.endswith(c)), None)
    filas = (DE_LA_FICHA.get(str(ticker or "").upper()) or {}).get(clase) if clase else None
    if not filas or df is None or getattr(df, "empty", True):
        return df
    if estados is None:
        from data import paquetes_yahoo
        estados = (paquetes_yahoo.cargar()[0].get(str(ticker).upper()) or {}).get("estados") or {}
    g = estados.get({"income_stmt": "resultados", "balance_sheet": "balance"}[clase]) or {}
    nuevo = df.copy()
    for rot, de_yahoo in filas.items():
        vals = next((f[1] for f in g.get("filas") or [] if f[0] == rot), None)
        if not vals:
            continue
        ficha = dict(zip(g.get("anios") or [], vals))
        doce = next((v for a, v in ficha.items() if isinstance(a, str)), None)
        for i, f in enumerate(de_yahoo):
            if f not in nuevo.index:
                if i:
                    continue
                nuevo.loc[f] = float("nan")
            for c in list(nuevo.columns):
                if nombre.startswith("ttm_"):
                    v = doce
                elif nombre.startswith("quarterly_"):
                    v = doce if clase == "balance_sheet" and str(c)[:10] == str(estados.get("fin_12m") or "") else None
                else:
                    v = ficha.get(getattr(c, "year", None))
                nuevo.loc[f, c] = float("nan") if v is None or i else v      # el oficial de Yahoo queda vacío: es otra definición
    return nuevo


def limpiar(nombre, df, ticker=None):
    """`nombre` = el atributo de yfinance («quarterly_income_stmt», «ttm_cashflow», «balance_sheet»…)."""
    clase = next((c for c in DEFINE if nombre.endswith(c)), None)
    if clase is None:
        return df
    df = sin_contenidos(ticker, nombre, sin_anios_ajenos(ticker, nombre, sin_preliminares(df, clase)))
    if df is not None and getattr(df, "empty", False):
        return None if nombre.startswith("ttm_") else df
    if clase == "cashflow":
        return corregido_a_mano(ticker, nombre, dividendos_en_su_lugar(ticker, nombre, sin_compra_de_empresas(ticker, df)))
    if clase == "balance_sheet":
        return deuda_a_medias(como_la_ficha(ticker, nombre, corregido_a_mano(ticker, nombre, alquileres_completos(df))))
    return como_la_ficha(ticker, nombre, sin_derivados(ticker, sin_impuesto_al_consumo(sin_por_accion(df))))


class Limpio:
    """Envuelve un yf.Ticker: los estados salen limpios y lo demás (info, history, dividends…) pasa como viene."""

    def __init__(self, tk):
        self._tk, self._ya = tk, {}

    def __getattr__(self, nombre):
        for otro, bueno in ALIAS:                          # 25/12/2026: yfinance llama de dos maneras al mismo estado, y la valuación leía «financials» sin limpiar
            if nombre.endswith(otro):
                nombre = nombre[:-len(otro)] + bueno
                break
        if any(nombre.endswith(c) for c in DEFINE):
            if nombre not in self._ya:
                self._ya[nombre] = limpiar(nombre, getattr(self._tk, nombre), getattr(self._tk, "ticker", None))
            return self._ya[nombre]
        return getattr(self._tk, nombre)


def limpio(tk):
    return tk if tk is None or isinstance(tk, Limpio) else Limpio(tk)
