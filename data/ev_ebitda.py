"""v1.5.127 — Valuación EV/EBITDA propia (decisiones de Guille del 15 y 16/12/2026).

EBITDA = resultado operativo + depreciación y amortización (la del estado de flujo de fondos), el mismo en todos lados.
- Opción C: el resultado operativo es el OFICIAL («as reported», tal como lo presenta la empresa; la SEC lo confirma en el 99 % de los años).
  · Un año o un trimestre suelto sin el oficial en Yahoo → se completa con la SEC; si la SEC tampoco lo tiene, ese año queda afuera y va alerta.
- 2A: empresas con el oficial solo en la SEC (DIS, HON, ERIC…): el dato de hoy con los trimestres de la SEC; las que no publican trimestres
  (ERIC, BHP, RIO, NGG, VOD, HMY) con el último año; si no está el dato o los trimestres no cierran (HON) → alerta y se ve a mano.
- 3A: empresas que no presentan resultado operativo (LLY, MRK, PFE, JNJ, IBM, TJX…): el que calcula Yahoo en TODOS sus años.
EV = capitalización + deuda + participación minoritaria + acciones preferidas − (caja + inversiones de corto plazo).
- Deuda, regla A (según la norma): US GAAP = deuda financiera (deuda total de Yahoo − fila de alquileres) + alquileres financieros de la SEC;
  IFRS = deuda total de Yahoo (con todos los alquileres).
- Sin deuda = cero (deuda financiera de Yahoo por debajo de 1 millón en todos sus años; ISRG: sin renglón en Yahoo y sin deuda en la SEC).
Mediana: los últimos 5 años fiscales (MEDIANA_ANIOS). Los 4 que trae Yahoo + la SEC para el que falta, fila por fila SOLO si esa fila de la SEC
coincide con Yahoo en todos los años en común (reglas 4A y 5A). Con menos de 3 años, sin EV/EBITDA (regla del 15/12).
Los datos de la SEC los arma `desde_sec` (lo corre bajar_sec.py) en data/historico/ev_sec.json.
"""
import datetime as _dt
import json
import os

from data import medicion_ev as ME
from data import sec as S

MEDIANA_ANIOS = 5            # Guille 16/12/2026
MIN_ANIOS = 3                # Guille 15/12/2026: con menos, sin EV/EBITDA
TOL = 0.05                   # coincidencia SEC contra Yahoo (la misma de siempre)
SIN_DEUDA_MAX = ME.SIN_DEUDA_MAX
ANIOS_SEC = 12               # años de la SEC que se guardan
ARCHIVO_SEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historico", "ev_sec.json")
VAL_MAX = 2000               # años de la mediana: EV/EBITDA fuera de (0, 2.000) no cuenta. Es el tope del P/E (Guille 27/12/2026, ARM «B»; antes 200 y a ARM le quedaban dos años)

OFICIAL_Y = "Total Operating Income As Reported"
OPERATIVO_Y = "Operating Income"
DA_Y = ("Depreciation And Amortization", "Depreciation Amortization Depletion")
DEUDA_Y, ALQ_Y = "Total Debt", "Capital Lease Obligations"
CAJA_Y = ("Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents")
MINO_Y, PREF_Y = ("Minority Interest",), ("Preferred Stock Equity", "Preferred Stock")
ACC_Y = ("Ordinary Shares Number", "Share Issued")


# ----------------------------------------------------------------------------------------------------------------------------
# SEC: valores crudos por empresa (los arma bajar_sec.py; el control contra Yahoo se hace en la bajada de Yahoo)
# ----------------------------------------------------------------------------------------------------------------------------
def _ser(facts, tax, c, inst=False, desde=None):
    s = S.serie(facts, tax, c, inst)
    return {str(a): [v[0], v[1], v[2]] for a, v in s.items() if desde is None or a >= desde}


def _quitar_fecha(s):
    return {a: (v[0], v[1]) for a, v in (s or {}).items()}


def ttm_sec(facts, tax="us-gaap", concepto="OperatingIncomeLoss"):
    """Resultado operativo oficial de los últimos 12 meses con los informes de la SEC (2A).
    12 meses = último año fiscal + lo que va del año − lo mismo del año anterior (los dos del mismo informe trimestral).
    Controla que el año anterior no haya sido vuelto a presentar (HON tras separar Solstice): si la cifra del año anterior en el informe
    nuevo difiere más de 5 % de la que se presentó en su momento, devuelve el motivo y no la cifra. -> {"valor", "fin", "motivo"}"""
    c = ((facts.get("facts") or {}).get(tax) or {}).get(concepto)
    if not c:
        return {"valor": None, "fin": None, "motivo": "la SEC no tiene el resultado operativo oficial"}
    filas = []
    for unidad, vs in (c.get("units") or {}).items():
        for f in vs:
            if f.get("start") and f.get("end") and f.get("val") is not None:
                d = (_dt.date.fromisoformat(f["end"]) - _dt.date.fromisoformat(f["start"])).days
                filas.append((f["start"], f["end"], d, float(f["val"]), f.get("form", ""), f.get("filed", ""), unidad))
    anuales = [x for x in filas if 350 <= x[2] <= 380 and x[4] in S.FORMULARIOS]
    if not anuales:
        return {"valor": None, "fin": None, "motivo": "la SEC no tiene años completos del resultado operativo oficial"}
    a_ini, a_fin = max(anuales, key=lambda x: (x[1], x[5]))[:2]
    anual = max((x for x in anuales if x[1] == a_fin), key=lambda x: x[5])
    # lo que va del año: períodos que arrancan al día siguiente del cierre anual
    ytd = [x for x in filas if x[0] > a_fin and x[2] < 350]
    if not ytd:
        return {"valor": anual[3], "fin": a_fin, "motivo": None}
    cur = max(ytd, key=lambda x: (x[1], x[2], x[5]))
    if (_dt.date.fromisoformat(cur[0]) - _dt.date.fromisoformat(a_fin)).days > 10:
        return {"valor": anual[3], "fin": a_fin, "motivo": None}
    ini_prev = (_dt.date.fromisoformat(cur[0]) - _dt.timedelta(days=365))
    fin_prev = (_dt.date.fromisoformat(cur[1]) - _dt.timedelta(days=365))

    def cerca(x, ini, fin):
        return abs((_dt.date.fromisoformat(x[0]) - ini).days) <= 10 and abs((_dt.date.fromisoformat(x[1]) - fin).days) <= 10

    previos = [x for x in filas if cerca(x, ini_prev, fin_prev)]
    mismo_informe = [x for x in previos if x[5] == cur[5]]
    if not mismo_informe:
        return {"valor": None, "fin": cur[1], "motivo": "falta el mismo período del año anterior en el informe trimestral"}
    prev = mismo_informe[0]
    originales = [x for x in previos if x[5] < cur[5]]
    if originales:
        orig = min(originales, key=lambda x: x[5])
        if abs(orig[3] - prev[3]) > TOL * max(abs(orig[3]), 1):
            return {"valor": None, "fin": cur[1],
                    "motivo": (f"trimestres vueltos a presentar: el período del año anterior figuraba {orig[3] / 1e6:,.0f} millones y ahora "
                               f"{prev[3] / 1e6:,.0f}").replace(",", ".")}
    return {"valor": anual[3] + cur[3] - prev[3], "fin": cur[1], "motivo": None}


