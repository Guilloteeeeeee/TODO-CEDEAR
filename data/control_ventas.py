"""
v1.5.125 — Control de las ventas (Ingresos) de cada año fiscal (Guille, 13/12/2026).

Regla de Guille:
  1. Si Yahoo cambia más de 5 % las ventas de un año ya guardado en el archivo histórico, se mira Stock Analysis.
  2. Si Stock Analysis da lo mismo que el Yahoo nuevo (dentro de 5 %), el dato de Yahoo queda confirmado y el circuito se apaga (sin mail).
  3. Si Stock Analysis da distinto, se usa Stock Analysis como parche, se avisa por mail y se busca el dato en la SEC (bajar_sec.bat):
       - la SEC coincide con Stock Analysis → el parche queda confirmado;
       - la SEC coincide con el Yahoo nuevo → vuelve Yahoo;
       - la SEC no coincide con ninguno → v1.5.127 (Guille 13/12, red de seguridad de 5 %): se toma como error de lectura de la SEC, queda
         Stock Analysis y va alerta por mail (antes quedaba la SEC: NIO 2022/2023 quedó en 122,7 y 167,2 millones en lugar de 49.269 y 55.618);
       - la empresa no presenta en la SEC → se usa Yahoo.
  Lo que no se puede resolver (Stock Analysis sin el año o en otra moneda) queda con el último dato bueno guardado, con alerta.
  4. v1.5.127 (Guille 13/12: «para que el dato sirva tiene que coincidir con Stock Analysis»): cada año fiscal se compara también con Stock
     Analysis aunque no haya cambiado; si se separa más de 5 %, mismo camino que el punto 3. En los bancos Stock Analysis resta las provisiones
     por incobrables: se suman de vuelta para comparar (BAC 2025: 107.422 + 5.675 = 113.097, igual que el informe del banco y Yahoo).
     La columna de 12 meses no se compara (Stock Analysis la arma con otro trimestre de corte).

  5. v1.5.127 — REGLA NUEVA DE GUILLE (14/12/2026), para TODOS los datos (no solo ventas ni solo bancos):
     - si Yahoo y Stock Analysis tienen el dato con el MISMO NOMBRE y la cifra cambia más de 5 % (o no coincide con Stock Analysis, en las
       ventas): QUEDA YAHOO mientras se corre la SEC, y va el mail;
     - si Yahoo CAMBIÓ EL NOMBRE del dato (dejó de mandar la fila y la app tuvo que usar otra, o no la manda más) y Stock Analysis lo sigue
       teniendo: se activa STOCK ANALYSIS mientras se corre la SEC (si Stock Analysis también lo cambió, vuelve al caso anterior: queda Yahoo);
     - la SEC confirma a uno (Yahoo, Stock Analysis o lo guardado) → queda el confirmado; no coincide con ninguno → queda YAHOO y mail para
       revisar a mano (reemplaza a la red de seguridad del 13/12, que dejaba Stock Analysis); la empresa no presenta en la SEC → Yahoo (decide
       Guille con el mail).
     Las filas distintas de las ventas se revisan contra lo guardado (capa 2); compararlas siempre contra Stock Analysis espera la medición.

Registro de cada caso, con fuente y estado: data/parches_datos.json.
"""
import datetime
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parches_datos.json")
UMBRAL = 0.05                     # Guille 13/12: más de 5 %
FILA = "Ingresos"
PENDIENTE = "pendiente de la SEC"
SEC_NO_COINCIDE_VIEJO = "SEC (no coincide con Yahoo ni con Stock Analysis)"
RED_VIEJA = "Stock Analysis (la SEC no coincide con ninguno: posible error de lectura de la SEC)"
RED = "Yahoo (la SEC no coincide con ninguno: revisar a mano)"


def aplicar_red(registro):
    """v1.5.127: los casos resueltos con reglas viejas («queda la SEC» del 13/12 o «queda Stock Analysis» de la red del 13/12) pasan a la
    regla del 14/12: si la SEC no coincide con ninguno, queda Yahoo. Devuelve cuántos."""
    n = 0
    for c in registro.values():
        if c.get("estado") in (SEC_NO_COINCIDE_VIEJO, RED_VIEJA) and c.get("yahoo") is not None:
            c.update({"estado": RED, "valor_final": c["yahoo"]})
            n += 1
    return n


RUTA_CORRECCIONES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "correcciones_estados.json")


