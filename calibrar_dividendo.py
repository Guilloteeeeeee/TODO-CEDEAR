"""
v1.5.58 (Guille, 10/11/2026: «correría el histórico, los analistas en la app real y hacemos una nueva comparación con Simply Safe Dividends»):
calcula el Score de Seguridad del Dividendo (scoring/dividendo.py, método v0.2) de las empresas que Guille comparó con SSD y escribe la comparación.

Usa lo que ya está en la carpeta del proyecto:
- data/cache_datos.json y data/paquetes_yahoo.json (los .bat de siempre);
- data/historico/dividendos.json (bajar_historico.bat: toda la historia de dividendos) y data/historico/estados.json (con los años viejos
  que suma bajar_sec.bat);
- y baja en el momento, de Yahoo, la estimación de ganancia de los analistas para este año y el próximo (se guarda en
  data/estimaciones_analistas.json).
No cambia el cache, los puntajes ni la pantalla.

Uso (desde la carpeta del proyecto, DESPUÉS de bajar_historico.bat y bajar_sec.bat):
    python calibrar_dividendo.py            (las empresas comparadas con SSD)
    python calibrar_dividendo.py --todas    (además, el score de todas las empresas de la app, en el .json)
Resultado: resultados_calibracion_dividendo.txt y data/calibracion_dividendo.json (mandámelos los dos).
"""
import datetime as dt
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from data import historico as H  # noqa: E402
from data import paquetes_yahoo as PY  # noqa: E402
from data import score_dividendo as SDV  # noqa: E402
from scoring import dividendo as SD  # noqa: E402

# Scores de Simply Safe Dividends que pasó Guille el 10/11/2026 (VALE: sin score en SSD).
SSD = {"KO": 80, "PG": 90, "JNJ": 99, "PEP": 80, "MCD": 77, "ADP": 90, "TXN": 80, "ABBV": 80, "MO": 60, "VZ": 70, "T": 70, "PFE": 50,
       "MMM": 60, "CVX": 90, "XOM": 80, "F": 40, "NEE": 80, "O": 80, "PLD": 61, "WELL": 80, "JPM": 70, "VALE": None,
       "NGG": 45, "LYG": None, "NOK": None, "ABEV": None,     # v1.5.68: las de afuera que pasó Guille el 11/11/2026 (sin score en SSD = None)
       # tercera tanda de Guille (11/11/2026): 14 de afuera y 9 de EE.UU.
       "PM": 70, "PHG": 73, "UL": 60, "SHEL": 60, "TTE": 50, "BP": 50, "DEO": 80, "NVS": 61, "AZN": 70, "GSK": 70, "BHP": 40, "RIO": 40,
       "TSM": 70, "TM": 50, "BMY": 70, "MRK": 90, "IBM": 65, "CSCO": 91, "CL": 90, "KMB": 70, "HD": 80, "CAT": 93, "LMT": 80, "CEG": 60, "VST": 60,
       # cuarta tanda (Guille, 11/11/2026): pares de EE.UU. de las de afuera, para ver si SSD castiga por ser extranjera
       "COP": 61, "OXY": 60, "LLY": 96, "AMGN": 74, "GILD": 70, "ABT": 90, "MDLZ": 66, "HSY": 80, "FCX": 50, "NEM": 50,
       "SCCO": 24, "NUE": 90, "GM": 60, "AVGO": 67, "QCOM": 80, "AMAT": 86, "KLAC": 71}
FECHA_SSD = "10/11/2026 (desde National Grid: 11/11/2026)"
# v1.5.81: lista completa de SSD que pasó Guille el 21/11/2026 (data/referencias/ssd_2026-11-21.json): manda sobre lo de arriba.
# Las «sin calificar» (UR) quedan sin score de SSD; las que no pagan (NP) y las marcadas «a confirmar» no se comparan.
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "referencias", "ssd_2026-11-21.json"), encoding="utf-8") as _f:
        _lista = json.load(_f)
    for _t, _v in _lista["scores"].items():
        if _t in _lista.get("a_confirmar", {}) or _v == "NP":
            continue
        SSD[_t] = _v if isinstance(_v, int) else None
    FECHA_SSD = "21/11/2026 (lista completa)"