def desde_sec(facts, hoy=None):
    """companyfacts -> lo que necesita la valuación propia, en la moneda de la SEC. No controla nada contra Yahoo (eso va en la bajada)."""
    hoy = hoy or _dt.date.today()
    desde = hoy.year - ANIOS_SEC
    nor = ME.norma(facts)
    tax = "ifrs-full" if nor == "IFRS" else "us-gaap"
    out = {"norma": nor, "fecha": str(hoy)}
    op = ME._primero(facts, ME.primero_la_norma(ME.OPERATIVO, nor))
    out["oficial"] = {str(a): [v[0], v[1]] for a, v in op[0].items() if a >= desde}
    try:                                 # v1.5.127: cierres publicados en la SEC (escisiones: trimestres que le faltan a Yahoo)
        from data import escisiones as _ESC
        out["periodos"] = _ESC.periodos_sec(facts)
    except Exception:  # noqa: BLE001
        pass
    out["ttm_oficial"] = ttm_sec(facts, "ifrs-full" if nor == "IFRS" else "us-gaap",
                                 "ProfitLossFromOperatingActivities" if nor == "IFRS" else "OperatingIncomeLoss") if op[0] else \
        {"valor": None, "fin": None, "motivo": "la SEC no tiene el resultado operativo oficial"}
    # depreciación: todos los conceptos y sumas posibles (en la bajada se elige el que coincide con Yahoo)
    da = {}
    for t, c in ME.DA:
        s = ME._primero(facts, [(t, c)])[0]
        if s:
            da[f"{t}:{c}"] = {str(a): [abs(v[0]), v[1]] for a, v in s.items() if a >= desde}
    for combo in ME.DA_SUMAS:
        partes = [ME._primero(facts, [("us-gaap", c)])[0] for c in combo]
        if all(partes):
            b = partes[0]
            suma = {str(a): [sum(abs(p[a][0]) for p in partes), b[a][1]] for a in b
                    if a >= desde and all(a in p and p[a][1] == b[a][1] for p in partes)}
            if suma:
                da["us-gaap:" + " + ".join(combo)] = suma
    out["depreciacion"] = da
    # 12 meses de cada concepto de depreciación (para el dato de hoy cuando Yahoo no trae la depreciación de los trimestres: AAL, DAL, GM…)
    tdep = {}
    for nombre in da:
        partes = nombre.split(":", 1)[1].split(" + ")
        tx = nombre.split(":", 1)[0]
        ts = [ttm_sec(facts, tx, c) for c in partes]
        if all(x["valor"] is not None for x in ts) and len({x["fin"] for x in ts}) == 1:
            tdep[nombre] = {"valor": sum(abs(x["valor"]) for x in ts), "fin": ts[0]["fin"], "motivo": None}
        else:
            tdep[nombre] = {"valor": None, "fin": ts[0]["fin"], "motivo": next((x["motivo"] for x in ts if x["motivo"]), "falta una parte")}
    out["ttm_depreciacion"] = tdep
    # deuda año por año (con y sin préstamos de corto plazo) y alquileres
    out["deuda"] = {k: {str(a): [v[0], v[1]] for a, v in ME._deuda_por_anio(facts, nor, co).items() if a >= desde}
                    for k, co in (("sin_prestamos_cp", False), ("con_prestamos_cp", True))}
    if nor == "IFRS":
        alq = ME._bloque(facts, ME.ALQ_IFRS)[0]
        out["alquileres"] = {str(a): [v[0], v[1]] for a, v in alq.items() if a >= desde}
    else:
        afin = ME._bloque(facts, ME.ALQ_FIN)[0]
        out["alquileres_financieros"] = {str(a): [v[0], v[1]] for a, v in afin.items() if a >= desde}
        # el último alquiler financiero informado (también de un informe trimestral), para la deuda de hoy
        ult = None
        c = ((facts.get("facts") or {}).get("us-gaap") or {})
        for con in ("FinanceLeaseLiability", "FinanceLeaseLiabilityNoncurrent"):
            for u, vs in ((c.get(con) or {}).get("units") or {}).items():
                for f in vs:
                    if f.get("end") and f.get("val") is not None and (ult is None or f["end"] > ult[0]):
                        ult = (f["end"], float(f["val"]), u)
            if ult:
                break
        out["alquileres_financieros_ultimo"] = list(ult) if ult else None
    # caja + inversiones de corto plazo
    if nor == "IFRS":
        solo = ME._primero(facts, [ME.CAJA_IFRS], True)[0]
        cp = ME._primero(facts, ME.CP_IFRS, True)[0]
        caja = (ME._sumar(solo, cp) if cp else {}) or solo
    else:
        solo = ME._primero(facts, [ME.CAJA], True)[0]
        junta = ME._primero(facts, [ME.CAJA_CP], True)[0]
        cp = ME._primero(facts, ME.CP, True)[0]
        caja = junta or (ME._sumar(solo, cp) if cp else {}) or solo
    out["caja"] = {str(a): [v[0], v[1]] for a, v in caja.items() if a >= desde}
    for k, tags, inst in (("acciones", ME.ACCIONES, False), ("minoritaria", ME.MINORITARIA, True), ("preferidas", ME.PREFERIDAS, True)):
        s = ME._primero(facts, ME.primero_la_norma(tags, nor), inst)[0]
        out[k] = {str(a): [v[0], v[1]] for a, v in s.items() if a >= desde}
    out["tiene_deuda_financiera"] = bool(out["deuda"]["sin_prestamos_cp"])
    return out


def leer_sec():
    try:
        with open(ARCHIVO_SEC, encoding="utf-8") as f:
            return json.load(f).get("empresas") or {}
    except Exception:  # noqa: BLE001
        return {}


def escribir_sec(empresas, fecha=None):
    os.makedirs(os.path.dirname(ARCHIVO_SEC), exist_ok=True)
    with open(ARCHIVO_SEC, "w", encoding="utf-8") as f:
        json.dump({"fecha": fecha or str(_dt.date.today()), "empresas": empresas}, f, ensure_ascii=False)


# ----------------------------------------------------------------------------------------------------------------------------
# Yahoo: lectura de los estados de yfinance (filas × columnas con fechas)
# ----------------------------------------------------------------------------------------------------------------------------
def _num(x):
    try:
        v = float(x)
        return None if v != v else v
    except Exception:  # noqa: BLE001
        return None


def celda(df, claves, col):
    """Primer valor con dato entre varias filas de Yahoo, en una columna (celda por celda: caso GOOGL)."""
    if df is None or getattr(df, "empty", True) or col not in df.columns:
        return None
    for k in (claves if isinstance(claves, (list, tuple)) else (claves,)):
        if k in df.index:
            v = _num(df.loc[k, col])
            if v is not None:
                return v
    return None


def tiene_fila(df, claves):
    if df is None or getattr(df, "empty", True):
        return False
    return any(k in df.index and any(_num(x) is not None for x in df.loc[k]) for k in (claves if isinstance(claves, (list, tuple)) else (claves,)))


def _anio(col):
    return col.year if hasattr(col, "year") else int(str(col)[:4])


def _coincide(x, y):
    return x is not None and y is not None and abs(x - y) <= TOL * max(abs(y), 1)


def comparar(sec, yahoo, absoluto=False):
    """(años en común, años que coinciden) entre {año: [valor, unidad]} de la SEC y {año: valor} de Yahoo (misma moneda ya controlada)."""
    comun = ok = 0
    for a, y in yahoo.items():
        s = (sec or {}).get(str(a))
        if s is None or y is None:
            continue
        comun += 1
        ok += _coincide(abs(s[0]) if absoluto else s[0], abs(y) if absoluto else y)
    return comun, ok


def _todos(c):
    return c[0] > 0 and c[0] == c[1]


def familia(income0, sec):
    """«oficial» (opción C) si Yahoo trae el resultado operativo oficial en el último año fiscal, o si la SEC lo tiene al día (2A);
    si no, «yahoo» (3A: la empresa no presenta resultado operativo, se usa el que calcula Yahoo en todos sus años)."""
    cols = list(getattr(income0, "columns", []))
    if not cols:
        return "yahoo"
    ult = max(cols)
    if celda(income0, OFICIAL_Y, ult) is not None:
        return "oficial"
    if str(_anio(ult)) in ((sec or {}).get("oficial") or {}):
        return "oficial"
    return "yahoo"


