"""
v1.5.127 — Las 3 capas de control de los estados financieros (Guille, 13/12/2026: «vamos por las 3 capas que acabás de proponer, metele nomás»).

Capa 1 — detector de reemplazos: si Yahoo deja de mandar la fila que se usaba para un rótulo y la app pasa a otra parecida (como «Total Revenue» →
         «Operating Revenue» con las ventas), alerta por mail. Si una fila deja de venir del todo, queda el último dato bueno (bajada anterior) + alerta.
Capa 2 — cambios de más de 5 %: si un año fiscal ya guardado en el archivo histórico cambia más de 5 % de una bajada a otra, va la alerta por mail
         y se aplica la regla de Guille del 14/12 (data/control_ventas.py): mismo nombre → queda Yahoo hasta la SEC; Yahoo cambió el nombre → Stock
         Analysis hasta la SEC; filas que la SEC no informa → revisar a mano. Las ventas tienen su propio control (data/control_ventas.py). No se miran cambios chicos en plata:
         menos de 0,5 % de las ventas de ese año (MATERIAL), para que una fila de cifras chicas no llene el mail.
Capa 3 — doble confirmación con Stock Analysis de las filas clave (data/stockanalysis.FILAS_SA). PRIMERA ETAPA: solo medición, sin cambiar datos
         ni mandar mail; el informe (data/medicion_sa.json y el resumen de la bajada) dice fila por fila cuánto coinciden. Con eso se decide con
         Guille cómo se enciende cada fila (como las ventas: parche de Stock Analysis + mail + SEC), porque cada fuente arma algunas filas a su manera
         (los bancos: Stock Analysis resta las provisiones a las ventas).
"""
import math as _math
import json
import os

UMBRAL = 0.05                     # Guille 13/12: más de 5 %
MATERIAL = 0.005                  # diferencias de menos de 0,5 % de las ventas del año no se avisan (filas chicas)
GRUPOS = ("resultados", "balance", "flujo")
TIPOS_MONTO = ("m", "t")          # las cifras por acción, cantidades y tasas tienen sus propios controles
SIN_CAPA2 = {"Ingresos", "EBITDA", "Resultado operativo oficial"}  # ventas: data/control_ventas.py; EBITDA: es cuenta de la app (sus dos partes se controlan solas)
RUTA_MEDICION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medicion_sa.json")


def _m(v, mon):
    return f"{v / 1e6:,.0f} millones de {mon}".replace(",", ".")


def _filas(est, g):
    t = (est or {}).get(g) or {}
    return t.get("anios") or [], {f[0]: (list(f[1]), f[2] if len(f) > 2 else "m") for f in t.get("filas") or []}


def _poner(est, g, rot, a, v, fuente, tipo):
    from data import yahoo_extra as YX
    YX._poner(est, g, rot, a, v, fuente, tipo)


# --- capa 1 -----------------------------------------------------------------------------------------------------------------------------------
def capa1(ticker, nuevo, viejo, fecha_vieja=""):
    """Compara qué fila de Yahoo se usó para cada rótulo con la bajada anterior. Devuelve (alertas, cambiados, en_reemplazo):
    `cambiados` = rótulos cuya fila de Yahoo cambió de nombre o dejó de venir (regla del 14/12: ahí se activa Stock Analysis hasta la SEC);
    `en_reemplazo` = rótulos que hoy salen de una fila de reemplazo (no la primera de ESTADOS, como «Normalized EBITDA» en lugar de «EBITDA»).
    Las filas que dejaron de venir se agregan vacías para que la capa 2 las complete (Stock Analysis o el último dato bueno)."""
    from data import yahoo_extra as YX
    alertas, cambiados, en_reemplazo = [], set(), set()
    if not nuevo:
        return alertas, cambiados, en_reemplazo
    cn = nuevo.get("claves") or {}
    cv = (viejo or {}).get("claves") or {}
    for g in GRUPOS:
        primeras = {rot: claves[0] for rot, claves, _t in YX.ESTADOS.get(g, (None, []))[1]} if g in YX.ESTADOS else {}
        for rot, k in (cn.get(g) or {}).items():
            if primeras.get(rot) and k != primeras[rot]:
                en_reemplazo.add(rot)
            kv = (cv.get(g) or {}).get(rot)
            if kv and kv != k:
                cambiados.add(rot)
                if k == primeras.get(rot):                 # 24/12/2026: volvió la fila principal (Total Revenue con yfinance 1.9): no hay nada que avisar;
                    continue                               # si una cifra cambió, el control de abajo la compara y ese caso sí va al mail
                alertas.append({"ticker": ticker, "tipo": "fila de Yahoo cambiada", "detalle": (
                    f"{rot}: Yahoo dejó de mandar «{kv}» y pasó a «{k}»; se compara con Stock Analysis hasta confirmarlo con la SEC")})
        if not viejo:
            continue
        an_n, fn = _filas(nuevo, g)
        _an_v, fv = _filas(viejo, g)
        for rot, (_vals_v, tipo) in fv.items():
            if rot in fn or tipo not in TIPOS_MONTO or not an_n:
                continue
            tabla = nuevo.setdefault(g, {"anios": an_n, "filas": []})
            tabla.setdefault("filas", []).append((rot, [None] * len(an_n), tipo))
            cambiados.add(rot)
            alertas.append({"ticker": ticker, "tipo": "fila de Yahoo faltante", "detalle": (
                f"{rot}: Yahoo dejó de mandar la fila; se usa Stock Analysis si lo tiene o el último dato bueno")})
    return alertas, cambiados, en_reemplazo


def completar_faltantes(ticker, nuevo, viejo, fecha_vieja=""):
    """Después de la capa 2: lo que sigue vacío en una fila que la bajada anterior tenía → último dato bueno. Devuelve alertas."""
    alertas = []
    if not nuevo or not viejo:
        return alertas
    for g in GRUPOS:
        an_n, fn = _filas(nuevo, g)
        an_v, fv = _filas(viejo, g)
        for rot, (vals_n, tipo) in fn.items():
            if rot not in fv or tipo not in TIPOS_MONTO or any(v is not None for v in vals_n):
                continue
            puestos = []
            for a, v in zip(an_v, fv[rot][0]):
                if isinstance(a, int) and a in an_n and v is not None:
                    _poner(nuevo, g, rot, a, v, f"dato anterior ({fecha_vieja or 'bajada anterior'}): Yahoo dejó de mandar la fila", tipo)
                    puestos.append(str(a))
            if puestos:
                alertas.append({"ticker": ticker, "tipo": "dato anterior", "detalle": f"{rot}: queda el último dato bueno ({', '.join(puestos)})"})
    return alertas


