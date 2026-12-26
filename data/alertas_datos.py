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


def clave(seccion, a):
    """Lo que identifica una alerta para no repetirla: su campo «clave» si lo trae (por ejemplo el control E2, cuyos números cambian con el
    precio) o sección + empresa + tipo + detalle (si cambia el dato, cambia el detalle y vuelve a avisarse)."""
    return a.get("clave") or f"{seccion}|{a.get('ticker')}|{a.get('tipo')}|{a.get('detalle')}"


def escribir(seccion, fecha, alertas, ruta=None, solo=None):
    """Reemplaza la sección (el estado de la última corrida de ese .bat); las demás secciones quedan como estaban.
    v1.5.127 (Guille 19/12/2026, «las alertas repetidas una sola vez hasta que cambie el dato»): cada alerta lleva «nueva» (True la primera vez
    que aparece); `vistas` guarda desde cuándo se avisa cada una y se borra la que deja de aparecer (si vuelve, se avisa de nuevo).
    `solo` (25/12/2026, error corregido): las empresas que se bajaron, si no fueron todas; las alertas de las demás quedan como estaban (antes se borraban)."""
    d = leer(ruta)
    vistas_previas = (d.get("vistas") or {}).get(seccion) or {}
    lista, vistas = [], {}
    if solo is not None:
        lista = [a for a in (((d.get("secciones") or {}).get(seccion) or {}).get("alertas") or []) if a.get("ticker") not in solo]
        vistas = {clave(seccion, a): vistas_previas.get(clave(seccion, a), fecha) for a in lista}
    for a in alertas:
        a = dict(a)
        k = clave(seccion, a)
        a["nueva"] = k not in vistas_previas
        vistas[k] = vistas_previas.get(k, fecha)
        lista.append(a)
    d.setdefault("secciones", {})[seccion] = {"fecha": fecha, "alertas": lista,
                                              "nuevas": sum(1 for a in lista if a["nueva"])}
    d.setdefault("vistas", {})[seccion] = vistas
    d["actualizado"] = fecha
    with open(ruta or RUTA, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    return d


def texto(d=None, solo_nuevas=False):
    """Texto simple para el mail: una línea por alerta, agrupadas por sección (con solo_nuevas, solo las que todavía no se avisaron)."""
    d = d or leer()
    out = []
    for sec, v in (d.get("secciones") or {}).items():
        al = [a for a in (v.get("alertas") or []) if not solo_nuevas or a.get("nueva", True)]
        out.append(f"{sec} ({v.get('fecha')}): {len(al)} alertas")
        out += [f"  - {a.get('ticker')}: {a.get('tipo')}: {a.get('detalle')}" for a in al]
    return "\n".join(out)