def correcciones(ruta=None):
    """v1.5.127: correcciones a mano del archivo histórico, con fuente (data/correcciones_estados.json). Mandan sobre el registro."""
    try:
        with open(ruta or RUTA_CORRECCIONES, encoding="utf-8") as f:
            return {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    except (OSError, ValueError):
        return {}


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            reg = json.load(f)
    except (OSError, ValueError):
        reg = {}
    aplicar_red(reg)                                      # v1.5.127
    reg.update(correcciones())                            # v1.5.127: NIO 2021, XRX 2018
    return reg


def escribir(reg, ruta=None):
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(reg.items())), f, ensure_ascii=False, indent=1)


def _clave(t, a, fila=FILA):
    return f"{str(t).upper()}|{a}|{fila}"


def _grupo(fila):
    if fila == FILA:
        return "resultados"
    from data import sec as SEC
    if fila in SEC.GRUPO:
        return SEC.GRUPO[fila]
    from data import yahoo_extra as YX
    for g, (_f, filas) in YX.ESTADOS.items():
        if any(r == fila for r, _c, _t in filas):
            return g
    return "resultados"


def _nombre(fila):
    return "ventas" if fila == FILA else fila


def _difiere(a, b, umbral=UMBRAL):
    if a is None or b is None or b == 0:
        return False
    return abs(a / b - 1) > umbral


def _fila(estados, fila=FILA):
    res = (estados or {}).get(_grupo(fila)) or {}
    anios = res.get("anios") or []
    f = next((x for x in res.get("filas") or [] if x[0] == fila), None)
    return anios, f


def _poner(estados, a, valor, fuente, fila=FILA):
    anios, f = _fila(estados, fila)
    res = estados[_grupo(fila)]
    vals = list(f[1])
    vals[anios.index(a)] = valor
    res["filas"][res["filas"].index(f)] = (fila, vals, f[2] if len(f) > 2 else "m")
    fu = estados.setdefault("fuentes", {}).setdefault(fila, {})
    fu.pop(str(a), None)                                  # v1.5.127: sin claves repetidas (texto y número) al guardar
    fu[a] = fuente


def _m(v, mon):
    return f"{v / 1e6:,.0f} millones de {mon}".replace(",", ".")


def _provisiones(sa_provisiones):
    """Las provisiones con el signo con que hay que sumarlas. En la hoja de los bancos van en positivo (negativas = las liberó); en la de las empresas
    comunes Stock Analysis muestra los costos en negativo: si todas vienen negativas, es un costo y se da vuelta (Nu, 4.204,9)."""
    p = sa_provisiones or {}
    todas = [v for v in list((p.get("anios") or {}).values()) + [p.get("ttm")] if v]
    if todas and all(v < 0 for v in todas):
        return {"ttm": abs(p["ttm"]) if p.get("ttm") else p.get("ttm"), "anios": {a: abs(v) if v else v for a, v in (p.get("anios") or {}).items()}}
    return p


def _sa_comparable(y, s, prov):
    """v1.5.127: Stock Analysis comparable con Yahoo. En los bancos (Stock Analysis trae provisiones por incobrables), Stock Analysis da las
    ventas DESPUÉS de provisiones: se le suman para llevarlas a ANTES de provisiones, el criterio único de los bancos (Guille 15/12, opción A;
    BAC 107.422 + 5.675 = 113.097, NU 6.991,2 + 4.204,9 = 11.196,1, igual que Fiscal AI)."""
    if s is None or prov is None:
        return s
    return s + prov          # 24/12/2026: con su signo; negativas = el banco liberó provisiones (JPMorgan 2021: 130,9 − 9,3 = 121,6, el del informe)


BANCO = "Stock Analysis + provisiones (banco: ventas antes de provisiones, Guille 15/12; la SEC usa otra definición)"


MANUAL = "Yahoo (la SEC no tiene este dato: revisar a mano)"