def corregir_a_mano(ticker, nuevo, corr=None):
    """24/12/2026: pone las correcciones con fuente de data/correcciones_estados.json apenas llega la bajada, antes de los demás pasos, así lo que se calcula
    después (ganancia por acción del negocio que sigue, ratios) ya las usa. Las de los 12 meses llevan «fin_12m» y valen solo mientras la columna termine en
    esa fecha. Devuelve las filas corregidas."""
    from data import control_ventas as CV
    hechos = []
    for c in (CV.correcciones() if corr is None else corr).values():
        if c.get("ticker") != str(ticker).upper() or not nuevo or (nuevo.get("moneda") or "USD") != c.get("moneda"):
            continue
        if c.get("fin_12m") and str(nuevo.get("fin_12m"))[:10] != c["fin_12m"]:
            continue
        g, rot, a = CV._grupo(c["fila"]), c["fila"], c["anio"]
        anios, filas = _filas(nuevo, g)
        if a not in anios:
            continue
        if rot not in filas:
            nuevo[g]["filas"].append((rot, [None] * len(anios), "m"))
            filas = _filas(nuevo, g)[1]
        if filas[rot][0][list(anios).index(a)] != c["valor_final"]:
            _poner(nuevo, g, rot, a, c["valor_final"], f"{c['estado']} ({c.get('resuelto', '')})", filas[rot][1])
            hechos.append(f"{rot} {a}")
    if any(h.startswith(("Depreciación", "Resultado operativo")) for h in hechos):      # el EBITDA es una cuenta con esos dos renglones
        from data import yahoo_extra as YX
        YX.ebitda_propio(nuevo, (nuevo.get("fuentes") or {}).get("familia_ebitda"))
    return hechos


CAJA_ROT = "Caja e inversiones de corto plazo"


def caja_de_la_misma_fuente(nuevo):
    """25/12/2026 (error corregido): si la caja de los años sale de Stock Analysis (Nu, Guille 15/12/2026), la del último trimestre no puede venir de Yahoo: son
    dos definiciones y parecía que la caja saltaba de 16.332 a 22.290 millones. Sin una corrección con fuente, el trimestre queda vacío."""
    anios, filas = _filas(nuevo, "balance")
    fu = ((nuevo or {}).get("fuentes") or {}).get(CAJA_ROT) or {}
    if len(anios) < 2 or not isinstance(anios[0], str) or CAJA_ROT not in filas or filas[CAJA_ROT][0][0] is None:
        return False
    if not str(fu.get(anios[1]) or fu.get(str(anios[1])) or "").startswith("Stock Analysis") or str(fu.get(anios[0]) or "").startswith(("corrección a mano", "Stock Analysis")):
        return False
    _poner(nuevo, "balance", CAJA_ROT, anios[0], None, "vacía: Yahoo mide otra cosa que la fuente de los años (Stock Analysis)", "m")
    return True


def _flujo_de_la_sec(nuevo, sec):
    """Flujo de 12 meses según la SEC cuando las dos cuentas de Yahoo no coinciden (Yahoo → SEC → Stock Analysis). Solo si en el último año fiscal la SEC y
    Yahoo dan lo mismo (2 %). `sec`: función(fecha de cierre) -> sec.flujo_12m. Devuelve las filas cambiadas."""
    anios, filas = _filas(nuevo, "flujo")
    ttm, fy = next((a for a in anios if isinstance(a, str)), None), next((a for a in anios if isinstance(a, int)), None)
    if not sec or not ttm or not fy or not nuevo.get("fin_12m"):
        return []
    try:
        d = sec(nuevo["fin_12m"]) or {}
    except Exception:  # noqa: BLE001
        return []
    o, c = "Flujo de efectivo operativo", "Inversión en activos fijos (CAPEX)"
    y = filas[o][0][anios.index(fy)] if o in filas else None
    if o not in d or not y or abs((d[o][1].get(fy) or 0) - y) > 0.02 * abs(y):
        return []
    _poner(nuevo, "flujo", o, ttm, d[o][0], "SEC (año + acumulado − acumulado del año anterior; las dos cuentas de Yahoo no coinciden)", filas[o][1])
    hechos = [o]
    y = filas[c][0][anios.index(fy)] if c in filas else None
    if c in d and y and abs((d[c][1].get(fy) or 0) - abs(y)) <= 0.02 * abs(y):
        _poner(nuevo, "flujo", c, ttm, -abs(d[c][0]), "SEC (año + acumulado − acumulado del año anterior; las dos cuentas de Yahoo no coinciden)", filas[c][1])
        hechos.append(c)
    capex = _filas(nuevo, "flujo")[1].get(c)
    capex = capex[0][anios.index(ttm)] if capex else None
    if "Flujo de efectivo libre" in filas:
        _poner(nuevo, "flujo", "Flujo de efectivo libre", ttm, d[o][0] - abs(capex or 0), "cuenta de la app: flujo operativo − CAPEX (SEC)", "m")
        hechos.append("Flujo de efectivo libre")
    return hechos