# ----------------------------------------------------------------------------------------------------------------------------
# Cálculo de cada año y de la mediana
# ----------------------------------------------------------------------------------------------------------------------------
def anios_yahoo(income0, balance0, cashflow0, sec, fam):
    """Datos de cada año fiscal de Yahoo en la moneda de los estados: {año: {"fin", "operativo", "da", "deuda", "caja", "mino", "pref", "acciones",
    "faltan": [...], "fuentes": {...}}}. Los huecos del oficial se completan con la SEC (misma cifra en el 99 %); si tampoco está, falta."""
    sec = sec or {}
    nor = sec.get("norma") or "US GAAP"
    out = {}
    cols = sorted(getattr(income0, "columns", []), reverse=True)
    sin_deuda = deuda_cero(balance0, sec)
    for col in cols:
        a = _anio(col)
        r = {"fin": str(col)[:10], "faltan": [], "fuentes": {}}
        r["operativo_y"] = celda(income0, OPERATIVO_Y, col)
        if fam == "oficial":
            op = celda(income0, OFICIAL_Y, col)      # si falta (hueco), lo completa `completar` con la SEC
        else:
            op = r["operativo_y"]
            r["fuentes"]["operativo"] = "Yahoo (la empresa no presenta resultado operativo)"
            if op is None:                           # blindaje de B1 (Guille 19/12): a Yahoo le falta el año → el oficial de ese año
                op = celda(income0, OFICIAL_Y, col)
                if op is None:
                    op = ((sec.get("oficial") or {}).get(str(a)) or [None])[0]
                    if op is not None:
                        r["fuentes"]["operativo"] = "SEC: oficial (Yahoo no trae su resultado operativo de ese año)"
                else:
                    r["fuentes"]["operativo"] = "oficial (Yahoo no trae su resultado operativo de ese año)"
        r["operativo"] = op
        r["da"] = celda(cashflow0, DA_Y, col)
        tot, alq = celda(balance0, DEUDA_Y, col), celda(balance0, ALQ_Y, col)
        if tot is None and sin_deuda:
            tot = 0.0
        if tot is None:
            r["deuda"] = None
        elif nor == "IFRS":
            r["deuda"] = tot
        else:
            r["deuda"] = tot - (alq or 0) + alquiler_financiero(sec, a)
        r["caja"] = celda(balance0, CAJA_Y, col)
        r["mino"] = celda(balance0, MINO_Y, col)
        r["pref"] = celda(balance0, PREF_Y, col)
        r["acciones"] = celda(balance0, ACC_Y, col)
        if all(r[k] is None for k in ("operativo", "da", "deuda", "caja")):
            continue                          # columna vacía (Yahoo a veces agrega un 5.º año sin datos)
        out[a] = r
    return out


ALQ_VIEJO_DIAS = 550              # el último alquiler financiero informado sirve para la deuda de hoy si no es más viejo que esto


def alquiler_financiero(sec, anio=None, fecha=None):
    """Alquileres financieros de la SEC de un año fiscal (`anio`) o el último informado (`fecha` = la del balance de hoy); 0 si no hay. 24/12/2026 (error
    corregido): no se miraba la moneda. A Nebius, que hasta 2023 presentaba en rublos (era Yandex), se le sumaban 31.697 millones de rublos como si fueran
    dólares: la deuda daba 45.888 millones (son 14.191) y el EV/EBITDA 99 (es 52). Solo valen los de la moneda en que la empresa presenta hoy."""
    monedas = {}
    for k in ("caja", "oficial", "deuda_anual", "minoritaria"):
        for a, v in ((sec or {}).get(k) or {}).items():
            if v and len(v) > 1 and str(v[1]).isalpha() and len(str(v[1])) == 3:
                monedas.setdefault(int(a), v[1])
    mon = monedas[max(monedas)] if monedas else None
    if anio is not None:
        v = ((sec or {}).get("alquileres_financieros") or {}).get(str(anio))
        return float(v[0] or 0) if v and (mon is None or v[1] == mon) else 0.0
    u = (sec or {}).get("alquileres_financieros_ultimo")
    if not u or (mon is not None and u[2] != mon):
        return 0.0
    try:
        if fecha is not None and (_dt.date.fromisoformat(str(fecha)[:10]) - _dt.date.fromisoformat(str(u[0])[:10])).days > ALQ_VIEJO_DIAS:
            return 0.0
    except ValueError:
        pass
    return float(u[1] or 0)


def deuda_cero(balance0, sec):
    """Sin deuda = cero (Guille 16/12): deuda financiera de Yahoo (total − alquileres) por debajo de 1 millón en todos sus años, o Yahoo sin
    renglón de deuda en ningún año y la SEC sin deuda financiera (ISRG)."""
    cols = list(getattr(balance0, "columns", []))
    if not cols:
        return False
    tots = [(celda(balance0, DEUDA_Y, c), celda(balance0, ALQ_Y, c)) for c in cols]
    con = [t - (al or 0) for t, al in tots if t is not None]
    if con:
        return all(abs(x) < SIN_DEUDA_MAX for x in con)
    return not (sec or {}).get("tiene_deuda_financiera", False)


def control_sec(anios_y, sec):
    """Reglas 4A y 5A: para cada fila de la SEC, ¿coincide con Yahoo en TODOS los años en común? -> {fila: (ok, concepto, serie)}."""
    sec = sec or {}
    nor = sec.get("norma") or "US GAAP"
    y = lambda k: {a: r.get(k) for a, r in anios_y.items() if r.get(k) is not None}   # noqa: E731
    res = {}
    # el oficial: si Yahoo no lo trae en ningún año (2A: DIS, HON, ERIC), la SEC es la fuente del oficial y no hay con qué compararla
    c = comparar(sec.get("oficial"), {a: r["operativo"] for a, r in anios_y.items() if r.get("operativo") is not None})
    res["operativo"] = (_todos(c) or c[0] == 0, "oficial" if c[0] else "oficial (solo la SEC: 2A)", sec.get("oficial") or {})
    mejor = None
    for con, s in (sec.get("depreciacion") or {}).items():
        c = comparar(s, y("da"), absoluto=True)
        k = (c[1], c[0])
        if mejor is None or k > mejor[0]:
            mejor = (k, con, s, c)
    res["da"] = (bool(mejor) and _todos(mejor[3]), mejor[1] if mejor else None, mejor[2] if mejor else {})
    # deuda: la base que coincide con la deuda financiera de Yahoo; la de la regla A suma los alquileres financieros (US) o todos (IFRS)
    mejor = None
    for k, base in ((sec.get("deuda") or {}).items()):
        if nor == "IFRS":
            alq = sec.get("alquileres") or {}
            serie = {a: [v[0] + ((alq.get(a) or [0])[0] if (alq.get(a) or [0, v[1]])[1] == v[1] else 0), v[1]] for a, v in base.items()}
        else:
            afin = sec.get("alquileres_financieros") or {}
            serie = {a: [v[0] + ((afin.get(a) or [0])[0] if (afin.get(a) or [0, v[1]])[1] == v[1] else 0), v[1]] for a, v in base.items()}
        c = comparar(serie, y("deuda"))
        kk = (c[1], c[0], k == "sin_prestamos_cp")
        if mejor is None or kk > mejor[0]:
            mejor = (kk, k, serie, c)
    res["deuda"] = (bool(mejor) and _todos(mejor[3]), mejor[1] if mejor else None, mejor[2] if mejor else {})
    c = comparar(sec.get("caja"), y("caja"))
    res["caja"] = (_todos(c), "caja", sec.get("caja") or {})
    for k, kk in (("mino", "minoritaria"), ("pref", "preferidas")):
        s = {a: v for a, v in (sec.get(kk) or {}).items() if v and v[0]}        # un cero de la SEC = no tiene
        ys = {a: r.get(k) for a, r in anios_y.items() if r.get(k)}
        if not s and not ys:
            res[k] = (True, kk, {})            # ninguna de las dos fuentes tiene: cero
        else:
            res[k] = (_todos(comparar(s, ys)), kk, s)
    return res


