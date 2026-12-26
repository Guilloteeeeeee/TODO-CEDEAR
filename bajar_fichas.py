"""
Baja de Yahoo Finance los datos de la ficha de cada empresa y los guarda en data/fichas.json (v1.2.47).

Para cada una de las empresas del cache pide a Yahoo: descripcion del negocio, CEO, sitio web, empleados, mercado donde cotiza, sector e industria
(en ingles, solo para comparar), valor de empresa, acciones en circulacion, ingresos de los ultimos 12 meses y crecimiento (ultimo trimestre y
promedio anual de 3 años, si hay datos). La descripcion se traduce al castellano con el traductor gratuito de Google (paquete deep-translator);
es traduccion automatica y puede tener errores: el original en ingles queda guardado en el mismo archivo. Si el traductor no esta o falla, queda
solo el original y la pagina lo muestra en ingles avisando.

Uso:  python bajar_fichas.py        (o doble clic en bajar_fichas.bat). Tarda unos minutos (una consulta por empresa, con pausas para que Yahoo no frene).
Si se corta o Yahoo frena, se puede correr de nuevo: lo que ya se bajo se conserva y solo se bajan las que faltan o tienen mas de 25 dias.
Despues subir data/fichas.json a GitHub junto con el cache. Escribe tambien resultados_fichas.txt (resumen y avisos); mandamelo si algo no cierra.
"""
import datetime as _dt
import json
import os
import re
import sys
import time
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config.mercados import ADR, NO_ADR, mercado_texto  # noqa: E402

SALIDA = os.path.join(AQUI, "data", "fichas.json")
PAUSA = 0.6
FRESCA_DIAS = 25
HONORIFICOS = re.compile(r"^(mr|mrs|ms|miss|dr|prof|sir|dame)\.?\s+", re.I)


def _num(x):
    try:
        v = float(x)
        return v if v == v and abs(v) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _ceo(info):
    for o in info.get("companyOfficers") or []:
        t = str(o.get("title") or "").lower()
        if "chief executive" in t or re.search(r"\bceo\b", t):
            n = HONORIFICOS.sub("", str(o.get("name") or "").strip())
            if n:
                return n
    return None


def _cagr(df, fila, años=3):
    """Crecimiento anual compuesto de una fila de un estado anual de yfinance (columnas = ejercicios, de la mas nueva a la mas vieja)."""
    try:
        if df is None or fila not in df.index:
            return None
        v = [_num(x) for x in df.loc[fila].tolist()]
        if len(v) <= años or v[0] is None or v[años] is None or v[0] <= 0 or v[años] <= 0:
            return None
        return (v[0] / v[años]) ** (1.0 / años) - 1
    except Exception:  # noqa: BLE001
        return None


ULTIMO_ERROR = [""]


def _traducir(texto):
    """Traduccion al castellano sin instalar nada (data/traduccion.py: Google gratuito, luego MyMemory, luego deep-translator si esta). None si ninguno pudo
    (el motivo queda en ULTIMO_ERROR)."""
    from data import traduccion
    es = traduccion.traducir(texto)
    if not es:
        ULTIMO_ERROR[0] = traduccion.ULTIMO_ERROR[0] or "no se pudo traducir"
    return es


def bajar_una(t):
    from data import bolsas
    tk = bolsas.Ticker(t)
    info = tk.info or {}
    if not info or not (info.get("longBusinessSummary") or info.get("longName") or info.get("shortName")):
        return None
    d = {
        "descripcion_en": (info.get("longBusinessSummary") or "").strip() or None,
        "ceo": _ceo(info), "web": info.get("website"), "empleados": info.get("fullTimeEmployees"),
        "ciudad": info.get("city"), "region": info.get("state"), "pais": info.get("country"),
        "mercado_cod": info.get("exchange"), "mercado_nombre": info.get("fullExchangeName"),
        "sector_yahoo": info.get("sector"), "industria_yahoo": info.get("industry"),
        "ev": _num(info.get("enterpriseValue")), "acciones": _num(info.get("sharesOutstanding")),
        "mes_cierre_fiscal": _mes_cierre(info.get("lastFiscalYearEnd")),      # v1.5.49: para ubicar el precio al cierre de cada año fiscal
        "ingresos_ttm": _num(info.get("totalRevenue")),
        "crec_ingresos_trim": _num(info.get("revenueGrowth")), "crec_ganancias_trim": _num(info.get("earningsGrowth")), "beta": _num(info.get("beta")),
    }
    try:
        est = tk.income_stmt
        d["cagr_ingresos_3a"] = _cagr(est, "Total Revenue")
        d["cagr_eps_3a"] = _cagr(est, "Diluted EPS")
        if d.get("mes_cierre_fiscal") is None:
            # v1.5.90: Yahoo dejó de dar lastFiscalYearEnd (las 323 fichas del 24/11/2026 vinieron sin el mes): se toma de la fecha de
            # cierre del último balance anual (las columnas del estado de resultados son las fechas de cierre de cada ejercicio)
            d["mes_cierre_fiscal"] = _mes_de_columnas(getattr(est, "columns", None))
    except Exception:  # noqa: BLE001
        pass
    return {k: v for k, v in d.items() if v not in (None, "")}