def arbitrar_12m(nuevo, sa_estados, sec=None):
    """24/12/2026 (error corregido): cuando la suma de los cuatro trimestres y los 12 meses que publica Yahoo no coinciden (una empresa que se partió vuelve a
    presentar solo algunos trimestres), Yahoo tiene un error y manda Stock Analysis (regla de fuentes de Guille). DuPont: flujo operativo 204 millones
    sumando trimestres, 2.646 según los 12 meses de Yahoo y 903 en Stock Analysis (904 en los nueve meses que presentó). Solo si las dos fuentes hablan
    de los mismos 12 meses (el resultado neto coincide). Devuelve las filas cambiadas."""
    grupos = (nuevo or {}).pop("_dudoso", None) or []
    hechos = []
    if not grupos:
        return hechos
    if "flujo" in grupos:
        hechos = _flujo_de_la_sec(nuevo, sec)                 # 24/12/2026: primero la SEC (DuPont: 1.129 y no 903)
        if hechos:
            grupos = [g for g in grupos if g != "flujo"]
            if not grupos:
                return hechos
    an, fr = _filas(nuevo, "resultados")
    ttm = next((a for a in an if isinstance(a, str) and a.endswith("(TTM)")), None)
    n = fr["Resultado neto"][0][an.index(ttm)] if ttm and "Resultado neto" in fr else None
    s = (((sa_estados or {}).get("resultados") or {}).get("Resultado neto") or {}).get("ttm")
    if not sa_estados or (sa_estados.get("moneda") or "USD") != (nuevo.get("moneda") or "USD") or n is None or s is None \
            or abs(n - s) > 0.02 * max(abs(n), abs(s)):
        # Stock Analysis no contestó (o habla de otros 12 meses): el flujo que se aleja al doble o a la mitad del año queda vacío antes que mal
        if "flujo" in grupos:
            anios, filas = _filas(nuevo, "flujo")
            t2, fy = next((a for a in anios if isinstance(a, str)), None), next((a for a in anios if isinstance(a, int)), None)
            o = filas.get("Flujo de efectivo operativo")
            if t2 and fy and o and o[0][anios.index(t2)] and o[0][anios.index(fy)] and \
                    not 0.5 <= o[0][anios.index(t2)] / o[0][anios.index(fy)] <= 2:
                for rot in ("Flujo de efectivo operativo", "Flujo de efectivo libre"):
                    if rot in filas:
                        _poner(nuevo, "flujo", rot, t2, None, "sin dato: las dos cuentas de 12 meses de Yahoo no coinciden y Stock Analysis no contestó", filas[rot][1])
                        hechos.append(rot)
        return hechos
    ct, ds, ne, ve = (fr[r][0][an.index(ttm)] if r in fr else None for r in (
        "Resultado de operaciones continuas", "Resultado de operaciones discontinuadas", "Resultado neto", "Ingresos"))
    partes_ok = None not in (ct, ds, ne, ve) and abs(ct + ds - ne) <= 0.03 * abs(ve)      # IFF: el negocio que sigue y el vendido suman el total
    for g in grupos:
        anios, filas = _filas(nuevo, g)
        if ttm not in anios:
            continue
        for rot, x in (sa_estados.get(g) or {}).items():
            if rot not in filas or rot in SIN_CAPA2 or x.get("ttm") is None or (partes_ok and rot.startswith("Resultado de operaciones")):
                continue
            vals, tipo = filas[rot]
            v = vals[anios.index(ttm)]
            fy = next((a for a in anios if isinstance(a, int)), None)
            y, z = (vals[anios.index(fy)] if fy is not None else None), (x.get("anios") or {}).get(fy)
            w = -x["ttm"] if (y and z and y * z < 0) else x["ttm"]          # Stock Analysis da los intereses en negativo y la app en positivo
            misma = bool(y and z and abs(abs(y) / abs(z) - 1) <= UMBRAL)          # las dos miden lo mismo en el último año fiscal
            lejos = lambda q: abs(_math.log(abs(q) / abs(y))) if (q and y) else 9.0       # noqa: E731
            raro = bool(y and v and lejos(v) > _math.log(2) and lejos(w) < lejos(v))      # Yahoo da más del doble o menos de la mitad del año
            if v is None or ((misma or raro) and abs(v - w) > UMBRAL * max(abs(v), abs(w))):
                _poner(nuevo, g, rot, ttm, w, f"Stock Analysis (las dos cuentas de 12 meses de Yahoo no coinciden; daba {v:,.0f})".replace(",", ".")
                       if v is not None else "Stock Analysis (las dos cuentas de 12 meses de Yahoo no coinciden)", tipo)
                hechos.append(rot)
    if "flujo" in grupos and any(r in hechos for r in ("Flujo de efectivo operativo", "Inversión en activos fijos (CAPEX)")):
        anios, filas = _filas(nuevo, "flujo")
        i = anios.index(ttm)
        o, c = (filas[r][0][i] if r in filas else None for r in ("Flujo de efectivo operativo", "Inversión en activos fijos (CAPEX)"))
        if o is not None and "Flujo de efectivo libre" in filas:
            _poner(nuevo, "flujo", "Flujo de efectivo libre", ttm, o - abs(c or 0), "cuenta de la app: flujo operativo − CAPEX (Stock Analysis)", "m")
            hechos.append("Flujo de efectivo libre")
    return hechos


def _mismos_12m(nuevo, sa_estados):
    """¿Los 12 meses de Yahoo y los de Stock Analysis terminan en la misma fecha? (sin alguna de las dos fechas, se da por bueno)."""
    import datetime as _dt
    try:
        a, b = (_dt.date.fromisoformat(str(x)[:10]) for x in ((nuevo or {}).get("fin_12m"), (sa_estados or {}).get("fin_12m")))
        return abs((a - b).days) <= 20
    except ValueError:
        return True


INTERESES = "Gasto por intereses"
SIN_INTERESES_SA = {"WB": "Weibo publica los intereses una vez por año: los trimestres son «intereses y otros resultados, neto» (6-K del 17/11/2026)",
                    "NEE": "Stock Analysis da un solo trimestre (585 millones)", "TM": "ver SIN_INTERESES_12M"}
SIN_INTERESES_12M = {"TM": "en el semestre a septiembre de 2026 el renglón de Toyota suma la pérdida por separar Hino (95.445 millones de yenes) y otras que no son "
                           "intereses (6-K del 27/11/2026): 492.457 millones en seis meses contra 60.293 en todo el año anterior"}
SALTO_INTERESES, DIF_INTERESES = (0.6, 1.6), 0.25


def _intereses_raros(nuevo, sa_estados, sec=None, ticker=None):
    """24/12/2026 (error corregido): intereses de 12 meses de Yahoo que saltan contra los del último año (menos de 0,6 o más de 1,6 veces) y no cierran con la SEC:
    Marvell 439,5 millones (a un trimestre le puso 256; la SEC da 216,4). Va la SEC y, si no tiene, Stock Analysis (Novo Nordisk), siempre que en el último año
    fiscal digan lo mismo que Yahoo. Si las otras fuentes confirman el salto (NVIDIA, Meta, Alphabet, que tomaron deuda), queda Yahoo."""
    anios, filas = _filas(nuevo, "resultados")
    ttm, fy = next((a for a in anios if isinstance(a, str)), None), next((a for a in anios if isinstance(a, int)), None)
    if INTERESES not in filas or not ttm or not fy:
        return []
    vals, tipo = filas[INTERESES]
    v, y = vals[anios.index(ttm)], vals[anios.index(fy)]
    if v is None or not y:
        return []
    if str(ticker or "").upper() in SIN_INTERESES_12M:
        _poner(nuevo, "resultados", INTERESES, ttm, None, "sin dato: " + SIN_INTERESES_12M[str(ticker).upper()], tipo)
        return [INTERESES]
    if SALTO_INTERESES[0] <= abs(v / y) <= SALTO_INTERESES[1]:
        return []
    try:
        d = (sec(nuevo["fin_12m"]) or {}).get(INTERESES) if sec and nuevo.get("fin_12m") else None
    except Exception:  # noqa: BLE001
        d = None
    x, fuente = None, ""
    if d and d[0] and d[0] > 0 and abs(abs(d[1].get(fy) or 0) / abs(y) - 1) <= 0.03:
        x, fuente = abs(d[0]), "SEC (año + acumulado − acumulado del año anterior; los de Yahoo no cierran)"
    elif sa_estados and (sa_estados.get("moneda") or "USD") == (nuevo.get("moneda") or "USD") and _mismos_12m(nuevo, sa_estados):
        z = (sa_estados.get("resultados") or {}).get(INTERESES) or {}
        if z.get("ttm") and abs(abs((z.get("anios") or {}).get(fy) or 0) / abs(y) - 1) <= UMBRAL:
            x, fuente = abs(z["ttm"]), "Stock Analysis (los de Yahoo no cierran; el año coincide)"
    if not x or abs(abs(v) / x - 1) <= DIF_INTERESES:
        return []
    _poner(nuevo, "resultados", INTERESES, ttm, x if y > 0 else -x, fuente, tipo)
    return [INTERESES]


