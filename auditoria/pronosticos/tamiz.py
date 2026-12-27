"""PROPUESTA, sin aplicar: cuánto esperan los analistas que cambie la ganancia de cada empresa en los próximos 12 meses, comparada con la nuestra en la misma
vara y pasada por un tamiz. No toca la app ni escribe datos: solo muestra. Uso: python auditoria/pronosticos/tamiz.py [TICKER…]

Segunda versión (27/12/2026), después de las preguntas de Guille («¿por qué 5?», «¿cómo estimamos la nuestra?», «¿por qué la mitad?», «¿por qué 90 días?») y de
medirlo con pronósticos reales de años viejos (real_2_medir.py; los números, en LEEME.md). La primera versión tenía tres errores: comparaba el pronóstico ajustado
de ellos con la ganancia contable nuestra, descartaba a las que acaban de cerrar su ejercicio (Apple, Visa, Costco) y usaba reglas sin medir.

La ganancia nuestra NO se estima: es la que la empresa ya publicó, de los últimos 12 meses y sin lo de una sola vez.
  1. tres analistas o más;
  2. dos cuentas, cada una en su vara: su pronóstico contable contra nuestra ganancia, y su pronóstico ajustado contra la ganancia ajustada que ellos dan
     por ya ganada. Si se contradicen por más de 10 puntos no se usa; por menos, queda igual;
  3. los próximos 12 meses se creen enteros; de lo que esperan que suba en el año siguiente, la mitad (SEGUNDO_ANIO; todavía no se usa: es para el valor
     intrínseco);
  4. si en 90 días bajaron su pronóstico más de 10 %, no se cuenta la suba."""
import collections
import datetime as dt
import json
import math
import os
import re
import statistics as st
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)

from data import adr, limpieza as LI, paquetes_yahoo as PY  # noqa: E402

MIN_ANALISTAS, CERCA, SEGUNDO_ANIO, BAJARON, AVISO = 3, 0.10, 0.5, -0.10, -0.05
_leer = lambda r: json.load(open(os.path.join("data", r), encoding="utf-8"))  # noqa: E731
E, C = _leer("estimaciones_analistas.json")["datos"], {r["ticker"]: r for r in _leer("cache_datos.json")["data"]}
P, L, CIFRAS = PY.cargar()[0], _leer("limpieza_sa.json")["datos"], _leer("cifras_empresa.json")["empresas"]


def _fila(t, rotulo):
    r = ((P.get(t) or {}).get("estados") or {}).get("resultados") or {}
    d = next((x[1] for x in r.get("filas") or [] if x[0] == rotulo), None) or []
    return {("hoy" if "TTM" in str(k) else str(k)): v for k, v in zip(r.get("anios") or [], d) if v is not None}


def nuestra(t):
    """({período: ganancia por acción sin lo de una sola vez}, último ejercicio cerrado), en la moneda y la unidad de la ficha. «hoy» = los últimos 12 meses, que
    son el último ejercicio cuando la empresa lo acaba de cerrar y todavía no hay otra columna."""
    e = _fila(t, "Ganancia por acción (diluida)")
    o, x = dict(e), L.get(t)
    if t in CIFRAS:                                                                  # E.ON, Bayer, Equatorial y BASF: las cifras ajustadas que publica la empresa
        c = CIFRAS[t]
        o = {"hoy": c["hoy"]["neto"] / c["acciones"], **{k: v["neto"] / (v.get("acciones") or c["acciones"]) for k, v in c["anios"].items() if v.get("neto")}}
    elif x and x.get("inc") and t not in LI.NO_LIMPIAR:
        try:
            g = LI.ganancias(x)
        except (KeyError, TypeError):
            g = {}
        for k, v in e.items():
            i, li = g.get(k) or (None, None)
            if i and li is not None and v and (v > 0) == (i > 0):
                o[k] = v * li / i                                                    # la parte limpia, con la misma cantidad de acciones
    anios = sorted((k for k in o if k != "hoy"), reverse=True)
    if "hoy" not in o and anios:
        o["hoy"] = o[anios[0]]
    return o, (anios[0] if anios else None)


def _unidad(t, suya, mia):
    """Por cuánto se multiplica el pronóstico para llevarlo a la moneda y la unidad de la ficha: la que mejor cierra con el último ejercicio cerrado."""
    m, k = re.search(r"fx spot ([\d.]+)", str(C[t].get("moneda_nota") or "")), adr.relacion(t) or 1
    if not m and k == 1 and (C[t].get("moneda_estados") or "USD") == "USD":
        return 1.0
    fx = float(m[1]) if m else 1.0
    if not suya or not mia or suya <= 0 or mia <= 0:
        return None
    return min({1.0, k, 1 / fx, k / fx}, key=lambda z: abs(math.log(mia / (suya * z))))