# Guille 21/12/2026: empresas en las que Stock Analysis usa otra definición de ventas y el control de 5 % contra Stock Analysis no sirve
# (avisaría todos los años). PAC: Yahoo, la SEC y la empresa dan el total con las obras de la concesión (IFRIC 12); Stock Analysis las deja
# afuera. Para estas, las ventas no se comparan con Stock Analysis (el control de cambios contra el archivo histórico sigue).
# ING (25/12/2026, error corregido): Stock Analysis y la SEC llevan la contabilidad del informe para Estados Unidos (NIIF completas: 30.418 millones de euros en 2022
# y 18.121 en 2023) y la ganancia de la app es la que publica el banco (NIIF de la Unión Europea). Los ingresos parecían caer 40 % de un año al otro, cuando
# el banco informó 22.615 en 2024 y 23.035 en 2025: van los de Yahoo (22.554 y 22.903), como la ganancia por acción (Guille 21/12/2026).
# MUFG y HDFC Bank (25/12/2026, error corregido): los ingresos eran de una contabilidad y la ganancia de otra. MUFG va entero con la japonesa, que es la que publica
# (sus ingresos, a mano desde sus informes: Yahoo no los trae); HDFC, entero con la de EE.UU., que es la de Yahoo y su informe para la SEC.
SA_OTRA_DEFINICION = {"PAC", "ING", "MUFG", "HDB"}