def _intereses_de_la_sec(nuevo, sec):
    """Los intereses de 12 meses que Yahoo deja vacíos, de la SEC, si el último año fiscal coincide (2 %)."""
    anios, filas = _filas(nuevo, "resultados")
    ttm, fy = next((a for a in anios if isinstance(a, str)), None), next((a for a in anios if isinstance(a, int)), None)
    if sec is None or INTERESES not in filas or not ttm or not fy or not nuevo.get("fin_12m"):
        return []
    vals, tipo = filas[INTERESES]
    y = vals[anios.index(fy)]
    if vals[anios.index(ttm)] is not None or not y:
        return []
    try:
        d = (sec(nuevo["fin_12m"]) or {}).get(INTERESES)
    except Exception:  # noqa: BLE001
        return []
    if not d or abs(abs(d[1].get(fy) or 0) - abs(y)) > 0.02 * abs(y) or not d[0]:
        return []
    _poner(nuevo, "resultados", INTERESES, ttm, abs(d[0]) if y > 0 else -abs(d[0]), "SEC (año + acumulado − acumulado del año anterior; Yahoo no lo trae)", tipo)
    return [INTERESES]


def completar_12m(nuevo, sa_estados, sec=None, ticker=None):
    """24/12/2026 (regla de fuentes de Guille del 12/12: lo que Yahoo no trae, Stock Analysis): casilleros vacíos de la columna de 12 meses (Yahoo deja sin
    dato el último trimestre de algunas: Trip.com, sin resultado neto; Alibaba, sin CAPEX). Solo si en el último año fiscal las dos fuentes dan lo mismo
    (5 %): así la columna no mezcla definiciones. Devuelve las filas completadas."""
    hechos = []
    if not nuevo:
        return hechos
    hechos += _intereses_raros(nuevo, sa_estados, sec, ticker) + _intereses_de_la_sec(nuevo, sec if str(ticker or "").upper() not in SIN_INTERESES_12M else None)
    if (sa_estados or {}).get("moneda", "USD") != (nuevo.get("moneda") or "USD"):
        sa_estados = None
    if sa_estados and not _mismos_12m(nuevo, sa_estados):
        sa_estados = None                  # Trip.com: Yahoo va por junio y Stock Analysis por septiembre: entraba el resultado neto de otro período
    for g in GRUPOS if sa_estados else ():
        anios, filas = _filas(nuevo, g)
        ttm = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)
        fy = next((a for a in anios if isinstance(a, int)), None)
        if ttm is None or fy is None:
            continue
        for rot, x in (sa_estados.get(g) or {}).items():
            if rot not in filas or rot in SIN_CAPA2 or (rot == INTERESES and str(ticker or "").upper() in SIN_INTERESES_SA):
                continue
            vals, tipo = filas[rot]
            y, s, s12 = vals[anios.index(fy)], (x.get("anios") or {}).get(fy), x.get("ttm")
            if vals[anios.index(ttm)] is not None or not y or not s or s12 is None or abs(abs(y) / abs(s) - 1) > (UMBRAL_CAPEX if rot == CAPEX else UMBRAL):
                continue
            _poner(nuevo, g, rot, ttm, s12 if y * s > 0 else -s12, "Stock Analysis (Yahoo no trae los 12 meses; el año coincide)", tipo)
            hechos.append(rot)
    if CAPEX in hechos:
        libre_12m(nuevo)
    else:                                  # sin el CAPEX de los 12 meses, el flujo libre de Yahoo mezcla períodos: vacío antes que mal
        anios, filas = _filas(nuevo, "flujo")
        ttm, fy = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None), next((a for a in anios if isinstance(a, int)), None)
        c, li = filas.get(CAPEX), filas.get("Flujo de efectivo libre")
        if ttm and fy and c and li and c[0][anios.index(ttm)] is None and c[0][anios.index(fy)] and li[0][anios.index(ttm)] is not None:
            _poner(nuevo, "flujo", "Flujo de efectivo libre", ttm, None, "sin dato: ni Yahoo ni Stock Analysis traen el CAPEX de los 12 meses", li[1])
            hechos.append("Flujo de efectivo libre")
    return hechos


CAPEX = "Inversión en activos fijos (CAPEX)"
UMBRAL_CAPEX = 0.25          # el CAPEX de Yahoo y el de Stock Analysis difieren en si restan las ventas de activos (JD: 14.184 contra 17.394 millones)


def libre_12m(nuevo):
    """24/12/2026 (error corregido): sin el CAPEX de 12 meses, el flujo libre que manda Yahoo le resta el del último año (JD: 26.260 millones; la empresa informó
    18.803 y con el CAPEX de los 12 meses da 14.887). Flujo libre de 12 meses = operativo − CAPEX de los mismos 12 meses."""
    anios, filas = _filas(nuevo, "flujo")
    ttm = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)
    if ttm is None or not all(r in filas for r in ("Flujo de efectivo operativo", CAPEX, "Flujo de efectivo libre")):
        return False
    i = anios.index(ttm)
    o, c = filas["Flujo de efectivo operativo"][0][i], filas[CAPEX][0][i]
    if o is None or c is None:
        return False
    _poner(nuevo, "flujo", "Flujo de efectivo libre", ttm, o - abs(c), "cuenta de la app: flujo operativo − CAPEX de los mismos 12 meses (CAPEX de Stock Analysis)",
           filas["Flujo de efectivo libre"][1])
    return True


ANIO_A_MEDIAS = 0.4          # un año con más de 40 % de sus renglones vacíos (los que sí tiene un año vecino) está cargado a medias


def completar_anio(nuevo, sa_estados):
    """24/12/2026 (error corregido; regla de fuentes de Guille del 12/12): Yahoo carga a medias el año que una empresa vuelve a presentar (Harmony y BrasilAgro
    2025: sin resultado neto, flujo ni balance). Esos renglones van con Stock Analysis si en un año vecino las dos fuentes dan lo mismo (5 %), así no se
    mezclan definiciones. No pisa ningún dato. Devuelve [«renglón año»]."""
    hechos = []
    if not nuevo or not sa_estados or (sa_estados.get("moneda") or "USD") != (nuevo.get("moneda") or "USD"):
        return hechos
    for g in GRUPOS:
        anios, filas = _filas(nuevo, g)
        for a in [x for x in anios if isinstance(x, int)]:
            i, vec = anios.index(a), [anios.index(b) for b in (a - 1, a + 1) if b in anios]
            tienen = [r for r, (v, _t) in filas.items() if any(v[k] is not None for k in vec)]
            vacios = [r for r in tienen if filas[r][0][i] is None]
            if len(tienen) < 6 or len(vacios) <= ANIO_A_MEDIAS * len(tienen):
                continue
            for rot in vacios:
                x = ((sa_estados.get(g) or {}).get(rot) or {}).get("anios") or {}
                y = x.get(a)
                signo = [filas[rot][0][k] * x[anios[k]] for k in vec if filas[rot][0][k] and x.get(anios[k])
                         and abs(abs(filas[rot][0][k]) / abs(x[anios[k]]) - 1) <= UMBRAL]
                if y is None or not signo:
                    continue
                _poner(nuevo, g, rot, a, y if signo[0] > 0 else -y, "Stock Analysis (Yahoo cargó este año a medias; el año vecino coincide)", filas[rot][1])
                hechos.append(f"{rot} {a}")
    return hechos