def completar(a, base, anios_y, sec, control, fam, sin_deuda):
    """El año `a` con lo de Yahoo (`base`, puede venir incompleto o ser None) y lo que falte desde la SEC, fila por fila y SOLO si esa fila de la
    SEC pasó el control (coincide con Yahoo en todos los años en común: reglas 4A y 5A). Devuelve el año con "faltan" = lo que no se pudo."""
    sec = sec or {}
    k = str(a)
    r = dict(base or {"mino": None, "pref": None, "acciones": None, "fuentes": {}})
    r["fuentes"] = dict(r.get("fuentes") or {})
    ok = lambda n: bool(control) and control[n][0]   # noqa: E731
    if r.get("operativo") is None and fam == "oficial" and ok("operativo") and k in (sec.get("oficial") or {}):
        r["operativo"] = sec["oficial"][k][0]
        r["fuentes"]["operativo"] = "SEC"
    if r.get("da") is None and ok("da") and k in control["da"][2]:
        r["da"] = control["da"][2][k][0]
        r["fuentes"]["da"] = "SEC"
    if r.get("deuda") is None:
        if sin_deuda:
            if (sec.get("norma") or "US GAAP") == "IFRS":
                v = (sec.get("alquileres") or {}).get(k)
                r["deuda"] = v[0] if v else None
            else:
                r["deuda"] = ((sec.get("alquileres_financieros") or {}).get(k) or [0])[0] or 0.0
            r["fuentes"]["deuda"] = "sin deuda (cero)"
        elif ok("deuda") and k in control["deuda"][2]:
            r["deuda"] = control["deuda"][2][k][0]
            r["fuentes"]["deuda"] = "SEC"
    if r.get("caja") is None and ok("caja") and k in (sec.get("caja") or {}):
        r["caja"] = sec["caja"][k][0]
        r["fuentes"]["caja"] = "SEC"
    for n, kk in (("mino", "minoritaria"), ("pref", "preferidas")):
        if r.get(n) is None:
            if ok(n):
                r[n] = ((sec.get(kk) or {}).get(k) or [0.0])[0] or 0.0
            elif base is not None:
                r[n] = 0.0                    # año de Yahoo sin el renglón: no tiene
    if not r.get("acciones"):
        # la variación de la SEC entre este año y el siguiente, aplicada a las acciones de Yahoo (así no importa la unidad del ADR)
        sig = next((b for b in sorted(anios_y) if b > a and anios_y[b].get("acciones")), None)
        acc_s = sec.get("acciones") or {}
        if sig is not None and k in acc_s and str(sig) in acc_s and acc_s[str(sig)][0]:
            r["acciones"] = anios_y[sig]["acciones"] * acc_s[k][0] / acc_s[str(sig)][0]
            r["fuentes"]["acciones"] = "SEC (variación)"
    r["faltan"] = [n for n in ("operativo", "da", "deuda", "caja", "mino", "pref", "acciones") if r.get(n) is None]
    return r


def ev_ebitda_anio(r, precio, fx=1.0, k=1.0):
    """EV/EBITDA de un año. Montos en la moneda de los estados × fx (a la moneda de la cotización). Capitalización = precio al cierre del año
    fiscal × acciones de ese año × k, con k = capitalización de hoy ÷ (precio de hoy × acciones del último balance): así la unidad de las
    acciones (ordinarias, ADR, clases) no importa. -> (valor, motivo)"""
    if r.get("faltan"):
        return None, "faltan: " + ", ".join(r["faltan"])
    if not precio:
        return None, "sin precio al cierre del año fiscal"
    acc = r.get("acciones")
    if not acc:
        return None, "sin acciones"
    ebitda = (r["operativo"] + abs(r["da"])) * fx
    if ebitda <= 0:
        return None, "EBITDA negativo o cero"
    ev = precio * acc * (k or 1.0) + (r["deuda"] + r["mino"] + r["pref"] - r["caja"]) * fx
    if ev <= 0:
        return None, "valor de empresa negativo"
    v = ev / ebitda
    if not 0 < v < VAL_MAX:
        return None, f"valor fuera de rango ({v:.1f})"
    return v, None


