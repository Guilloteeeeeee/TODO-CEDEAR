"""
Lo que los analistas esperan para los próximos 12 meses, de cada empresa (la cuenta, en data/adelantado.py; las pruebas, en auditoria/pronosticos/LEEME.md):
- data/adelantos.json: cuánto cambiaría cada renglón. Desde la v1.5.143 lo usan el puntaje y el Fair Value (data/precio_justo.py, config/ajustes.VALORACION_CON_ANALISTAS).
  Se rehace solo cada vez que se puntúa el caché (`renovar`: generar_cache.py, actualizar_ticker.py, rescorar_cache.py), porque los 12 meses se cuentan desde el último
  balance: con un balance nuevo y el pronóstico de antes se contaría dos veces lo mismo.
- data/adelantados.json: la «segunda opinión» (config/ajustes.SEGUNDA_OPINION, apagada). Solo se escribe al correr este programa.

Uso: python calcular_adelantados.py [TICKER…], después de bajar_estimaciones.py; y después python rescorar_cache.py
"""
import collections
import datetime as dt
import json
import os
import statistics as st
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from config.sectors import metricas_de  # noqa: E402
from data import adelantado as AD, adr, limpieza as LI, paquetes_yahoo as PY  # noqa: E402

_leer = lambda *r: json.load(open(os.path.join(AQUI, "data", *r), encoding="utf-8"))  # noqa: E731


def lo_que_crece_su_industria():
    """{ticker: P/E adelantado ÷ P/E de su industria} (Finviz, la tabla que Guille copia cada noviembre): para las que se comparan con la industria."""
    from data import referencias_externas as RE
    ind = (RE.tablas().get("finviz") or {}).get("industrias") or {}
    r = {}
    for t, (_, i) in RE._clasificacion().items():
        x = ind.get(i) or {}
        if x.get("fpe") and x.get("per"):
            r[t] = min(max(x["fpe"] / x["per"], 0.5), 1.2)
    return r


def usd_de(moneda, monedas):
    """Dólares por unidad de una moneda, al último precio guardado (data/historico/monedas.json)."""
    if not moneda or moneda == "USD":
        return 1.0
    sub = {"GBp": ("GBP", 100), "GBX": ("GBP", 100), "ZAc": ("ZAR", 100), "ILA": ("ILS", 100)}.get(moneda)
    m, div = sub or (moneda, 1)
    s = ((monedas.get("monedas") or {}).get(m) or {}).get("usd_por_unidad") or {}
    return s[max(s)] / div if s else None


sin_adelanto = {}   # {ticker: la causa}, las que quedan contra su historia
adelantos = {}      # {ticker: cuánto cambiaría cada renglón en 12 meses} → data/adelantos.json, lo que usa el puntaje (data/precio_justo.py)


def todas(tickers=None, filas=None):
    cache, est = filas if filas is not None else _leer("cache_datos.json")["data"], _leer("estimaciones_analistas.json")["datos"]
    paq, sa, cifras = PY.cargar()[0], _leer("limpieza_sa.json")["datos"], _leer("cifras_empresa.json")["empresas"]
    industria = lo_que_crece_su_industria()
    try:
        monedas = _leer("historico", "monedas.json")
    except (OSError, ValueError):
        monedas = {}
    out, sin = {}, {}
    adelantos.clear()
    sin_adelanto.clear()
    for r in cache:
        t = r["ticker"]
        if tickers and t not in tickers:
            continue
        if r.get("valor_especial") is True:
            sin[t] = "valor estimado: ya va con lo que va a ganar"
            continue
        x = sa.get(t) or {}
        e = (paq.get(t) or {}).get("estados") or {}
        emp = AD.Empresa(r, e, AD.ganancia_limpia(e, x, cifras.get(t), t not in LI.NO_LIMPIAR), est.get(t), x.get("pea"), adr.relacion(t),
                         lambda m: usd_de(m, monedas), industria.get(t, 0.85), AD.ffo_esperado(t), x)
        sin_adelanto[t] = ("pierde" if r.get("pierde_dinero") else "pocos" if emp.n < AD.MIN_ANALISTAS else "partida" if r.get("escision_proforma") is True or t in AD.OTRA_EMPRESA
                           else "baja")
        if emp.n < AD.MIN_ANALISTAS:
            sin[t] = f"menos de {AD.MIN_ANALISTAS} analistas"
            continue
        if (crece := {k: round(q[0], 6) for k, q in emp.crecimientos(cruda=True).items()}):
            del sin_adelanto[t]
            v, ventas = lambda x: None if x is None else round(x, 4), r.get("por_ventas") is True      # noqa: E731
            adelantos[t] = {"crece": crece, "parte": 0.0 if emp.lo_bajaron() and not ventas else 1.0, "n": emp.n, "que": "ventas" if ventas else "ffo" if emp.ffo is not None else "ganancia",
                            "g": v(emp.ventas() if ventas else emp.ffo if emp.ffo is not None else emp.ganancia(cruda=True))}
        m = emp.multiplos(metricas_de(r, r.get("grupo_valuacion") or r.get("sector")))
        if not m:
            sin[t] = "sin cuenta"
            continue
        red = lambda v, n=6: None if v is None else round(v, n)  # noqa: E731
        out[t] = {"precio": r.get("precio_actual"), "analistas": emp.n, "ganancia": red(emp.ganancia(), 4), "ventas": red(emp.ventas(), 4),
                  "mediciones": {k: round(v, 4) for k, v in emp.tres_mediciones().items()},
                  "multiplos": {k: {q: red(v) for q, v in y.items()} for k, y in m.items()}}
    return out, sin, {r["ticker"]: r for r in cache}


