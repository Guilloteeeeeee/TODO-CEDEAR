"""
v1.5.119 — Score de Seguridad del Dividendo en pantalla (Guille, 08/12/2026).

La app publicada solo lee archivos: el score (versión 4.0, scoring/dividendo_v4.py) se calcula con calibrar_dividendo.py, que tiene el archivo
histórico completo, y queda en data/score_dividendo.json:
    {"fecha": "dd/mm/aaaa", "metodo": "4.0", "datos": {TICKER: {"score": 0-99 o None, "categoria": "...", "clasificable": bool,
                                                                "protege": texto o None, "riesgo": texto}}}  (leyenda: v1.5.120)
Solo van las empresas que pagan dividendo (las que no pagan no figuran). En pantalla no va el método ni los pesos: solo puntaje y categoría.

Categorías (Guille, 07/12/2026): 0-19, 20-39, 40-59, 60-79, 80-100; nombres del código («Límite», Guille 08/12/2026).
Colores: los de la maqueta aprobada el 10/11/2026 (lienzo de diseño del score). Frases de riesgo: las de Guille del 12/12/2026 (v1.5.120).
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "score_dividendo.json")

# (hasta, nombre, frase de riesgo, color de la caja, color del texto de la etiqueta, color de la frase)
CATEGORIAS = [
    (19, "Muy inseguro", "Muy elevado riesgo de recorte", "#c62828", "#ffffff", "#b71c1c"),
    (39, "Inseguro", "Elevado riesgo de recorte", "#e8a317", "#1a1a1a", "#8a5a00"),
    (59, "Límite", "Moderado riesgo de recorte", "#b5d35a", "#1a1a1a", "#4d6b0f"),
    (79, "Seguro", "Poco riesgo de recorte", "#4e8a17", "#ffffff", "#3f7212"),
    (100, "Muy seguro", "Muy poco riesgo de recorte", "#2d5a12", "#ffffff", "#2d5a12"),
]
NOMBRES = [c[1] for c in CATEGORIAS]
GRIS = "#9ca3af"
NO_CLASIFICABLE = "No clasificable"

_CACHE = {}


def categoria(score):
    """(nombre, frase, color, color de la etiqueta, color de la frase) de un puntaje; None sin puntaje."""
    if score is None:
        return None
    s = max(0, min(100, int(score)))
    for hasta, nombre, frase, color, txt, frase_color in CATEGORIAS:
        if s <= hasta:
            return nombre, frase, color, txt, frase_color
    return None


def cargar(ruta=None):
    """{"fecha", "datos"} del archivo (se vuelve a leer solo si cambió). {} si no está."""
    ruta = ruta or RUTA
    try:
        mt = os.path.getmtime(ruta)
    except OSError:
        return {}
    if _CACHE.get(ruta, (None,))[0] != mt:
        try:
            with open(ruta, encoding="utf-8") as f:
                _CACHE[ruta] = (mt, json.load(f))
        except (OSError, ValueError):
            _CACHE[ruta] = (mt, {})
    return _CACHE[ruta][1]


def de(ticker, ruta=None):
    """Registro de una empresa ({"score", "categoria", "clasificable"}) o None si no paga dividendo (no figura en el archivo)."""
    return (cargar(ruta).get("datos") or {}).get(str(ticker or "").upper())


def armar(res, fecha):
    """Contenido del archivo a partir del resultado de calibrar_dividendo.calcular_todo (r["v4"] de cada empresa que paga dividendo)."""
    datos = {}
    for t, r in sorted(res.items()):
        v = (r or {}).get("v4") or {}
        if not v or "error" in v:
            continue
        if v.get("motivo") == "no paga dividendo":
            continue
        s = v.get("score")
        datos[t] = {"score": s, "categoria": (categoria(s) or (NO_CLASIFICABLE,))[0], "clasificable": s is not None}
        ley = leyenda(t, v) if s is not None else None
        if ley:
            datos[t].update(ley)
    return {"fecha": fecha, "metodo": "4.0", "datos": datos}


def escribir(res, fecha, ruta=None):
    contenido = armar(res, fecha)
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return contenido


# ====================================================================== leyenda (Guille, 12/12/2026)
# Formato B: «Lo que lo protege» + «Lo que lo pone en riesgo» en Límite, Seguro y Muy seguro; solo «Lo que lo pone en riesgo» en Inseguro y Muy
# inseguro («ese dividendo está en el horno»). Primero lo que más pesa, 2 cosas por renglón. Sin nada en riesgo: SIN_RIESGO. Si ya dice que recortó,
# no se agrega la racha corta. Textos aprobados por Guille el 12/12/2026: no cambiarlos sin su decisión.
POR_RENGLON = 2
SIN_RIESGO = "Nada relevante con los datos de hoy."


def _vc():
    try:
        with open(os.path.join(AQUI, "ventas_comparables.json"), encoding="utf-8") as f:
            return json.load(f).get("empresas") or {}
    except (OSError, ValueError):
        return {}


def _anios_ventas(t, u):
    d = _vc().get(t, {}).get("desde")
    return (u - int(d)) if (d and u) else 3


def _n(x, d=1):
    s = f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s[:-2] if d == 1 and s.endswith(",0") else s


def _pct(x):
    return f"{_n(x, 0) if x >= 10 else _n(x)} %"


def _protege(t, v, tp, u):
    k, x = v["clave"], v["valor"]
    if k == "cobertura":
        if x >= 99:
            return "no tiene deuda financiera"
        if tp == "reit":
            return f"lo que generan sus propiedades cubre {_n(x)} veces los intereses de su deuda"
        return f"su ganancia operativa cubre {_n(x)} veces los intereses de su deuda"
    if k == "cet1":
        return f"tiene capital de sobra: {_n(x)} % contra el {_n(v['requisito'])} % que le exige el regulador"
    if k == "solvencia":
        return f"su capital es el {_pct(x)} de lo que le exige el regulador de seguros"
    if k == "calificacion":
        return f"su deuda tiene una calificación alta ({x}, de {v.get('agencia')})"
    if k == "fcf_payout":
        return f"el dividendo usa solo el {_pct(x)} del efectivo libre que genera" if x < 50 else f"el dividendo usa el {_pct(x)} del efectivo libre que genera"
    if k == "eps_payout":
        return f"reparte el {_pct(x)} de lo que gana"
    if k == "affo":
        return f"reparte el {_pct(x)} del efectivo que generan sus propiedades (AFFO)"
    if k == "payout_futuro":
        return f"con la ganancia que esperan los analistas, el dividendo usaría el {_pct(x)}"
    if k == "ventas":
        a = _anios_ventas(t, u)
        return f"sus ventas crecen {_pct(x)} por año (últimos {a} años)"
    if k == "deuda":
        if x < 0:
            return "tiene más caja que deuda"
        return f"su deuda es baja: equivale a {_n(x)} años de lo que genera el negocio (EBITDA)"
    if k == "ffo_deuda":
        return f"el efectivo que genera en un año equivale al {_pct(x)} de su deuda"
    if k == "re_ta":
        return f"las ganancias que fue acumulando en su historia equivalen al {_pct(x)} de sus activos"


def _riesgo(t, v, tp, u):
    k, x = v["clave"], v["valor"]
    if k == "cobertura":
        if x <= 0:
            return "su negocio no deja ganancia operativa para pagar los intereses de su deuda"
        q = "lo que generan sus propiedades" if tp == "reit" else "su ganancia operativa"
        return f"{q} cubre solo {_n(x)} veces los intereses de su deuda"
    if k == "cet1":
        if v["pts"] == 0:
            return f"su capital está por debajo de lo que le exige el regulador ({_n(x)} % contra {_n(v['requisito'])} %)"
        return f"tiene poco margen de capital: {_n(x)} % contra el {_n(v['requisito'])} % que le exige el regulador"
    if k == "solvencia":
        return f"su capital apenas supera lo que le exige el regulador de seguros ({_pct(x)})"
    if k == "calificacion":
        if v["pts"] == 0:
            return f"su deuda tiene una calificación baja ({x}, de {v.get('agencia')})"
        return f"su deuda tiene una calificación buena pero no de las más altas ({x}, de {v.get('agencia')})"
    if k == "fcf_payout":
        if x >= 999:
            return "no genera efectivo libre para pagar el dividendo"
        if x >= 100:
            return f"el dividendo es más grande que el efectivo libre que genera ({_pct(x)})"
        return f"el dividendo se lleva el {_pct(x)} del efectivo libre que genera"
    if k == "eps_payout":
        if x >= 999:
            return "no tiene ganancias para pagar el dividendo"
        return f"reparte más de lo que gana ({_pct(x)})" if x >= 100 else f"reparte el {_pct(x)} de lo que gana"
    if k == "affo":
        if x >= 100:
            return f"reparte más del efectivo que generan sus propiedades ({_pct(x)} de su AFFO)"
        return f"reparte el {_pct(x)} del efectivo que generan sus propiedades (AFFO)"
    if k == "payout_futuro":
        if x >= 999:
            return "los analistas esperan que no tenga ganancias en los próximos 12 meses"
        if x >= 100:
            return f"con la ganancia que esperan los analistas, el dividendo sería más grande que lo que gane ({_pct(x)})"
        return f"con la ganancia que esperan los analistas, el dividendo usaría el {_pct(x)}"
    if k == "ventas":
        a = _anios_ventas(t, u)
        if x < 0:
            return f"sus ventas caen {_pct(-x)} por año (últimos {a} años)"
        return f"sus ventas casi no crecen: {_pct(x)} por año (últimos {a} años)"
    if k == "deuda":
        if x >= 99:
            return "tiene deuda y su negocio no genera EBITDA positivo"
        if v["pts"] == 0:
            return f"su deuda es alta: equivale a {_n(x)} años de lo que genera el negocio (EBITDA)"
        return f"su deuda equivale a {_n(x)} años de lo que genera el negocio (EBITDA)"
    if k == "ffo_deuda":
        return f"el efectivo que genera en un año equivale solo al {_pct(x)} de su deuda"
    if k == "re_ta":
        return f"acumuló pocas ganancias en su historia: equivalen al {_pct(x)} de sus activos"


def _items(t, v4):
    tp, hv, vs = v4.get("tipo"), v4.get("historial") or {}, v4.get("variables") or []
    u = hv.get("ultimo_completo")
    pro, rie = [], []
    for v in vs:
        if v["pts"] is None:
            continue
        if v["pts"] == v["max"]:
            pro.append((v["max"], _protege(t, v, tp, u)))
        else:
            rie.append((v["max"] - v["pts"], _riesgo(t, v, tp, u)))
    pasos = {p[0]: p for p in v4.get("pasos") or []}
    if "premio por racha" in pasos:
        pro.append((pasos["premio por racha"][1], f"lleva {hv['racha']} años seguidos subiendo el dividendo"))
    rec = "recorte" in pasos or "recorte y racha corta" in pasos
    if rec:
        rie.append((25 if hv.get("en_curso") else 20, "está recortando el dividendo" if hv.get("en_curso") else f"recortó el dividendo en {hv['ultimo_corte']}"))
    if ("racha corta" in pasos or "recorte y racha corta" in pasos) and not rec:
        rie.append((10, "no subió el dividendo el último año" if hv["racha"] == 0 else
                    ("lleva solo 1 año subiendo el dividendo" if hv["racha"] == 1 else f"lleva solo {hv['racha']} años seguidos subiendo el dividendo")))
    if "bloque de ciclo" in pasos:
        rie.append((10, "su industria es cíclica: sus ganancias suben y bajan con la economía"))
    if "freno" in pasos:
        m = pasos["freno"][2]
        if "pérdida en 2" in m or "repetida" in m:
            rie.append((60, "perdió plata en 2 de los últimos 3 años"))
        elif "pérdida" in m:
            rie.append((60, "perdió plata en el último año"))
    for tc in v4.get("techos") or []:
        if tc == "dividendo errático":
            rie.append((12, "su dividendo sube y baja de un año a otro"))
        elif tc == "dividendo variable declarado":
            rie.append((12, "paga un dividendo variable: cambia según lo que gana"))
        elif "congelamiento" in tc:
            rie.append((12, f"estuvo {hv['congelamiento']} años sin subir el dividendo"))
    for a in v4.get("avisos") or []:
        if a.startswith("posible trampa"):
            rie.append((8, "rinde el doble o más que su promedio de 5 años: el mercado duda del dividendo"))
    pro.sort(key=lambda x: -x[0]); rie.sort(key=lambda x: -x[0])
    return [p[1] for p in pro], [p[1] for p in rie]


def _renglon(lst):
    return " ".join(x[0].upper() + x[1:] + "." for x in lst[:POR_RENGLON])


def leyenda(t, v4):
    """{"protege": texto o None, "riesgo": texto} de una empresa con puntaje (r["v4"] de calcular_todo); None sin puntaje."""
    if not v4 or v4.get("score") is None:
        return None
    pro, rie = _items(t, v4)
    insegura = v4["score"] < 40
    return {"protege": None if insegura else (_renglon(pro) or None), "riesgo": _renglon(rie) or SIN_RIESGO}