except (OSError, ValueError, KeyError):
    pass
TOPE_S = 30


def _celda(df, fila, col):
    """Un número de una tabla de pronósticos de Yahoo o None."""
    try:
        v = float(df.loc[{str(i): i for i in df.index}[fila], col])
        return round(v, 5) if v == v else None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _dos_cuentas(tk, df):
    """27/12/2026: Yahoo publica dos pronósticos, el contable (la ganancia que la empresa informa) y el ajustado (sin el pago en acciones ni lo de una
    sola vez). Compararlos mezclados con la ganancia de la app hacía creer que los analistas exageran o que se contradicen (Pepsi, Medtronic).
    -> {"contable": {anterior, actual, proximo, analistas}, "ajustado": {…}, "cierre": fecha en que termina el ejercicio en curso}, lo que se pueda (una
    versión vieja de yfinance no los distingue)."""
    r = {}
    m = str(df["methodology"].dropna().iloc[0]) if "methodology" in df and len(df["methodology"].dropna()) else None
    for nombre, metodo in (("contable", "gaap"), ("ajustado", "normalized")):
        x = df if m == metodo else tk.get_earnings_estimate(methodology=metodo) if m else None
        if x is None or x.empty or "avg" not in x:
            continue
        v = {"anterior": _celda(x, "0y", "yearAgoEps"), "actual": _celda(x, "0y", "avg"), "proximo": _celda(x, "+1y", "avg"), "analistas": _celda(x, "+1y", "numberOfAnalysts")}
        if v["proximo"] is not None:
            r[nombre] = {k: int(z) if k == "analistas" else z for k, z in v.items() if z is not None}
    if r.get("ajustado") and r["ajustado"] == r.get("contable"):      # Yahoo no tiene el ajustado y repite el contable (Toyota): es una sola cuenta
        r.pop("ajustado")
    for nombre, metodo in (("contable", "gaap"), ("ajustado", "normalized")):      # lo que ya informó en los últimos trimestres, con cada cuenta: los 12 meses exactos
        try:
            h = tk.get_earnings_history(methodology=metodo) if nombre in r else None
            q = {str(i)[:10]: float(z) for i, z in h["epsActual"].dropna().items()} if h is not None and not h.empty and "epsActual" in h else {}
            if q:
                r[nombre]["informados"] = q
        except Exception:  # noqa: BLE001 — sin los trimestres la cuenta se hace por el tiempo
            pass
    crudo = getattr(getattr(tk, "_analysis", None), "_earnings_trend", None)
    crudo = crudo.get(None) if isinstance(crudo, dict) and None in crudo else crudo
    crudo = crudo.get("trend") if isinstance(crudo, dict) else crudo
    r["cierre"] = next((str(z["endDate"])[:10] for z in crudo or [] if z.get("period") == "0y" and z.get("endDate")), None)
    return {k: v for k, v in r.items() if v}


def estimacion_yahoo(ticker, tk=None):
    """{"actual": EPS estimado del año en curso, "proximo": del año próximo, "analistas": n, "fecha"} (Yahoo, promedio de analistas) o None.

    26/12/2026 (Guille: «tenés que bajar los pronósticos de las 348, sí»): además guarda lo que hace falta para tamizar a los analistas:
    "anterior" (la ganancia del último año cerrado, con la misma cuenta que usan ellos), "bajo" y "alto" (el más pesimista y el
    más optimista del año próximo), "hace_90" (qué esperaban hace 90 días para los dos años), "ventas" (las del último año y las esperadas), "moneda" y,
    desde el 27/12/2026, los dos pronósticos por separado y el cierre del ejercicio (_dos_cuentas).
    No entra en ningún puntaje: el Score de Seguridad del Dividendo sigue usando "actual", "proximo" y "analistas"."""
    from data import bolsas
    tk = tk or bolsas.Ticker(ticker)
    df = tk.earnings_estimate
    if df is None or df.empty or "avg" not in df:
        return None
    a, p, n = _celda(df, "0y", "avg"), _celda(df, "+1y", "avg"), _celda(df, "+1y", "numberOfAnalysts")
    if a is None or p is None:
        return None
    r = {"actual": a, "proximo": p, "analistas": int(n) if n is not None else None, "fecha": dt.date.today().isoformat()}
    mas = {"anterior": _celda(df, "0y", "yearAgoEps"), "bajo": _celda(df, "+1y", "low"), "alto": _celda(df, "+1y", "high")}
    try:
        t, v = tk.eps_trend, tk.revenue_estimate
        mas["hace_90"] = {"actual": _celda(t, "0y", "90daysAgo"), "proximo": _celda(t, "+1y", "90daysAgo")}
        mas["ventas"] = {"anterior": _celda(v, "0y", "yearAgoRevenue"), "actual": _celda(v, "0y", "avg"), "proximo": _celda(v, "+1y", "avg")}
        mas["moneda"] = str(df["currency"].dropna().iloc[0]) if "currency" in df and len(df["currency"].dropna()) else None
    except Exception:  # noqa: BLE001 — lo de más no puede hacer perder el pronóstico
        pass
    try:
        mas.update(_dos_cuentas(tk, df))
    except Exception:  # noqa: BLE001
        pass
    for k, x in mas.items():
        x = {q: z for q, z in x.items() if z is not None} if isinstance(x, dict) else x
        if x not in (None, {}):
            r[k] = x
    return r