def mediana(valores):
    vs = sorted(valores)
    n = len(vs)
    if not n:
        return None
    return vs[n // 2] if n % 2 else (vs[n // 2 - 1] + vs[n // 2]) / 2


def precio_al_cierre(hist, fin):
    """Cierre del mes del cierre fiscal (historial mensual de Yahoo: cada barra es un mes)."""
    try:
        f = _dt.date.fromisoformat(str(fin)[:10])
        sub = hist[(hist.index.year == f.year) & (hist.index.month == f.month)]
        if sub.empty:
            return None
        return _num(sub["Close"].iloc[-1])
    except Exception:  # noqa: BLE001
        return None


def _hace_un_anio(fin):
    f = _dt.date.fromisoformat(str(fin)[:10])
    try:
        return str(f.replace(year=f.year - 1))
    except ValueError:                   # 29 de febrero
        return str(f.replace(year=f.year - 1, day=28))


def _cerca(f1, f2, dias=20):
    try:
        return abs((_dt.date.fromisoformat(str(f1)[:10]) - _dt.date.fromisoformat(str(f2)[:10])).days) <= dias
    except Exception:  # noqa: BLE001
        return False


RECONCILED_Y = "Reconciled Depreciation"
RECONCILED_TOL = 0.25         # la depreciación trimestral del estado de resultados solo si 4 trimestres suman ±25 % del último año (BABA no)
MESES_HUECO = 6               # Guille 16/12/2026: un hueco del oficial se tapa con el último año oficial durante 6 meses
EXTRAORDINARIO = 0.25         # Guille 19/12/2026 (E1): si el oficial se aleja más de 25 % del de Yahoo en un período, en ese período va Yahoo
DEFINICION_ANIOS = 3          # Guille 19/12/2026: con E1 en 3 o más de los últimos 5 años no es un extraordinario sino otra definición (DIS)
DEFINICION_VENTANA = 5        #   → la empresa entera va con Yahoo (dato de hoy, mediana, ficha, score y archivo)


def extraordinario(oficial, yahoo):
    """E1 (Guille 19/12/2026): True si en un período el resultado operativo oficial («as reported», incluye los cargos y ganancias de una sola
    vez) se aleja más de 25 % del «Operating Income» de Yahoo (que los deja afuera). Gilead 12 meses a sep-2026: −2.362 contra 11.699."""
    if oficial is None or yahoo is None:
        return False
    if yahoo == 0:
        return oficial != 0
    return abs(oficial - yahoo) / abs(yahoo) > EXTRAORDINARIO


def _pct_dif(oficial, yahoo):
    return f"{(oficial - yahoo) / abs(yahoo) * 100:+.0f} %" if yahoo else "Yahoo en cero"


def resultado_operativo(op_yahoo, oficial, fam):
    """El resultado operativo de cada período para la ficha, el score de dividendos y el archivo (Guille 19/12/2026, B1: siguen a la valuación).
    op_yahoo / oficial = {período: valor} con «Operating Income» y «Total Operating Income As Reported»; fam = familia de la valuación.
    - fam «oficial»: el oficial; si en ese período es un extraordinario (E1), el de Yahoo. Período sin oficial: nada (no se mezclan definiciones).
    - fam «yahoo»: el de Yahoo; si a Yahoo le falta ese período, el oficial (blindaje de B1).
    -> (serie {período: valor}, extraordinarios {período: (oficial, yahoo)}, respaldos [períodos con el oficial por falta de Yahoo])"""
    op_yahoo, oficial = op_yahoo or {}, oficial or {}
    serie, extra, resp = {}, {}, []
    for k in list(op_yahoo) + [x for x in oficial if x not in op_yahoo]:
        y, o = op_yahoo.get(k), oficial.get(k)
        if fam == "oficial":
            if o is not None and extraordinario(o, y):
                serie[k] = y
                extra[k] = (o, y)
            else:
                serie[k] = o
        else:
            if y is None and o is not None:
                serie[k] = o
                resp.append(k)
            else:
                serie[k] = y
    return serie, extra, resp


def texto_extraordinarios(extra, etiqueta=str):
    return "; ".join(f"{etiqueta(k)}: oficial {o / 1e6:,.0f} contra Yahoo {y / 1e6:,.0f} millones ({_pct_dif(o, y)})".replace(",", ".")
                     for k, (o, y) in extra.items())


def _ultimo_anual_da(cashflow0):
    cols = sorted(getattr(cashflow0, "columns", []), reverse=True) if cashflow0 is not None and not getattr(cashflow0, "empty", True) else []
    for c in cols:
        v = celda(cashflow0, DA_Y, c)
        if v is not None:
            return abs(v), str(c)[:10]
    return None, None


def _da_12m(qi, qc, q, cashflow0, sec, control, fin=None, tyc=None, cf=None):
    """Depreciación de los últimos 12 meses -> (valor, fuente). Orden: flujo trimestral de Yahoo → «Reconciled Depreciation» trimestral del
    estado de resultados (misma cifra que la del flujo por año; solo si 4 trimestres suman ±25 % del último año) → 12 meses de la SEC →
    la del último año fiscal (Guille 16/12, grupo 2 opción A: la depreciación cambia poco de un año a otro).
    fin (21/12/2026): el resultado operativo salió de la SEC porque Yahoo está atrasado → primero la depreciación de la SEC del mismo período."""
    if fin:
        nom = (control or {}).get("da", (False, None, {}))
        t_da = ((sec or {}).get("ttm_depreciacion") or {}).get(nom[1]) if nom[0] else None
        if t_da and t_da.get("valor") is not None and _cerca(t_da["fin"], fin):
            return t_da["valor"], "SEC (12 meses)"
    if len(q) == 4:
        da4 = [celda(qc, DA_Y, c) for c in q]
        from data import yahoo_limpio as YL                   # 24/12/2026: el mismo criterio que la ficha
        c12 = YL._columna_12m(qc, tyc)
        w = celda(tyc, DA_Y, c12) if c12 is not None else None
        if w is not None and (cf == "yahoo" or not all(v is not None for v in da4)):
            return abs(w), "Yahoo (12 meses)"
        if all(v is not None for v in da4):
            return sum(abs(x) for x in da4), "Yahoo"
        rd = [celda(qi, RECONCILED_Y, c) for c in q]
        anual, _ = _ultimo_anual_da(cashflow0)
        if all(v is not None for v in rd) and anual and abs(sum(abs(x) for x in rd) - anual) <= RECONCILED_TOL * anual:
            return sum(abs(x) for x in rd), "Yahoo (estado de resultados)"
        nom = (control or {}).get("da", (False, None, {}))
        t_da = ((sec or {}).get("ttm_depreciacion") or {}).get(nom[1]) if nom[0] else None
        if t_da and t_da.get("valor") is not None and _cerca(t_da["fin"], str(q[0])[:10]):
            return t_da["valor"], "SEC (12 meses)"
    anual, fin = _ultimo_anual_da(cashflow0)
    if anual is not None:
        return anual, f"último año fiscal ({fin})"
    return None, None


ATRASO_DIAS = 45


def _sec_mas_nueva(t, q):
    """21/12/2026 (regla de fuentes de Guille del 12/12: si a Yahoo le falta un dato, la SEC): los 12 meses de la SEC terminan más de 45 días
    después del último trimestre de Yahoo = Yahoo todavía no cargó el último trimestre (NVDA y MU el 21/12)."""
    try:
        return (t.get("valor") is not None and bool(q) and
                (_dt.date.fromisoformat(str(t["fin"])[:10]) - _dt.date.fromisoformat(str(q[0])[:10])).days > ATRASO_DIAS)
    except Exception:  # noqa: BLE001
        return False


def _op_12m(fam, qi, q, sec, ty=None, cr=None):
    """24/12/2026 (error corregido): `ty` = los 12 meses que publica Yahoo. Van si así lo dice el criterio de la ficha (`cr`, yahoo_limpio.criterio_12m) o si a un
    trimestre le falta el dato (Boeing sin el segundo de 2026: entraba el oficial de la SEC, con la venta de Jeppesen adentro)."""
    from data import yahoo_limpio as YL
    fila = OFICIAL_Y if fam == "oficial" else OPERATIVO_Y
    t0 = (sec or {}).get("ttm_oficial") or {}
    if fam == "oficial" and _sec_mas_nueva(t0, q):
        return t0["valor"], "SEC (12 meses; Yahoo sin el último trimestre)"
    if len(q) == 4:
        op4 = [celda(qi, fila, c) for c in q]
        c12 = YL._columna_12m(qi, ty)
        w = YL._v(ty, fila, c12) if c12 is not None else None
        if all(v is not None for v in op4):
            if w is not None and cr == "yahoo":
                return w, "Yahoo (12 meses)"
            return sum(op4), "Yahoo"
        if w is not None:
            return w, "Yahoo (12 meses)"
        t = (sec or {}).get("ttm_oficial") or {}
        if fam == "oficial":
            if t.get("valor") is not None and _cerca(t["fin"], str(q[0])[:10]):
                return t["valor"], "SEC (12 meses)"
        else:                                        # blindaje de B1 (Guille 19/12): a Yahoo le faltan trimestres → el oficial de los 12 meses
            of4 = [celda(qi, OFICIAL_Y, c) for c in q]
            if all(v is not None for v in of4):
                return sum(of4), "oficial: Yahoo sin su resultado operativo de los 4 trimestres"
            if t.get("valor") is not None and _cerca(t["fin"], str(q[0])[:10]):
                return t["valor"], "oficial de la SEC (12 meses): Yahoo sin su resultado operativo de los 4 trimestres"
    return None, None


def _trimestres(qi):
    return sorted(getattr(qi, "columns", []), reverse=True)[:4] if qi is not None and not getattr(qi, "empty", True) else []


def _meses_desde_cierre(income0, hoy):
    cols = list(getattr(income0, "columns", []))
    if not cols:
        return None
    fin = max(cols)
    f = fin.date() if hasattr(fin, "date") else _dt.date.fromisoformat(str(fin)[:10])
    return (hoy - f).days / 30.44


def otra_definicion(income0, sec):
    """Guille 19/12/2026: en cuántos de los últimos 5 años fiscales el oficial (Yahoo «as reported» o, si falta, la SEC) se aleja más de 25 %
    del «Operating Income» de Yahoo. Solo cuentan los años con los dos datos. -> (cantidad, [años])."""
    cols = sorted(getattr(income0, "columns", []), reverse=True) if income0 is not None and not getattr(income0, "empty", True) else []
    if not cols:
        return 0, []
    ult = _anio(cols[0])
    por_anio = {_anio(c): c for c in cols}
    of_sec = (sec or {}).get("oficial") or {}
    malos = []
    for a in range(ult, ult - DEFINICION_VENTANA, -1):
        c = por_anio.get(a)
        y = celda(income0, OPERATIVO_Y, c) if c is not None else None
        o = celda(income0, OFICIAL_Y, c) if c is not None else None
        if o is None:
            o = (of_sec.get(str(a)) or [None])[0]
        if extraordinario(o, y):
            malos.append(a)
    return len(malos), malos


def elegir_familia(fam_base, qi, income0, sec, hoy):
    """Qué resultado operativo usa HOY la empresa, para el dato de hoy y para su mediana (siempre el mismo en los dos: peras con peras).
    Guille 16/12/2026 (grupo 1):
    - El oficial está en los 4 últimos trimestres (o la SEC da sus 12 meses) → oficial.
    - Casi nunca tiene el oficial trimestral (2 de 4 o menos: ERIC, HON, SBS, TIMB) → Yahoo siempre, como las que no presentan resultado operativo.
    - Hueco suelto (3 de 4: RACE, STLA) → el último año oficial hasta 6 meses después del cierre; pasados los 6 meses, Yahoo (dato de hoy y
      mediana) hasta que vuelva el oficial.
    - Respaldo (la regla de Guille): si Yahoo tampoco tiene los 4 trimestres, hasta 6 meses el último año oficial; después, lo último de Yahoo.
    -> (familia, motivo, alerta o None)"""
    if fam_base != "oficial":
        return "yahoo", "la empresa no presenta resultado operativo (3A)", None
    n_def, anios_def = otra_definicion(income0, sec)
    if n_def >= DEFINICION_ANIOS:
        return "yahoo", (f"otra definición: el oficial se aleja más de 25 % del de Yahoo en {n_def} de los últimos {DEFINICION_VENTANA} años "
                         f"({', '.join(str(a) for a in anios_def)}): Yahoo siempre"), None
    q = _trimestres(qi)
    if len(q) < 4:
        return "oficial", "no publica trimestres: último año o semestre oficial", None
    n_of = sum(1 for c in q if celda(qi, OFICIAL_Y, c) is not None)
    t = (sec or {}).get("ttm_oficial") or {}
    if n_of == 4 or (t.get("valor") is not None and _cerca(t["fin"], str(q[0])[:10])):
        return "oficial", "oficial", None
    meses = _meses_desde_cierre(income0, hoy)
    a_tiene = all(celda(qi, OPERATIVO_Y, c) is not None for c in q)
    if n_of <= 2:
        if a_tiene:
            return "yahoo", f"casi nunca tiene el oficial trimestral ({n_of} de 4): Yahoo siempre", None
        if meses is not None and meses <= MESES_HUECO:
            return "oficial", "respaldo: Yahoo sin los 4 trimestres, último año oficial (menos de 6 meses)", \
                "Yahoo no trae los 4 trimestres del resultado operativo: se usa el último año oficial. Para revisar a mano."
        return "yahoo", "respaldo: Yahoo sin los 4 trimestres y más de 6 meses del cierre", \
            "Yahoo no trae los 4 trimestres del resultado operativo y pasaron más de 6 meses del cierre. Para revisar a mano."
    # hueco suelto (3 de 4)
    if meses is not None and meses <= MESES_HUECO:
        return "oficial", f"hueco del oficial en un trimestre: último año oficial ({meses:.0f} meses del cierre)", None
    if a_tiene:
        return "yahoo", f"hueco del oficial y {meses:.0f} meses del cierre: Yahoo hasta que vuelva el oficial", \
            f"falta el resultado operativo oficial de un trimestre y pasaron {meses:.0f} meses del cierre: dato de hoy y mediana con el de Yahoo hasta que vuelva."
    return "oficial", "hueco del oficial y Yahoo sin los 4 trimestres: último año oficial", \
        "falta el resultado operativo de un trimestre en las dos definiciones de Yahoo: último año oficial. Para revisar a mano."


SEMESTRALES_12M = True          # 25/12/2026 (Guille, punto 2): False = el último año fiscal, como hasta la v1.5.140


def _semestral_12m(fam, income0, cashflow0, ty, tyc):
    """Las que informan por semestre (Rio Tinto, Vodafone, National Grid, Gold Fields, Unilever) no tienen 4 trimestres para sumar, pero Yahoo publica sus 12
    meses. Van si terminan después del último año fiscal, igual que ya hacía el P/E: antes el EV/EBITDA de hoy usaba el año fiscal, hasta 11 meses atrás.
    -> (resultado operativo, depreciación, fecha, de dónde sale la depreciación) o None."""
    from data import yahoo_limpio as YL
    try:
        c, a = max(ty.columns), max(income0.columns)
        if (c - a).days < 60:
            return None
        op = YL._v(ty, OFICIAL_Y if fam == "oficial" else OPERATIVO_Y, c)
        ct = max(tyc.columns) if tyc is not None and not getattr(tyc, "empty", True) else None
        da = celda(tyc, DA_Y, ct) if ct is not None and abs((ct - c).days) <= 20 else None
    except (TypeError, ValueError, AttributeError):
        return None
    fd = "Yahoo (12 meses)"
    if da is None:
        da, fin = _ultimo_anual_da(cashflow0)
        fd = f"último año fiscal ({fin})"
    return (op, abs(da), str(c)[:10], fd) if op is not None and da is not None else None


def doce_meses(fam, qi, qc, income0, cashflow0, sec, control=None, info=None, ty=None, tyc=None, cr=None, cf=None):
    """EBITDA de los últimos 12 meses en la moneda de los estados -> (valor, fuente, alerta o None).
    Resultado operativo de la familia (4 trimestres de Yahoo, o los 12 meses de la SEC si es el oficial) + depreciación (`_da_12m`).
    Si falta el resultado operativo de los trimestres: el del último año fiscal (con alerta si la empresa publica trimestres)."""
    sec = sec or {}
    q = _trimestres(qi)
    nombre = "oficial" if fam == "oficial" else "Yahoo (la empresa no presenta resultado operativo)"
    info = info if info is not None else {}
    op, fo = _op_12m(fam, qi, q, sec, ty, cr)
    if op is not None:
        atrasado = bool(fo and "sin el último trimestre" in fo)
        da, fd = _da_12m(qi, qc, q, cashflow0, sec, control, fin=((sec.get("ttm_oficial") or {}).get("fin") if atrasado else None), tyc=tyc, cf=cf)
        info.update(op=op, da=da, fuente_op=fo)
        if da is not None:
            if fo == fd == "Yahoo":
                return op + da, f"{nombre}: 4 trimestres", None
            return op + da, f"{nombre} (12 meses: resultado operativo de {fo}, depreciación de {fd})", None
    if SEMESTRALES_12M and len(q) < 4:
        r = _semestral_12m(fam, income0, cashflow0, ty, tyc)
        if r:
            info.update(op=r[0], da=r[1], fuente_op="Yahoo (12 meses, informa por semestre)")
            return r[0] + r[1], f"{nombre} (12 meses a {r[2]}, informa por semestre; depreciación de {r[3]})", None
    # último año fiscal
    fila = OFICIAL_Y if fam == "oficial" else OPERATIVO_Y
    cols = sorted(getattr(income0, "columns", []), reverse=True)
    if cols:
        c = cols[0]
        opa = celda(income0, fila, c)
        if opa is None and fam == "oficial":
            opa = ((sec.get("oficial") or {}).get(str(_anio(c))) or [None])[0]
        daa = celda(cashflow0, DA_Y, c)
        if opa is None and fam != "oficial":         # blindaje de B1: Yahoo sin su resultado operativo del año → el oficial
            opa = celda(income0, OFICIAL_Y, c)
        info.update(op=opa, da=daa, fuente_op="último año fiscal", fin=str(c)[:10])
        if opa is not None and daa is not None:
            alerta = None
            if len(q) == 4 and any(celda(qi, OPERATIVO_Y, x) is not None for x in q):
                motivo = ((sec.get("ttm_oficial") or {}).get("motivo") if fam == "oficial" else None) or \
                    "Yahoo no trae el resultado operativo de todos los trimestres"
                alerta = f"dato de hoy del EV/EBITDA con el último año fiscal ({str(c)[:10]}): {motivo}. Para revisar a mano."
            return opa + abs(daa), f"{nombre} del último año fiscal ({str(c)[:10]})", alerta
    return None, None, "sin resultado operativo o depreciación para el dato de hoy del EV/EBITDA. Para revisar a mano."


def deuda_hoy(qb, balance0, sec, sin_deuda):
    """Deuda (regla A) + minoritaria + preferidas − caja del último balance (trimestral si hay), en la moneda de los estados -> (neto, detalle)."""
    sec = sec or {}
    for df in (qb, balance0):
        cols = sorted(getattr(df, "columns", []), reverse=True) if df is not None and not getattr(df, "empty", True) else []
        if not cols:
            continue
        c = cols[0]
        tot, alq = celda(df, DEUDA_Y, c), celda(df, ALQ_Y, c)
        if tot is None and sin_deuda:
            tot = 0.0
        caja = celda(df, CAJA_Y, c)
        if tot is None or caja is None:
            continue
        if (sec.get("norma") or "US GAAP") == "IFRS":
            deuda = tot
        else:
            deuda = tot - (alq or 0) + alquiler_financiero(sec, fecha=c)
        mino, pref = celda(df, MINO_Y, c) or 0.0, celda(df, PREF_Y, c) or 0.0
        return deuda + mino + pref - caja, {"fecha": str(c)[:10], "deuda": deuda, "caja": caja, "minoritaria": mino, "preferidas": pref}
    return None, None


CAP_TOLERANCIA = 0.05     # v1.5.127 (Guille 19/12/2026): capitalización contra precio × acciones ÷ ADR, más de 5 % → aviso


def control_capitalizacion(mc, precio_hoy, qb, balance0, n_adr=1.0):
    """Blindaje de la capitalización (Guille 19/12/2026, «1A»): precio de hoy × acciones del último balance ÷ acciones por ADR de la tabla.
    -> (cuenta, diferencia relativa) o (None, None) si falta algún dato."""
    for df in (qb, balance0):
        cols = sorted(getattr(df, "columns", []), reverse=True) if df is not None and not getattr(df, "empty", True) else []
        for c in cols[:1]:
            acc = celda(df, ACC_Y, c)
            if acc and precio_hoy and n_adr:
                cuenta = precio_hoy * acc / n_adr
                return cuenta, (abs(mc - cuenta) / cuenta if mc else None)
    return None, None


def capitalizacion_por_adr(mc, precio_hoy, qb, balance0, n_adr, cap_sa=None):
    """Guille 22/12/2026 («BSBR, opción A»): Yahoo multiplica el precio del ADR por todas las acciones sin dividir por las acciones por ADR
    (BSBR: 1 ADR = 2 acciones → el doble). Devuelve precio × acciones ÷ acciones por ADR SOLO si se cumplen las tres cosas:
    1) la tabla de ADR dice que el ADR no es 1 acción; 2) la capitalización de Yahoo es precio × acciones SIN dividir (±5 %);
    3) la cuenta coincide con Stock Analysis (±5 %; `cap_sa`: función que la pide, se llama solo si se cumplen 1 y 2). Si no, None (queda Yahoo).
    La condición 2 deja afuera a las que no cierran por otro motivo (IBKR: solo cuenta la clase A; CX y TV: CPO; LVS, TEM, XRX)."""
    if not (mc and precio_hoy and n_adr) or abs(n_adr - 1) < 1e-9:
        return None
    cuenta, _ = control_capitalizacion(mc, precio_hoy, qb, balance0, n_adr)
    if not cuenta or abs(mc / (cuenta * n_adr) - 1) > CAP_TOLERANCIA or abs(mc / cuenta - 1) <= CAP_TOLERANCIA:
        return None
    sa = cap_sa() if callable(cap_sa) else cap_sa
    return cuenta if sa and abs(cuenta / sa - 1) <= CAP_TOLERANCIA else None


def factor_acciones(mc, precio_hoy, qb, balance0, n_inv=1.0):
    """k = capitalización de hoy ÷ (precio de hoy × acciones del último balance). Sin datos: n_inv (relación del ADR)."""
    for df in (qb, balance0):
        cols = sorted(getattr(df, "columns", []), reverse=True) if df is not None and not getattr(df, "empty", True) else []
        for c in cols[:1]:
            acc = celda(df, ACC_Y, c)
            if acc and mc and precio_hoy:
                return mc / (precio_hoy * acc)
    return n_inv or 1.0


def valuacion(ticker, income0, balance0, cashflow0, qi, qc, qb, hist, mc, sec=None, fx_anio=None, fxr=1.0, n_inv=1.0, precio_hoy=None,
              hoy=None, cap_anio=None, ty=None, tyc=None):
    """Todo el EV/EBITDA propio de una empresa. Montos de Yahoo y de la SEC en la moneda de los estados (sin convertir).
    -> {"actual", "mediana", "anios" {año: valor}, "anios_n", "familia", "fuente_actual", "fuentes_anios", "alertas" [...], "detalle"}"""
    sec = sec or {}
    fx_anio = fx_anio or {}
    out = {"actual": None, "mediana": None, "anios": {}, "anios_n": 0, "alertas": [], "detalle": {}}
    fam_base = familia(income0, sec)
    fam, motivo_fam, alerta_fam = elegir_familia(fam_base, qi, income0, sec, hoy or _dt.date.today())
    out["familia"] = fam
    out["detalle"]["familia"] = motivo_fam
    if alerta_fam:
        out["alertas"].append(alerta_fam)
    sin_deuda = deuda_cero(balance0, sec)
    out["detalle"]["sin_deuda"] = sin_deuda
    ay = anios_yahoo(income0, balance0, cashflow0, sec, fam)
    control = control_sec(ay, sec) if (sec and ay) else None
    # Yahoo rotula en moneda local estados que vienen en dólares (VALE, EMBJ, PBR): si la SEC los tiene en dólares y coinciden con Yahoo
    # tal cual, no se convierte nada (misma idea que yahoo_extra.estados_en_dolares)
    if control and fxr != 1.0:
        uni = {v[1] for k in ("oficial", "caja") for v in ((sec.get(k) or {}).values())}
        coinciden = any(control[k][0] and comparar(sec.get(n), {a: r.get(k) for a, r in ay.items() if r.get(k) is not None})[0]
                        for k, n in (("operativo", "oficial"), ("caja", "caja")))
        if uni == {"USD"} and coinciden:
            fx_anio, fxr = {}, 1.0
            out["detalle"]["moneda"] = "estados en dólares aunque Yahoo diga otra moneda (la SEC lo confirma): sin conversión"
    # --- dato de hoy ---
    from data import yahoo_limpio as YL
    ty = YL.gastos_completos(income0, ty)                      # Vodafone: los 12 meses de Yahoo sin todos los gastos (7.166 y no 3.872 millones), igual que la ficha
    cr, _q = YL.criterio_12m(qi, ty, income0, ticker)          # 24/12/2026: la suma de trimestres o los 12 meses de Yahoo, igual que la ficha
    cf = YL.criterio_flujo(qc, tyc, cr)
    info = {}
    e12, fuente, alerta = doce_meses(fam, qi, qc, income0, cashflow0, sec, control, info, ty, tyc, cr, cf)
    if fam == "oficial" and info.get("op") is not None:
        # E1 (Guille 19/12/2026): si en los 12 meses el oficial se aleja más de 25 % del de Yahoo (un extraordinario), ese período va con Yahoo
        info_y = {}
        e12_y, fuente_y, alerta_y = doce_meses("yahoo", qi, qc, income0, cashflow0, sec, control, info_y, ty, tyc, cr, cf)
        if info_y.get("fuente_op", "").startswith("oficial") or info_y.get("op") is None:
            info_y = {}                                # Yahoo sin su propio dato de esos 12 meses: no hay con qué comparar
        if info_y and info_y.get("fuente_op") == info.get("fuente_op") == "último año fiscal" and info_y.get("fin") != info.get("fin"):
            info_y = {}                                # otro período: no se compara
        if info_y and "sin el último trimestre" in str(info.get("fuente_op")):
            info_y = {}                                # 27/12/2026 (error corregido): la SEC ya tiene el último trimestre y Yahoo no: son otros 12 meses. AVGO, MU y
            #                                            DELL ganaron más en el trimestre nuevo, se tomaba como extraordinario y el dato de hoy volvía al de Yahoo, atrasado
        if info_y and extraordinario(info["op"], info_y["op"]):
            out["detalle"]["extraordinario_hoy"] = (info["op"], info_y["op"])
            out["alertas"].append(f"extraordinario en los últimos 12 meses: resultado operativo oficial {info['op'] / 1e6:,.0f} contra Yahoo "
                                  f"{info_y['op'] / 1e6:,.0f} millones ({_pct_dif(info['op'], info_y['op'])}): el dato de hoy va con el de Yahoo hasta "
                                  f"que la diferencia baje de 25 %.".replace(",", "."))
            e12, fuente, alerta = e12_y, f"Yahoo (extraordinario en el oficial) — {fuente_y}", alerta_y
    elif fam != "oficial" and str(info.get("fuente_op", "")).startswith("oficial"):
        out["alertas"].append(f"Yahoo no trae su resultado operativo de los 12 meses: el dato de hoy va con el oficial ({info['fuente_op']}). Para revisar.")
    if alerta:
        out["alertas"].append(alerta)
    if e12 is not None and e12 <= 0:
        out["detalle"]["ebitda_negativo"] = True        # Guille 16/12 (N2): sin EV/EBITDA de hoy, como el P/FCF negativo
        out["alertas"].append(f"EBITDA de 12 meses negativo o cero ({e12 / 1e6:,.1f} millones, {fuente}): sin EV/EBITDA propio de hoy.".replace(",", "X").replace(".", ",").replace("X", "."))
    neto, det = deuda_hoy(qb, balance0, sec, sin_deuda)
    out["detalle"]["hoy"] = det
    # --- blindaje de la capitalización (Guille 19/12/2026, «1A») ---
    if not mc:
        out["detalle"]["sin_capitalizacion"] = True
        out["alertas"].append("sin capitalización de hoy (ni Yahoo ni Stock Analysis): sin EV/EBITDA propio (hoy ni mediana) hasta revisarla.")
        return out
    try:
        from data import adr as _ADR
        n_adr = _ADR.relacion(ticker) or 1.0
    except Exception:  # noqa: BLE001
        n_adr = 1.0
    cuenta, dif = control_capitalizacion(mc, precio_hoy, qb, balance0, n_adr)
    out["detalle"]["control_capitalizacion"] = {"capitalizacion": mc, "cuenta": cuenta, "dif": dif, "acciones_por_adr": n_adr}
    if dif is not None and dif > CAP_TOLERANCIA:
        out["alertas"].append(f"la capitalización ({mc / 1e6:,.0f} millones) no cierra con precio × acciones ÷ ADR ({cuenta / 1e6:,.0f} millones, "
                              f"{dif * 100:.1f} % de diferencia; acciones por ADR {n_adr:g}). Para revisar.".replace(",", "."))
    if e12 and e12 > 0 and neto is not None and mc:
        ev = mc + neto * fxr
        v = ev / (e12 * fxr) if ev > 0 else None
        if v and 0 < v < 500:
            out["actual"] = round(v, 3)
            out["ebitda_12m"] = e12
            out["fuente_actual"] = f"cuenta de la app: {fuente}"
    # --- mediana de los últimos 5 años fiscales ---
    for a, r in ay.items():
        if fam == "oficial" and r["operativo"] is None and str(a) not in ((sec or {}).get("oficial") or {}):
            out["alertas"].append(f"{a}: falta el resultado operativo oficial (ni Yahoo ni la SEC). Para revisar a mano.")
    if not ay:
        return out
    ult = max(ay)
    ventana = list(range(ult - MEDIANA_ANIOS + 1, ult + 1))
    out["detalle"]["control_sec"] = {k: (v[0], v[1]) for k, v in (control or {}).items()}
    kf = factor_acciones(mc, precio_hoy, qb, balance0, n_inv)
    out["detalle"]["k_acciones"] = round(kf, 6)
    vals, motivos, extra_anios, resp_anios = {}, {}, {}, []
    for a in ventana:
        if a in ay:
            fin = ay[a]["fin"]
        elif a < min(ay):
            fin = ay[min(ay)]["fin"]
            for _ in range(min(ay) - a):
                fin = _hace_un_anio(fin)
        else:
            motivos[a] = "sin datos"
            continue
        r = completar(a, ay.get(a), ay, sec, control, fam, sin_deuda)
        if fam == "oficial" and extraordinario(r.get("operativo"), r.get("operativo_y")):     # E1 en el año (misma regla en todos los períodos)
            extra_anios[a] = (r["operativo"], r["operativo_y"])
            r["operativo"] = r["operativo_y"]
            r["fuentes"]["operativo"] = "Yahoo (extraordinario en el oficial)"
        if str(r["fuentes"].get("operativo", "")).startswith(("oficial", "SEC: oficial")) and fam != "oficial":
            resp_anios.append(a)
        fx = fx_anio.get(a, fxr) if fx_anio else fxr
        p_fin, k_anio = precio_al_cierre(hist, fin), kf
        if cap_anio and p_fin and r.get("acciones") and kf:            # 23/12/2026: capitalización verdadera del año (data/capitalizacion.py)
            c_app = p_fin * r["acciones"] * kf
            k_anio = kf * cap_anio(fin, c_app) / c_app
        v, m = ev_ebitda_anio(r, p_fin, fx, k_anio)
        if v is None:
            motivos[a] = m
        else:
            vals[a] = round(v, 2)
            out.setdefault("fuentes_anios", {})[str(a)] = "SEC" if a not in ay else ("Yahoo + SEC" if any("SEC" in str(x) for x in r["fuentes"].values()) else "Yahoo")
    if extra_anios:
        out["detalle"]["extraordinarios"] = {str(a): v for a, v in extra_anios.items()}
        out["alertas"].append("extraordinario en el resultado operativo oficial (más de 25 % contra Yahoo), esos años de la mediana van con el de Yahoo: "
                              + texto_extraordinarios(dict(sorted(extra_anios.items(), reverse=True))))
    if resp_anios:
        out["alertas"].append("Yahoo no trae su resultado operativo en " + ", ".join(str(a) for a in sorted(resp_anios, reverse=True))
                              + ": esos años de la mediana van con el oficial. Para revisar.")
    out["anios"] = {str(a): v for a, v in sorted(vals.items(), reverse=True)}
    out["anios_n"] = len(vals)
    out["detalle"]["motivos"] = {str(a): m for a, m in motivos.items()}
    if len(vals) >= MIN_ANIOS:
        out["mediana"] = round(mediana(list(vals.values())), 2)
    return out