def revisar(ticker, estados, reg_archivo, sa_ingresos, sa_moneda, registro, hoy=None, sa_provisiones=None, fila=FILA, nombre_cambio=False,
            comparar_sa=None, minimo=None, sec_tiene=True):
    """Revisa una fila (por defecto las ventas) de cada año fiscal de `estados` (bajada nueva de Yahoo) contra el archivo histórico
    (`reg_archivo` = estados.json[TICKER]) y Stock Analysis (`sa_ingresos` = {"anios": {año: valor}}). Regla de Guille del 14/12 (ver arriba):
    mismo nombre → queda Yahoo hasta la SEC; `nombre_cambio` (Yahoo cambió o dejó de mandar la fila) → Stock Analysis hasta la SEC.
    `comparar_sa`: comparar siempre contra Stock Analysis aunque no cambie (por defecto solo las ventas, Guille 13/12).
    `minimo` = {año: monto}: cambios más chicos que eso no cuentan (filas de cifras chicas). `sec_tiene` = False para filas que la SEC no
    informa (EBITDA, deuda, caja…): el caso queda resuelto en el momento, con el valor que corresponda, y va al mail como «revisar a mano».
    Modifica `estados` y `registro`. Devuelve la lista de alertas nuevas ({ticker, tipo, detalle})."""
    hoy = hoy or datetime.date.today().strftime("%d/%m/%Y")
    comparar_sa = (fila == FILA) if comparar_sa is None else comparar_sa
    nom = _nombre(fila)
    alertas = []
    anios, f = _fila(estados, fila)
    if f is None:
        return alertas
    mon = (estados or {}).get("moneda") or "USD"
    guardados = (reg_archivo or {}).get("anios") or {}
    sa_anios = dict((sa_ingresos or {}).get("anios") or {})
    prov = _provisiones(sa_provisiones).get("anios") or {}
    misma_moneda = (sa_moneda or "USD") == mon
    if fila == FILA and str(ticker).upper() in SA_OTRA_DEFINICION:   # Guille 21/12/2026 (PAC); ING
        sa_anios, misma_moneda = {}, False
    for i, a in enumerate(anios):
        if a in sa_anios and fila == FILA:
            sa_anios[a] = _sa_comparable(f[1][i], sa_anios[a], prov.get(a))
        if not isinstance(a, int):
            continue
        y_nuevo = f[1][i]
        k = _clave(ticker, a, fila)
        caso = registro.get(k)
        s = sa_anios.get(a) if misma_moneda else None
        if caso and str(caso.get("estado") or "").startswith("corrección a mano") and caso.get("valor_final") is not None:
            if y_nuevo != caso["valor_final"]:             # 24/12/2026: una corrección con fuente manda siempre, aunque Yahoo y Stock Analysis coincidan entre sí
                _poner(estados, a, caso["valor_final"], f"{caso['estado']} (control del {caso.get('resuelto', '')})", fila)
            continue
        banco = fila == FILA and prov.get(a) is not None and s is not None
        if banco:                                          # v1.5.127 (Guille 15/12, opción A): criterio único de los bancos
            if caso and not caso.get("banco"):
                registro.pop(k, None)                      # caso viejo con otro criterio (NU quedó en 6.991, después de provisiones)
                caso = None
            if y_nuevo is not None and not _difiere(y_nuevo, s):
                registro.pop(k, None)                      # Yahoo cierra con Stock Analysis + provisiones: queda Yahoo
                continue
            nuevo = caso is None or caso.get("valor_final") != s or caso.get("yahoo") != y_nuevo
            _poner(estados, a, s, BANCO + (f"; Yahoo daba {_m(y_nuevo, mon)}" if y_nuevo is not None else ""), fila)
            registro[k] = {"ticker": str(ticker).upper(), "anio": a, "fila": fila, "moneda": mon, "yahoo": y_nuevo, "sa": s, "banco": True,
                           "estado": BANCO, "valor_final": s, "resuelto": hoy, "fecha": (caso or {}).get("fecha", hoy)}
            if nuevo:
                alertas.append({"ticker": ticker, "tipo": nom, "detalle": (
                    f"{nom} {a} (banco): Yahoo da {_m(y_nuevo, mon) if y_nuevo is not None else 'sin dato'} y no cierra con Stock Analysis + "
                    f"provisiones ({_m(s, mon)}): se usa Stock Analysis + provisiones (ventas antes de provisiones)")})
            continue
        if caso and caso.get("estado") != PENDIENTE and caso.get("sec") and caso.get("valor_final") and y_nuevo is not None \
                and not _difiere(y_nuevo, caso["sec"], MISMA_DEFINICION) and abs(caso["valor_final"] / caso["sec"] - 1) > abs(y_nuevo / caso["sec"] - 1) + 0.001:
            # 24/12/2026: Yahoo trae ahora el número de la SEC y lo resuelto estaba más lejos (Blackstone: 2022, 7.133 → 8.518; 2025, 14.213 → 14.450)
            caso.update({"estado": "Yahoo (confirmado por la SEC)", "yahoo": y_nuevo, "valor_final": y_nuevo, "resuelto": hoy})
            continue
        if caso and caso.get("estado") != PENDIENTE and caso.get("valor_final") is not None:
            if y_nuevo is not None and not _difiere(y_nuevo, caso["valor_final"]):
                continue                                   # Yahoo ya trae el valor resuelto
            if y_nuevo is not None and s is not None and not _difiere(y_nuevo, s):
                registro.pop(k, None)                      # Yahoo y Stock Analysis coinciden ahora: queda Yahoo y se cierra el caso
                continue
            _poner(estados, a, caso["valor_final"], f"{caso['estado']} (control del {caso.get('resuelto', '')})", fila)
            continue
        g = guardados.get(str(a)) or {}
        y_viejo = (g.get(_grupo(fila)) or {}).get(fila)
        if g.get("moneda", mon) != mon or (fila != FILA and g.get("fuente") == "SEC"):
            y_viejo = None                                 # años viejos que vinieron de la SEC: no se comparan (capa 2)
        cambio = (y_nuevo is not None and y_viejo is not None and _difiere(y_nuevo, y_viejo)
                  and abs(y_nuevo - y_viejo) >= ((minimo or {}).get(a) or 0))
        no_cierra_sa = comparar_sa and y_nuevo is not None and s is not None and _difiere(y_nuevo, s)
        sin_yahoo = nombre_cambio and y_nuevo is None and (s is not None or y_viejo is not None)
        if not (cambio or no_cierra_sa or sin_yahoo or (nombre_cambio and y_nuevo is not None and s is not None and _difiere(y_nuevo, s))):
            if caso and y_nuevo is not None and not _difiere(y_nuevo, caso.get("sa") or y_nuevo):
                registro.pop(k, None)                      # Yahoo volvió a coincidir con Stock Analysis: se apaga
            continue
        if y_nuevo is not None and s is not None and not _difiere(s, y_nuevo):
            registro.pop(k, None)                          # Stock Analysis confirma a Yahoo: se apaga el circuito (sin mail)
            continue
        if nombre_cambio and s is not None:                # Yahoo cambió el nombre del dato: Stock Analysis hasta la SEC
            _poner(estados, a, s, "Stock Analysis (Yahoo cambió el nombre del dato; a confirmar con la SEC"
                   + (f"; Yahoo daba {_m(y_nuevo, mon)}" if y_nuevo is not None else "") + ")", fila)
            queda = f"se usa Stock Analysis ({_m(s, mon)}) porque Yahoo cambió el nombre del dato"
        elif y_nuevo is not None:                          # mismo nombre: queda Yahoo hasta la SEC
            _poner(estados, a, y_nuevo, "Yahoo (a confirmar con la SEC"
                   + (f"; guardado {_m(y_viejo, mon)}" if y_viejo is not None else "") + (f"; Stock Analysis {_m(s, mon)}" if s is not None else "")
                   + ")", fila)
            queda = "queda Yahoo"
        else:                                              # ni Yahoo ni Stock Analysis: último dato bueno
            _poner(estados, a, y_viejo, "dato anterior (Yahoo cambió el nombre del dato y Stock Analysis no lo tiene)", fila)
            queda = "queda el último dato bueno"
        nuevo_caso = caso is None or caso.get("yahoo") != y_nuevo or caso.get("sa") != s
        registro[k] = {"ticker": str(ticker).upper(), "anio": a, "fila": fila, "moneda": mon, "guardado": y_viejo, "yahoo": y_nuevo, "sa": s,
                       "nombre_cambio": bool(nombre_cambio), "fecha": (caso or {}).get("fecha", hoy) if not nuevo_caso else hoy, "estado": PENDIENTE}
        if not sec_tiene:                                  # la SEC no informa este dato: queda lo de arriba y se revisa a mano
            vf = _fila(estados, fila)[1][1][i]
            registro[k].update({"estado": MANUAL if not (nombre_cambio and s is not None) else
                                "Stock Analysis (Yahoo cambió el nombre del dato; la SEC no lo tiene: revisar a mano)",
                                "valor_final": vf, "resuelto": hoy})
            queda = queda + " (la SEC no tiene este dato: revisarlo a mano)"
        if nuevo_caso:
            if cambio:
                antes = f"Yahoo pasó de {_m(y_viejo, mon)} a {_m(y_nuevo, mon)} ({(y_nuevo / y_viejo - 1) * 100:+.0f} %)"
            elif y_nuevo is not None and s:
                antes = f"Yahoo da {_m(y_nuevo, mon)} ({(y_nuevo / s - 1) * 100:+.0f} % contra Stock Analysis)"
            else:
                antes = "Yahoo dejó de mandar el dato con ese nombre"
            sa_txt = f" y Stock Analysis da {_m(s, mon)}" if s is not None else " (Stock Analysis no tiene ese año)"
            fin = "hasta confirmarlo con la SEC (correr bajar_sec.bat)" if sec_tiene else ""
            alertas.append({"ticker": ticker, "tipo": nom if sec_tiene else f"{nom} (revisar a mano)", "detalle": (
                f"{nom} {a}: {antes}{sa_txt}: {queda} {fin}".rstrip())})
    return alertas