POCOS_ANALISTAS = 8


def _origen(ticker, tengo):
    """27/12/2026 (Guille: «¿los conseguimos en todas?»): el certificado de Nueva York suele tener 1 o 2 analistas y la acción, en su bolsa, 10 o 30 (HSBC: 2 y 13).
    Con menos de POCOS_ANALISTAS se baja también el pronóstico de la bolsa de origen. No entra en ningún puntaje: lo usa la segunda opinión (data/adelantado.py)."""
    import yfinance as yf
    from data import adelantado as AD
    y = AD.bolsa_de_origen(ticker)
    if not y or (tengo or 0) >= POCOS_ANALISTAS:
        return None
    r = estimacion_yahoo(ticker, tk=yf.Ticker(y))
    return {"simbolo": y, **{k: v for k, v in r.items() if k != "fecha"}} if r else None


def _estimaciones(tickers):
    from data.fetcher import _con_tope
    ruta = os.path.join(AQUI, "data", "estimaciones_analistas.json")
    try:
        guard = json.load(open(ruta, encoding="utf-8")).get("datos", {})
    except Exception:  # noqa: BLE001
        guard = {}
    out, fallas = {}, []
    for i, t in enumerate(tickers, 1):
        try:
            termino, r = _con_tope(estimacion_yahoo, (t,), TOPE_S)
        except Exception:  # noqa: BLE001
            termino, r = True, None
        if termino and r:
            try:
                bien, o = _con_tope(_origen, (t, r.get("analistas")), TOPE_S)
            except Exception:  # noqa: BLE001 — lo de más no puede hacer perder el pronóstico
                bien, o = True, None
            if bien and o:
                r["origen"] = o
            out[t] = r
            print(f"  {i:3d}/{len(tickers)} {t:6} estimación: {r['actual']:.2f} → {r['proximo']:.2f}")
        else:
            if guard.get(t):
                out[t] = guard[t]
            fallas.append(t)
            print(f"  {i:3d}/{len(tickers)} {t:6} sin estimación de analistas" + (" (uso la guardada)" if guard.get(t) else ""))
        time.sleep(0.5)
    json.dump({"fecha": dt.date.today().isoformat(), "datos": {**guard, **out}}, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    return out, fallas


def _spearman(xs, ys):
    def rango(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r, i = [0.0] * len(v), 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    a, b = rango(xs), rango(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / den if den else None


def _cat_n(s):
    """Categoría de nuestro score (Guille 07/12/2026): 0-19, 20-39, 40-59, 60-79, 80-100."""
    return 0 if s <= 19 else 1 if s <= 39 else 2 if s <= 59 else 3 if s <= 79 else 4


def _cat_ssd_n(s):
    """Categoría de Simply Safe Dividends, con sus propios bordes (0-20, 21-40, 41-60, 61-80, 81-100)."""
    return 0 if s <= 20 else 1 if s <= 40 else 2 if s <= 60 else 3 if s <= 80 else 4


def calcular_todo(tickers, cache, paquetes, archivo, splits, divs, precios, estimaciones, locales=None, monedas=None):
    from data import moneda_dividendo as MD
    from data import limpieza as LI
    if locales is None:
        locales = H.leer("dividendos_locales.json", {}).get("datos", {})
    if monedas is None:
        monedas = H.leer("monedas.json", {})
    try:
        fichas = json.load(open(os.path.join(AQUI, "data", "fichas.json"), encoding="utf-8")).get("datos", {})
    except (OSError, ValueError):
        fichas = {}
    try:
        cet1 = json.load(open(os.path.join(AQUI, "data", "cet1_bancos.json"), encoding="utf-8")).get("datos", {})
    except (OSError, ValueError):
        cet1 = {}
    try:
        solv = json.load(open(os.path.join(AQUI, "data", "solvencia_aseguradoras.json"), encoding="utf-8")).get("datos", {})
    except (OSError, ValueError):
        solv = {}
    res = {}
    for t in tickers:
        row = cache.get(t)
        if not row:
            continue
        est = H.estados_completos(t, (paquetes.get(t) or {}).get("estados"), archivo=archivo, splits=splits.get(t, []), max_anios=13)
        fam_e = (((paquetes.get(t) or {}).get("estados") or {}).get("fuentes") or {}).get("familia_ebitda")
        if fam_e and est:                                 # v1.5.127 (Guille 19/12, B1): el score usa la familia de la valuación
            est = dict(est, familia_ebitda=fam_e)
        hoy = None
        act = (precios.get(t) or {}).get("act")
        if act:
            try:
                hoy = dt.date.fromisoformat(act)
            except ValueError:
                hoy = None
        # v1.5.69: el recorte se busca en la moneda en que la empresa fija su dividendo (data/moneda_dividendo.py)
        hist, fuente = MD.historial(t, row.get("moneda_estados"), divs.get(t), pais=row.get("pais"), hoy=hoy,
                                    sigue_pagando=bool((row.get("annual_dividend") or 0) > 0), locales=locales, monedas=monedas, precios=precios)
        ent = SD.entrada(row, est, hist, estimaciones.get(t), dividendo_variable=(fuente == "variable"))
        ent["hoy"] = hoy                     # v1.5.62: vigencia de la estimación de analistas contra la fecha de los datos
        r = SD.calcular(ent)
        fy = [a for a in ((est or {}).get("resultados") or {}).get("anios", []) if isinstance(a, int)]
        r["anios_estados"] = f"{min(fy)}–{max(fy)}" if fy else "sin estados"
        # v1.5.76: gasto por intereses contra intereses pagados del último año fiscal (para encontrar líneas deformadas, como NextEra)
        r["intereses_fy"] = comparar_intereses(est)
        r["historial"] = {k: v for k, v in (hist or {}).items() if k != "tasa"} if hist else None
        r["fuente_historial"] = fuente
        # score nuevo de Guille (v1, scoring/dividendo_v1.py), en paralelo: misma entrada más lo que pide el documento
        try:
            from scoring import dividendo_v1 as V1
            e1 = dict(ent, grupo=SD.grupo_de(row) if hasattr(SD, "grupo_de") else ent.get("grupo"), rend=ent.get("dy"),
                      mes_cierre=(fichas.get(t) or {}).get("mes_cierre_fiscal"), cet1=(cet1.get(t) or {}).get("cet1"),
                      cet1_requisito=(cet1.get(t) or {}).get("requisito"), fuente_historial=fuente,
                      intereses_manual=V1.intereses_manual(t), financiera_propia=V1.financiera_propia(t), ventas_comparables=V1.ventas_comparables(t), ffo_deuda_sp=V1.ffo_deuda_sp(t), solvencia=(solv.get(t) or {}).get("solvencia"),
                      solvencia_requisito=(solv.get(t) or {}).get("requisito"))
            # v1.5.72 (Guille 17/11/2026: «nada de FFO provisorio, carguemos el AFFO y usémoslo»): solo AFFO cargado y vigente
            f = SD.ffo_vigente(ent)
            if f and (f.get("affo_payout_12m") or f.get("affo_12m")):
                e1["affo"], e1["affo_payout"], e1["affo_nombre"] = f.get("affo_12m"), f.get("affo_payout_12m"), f.get("affo_medida") or "AFFO"
            elif f and f.get("usar_ffo_como_affo") and f.get("ffo_12m"):
                # v1.5.75 (Guille 17/11/2026: «WELL con FFO, pero no aclares»): la empresa no publica AFFO; se usa su FFO normalizado de 12 meses
                # en el lugar del AFFO, sin aclaración en lo que se muestre
                e1["affo"], e1["affo_nombre"], e1["affo_es_ffo"] = f["ffo_12m"], "AFFO", True
            r["v1"] = V1.calcular(e1, version=3)        # versión 3 (guardada para comparar; v1.5.118)
            # v1.5.91: versión 2 (el Word puro con lo definido el 16/11), con la misma entrada, para la auditoría de Guille
            r["v2"] = V1.calcular(e1, version=2)
            # v1.5.118: versión 4.0 del Método final (Guille 07/12/2026), el cálculo principal
            e4 = dict(e1, **extras_v4(t, row, divs, precios, monedas, hist))
            r["v4"] = V1.calcular(e4)
            # Guille 22/12/2026: la limpieza de lo extraordinario entra en el dividendo solo si cambia la categoría de la empresa (Vodafone)
            # REIT: no (su ganancia no mide la caja, por la depreciación de los edificios; ya se miden con FFO y AFFO)
            es_reit = "REITs" in (row.get("grupo_valuacion"), row.get("sector"))
            est_l, tocados = (est, []) if es_reit else LI.estados_limpios(t, est)
            if tocados:
                ent_l = SD.entrada(row, est_l, hist, estimaciones.get(t), dividendo_variable=(fuente == "variable"))
                v4l = V1.calcular(dict(e4, **{k: v for k, v in ent_l.items() if v != ent.get(k)}))
                if v4l.get("score") is not None and r["v4"].get("score") is not None and v4l.get("categoria") != r["v4"].get("categoria"):
                    v4l.setdefault("notas", []).append(f"ganancia sin lo extraordinario ({', '.join(tocados)}): sin limpiar daba {r['v4']['score']}")
                    v4l["sin_limpiar"] = r["v4"]["score"]
                    r["v4"] = v4l
        except Exception as ex:  # noqa: BLE001
            r["v1"] = {"score": None, "error": f"{type(ex).__name__}: {ex}"}
        res[t] = r
    return res


def extras_v4(t, row, divs, precios, monedas, hist):
    """v1.5.118: lo que la versión 4.0 suma a la entrada de la versión 3: industria (bloque de ciclo), registro de correcciones, tipos de
    cambio actuales, moneda del dividendo y la mediana de 5 años del rendimiento (aviso de trampa: 60 fines de mes, Guille 07/12/2026)."""
    from data import moneda_dividendo as MD, registro_dividendos as RD
    from data.damodaran_mapa import MAPA
    usd_por = {}
    for m, x in ((monedas or {}).get("monedas") or {}).items():
        ser = x.get("usd_por_unidad") or {}
        if ser:
            usd_por[m] = float(ser[max(ser)])
    return {"industria": MAPA.get(t), "registro": RD.cargar(), "usd_por": usd_por,
            "moneda_dividendo": MD.moneda(t, row.get("moneda_estados"), row.get("pais")),
            "rend_mediana_5a": rend_mediana_5a(RD.corregir_pagos(t, divs.get(t), "dolares"), (precios.get(t) or {}).get("m"),
                                               (hist or {}).get("frecuencia"))}


def rend_mediana_5a(pagos, meses, frec):
    """Mediana de los últimos 60 fines de mes del rendimiento = dividendo regular de 12 meses ÷ precio de ese mes (en dólares, la serie
    del ADR o de la acción en EE.UU.; los extraordinarios afuera con la misma regla del historial). None con menos de 60 meses."""
    from statistics import median
    if not pagos or not meses or not frec:
        return None
    ks = sorted(k for k, v in meses.items() if v)[-61:-1] if len(meses) > 60 else []
    if len(ks) < 60:
        return None
    out = []
    for k in ks:
        y, m = int(k[:4]), int(k[5:7])
        fin = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        ult = [(str(f)[:10], float(v)) for f, v in pagos if v and 0 <= (fin - dt.date.fromisoformat(str(f)[:10])).days < 365]
        for p in SD._sobrantes(ult, frec):
            ult.remove(p)
        out.append(sum(v for _, v in ult) / meses[k])
    return median(out)


def alertas_v4(res, ruta=None):
    """v1.5.118 (Método final 4.0, sección 6.2; Guille 07/12/2026: «archivo de alertas ahora»): junta las alertas privadas de la versión 4.0
    en data/alertas_dividendo.json (primero las que pueden cambiar la categoría) y devuelve el resumen para el informe."""
    todas = [a for t in sorted(res) for a in ((res[t].get("v4") or {}).get("alertas") or [])]
    graves = [a for a in todas if a.get("puede_cambiar_categoria")]
    resto = [a for a in todas if not a.get("puede_cambiar_categoria")]
    ruta = ruta or os.path.join(AQUI, "data", "alertas_dividendo.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"fecha": dt.date.today().isoformat(), "pueden_cambiar_la_categoria": graves, "resto": resto}, f, ensure_ascii=False, indent=1)
    from collections import Counter
    lin = [f"ALERTAS PRIVADAS DE LA VERSIÓN 4.0 ({len(todas)}; detalle en data/alertas_dividendo.json)", "Pueden cambiar la categoría:"]
    lin += [f"  {a['ticker']:7} {a['detalle']}" for a in graves] or ["  ninguna"]
    lin += ["Menores (agrupadas):"] + [f"  {c}: {n}" for c, n in Counter(a["codigo"] for a in resto).most_common()] + [""]
    return lin


DIF_INTERESES = 0.30      # v1.5.76: diferencia entre gasto e intereses pagados que se lista para revisar


def comparar_intereses(est):
    """{"anio", "gasto", "pagados"} del último año fiscal con los dos datos, o None."""
    r = (est or {}).get("resultados") or {}
    f = (est or {}).get("flujo") or {}

    def fila(parte, nombre):
        for x in parte.get("filas", []):
            if x[0] == nombre:
                return dict(zip(parte.get("anios", []), x[1]))
        return {}
    g, p = fila(r, "Gasto por intereses"), fila(f, "Intereses pagados")
    for a in sorted((a for a in g if isinstance(a, int)), reverse=True):
        if g.get(a) is not None and p.get(a) is not None:
            return {"anio": a, "gasto": abs(g[a]), "pagados": abs(p[a])}
    return None


def listado_intereses(res):
    """Líneas del informe: empresas cuyo gasto por intereses difiere más de DIF_INTERESES de los intereses pagados del mismo año."""
    filas = []
    for t, r in sorted(res.items()):
        c = r.get("intereses_fy")
        if c and c["pagados"] > 0 and abs(c["gasto"] - c["pagados"]) / c["pagados"] > DIF_INTERESES:
            filas.append(f"  {t:7} {c['anio']}: gasto {c['gasto'] / 1e6:,.0f} millones · pagados {c['pagados'] / 1e6:,.0f} millones "
                         f"({(c['gasto'] / c['pagados'] - 1) * 100:+.0f} %)")
    con = sum(1 for r in res.values() if r.get("intereses_fy"))
    if not con:
        return ["INTERESES: todavía no hay intereses pagados de Yahoo (corré bajar_paquetes_yahoo.bat).", ""]
    return ([f"INTERESES: gasto contra pagados del mismo año ({con} empresas con los dos datos). Diferencias de más de "
             f"{DIF_INTERESES * 100:.0f} % (revisar si es una línea deformada, como NextEra):"] + (filas or ["  ninguna"]) + [""])


def score_para_la_app(cache, paquetes, archivo, splits, divs, precios, ruta=None):
    """v1.5.119 (Guille, 08/12/2026): el score que ve la app. Versión 4.0 de TODAS las empresas que pagan dividendo, con las estimaciones de
    analistas guardadas por bajar_estimaciones.bat (data/estimaciones_analistas.json, con su moneda reconocida), en data/score_dividendo.json."""
    pagan = [t for t, x in cache.items() if (x.get("annual_dividend") or 0) > 0]
    try:
        estim = json.load(open(os.path.join(AQUI, "data", "estimaciones_analistas.json"), encoding="utf-8")).get("datos", {})
    except (OSError, ValueError):
        estim = {}
    res = calcular_todo(pagan, cache, paquetes, archivo, splits, divs, precios, estim)
    c = SDV.escribir(res, dt.datetime.now().strftime("%d/%m/%Y"), ruta)
    d = c["datos"]
    con = sum(1 for x in d.values() if x["clasificable"])
    por_cat = {n: sum(1 for x in d.values() if x["categoria"] == n) for n in SDV.NOMBRES}
    return ["", f"SCORE PARA LA APP (data/score_dividendo.json, {c['fecha']}): {con} de {len(d)} empresas que pagan dividendo con puntaje",
            "  " + " · ".join(f"{n}: {k}" for n, k in por_cat.items()),
            "  No clasificables: " + (", ".join(t for t, x in d.items() if not x["clasificable"]) or "ninguna"), ""]


def main(args):
    todas = "--todas" in args
    cache = {r["ticker"]: r for r in json.load(open(os.path.join(AQUI, "data", "cache_datos.json"), encoding="utf-8"))["data"]}
    paquetes = PY.cargar()[0]
    archivo = H.leer("estados.json", {})
    splits = H.leer("splits.json", {})
    divs = H.leer("dividendos.json", {})
    precios = H.leer("precios_mensuales.json", {})
    avisos = []
    if not divs:
        avisos.append("NO HAY HISTORIA DE DIVIDENDOS: corré primero bajar_historico.bat (sin eso no se puede calcular el pilar del historial).")
    sec = sum(1 for r in archivo.values() for a in (r.get("anios") or {}).values() if a.get("fuente") == "SEC")
    if not sec:
        avisos.append("No hay años de la SEC en el archivo: si querés 12 años de ganancias, corré bajar_sec.bat antes.")
    lista = [t for t in SSD if t in cache]
    otros = [t for t in cache if t not in SSD] if todas else []
    print(f"Bajando las estimaciones de los analistas de {len(lista) + len(otros)} empresas (Yahoo)...")
    estim, fallas = _estimaciones(lista + otros)
    res = calcular_todo(lista + otros, cache, paquetes, archivo, splits, divs, precios, estim)
    pares = [(res[t]["score"], SSD[t]) for t in lista if res.get(t) and res[t]["score"] is not None and SSD[t] is not None]
    lin = [f"CALIBRACIÓN DEL SCORE DE SEGURIDAD DEL DIVIDENDO contra Simply Safe Dividends ({dt.datetime.now():%d/%m/%Y %H:%M})",
           f"Método v0.2 (aprobado + 3 ajustes del 10/11/2026). Scores de SSD del {FECHA_SSD}.", ""]
    lin += [f"!! {a}" for a in avisos] + ([""] if avisos else [])
    if pares:
        n = len(pares)
        mae = sum(abs(a - b) for a, b in pares) / n
        misma = sum(1 for a, b in pares if _cat_n(a) == _cat_ssd_n(b))
        lejos = sum(1 for a, b in pares if abs(_cat_n(a) - _cat_ssd_n(b)) >= 2)
        sp = _spearman([a for a, _ in pares], [b for _, b in pares])
        lin += [f"Empresas comparadas: {n}", f"Diferencia media con SSD: {mae:.1f} puntos", f"Misma categoría que SSD: {misma} de {n}",
                f"A dos categorías o más: {lejos}", f"Parecido en el orden (1 = el mismo orden, 0 = nada que ver): {sp:.2f}" if sp is not None else "", ""]
    p1 = [((res[t].get("v1") or {}).get("score"), SSD[t]) for t in lista if res.get(t) and SSD.get(t) is not None and (res[t].get("v1") or {}).get("score") is not None]
    if p1:
        n1 = len(p1)
        lin += ["SCORE NUEVO (v1, en paralelo, todavía no se muestra):", f"Diferencia media con SSD: {sum(abs(a - b) for a, b in p1) / n1:.1f} puntos",
                f"Misma categoría que SSD: {sum(1 for a, b in p1 if _cat_n(a) == _cat_ssd_n(b))} de {n1}",
                f"A dos categorías o más: {sum(1 for a, b in p1 if abs(_cat_n(a) - _cat_ssd_n(b)) >= 2)}", ""]
    lin.append(f"{'Empresa':8}{'SSD':>5}{'Nuestro':>9}{'Dif':>5}  {'Categoría nuestra / SSD':28} P1   P2   P3   P4   P5   Años est.  Notas")
    for t in lista:
        r = res.get(t)
        if not r:
            continue
        ssd = SSD[t]
        cat_s = SD.categoria_ssd(ssd) if ssd is not None else "sin score"
        dif = (r["score"] - ssd) if (r["score"] is not None and ssd is not None) else None
        p = r["pilares"]
        pp = "  ".join(f"{p[k][0]:>4.1f}" if k in p else "  — " for k in (1, 2, 3, 4, 5))
        lin.append(f"{t:8}{str(ssd if ssd is not None else '—'):>5}{str(r['score'] if r['score'] is not None else '—'):>9}{str(dif if dif is not None else ''):>5}  "
                   f"{(r['categoria'] or '—') + ' / ' + cat_s:28} {pp}  {r.get('anios_estados', ''):10} {', '.join(r['notas'] + [c for c, _ in r['topes']])}"
                   f"  | v1: {(r.get('v1') or {}).get('score')}")
    p4 = [((res[t].get("v4") or {}).get("score"), SSD[t]) for t in lista if res.get(t) and SSD.get(t) is not None and (res[t].get("v4") or {}).get("score") is not None]
    if p4:
        n4 = len(p4)
        lin += ["VERSIÓN 4.0 (Método final del 07/12/2026, el cálculo principal desde la v1.5.118; todavía no se muestra):",
                f"Diferencia media con SSD: {sum(abs(a - b) for a, b in p4) / n4:.1f} puntos",
                f"Misma categoría que SSD: {sum(1 for a, b in p4 if _cat_n(a) == _cat_ssd_n(b))} de {n4}",
                f"A una categoría o menos: {sum(1 for a, b in p4 if abs(_cat_n(a) - _cat_ssd_n(b)) <= 1)} de {n4}", ""]
    lin += alertas_v4(res)
    lin += score_para_la_app(cache, paquetes, archivo, splits, divs, precios)
    lin += listado_intereses(res)
    lin += ["", "DETALLE (conclusión que vería el usuario e historial del dividendo)", ""]
    for t in lista:
        r = res.get(t)
        if not r:
            continue
        h = r.get("historial")
        hist = (f"años sin recortar {h['anios_sin_recorte']}, pagando {h['anios_pagando']}, aumentos en 12 años {h['aumentos_12']}, "
                f"2008-09: {h['crisis_0809']}, 2020: {h['crisis_2020']}, pagos por año {h['frecuencia']}") if h else "sin historial"
        tend = next((v for v in r["variables"] if v["clave"] == "tendencia"), None)
        de = {"dolares": "en dólares", "local": "en su moneda (bolsa de origen)", "convertido": "en su moneda (convertido desde el ADR)",
              "variable": "regla de años pagando (sin su moneda)"}.get(r.get("fuente_historial"), "")
        lin += [f"■ {t} ({r['score']}): {r['conclusion'] or '—'}", f"   Historial ({de}): {hist}",
                f"   Tendencia: {'%+.1f%% (%s)' % (tend['valor'], tend['fuente']) if tend else 'sin dato'}", ""]
    if fallas:
        lin += [f"Sin estimación de analistas en Yahoo: {', '.join(fallas)}"]
    texto = "\n".join(lin) + "\n"
    with open(os.path.join(AQUI, "resultados_calibracion_dividendo.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    with open(os.path.join(AQUI, "data", "calibracion_dividendo.json"), "w", encoding="utf-8") as f:
        json.dump({"fecha": dt.date.today().isoformat(), "ssd": SSD, "resultados": res}, f, ensure_ascii=False, default=str)
    print("\n" + texto)
    print("Listo. Mandame resultados_calibracion_dividendo.txt y data/calibracion_dividendo.json")


if __name__ == "__main__":
    main(sys.argv[1:])
