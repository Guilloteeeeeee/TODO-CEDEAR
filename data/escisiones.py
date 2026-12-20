"""
v1.5.127 — Escisiones (paquete de valuación de Guille, 13 al 19/12/2026; cargado el 19/12/2026). Registro: data/escisiones.json.

Etapa 1 — hasta que la empresa publique 4 trimestres completos sin el negocio separado (2 semestres si presenta por semestre, Guille 19/12/2026):
          en la tabla «Datos insuficientes por escisión reciente» y en la ficha la frase TEXTO_FICHA.
          Un trimestre cuenta si Yahoo lo trae o si la SEC lo tiene publicado (hueco de Yahoo, caso DD; Guille 19/12/2026).
Etapa 2 — referencia de respaldo (sin medianas propias) hasta tener 3 años fiscales puros de la empresa nueva.
Después — la regla de siempre (historia propia).
"""
import datetime as _dt
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "escisiones.json")
TRIMESTRES = 4
SEMESTRES = 2
ANIOS_PUROS = 3
DIAS_TRIMESTRE = 85        # un trimestre es «limpio» si termina por lo menos 85 días después de la escisión (empezó después)
DIAS_SEMESTRE = 175
DIAS_ANIO = 360
DIAS_PUBLICACION_SEMESTRE = 60   # semestrales sin datos por período en Yahoo: el semestre cuenta como publicado 60 días después de su cierre
TOL_SEC = 10                     # días de diferencia entre el cierre de Yahoo y el de la SEC para considerarlos el mismo trimestre

TEXTO_TABLA = "Datos insuficientes por escisión reciente"
TEXTO_FICHA = ("Para valorar correctamente a la empresa recién escindida preferimos contar como mínimo con 4 trimestres completos de historia "
               "propia.")

_CACHE = {}


def leer(ruta=None):
    if ruta is None and "r" in _CACHE:
        return _CACHE["r"]
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {"escisiones": {}}
    if ruta is None:
        _CACHE["r"] = d
    return d


def registro(ticker, reg=None):
    return ((reg or leer()).get("escisiones") or {}).get(str(ticker or "").upper())


def _fecha(x):
    if x is None:
        return None
    if isinstance(x, _dt.datetime):
        return x.date()
    if isinstance(x, _dt.date):
        return x
    try:
        return _dt.date.fromisoformat(str(x)[:10])
    except ValueError:
        return None


def _limpios(fines, fecha, dias):
    return sorted({f for f in (_fecha(x) for x in fines or []) if f and (f - fecha).days >= dias})


def semestres_publicados(fecha, hoy):
    """Cierres de semestre (30/06 y 31/12) posteriores a la escisión ya publicados (60 días después del cierre)."""
    out, a = [], fecha.year
    while True:
        for m, d in ((6, 30), (12, 31)):
            f = _dt.date(a, m, d)
            if (f - fecha).days >= DIAS_SEMESTRE and (f + _dt.timedelta(days=DIAS_PUBLICACION_SEMESTRE)) <= hoy:
                out.append(f)
        a += 1
        if _dt.date(a, 1, 1) > hoy:
            return out


def etapa(ticker, fines_trimestre=None, fines_anuales=None, sec_periodos=None, hoy=None, reg=None):
    """(etapa, texto) — etapa 1, 2 o None (sin escisión vigente). `fines_trimestre`: cierres de los trimestres que trae Yahoo; `sec_periodos`:
    cierres de los períodos publicados en la SEC (completa los huecos de Yahoo); `fines_anuales`: cierres de los años fiscales."""
    r = registro(ticker, reg)
    if not r:
        return None, None
    fecha = _fecha(r.get("fecha"))
    hoy = _fecha(hoy) or _dt.date.today()
    if not fecha or fecha > hoy:
        return None, None
    if r.get("presenta") == "semestral":
        per = semestres_publicados(fecha, hoy)
        n, falta, unidad = len(per), SEMESTRES, "semestres"
    else:
        yah = _limpios(fines_trimestre, fecha, DIAS_TRIMESTRE)
        sec = [f for f in _limpios(sec_periodos, fecha, DIAS_TRIMESTRE) if not any(abs((f - y).days) <= TOL_SEC for y in yah)]
        n, falta, unidad = len(yah) + len(sec), TRIMESTRES, "trimestres"
    if n < falta:
        return 1, (f"escisión del {fecha:%d/%m/%Y} ({r.get('separado', '')}): {n} de {falta} {unidad} publicados sin el negocio separado")
    anios = _limpios(fines_anuales, fecha, DIAS_ANIO)
    if len(anios) < ANIOS_PUROS:
        return 2, (f"escisión del {fecha:%d/%m/%Y} ({r.get('separado', '')}): {len(anios)} de {ANIOS_PUROS} años fiscales propios; hasta "
                   f"tenerlos, referencia de respaldo")
    return None, None


def periodos_sec(facts):
    """Cierres de los períodos que la empresa presentó en la SEC (10-Q, 10-K, 20-F, 40-F, 6-K), con su resultado neto. Para contar trimestres
    publicados que a Yahoo le faltan (DD, junio de 2026)."""
    fines = set()
    for tax, conceptos in (("us-gaap", ("NetIncomeLoss", "ProfitLoss")), ("ifrs-full", ("ProfitLoss",))):
        for c in conceptos:
            u = (((facts or {}).get("facts") or {}).get(tax) or {}).get(c) or {}
            for vs in (u.get("units") or {}).values():
                for f in vs:
                    if f.get("end") and f.get("start") and str(f.get("form", "")).upper().startswith(("10-Q", "10-K", "20-F", "40-F", "6-K")):
                        d = (_dt.date.fromisoformat(f["end"]) - _dt.date.fromisoformat(f["start"])).days
                        if 80 <= d <= 100 or 170 <= d <= 380:     # trimestre suelto o acumulado del año (su cierre es el del trimestre)
                            fines.add(f["end"])
    return sorted(fines)[-16:]