MISMA_DEFINICION = 0.02             # el renglón de Yahoo (o Stock Analysis) tiene la definición del año si su último año fiscal coincide dentro de 2 %
PARECIDA = 0.06                     # si ninguno coincide, el más parecido hasta 6 % (Nu: 10.627 contra 11.196)


def _elegir_12m(v, candidatas):
    """La candidata [fuente, 12 meses, último año] cuyo año coincide con el que quedó (`v`): la primera dentro de MISMA_DEFINICION; si no hay, la más
    parecida dentro de PARECIDA; si no, None."""
    c = [(abs(q / v - 1), i, x) for i, x in enumerate(candidatas or []) for q in (x[2],) if q and x[1] is not None] if v else []
    iguales = [y for y in c if y[0] <= MISMA_DEFINICION]
    mejor = min(iguales, key=lambda y: y[1]) if iguales else min((y for y in c if y[0] <= PARECIDA), key=lambda y: y[:2], default=None)
    return mejor[2] if mejor else None


def doce_meses(ticker, estados, sa_ingresos, sa_moneda, sa_provisiones=None):
    """24/12/2026 (error corregido; regla de Guille del 15/12: «toda definición se aplica igual en el dato de hoy y en los años»): las ventas de 12 meses con
    la MISMA definición que las del último año fiscal. Se mira qué fuente da el número que quedó en el año (los renglones de Yahoo; Stock Analysis; en los
    bancos, Stock Analysis + provisiones) y de esa misma fuente salen los 12 meses. Antes parecía que se desplomaban o se duplicaban (Santander Brasil
    104,8 → 48,0 mil millones de reales; Nu 11,2 → 21,0). Si ninguna coincide, los 12 meses quedan vacíos antes que con otra definición.
    Devuelve True si cambió la columna."""
    cand_y = (estados or {}).pop("_ventas", None) or {}
    anios, f = _fila(estados)
    ttm = next((a for a in anios if isinstance(a, str) and a.endswith("(TTM)")), None)
    fy = next((a for a in anios if isinstance(a, int)), None)
    if f is None or ttm is None or fy is None:
        return False
    v = f[1][anios.index(fy)]
    actual = f[1][anios.index(ttm)]
    if not v:
        return False
    fu = ((estados.get("fuentes") or {}).get(FILA) or {})
    de_fy = str(fu.get(fy) or fu.get(str(fy)) or "")
    cand = [("Yahoo" + ("" if k == "Total Revenue" else f" ({k})"), x[0], x[1]) for k, x in cand_y.items()]
    if (sa_moneda or "USD") == (estados.get("moneda") or "USD"):
        s, pr = sa_ingresos or {}, _provisiones(sa_provisiones)
        s_fy, p_fy = (s.get("anios") or {}).get(fy), (pr.get("anios") or {}).get(fy)
        de_sa = "Stock Analysis" in de_fy and not de_fy.startswith("Yahoo")
        banco = de_fy.startswith("Stock Analysis + provisiones") or p_fy is not None
        if banco:
            if s.get("ttm") and pr.get("ttm") is not None:
                q = _sa_comparable(None, s_fy, p_fy) if s_fy is not None and p_fy is not None else (v if de_sa else None)
                cand.append((BANCO, _sa_comparable(None, s["ttm"], pr["ttm"]), q))
        elif s.get("ttm"):
            cand.append(("Stock Analysis (la misma definición que el último año fiscal)", s["ttm"], s_fy if s_fy is not None else (v if de_sa else None)))
    cand = [[e, t, q] for e, t, q in cand if t is not None and q]
    if cand:
        estados["ventas_12m"] = {"anio": fy, "candidatas": cand}      # quedan guardadas: si la SEC cambia después la fuente del año, los 12 meses la siguen (`aplicar_resueltos`)
    elegida = _elegir_12m(v, cand)
    if not cand_y and not cand:
        return False                                          # sin nada con que comparar (pruebas, datos viejos): no se toca
    if elegida is None:
        if actual is None:
            return False
        _poner(estados, ttm, None, f"sin dato de 12 meses con la definición del año (Yahoo daba {_m(actual, estados.get('moneda') or 'USD')})")
        return True
    if actual is not None and not _difiere(actual, elegida[1], 0.02):
        return False
    _poner(estados, ttm, elegida[1], elegida[0] + (f"; Yahoo daba {_m(actual, estados.get('moneda') or 'USD')}" if actual is not None else ""))
    return True


