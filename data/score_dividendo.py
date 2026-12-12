"""
v1.5.119 — Score de Seguridad del Dividendo en pantalla (Guille, 08/12/2026).

La app publicada solo lee archivos: el score (versión 4.0, scoring/dividendo_v4.py) se calcula con calibrar_dividendo.py, que tiene el archivo
histórico completo, y queda en data/score_dividendo.json:
    {"fecha": "dd/mm/aaaa", "metodo": "4.0", "datos": {TICKER: {"score": 0-99 o None, "categoria": "...", "clasificable": bool}}}
Solo van las empresas que pagan dividendo (las que no pagan no figuran). En pantalla no va el método ni los pesos: solo puntaje y categoría.

Categorías (Guille, 07/12/2026): 0-19, 20-39, 40-59, 60-79, 80-100; nombres del código («Límite», Guille 08/12/2026).
Frases y colores: los de la maqueta aprobada el 10/11/2026 (lienzo de diseño del score).
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "score_dividendo.json")

# (hasta, nombre, frase de riesgo, color de la caja, color del texto de la etiqueta, color de la frase)
CATEGORIAS = [
    (19, "Muy inseguro", "Alto riesgo de recorte", "#c62828", "#ffffff", "#b71c1c"),
    (39, "Inseguro", "Riesgo elevado de recorte", "#e8a317", "#1a1a1a", "#8a5a00"),
    (59, "Límite", "Riesgo moderado de recorte", "#b5d35a", "#1a1a1a", "#4d6b0f"),
    (79, "Seguro", "Poco probable que se recorte", "#4e8a17", "#ffffff", "#3f7212"),
    (100, "Muy seguro", "Muy poco probable que se recorte", "#2d5a12", "#ffffff", "#2d5a12"),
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
    return {"fecha": fecha, "metodo": "4.0", "datos": datos}


def escribir(res, fecha, ruta=None):
    contenido = armar(res, fecha)
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return contenido
