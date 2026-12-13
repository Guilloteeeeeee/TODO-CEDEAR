"""
v1.5.125 — Alertas de datos que hay que revisar (Guille, 13/12/2026: «que no se muestre en la app lo que no podemos resolver o tenemos
problemas» y «avisame por mail y lo vemos»).

Cada .bat anota sus alertas en data/alertas_datos.json, en su propia sección (paquetes, cache, sec…). Guille sube el archivo a GitHub junto con
los datos y la tarea programada «Alertas de datos TodoCedears (mail)» lo lee todos los días y le manda un mail si hay alertas nuevas.
Formato: {"actualizado": "dd/mm/aaaa", "secciones": {"paquetes": {"fecha": "dd/mm/aaaa", "alertas": [{"ticker", "tipo", "detalle"}]}}}
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alertas_datos.json")


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"actualizado": None, "secciones": {}}


def escribir(seccion, fecha, alertas, ruta=None):
    """Reemplaza la sección (el estado de la última corrida de ese .bat); las demás secciones quedan como estaban."""
    d = leer(ruta)
    d.setdefault("secciones", {})[seccion] = {"fecha": fecha, "alertas": list(alertas)}
    d["actualizado"] = fecha
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    return d


def texto(d=None):
    """Texto simple para el mail: una línea por alerta, agrupadas por sección."""
    d = d or leer()
    out = []
    for sec, v in (d.get("secciones") or {}).items():
        al = v.get("alertas") or []
        out.append(f"{sec} ({v.get('fecha')}): {len(al)} alertas")
        out += [f"  - {a.get('ticker')}: {a.get('tipo')}: {a.get('detalle')}" for a in al]
    return "\n".join(out)