def resolver_con_sec(ticker, sec_anios, registro, presenta=True, hoy=None):
    """La llama bajar_sec.py para cada empresa. `sec_anios` = data/sec.a_anios(companyfacts) ({"2025": {"moneda", "resultados": {…}, …}}),
    `presenta` = False si la empresa no presenta informes en la SEC. Resuelve los casos pendientes de ese ticker y devuelve las alertas.
    Regla de Guille del 14/12: la SEC confirma a Stock Analysis, a Yahoo o a lo guardado → queda ese; no coincide con ninguno → Yahoo + mail."""
    hoy = hoy or datetime.date.today().strftime("%d/%m/%Y")
    alertas = []
    for k, c in list(registro.items()):
        if c.get("ticker") != str(ticker).upper() or c.get("estado") != PENDIENTE:
            continue
        a, mon, fila = c["anio"], c.get("moneda"), c.get("fila", FILA)
        nom = _nombre(fila)
        yahoo = c.get("yahoo") if c.get("yahoo") is not None else c.get("guardado")
        if not presenta:
            c.update({"estado": "Yahoo (no presenta en la SEC)", "valor_final": yahoo, "resuelto": hoy})
            alertas.append({"ticker": ticker, "tipo": nom, "detalle": (
                f"{nom} {a}: la empresa no presenta en la SEC; queda Yahoo ({_m(yahoo, mon) if yahoo is not None else 'sin dato'}): decidís vos")})
            continue
        r = (sec_anios or {}).get(str(a)) or {}
        v = (r.get(_grupo(fila)) or {}).get(fila)
        if v is None or r.get("moneda") != mon:
            continue                                       # la SEC todavía no tiene ese año (o en otra moneda): sigue pendiente
        cand = [("Stock Analysis (confirmado por la SEC)", c.get("sa")), ("Yahoo (confirmado por la SEC)", c.get("yahoo")),
                ("dato guardado (confirmado por la SEC)", c.get("guardado"))]
        # v1.5.127 (21/12/2026, error evidente informado a Guille): en las ventas el signo cuenta (AEG 2022: Yahoo −21.643 quedaba
        # «confirmado» por la SEC +21.331); en las otras filas sigue la comparación sin signo.
        _cmp = (lambda q: q) if fila == FILA else abs
        ok = next(((e, x) for e, x in cand if x is not None and not _difiere(_cmp(v), _cmp(x))), None)
        if ok:
            c.update({"estado": ok[0], "valor_final": ok[1], "sec": v, "resuelto": hoy})
        else:                                              # regla del 14/12: queda Yahoo y mail para revisar a mano
            c.update({"estado": RED, "valor_final": yahoo, "sec": v, "resuelto": hoy})
            alertas.append({"ticker": ticker, "tipo": nom, "detalle": (
                f"{nom} {a}: la SEC da {_m(v, mon)}, Yahoo {_m(c['yahoo'], mon) if c.get('yahoo') is not None else 'sin dato'} y Stock Analysis "
                f"{_m(c['sa'], mon) if c.get('sa') is not None else 'sin dato'}; la SEC no coincide con ninguno: queda Yahoo, revisarlo a mano")})
            continue
        alertas.append({"ticker": ticker, "tipo": f"{nom} resueltas" if fila == FILA else f"{nom} resuelto",
                        "detalle": f"{nom} {a}: {c['estado']}: {_m(c['valor_final'], mon)}"})
    return alertas


