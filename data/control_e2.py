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
DECISIONES = ("mantener", "promedio", "excluir", "corregir", "escision")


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
    if dec.get("decision") in ("mantener", "promedio", "corregir") and dec.get("fecha"):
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
    out = {"ttm": ttm, "prom": None, "dif": None, "anios": [a for a, _ in anu]}
    if ttm is None or len(anu) < ANIOS:
        return out
    prom = sum(v for _, v in anu) / ANIOS
    out["prom"] = prom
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
        if r.get("escision_etapa") == 1:
            continue                      # «Datos insuficientes por escisión reciente»: no se valúa
        for m in METODOS:
            if not w.get(m):
                continue
            a, md = _num(r.get(f"{m}_actual")), _num(r.get(f"{m}_mediana"))
            if not a or not md or a <= 0 or md <= 0:
                continue
            q = a / md
            if BAJO < q < ALTO:
                continue
            pq = (paquetes or {}).get(t) or {}
            dato = comparar_dato(pq, *DATO[m][:2])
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


# ----------------------------------------------------------------------------------------------------------------- efecto de las decisiones
def aplicar(filas, paquetes, hoy=None, registro=None):
    """Aplica en las filas (antes del puntaje) las decisiones vigentes de «promedio» y «corregir»: el múltiplo de hoy se rehace con el promedio de
    3 años o con el dato de la empresa (múltiplo × dato de 12 meses ÷ dato nuevo). Las exclusiones las aplica el motor (exclusiones()).
    Anota lo hecho en fila["revision_e2"] = {métrica: texto}. Devuelve la cantidad de cambios."""
    n = 0
    for r in filas:
        t = r.get("ticker")
        for m in METODOS:
            dec = vigente(t, m, hoy, registro)
            if not dec or dec["decision"] not in ("promedio", "corregir"):
                if dec:
                    r.setdefault("revision_e2", {})[m] = f"{dec['decision']} (revisado el {_ddmmaaaa(dec.get('fecha'))})"
                continue
            a = _num(r.get(f"{m}_actual"))
            dato = comparar_dato((paquetes or {}).get(t) or {}, *DATO[m][:2])
            nuevo = dato["prom"] if dec["decision"] == "promedio" else _num(dec.get("valor"))
            if not a or not dato["ttm"] or not nuevo or nuevo <= 0 or dato["ttm"] <= 0:
                r.setdefault("revision_e2", {})[m] = f"{dec['decision']}: no se pudo aplicar (falta el dato de 12 meses o el dato nuevo)"
                continue
            r[f"{m}_actual"] = round(a * dato["ttm"] / nuevo, 3)
            r.setdefault("revision_e2", {})[m] = (f"{dec['decision']} (revisado el {_ddmmaaaa(dec.get('fecha'))}, hasta el "
                                                 f"{_ddmmaaaa(vencimiento(dec))}): {NOMBRE[m]} {_n(a)} → {_n(r[f'{m}_actual'])}")
            n += 1
    return n