def guardar():
    """data/adelantos.json con lo último que calculó `todas`. La fecha es la de los pronósticos, no la de hoy: a los 130 días vencen (precio_justo.VIGENCIA)."""
    from data import precio_justo as PJ
    with open(PJ.RUTA, "w", encoding="utf-8") as f:
        json.dump({"_leeme": "Cuánto cambiaría cada renglón en los próximos 12 meses según los analistas (1,10 = 10 % más). parte 0 = vienen bajando su pronóstico: la suba no cuenta. "
                             "Lo escribe calcular_adelantados.py; lo usa scoring/engine.py si VALORACION_CON_ANALISTAS.", "fecha": _leer("estimaciones_analistas.json")["fecha"],
                   "datos": adelantos, "sin": sin_adelanto}, f, ensure_ascii=False, separators=(",", ":"))


def renovar(filas):
    """Con las filas del caché ya puntuadas: rehace data/adelantos.json. Devuelve True si hay que volver a puntuar (False con la llave apagada)."""
    from config import ajustes
    if not getattr(ajustes, "VALORACION_CON_ANALISTAS", False):
        return False
    todas(filas=filas)
    guardar()
    return True


def main(tickers=None):
    d, sin, cache = todas(tickers)
    if not tickers:
        guardar()
        with open(AD.RUTA, "w", encoding="utf-8") as f:
            json.dump({"_leeme": "Segunda opinión: los múltiplos con lo que esperan los analistas. Lo escribe calcular_adelantados.py.", "fecha": dt.date.today().isoformat(),
                       "datos": d}, f, ensure_ascii=False, separators=(",", ":"))
    todo = {"fecha": dt.date.today().isoformat(), "datos": d}
    op = {t: AD.de(cache[t], todo) for t in d}
    op = {t: o for t, o in op.items() if o}
    print(f"Con segunda opinión {len(op)} de {len(cache)}; sin: {dict(collections.Counter(sin.values()))}")
    print("  sin cuenta:", [t for t, p in sin.items() if p == "sin cuenta"], "| pocos analistas:", [t for t, p in sin.items() if p.startswith("menos")])
    if op:
        print(f"  parte del puntaje que se adelanta: mediana {st.median(o['parte'] for o in op.values()):.0%}; toda, {sum(o['parte'] > .99 for o in op.values())}; menos de 40 %, {sum(o['parte'] < .4 for o in op.values())}")
    c = {t: AD.contradice(cache[t], o) for t, o in op.items()}
    for lado in ("barata", "cara", "razonable"):
        x = sorted((t for t in op if c[t] and AD.lado(cache[t]["score_total"]) == lado), key=lambda t: -abs(cache[t]["score_total"] - op[t]["score"]))
        print(f"{lado.upper()} para el puntaje y otra cosa para la segunda opinión: {len(x)}")
        for t in x:
            q = d[t]
            print(f"   {t:6} {cache[t]['score_total']:.0f} -> {op[t]['score']:.0f}  ganancia {100 * (q['ganancia'] or 0):+.0f}% {({k: round(100 * v) for k, v in q['mediciones'].items()})} ventas {100 * (q['ventas'] or 0):+.0f}% | "
                  + " · ".join(f"{k} {y['hoy'] and round(y['hoy'], 1)}→{y['ade'] and round(y['ade'], 1)}/{y.get('mediana') and round(y['mediana'], 1)}" for k, y in q["multiplos"].items()))


if __name__ == "__main__":
    main([t.upper() for t in sys.argv[1:]] or None)
