"""
v1.5.127 — Control E2 de los múltiplos (paquete de valuación de Guille, 13 al 19/12/2026; cargado el 19/12/2026).

1. MARCA: P/E, P/FCF o EV/EBITDA de hoy con el doble o más, o la mitad o menos, de su mediana propia.
2. ¿SE MOVIÓ EL PRECIO? Si el dato de abajo (ganancia por acción, flujo libre, EBITDA) de los últimos 12 meses está a ±20 % del promedio de sus
   últimos 3 años fiscales, lo que se movió es el precio: no se revisa. Si no (o no se puede saber), va A REVISIÓN por el mail de alertas.
3. PISTA para el que revisa: resultado operativo para el P/E, resultado neto para el P/FCF y ventas para el EV/EBITDA.
   Primer paso (Guille 19/12/2026): comparar con Stock Analysis; si el múltiplo ya sale de Stock Analysis, con la SEC (o Yahoo si la empresa no
   presenta trimestres en la SEC).
4. SALIDAS de la revisión (data/revision_e2.json, se cargan a mano con fuente): «mantener» el dato, «promedio» de 3 años, «excluir» el método
   hasta una fecha, «corregir» con el dato de la empresa, «escision» (cortar la historia: ver data/escisiones.py).
   Duración: 6 meses para mantener, promedio y corregir; la exclusión hasta la fecha fijada. Mientras la decisión está vigente no se vuelve a avisar.
   Guille 19/12/2026: la primera revisión es de los 110 casos (no solo los que pueden cambiar la categoría).
"""
import datetime as _dt
import json
import os
import re as _re

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "revision_e2.json")

ALTO, BAJO = 2.0, 0.5          # el doble o más / la mitad o menos de la mediana
PRECIO = 0.20                  # dato de abajo a ±20 % del promedio de 3 años → se movió el precio
ANIOS = 3
DURACION_MESES = 6
METODOS = ("per", "p_fcf", "ev_ebitda")
NOMBRE = {"per": "P/E", "p_fcf": "P/FCF", "ev_ebitda": "EV/EBITDA"}
DATO = {"per": ("resultados", "Ganancia por acción (diluida)", "ganancia por acción"),
        "p_fcf": ("flujo", "Flujo de efectivo libre", "flujo libre"),
        "ev_ebitda": ("resultados", "EBITDA", "EBITDA")}
PISTA = {"per": ("resultados", "Resultado operativo", "resultado operativo"),
         "p_fcf": ("resultados", "Resultado neto", "resultado neto"),
         "ev_ebitda": ("resultados", "Ingresos", "ventas")}
DECISIONES = ("mantener", "promedio", "mediana", "excluir", "corregir", "escision")   # «mediana» de 3 años: Guille 22/12/2026 (STNE)


# ----------------------------------------------------------------------------------------------------------------- registro de decisiones
def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"decisiones": {}}


def _hoy(hoy):
    if hoy is None:
        return _dt.date.today()
    return hoy if isinstance(hoy, _dt.date) else _dt.date.fromisoformat(str(hoy)[:10])


def mas_meses(fecha, meses=DURACION_MESES):
    f = _dt.date.fromisoformat(str(fecha)[:10])
    m = f.month - 1 + meses
    a, m = f.year + m // 12, m % 12 + 1
    for d in (f.day, 30, 29, 28):
        try:
            return _dt.date(a, m, d).isoformat()
        except ValueError:
            continue


def vencimiento(dec):
    """Hasta cuándo vale una decisión: la fecha fijada, o 6 meses desde la decisión (mantener, promedio, corregir)."""
    if dec.get("hasta"):
        return str(dec["hasta"])[:10]
    if dec.get("decision") in ("mantener", "promedio", "mediana", "corregir") and dec.get("fecha"):
        return mas_meses(dec["fecha"])
    return None


def vigente(ticker, metodo, hoy=None, registro=None):
    """La decisión vigente para ese múltiplo de esa empresa, o None."""
    reg = registro if registro is not None else leer()
    dec = ((reg.get("decisiones") or {}).get(str(ticker).upper()) or {}).get(metodo)
    if not dec or dec.get("decision") not in DECISIONES:
        return None
    hasta = vencimiento(dec)
    if hasta and _hoy(hoy).isoformat() > hasta:
        return None
    return dec


