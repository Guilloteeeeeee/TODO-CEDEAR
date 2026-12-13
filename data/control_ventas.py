"""
v1.5.125 — Control de las ventas (Ingresos) de cada año fiscal (Guille, 13/12/2026).

Regla de Guille:
  1. Si Yahoo cambia más de 5 % las ventas de un año ya guardado en el archivo histórico, se mira Stock Analysis.
  2. Si Stock Analysis da lo mismo que el Yahoo nuevo (dentro de 5 %), el dato de Yahoo queda confirmado y el circuito se apaga (sin mail).
  3. Si Stock Analysis da distinto, se usa Stock Analysis como parche, se avisa por mail y se busca el dato en la SEC (bajar_sec.bat):
       - la SEC coincide con Stock Analysis → el parche queda confirmado;
       - la SEC coincide con el Yahoo nuevo → vuelve Yahoo;
       - la SEC no coincide con ninguno → queda la SEC;
       - la empresa no presenta en la SEC → se usa Yahoo.
  Lo que no se puede resolver (Stock Analysis sin el año o en otra moneda) queda con el último dato bueno guardado, con alerta.

Registro de cada caso, con fuente y estado: data/parches_datos.json.
"""
import datetime
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parches_datos.json")
UMBRAL = 0.05                     # Guille 13/12: más de 5 %
FILA = "Ingresos"
PENDIENTE = "pendiente de la SEC"


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def escribir(reg, ruta=None):
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(reg.items())), f, ensure_ascii=False, indent=1)


def _clave(t, a):
    return f"{str(t).upper()}|{a}|{FILA}"


def _difiere(a, b, umbral=UMBRAL):
    if a is None or b is None or b == 0:
        return False
    return abs(a / b - 1) > umbral


def _fila(estados):
    res = (estados or {}).get("resultados") or {}
    anios = res.get("anios") or []
    f = next((x for x in res.get("filas") or [] if x[0] == FILA), None)
    return anios, f


def _poner(estados, a, valor, fuente):
    anios, f = _fila(estados)
    res = estados["resultados"]
    vals = list(f[1])
    vals[anios.index(a)] = valor
    res["filas"][res["filas"].index(f)] = (FILA, vals, f[2] if len(f) > 2 else "m")
    estados.setdefault("fuentes", {}).setdefault(FILA, {})[a] = fuente


def _m(v, mon):
    return f"{v / 1e6:,.0f} millones de {mon}".replace(",", ".")


def revisar(ticker, estados, reg_archivo, sa_ingresos, sa_moneda, registro, hoy=None):
    """Revisa las ventas de cada año fiscal de `estados` (bajada nueva de Yahoo) contra el archivo histórico (`reg_archivo` = estados.json[TICKER]).
    Modifica `estados` y `registro`. Devuelve la lista de alertas nuevas ({ticker, tipo, detalle})."""
    hoy = hoy or datetime.date.today().strftime("%d/%m/%Y")
    alertas = []
    anios, f = _fila(estados)
    if f is None:
        return alertas
    mon = (estados or {}).get("moneda") or "USD"
    guardados = (reg_archivo or {}).get("anios") or {}
    sa_anios = (sa_ingresos or {}).get("anios") or {}
    for i, a in enumerate(anios):
        if not isinstance(a, int):
            continue
        y_nuevo = f[1][i]
        k = _clave(ticker, a)
        caso = registro.get(k)
        if caso and caso.get("estado") != PENDIENTE and caso.get("valor_final") is not None:
            if y_nuevo is not None and not _difiere(y_nuevo, caso["valor_final"]):
                continue                                   # Yahoo ya trae el valor resuelto
            _poner(estados, a, caso["valor_final"], f"{caso['estado']} (control de ventas del {caso.get('resuelto', '')})")
            continue
        g = guardados.get(str(a)) or {}
        y_viejo = (g.get("resultados") or {}).get(FILA)
        if y_nuevo is None or y_viejo is None or g.get("moneda", mon) != mon or not _difiere(y_nuevo, y_viejo):
            if caso and y_nuevo is not None and not _difiere(y_nuevo, caso.get("sa") or y_nuevo):
                registro.pop(k, None)                      # Yahoo volvió a coincidir con Stock Analysis: se apaga
            continue
        s = sa_anios.get(a)
        if s is None or (sa_moneda or "USD") != mon:
            motivo = "Stock Analysis no tiene ese año" if s is None else f"Stock Analysis está en {sa_moneda} y Yahoo en {mon}"
            _poner(estados, a, y_viejo, f"dato anterior (Yahoo cambió las ventas y {motivo.lower()})")
            alertas.append({"ticker": ticker, "tipo": "ventas", "detalle": (
                f"ventas {a}: Yahoo pasó de {_m(y_viejo, mon)} a {_m(y_nuevo, mon)} ({(y_nuevo / y_viejo - 1) * 100:+.0f} %) y {motivo}; "
                "queda el último dato bueno")})
            continue
        if not _difiere(s, y_nuevo):
            registro.pop(k, None)                          # Stock Analysis confirma a Yahoo: se apaga el circuito
            continue
        _poner(estados, a, s, f"Stock Analysis (parche hasta la SEC; Yahoo daba {_m(y_nuevo, mon)})")
        nuevo_caso = caso is None or caso.get("yahoo") != y_nuevo or caso.get("sa") != s
        registro[k] = {"ticker": str(ticker).upper(), "anio": a, "fila": FILA, "moneda": mon, "guardado": y_viejo, "yahoo": y_nuevo, "sa": s,
                       "fecha": (caso or {}).get("fecha", hoy) if not nuevo_caso else hoy, "estado": PENDIENTE}
        if nuevo_caso:
            alertas.append({"ticker": ticker, "tipo": "ventas", "detalle": (
                f"ventas {a}: Yahoo pasó de {_m(y_viejo, mon)} a {_m(y_nuevo, mon)} ({(y_nuevo / y_viejo - 1) * 100:+.0f} %) y Stock Analysis "
                f"da {_m(s, mon)}: se usa Stock Analysis hasta confirmarlo con la SEC (correr bajar_sec.bat)")})
    return alertas


