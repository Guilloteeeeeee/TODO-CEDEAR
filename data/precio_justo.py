"""
La valoración con lo que esperan los analistas: está en el código, APAGADA (config/ajustes.VALORACION_CON_ANALISTAS; la enciende Guille). Nació así (Guille, 27/12/2026: «tiene que poder estimarse el precio justo con los datos adelantados; si lo hago yo en mi Excel, ¿cómo no podrías vos?»).

El mismo Fair Value de la app (mismos métodos, mismos pesos, mismo múltiplo habitual), con lo que la empresa ganaría en los próximos 12 meses en lugar de lo que ya ganó:
  precio en un año = múltiplo habitual × lo que esperan (en los métodos que cuentan la deuda, después de la deuda)
  precio justo hoy = (precio en un año + el dividendo de ese año) ÷ 1,09
Sin el segundo renglón casi todas parecen baratas: es el precio de dentro de un año, no el de hoy. El 9 % es lo que se le pide por año a una acción (con 8 o 10 % da lo mismo).

Cuánto se le cree, método por método: la baja y la suba, enteras (`PARTE`), que es la propuesta de Guille y la que más acierta bien medida (67 de cada 100 contra 62 de la
app; auditoria/pronosticos/justo_10_medida.py). Solo si en 90 días bajaron su pronóstico más de 10 % la suba no cuenta. Hasta el 27/12/2026 decía la mitad: estaba mal medido.
Del mismo número salen el puntaje y el Fair Value, así que el color y el precio no se pueden contradecir. Pruebas y porqués: auditoria/pronosticos/LEEME.md.

Cuánto crecería cada renglón sale de data/adelantado.py (Empresa.crecimientos). El dividendo, el rendimiento total y el PEG no se adelantan: quedan como en la app.
"""
import datetime as _dt
import json as _json
import math
import os as _os

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "adelantos.json")      # {"fecha", "datos": {ticker: {"crece", "parte", "g", "que", "n"}}}
VIGENCIA = 130                # días: el mismo plazo que las estimaciones del score de dividendos
_MEMO = {}
PIDE = 0.09                   # lo que se le pide por año a una acción
PARTE = 1.0                   # cuánto cuenta de la suba (la baja, siempre entera)
TOPE_DIVIDENDO = 0.12
PISO, TECHO = 1 / 3, 3.0      # los mismos topes que data/fetcher.calc_fair_value
CON_DEUDA = ("ev_ebitda", "ev_ventas")