def exclusiones(ticker, hoy=None, registro=None):
    """{métrica: motivo} de las exclusiones vigentes (el motor las suma a METRICAS_EXCLUIDAS)."""
    out = {}
    for m in METODOS:
        dec = vigente(ticker, m, hoy, registro)
        if dec and dec["decision"] == "excluir":
            out[m] = f"descartada tras la revisión del control E2 hasta el {_ddmmaaaa(vencimiento(dec))}: {dec.get('motivo', '')}".rstrip(": ")
    return out


def _ddmmaaaa(iso):
    try:
        a, m, d = str(iso)[:10].split("-")
        return f"{d}/{m}/{a}"
    except ValueError:
        return str(iso)


# ----------------------------------------------------------------------------------------------------------------- datos de abajo
def serie(paquete, parte, fila):
    """(dato de 12 meses, [(año, valor)] de los últimos años fiscales, del más nuevo al más viejo) de los estados del paquete."""
    e = (paquete or {}).get("estados") or {}
    tb = e.get(parte) or {}
    an = tb.get("anios") or []
    f = next((x for x in tb.get("filas") or [] if x[0] == fila), None)
    if not f:
        return None, []
    d = dict(zip(an, f[1]))
    ttm = next((d[a] for a in an if isinstance(a, str) and d.get(a) is not None), None)
    anu = sorted([(a, d[a]) for a in an if not isinstance(a, str) and d.get(a) is not None], reverse=True)
    return ttm, anu