def resolver_con_sec(ticker, sec_anios, registro, presenta=True, hoy=None):
    """La llama bajar_sec.py para cada empresa. `sec_anios` = data/sec.a_anios(companyfacts) ({"2025": {"moneda", "resultados": {…}}}),
    `presenta` = False si la empresa no presenta informes en la SEC. Resuelve los casos pendientes de ese ticker y devuelve las alertas."""
    hoy = hoy or datetime.date.today().strftime("%d/%m/%Y")
    alertas = []
    for k, c in list(registro.items()):
        if c.get("ticker") != str(ticker).upper() or c.get("estado") != PENDIENTE:
            continue
        a, mon = c["anio"], c.get("moneda")
        if not presenta:
            c.update({"estado": "Yahoo (no presenta en la SEC)", "valor_final": c["yahoo"], "resuelto": hoy})
        else:
            r = (sec_anios or {}).get(str(a)) or {}
            v = (r.get("resultados") or {}).get(FILA)
            if v is None or r.get("moneda") != mon:
                continue                                   # la SEC todavía no tiene ese año (o en otra moneda): sigue pendiente
            if not _difiere(v, c["sa"]):
                c.update({"estado": "Stock Analysis (confirmado por la SEC)", "valor_final": c["sa"], "sec": v, "resuelto": hoy})
            elif not _difiere(v, c["yahoo"]):
                c.update({"estado": "Yahoo (confirmado por la SEC)", "valor_final": c["yahoo"], "sec": v, "resuelto": hoy})
            else:
                c.update({"estado": "SEC (no coincide con Yahoo ni con Stock Analysis)", "valor_final": v, "sec": v, "resuelto": hoy})
        alertas.append({"ticker": ticker, "tipo": "ventas resueltas", "detalle": f"ventas {a}: {c['estado']}: {_m(c['valor_final'], mon)}"})
    return alertas


def aplicar_resueltos(paquetes, registro):
    """Pone en los paquetes los valores ya resueltos (lo usa bajar_sec.py para no esperar a la próxima bajada de Yahoo). Devuelve cuántos."""
    n = 0
    for c in registro.values():
        if c.get("estado") == PENDIENTE or c.get("valor_final") is None:
            continue
        est = (paquetes.get(c["ticker"]) or {}).get("estados")
        anios, f = _fila(est)
        if f is None or c["anio"] not in anios:
            continue
        if f[1][anios.index(c["anio"])] != c["valor_final"]:
            _poner(est, c["anio"], c["valor_final"], f"{c['estado']} (control de ventas del {c.get('resuelto', '')})")
            n += 1
    return n


def aplicar_al_archivo(archivo, registro):
    """Pone los valores resueltos en el archivo histórico (estados.json ya leído). Devuelve cuántos."""
    n = 0
    for c in registro.values():
        if c.get("estado") == PENDIENTE or c.get("valor_final") is None:
            continue
        reg = archivo.get(c["ticker"]) or {}
        a = ((reg.get("anios") or {}).get(str(c["anio"])) or {})
        res = a.get("resultados")
        if res is not None and a.get("moneda") == c.get("moneda") and res.get(FILA) != c["valor_final"]:
            res[FILA] = c["valor_final"]
            n += 1
    return n