def _n(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def puntos(razon):
    """La escala del puntaje de la app (scoring/engine._score_metrica): 1 = en su múltiplo habitual = 50 puntos."""
    return 100.0 / (1.0 + math.exp(-4.0 * (razon - 1.0)))


def precio(px, razon, k=1.0):
    """El precio que corresponde a esa razón (múltiplo habitual ÷ el que vale), con los topes del Fair Value; `k` = valor con la deuda ÷ valor en bolsa."""
    return px * min(max(1.0 + k * (razon - 1.0), PISO), TECHO)


def que_vale(q, f, k, dy, parte=PARTE):
    """(la de un año, la que vale hoy): `q` = múltiplo habitual ÷ múltiplo de hoy, `f` = cuánto sería su renglón en 12 meses (1,10 = 10 % más)."""
    uno = q * f
    hoy = 1.0 + ((1.0 + k * (uno - 1.0) + dy) / (1.0 + PIDE) - 1.0) / k
    return uno, (hoy if hoy < q else q + parte * (hoy - q))


def _k(row):
    k = _n(row.get("ev_sobre_cap"))
    return k if k is not None and 0.2 <= k <= 5.0 else 1.0


def _dividendo(row, px):
    d = _n(row.get("dividend_yield_actual"))
    d = d if d is not None else (_n(row.get("annual_dividend")) or 0.0) / px
    return min(max(d, 0.0), TOPE_DIVIDENDO)


def valuar(row, crece, parte=PARTE):
    """{"score", "fair_value", "en_un_anio", "parte", "metodos": {m: {"peso", "crece", "historia", "en_un_anio", "justo"}}} o None si no hay nada para adelantar.
    `crece` = {múltiplo: cuánto sería en 12 meses} (Empresa.crecimientos(cruda=True)); `parte` = cuánto cuenta de la suba: 1 = toda (la propuesta) y 0 cuando
    los analistas vienen bajando su pronóstico más de 10 % en 90 días (Empresa.lo_bajaron): ahí la suba no cuenta y la baja sí."""
    px, det, fvd = _n(row.get("precio_actual")), row.get("detalle") or {}, row.get("fair_value_detalle") or {}
    if not px or px <= 0:
        return None
    dy = _dividendo(row, px)
    if row.get("por_ventas") is True:
        return _por_ventas(row, crece, px, dy, parte)
    kd, out = _k(row), {}
    for m, d in fvd.items():
        q = det.get(m) or {}
        act, med, sc, f = _n(q.get("actual")), _n(q.get("mediana")), _n(q.get("score")), crece.get(m)
        if sc is None:
            continue
        x = {"peso": d["peso"], "historia": d["precio"], "en_un_anio": d["precio"], "justo": d["precio"], "score": sc}
        if f and act and med:
            k = kd if m in CON_DEUDA else 1.0
            uno, hoy = que_vale(med / act, f, k, dy, parte)
            x.update(en_un_anio=precio(px, uno, k), crece=f)
            if hoy != med / act:
                x.update(justo=precio(px, hoy, k), score=puntos(hoy))
        out[m] = x
    w = sum(x["peso"] for x in out.values())
    if not w or not any(crece.get(m) for m in out):
        return None
    pesa = lambda c: sum(x[c] * x["peso"] for x in out.values()) / w                    # noqa: E731
    return {"score": round(pesa("score"), 1), "fair_value": pesa("justo"), "en_un_anio": pesa("en_un_anio"), "metodos": out,
            "parte": sum(x["peso"] for x in out.values() if "crece" in x) / w}


def _por_ventas(row, crece, px, dy, parte):
    """Las que pierden plata y se valoran por sus ventas (data/valor_ventas.py), con las ventas que se esperan y su mismo tope."""
    from data import valor_ventas as VV
    d, f = row.get("ventas_ev"), crece.get("ev_ventas")
    if not isinstance(d, dict) or not f or not _n(d.get("hoy")) or not _n(d.get("mediana")):
        return None
    k = _n(d.get("ev_cap")) or 1.0
    uno, hoy = que_vale(float(d["mediana"]) / float(d["hoy"]), f, k, dy, parte)
    s = min(max(puntos(hoy), VV.TOPE[0]), VV.TOPE[1])
    con_tope = lambda z: VV.fair_value(px, dict(d, mediana=max(z, 0.01) * float(d["hoy"])))          # noqa: E731
    return {"score": round(s, 1), "fair_value": con_tope(hoy), "en_un_anio": con_tope(uno), "metodos": {}, "parte": 1.0}


# ------------------------------------------------------------------------------------------------------------------ lo que usa la app (scoring/engine.py)
def cargar(ruta=None):
    """Los adelantos vigentes, {ticker: {...}}, o {} si no están o vencieron: sin ellos la app queda contra su historia."""
    ruta = ruta or RUTA
    try:
        clave = (ruta, _os.path.getmtime(ruta))
        if clave not in _MEMO:
            with open(ruta, encoding="utf-8") as f:
                _MEMO[clave] = _json.load(f)
        d = _MEMO[clave]
        return d["datos"] if (_dt.date.today() - _dt.date.fromisoformat(d["fecha"])).days <= VIGENCIA else {}
    except (OSError, ValueError, KeyError):
        return {}


def porque_no(ticker, ruta=None):
    """Por qué una empresa queda contra su historia: "pocos" (menos de tres analistas), "pierde", "baja" (hoy gana muy poco para medir un cambio), "partida" (separó un negocio)."""
    ruta = ruta or RUTA
    return ((_MEMO[(ruta, _os.path.getmtime(ruta))].get("sin") or {}).get(str(ticker).upper())) if cargar(ruta) else None


def de(row, ruta=None):
    """El adelanto de una fila del caché, con su dividendo en dólares por acción (no depende del precio), o None."""
    a, px = cargar(ruta).get(str(row.get("ticker", "")).upper()), _n(row.get("precio_actual"))
    return dict(a, div=round(_dividendo(row, px) * px, 6)) if a and a.get("crece") and px and px > 0 else None


def aplicar(fila, detalle, a, precio_hoy, k_deuda):
    """Pone en `detalle` (lo que da calcular_score con ese precio) el puntaje de cada método con lo que esperan. Los que se adelantan suman «esperado», el múltiplo contra los
    próximos 12 meses, y «cuenta», el múltiplo que corresponde a ese puntaje; los que quedan como estaban (la suba no cuenta: vienen bajando su pronóstico), nada.
    Devuelve (puntaje total, {método: precio}) o None si no se adelantó ninguno. Es la misma cuenta que `valuar`."""
    dy, s, w, precios = min(max(a["div"] / precio_hoy, 0.0), TOPE_DIVIDENDO), 0.0, 0.0, {}
    for m, d in (fila.get("fair_value_detalle") or {}).items():
        q = detalle.get(m)
        if not isinstance(q, dict) or _n(q.get("score")) is None:
            continue
        act, med, f, sc = _n(q.get("actual")), _n(q.get("mediana")), a["crece"].get(m), float(q["score"])
        if f and act and med:
            k = k_deuda if m in CON_DEUDA else 1.0
            _, hoy = que_vale(med / act, f, k, dy, a["parte"])
            if hoy != med / act:
                sc = puntos(hoy)
                q.update(score=round(sc, 1), esperado=act / f, cuenta=med / max(hoy, 0.01))
                precios[m] = round(precio(precio_hoy, hoy, k), 2)
        s, w = s + sc * d["peso"], w + d["peso"]
    return (round(s / w, 1), precios) if w and precios else None


def ventas_adelantadas(ventas_ev, a, precio_hoy):
    """La mediana de EV/Ventas que corresponde a lo que esperan que venda (las que pierden plata y van por ventas: data/valor_ventas.py), o None."""
    f, h, m = a["crece"].get("ev_ventas"), _n(ventas_ev.get("hoy")), _n(ventas_ev.get("mediana"))
    if not f or not h or not m:
        return None
    dy = min(max(a["div"] / precio_hoy, 0.0), TOPE_DIVIDENDO)
    return max(que_vale(m / h, f, _n(ventas_ev.get("ev_cap")) or 1.0, dy, a["parte"])[1], 0.01) * h