def comparar_dato(paquete, parte, fila):
    """{"ttm", "prom", "dif" (relativa), "anios"}: 12 meses contra el promedio de los últimos 3 años fiscales. dif None si falta un año o el
    promedio no es positivo (no se puede saber si se movió el precio)."""
    ttm, anu = serie(paquete, parte, fila)
    anu = anu[:ANIOS]
    out = {"ttm": ttm, "prom": None, "mediana": None, "dif": None, "anios": [a for a, _ in anu]}
    if ttm is None or len(anu) < ANIOS:
        return out
    prom = sum(v for _, v in anu) / ANIOS
    out["prom"] = prom
    out["mediana"] = sorted(v for _, v in anu)[ANIOS // 2]
    if prom > 0:
        out["dif"] = ttm / prom - 1
    return out


# ----------------------------------------------------------------------------------------------------------------- el control
def _num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def pesos(fila, sector_config):
    g = fila.get("grupo_valuacion") or fila.get("sector")
    return ((sector_config.get(g) or sector_config.get(fila.get("sector")) or {}).get("metrics") or {})


def primer_paso(fuente):
    if fuente and "stock analysis" in str(fuente).lower():
        return "el múltiplo ya sale de Stock Analysis: comparar con la SEC (si la empresa no presenta trimestres en la SEC, con Yahoo)"
    return "comparar con Stock Analysis"


def controlar(filas, paquetes, sector_config, hoy=None, registro=None):
    """Casos marcados por el control E2. Cada caso: ticker, metodo, hoy, mediana, veces, dato, pista, fuente, resultado («se movió el precio» o
    «a revisión»), decision (la vigente, si hay: entonces no se vuelve a avisar)."""
    casos = []
    for r in filas:
        t = r.get("ticker")
        w = pesos(r, sector_config)
        if r.get("escision_etapa") in (1, 2) or r.get("escision_proforma") is True:
            continue                      # etapa 1: «Datos insuficientes por escisión reciente»; etapa 2: sin medianas propias (respaldo)
        try:
            from config.sectors import METRICAS_EXCLUIDAS as _EXC, MIN_ANIOS_MEDIANA_PROPIA as _MIN_ANIOS
        except Exception:  # noqa: BLE001
            _EXC, _MIN_ANIOS = {}, 3
        for m in METODOS:
            if not w.get(m) or m in (_EXC.get(t) or {}):
                continue                  # 21/12/2026: lo excluido a mano (BA, GEV) no se vuelve a mandar a revisión
            a, md = _num(r.get(f"{m}_actual")), _num(r.get(f"{m}_mediana"))
            if not a or not md or a <= 0 or md <= 0:
                continue
            n_anios = (r.get("anios_historia") or {}).get(m) if isinstance(r.get("anios_historia"), dict) else None
            if n_anios is not None and n_anios < _MIN_ANIOS:
                continue                  # 21/12/2026: el motor no usa esa mediana propia (menos de 3 años → referencia de respaldo)
            q = a / md
            if BAJO < q < ALTO:
                continue
            pq = (paquetes or {}).get(t) or {}
            dato = comparar_dato(pq, *DATO[m][:2])
            limpio = ((r.get("limpieza") or {}).get(m) or {}).get("dato") if isinstance(r.get("limpieza"), dict) else None
            if limpio:                        # 22/12/2026: el múltiplo va sin lo extraordinario (data/limpieza.py): se compara el dato limpio
                dato = limpio
            pista = comparar_dato(pq, *PISTA[m][:2])
            precio = dato["dif"] is not None and dato["ttm"] is not None and dato["ttm"] > 0 and abs(dato["dif"]) <= PRECIO
            fuente = (r.get("fuentes") or {}).get(m) if isinstance(r.get("fuentes"), dict) else None
            if m == "ev_ebitda" and r.get("ev_ebitda_fuente"):
                fuente = r.get("ev_ebitda_fuente")
            casos.append({"ticker": t, "metodo": m, "hoy": a, "mediana": md, "veces": q, "dato": dato, "pista": pista, "fuente": fuente,
                          "resultado": "se movió el precio" if precio else "a revisión",
                          "decision": vigente(t, m, hoy, registro)})
    return casos


def _pct(x):
    return "sin dato" if x is None else f"{x * 100:+.0f} %"


def _n(x, dec=1):
    return "—" if x is None else f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def alertas(casos):
    """Alertas para el mail (solo los casos a revisión sin decisión vigente). La clave no lleva los números del día (cambian con el precio):
    el mismo caso se avisa una sola vez mientras siga marcado."""
    out = []
    for c in casos:
        if c["resultado"] != "a revisión" or c["decision"]:
            continue
        m = c["metodo"]
        d, p = c["dato"], c["pista"]
        out.append({"ticker": c["ticker"], "tipo": "control E2", "clave": f"E2|{c['ticker']}|{m}",
                    "detalle": (f"{NOMBRE[m]} de hoy {_n(c['hoy'])} contra su mediana {_n(c['mediana'])} ({_n(c['veces'], 2)} veces). "
                                f"{DATO[m][2].capitalize()} de 12 meses contra el promedio de 3 años: {_pct(d['dif'])}. "
                                f"Pista ({PISTA[m][2]}): {_pct(p['dif'])}. Primer paso: {primer_paso(c['fuente'])}. "
                                f"Salidas: mantener, promedio de 3 años, excluir hasta una fecha, corregir con el dato de la empresa o cortar la "
                                f"historia por escisión.")})
    return out


def una_metrica(filas):
    """Guille 22/12/2026: empresas valoradas con una sola métrica y por qué quedaron las demás afuera (mail de alertas, una vez por empresa)."""
    out = []
    nom = dict(NOMBRE, p_b="P/B", peg="PEG", dividend_yield="rendimiento", rend_total="rendimiento total", p_ffo="P/FFO", p_affo="P/AFFO")
    for r in filas:
        if _num(r.get("score_total")) is None or r.get("metricas_usadas") != 1 or r.get("por_ventas") is True or r.get("valor_especial") is True or r.get("escision_proforma") is True or not isinstance(r.get("detalle"), dict):
            continue
        usa = [nom.get(m, m) for m, d in r["detalle"].items() if d.get("score") is not None]
        faltan = [f"{nom.get(m, m)}: {d.get('motivo') or 'sin dato'}" for m, d in r["detalle"].items() if d.get("score") is None]
        out.append({"ticker": r.get("ticker"), "tipo": "una sola métrica", "clave": f"UNA|{r.get('ticker')}",
                    "detalle": f"se valora solo con {usa[0] if usa else '?'}. Quedaron afuera: " + "; ".join(faltan)})
    return out


# ----------------------------------------------------------------------------------------------------------------- efecto de las decisiones
def _usd_por_moneda(fila):
    """Dólares por unidad de la moneda de los estados: 1 si son en dólares; si no, el «fx spot» que la bajada anotó en moneda_nota; None si falta."""
    if (fila.get("moneda_estados") or "USD").upper() == "USD":
        return 1.0
    x = _re.search(r"fx spot ([0-9.]+)", str(fila.get("moneda_nota") or ""))
    return _num(x.group(1).rstrip(".")) if x else None


def usd_de_sa(fila, x, filas=None):
    """Dólares por unidad de la moneda en que Stock Analysis publica los estados de esa empresa (`x["mon"]`, data/limpieza_sa.json). 24/12/2026 (error corregido):
    Petrobras, Embraer y Vale presentan en dólares y Stock Analysis los pasa a reales; con el tipo de cambio de los estados de la app (1) el P/E de Petrobras
    daba 0,7 y el de Embraer 6,8. El tipo de cambio es el «fx spot» que la bajada anotó en cualquier empresa que presenta en esa moneda."""
    propia = (fila.get("moneda_estados") or "USD").upper()
    mon = str((x or {}).get("mon") or propia).upper()
    if mon == "USD":
        return 1.0
    if mon == propia:
        return _usd_por_moneda(fila)
    otras = lambda g: next((v for v in (_usd_por_moneda(f) for f in g if (f.get("moneda_estados") or "").upper() == mon) if v), None)      # noqa: E731
    v = otras(filas or ())
    if v is None:                                             # una empresa sola (actualizar_ticker.bat): el de la última corrida completa
        try:
            import json as _json
            import os as _os
            with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "cache_datos.json"), encoding="utf-8") as f:
                v = otras(_json.load(f).get("data") or [])
        except (OSError, ValueError):
            v = None
    return v