def doce_meses(x, cierre, hoy):
    """El pronóstico de los próximos 12 meses: lo que queda del ejercicio en curso y el resto, del que viene."""
    if not x or x.get("actual") is None or x.get("proximo") is None or not cierre:
        return None
    w = min(max((dt.date.fromisoformat(cierre) - hoy).days / 365, 0), 1)
    return w * x["actual"] + (1 - w) * x["proximo"]


def cuentas(t):
    """{"contable", "ajustada": cuánto cambiaría la ganancia (None si no se puede), "nuestra", "esperada", "analistas"}"""
    e, (o, ultimo), r = E.get(t) or {}, nuestra(t), {"contable": None, "ajustada": None}
    c, a, cierre = e.get("contable") or {}, e.get("ajustado") or {}, e.get("cierre")
    hoy = dt.date.fromisoformat(e.get("fecha") or dt.date.today().isoformat())
    r["analistas"], r["nuestra"] = max(c.get("analistas") or 0, a.get("analistas") or 0), o.get("hoy")
    x = doce_meses(c, cierre, hoy)
    if x is not None and (c.get("analistas") or 0) >= MIN_ANALISTAS and (o.get("hoy") or 0) > 0:
        k = _unidad(t, c.get("anterior"), _fila(t, "Ganancia por acción (diluida)").get(ultimo)) or _unidad(t, x, o["hoy"])
        if k:
            r["esperada"], r["contable"] = x * k, x * k / o["hoy"] - 1
    x = doce_meses(a, cierre, hoy)
    if x is not None and (a.get("analistas") or 0) >= MIN_ANALISTAS and a.get("anterior") is not None:
        fin = ((P.get(t) or {}).get("estados") or {}).get("fin_12m")                 # qué parte del ejercicio en curso ya está en los 12 meses publicados
        f = min(max(1 - (dt.date.fromisoformat(cierre) - dt.date.fromisoformat(str(fin)[:10])).days / 365, 0), 1) if fin else 0
        base = (1 - f) * a["anterior"] + f * a["actual"]
        r["ajustada"] = x / base - 1 if base > 0 else None
    return r


def tamizar(t):
    """(cambio esperado en los próximos 12 meses o None, por qué, las cuentas)."""
    e, r = E.get(t) or {}, cuentas(t)
    if not (e.get("contable") or e.get("ajustado")):
        return None, "sin pronóstico", r
    if r["analistas"] < MIN_ANALISTAS:
        return None, f"menos de {MIN_ANALISTAS} analistas", r
    if (r["nuestra"] or 0) <= 0:
        return None, "pierde dinero", r
    v = [x for x in (r["contable"], r["ajustada"]) if x is not None]
    if not v:
        return None, "sin base", r
    if min(v) < 0 <= max(v):
        return (0.0, "queda igual", r) if max(v) - min(v) <= CERCA else (None, "las dos cuentas se contradicen", r)
    if max(v) < 0:
        return max(v), "baja" if len(v) == 2 else "baja, con una sola cuenta", r
    h = (e.get("hace_90") or {}).get("proximo")
    if h and h > 0 and e["proximo"] / h - 1 < BAJARON:
        return 0.0, "sube, pero lo vienen bajando", r
    return min(v), "sube" if len(v) == 2 else "sube, con una sola cuenta", r


def aviso(t):
    """¿Los analistas esperan que gane menos? Solo si las dos cuentas lo dicen y por más de 5 % (con menos no anticipa nada: ver LEEME.md)."""
    g, por, r = tamizar(t)
    return por == "baja" and g < AVISO


def main(tickers):
    pc = lambda x: None if x is None else f"{100 * x:+.0f}%"  # noqa: E731
    if tickers:
        for t in tickers:
            g, por, r = tamizar(t)
            print(t, pc(g), f"({por})", {k: pc(v) if k in ("contable", "ajustada") else v for k, v in r.items()}, "| pronóstico", {k: E.get(t, {}).get(k) for k in ("contable", "ajustado", "cierre", "hace_90")})
        return
    r = {t: tamizar(t) for t in C}
    print("Las", len(r), "empresas:", dict(collections.Counter(p for _, p, _ in r.values()).most_common()))
    v = [g for g, _, _ in r.values() if g is not None]
    print(f"Pasan el tamiz {len(v)}; cambio típico esperado en 12 meses {100 * st.median(v):+.1f}%")
    print("Esperan que gane menos (más de 5 %, las dos cuentas):")
    for t in sorted((t for t in C if aviso(t)), key=lambda t: r[t][0]):
        c = C[t]
        print(f"  {t:6} {pc(r[t][0]):>5}  {c['categoria']:30} P/E {c.get('per_actual') or 0:.1f} contra {c.get('per_mediana') or 0:.1f}")


if __name__ == "__main__":
    main([t.upper() for t in sys.argv[1:]])