PARTE_CHICA = 0.5                  # la parte que falta es la menor: en Interactive Brokers la «de largo plazo» de Yahoo son títulos que prestó, no deuda


PRESTADOS = 50                     # de largo plazo 50 veces la deuda total: títulos que el broker tomó prestados, no deuda (Interactive Brokers)


def deuda_por_partes(nuevo, sa_estados=None):
    """24/12/2026 (error corregido): deuda total que no es la suma de la de corto y la de largo plazo que se muestran al lado (ADP 2023 y 2024). Si es igual a una
    sola de las dos y Stock Analysis queda más cerca de la suma, va la suma. Si el que está bien es el total, se corrige la de largo plazo: lo que queda
    (Ferrari 2023: 1.599 millones y no 2.477) o vacía (Lithium Argentina e Interactive Brokers 2022 y 2023). Sin total y con las partes
    (BlackBerry), la suma. Devuelve las columnas corregidas."""
    anios, filas = _filas(nuevo, "balance")
    t, c, l = (filas.get(k, (None,))[0] for k in ("Deuda total", "Deuda de corto plazo", "Deuda de largo plazo"))
    if not anios or t is None or (c is None and l is None):
        return []
    s = (((sa_estados or {}).get("balance") or {}).get("Deuda total") or {}) if ((sa_estados or {}).get("moneda") or "USD") == (nuevo.get("moneda") or "USD") else {}
    por_anio, hechos = {str(k): v for k, v in (s.get("anios") or {}).items()}, []
    for i, a in enumerate(anios):
        x, y = (c[i] if c else None), (l[i] if l else None)
        suma = (x or 0) + (y or 0)
        if suma <= 0:
            continue
        if t[i] is None:
            _poner(nuevo, "balance", "Deuda total", a, suma, "cuenta: deuda de corto + largo plazo (Yahoo no trae el total)", "m")
            hechos.append(str(a))
            continue
        z = por_anio.get(str(a)) if isinstance(a, int) else s.get("ttm")
        if None not in (x, y) and suma > 1.10 * t[i] > 0 and (y > PRESTADOS * t[i] or not (z and abs(z - suma) < abs(z - t[i]))):      # el total está bien; sobra en el largo plazo
            if abs(x - t[i]) <= 0.01 * t[i]:                            # todo era de corto plazo (Lithium Argentina) o son títulos prestados y no deuda (IBKR)
                _poner(nuevo, "balance", "Deuda de largo plazo", a, None, "vacía: Yahoo ponía una cifra que no entra en la deuda total", "m")
                fn = filas.get("Deuda neta")
                caja = (filas.get("Caja e inversiones de corto plazo") or (None,))[0]
                if fn and fn[0][i] is not None and fn[0][i] > t[i]:
                    _poner(nuevo, "balance", "Deuda neta", a, None if not caja or caja[i] is None else t[i] - caja[i], "cuenta: deuda total − caja", "m")
                hechos.append(str(a))
            elif x < t[i]:                                              # Ferrari 2023: la de largo plazo es lo que queda del total
                _poner(nuevo, "balance", "Deuda de largo plazo", a, t[i] - x, "cuenta: deuda total − deuda de corto plazo (Yahoo repetía el total)", "m")
                hechos.append(str(a))
            continue
        if None in (x, y) or not z or abs(t[i] - suma) <= 0.01 * suma or min(abs(t[i] - x), abs(t[i] - y)) > 0.01 * abs(t[i]) or t[i] < PARTE_CHICA * suma:
            continue
        if abs(z - suma) < abs(z - t[i]):
            _poner(nuevo, "balance", "Deuda total", a, suma, "cuenta: deuda de corto + largo plazo (el total de Yahoo era una sola de las dos; Stock Analysis lo confirma)", "m")
            hechos.append(str(a))
    return hechos


# 25/12/2026 (tanda 4): renglones que Yahoo da mal o a medias en una empresa. Van con Stock Analysis en TODAS las columnas, así no se mezclan definiciones.
DE_SA = {
    "LREN3": {"Resultado operativo": "Yahoo deja gastos afuera: en 2025 da 3.458 millones de reales y Lojas Renner ganó 1.715 antes de impuestos"},
    "HAPV3": {CAPEX: "Yahoo no lo trae desde 2025 y antes da solo una parte"},
}


def renglones_de_sa(ticker, nuevo, sa_estados):
    """Pone los renglones de DE_SA de esa empresa. Devuelve [«renglón columna»]."""
    hechos = []
    if not nuevo or (sa_estados or {}).get("moneda", "USD") != (nuevo.get("moneda") or "USD"):
        return hechos
    for rot in DE_SA.get(str(ticker or "").upper(), {}):
        for g in GRUPOS:
            x = (sa_estados.get(g) or {}).get(rot)
            anios, filas = _filas(nuevo, g)
            if not x or not anios:
                continue
            if rot not in filas:
                nuevo[g]["filas"].append((rot, [None] * len(anios), "m"))
            for a in anios:
                v = x.get("ttm") if isinstance(a, str) else (x.get("anios") or {}).get(a)
                _poner(nuevo, g, rot, a, v, "Stock Analysis" if v is not None else "sin dato en Stock Analysis (el de Yahoo no sirve)", "m")
                hechos.append(f"{rot} {a}")
    if any(h.startswith("Resultado operativo") for h in hechos):
        from data import yahoo_extra as YX
        YX.ebitda_propio(nuevo, "yahoo")                       # con el resultado operativo que se acaba de poner
    if any(h.startswith(CAPEX) for h in hechos):
        anios, f = _filas(nuevo, "flujo")
        for i, a in enumerate(anios):
            o, c = (f.get(k, (None,))[0] for k in ("Flujo de efectivo operativo", CAPEX))
            if o and c and o[i] is not None:
                _poner(nuevo, "flujo", "Flujo de efectivo libre", a, o[i] - abs(c[i]) if c[i] is not None else None, "cuenta de la app: flujo operativo − CAPEX", "t")
    return hechos


def deuda_de_sa(nuevo, sa_estados):
    """25/12/2026 (E.ON): Yahoo no trae ningún renglón de deuda (ni total, ni de corto, ni de largo plazo); va la de Stock Analysis. Devuelve las columnas."""
    anios, filas = _filas(nuevo, "balance")
    if not anios or (sa_estados or {}).get("moneda", "USD") != (nuevo.get("moneda") or "USD") or any(
            v is not None for k in ("Deuda total", "Deuda de corto plazo", "Deuda de largo plazo") for v in filas.get(k, ([],))[0]):
        return []
    x = (sa_estados.get("balance") or {}).get("Deuda total") or {}
    vals = {a: (x.get("ttm") if isinstance(a, str) else (x.get("anios") or {}).get(a)) for a in anios}
    if not any(vals.values()):
        return []
    if "Deuda total" not in filas:
        nuevo["balance"]["filas"].append(("Deuda total", [None] * len(anios), "m"))
    for a, v in vals.items():
        if v is not None:
            _poner(nuevo, "balance", "Deuda total", a, v, "Stock Analysis (Yahoo no trae la deuda de esta empresa)", "m")
    return [str(a) for a, v in vals.items() if v is not None]