def _anotar(fila, m, texto):
    """Lo hecho en fila["revision_e2"]. 24/12/2026 (error corregido): cuando una empresa queda con su dato anterior, la columna viene vacía (None) en todas
    las filas y no se aplicaba NINGUNA decisión."""
    d = fila.get("revision_e2")
    if not isinstance(d, dict):
        d = {}
        fila["revision_e2"] = d
    d[m] = texto


def aplicar(filas, paquetes, hoy=None, registro=None):
    """Aplica en las filas (antes del puntaje) las decisiones vigentes de «promedio» y «corregir»: el múltiplo de hoy se rehace con el promedio de
    3 años o con el dato de la empresa (múltiplo × dato de 12 meses ÷ dato nuevo). Las exclusiones las aplica el motor (exclusiones()).
    Anota lo hecho en fila["revision_e2"] = {métrica: texto}. Devuelve la cantidad de cambios."""
    n = 0
    for r in filas:
        t = r.get("ticker")
        for m in METODOS:
            dec = vigente(t, m, hoy, registro)
            if not dec or dec["decision"] not in ("promedio", "mediana", "corregir"):
                if dec:
                    _anotar(r, m, f"{dec['decision']} (revisado el {_ddmmaaaa(dec.get('fecha'))})")
                continue
            a = _num(r.get(f"{m}_actual"))
            dato = comparar_dato((paquetes or {}).get(t) or {}, *DATO[m][:2])
            nuevo = {"promedio": dato["prom"], "mediana": dato["mediana"]}.get(dec["decision"], _num(dec.get("valor")))
            # 21/12/2026 (error de cuenta corregido): «múltiplo × dato de 12 meses ÷ dato nuevo» solo vale si el múltiplo de hoy sale del mismo
            # dato de 12 meses que tiene la app. Si sale de Stock Analysis (con su propio dato), se rehace directo: precio ÷ ganancia (P/E) o
            # capitalización ÷ flujo libre (P/FCF), en las que presentan en dólares; en las demás no se aplica y queda anotado.
            # 22/12/2026 (error de cuenta corregido): en el P/FCF la fuente real es fuentes["p_fcf"] (p_fcf_fuente describe la cuenta de la app aunque
            # después la pise Stock Analysis: HIMS daba 8,1 en vez de 31,4). Las que no presentan en dólares usan el tipo de cambio de la fila.
            fuente_hoy = ((r.get("fuentes") or {}).get(m) if m in ("per", "p_fcf") else "la app") or ""
            directo = m in ("per", "p_fcf") and "stock analysis" in str(fuente_hoy).lower()
            if directo:
                base = _num(r.get("precio_actual")) if m == "per" else _num(r.get("market_cap"))
                fx = _usd_por_moneda(r)
                if not fx or not base or not nuevo or nuevo <= 0:
                    _anotar(r, m, f"{dec['decision']}: no se pudo aplicar (el múltiplo sale de Stock Analysis y falta el "
                                  f"tipo de cambio de los estados o el dato nuevo)")
                    continue
                r[f"{m}_actual"] = round(base / (nuevo * fx), 3)
            elif not a or not dato["ttm"] or not nuevo or nuevo <= 0 or dato["ttm"] <= 0:
                _anotar(r, m, f"{dec['decision']}: no se pudo aplicar (falta el dato de 12 meses o el dato nuevo)")
                continue
            else:
                r[f"{m}_actual"] = round(a * dato["ttm"] / nuevo, 3)
            _anotar(r, m, f"{dec['decision']} (revisado el {_ddmmaaaa(dec.get('fecha'))}, hasta el "
                          f"{_ddmmaaaa(vencimiento(dec))}): {NOMBRE[m]} {_n(a)} → {_n(r[f'{m}_actual'])}")
            n += 1
    return n