def main():
    cache = json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]
    tickers = sorted(r["ticker"] for r in cache)
    pais_cache = {r["ticker"]: r.get("pais") for r in cache}
    previo, f_archivo = {}, ""
    if os.path.exists(SALIDA):
        try:
            _j = json.load(open(SALIDA, encoding="utf-8"))
            previo, f_archivo = _j.get("datos", {}), "-".join(reversed(str(_j.get("fecha") or "").split("/")))
        except Exception:  # noqa: BLE001
            previo = {}
    # 24/12/2026 (error corregido): una ficha completa no se volvía a bajar nunca más (el CEO, los empleados y las acciones quedaban los del
    # primer día). Ahora se saltean solo las bajadas en los últimos FRESCA_DIAS días.
    hoy = _dt.date.today()

    def fresca(f):
        try:
            return (hoy - _dt.date.fromisoformat(str(f.get("act") or f_archivo)[:10])).days < FRESCA_DIAS
        except ValueError:
            return False
    datos = dict(previo)
    avisos, ok = [], 0
    traductor = True
    print(f"Bajando la ficha de {len(tickers)} empresas (una por una, con pausa)...")
    for i, t in enumerate(tickers, 1):
        if datos.get(t, {}).get("descripcion_en") and datos.get(t, {}).get("mercado_cod") and fresca(datos[t]):
            ok += 1
            if traductor and not datos[t].get("descripcion_es"):      # v1.2.55: completa pero sin traducir -> solo se traduce (no se vuelve a bajar de Yahoo)
                es = _traducir(datos[t]["descripcion_en"])
                if es:
                    datos[t]["descripcion_es"] = es
                    print(f"  {i:3d}/{len(tickers)} {t:6} traducida")
                else:
                    avisos.append(f"{t}: no se pudo traducir la descripcion ({ULTIMO_ERROR[0] or 'sin detalle'})")
                    print(f"  {i:3d}/{len(tickers)} {t:6} NO se pudo traducir: {ULTIMO_ERROR[0]}")
            continue                      # ya estaba completa (corrida anterior)
        try:
            d = bajar_una(t)
        except Exception as e:  # noqa: BLE001
            d = None
            avisos.append(f"{t}: Yahoo no respondio ({type(e).__name__})")
        if not d:
            avisos.append(f"{t}: sin datos de Yahoo")
            time.sleep(PAUSA)
            continue
        if traductor and d.get("descripcion_en") and not datos.get(t, {}).get("descripcion_es"):
            es = _traducir(d["descripcion_en"])
            if es:
                d["descripcion_es"] = es
            else:
                avisos.append(f"{t}: no se pudo traducir la descripcion ({ULTIMO_ERROR[0] or 'sin detalle'})")
        datos[t] = {**datos.get(t, {}), **d, "act": hoy.isoformat()}
        ok += 1
        print(f"  {i:3d}/{len(tickers)} {t:6} ok  {datos[t].get('mercado_cod', '?'):4} {(datos[t].get('ceo') or '—')[:28]}")
        if i % 10 == 0:                      # guarda de a poco, por si se corta
            _guardar(datos)
        time.sleep(PAUSA)
    _guardar(datos)
    # v1.5.48: archivo histórico propio: foto del mes de la ficha (CEO, empleados, acciones, valor de empresa…)
    try:
        from data import historico as hist
        print(f"Archivo histórico: foto del mes de {hist.foto_mensual('fichas', datos, hist.CAMPOS_FOTO_FICHA)} fichas en data/historico/fotos/")
    except Exception as ex:  # noqa: BLE001
        print(f"(No se pudo guardar la foto del mes en el archivo histórico: {ex})")
    # Controles de coherencia (no cambian nada: solo avisan)
    for t in tickers:
        f = datos.get(t) or {}
        m = mercado_texto(f.get("mercado_cod")) or mercado_texto(f.get("mercado_nombre"))
        pais = f.get("pais") or pais_cache.get(t)
        if m in ("NYSE", "Nasdaq") and pais and pais != "United States" and t not in ADR and t not in NO_ADR:
            avisos.append(f"{t}: empresa de {pais} que cotiza en {m} y NO esta en la lista de ADR (config/mercados.py): revisar si es ADR")
        if t in ADR and pais == "United States":
            avisos.append(f"{t}: figura como ADR pero Yahoo dice que es de Estados Unidos: revisar")
        if t in ADR and f and not m:
            avisos.append(f"{t}: figura como ADR y Yahoo no informo el mercado")
    faltan = [t for t in tickers if not datos.get(t, {}).get("descripcion_en")]
    texto = [f"Fichas bajadas: {ok} de {len(tickers)}. Sin descripcion: {len(faltan)} {faltan[:30]}", ""] + [f"- {a}" for a in avisos]
    print("\n" + "\n".join(texto))
    with open(os.path.join(AQUI, "resultados_fichas.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(texto) + "\n")
    print("\nListo. Se guardo data/fichas.json (subilo a GitHub) y resultados_fichas.txt")


def _mes_cierre(epoch):
    """Mes (1-12) del cierre del año fiscal, a partir de la fecha que da Yahoo (segundos desde 1970), o None."""
    try:
        from datetime import datetime as _dt, timezone as _tz
        return _dt.fromtimestamp(int(epoch), tz=_tz.utc).month
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _mes_de_columnas(columnas):
    """Mes (1-12) de la fecha más nueva entre las columnas de un estado anual de yfinance (fechas de cierre de cada ejercicio), o None."""
    try:
        fechas = [c for c in (columnas if columnas is not None else []) if hasattr(c, "month")]
        return max(fechas).month if fechas else None
    except (TypeError, ValueError):
        return None


def _guardar(datos):
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"fecha": datetime.now().strftime("%d/%m/%Y"), "datos": datos}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
