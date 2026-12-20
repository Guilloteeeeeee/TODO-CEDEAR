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


# --- capa 2 -----------------------------------------------------------------------------------------------------------------------------------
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


def escribir_medicion(medicion, fecha, ruta=None):
    with open(ruta or RUTA_MEDICION, "w", encoding="utf-8") as f:
        json.dump({"fecha": fecha, "comparaciones": medicion}, f, ensure_ascii=False, indent=0)
