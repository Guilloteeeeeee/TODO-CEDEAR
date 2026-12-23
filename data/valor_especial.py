"""
Valor estimado de las empresas que pierden dinero y no se pueden valorar por múltiplos ni por ventas (Guille, 23/12/2026: «mete el valor central»).
La app solo LEE data/valor_especial.json; lo escribe valorar_especiales.py (cálculo e insumos con fuente), que se renueva cada trimestre.

- Es transitorio: entra solo si la empresa no tiene puntaje por el camino común; cuando sus múltiplos vuelven a servir, pasa sola a ese camino.
- Las que valen por sus monedas (MSTR, BMNR) guardan cuántas tienen: su valor sigue al precio de Bitcoin y Ether de hoy.
- Como máximo un escalón de «razonablemente valuada» (TOPE, igual que en la valoración por ventas).
- Un valor de más de VIGENCIA días no se usa: la empresa vuelve a «No Se Puede Valorar: Pierde Dinero».
Los supuestos son internos: no se muestran en pantalla (Guille, 23/12/2026).
"""
import datetime as _dt
import json as _json
import os as _os

from data.valor_ventas import TOPE

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "valor_especial.json")
VIGENCIA = 200                 # días, como los demás datos trimestrales de la app
MONEDAS = {"BTC": "BTC-USD", "ETH": "ETH-USD"}
_MEM = {}


def leer(ruta=None):
    r = ruta or RUTA
    try:
        t = _os.path.getmtime(r)
        if _MEM.get("k") != (r, t):
            with open(r, encoding="utf-8") as f:
                _MEM.update(k=(r, t), d=_json.load(f))
        return _MEM["d"]
    except (OSError, ValueError):
        return {}


def bajar_monedas(timeout=8):
    """{"BTC": precio, "ETH": precio} de hoy (Yahoo). Lo que no responde no figura."""
    import requests
    out = {}
    for k, s in MONEDAS.items():
        try:
            j = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=1d&interval=1d", timeout=timeout,
                             headers={"User-Agent": "Mozilla/5.0"}).json()
            p = float(j["chart"]["result"][0]["meta"]["regularMarketPrice"])
            if p > 0:
                out[k] = p
        except Exception:  # noqa: BLE001
            pass
    return out


def valor(ticker, monedas=None, hoy=None, datos=None):
    """Valor estimado por acción (en dólares) o None si no hay o venció. `monedas`: precios de hoy de BTC y ETH (sin ellos, los guardados)."""
    base = datos if datos is not None else leer()
    d = (base.get("datos") or {}).get(ticker)
    if not d:
        return None
    try:
        dias = ((hoy or _dt.date.today()) - _dt.date.fromisoformat(d["fecha"])).days
    except (KeyError, ValueError):
        return None
    if dias > VIGENCIA:
        return None
    if d.get("monedas"):
        px = {k: (monedas or {}).get(k) or (base.get("monedas") or {}).get(k) for k in d["monedas"]}
        if not all(px.values()):
            return None
        v = (sum(n * px[k] for k, n in d["monedas"].items()) / 1e6 + d["neto"]) / d["acciones"]
    else:
        v = d.get("valor")
    return round(v, 4) if v and v > 0 else None


def puntaje(precio, v, score_metrica):
    """Puntaje con tope: el precio contra el valor estimado, con la misma escala que las demás métricas."""
    if not precio or not v or precio != precio or precio <= 0:
        return None
    s = score_metrica(float(precio), float(v), "valor_estimado")
    return None if s is None else round(min(max(s, TOPE[0]), TOPE[1]), 1)