def columnas_que_faltan(nuevo, sa_estados):
    """25/12/2026 (Panasonic): el último año y los 12 meses están en los resultados y en el balance, pero Yahoo todavía no cargó el flujo de ese año. Se abre la
    columna y se completa con Stock Analysis si en el año anterior las dos fuentes dan lo mismo (5 %; el CAPEX, 25 %). Devuelve las columnas abiertas."""
    if not nuevo or not sa_estados or (sa_estados.get("moneda") or "USD") != (nuevo.get("moneda") or "USD"):
        return []
    ar, _f = _filas(nuevo, "resultados")
    af, filas = _filas(nuevo, "flujo")
    faltan = [a for a in ar if a not in af and (isinstance(a, str) or (af and a > max(x for x in af if isinstance(x, int))))]
    op = (sa_estados.get("flujo") or {}).get("Flujo de efectivo operativo") or {}
    faltan = [a for a in faltan if (op.get("ttm") if isinstance(a, str) else (op.get("anios") or {}).get(a)) is not None]
    if not faltan or not af:
        return []
    ult = max(a for a in af if isinstance(a, int))
    t = nuevo["flujo"]
    t["anios"] = faltan + list(af)
    t["filas"] = [tuple([f[0], [None] * len(faltan) + list(f[1])] + list(f[2:])) for f in t["filas"]]
    for rot, x in (sa_estados.get("flujo") or {}).items():
        if rot not in filas:
            continue
        y, s = filas[rot][0][list(af).index(ult)], (x.get("anios") or {}).get(ult)
        if not y or not s or abs(abs(y) / abs(s) - 1) > (UMBRAL_CAPEX if rot == CAPEX else UMBRAL):
            continue
        for a in faltan:
            v = x.get("ttm") if isinstance(a, str) else (x.get("anios") or {}).get(a)
            if v is not None:
                _poner(nuevo, "flujo", rot, a, v if y * s > 0 else -v, f"Stock Analysis (Yahoo todavía no cargó esa columna; {ult} coincide)", filas[rot][1])
    an, f = _filas(nuevo, "flujo")
    for a in faltan:
        i = an.index(a)
        o, c = (f.get(k, ([None] * len(an),))[0][i] for k in ("Flujo de efectivo operativo", CAPEX))
        if o is not None and c is not None:
            _poner(nuevo, "flujo", "Flujo de efectivo libre", a, o - abs(c), "cuenta de la app: flujo operativo − CAPEX (Stock Analysis)", "t")
    from data import yahoo_extra as YX
    YX.ebitda_propio(nuevo, (nuevo.get("fuentes") or {}).get("familia_ebitda"))
    return [str(a) for a in faltan]


BRUTA_PROPIA = {"LND"}               # BrasilAgro (IFRS, agro): su utilidad bruta incluye la venta de campos y el cambio de valor de los cultivos, como la informa
CIERRA = 0.03                         # hasta 3 % puede ser otro ingreso que entra en el total y no en la utilidad bruta (Deere, Welltower, Moderna, Realty Income)
BRUTA_JUSTA = {"CAR": 0.005}          # Avis: el costo es la depreciación más los intereses de sus autos (2024: 2.976 + 941 = 3.917 millones); el de Yahoo no cierra en ningún año
#                                       y con el 3 % se arreglaban 2022 y 2023 y quedaban con otra cuenta 2024, 2025 y los 12 meses (25/12/2026)


def bruta_que_cierra(nuevo, ticker=None):
    """24/12/2026 (error corregido): ingresos − costo de ventas tiene que dar la utilidad bruta que se muestra al lado. Donde no da (Avis 2022 y 2023, GeoPark en los
    12 meses, Hut 8), se rehace la que no cierra con el resto de la columna: si con «ingresos − costo» se llega al resultado operativo de la app, la utilidad
    bruta; si se llega con la utilidad bruta que había, el costo. Devuelve las columnas corregidas."""
    from data import yahoo_extra as YX
    if str(ticker or "").upper() in BRUTA_PROPIA or not nuevo:
        return []
    vis = YX.operativo_unico(nuevo)
    anios, f = _filas(nuevo, "resultados")
    if not anios or not all(k in f for k in ("Ingresos", "Costo de ventas", "Utilidad bruta")):
        return []
    op = dict(zip(vis["resultados"]["anios"], next((x[1] for x in vis["resultados"]["filas"] if x[0] == "Resultado operativo"), [None] * len(anios))))
    gas, hechos = (f.get("Gastos operativos") or ([None] * len(anios),))[0], []
    tope = BRUTA_JUSTA.get(str(ticker or "").upper(), CIERRA)
    for i, a in enumerate(anios):
        ing, cos, bru = (f[k][0][i] for k in ("Ingresos", "Costo de ventas", "Utilidad bruta"))
        if None in (ing, cos, bru) or ing <= 0 or abs(ing - cos - bru) <= tope * ing:
            continue
        o, g, nb = op.get(a), gas[i], ing - cos
        if o is not None and g is not None and abs(bru - g - o) < abs(nb - g - o) and ing - bru >= 0:
            _poner(nuevo, "resultados", "Costo de ventas", a, ing - bru, "cuenta: ingresos − utilidad bruta (el costo de Yahoo no cerraba)", f["Costo de ventas"][1])
        else:
            _poner(nuevo, "resultados", "Utilidad bruta", a, nb, "cuenta: ingresos − costo de ventas (la de Yahoo no cerraba)", f["Utilidad bruta"][1])
        hechos.append(str(a))
    return hechos


def cerrar_cuentas(nuevo):
    """24/12/2026 (error corregido): renglones que Yahoo no trae y salen de una cuenta exacta con los que sí trae; no pisa ningún dato. Flujo operativo = flujo
    libre + CAPEX (Andina, Bradesco y Riot no lo tenían; en los 11 años que también están en la SEC da el mismo número), pasivo total = activo − patrimonio −
    participación minoritaria (Alphabet y NVIDIA) y patrimonio = activo − pasivo − participación minoritaria (Riot). Devuelve los renglones completados."""
    from data import yahoo_extra as YX
    hechos = []
    for g, rot, partes, cuenta, nota in (
            ("flujo", "Flujo de efectivo operativo", ("Flujo de efectivo libre", CAPEX), lambda li, c, m: li + abs(c), "flujo libre + CAPEX"),
            ("flujo", "Flujo de efectivo libre", ("Flujo de efectivo operativo", CAPEX), lambda o, c, m: o - abs(c), "flujo operativo − CAPEX"),
            ("balance", "Pasivo total", ("Activo total", "Patrimonio neto"), lambda a, p, m: a - p - m, "activo − patrimonio"),
            ("balance", "Patrimonio neto", ("Activo total", "Pasivo total"), lambda a, p, m: a - p - m, "activo − pasivo")):
        anios, filas = _filas(nuevo, g)
        if not anios or not all(p in filas for p in partes):
            continue
        nuevos = {}
        for i, a in enumerate(anios):
            x, y = filas[partes[0]][0][i], filas[partes[1]][0][i]
            if x is None or y is None or (rot in filas and filas[rot][0][i] is not None):
                continue
            m = (filas["Participación minoritaria"][0][i] or 0) if g == "balance" and "Participación minoritaria" in filas else 0
            nuevos[a] = cuenta(x, y, m)
        if not nuevos:
            continue
        if rot not in filas:                                       # en el lugar que le toca según yahoo_extra.ESTADOS
            orden = [r[0] for r in YX.ESTADOS[g][1]]
            tipo = next(r[2] for r in YX.ESTADOS[g][1] if r[0] == rot)
            fs = nuevo[g]["filas"]
            lugar = next((k for k, f in enumerate(fs) if f[0] in orden and orden.index(f[0]) > orden.index(rot)), len(fs))
            fs.insert(lugar, (rot, [None] * len(anios), tipo))
            filas = _filas(nuevo, g)[1]
        for a, v in nuevos.items():
            _poner(nuevo, g, rot, a, v, f"cuenta con los renglones de Yahoo: {nota}", filas[rot][1])
        hechos.append(rot)
    return hechos


