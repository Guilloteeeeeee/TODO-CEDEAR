"""
Guardado seguro del cache (v1.2.50, auditoria del 25/10/2026).

Problemas que resuelve:
  - Antes generar_cache.py escribia directo sobre data/cache_datos.json: si el programa se cortaba a la mitad (o Yahoo / Stock Analysis fallaban
    y devolvian filas vacias), el cache bueno se pisaba y la app quedaba sin datos. Tambien guardaba en data/historial una copia de lo que
    hubiera salido, aunque estuviera roto.
  - Cada fila no decia de que dia eran sus datos: al actualizar solo algunos tickers, el cache mezclaba fechas sin dejar registro.

Que hay aca:
  validar_cache(filas, anterior)    -> (ok, problemas): controles minimos antes de reemplazar el cache bueno.
  guardar_seguro(cache, ruta)       -> escribe a un archivo temporal, lo relee y recien ahi reemplaza el original (os.replace es atomico).
  marcar_fecha_dato(filas, fecha)   -> pone `fecha_dato` (YYYY-MM-DD) en las filas que todavia no la tienen.
  conservar_medianas(filas, antes)  -> la mediana propia de la bajada anterior si en esta Yahoo no mandó los precios viejos (24/12/2026).
  conservar_fijos(filas, antes)     -> país, sector y beta de la bajada anterior si en esta Yahoo no los mandó (25/12/2026).
  ultimo_historial_valido(carpeta)  -> el archivo mas nuevo de data/historial que se puede leer (la app lo usa si el cache principal esta roto).
"""
import json
import os
import glob

# Controles de validar_cache. Son pisos bajos a proposito: apuntan a una descarga ROTA, no a un cambio normal de datos.
MIN_PRECIO_PCT = 0.95        # al menos el 95 % de las empresas con precio
MIN_PUNTAJE_VS_ANTERIOR = 0.95   # empresas con puntaje: al menos el 95 % de las que tenia el cache anterior
MIN_FILAS_VS_ANTERIOR = 0.95     # cantidad de filas: al menos el 95 % de las del cache anterior


def _tiene(v):
    return v is not None and v == v


def validar_cache(filas, anterior=None, universo=None):
    """
    filas: lista de dicts (el cache nuevo). anterior: lista de dicts del cache bueno actual (o None). universo: tickers esperados (o None).
    Devuelve (ok, problemas). Si `problemas` no esta vacio, el cache NO deberia reemplazar al anterior.
    """
    problemas = []
    if not filas:
        return False, ["el cache nuevo no tiene ninguna fila"]
    n = len(filas)
    con_precio = sum(1 for r in filas if _tiene(r.get("precio_actual")))
    if con_precio < MIN_PRECIO_PCT * n:
        problemas.append(f"solo {con_precio} de {n} empresas tienen precio (se pide al menos el {MIN_PRECIO_PCT:.0%})")
    if universo:
        faltan = sorted(set(universo) - {r.get("ticker") for r in filas})
        if len(faltan) > (1 - MIN_PRECIO_PCT) * len(universo):
            problemas.append(f"faltan {len(faltan)} empresas del universo ({', '.join(faltan[:8])}{'...' if len(faltan) > 8 else ''})")
    if anterior:
        if n < MIN_FILAS_VS_ANTERIOR * len(anterior):
            problemas.append(f"tiene {n} filas y el cache anterior tenia {len(anterior)}")
        pun_ant = sum(1 for r in anterior if _tiene(r.get("score_total")))
        pun_nue = sum(1 for r in filas if _tiene(r.get("score_total")))
        if pun_nue < MIN_PUNTAJE_VS_ANTERIOR * pun_ant:
            problemas.append(f"{pun_nue} empresas con puntaje contra {pun_ant} del cache anterior")
    return (not problemas), problemas


MEDIANAS_PROPIAS = {"ev_ebitda": "EV/EBITDA", "per": "P/E", "p_fcf": "P/FCF", "p_b": "P/B"}
MIN_ANIOS_MEDIANA = 3
DIAS_CONSERVAR = 45


DATOS_FIJOS = ("pais", "sector_yf", "industria_yf", "beta")


def conservar_fijos(filas, anteriores):
    """25/12/2026 (error corregido): si Yahoo no manda el país, el sector o la beta de una empresa, quedan los de la bajada anterior (Agnico Eagle apareció sin país
    en la tabla). Devuelve los tickers tocados."""
    tocadas = []
    for r in filas:
        a = (anteriores or {}).get(r.get("ticker")) or {}
        for c in DATOS_FIJOS:
            if (r.get(c) is None or r.get(c) != r.get(c) or r.get(c) == "") and _tiene(a.get(c)) and a.get(c) != "":
                r[c] = a[c]
                tocadas.append(r["ticker"])
    return sorted(set(tocadas))


