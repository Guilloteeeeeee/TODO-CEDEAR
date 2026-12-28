"""
Script para generar el cache de datos del CEDEAR Screener.
Correr desde la carpeta raiz del proyecto:
    python generar_cache.py
"""
import sys
import os
import json
import numpy as np
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.fetcher import fetch_all_tickers_seguro
from scoring.engine import score_dataframe
from config.sectors import TICKER_UNIVERSE
from data.resumen import resumen_fuentes
from data.cache_seguro import validar_cache, guardar_seguro, marcar_fecha_dato
try:
    from config.ajustes import STOCK_ANALYSIS_MODO
except Exception:
    STOCK_ANALYSIS_MODO = "respaldo"

print("=" * 40)
print("  CEDEAR Screener - Generar Cache")
print("=" * 40)
print()

tickers = [t for ts in TICKER_UNIVERSE.values() for t in ts]
print(f"Descargando {len(tickers)} tickers...")
print(f"Fuente principal de los ratios: {'Stock Analysis (Yahoo de respaldo)' if STOCK_ANALYSIS_MODO == 'principal' else 'Yahoo Finance'}")
print("Esto tarda 15-30 minutos. Vas a ver el avance empresa por empresa.")
print(f"Python {sys.version.split()[0]}")
print()

# v1.5.43: el dato anterior de cada empresa sirve de respaldo si Yahoo no responde (la corrida del 07/11 se colgó 4 horas)
_respaldo = {}
try:
    with open("data/cache_datos.json", encoding="utf-8") as f:
        _c = json.load(f)
    _f_ant = str(_c.get("timestamp") or "")[:10]
    for _r in _c.get("data") or []:
        if _r.get("ticker"):
            _r.setdefault("fecha_dato", _f_ant)
            _respaldo[_r["ticker"]] = _r
except Exception:
    _respaldo = {}

df, _info = fetch_all_tickers_seguro(tickers, respaldo=_respaldo, parcial="data/cache_parcial.json")
print()
if _info["respaldo"]:
    print(f"  {len(_info['respaldo'])} empresas quedaron con su dato anterior (no respondieron hoy): {', '.join(_info['respaldo'][:30])}{' ...' if len(_info['respaldo']) > 30 else ''}")
if _info["cortado"]:
    print("  Yahoo dejó de responder a mitad de camino. Lo bajado quedó guardado: volvé a correr generar_cache.bat más tarde y sigue desde ahí.")
