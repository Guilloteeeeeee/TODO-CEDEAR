"""
28/12/2026 — Negocios vendidos o repartidos: los años viejos del P/E y del EV/EBITDA, con el valor en bolsa y la ganancia de la MISMA empresa
(data/negocios_vendidos.json; Guille: «cómo lo soluciono OK», «apoyémonos en la información disponible»).

El problema: cuando una empresa vende o reparte un negocio, la norma la obliga a volver a presentar los años anteriores SIN él (ASC 205-20-45-3 en EE.UU., NIIF 5 en
el resto). El valor en bolsa de esos años, en cambio, lo tenía adentro. Dividir uno por otro da un P/E habitual inflado, y hoy la empresa parece más barata de lo que está.

Qué dice la bibliografía:
  - El valor y la ganancia de un múltiplo tienen que ser de lo mismo (Damodaran, «A tangled web of values: Enterprise value, Firm Value and Market Cap»).
  - Un negocio discontinuado se saca de las operaciones y se cuenta aparte, por lo que vale (Koller, Goedhart y Wessels, «Valuation», McKinsey).
  - Para comparar precios de antes y de después de un reparto, el precio viejo se achica en la proporción que valía lo repartido el primer día: es la cuenta de CRSP,
    la base de precios de la Universidad de Chicago (Factor to Adjust Price = valor repartido ÷ precio que quedó).
La prueba propia (auditoria/negocios_vendidos/LEEME.md; 48 ejercicios de 22 empresas con respuesta conocida) dio lo mismo: restar la proporción erra 13 %, y como estaba, 33 %.

La cuenta: P/E del año × (1 − proporción). En el EV/EBITDA se saca lo vendido con su deuda neta y su depreciación. El P/FCF no se toca: el flujo de caja de esos años es el
de la empresa entera, igual que el valor en bolsa. Tampoco el dato de hoy: ya no lo tiene ninguno de los dos.
Solo corre si la app usa la ganancia del negocio que sigue (`per_continuas`). `deshacer` vuelve a lo de antes: se puede correr dos veces.
"""
import json as _json
import os as _os
from statistics import median as _median

RUTA = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "negocios_vendidos.json")
MIN_ANIOS, ULTIMOS, TOPE = 3, 5, 2000       # los mismos de data/limpieza.py
CAMPOS = ("per_mediana", "ev_ebitda_mediana", "historia_anual")


def leer(ruta=None):
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            return _json.load(f)
    except (OSError, ValueError):
        return {}


def deshacer(fila):
    g = fila.get("negocio_vendido")
    if isinstance(g, dict):
        for c, v in (g.get("antes") or {}).items():
            fila[c] = v
    if "negocio_vendido" in fila:
        fila["negocio_vendido"] = None


def _mediana(h):
    v = [h[a] for a in sorted(h, reverse=True)[:ULTIMOS] if h[a] and 0 < h[a] < TOPE]
    return round(_median(v), 2) if len(v) >= MIN_ANIOS else None


def per_del_anio(per, proporcion):
    return round(per * (1 - proporcion), 2)


def ev_del_anio(ev, e, anio):
    """EV/EBITDA del año sin el negocio vendido, o None si no hay con qué. `e` = el bloque «empresa» del registro."""
    a = (e.get("anios") or {}).get(anio)
    if not a or not ev or ev <= 0:
        return None
    ebitda = a["total"] / ev                                              # el EBITDA que usó la app ese año
    vale = e["proporcion"] * a["bolsa"] + (e.get("deuda_neta") or 0)      # lo vendido, con su deuda
    queda, gana = a["total"] - vale, ebitda - (e.get("depreciacion") or 0)
    return round(queda / gana, 2) if queda > 0 and gana > 0 else None


def _avisar(fila, texto):
    if texto not in (fila.get("alertas_ev") or []):
        fila["alertas_ev"] = list(fila.get("alertas_ev") or []) + [texto]


def aplicar(fila, registro=None):
    """Ajusta la mediana y los años de la fila. True si la tocó. Avisa por mail cuando aparece un caso que no está en el registro."""
    r = registro if registro is not None else leer()
    t = str(fila.get("ticker") or "").upper()
    d = (r.get("empresas") or {}).get(t)
    if not d:
        if r and fila.get("per_continuas") is True and not fila.get("escision_proforma") and t not in ((r.get("mirados") or {}).get("empresas") or []):
            _avisar(fila, "vendió o separó un negocio y su P/E de los años viejos lo tiene adentro del valor en bolsa: cargarlo en data/negocios_vendidos.json o anotarlo en «mirados»")
        return False
    if fila.get("per_continuas") is not True:
        _avisar(fila, "figura en data/negocios_vendidos.json, pero la app ya no usa la ganancia del negocio que sigue: revisar")
        return False
    hist = dict(fila.get("historia_anual") or {})
    antes = {c: fila.get(c) for c in CAMPOS}
    per = {str(a): v for a, v in (hist.get("per") or {}).items()}
    tocados = {"per": [a for a in d["proporcion"] if per.get(a)], "ev_ebitda": []}
    if tocados["per"]:
        for a in tocados["per"]:
            per[a] = per_del_anio(per[a], d["proporcion"][a])
        hist["per"], fila["per_mediana"] = per, _mediana(per)
    e, ev = d.get("empresa"), {str(a): v for a, v in (hist.get("ev_ebitda") or {}).items()}
    if e:
        for a in e["anios"]:
            y = ev_del_anio(ev.get(a), e, a)
            if y:
                ev[a] = y
                tocados["ev_ebitda"].append(a)
        if tocados["ev_ebitda"]:
            hist["ev_ebitda"], fila["ev_ebitda_mediana"] = ev, _mediana(ev)
    if not any(tocados.values()):
        return False
    fila["historia_anual"] = hist
    fila["negocio_vendido"] = {"antes": antes, "anios": tocados}
    return True