def aplicar_resueltos(paquetes, registro):
    """Pone en los paquetes los valores ya resueltos (lo usa bajar_sec.py para no esperar a la próxima bajada de Yahoo). Devuelve cuántos."""
    n = 0
    for c in registro.values():
        if c.get("estado") == PENDIENTE or c.get("valor_final") is None:
            continue
        fila = c.get("fila", FILA)
        est = (paquetes.get(c["ticker"]) or {}).get("estados")
        if c.get("fin_12m") and str((est or {}).get("fin_12m"))[:10] != c["fin_12m"]:
            continue                                       # corrección a mano de unos 12 meses que ya no son los de la columna
        anios, f = _fila(est, fila)
        if f is None or c["anio"] not in anios:
            continue
        fu = (est.get("fuentes") or {}).get(fila) or {}
        fuente = str(fu.get(c["anio"]) or fu.get(str(c["anio"])) or "")
        if f[1][anios.index(c["anio"])] != c["valor_final"] or "hasta la SEC" in fuente or "a confirmar con la SEC" in fuente:
            _poner(est, c["anio"], c["valor_final"], f"{c['estado']} (control del {c.get('resuelto', '')})", fila)
            n += 1
            _seguir_12m(est, c["anio"], fila)
    return n


def _seguir_12m(est, anio, fila=FILA):
    """24/12/2026 (error corregido): la SEC confirmó las ventas del último año con otra fuente → los 12 meses pasan a la misma. Altria quedaba con los años
    CON el impuesto al tabaco (23.279) y los 12 meses SIN (20.634): parecía que vendía 11 % menos."""
    g = est.get("ventas_12m") or {}
    anios, f = _fila(est, fila)
    ttm = next((a for a in anios or [] if isinstance(a, str) and a.endswith("(TTM)")), None)
    if fila != FILA or f is None or ttm is None or g.get("anio") != anio:
        return False
    elegida, actual = _elegir_12m(f[1][anios.index(anio)], g.get("candidatas")), f[1][anios.index(ttm)]
    if elegida is None or (actual is not None and not _difiere(actual, elegida[1], 0.02)):
        return False
    _poner(est, ttm, elegida[1], elegida[0] + " (la que confirmó la SEC para el año)", fila)
    return True


def aplicar_al_archivo(archivo, registro):
    """Pone los valores resueltos en el archivo histórico (estados.json ya leído). Devuelve cuántos."""
    n = 0
    for c in registro.values():
        if c.get("estado") == PENDIENTE or c.get("valor_final") is None:
            continue
        fila = c.get("fila", FILA)
        reg = archivo.get(c["ticker"]) or {}
        a = ((reg.get("anios") or {}).get(str(c["anio"])) or {})
        res = a.get(_grupo(fila))
        if res is not None and a.get("moneda") == c.get("moneda") and res.get(fila) != c["valor_final"]:
            res[fila] = c["valor_final"]
            n += 1
    return n
