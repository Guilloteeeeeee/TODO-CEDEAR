"""
v1.5.125 — Tabla fija de acciones por ADR (Guille, 13/12/2026: «si, armala y ya queda. El día que no cierre la relación porque cambió y no nos
enteramos, investigamos y actualizamos la tabla»).

La tabla vive en data/adr_relaciones.json, con la fuente de cada relación (20-F en la SEC o comunicado de la empresa). La cuenta de la app
(yahoo_extra.acciones_por_adr) queda como control: si no coincide con la tabla, no se usa el dato, se anota una alerta y se avisa por mail.
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adr_relaciones.json")
_CACHE = {}


def _tabla():
    if "t" not in _CACHE:
        try:
            with open(RUTA, encoding="utf-8") as f:
                _CACHE["t"] = json.load(f)
        except (OSError, ValueError):
            _CACHE["t"] = {"tabla": {}, "pendientes": []}
    return _CACHE["t"]


def registro(ticker):
    return (_tabla().get("tabla") or {}).get(str(ticker or "").upper())


def relacion(ticker, fecha=None):
    """Acciones por ADR según la tabla, o None si la empresa no está. `fecha` (aaaa-mm-dd) elige la relación vigente ese día
    cuando hubo cambios (campo `anterior` con `hasta`); sin fecha, la de hoy."""
    r = registro(ticker)
    if not r:
        return None
    if fecha:
        f = str(fecha)[:10]
        if r.get("desde") and f < r["desde"]:
            for a in sorted(r.get("anterior") or [], key=lambda x: x.get("hasta", "")):
                if f <= a.get("hasta", ""):
                    return float(a["n"])
    return float(r["n"])


def fuente(ticker):
    r = registro(ticker) or {}
    return f"{r.get('doc', '')} {r.get('url', '')}".strip()


def pendiente(ticker):
    return str(ticker or "").upper() in set(_tabla().get("pendientes") or [])