# --- capa 2 -----------------------------------------------------------------------------------------------------------------------------------
def dividendos_en_cero(nuevo, pagos, mes_cierre=12, sa_estados=None, sec=None):
    """24/12/2026 (error corregido): Yahoo da 0 (o nada) en «Dividendos pagados» de años en que la empresa sí pagó (Bradesco, Sabesp, Suzano). Si en ese ejercicio
    hubo pagos por acción, va lo que presentó a la SEC; si no está, Stock Analysis; si tampoco, queda vacío y no en 0. `pagos` = [[fecha, monto por acción]];
    `sec` = función() -> {año: (valor, moneda, …)}.
    Devuelve las columnas corregidas."""
    import datetime as _dt
    rot, mon = "Dividendos pagados", (nuevo or {}).get("moneda") or "USD"
    anios, filas = _filas(nuevo, "flujo")
    if not anios or not pagos:
        return []
    vals = filas[rot][0] if rot in filas else [None] * len(anios)
    s = (((sa_estados or {}).get("flujo") or {}).get(rot) or {}) if ((sa_estados or {}).get("moneda") or "USD") == mon else {}
    informes, hechos = None, []
    for i, a in enumerate(anios):
        if vals[i]:
            continue
        try:
            fin = _dt.date(a + (mes_cierre == 12), mes_cierre % 12 + 1, 1) - _dt.timedelta(days=1) if isinstance(a, int) else _dt.date.fromisoformat(str(nuevo.get("fin_12m"))[:10])
        except ValueError:
            continue
        # los pagos con fecha de corte en el último mes de un ejercicio se cobran en el siguiente (GE Vernova, diciembre de 2024): la ventana va 35 días corrida
        if not sum(m or 0 for f, m in pagos if fin - _dt.timedelta(days=400) < _dt.date.fromisoformat(str(f)[:10]) <= fin - _dt.timedelta(days=35)):
            continue
        x, fuente = None, ""
        if isinstance(a, int) and sec is not None:
            if informes is None:
                try:
                    informes = sec() or {}
                except Exception:  # noqa: BLE001
                    informes = {}
            q = informes.get(a)
            if q and q[0] and q[1] == mon:
                x, fuente = -abs(q[0]), "SEC (Yahoo no lo trae)"
        if x is None:
            z = (s.get("anios") or {}).get(a) if isinstance(a, int) else None      # los 12 meses que faltan los cargó Guille (registro_dividendos.json): acá solo se saca el 0
            if z:
                x, fuente = -abs(z), "Stock Analysis (Yahoo no lo trae)"
        if x is None and vals[i] is None:
            continue
        if rot not in filas:
            nuevo["flujo"]["filas"].append((rot, [None] * len(anios), "m"))
            filas = _filas(nuevo, "flujo")[1]
        _poner(nuevo, "flujo", rot, a, x, fuente or "sin dato: Yahoo da 0 y la empresa pagó", "m")
        hechos.append(a)
    return hechos


def capa2(ticker, nuevo, reg_archivo, registro=None, sa_estados=None, cambiados=(), en_reemplazo=()):
    """Años guardados que cambian más de 5 % (y filas que cambiaron de nombre) con la regla de Guille del 14/12 (data/control_ventas.revisar):
    mismo nombre → queda Yahoo hasta la SEC; Yahoo cambió el nombre → Stock Analysis hasta la SEC. Filas que la SEC no informa → revisar a
    mano. Cambios chicos en plata (menos de 0,5 % de las ventas del año) no cuentan. Devuelve alertas."""
    from data import control_ventas as CV
    from data import sec as SEC
    alertas = []
    if not nuevo:
        return alertas
    registro = {} if registro is None else registro
    guardados = (reg_archivo or {}).get("anios") or {}
    minimo = {}
    for y, gu in guardados.items():
        v = ((gu.get("resultados") or {}).get("Ingresos"))
        if v and str(y).isdigit():
            minimo[int(y)] = abs(v) * MATERIAL
    sa_mon = (sa_estados or {}).get("moneda")
    for g in GRUPOS:
        _anios, filas = _filas(nuevo, g)
        for rot, (_vals, tipo) in filas.items():
            if tipo not in TIPOS_MONTO or rot in SIN_CAPA2:
                continue
            sa_fila = ((sa_estados or {}).get(g) or {}).get(rot)
            alertas += CV.revisar(ticker, nuevo, reg_archivo, sa_fila, sa_mon, registro, fila=rot,
                                  nombre_cambio=(rot in cambiados or rot in en_reemplazo), comparar_sa=(rot in cambiados and sa_fila is not None),
                                  minimo=minimo, sec_tiene=(rot in SEC.CONCEPTOS))
    return alertas


# --- capa 3 (medición) ------------------------------------------------------------------------------------------------------------------------
def capa3_medir(ticker, nuevo, sa_estados):
    """Compara las filas clave con Stock Analysis (en valor absoluto, misma moneda). Devuelve la lista de comparaciones; no cambia nada."""
    out = []
    if not nuevo or not sa_estados:
        return out
    mon = nuevo.get("moneda") or "USD"
    if (sa_estados.get("moneda") or "USD") != mon:
        return [{"ticker": ticker, "fila": "-", "anio": "-", "nota": f"Stock Analysis en {sa_estados.get('moneda')} y Yahoo en {mon}"}]
    from data.stockanalysis import FILAS_SA
    for rot, (g, _c, _s) in FILAS_SA.items():
        anios, filas = _filas(nuevo, g)
        sa = ((sa_estados.get(g) or {}).get(rot) or {}).get("anios") or {}
        if rot not in filas:
            if sa:
                out.append({"ticker": ticker, "fila": rot, "anio": "-", "nota": "Yahoo no trae la fila"})
            continue
        vals = filas[rot][0]
        for i, a in enumerate(anios):
            if not isinstance(a, int) or vals[i] is None:
                continue
            s = sa.get(a)
            if s is None:
                continue
            y = abs(vals[i])
            s = abs(s)
            dif = None if y == 0 and s == 0 else (abs(y - s) / max(y, s))
            out.append({"ticker": ticker, "fila": rot, "anio": a, "yahoo": vals[i], "sa": sa.get(a),
                        "dif": None if dif is None else round(dif, 4), "coincide": dif is None or dif <= UMBRAL})
    return out