def _sin_ajustes(fila):
    """28/12/2026: copia de la fila anterior como estaba antes de las cifras de la empresa y de los negocios vendidos (data/limpieza.py los vuelve a poner: sin esto, el
    ajuste entraría dos veces cuando se conserva la mediana anterior)."""
    from data import cifras_empresa as CE, negocios_vendidos as NV
    f = dict(fila)
    CE.deshacer(f)
    NV.deshacer(f)
    return f


def conservar_medianas(filas, anteriores, hoy=None):
    """24/12/2026 (error corregido): si Yahoo no contesta los precios viejos de una empresa, todo lo demás llega bien pero la mediana propia queda vacía, y la app
    la comparaba con la de la industria sin avisar (Alphabet pasaba de «parece bien valuada» a «tendencia a sobrevalorada»). Queda la mediana de la bajada
    anterior, hasta 45 días, con aviso. Solo las que arma la app: las de Stock Analysis tienen su propio respaldo. `anteriores`: {ticker: fila}.
    Se llama antes de la limpieza de lo extraordinario. Devuelve los avisos."""
    import datetime as _dt
    hoy, avisos = str(hoy or _dt.date.today())[:10], []
    conservar_fijos(filas, anteriores)
    for r in filas:
        a = (anteriores or {}).get(r.get("ticker"))
        if not a or a is r or not _tiene(r.get("precio_actual")) or r.get("escision_etapa") != a.get("escision_etapa"):
            continue
        a = _sin_ajustes(a)
        for m, nombre in MEDIANAS_PROPIAS.items():
            antes = (a.get("limpieza") or {}).get(m) or {}                    # la de antes de la limpieza: la limpieza se vuelve a hacer después
            hist = antes.get("historia") if antes else (a.get("historia_anual") or {}).get(m)
            med = antes.get("mediana") if antes else a.get(m + "_mediana")
            if len(hist or {}) < MIN_ANIOS_MEDIANA or not _tiene(med) or (r.get("historia_anual") or {}).get(m) or _tiene(r.get(m + "_mediana")):
                continue
            if "Stock Analysis" in str((a.get("fuentes") or {}).get(m)):
                continue
            desde = (a.get("mediana_conservada") or {}).get(m) or hoy
            if (_dt.date.fromisoformat(hoy) - _dt.date.fromisoformat(desde)).days > DIAS_CONSERVAR:
                continue
            for campo, valor in (("historia_anual", dict(hist)), ("anios_historia", len(hist)), ("mediana_conservada", desde)):
                r[campo] = {**(r.get(campo) or {}), m: valor}
            r[m + "_mediana"] = med
            if m == "ev_ebitda" and a.get("ev_ebitda_anios_fuente"):
                r["ev_ebitda_anios_fuente"] = a["ev_ebitda_anios_fuente"]
            avisos.append({"ticker": r["ticker"], "tipo": "mediana", "detalle": f"Yahoo no mandó los precios viejos: la mediana de {nombre} ({med}) es la de la bajada "
                           f"anterior (desde el {desde[8:10]}/{desde[5:7]}/{desde[:4]})."})
    return avisos


def guardar_seguro(cache, ruta):
    """
    Guarda `cache` (dict con "timestamp" y "data") en `ruta` sin riesgo de dejarlo a medias: escribe a ruta.tmp, relee el temporal para
    confirmar que es JSON valido con las mismas filas, y lo mueve sobre el original. Si algo falla, el original queda intacto y se
    levanta la excepcion.
    """
    carpeta = os.path.dirname(os.path.abspath(ruta))
    os.makedirs(carpeta, exist_ok=True)
    tmp = ruta + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f)
            f.flush()
            os.fsync(f.fileno())
        with open(tmp, encoding="utf-8") as f:
            leido = json.load(f)
        if len(leido.get("data", [])) != len(cache.get("data", [])):
            raise ValueError("el archivo temporal no quedo con todas las filas")
        os.replace(tmp, ruta)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def marcar_fecha_dato(filas, fecha):
    """Pone `fecha_dato` (texto YYYY-MM-DD) en las filas que no la tienen. Devuelve la misma lista."""
    for r in filas:
        if not r.get("fecha_dato"):
            r["fecha_dato"] = str(fecha)[:10]
    return filas


def ultimo_historial_valido(carpeta):
    """(ruta, contenido) del archivo cache_AAAA-MM-DD.json mas nuevo de `carpeta` que se pueda leer, o (None, None)."""
    for ruta in sorted(glob.glob(os.path.join(carpeta, "cache_*.json")), reverse=True):
        try:
            with open(ruta, encoding="utf-8") as f:
                c = json.load(f)
            if c.get("data") and c.get("timestamp"):
                return ruta, c
        except Exception:
            continue
    return None, None
