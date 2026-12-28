"""
v1.5.62 (Guille, 10/11/2026: una vez por trimestre, «cuando terminen los earnings», con recordatorio por mail): baja de Yahoo (gratis) la
ganancia por acción que esperan los analistas para el año en curso y el próximo. Desde el 26/12/2026 (Guille: «tenés que bajar los
pronósticos de las 348, sí»), de TODAS las empresas de la app, y no solo de las que pagan dividendo: los que no se guardan hoy después no se
consiguen gratis, y son los que van a permitir medir cuánto exageran los analistas y probar el valor intrínseco.

La usa el Score de Seguridad del Dividendo (scoring/dividendo.py), solo en las que pagan:
- tendencia (pilar 5): estimación del año próximo contra la del año en curso;
- excepción del payout (pilar 1): si los analistas esperan 1,5 veces o más la ganancia contable (o la contable fue pérdida), el payout se mide
  contra la estimada (con al menos 5 analistas y el dividendo cubierto por el flujo de caja libre).
Una estimación con más de 130 días no se usa: por eso hay que correrlo cada trimestre (el mail del día 1 de marzo, junio, septiembre y
diciembre lo recuerda).

Guarda data/estimaciones_analistas.json (la última de cada empresa) y suma cada bajada al archivo histórico (data/historico/estimaciones.json,
solo se agrega). Si Yahoo no responde para una empresa, queda la estimación anterior (y el score deja de usarla cuando pase de 130 días).

Uso (desde la carpeta del proyecto):
    python bajar_estimaciones.py           (todas las empresas de la app, unos 10 a 15 minutos)
    python bajar_estimaciones.py KO PEP    (solo esas)
"""
import datetime as dt
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from data import historico as H  # noqa: E402


CAMPOS = ("actual", "proximo", "analistas", "anterior", "bajo", "alto", "hace_90", "ventas", "moneda", "contable", "ajustado", "cierre", "origen")     # lo que se archiva


def _empresas(solo_pagan=False):
    cache = json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]
    return [r["ticker"] for r in cache if not solo_pagan or (r.get("annual_dividend") or 0) > 0]


def archivar(nuevas, archivo):
    """Suma las estimaciones al histórico {ticker: {fecha: {actual, proximo, analistas y, desde el 26/12/2026, lo demás de CAMPOS}}}. Solo agrega;
    devuelve cuántas sumó."""
    n = 0
    for t, r in (nuevas or {}).items():
        f = r.get("fecha")
        if not f:
            continue
        reg = archivo.setdefault(t, {})
        if f not in reg:
            reg[f] = {k: r.get(k) for k in CAMPOS if k in CAMPOS[:3] or r.get(k) is not None}
            n += 1
    return n


def guardar_base(tickers):
    """v1.5.118 (Guille 07/12/2026: «se reconoce y se guarda»): Yahoo no informa bien en qué moneda y por qué acción viene la estimación
    (Unilever viene rotulada en dólares y está en euros). Se reconoce comparando con la última ganancia por acción (scoring/dividendo_v4,
    reconocer_estimacion) y se guarda en el campo «base» de data/estimaciones_analistas.json. Sin lectura clara queda sin base y el score
    avisa. -> (cuántas se guardaron, [las que no])."""
    if not tickers:
        return 0, []
    import calibrar_dividendo as C
    from data import paquetes_yahoo as PY
    ruta = os.path.join(AQUI, "data", "estimaciones_analistas.json")
    todo = json.load(open(ruta, encoding="utf-8"))
    cache = {r["ticker"]: r for r in json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]}
    res = C.calcular_todo([t for t in tickers if t in cache], cache, PY.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {}),
                          H.leer("dividendos.json", {}), H.leer("precios_mensuales.json", {}), todo.get("datos", {}))
    ok, sin = 0, []
    for t in tickers:
        v = next((x for x in ((res.get(t) or {}).get("v4") or {}).get("variables", []) if x["clave"] == "payout_futuro"), None)
        b = (v or {}).get("base_estimacion")
        if b and t in todo.get("datos", {}):
            todo["datos"][t]["base"] = b
            ok += 1
        elif t in todo.get("datos", {}):
            todo["datos"][t].pop("base", None)
            sin.append(t)
    json.dump(todo, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    return ok, sin


def main(tickers=None):
    from calibrar_dividendo import _estimaciones
    tickers = [t.upper() for t in (tickers or _empresas())]
    print(f"Bajando estimaciones de analistas de {len(tickers)} empresas (no cierres la ventana)...")
    out, fallas = _estimaciones(tickers)
    hoy = dt.date.today().isoformat()
    nuevas = {t: r for t, r in out.items() if r.get("fecha") == hoy}
    pagan = set(_empresas(solo_pagan=True))              # la moneda se reconoce con el score de dividendos: solo en las que pagan
    reconocidas, sin_lectura = guardar_base([t for t in nuevas if t in pagan])
    hist = H.leer("estimaciones.json", {})
    sumadas = archivar(nuevas, hist)
    H.escribir("estimaciones.json", dict(sorted(hist.items())))
    texto = [f"ESTIMACIONES DE ANALISTAS ({dt.datetime.now():%d/%m/%Y %H:%M})", "",
             f"■ Bajadas hoy: {len(nuevas)} de {len(tickers)}",
             f"■ Sin estimación nueva (queda la anterior, si había): {len(fallas)}" + (f" ({', '.join(fallas)})" if fallas else ""),
             f"■ Sumadas al archivo histórico: {sumadas}",
             f"■ Moneda reconocida y guardada: {reconocidas}; sin lectura clara (alerta): {len(sin_lectura)}" + (f" ({', '.join(sin_lectura)})" if sin_lectura else "")]
    with open(os.path.join(AQUI, "resultados_estimaciones.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(texto) + "\n")
    print("\n" + "\n".join(texto))
    print("\nListo. Mandame data/estimaciones_analistas.json, data/historico/estimaciones.json y resultados_estimaciones.txt")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