def resumen_medicion(medicion):
    """Líneas de texto: por fila, cuántas comparaciones y qué porcentaje coincide (≤ 5 %)."""
    por = {}
    for m in medicion:
        if m.get("fila") in (None, "-") or "coincide" not in m:
            continue
        r = por.setdefault(m["fila"], [0, 0, set()])
        r[0] += 1
        r[1] += 1 if m["coincide"] else 0
        if not m["coincide"]:
            r[2].add(m["ticker"])
    lineas = []
    for fila, (n, ok, malos) in sorted(por.items(), key=lambda x: x[1][1] / max(x[1][0], 1)):
        lineas.append(f"{fila}: {n} años comparados, {ok * 100 / n:.0f} % coinciden con Stock Analysis (empresas que no: {len(malos)})")
    return lineas


def ebitda_en_archivo(archivo, familias=None):
    """v1.5.127 (Guille 14/12, «mismo EBITDA para todo»): en el archivo histórico, el EBITDA de cada año = resultado operativo + depreciación y
    amortización, donde estén las dos (los años viejos tenían el EBITDA de Yahoo, que sumaba ingresos de afuera de la operación). Devuelve cuántos.
    Guille 16/12 (opción C): el oficial si la empresa lo presenta; en los años de la SEC, su «Resultado operativo» ya es el oficial.
    Guille 19/12 (B1 y E1): `familias` = {ticker: familia de la valuación} (la del paquete); sin ella, la regla de antes. Año de Yahoo con el
    oficial a más de 25 % del de Yahoo (extraordinario) → el de Yahoo; familia Yahoo sin el dato de Yahoo → el oficial."""
    from data import ev_ebitda as EV
    familias = familias or {}
    n = 0
    for tk, reg in (archivo or {}).items():
        anios = (reg or {}).get("anios") or {}
        de_yahoo = sorted((a for a, d in anios.items() if d.get("fuente") != "SEC"), reverse=True)
        fam = familias.get(tk)
        if fam not in ("oficial", "yahoo"):
            fam = "oficial" if (bool(de_yahoo) and (anios[de_yahoo[0]].get("resultados") or {}).get("Resultado operativo oficial") is not None) else "yahoo"
        for d in anios.values():
            r, f = d.get("resultados") or {}, d.get("flujo") or {}
            if d.get("fuente") == "SEC":
                op = r.get("Resultado operativo")
            else:
                serie, _x, _r = EV.resultado_operativo({0: r.get("Resultado operativo")}, {0: r.get("Resultado operativo oficial")}, fam)
                op = serie.get(0)
            dep = f.get("Depreciación y amortización")
            if op is None or dep is None or r.get("EBITDA") is None:
                continue
            v = op + abs(dep)
            if r["EBITDA"] != v:
                r["EBITDA"] = v
                n += 1
    return n


OFICIAL_TOL = 0.01          # 1 %: el «as reported» tiene que ser el mismo número que presentó la empresa


def medir_oficial(sec_anios, reg_archivo):
    """v1.5.127 (Guille 15/12, opción C del EBITDA): por año, el resultado operativo «as reported» de la librería de Yahoo y el que usamos hoy,
    contra el resultado operativo de la SEC (el oficial). No cambia ningún dato. Devuelve una lista de (año, oficial, yahoo, sec, ok_oficial, ok_yahoo);
    ok_* = None si falta el dato."""
    out = []
    for a, d in sorted(((reg_archivo or {}).get("anios") or {}).items()):
        r = d.get("resultados") or {}
        s = (sec_anios or {}).get(str(a)) or {}
        sec = (s.get("resultados") or {}).get("Resultado operativo")
        if sec is None or s.get("moneda") != d.get("moneda"):
            continue
        of, ya = r.get("Resultado operativo oficial"), r.get("Resultado operativo")

        def ok(x):
            if x is None:
                return None
            return abs(x - sec) <= OFICIAL_TOL * max(abs(sec), 1)
        out.append((str(a), of, ya, sec, ok(of), ok(ya)))
    return out


def texto_oficial(medidas, sin_sec):
    """Resumen para resultados_sec.txt. medidas = {ticker: medir_oficial(...)}; sin_sec = empresas sin resultado operativo en la SEC."""
    anios = [m for v in medidas.values() for m in v]
    con = [m for m in anios if m[4] is not None]
    ok_of = sum(1 for m in con if m[4])
    ok_ya = sum(1 for m in anios if m[5])
    emp_con = [t for t, v in medidas.items() if any(m[4] is not None for m in v)]
    emp_sin = [t for t, v in medidas.items() if v and all(m[4] is None for m in v)]
    malos = [(t, m) for t, v in medidas.items() for m in v if m[4] is False]
    L = ["", "■ Opción C del EBITDA: resultado operativo «as reported» de Yahoo contra la SEC (no cambia datos)",
         f"   Años comparados: {len(anios)} de {len(medidas)} empresas",
         f"   «As reported» de Yahoo: lo traen {len(emp_con)} empresas; en {len(con)} años, coincide con la SEC en {ok_of} "
         f"({(ok_of / len(con) * 100 if con else 0):.0f} %)",
         f"   El resultado operativo que usamos hoy coincide con la SEC en {ok_ya} de {len(anios)} años "
         f"({(ok_ya / len(anios) * 100 if anios else 0):.0f} %)",
         f"   Sin «as reported» en Yahoo (pero con dato en la SEC): {len(emp_sin)} ({', '.join(sorted(emp_sin))})",
         f"   Sin resultado operativo en la SEC (no se puede confirmar): {len(sin_sec)} ({', '.join(sorted(sin_sec))})",
         f"   «As reported» que NO coincide con la SEC: {len(malos)}"]
    L += [f"      {t} {m[0]}: Yahoo {m[1]:,.0f} · SEC {m[3]:,.0f}" for t, m in malos[:60]]
    return L


def escribir_medicion(medicion, fecha, ruta=None, solo=None):
    """`solo`: las empresas que se bajaron, si no fueron todas; las comparaciones de las demás quedan (25/12/2026: antes una bajada de una empresa borraba las otras)."""
    if solo is not None:
        try:
            with open(ruta or RUTA_MEDICION, encoding="utf-8") as f:
                medicion = [c for c in json.load(f).get("comparaciones") or [] if c.get("ticker") not in solo] + list(medicion)
        except (OSError, ValueError):
            pass
    with open(ruta or RUTA_MEDICION, "w", encoding="utf-8") as f:
        json.dump({"fecha": fecha, "comparaciones": medicion}, f, ensure_ascii=False, indent=0)