def _limpiar(o):
    """NaN -> None (tambien dentro de diccionarios anidados) para guardar JSON valido."""
    if isinstance(o, float) and np.isnan(o):
        return None
    if isinstance(o, dict):
        return {k: _limpiar(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_limpiar(v) for v in o]
    return o


# v1.5.125 (Guille 13/12/2026): dividendo ÷ precio contra el rendimiento que publica Yahoo; más de medio punto → Stock Analysis + mail
_alertas_cache = []
try:
    import pandas as pd
    from data import control_dividendo as _CD
    from data import stockanalysis as _SAd
    _filas = df.to_dict(orient="records")
    _alertas_cache = _CD.revisar(_filas, _SAd.fetch_dividendo_anual, _respaldo)
    if _alertas_cache:
        df = pd.DataFrame(_filas)
        print(f"  Dividendo anual que no cerraba con Yahoo: {len(_alertas_cache)} empresas (van por mail)")
except Exception as _ex:  # noqa: BLE001
    _alertas_cache = [{"ticker": "-", "tipo": "error", "detalle": f"no se pudo controlar el dividendo anual: {_ex}"}]
# 24/12/2026 (error corregido): Yahoo no mandó los precios viejos de alguna → su mediana de la bajada anterior, con aviso (data/cache_seguro.py)
try:
    import pandas as pd
    from data.cache_seguro import conservar_medianas as _cons
    _filas = _limpiar(df.to_dict(orient="records"))
    _med = _cons(_filas, _respaldo)
    if _med:
        df = pd.DataFrame(_filas)
        _alertas_cache.extend(_med)
        print(f"  Medianas que quedaron de la bajada anterior (Yahoo no mandó los precios viejos): {', '.join(sorted({x['ticker'] for x in _med}))}")
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo controlar las medianas propias: {_ex}"})
# 24/12/2026 (error corregido): el rendimiento de hoy de las empresas de afuera, en bruto como su mediana (data/rendimiento.py)
try:
    import pandas as pd
    from data import rendimiento as _RD
    _filas = _limpiar(df.to_dict(orient="records"))
    _tocadas = _RD.corregir(_filas, _RD.pagos_yahoo)
    df = pd.DataFrame(_filas)
    print(f"  Rendimiento por dividendo en bruto: {len(_tocadas)} empresas de afuera")
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo poner en bruto el rendimiento por dividendo: {_ex}"})
# v1.5.127 (Guille 19/12/2026, blindaje de B1): aviso cuando una empresa cambia de resultado operativo (oficial ↔ Yahoo) en la valuación
try:
    with open(os.path.join("data", "cache_datos.json"), encoding="utf-8") as _f:
        _fam_vieja = {_x.get("ticker"): _x.get("ev_ebitda_familia") for _x in (json.load(_f).get("data") or [])}
    for _r in df.to_dict(orient="records"):
        _v, _n = _fam_vieja.get(_r.get("ticker")), _r.get("ev_ebitda_familia")
        if _v in ("oficial", "yahoo") and _n in ("oficial", "yahoo") and _v != _n:
            _alertas_cache.append({"ticker": _r.get("ticker"), "tipo": "ev_ebitda", "detalle": f"cambió el resultado operativo de la valuación: "
                                   f"de {_v} a {_n} ({(_r.get('ev_ebitda_detalle_familia') or '').strip()})"})
except Exception:  # noqa: BLE001
    pass
# 22/12/2026 (Guille: «limpieza de lo extraordinario, todo OK»): P/E y EV/EBITDA sin lo que pasa una sola vez (data/limpieza.py)
try:
    import pandas as pd
    from config.sectors import SECTOR_CONFIG as _SC
    from data import limpieza as _LI
    from data import paquetes_yahoo as _PQ
    from data import stockanalysis as _SAl
    if _SAl.sa_disponible():
        print("  Ganancia sin lo extraordinario (Stock Analysis, unos 12 minutos)...")
        _bien, _mal = _LI.renovar(tickers, datetime.now().date().isoformat(), dias=5)
        if _mal:
            print(f"  {len(_mal)} empresas quedaron con su dato anterior: {', '.join(_mal[:20])}")
    _filas = _limpiar(df.to_dict(orient="records"))
    _hecho = _LI.aplicar(_filas, _PQ.cargar()[0] or {}, _SC)
    df = pd.DataFrame(_filas)
    print(f"  Limpieza de lo extraordinario: {len(_hecho)} empresas")
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo aplicar la limpieza de lo extraordinario: {_ex}"})
# v1.5.127 (Guille 19/12/2026): decisiones vigentes de la revisión del control E2 («promedio» y «corregir»; las exclusiones las aplica el motor)
try:
    from data import control_e2 as _E2
    from data import paquetes_yahoo as _PQ
    _paq = _PQ.cargar()[0] or {}
    _filas = df.to_dict(orient="records")
    if _E2.aplicar(_filas, _paq):
        import pandas as pd
        df = pd.DataFrame(_filas)
except Exception as _ex:  # noqa: BLE001
    _paq = {}
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudieron aplicar las decisiones del control E2: {_ex}"})

# 23/12/2026: precio de Bitcoin y Ether para el valor estimado de MSTR y BMNR (data/valor_especial.py); si no responde, queda el guardado
try:
    from data import valor_especial as _VE
    _mon, _ve = _VE.bajar_monedas(), _VE.leer()
    if _mon and _ve:
        _ve["monedas"] = {**(_ve.get("monedas") or {}), **_mon}
        with open(_VE.RUTA, "w", encoding="utf-8") as _f:
            json.dump(_ve, _f, ensure_ascii=False, indent=1)
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo renovar el precio de Bitcoin y Ether: {_ex}"})

print("Calculando scores...")
scored = score_dataframe(df)
try:                                                         # v1.5.143: lo que esperan los analistas, contado desde el último balance de cada una
    import calcular_adelantados
    if calcular_adelantados.renovar(_limpiar(scored.replace({float("nan"): None}).to_dict(orient="records"))):
        scored = score_dataframe(scored)
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo renovar lo que esperan los analistas: {_ex}"})

# v1.5.127 (Guille 16/12/2026): lo que no cerró en el EV/EBITDA propio también va al mail («si no está el dato me tenés que avisar»).
# v1.5.127 (Guille 19/12/2026): solo de las empresas cuyo grupo de valuación usa el EV/EBITDA.
try:
    from config.sectors import SECTOR_CONFIG as _SC
    from data import control_e2 as _E2
    for _r in scored.to_dict(orient="records"):
        if not _E2.pesos(_r, _SC).get("ev_ebitda"):
            continue
        for _a in (_r.get("alertas_ev") or []):
            _alertas_cache.append({"ticker": _r.get("ticker"), "tipo": "ev_ebitda", "detalle": _a})
except Exception:  # noqa: BLE001
    pass
# v1.5.127 (Guille 19/12/2026): control E2 de los múltiplos → los casos «a revisión» van al mail (los 110 de la primera vez, Guille 19/12)
try:
    from config.sectors import SECTOR_CONFIG as _SC
    from data import control_e2 as _E2
    _casos_e2 = _E2.controlar(scored.to_dict(orient="records"), _paq, _SC)
    _alertas_cache.extend(_E2.alertas(_casos_e2))
    print(f"  Control E2: {sum(1 for c in _casos_e2 if c['resultado'] == 'a revisión')} múltiplos a revisión "
          f"({sum(1 for c in _casos_e2 if c['resultado'] == 'a revisión' and c['decision'])} con decisión vigente)")
except Exception as _ex:  # noqa: BLE001
    _alertas_cache.append({"ticker": "-", "tipo": "error", "detalle": f"no se pudo correr el control E2: {_ex}"})
# 22/12/2026 (Guille: «una sola métrica sí, pero avisame qué casos y por qué»): cada caso se avisa una sola vez
try:
    _alertas_cache.extend(_E2.una_metrica(scored.to_dict(orient="records")))
except Exception:  # noqa: BLE001
    pass
try:
    from data import alertas_datos as _AD
    _AD.escribir("cache", datetime.now().strftime("%d/%m/%Y"), _alertas_cache)
except Exception:  # noqa: BLE001
    pass

os.makedirs("data", exist_ok=True)
ahora = datetime.now()
cache = {
    "timestamp": ahora.isoformat(),
    "data": marcar_fecha_dato(_limpiar(scored.replace({float("nan"): None}).to_dict(orient="records")), ahora.date().isoformat()),
}

# v1.2.50 - Antes de reemplazar el cache bueno se controla que la descarga no haya salido rota (Yahoo o Stock Analysis caidos, cortes de
# internet): empresas con precio, cantidad de filas y de puntajes contra el cache anterior. Si no pasa, el cache bueno NO se toca.
CACHE_PATH = "data/cache_datos.json"
anterior = None
if os.path.exists(CACHE_PATH):
    try:
        with open(CACHE_PATH, encoding="utf-8") as f:
            anterior = json.load(f).get("data")
    except Exception:
        anterior = None          # el cache actual esta roto: no hay con que comparar, pero igual se exige lo minimo
ok, problemas = validar_cache(cache["data"], anterior, tickers)
if not ok and "--forzar" not in sys.argv:
    rechazado = "data/cache_rechazado.json"
    try:
        guardar_seguro(cache, rechazado)
    except Exception:
        rechazado = None
    print()
    print("=" * 40)
    print("  ATENCION: la descarga salio incompleta, NO se reemplazo el cache")
    for pr in problemas:
        print(f"   - {pr}")
    print("  El cache anterior sigue intacto (data/cache_datos.json).")
    if rechazado:
        print(f"  Lo descargado se guardo aparte en {rechazado} por si queres revisarlo.")
    print("  Proba de nuevo en un rato. Si queres guardarlo igual: python generar_cache.py --forzar")
    print("=" * 40)
    input("\nPresioná Enter para cerrar...")
    sys.exit(1)

guardar_seguro(cache, CACHE_PATH)      # escribe a un temporal, lo relee y recien ahi reemplaza el archivo bueno
# v1.5.48: archivo histórico propio: foto del mes (precio, múltiplos, score, categoría y la calidad del Análisis Fundamental)
try:
    from data import historico as _hist
    from data import analisis_fundamental as _AFh
    _af = _AFh.cargar()[0] or {}
    _n_foto = _hist.foto_mensual("empresas", {r["ticker"]: r for r in cache.get("data", [])}, _hist.CAMPOS_FOTO_EMPRESA,
                                 extra={t: {"calidad_af": a.get("calidad"), "fecha_af": a.get("fecha")} for t, a in _af.items() if isinstance(a, dict) and a.get("calidad")})
    print(f"  Archivo histórico: foto del mes guardada ({_n_foto} empresas) en data/historico/fotos/")
except Exception as _e:  # noqa: BLE001
    print(f"  (No se pudo guardar la foto del mes en el archivo histórico: {_e})")
try:
    os.remove("data/cache_parcial.json")   # v1.5.43: la corrida terminó bien, el avance parcial ya no hace falta
except OSError:
    pass

# v1.2.11 - Historial: copia con fecha para poder comparar como cambian los datos entre actualizaciones (solo si el cache paso los controles)
copia = None
try:
    os.makedirs("data/historial", exist_ok=True)
    copia = f"data/historial/cache_{datetime.now():%Y-%m-%d}.json"
    guardar_seguro(cache, copia)
except Exception as e:
    print(f"  (No se pudo guardar la copia del historial: {e})")
    copia = None

# v1.2.13 - Resumen de que fuente aporto cada dato (se guarda tambien en resultados_cache.txt)
resumen = resumen_fuentes(scored, STOCK_ANALYSIS_MODO)
try:
    with open("resultados_cache.txt", "w", encoding="utf-8") as f:
        f.write(resumen)
except Exception:
    pass
print()
print(resumen)

print()
print("=" * 40)
print(f"  LISTO! {len(scored)} tickers descargados")
print("  Archivo: data/cache_datos.json")
if copia:
    print(f"  Copia para el historial: {copia}")
print("  Subilo a GitHub en la carpeta data/ (incluida la carpeta historial/)")
try:
    from config.ajustes import proxima_actualizacion
    _prox = proxima_actualizacion()
    if _prox:
        print(f"  Proxima actualizacion completa sugerida: {_prox:%d/%m/%Y} (despues de la temporada de resultados)")
except Exception:
    pass
print("  Mandame resultados_cache.txt (el resumen de fuentes)")
print("=" * 40)
input("\nPresioná Enter para cerrar...")
