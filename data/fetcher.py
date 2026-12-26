"""
Módulo de descarga de datos desde Yahoo Finance (yfinance).
Obtiene métricas actuales e históricas para calcular medianas.

Estrategia de obtención de medianas (depende de config.ajustes.STOCK_ANALYSIS_MODO):
  "respaldo"  (por defecto):
     1. Calcular desde estados financieros históricos de yfinance (tk.income_stmt, etc.)
     2. Si yfinance no tiene el dato → Stock Analysis (stockanalysis.com)
  "principal" (v1.2.12):
     1. Stock Analysis: valor actual y mediana de 5 años fiscales de la MISMA página
     2. Lo que Stock Analysis no trae → yfinance (con el control de moneda de data/moneda.py)
  "apagado": solo yfinance.
  Lo que no tenga mediana propia válida lo cubre el motor con la mediana del sector.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from typing import Optional
import logging
import time
import json
import os

from data import moneda   # v1.2.11: control de moneda / ADR

try:
    from config.ajustes import STOCK_ANALYSIS_MODO
except Exception:             # archivo de ajustes ausente: comportamiento de siempre
    STOCK_ANALYSIS_MODO = "respaldo"

_METRICAS = ("ev_ebitda", "per", "p_fcf", "p_b", "dividend_yield", "peg", "p_ffo", "p_affo", "ps")

logger = logging.getLogger(__name__)

# Años de histórico para calcular medianas
HISTORY_YEARS = 5

# Pausa entre requests para no saturar la API
REQUEST_DELAY = 0.3  # segundos

# Archivo de diagnóstico — se actualiza con cada fetch completo
# Útil para debuggear qué devuelve yfinance en producción (Streamlit Cloud)
_DEBUG_LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "yf_debug_log.json")


def _pais_manual(ticker):
    """Pais de respaldo (config/sectors.py) para cuando Yahoo no lo informa."""
    try:
        from config.sectors import PAIS_MANUAL
        return PAIS_MANUAL.get(ticker)
    except Exception:  # noqa: BLE001
        return None


def _log_yf_debug(ticker: str, income, balance, cashflow, result: dict) -> None:
    """
    Guarda diagnóstico de lo que devolvió yfinance para este ticker.
    El archivo yf_debug_log.json se acumula con cada fetch (máx. 50 tickers).
    Es un archivo para revisar en la PC: la app no lo muestra (los paneles internos salieron el 25/12/2026).
    """
    try:
        def _df_info(df, name: str) -> dict:
            if df is None:
                return {"status": "None"}
            if df.empty:
                return {"status": "empty"}
            return {
                "status": "ok",
                "shape": list(df.shape),
                "columns": [str(c) for c in df.columns[:6]],
                "index": list(df.index[:30]),  # primeras 30 filas
            }

        entry = {
            "ticker": ticker,
            "income": _df_info(income, "income"),
            "balance": _df_info(balance, "balance"),
            "cashflow": _df_info(cashflow, "cashflow"),
            "medianas_calculadas": {
                k: result.get(k)
                for k in [
                    "ev_ebitda_mediana", "per_mediana", "p_fcf_mediana",
                    "p_b_mediana", "dividend_yield_mediana",
                ]
            },
        }

        # Leer log existente
        log = {}
        try:
            if os.path.exists(_DEBUG_LOG_PATH):
                with open(_DEBUG_LOG_PATH, "r", encoding="utf-8") as f:
                    log = json.load(f)
        except Exception:
            log = {}

        log[ticker] = entry

        # Mantener solo los últimos 50 tickers para no crecer indefinidamente
        if len(log) > 50:
            oldest_keys = list(log.keys())[:-50]
            for k in oldest_keys:
                del log[k]

        with open(_DEBUG_LOG_PATH, "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=2, default=str)

    except Exception as e:
        logger.debug(f"Error escribiendo debug log para {ticker}: {e}")


def _safe_float(val, min_val=None, max_val=None) -> Optional[float]:
    """Convierte a float de forma segura, con filtros de rango opcionales."""
    try:
        if val is None:
            return None
        f = float(val)
        if np.isnan(f) or np.isinf(f):
            return None
        if min_val is not None and f < min_val:
            return None
        if max_val is not None and f > max_val:
            return None
        return f
    except (TypeError, ValueError):
        return None


def _find_row(df: pd.DataFrame, *keywords, exclude=None) -> Optional[str]:
    """
    Busca la primera fila del DataFrame cuyo índice contenga TODOS los keywords.
    Si exclude es una lista, descarta filas que contengan alguna de esas palabras.
    """
    if df is None or df.empty:
        return None
    exclude = exclude or []
    for idx in df.index:
        idx_str = str(idx).lower()
        if all(kw.lower() in idx_str for kw in keywords):
            if not any(ex.lower() in idx_str for ex in exclude):
                return idx
    return None


def _get_col_value(df: pd.DataFrame, row_key: str, col) -> Optional[float]:
    """Obtiene un valor del DataFrame de forma segura."""
    try:
        if row_key is None or df is None or df.empty:
            return None
        if row_key not in df.index:
            return None
        if col not in df.columns:
            return None
        return _safe_float(df.loc[row_key, col])
    except Exception:
        return None


def _get_annual_price(hist: pd.DataFrame, year: int) -> Optional[float]:
    """Precio de cierre al final de un año dado."""
    try:
        year_data = hist[hist.index.year == year]
        if not year_data.empty:
            return _safe_float(year_data["Close"].iloc[-1])
    except Exception:
        pass
    return None


def fetch_ticker_data(ticker: str, modo_sa: Optional[str] = None) -> dict:
    """
    Descarga todos los datos necesarios para un ticker.
    Retorna un dict con métricas actuales e históricas.

    modo_sa: "apagado" | "respaldo" | "principal" (si es None se usa config.ajustes).
    La app publicada usa "apagado": Stock Analysis solo se consulta cuando se genera el caché en la PC.
    """
    modo = modo_sa or STOCK_ANALYSIS_MODO
    result = {
        "ticker": ticker,
        "nombre": None,
        "pais": None,
        "sector_yf": None,
        "market_cap": None,
        "beta": None,
        "precio_actual": None,
        "precio_max_52s": None,
        "precio_min_52s": None,
        "posicion_52s": None,
        # Valores actuales
        "ev_ebitda_actual": None,
        "per_actual": None,
        "p_fcf_actual": None,
        "p_b_actual": None,
        "dividend_yield_actual": None,
        "peg_actual": None,
        "p_ffo_actual": None,
        "p_affo_actual": None,
        "ps_actual": None,
        "ev_ventas_actual": None,        # v1.2.50: EV / ventas (Stock Analysis)
        "rend_total_actual": None,       # v1.2.50: dividendo + recompras netas (fraccion, Stock Analysis)
        "ev_sobre_cap": None,            # v1.2.50: valor de la empresa / valor de mercado (para el puente de deuda del Fair Value)
        "annual_dividend": None,
        # Medianas históricas
        "ev_ebitda_mediana": None,
        "per_mediana": None,
        "p_fcf_mediana": None,
        "p_b_mediana": None,
        "dividend_yield_mediana": None,
        "peg_mediana": None,
        "p_ffo_mediana": None,
        "p_affo_mediana": None,
        "ps_mediana": None,
        "ev_ventas_mediana": None,
        "rend_total_mediana": None,
        # Metadatos
        "error": None,
        "metricas_disponibles": 0,
        # Control de moneda / ADR (v1.2.11)
        "moneda_estados": None,
        "moneda_cotizacion": None,
        "moneda_nota": None,
        # v1.2.12: de donde salio cada metrica ("Yahoo" / "Stock Analysis" / ...)
        "fuentes": {},
        # v1.2.28: cuantos anios de historia hay detras de cada mediana y la serie anual del Div. Yield
        "anios_historia": {},
        "dividend_yield_serie": None,
    }

    try:
        from data import bolsas, yahoo_limpio
        tk = yahoo_limpio.limpio(bolsas.Ticker(ticker))       # 24/12/2026: sin las columnas que Yahoo publica a medio cargar; las de otra bolsa, en dólares
        info = tk.info or {}

        precio = _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
        if precio is None:
            result["error"] = "Sin datos en Yahoo Finance"
            return result

        # --- Datos básicos ---
        # longName trae el nombre completo; shortName lo corta a ~30 letras ("Mellon Cor", "Inc. New")
        result["nombre"] = info.get("longName") or info.get("shortName") or ticker
        result["pais"] = info.get("country") or _pais_manual(ticker)
        result["sector_yf"] = info.get("sector")
        result["market_cap"] = _safe_float(info.get("marketCap"))
        if result["market_cap"]:
            result["market_cap_fuente"] = "Yahoo"
            # Guille 22/12/2026 (BSBR, opción A): Yahoo no divide por las acciones por ADR → precio × acciones ÷ tabla de ADR, confirmado con Stock Analysis
            try:
                from data import adr as _ADR, ev_ebitda as _EV, stockanalysis as _SA
                _n_adr = _ADR.relacion(ticker) or 1.0
                if _n_adr != 1.0:
                    _cap = _EV.capitalizacion_por_adr(result["market_cap"], precio, tk.quarterly_balance_sheet, tk.balance_sheet, _n_adr,
                                                      lambda: _SA.fetch_capitalizacion(ticker).get("capitalizacion"))
                    if _cap:
                        result["market_cap"] = _cap
                        result["market_cap_fuente"] = f"cuenta de la app: precio × acciones ÷ {_n_adr:g} acciones por ADR (Yahoo no divide por el ADR)"
            except Exception:  # noqa: BLE001
                pass
        else:
            # v1.5.127 (Guille 19/12/2026, «1A»): sin capitalización de Yahoo → la de Stock Analysis (regla del 12/12); el control con
            # precio × acciones ÷ ADR está en _ev_ebitda_propio (ev_ebitda.control_capitalizacion)
            try:
                from data import stockanalysis as _SA
                cap = _SA.fetch_capitalizacion(ticker)
            except Exception as e:  # noqa: BLE001
                cap = {"error": str(e)}
            if cap.get("capitalizacion"):
                result["market_cap"] = cap["capitalizacion"]
                result["market_cap_fuente"] = "Stock Analysis (Yahoo no trajo la capitalización)"
            else:
                result["market_cap_fuente"] = f"sin capitalización (Yahoo no la trajo; Stock Analysis: {cap.get('error')})"
        result["beta"] = _safe_float(info.get("beta"))
        result["precio_actual"] = precio
        result["precio_max_52s"] = _safe_float(info.get("fiftyTwoWeekHigh"))
        result["precio_min_52s"] = _safe_float(info.get("fiftyTwoWeekLow"))

        # --- Posición en rango 52 semanas ---
        p = result["precio_actual"]
        hi = result["precio_max_52s"]
        lo = result["precio_min_52s"]
        if p and hi and lo and hi != lo:
            result["posicion_52s"] = round((p - lo) / (hi - lo), 4)

        # --- Métricas actuales desde info (múltiples campos alternativos) ---

        # EV/EBITDA
        result["ev_ebitda_actual"] = _safe_float(info.get("enterpriseToEbitda"), min_val=0, max_val=500)

        # PER: solo el de los últimos 12 meses. Error de lectura corregido (21/12/2026, Guille: «lo datístico resolvelo vos»): con pérdida
        # Yahoo no da trailingPE y la app tomaba el forwardPE (estimado de los analistas) y lo comparaba con una mediana de P/E reales
        # (AAL, CAR, FISV, INTC, IREN, MSTR, TRIP). Con pérdida no hay P/E, igual que con las continuas (Guille 21/12) y el P/FCF negativo.
        result["per_actual"] = _safe_float(info.get("trailingPE"), min_val=0, max_val=2000)

        # P/B
        result["p_b_actual"] = _safe_float(info.get("priceToBook"), min_val=0, max_val=200)

        # Dividendo anual (para Fair Value por DY) — base para calcular el DY
        annual_div = (
            _safe_float(info.get("dividendRate"), min_val=0, max_val=100)
            or _safe_float(info.get("trailingAnnualDividendRate"), min_val=0, max_val=100)
        )
        result["annual_dividend"] = annual_div
        # v1.5.125 (Guille 13/12): rendimiento que publica Yahoo (en %), para controlar dividendo ÷ precio (data/control_dividendo.py)
        result["dy_yahoo_publicado"] = _safe_float(info.get("dividendYield"), min_val=0, max_val=100)

        # Dividend Yield = dividendo anual / precio (decimal: 0.0128 = 1.28%).
        # NO se usa info["dividendYield"]: Yahoo cambió sus unidades a porcentaje
        # (1.4 en vez de 0.014) y el filtro viejo descartaba a casi todos los que pagan.
        if annual_div and annual_div > 0 and precio and precio > 0:
            dy_calc = annual_div / precio
            if 0 < dy_calc <= 0.5:
                result["dividend_yield_actual"] = round(dy_calc, 4)
            else:
                result["dividend_yield_actual"] = None  # valor absurdo → descartado
        else:
            result["dividend_yield_actual"] = None  # no paga dividendo

        # PEG
        result["peg_actual"] = _safe_float(info.get("pegRatio"), min_val=0, max_val=100)

        # P/FCF desde info
        fcf = _safe_float(info.get("freeCashflow"))
        mktcap = result["market_cap"]
        if fcf and fcf > 0 and mktcap and mktcap > 0:
            result["p_fcf_actual"] = round(mktcap / fcf, 2)

        # Si P/FCF no está en info, intentar calcularlo de otra forma
        if result["p_fcf_actual"] is None:
            pfcf_info = _safe_float(info.get("priceToFreeCashflows"), min_val=0, max_val=2000)
            result["p_fcf_actual"] = pfcf_info

        # P/FFO y P/AFFO (REITs): v1.2.50 ya NO se aproximan con el P/E (en un REIT el P/E esta deformado por la depreciacion de los
        # inmuebles, que es justamente lo que el FFO corrige). Solo cuentan si Stock Analysis trae el dato real.
        result["p_ffo_actual"] = None
        result["p_affo_actual"] = None

        # --- Histórico anual para medianas ---
        time.sleep(REQUEST_DELAY)
        _marcar_fusion(tk, result)
        _enrich_with_history(tk, result, info, modo)
        _marcar_escision(tk, result)
        from data import capitalizacion as _CAP
        _av = _CAP.aviso(result["ticker"], list((result.get("cap_corregida") or {}).values()))
        if _av:
            result.setdefault("alertas_ev", []).append(_av)

        # --- v1.2.12: Stock Analysis como fuente principal (si esta activado) ---
        if modo == "principal":
            _aplicar_stockanalysis_principal(result)
        _etiquetar_fuentes(result)

    except Exception as e:
        result["error"] = str(e)
        logger.warning(f"Error fetching {ticker}: {e}")

    # Contar métricas disponibles (con valor actual Y mediana)
    metric_keys = [
        "ev_ebitda_actual", "per_actual", "p_fcf_actual", "p_b_actual",
        "dividend_yield_actual", "peg_actual", "p_ffo_actual", "p_affo_actual"
    ]
    result["metricas_disponibles"] = sum(
        1 for k in metric_keys if result[k] is not None
    )

    return result


def _equity_local(balance) -> Optional[float]:
    """Patrimonio neto del ultimo balance, en la moneda en que Yahoo lo informa (sin convertir)."""
    try:
        if balance is None or balance.empty:
            return None
        row = (
            _find_row(balance, "stockholders equity") or
            _find_row(balance, "total equity gross minority interest") or
            _find_row(balance, "common stock equity")
        )
        return _get_col_value(balance, row, balance.columns[0]) if row else None
    except Exception:
        return None


def _corregir_actuales_extranjeras(result: dict, info: dict, balance_conv, ctx: dict) -> None:
    """
    Para empresas de afuera, Yahoo mezcla monedas en algunos multiplos actuales
    (ej.: SONY EV/EBITDA = 0,12; BP = 14; SAP = 316). Se recalculan con totales en la
    moneda de cotizacion: capitalizacion (Yahoo, en dolares) contra montos convertidos.
    Solo reemplaza lo que se puede calcular; lo demas queda como estaba.
    """
    mc = _mc_valuacion(result)
    fxr = ctx.get("fxr") or 1.0
    if not mc or mc <= 0:
        return
    cambios = []

    fcf = _safe_float(info.get("freeCashflow"))
    if fcf and fcf > 0:
        v = mc / (fcf * fxr)
        if 0 < v < 5000:
            result["p_fcf_actual"] = round(v, 2)
            cambios.append("P/FCF")

    ebitda = _safe_float(info.get("ebitda"))
    if ebitda and ebitda > 0:
        deuda = _safe_float(info.get("totalDebt")) or 0.0
        caja = _safe_float(info.get("totalCash")) or 0.0
        ev = mc + (deuda - caja) * fxr
        if ev > 0:
            v = ev / (ebitda * fxr)
            if 0 < v < 500:
                result["ev_ebitda_actual"] = round(v, 3)
                cambios.append("EV/EBITDA")

    try:
        row = (
            _find_row(balance_conv, "stockholders equity") or
            _find_row(balance_conv, "total equity gross minority interest") or
            _find_row(balance_conv, "common stock equity")
        )
        eq = _get_col_value(balance_conv, row, balance_conv.columns[0]) if row else None
        if eq and eq > 0:
            v = mc / eq
            if 0 < v < 200:
                result["p_b_actual"] = round(v, 3)
                cambios.append("P/B")
    except Exception:
        pass

    if cambios:
        nota = result.get("moneda_nota") or ""
        result["moneda_nota"] = (nota + " Actuales recalculados: " + ", ".join(cambios) + ".").strip()


def _enrich_with_history(tk: yf.Ticker, result: dict, info: dict, modo: str = "respaldo") -> None:
    """
    Agrega medianas históricas al resultado.

    Estrategia:
    1. Intenta calcular medianas desde estados financieros históricos de yfinance.
    2. Para métricas que siguen sin mediana → intenta Stock Analysis scraping.
    3. Si tampoco hay → queda None (la métrica no aporta al score).
    """
    # Precio histórico anual (necesario para algunos cálculos de SA también)
    precio_hist = {}
    try:
        hist = tk.history(period=f"{HISTORY_YEARS + 2}y", interval="1mo")   # v1.5.127: +2 años para el precio al cierre del 5.º año fiscal
        from data import bolsas as _BO
        hist = _BO.con_historia_previa(result["ticker"], hist, f"{HISTORY_YEARS + 2}y")      # SK hynix: antes del Nasdaq, su acción de Corea en dólares
        if not hist.empty:
            for year in range(hist.index[-1].year - HISTORY_YEARS + 1, hist.index[-1].year + 1):
                p = _get_annual_price(hist, year)
                if p:
                    precio_hist[year] = p
    except Exception:
        hist = pd.DataFrame()

    income = balance = cashflow = None
    try:
        income = tk.income_stmt                              # 25/12/2026: decía «financials», el mismo estado con otro nombre: no pasaba por la limpieza de data/yahoo_limpio.py
        balance = tk.balance_sheet
        cashflow = tk.cashflow
        income0, balance0, cashflow0 = income, balance, cashflow     # v1.5.127: sin convertir (EV/EBITDA propio, control contra la SEC)
        shares = (
            _safe_float(info.get("sharesOutstanding")) or
            _safe_float(info.get("impliedSharesOutstanding"))
        )

        # --- v1.2.11: control de moneda / ADR (empresas de afuera) ---
        # Si los estados estan en otra moneda o el ADR representa varias acciones, se
        # llevan los montos a dolares y las acciones a "equivalentes del ADR" ANTES de
        # calcular los multiplos historicos. Si algo falla, se sigue como antes.
        try:
            ctx = moneda.decidir_contexto(
                info, result.get("precio_actual"), result.get("market_cap"), _equity_local(balance))
            result["moneda_estados"] = ctx.get("fin_cur")
            result["moneda_cotizacion"] = ctx.get("qcur")
            result["moneda_nota"] = ctx.get("nota") or None
            if ctx.get("activo"):
                income = moneda.convertir_estado(income, ctx["fx_anio"], ctx["fxr"], ctx["n_inv"])
                balance = moneda.convertir_estado(balance, ctx["fx_anio"], ctx["fxr"], ctx["n_inv"])
                cashflow = moneda.convertir_estado(cashflow, ctx["fx_anio"], ctx["fxr"], ctx["n_inv"])
                if shares:
                    shares = shares * ctx["n_inv"]
                _corregir_actuales_extranjeras(result, info, balance, ctx)
        except Exception as e:
            logger.debug(f"Control de moneda fallo para {result['ticker']}: {e}")
            ctx = {}

        # --- v1.5.127: P/FCF de hoy con el flujo libre de la app ---
        try:
            _fcf12 = _fcf_app_12m(tk)
            _pfcf_app(result, _fcf12 if _fcf12 is not None else _fcf_ttm_yahoo(tk), (ctx.get("fxr") or 1.0) if ctx.get("activo") else 1.0)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"P/FCF de la app fallo para {result['ticker']}: {e}")

        # --- v1.5.127 (Guille 15-16/12/2026): EV/EBITDA propio — EBITDA oficial (C/2A/3A), EV con la fórmula completa y la deuda de la regla A,
        # mediana de los últimos 5 años fiscales (Yahoo + SEC fila por fila solo si coincide). Stock Analysis ya no toca el EV/EBITDA. ---
        try:
            _ev_ebitda_propio(tk, info, result, ctx, income0, balance0, cashflow0, hist)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"EV/EBITDA propio fallo para {result['ticker']}: {e}")
            result.setdefault("alertas_ev", []).append(f"no se pudo calcular el EV/EBITDA propio: {type(e).__name__} {e}")

        # --- Guille 21/12/2026, opción 2: empresas que vendieron o separaron un negocio → P/E con la ganancia de las continuas ---
        cont_det = None
        try:
            cont_det = _per_continuas(tk, result, income0, ctx)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"P/E de las continuas fallo para {result['ticker']}: {e}")

        # --- PER, P/FCF y P/B históricos de la app (21/12/2026: capitalización al cierre fiscal ÷ dato total del año, como el EV/EBITDA
        # propio; las que vendieron o separaron un negocio ya tienen su mediana del P/E de las continuas) ---
        try:
            med = _medianas_por_capitalizacion(tk, result, ctx, income0, balance0, cashflow0)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"medianas por capitalización fallaron para {result['ticker']}: {e}")
            med = {"per": {}, "p_fcf": {}, "p_b": {}}
        for m in ("per", "p_fcf", "p_b"):
            if m == "per" and cont_det:
                continue
            result.setdefault("historia_anual", {})[m] = med[m]
            if med[m]:
                result[f"{m}_mediana"] = round(float(np.median(list(med[m].values()))), 2)
                result.setdefault("anios_historia", {})[m] = len(med[m])

        # --- Dividend Yield histórico ---
        if not hist.empty:
            vals = _calc_divy_history(tk, hist)
            if vals:
                result["dividend_yield_mediana"] = round(float(np.median(vals)), 4)
                result.setdefault("anios_historia", {})["dividend_yield"] = len(vals)

        # PEG: Yahoo solo da el valor actual. v1.2.12: NO se guarda el actual como "mediana"
        # (se comparaba contra si mismo y daba siempre 50 puntos); la historia real viene de
        # Stock Analysis y, si no esta, el motor usa la mediana del sector.
        result["peg_mediana"] = None
        # FFO/AFFO: v1.2.50 sin aproximacion con el PER (ver arriba); la mediana solo llega desde Stock Analysis
        result["p_ffo_mediana"] = None
        result["p_affo_mediana"] = None

    except Exception as e:
        logger.debug(f"Error en histórico yfinance para {result['ticker']}: {e}")

    # Guardar diagnóstico (qué devolvió yfinance exactamente)
    _log_yf_debug(result["ticker"], income, balance, cashflow, result)

    # --- Fallback 2: Stock Analysis para métricas que siguen sin mediana (modo "respaldo") ---
    if modo == "respaldo":
        antes = {m: result.get(f"{m}_mediana") for m in _METRICAS}
        _enrich_with_stockanalysis_fallback(result, precio_hist)
        if antes.get("ev_ebitda") is None and result.get("ev_ebitda_mediana") is not None:   # v1.5.127: el EV/EBITDA es solo el propio
            result["ev_ebitda_mediana"] = None
        completadas = [m for m in _METRICAS if antes[m] is None and result.get(f"{m}_mediana") is not None]
        if completadas:
            fuentes = dict(result.get("fuentes") or {})
            for m in completadas:
                fuentes[m] = "Yahoo + Stock Analysis (mediana)"
            result["fuentes"] = fuentes


def _aplicar_stockanalysis_principal(result: dict) -> None:
    """Modo "principal": pisa las metricas con las de Stock Analysis (actual + historia, misma fuente)."""
    try:
        from data.stockanalysis import aplicar_stockanalysis
        tomadas = aplicar_stockanalysis(result)
        if not tomadas:
            logger.info(f"{result['ticker']}: Stock Analysis no aporto metricas, se queda con Yahoo")
    except ImportError:
        logger.debug("stockanalysis.py no disponible")
    except Exception as e:
        logger.debug(f"Error en Stock Analysis (principal) para {result['ticker']}: {e}")


def _etiquetar_fuentes(result: dict) -> None:
    """Marca de donde sale cada metrica que tiene valor actual y mediana y todavia no tiene etiqueta."""
    fuentes = dict(result.get("fuentes") or {})
    for m in _METRICAS:
        if m in fuentes:
            continue
        if result.get(f"{m}_actual") is None or result.get(f"{m}_mediana") is None:
            continue
        fuentes[m] = "Yahoo (aprox. con PER)" if m in ("p_ffo", "p_affo") else "Yahoo"
    result["fuentes"] = fuentes


def _enrich_with_stockanalysis_fallback(result: dict, precio_hist: dict) -> None:
    """
    Intenta completar medianas faltantes usando Stock Analysis.
    Solo actúa si hay métricas con valor actual pero sin mediana.
    """
    # Verificar si hay algo que necesite fallback
    needs_fallback = (
        (result.get("per_mediana") is None and result.get("per_actual") is not None and not result.get("per_continuas")) or
        (result.get("p_b_mediana") is None and result.get("p_b_actual") is not None) or
        (result.get("p_fcf_mediana") is None and result.get("p_fcf_actual") is not None) or
        (result.get("dividend_yield_mediana") is None and result.get("dividend_yield_actual") is not None)
    )
    if not needs_fallback:
        return

    try:
        from data.stockanalysis import enrich_with_stockanalysis
        enrich_with_stockanalysis(result["ticker"], result, precio_hist)
    except ImportError:
        logger.debug("stockanalysis.py no disponible")
    except Exception as e:
        logger.debug(f"Error en Stock Analysis fallback para {result['ticker']}: {e}")


OPERATIVO_FILAS = ("Operating Income", "Total Operating Income As Reported")          # mismas claves que yahoo_extra.ESTADOS
CONTINUAS_FILAS = ("Net Income From Continuing Operation Net Minority Interest", "Net Income Continuous Operations")
DISCONTINUADAS_FILAS = ("Net Income Discontinuous Operations",)


def _discontinuadas(income0, qinc, anios_mediana, tinc=None):
    """Guille 21/12/2026, opción 2 (umbral B): {"ttm": (disc, cont), "anios": {año: (disc, cont)}, "pesan": bool} con los estados de Yahoo sin
    convertir. «Pesan» = en los 12 meses o en algún año de la mediana el resultado de las discontinuadas pasa el 5 % de las continuas.
    `tinc` = los 12 meses que publica Yahoo (ttm_income_stmt): se usan cuando no están los 4 trimestres (empresas que informan por semestre:
    National Grid, Unilever, Aegon). 24/12/2026, error de lectura corregido: antes iba el último año fiscal y el P/E de National Grid daba 19,4 en
    lugar de 15,8 (Stock Analysis: 15,9)."""
    from data.yahoo_extra import discontinuadas_pesan
    out = {"ttm": (None, None), "anios": {}, "pesan": False}
    fd, fc = _fila_exacta(income0, DISCONTINUADAS_FILAS), _fila_exacta(income0, CONTINUAS_FILAS)
    if fc is not None:
        for col in list(income0.columns)[:anios_mediana]:
            y = col.year if hasattr(col, "year") else pd.Timestamp(col).year
            d = _get_col_value(income0, fd, col) if fd else None
            out["anios"][y] = (d, _get_col_value(income0, fc, col))
    if qinc is not None and not qinc.empty:
        qd, qc = _fila_exacta(qinc, DISCONTINUADAS_FILAS), _fila_exacta(qinc, CONTINUAS_FILAS)
        cols = list(qinc.columns)[:4]
        if qc is not None and len(cols) == 4:
            vc = [_get_col_value(qinc, qc, c) for c in cols]
            vd = [_get_col_value(qinc, qd, c) for c in cols] if qd else []
            vd = [x for x in vd if x is not None]
            out["ttm"] = (sum(vd) if vd else None, sum(vc) if all(x is not None for x in vc) else None)
    if out["ttm"][1] is None and tinc is not None and not tinc.empty:
        td, tc = _fila_exacta(tinc, DISCONTINUADAS_FILAS), _fila_exacta(tinc, CONTINUAS_FILAS)
        col = max(tinc.columns)
        if tc is not None and (income0 is None or income0.empty or pd.Timestamp(col) >= pd.Timestamp(max(income0.columns))):
            out["ttm"] = (_get_col_value(tinc, td, col) if td else None, _get_col_value(tinc, tc, col))
    out["pesan"] = discontinuadas_pesan(*out["ttm"]) or any(discontinuadas_pesan(d, c) for d, c in out["anios"].values())
    return out


def _per_continuas(tk, result, income0, ctx) -> Optional[dict]:
    """Guille 21/12/2026, opción 2: si la empresa vendió o separó un negocio (discontinuadas de más de 5 % en los 12 meses o en algún año de la
    mediana), el P/E de hoy es capitalización ÷ ganancia de las continuas de 12 meses (a dólares) y Stock Analysis no lo pisa (su P/E usa la
    ganancia total). Devuelve el detalle o None si no corresponde."""
    try:
        qinc = tk.quarterly_income_stmt
    except Exception:  # noqa: BLE001
        qinc = None
    try:
        tinc = tk.ttm_income_stmt
    except Exception:  # noqa: BLE001
        tinc = None
    det = _discontinuadas(income0, qinc, HISTORY_YEARS, tinc)
    if not det["pesan"]:
        return None
    result["per_continuas"] = True
    fx = (ctx.get("fxr") or 1.0) if ctx.get("activo") else 1.0
    mc = _mc_valuacion(result)
    cont = det["ttm"][1]
    if cont is None:                                      # sin 4 trimestres ni los 12 meses de Yahoo: el último año fiscal
        ult = max(det["anios"]) if det["anios"] else None
        cont = det["anios"][ult][1] if ult is not None else None
    if mc and cont is not None:
        if cont > 0 and 0 < mc / (cont * fx) < 2000:
            result["per_actual"] = round(mc / (cont * fx), 2)
        else:
            result["per_actual"] = None                   # pérdida en las continuas: sin P/E (como Yahoo con pérdida)
    # mediana: P/E de cada año fiscal = capitalización al cierre (precio sin ajustar × acciones del balance × k, como el EV/EBITDA propio) ÷
    # ganancia de las continuas del año (a dólares con el tipo de cambio del año). Así la unidad del ADR no importa.
    try:
        from data import ev_ebitda as EV
        hist = _precios_mensuales(tk, HISTORY_YEARS + 2)
        qb = tk.quarterly_balance_sheet
        balance0 = tk.balance_sheet
        k = EV.factor_acciones(mc, result.get("precio_actual"), qb, balance0, (ctx.get("n_inv") or 1.0) if ctx.get("activo") else 1.0)
        fc = _fila_exacta(income0, CONTINUAS_FILAS)
        anios = {}
        for col in list(income0.columns)[:HISTORY_YEARS]:
            y = col.year if hasattr(col, "year") else pd.Timestamp(col).year
            cont_y = _get_col_value(income0, fc, col) if fc else None
            acc = EV.celda(balance0, EV.ACC_Y, col)
            precio = EV.precio_al_cierre(hist, col)
            fx_y = ((ctx.get("fx_anio") or {}).get(y, fx)) if ctx.get("activo") else 1.0
            if cont_y and cont_y > 0 and acc and precio:
                v = _cap_del_anio(result, col, precio * acc * k) / (cont_y * fx_y)
                if 0 < v < 1000:
                    anios[str(y)] = round(float(v), 2)
        result.setdefault("historia_anual", {})["per"] = anios
        result["per_mediana"] = round(float(np.median(list(anios.values()))), 2) if anios else None
        result.setdefault("anios_historia", {})["per"] = len(anios)
    except Exception as e:  # noqa: BLE001
        logger.debug(f"mediana del P/E de las continuas fallo para {result['ticker']}: {e}")
    result.setdefault("fuentes", {})["per"] = "la app (ganancia de las operaciones continuas)"
    return det
DA_FILAS = ("Depreciation And Amortization", "Depreciation Amortization Depletion")


def _fila_exacta(df, nombres):
    if df is None or df.empty:
        return None
    for n in nombres:
        if n in df.index:
            return n
    return None


def _valor_primero(df, nombres, col) -> Optional[float]:
    """v1.5.127 (Guille 16/12/2026, caso GOOGL): el primer valor con dato entre varias filas de Yahoo, columna por columna
    (Yahoo a veces manda una fila incompleta y la otra completa)."""
    if df is None or col not in getattr(df, "columns", []):
        return None
    for n in nombres:
        if n in df.index:
            v = _get_col_value(df, n, col)
            if v is not None:
                return v
    return None


def _ebitda_app(income, cashflow, col) -> Optional[float]:
    """v1.5.127 (Guille 14/12/2026, «mismo EBITDA para todo»): EBITDA = resultado operativo + depreciación y amortización
    (la del estado de flujo de fondos), igual que la ficha y el score de dividendos."""
    op = _get_col_value(income, _fila_exacta(income, OPERATIVO_FILAS), col)
    da = _valor_primero(cashflow, DA_FILAS, col)
    if op is None or da is None:
        return None
    return op + abs(da)


def _ebitda_app_12m(tk) -> Optional[float]:
    """v1.5.127: EBITDA de los últimos 12 meses con la cuenta de la app (suma de los 4 últimos trimestres), en la moneda de los estados."""
    try:
        qi, qc = tk.quarterly_income_stmt, tk.quarterly_cashflow
        fo, fd = _fila_exacta(qi, OPERATIVO_FILAS), _fila_exacta(qc, DA_FILAS)      # fd: solo para saber que hay depreciación
        if fo is None or fd is None:
            return None
        cols = list(qi.columns[:4])
        if len(cols) < 4 or any(c not in qc.columns for c in cols):
            return None
        tot = 0.0
        for c in cols:
            op, da = _get_col_value(qi, fo, c), _valor_primero(qc, DA_FILAS, c)
            if op is None or da is None:
                return None
            tot += op + abs(da)
        return tot
    except Exception:  # noqa: BLE001
        return None


OCF_FILAS = ("Operating Cash Flow", "Cash Flow From Continuing Operating Activities")
CAPEX_FILAS = ("Capital Expenditure",)


def _fcf_app_12m(tk) -> Optional[float]:
    """v1.5.127 (Guille 15/12): flujo libre de los últimos 12 meses = flujo operativo − CAPEX de los 4 últimos trimestres, la misma cuenta
    que los años de la mediana. En la moneda de los estados."""
    try:
        qc = tk.quarterly_cashflow
        fo, fc = _fila_exacta(qc, OCF_FILAS), _fila_exacta(qc, CAPEX_FILAS)
        if fo is None or fc is None:
            return None
        cols = list(qc.columns[:4])
        if len(cols) < 4:
            return None
        from data import yahoo_limpio as YL                   # 24/12/2026: el mismo criterio que la ficha, y nunca 4 trimestres con un hueco en el medio
        cr, _q = YL.criterio_12m(getattr(tk, "quarterly_income_stmt", None), _doce_meses_yahoo(tk), getattr(tk, "income_stmt", None), getattr(tk, "ticker", None))
        if not YL._cuatro(qc) or YL.criterio_flujo(qc, _doce_meses_yahoo(tk, "ttm_cashflow"), cr) == "yahoo":
            return None                                       # van los 12 meses que publica Yahoo (_fcf_ttm_yahoo)
        tot = 0.0
        for c in cols:
            o, k = _get_col_value(qc, fo, c), _get_col_value(qc, fc, c)
            if o is None or k is None:
                return None
            tot += o - abs(k)
        return tot
    except Exception:  # noqa: BLE001
        return None


def _fcf_ttm_yahoo(tk) -> Optional[float]:
    """24/12/2026 (error corregido): si a un trimestre le falta el dato, los 12 meses que publica Yahoo (`ttm_cashflow`) con la MISMA cuenta que los
    años de la mediana (flujo operativo − CAPEX). Antes entraba el «freeCashflow» del resumen de Yahoo, que es otra definición (Andina 24,7 contra 16,3;
    Realty Income 34 contra 13)."""
    try:
        df = getattr(tk, "ttm_cashflow", None)
        if df is None or getattr(df, "empty", True):
            return None
        col = list(df.columns)[0]
        for otro in (getattr(tk, "quarterly_cashflow", None), getattr(tk, "cashflow", None)):
            if otro is not None and not getattr(otro, "empty", True) and (max(otro.columns) - col).days > 20:
                return None                                   # los 12 meses son más viejos que el último balance
        fo, fc, fl = _fila_exacta(df, OCF_FILAS), _fila_exacta(df, CAPEX_FILAS), _fila_exacta(df, ("Free Cash Flow",))
        o = _get_col_value(df, fo, col) if fo is not None else None
        k = _get_col_value(df, fc, col) if fc is not None else None
        if o is not None and k is not None:
            return o - abs(k)
        return _get_col_value(df, fl, col) if fl is not None else None
    except Exception:  # noqa: BLE001
        return None


def _mc_valuacion(result: dict) -> Optional[float]:
    """Capitalización que corresponde a los resultados de 12 meses (23/12/2026): si hubo una fusión después del último balance, con las acciones de antes."""
    mc, c = result.get("market_cap"), result.get("fusion_factor") or 1.0
    return mc / c if mc else mc


def _marcar_fusion(tk, result) -> None:
    from data import capitalizacion as CAP
    for df in (getattr(tk, "quarterly_balance_sheet", None), getattr(tk, "balance_sheet", None)):
        if df is not None and not getattr(df, "empty", True):
            c = CAP.fusion(result["ticker"], max(df.columns))
            result["fusion_registrada"] = round(c, 4) if c > 1 else None
            mc, pr = result.get("market_cap"), result.get("precio_actual")
            # 24/12/2026 (error corregido): Yahoo tarda semanas en contar las acciones nuevas; la tabla mostraba a Sysco en 38.000 millones (son 45.000) y a
            # NovaGold en 2.300 (son 3.600). Con la fusión registrada, el valor en bolsa es precio × todas las acciones; los múltiplos siguen con las de antes.
            total = CAP.acciones_despues(result["ticker"]) if c > 1 else None
            if total and mc and pr and not CAP.incluye(result["ticker"], c, mc / pr):
                mc = result["market_cap"] = pr * total
                result["market_cap_fuente"] = "precio × acciones después de la fusión (data/fusiones.json; Yahoo todavía no las cuenta)"
            result["fusion_factor"] = round(c, 4) if (mc and pr and CAP.incluye(result["ticker"], c, mc / pr)) else None
            return


def _cap_del_anio(result, fin, cap):
    """Capitalización al cierre de un año: la de Stock Analysis si la de la app se aleja más de 10 % (data/capitalizacion.py)."""
    from data import capitalizacion as CAP
    v, cambio = CAP.del_anio(result.get("ticker"), fin, cap)
    if cambio:
        result.setdefault("cap_corregida", {})[str(fin)[:4]] = round(cap / v, 3)
    return v


def _pfcf_app(result: dict, fcf_12m: Optional[float], fxr: float = 1.0) -> None:
    """v1.5.127: P/FCF de hoy con el flujo libre de la app (12 meses). Con flujo libre negativo no hay P/FCF (como en los años de la mediana).
    Sin el dato queda el de Yahoo, marcado en `p_fcf_fuente`."""
    mc = _mc_valuacion(result)
    if not mc or mc <= 0 or fcf_12m is None:
        if result.get("p_fcf_actual") is not None:
            result["p_fcf_fuente"] = "Yahoo (falta flujo operativo o CAPEX de 12 meses)"
        return
    result["fcf_12m"] = fcf_12m
    if fcf_12m <= 0:
        result["p_fcf_actual"] = None
        result["p_fcf_fuente"] = "cuenta de la app: flujo libre de 12 meses negativo, sin P/FCF"
        return
    v = mc / (fcf_12m * fxr)
    result["p_fcf_actual"] = round(v, 2) if 0 < v < 5000 else None
    result["p_fcf_fuente"] = "cuenta de la app: flujo operativo − CAPEX (12 meses)"


def _ev_ebitda_app(result: dict, info: dict, ebitda_12m: Optional[float], fxr: float = 1.0) -> None:
    """v1.5.127: EV/EBITDA de hoy con el EBITDA de la app (12 meses). Sin el dato queda el de Yahoo, marcado en `ev_ebitda_fuente`."""
    mc = _mc_valuacion(result)
    if not mc or mc <= 0 or not ebitda_12m or ebitda_12m <= 0:
        if result.get("ev_ebitda_actual") is not None:
            result["ev_ebitda_fuente"] = "Yahoo (falta resultado operativo o depreciación de 12 meses)"
        return
    deuda = _safe_float(info.get("totalDebt")) or 0.0
    caja = _safe_float(info.get("totalCash")) or 0.0
    ev = mc + (deuda - caja) * fxr
    if ev <= 0:
        return
    v = ev / (ebitda_12m * fxr)
    if 0 < v < 500:
        result["ev_ebitda_actual"] = round(v, 3)
        result["ebitda_12m"] = ebitda_12m
        result["ev_ebitda_fuente"] = "cuenta de la app: resultado operativo + depreciación y amortización (12 meses)"


_EV_SEC = None


def _ev_sec(ticker):
    """Datos de la SEC para la valuación propia (data/historico/ev_sec.json, lo arma bajar_sec.py)."""
    global _EV_SEC
    if _EV_SEC is None:
        from data import ev_ebitda as EV
        _EV_SEC = EV.leer_sec()
    return _EV_SEC.get(ticker.upper()) or _EV_SEC.get(ticker.upper().replace("-", "."))


def _sin_sec(result):
    """25/12/2026 (error corregido): las de afuera que no presentan en la SEC (Siemens, Samsung, Bayer, las brasileñas…) usan las normas internacionales, donde
    los alquileres van en la deuda; se las trataba como de EE.UU. y se les restaban. Y si Yahoo no les trae la deuda (E.ON), no se puede dar por cero."""
    return {"norma": "IFRS", "tiene_deuda_financiera": True} if (result.get("moneda_estados") or "USD") != "USD" else None


def _marcar_escision(tk, result) -> None:
    """v1.5.127 (Guille 19/12/2026): etapa de la escisión (data/escisiones.py) → `escision_etapa` (1 = datos insuficientes, 2 = referencia de
    respaldo) y `escision_texto`. Sin escisión en el registro no hace nada."""
    from data import escisiones as ESC
    if not ESC.registro(result.get("ticker")):
        return
    try:
        qi, ai = tk.quarterly_income_stmt, tk.income_stmt
        ft = list(qi.columns) if qi is not None and not qi.empty else []
        fa = list(ai.columns) if ai is not None and not ai.empty else []
    except Exception:  # noqa: BLE001
        ft, fa = [], []
    sec = _ev_sec(result["ticker"]) or {}
    et, txt = ESC.etapa(result["ticker"], ft, fa, sec.get("periodos"))
    result["escision_etapa"], result["escision_texto"] = et, txt
    result["escision_ajuste"] = ESC.ajuste(result["ticker"], ft, sec.get("periodos"))


def _doce_meses_yahoo(tk, cual="ttm_income_stmt"):
    """El estado de 12 meses que publica Yahoo (None si no responde)."""
    try:
        return getattr(tk, cual, None)
    except Exception:  # noqa: BLE001
        return None


def _precios_mensuales(tk, anios, esperas=(0, 4, 12)):
    """Cierres mensuales sin ajustar por dividendos. 24/12/2026 (error corregido): cuando Yahoo frena los pedidos contesta vacío y la app seguía de largo, sin
    precios viejos y por lo tanto sin mediana propia; ahora espera y vuelve a pedir. None si no hay caso (cache_seguro.conservar_medianas)."""
    import time
    ya = getattr(tk, "__dict__", {}).get("_precios_mensuales")          # se piden una sola vez por empresa
    if ya and ya[0] >= anios:
        return ya[1]
    h = None
    for s in esperas:
        if s:
            time.sleep(s)
        try:
            h = tk.history(period=f"{anios}y", interval="1mo", auto_adjust=False)
        except Exception:  # noqa: BLE001
            h = None
        if h is not None and not h.empty:
            break
        h = None
    from data import bolsas
    h = bolsas.con_historia_previa(getattr(tk, "ticker", ""), h, f"{anios}y")
    try:
        tk.__dict__["_precios_mensuales"] = (anios, h)
    except (AttributeError, TypeError):
        pass
    return h


def _ev_ebitda_propio(tk, info, result, ctx, income0, balance0, cashflow0, hist) -> None:
    """v1.5.127 (Guille 15-16/12/2026): EV/EBITDA de hoy y mediana de 5 años con data/ev_ebitda.py. Si no se puede calcular el de hoy, queda el de
    Yahoo marcado en `ev_ebitda_fuente` (y va alerta); la mediana sin 3 años queda vacía (el motor usa la referencia de respaldo)."""
    from data import ev_ebitda as EV
    activo = bool(ctx.get("activo"))
    hist = _precios_mensuales(tk, EV.MEDIANA_ANIOS + 2)      # precio de cierre sin ajustar por dividendos (solo por splits): el que tenía la acción ese día
    r = EV.valuacion(result["ticker"], income0, balance0, cashflow0, tk.quarterly_income_stmt, tk.quarterly_cashflow, tk.quarterly_balance_sheet,
                     hist, _mc_valuacion(result), sec=_ev_sec(result["ticker"]) or _sin_sec(result), fx_anio=ctx.get("fx_anio") if activo else None,
                     fxr=(ctx.get("fxr") or 1.0) if activo else 1.0, n_inv=(ctx.get("n_inv") or 1.0) if activo else 1.0,
                     precio_hoy=result.get("precio_actual"), cap_anio=lambda fin, cap: _cap_del_anio(result, fin, cap),
                     ty=_doce_meses_yahoo(tk), tyc=_doce_meses_yahoo(tk, "ttm_cashflow"))
    result["ev_ebitda_familia"] = r["familia"]
    result["ev_ebitda_detalle_familia"] = r["detalle"].get("familia")
    if r["actual"] is not None:
        result["ev_ebitda_actual"] = r["actual"]
        result["ebitda_12m"] = r.get("ebitda_12m")
        result["ev_ebitda_fuente"] = r["fuente_actual"]
    elif r["detalle"].get("ebitda_negativo"):
        # Guille 16/12/2026 (N2): EBITDA de 12 meses negativo → sin EV/EBITDA de hoy (como el P/FCF negativo); no queda el de Yahoo
        result["ev_ebitda_actual"] = None
        result["ev_ebitda_fuente"] = "sin EV/EBITDA: EBITDA de 12 meses negativo"
    elif result.get("ev_ebitda_actual") is not None:
        result["ev_ebitda_fuente"] = "Yahoo (no se pudo armar el de la app: revisar)"
        r["alertas"].append("EV/EBITDA de hoy: quedó el de Yahoo (otra definición) porque no se pudo armar el de la app.")
    result["ev_ebitda_mediana"] = r["mediana"]
    result.setdefault("historia_anual", {})["ev_ebitda"] = r["anios"]
    result.setdefault("anios_historia", {})["ev_ebitda"] = r["anios_n"]
    if r.get("fuentes_anios"):
        result["ev_ebitda_anios_fuente"] = r["fuentes_anios"]
    if r["mediana"] is None and r["anios_n"]:
        r["alertas"].append(f"EV/EBITDA con solo {r['anios_n']} años válidos (hacen falta 3): sin mediana propia.")
    if r["alertas"]:
        result.setdefault("alertas_ev", []).extend(r["alertas"])


def _calc_ev_ebitda_history(income, balance, hist, shares: float, cashflow=None, anios=None) -> list:
    """Calcula EV/EBITDA para cada año disponible (v1.5.127: EBITDA = resultado operativo + depreciación y amortización)."""
    values = []
    try:

        # Buscar deuda y caja en balance
        debt_row = (
            _find_row(balance, "total debt") or
            _find_row(balance, "long term debt") or
            _find_row(balance, "totaldebt")
        )
        cash_row = (
            _find_row(balance, "cash and cash equivalents") or
            _find_row(balance, "cash equivalents") or
            _find_row(balance, "cash", exclude=["restricted"])
        )

        for col in income.columns[:HISTORY_YEARS]:
            year = col.year if hasattr(col, 'year') else pd.Timestamp(col).year
            price = _get_annual_price(hist, year)
            if not price:
                continue

            ebitda = _ebitda_app(income, cashflow, col)

            if ebitda is None or ebitda <= 0:
                continue

            debt = _get_col_value(balance, debt_row, col) or 0
            cash = _get_col_value(balance, cash_row, col) or 0

            market_cap = price * shares
            ev = market_cap + debt - cash
            if ev <= 0:
                continue

            val = ev / ebitda
            if 0 < val < 200:
                values.append(val)
                if anios is not None:
                    anios[str(year)] = round(float(val), 2)   # v1.5.127: los años que arman la mediana (la ficha los muestra)

    except Exception as e:
        logger.debug(f"EV/EBITDA history error: {e}")
    return values


PER_NETO_FILAS = ("Net Income Common Stockholders", "Net Income", "Net Income Including Noncontrolling Interests")
PB_PATRIMONIO_FILAS = ("Stockholders Equity", "Total Equity Gross Minority Interest", "Common Stock Equity")
OPCF_FILAS = ("Operating Cash Flow", "Cash Flow From Continuing Operating Activities")
CAPEX_FILAS = ("Capital Expenditure",)


def _medianas_por_capitalizacion(tk, result, ctx, income0, balance0, cashflow0) -> dict:
    """Error de lectura corregido (21/12/2026, Guille: «lo datístico resolvelo vos»). Las medianas de P/E, P/FCF y P/B que arma la app
    cuando no vienen de Stock Analysis se calculaban precio ÷ dato por acción, con el precio de fin de año calendario ajustado por dividendos
    y la ganancia por acción sin llevar a la unidad del ADR ni ajustar por splits recientes (SNDK 1,17 por el split 8 a 1; AKO-B 136 y KEP
    1,7 por la unidad del ADR). Ahora, igual que el EV/EBITDA propio y el P/E de las continuas: capitalización al cierre del año fiscal
    (precio sin ajustar × acciones del balance × k de ev_ebitda.factor_acciones) ÷ dato total del año (resultado neto, flujo operativo −
    CAPEX, patrimonio), a dólares con el tipo de cambio del año. Misma definición del múltiplo; la unidad de la acción o del ADR ya no importa.
    -> {"per": {año: v}, "p_fcf": {...}, "p_b": {...}} (vacío si falta algo)."""
    from data import ev_ebitda as EV
    out = {"per": {}, "p_fcf": {}, "p_b": {}}
    mc = _mc_valuacion(result)
    if not mc or balance0 is None or getattr(balance0, "empty", True):
        return out
    hist = _precios_mensuales(tk, HISTORY_YEARS + 2)
    try:
        qb = tk.quarterly_balance_sheet
    except Exception:  # noqa: BLE001
        qb = None
    act = bool(ctx.get("activo"))
    fx = (ctx.get("fxr") or 1.0) if act else 1.0
    k = EV.factor_acciones(mc, result.get("precio_actual"), qb, balance0, (ctx.get("n_inv") or 1.0) if act else 1.0)
    fn = _fila_exacta(income0, PER_NETO_FILAS)
    fo, fcx = _fila_exacta(cashflow0, OPCF_FILAS), _fila_exacta(cashflow0, CAPEX_FILAS)
    fp = _fila_exacta(balance0, PB_PATRIMONIO_FILAS)
    for col in list(balance0.columns)[:HISTORY_YEARS]:
        y = col.year if hasattr(col, "year") else pd.Timestamp(col).year
        acc = EV.celda(balance0, EV.ACC_Y, col)
        precio = EV.precio_al_cierre(hist, col)
        if not (acc and precio):
            continue
        cap = _cap_del_anio(result, col, precio * acc * k)
        fx_y = ((ctx.get("fx_anio") or {}).get(y, fx)) if act else 1.0
        neto = _get_col_value(income0, fn, col) if (fn and income0 is not None and col in income0.columns) else None
        if neto and neto > 0 and 0 < cap / (neto * fx_y) < 1000:
            out["per"][str(y)] = round(float(cap / (neto * fx_y)), 2)
        if fo and cashflow0 is not None and col in cashflow0.columns:
            opcf = _get_col_value(cashflow0, fo, col)
            capex = (_get_col_value(cashflow0, fcx, col) if fcx else None) or 0
            if opcf is not None:
                fcf = opcf - abs(capex)
                if fcf > 0 and 0 < cap / (fcf * fx_y) < 1000:
                    out["p_fcf"][str(y)] = round(float(cap / (fcf * fx_y)), 2)
        pat = _get_col_value(balance0, fp, col) if fp else None
        if pat and pat > 0 and 0 < cap / (pat * fx_y) < 200:
            out["p_b"][str(y)] = round(float(cap / (pat * fx_y)), 2)
    return out


def _calc_per_history(income, balance, hist, shares: Optional[float], info: dict, anios=None) -> list:
    """Calcula PER para cada año disponible."""
    values = []
    try:
        # Buscar EPS directo o Net Income para calcularlo
        eps_row = (
            _find_row(income, "diluted eps") or
            _find_row(income, "basic eps") or
            _find_row(income, "eps")
        )
        ni_row = (
            _find_row(income, "net income common stockholders") or
            _find_row(income, "net income") or
            _find_row(income, "netincome")
        )
        # Shares del balance (para calcular EPS desde NI)
        shares_row = (
            _find_row(balance, "diluted average shares") or
            _find_row(balance, "ordinary shares number") or
            _find_row(balance, "share issued") or
            _find_row(balance, "shares outstanding")
        )

        for col in income.columns[:HISTORY_YEARS]:
            year = col.year if hasattr(col, 'year') else pd.Timestamp(col).year
            price = _get_annual_price(hist, year)
            if not price:
                continue

            eps = _get_col_value(income, eps_row, col)

            # Si no hay EPS directo, calcularlo desde NI / shares
            if eps is None and ni_row:
                ni = _get_col_value(income, ni_row, col)
                sh = _get_col_value(balance, shares_row, col) if shares_row else None
                if sh is None:
                    sh = shares  # usar shares actuales como proxy
                if ni is not None and sh and sh > 0:
                    eps = ni / sh

            if eps is not None and eps > 0:
                val = price / eps
                if 0 < val < 1000:
                    values.append(val)
                    if anios is not None:
                        anios[str(year)] = round(float(val), 2)   # v1.5.127: los años que arman la mediana (la ficha los muestra)

    except Exception as e:
        logger.debug(f"PER history error: {e}")
    return values


def _calc_pfcf_history(cashflow, balance, hist, shares: Optional[float], info: dict, anios=None) -> list:
    """Calcula P/FCF para cada año disponible."""
    values = []
    try:
        fcf_row = (
            _find_row(cashflow, "free cash flow") or
            _find_row(cashflow, "freecashflow")
        )
        # Alternativamente: Operating CF - CapEx
        opcf_row = (
            _find_row(cashflow, "operating cash flow") or
            _find_row(cashflow, "cash from operations") or
            _find_row(cashflow, "operating activities")
        )
        capex_row = (
            _find_row(cashflow, "capital expenditure") or
            _find_row(cashflow, "capex") or
            _find_row(cashflow, "purchase of property")
        )
        shares_row = (
            _find_row(balance, "diluted average shares") or
            _find_row(balance, "ordinary shares number") or
            _find_row(balance, "share issued")
        )

        for col in cashflow.columns[:HISTORY_YEARS]:
            if col not in (balance.columns if balance is not None else []):
                continue
            year = col.year if hasattr(col, 'year') else pd.Timestamp(col).year
            price = _get_annual_price(hist, year)
            if not price:
                continue

            # v1.5.127 (Guille 15/12: «tiene que ser igual»): flujo libre = operativo − CAPEX, la misma cuenta que el dato de hoy;
            # la fila «Free Cash Flow» de Yahoo queda de respaldo
            fcf = None
            if opcf_row:
                opcf = _get_col_value(cashflow, opcf_row, col)
                capex = _get_col_value(cashflow, capex_row, col) or 0
                if opcf is not None:
                    fcf = opcf - abs(capex)  # capex suele ser negativo
            if fcf is None:
                fcf = _get_col_value(cashflow, fcf_row, col)

            if fcf is None or fcf <= 0:
                continue

            sh = _get_col_value(balance, shares_row, col) if shares_row else None
            if sh is None:
                sh = shares
            if sh is None or sh <= 0:
                continue

            fcf_per_share = fcf / sh
            if fcf_per_share <= 0:
                continue
            val = price / fcf_per_share
            if 0 < val < 1000:
                values.append(val)
                if anios is not None:
                    anios[str(year)] = round(float(val), 2)   # v1.5.127: los años que arman la mediana (la ficha los muestra)

    except Exception as e:
        logger.debug(f"P/FCF history error: {e}")
    return values


def _calc_pb_history(balance, hist, shares: Optional[float], info: dict, anios=None) -> list:
    """Calcula P/B para cada año disponible."""
    values = []
    try:
        equity_row = (
            _find_row(balance, "stockholders equity") or
            _find_row(balance, "total equity gross minority interest") or
            _find_row(balance, "total equity") or
            _find_row(balance, "common stock equity")
        )
        shares_row = (
            _find_row(balance, "diluted average shares") or
            _find_row(balance, "ordinary shares number") or
            _find_row(balance, "share issued") or
            _find_row(balance, "shares outstanding")
        )

        if equity_row is None:
            return values

        for col in balance.columns[:HISTORY_YEARS]:
            year = col.year if hasattr(col, 'year') else pd.Timestamp(col).year
            price = _get_annual_price(hist, year)
            if not price:
                continue

            equity = _get_col_value(balance, equity_row, col)
            sh = _get_col_value(balance, shares_row, col) if shares_row else None
            if sh is None:
                sh = shares

            if equity is None or sh is None or sh <= 0:
                continue

            bvps = equity / sh
            if bvps <= 0:
                continue

            val = price / bvps
            if 0 < val < 100:
                values.append(val)
                if anios is not None:
                    anios[str(year)] = round(float(val), 2)   # v1.5.127: los años que arman la mediana (la ficha los muestra)

    except Exception as e:
        logger.debug(f"P/B history error: {e}")
    return values


def _calc_divy_history(tk, hist) -> list:
    """Calcula Dividend Yield histórico usando dividendos pagados."""
    values = []
    try:
        divs = tk.dividends
        if divs is None or divs.empty:
            return values

        # Normalizar timezone de dividendos
        if hasattr(divs.index, 'tz') and divs.index.tz is not None:
            divs.index = divs.index.tz_localize(None)

        min_year = hist.index[-1].year - HISTORY_YEARS + 1
        max_year = hist.index[-1].year

        for year in range(min_year, max_year + 1):
            annual_div = divs[divs.index.year == year].sum()
            price = _get_annual_price(hist, year)
            if annual_div > 0 and price and price > 0:
                val = annual_div / price
                if 0 < val < 0.5:
                    values.append(float(val))

    except Exception as e:
        logger.debug(f"DivY history error: {e}")
    return values


def calc_fair_value(result: dict, sector: str) -> dict:
    """
    Calcula el Fair Value (precio objetivo) usando múltiples métodos ponderados por sector.

    Retorna un dict con:
      - fair_value: precio objetivo ponderado en USD (o None si no hay suficientes datos)
      - fair_value_detalle: dict con precio implícito por método y su peso
      - fair_value_metodos: cantidad de métodos con precio calculado

    v1.2.50 (auditoría, decidido por el dueño):
      - Un método que da menos de 1/3 o más de 3 veces el precio YA NO se descarta: entra al promedio con el precio recortado a ese tope
        ("topeado"). Antes se descartaba y el puntaje (que sí cuenta esa métrica) y el Fair Value podían contradecirse. Siguen descartándose
        solo los datos IMPOSIBLES (RANGOS_PLAUSIBLES).
      - EV/EBITDA y EV/Ventas pasan por la deuda: precio = precio hoy × (1 + k × (mediana/actual − 1)), con k = valor de la empresa / valor de
        mercado. Con k = 1 (sin deuda ni caja, o sin dato) da lo mismo que antes.
      - El método de dividendo usa el rendimiento de Stock Analysis (la misma fuente del puntaje), no el dividendo anual de Yahoo.
      - Con solo 3 años de historia un método pesa la mitad (igual que en el puntaje).
    """
    from config.sectors import SECTOR_CONFIG, motivo_descarte, FV_RATIO_MIN, FV_RATIO_MAX, metricas_de, factor_historia

    fv_result = {
        "fair_value": None,
        "fair_value_detalle": {},
        "fair_value_metodos": 0,
        "fair_value_descartados": {},   # v1.2.11: {metodo: motivo} de lo que NO entra al promedio (solo datos imposibles desde la v1.2.50)
    }

    if sector not in SECTOR_CONFIG:
        return fv_result

    config = metricas_de(result, sector)   # v1.2.44/v1.2.50: puede traer el PEG, EV/Ventas o Rendimiento total
    precio_actual = result.get("precio_actual")
    if precio_actual is not None and precio_actual != precio_actual:
        precio_actual = None

    # k = valor de la empresa / valor de mercado (puente de deuda). Fuera de 0,2 a 5 es un dato dudoso: se usa 1 (sin ajuste).
    k = result.get("ev_sobre_cap")
    try:
        k = float(k)
        if not (0.2 <= k <= 5.0):
            k = 1.0
    except (TypeError, ValueError):
        k = 1.0
    if k != k:
        k = 1.0

    precios_metodos = {}
    descartados = fv_result["fair_value_descartados"]

    for metrica, peso in config.items():
        mediana = result.get(f"{metrica}_mediana")
        actual = result.get(f"{metrica}_actual")

        if mediana is None or mediana != mediana or mediana <= 0:
            continue

        # v1.2.11: dato imposible (moneda mezclada, etc.) -> el método no se usa
        motivo = motivo_descarte(metrica, actual, mediana)
        if motivo:
            descartados[metrica] = motivo
            continue

        if not (actual and actual > 0 and precio_actual and precio_actual > 0):
            continue

        precio_implicito = None

        if metrica in ("per", "p_fcf", "p_b", "p_ffo", "p_affo"):
            # multiplo / valor por accion: valor_por_accion = precio / multiplo_hoy; precio = mediana × valor_por_accion
            precio_implicito = mediana * (precio_actual / actual)

        elif metrica in ("ev_ebitda", "ev_ventas"):
            # v1.2.50: multiplo del valor de la EMPRESA. Valor objetivo = valor hoy × mediana/actual; al accionista le queda eso menos la deuda
            # neta. Por accion: precio × (1 + k × (mediana/actual − 1)).
            precio_implicito = precio_actual * (1.0 + k * (mediana / actual - 1.0))

        elif metrica in ("dividend_yield", "rend_total"):
            # el rendimiento sube cuando el precio baja: precio = precio hoy × (rendimiento hoy / rendimiento mediano)
            precio_implicito = precio_actual * (actual / mediana)

        elif metrica in ("peg", "ps"):
            # PEG y P/S: el precio implicito es proporcional (P/S es precio / ventas por accion)
            precio_implicito = precio_actual * (mediana / actual)

        if precio_implicito is None:
            continue

        # v1.2.50: tope en lugar de descarte. Un método que dice 0,05x o 8x el precio entra como 1/3x o 3x.
        piso, techo = precio_actual * FV_RATIO_MIN, precio_actual * FV_RATIO_MAX
        peso_ef = peso * factor_historia(result, metrica)
        entrada = {"precio": round(min(max(precio_implicito, piso), techo), 2), "peso": peso_ef}
        if precio_implicito < piso or precio_implicito > techo:
            entrada["topeado"] = "piso" if precio_implicito < piso else "techo"
            entrada["precio_sin_tope"] = round(precio_implicito, 2)
        precios_metodos[metrica] = entrada

    if not precios_metodos:
        return fv_result

    # Promedio ponderado solo con los métodos disponibles
    peso_total = sum(v["peso"] for v in precios_metodos.values())
    fv = sum(v["precio"] * v["peso"] for v in precios_metodos.values()) / peso_total

    fv_result["fair_value"] = round(fv, 2)
    fv_result["fair_value_detalle"] = precios_metodos
    fv_result["fair_value_metodos"] = len(precios_metodos)

    return fv_result


def fetch_all_tickers(tickers: list, progress_callback=None, modo_sa: Optional[str] = None) -> pd.DataFrame:
    """
    Descarga datos para una lista de tickers.
    progress_callback(i, total, ticker): función opcional para mostrar progreso.
    modo_sa: ver fetch_ticker_data.
    Retorna DataFrame con una fila por ticker.
    """
    results = []
    total = len(tickers)

    for i, ticker in enumerate(tickers):
        if progress_callback:
            progress_callback(i, total, ticker)
        logger.info(f"Fetching {ticker} ({i+1}/{total})")
        data = fetch_ticker_data(ticker, modo_sa)
        results.append(data)
        time.sleep(REQUEST_DELAY)

    return pd.DataFrame(results)


def _con_tope(func, args, segundos):
    """v1.5.43: corre func(*args) en un hilo aparte y espera como mucho `segundos`. Devuelve (terminó, resultado)."""
    import threading
    caja = {}

    def _correr():
        try:
            caja["r"] = func(*args)
        except Exception as e:  # noqa: BLE001
            caja["e"] = e
    h = threading.Thread(target=_correr, daemon=True)
    h.start()
    h.join(segundos)
    if h.is_alive():
        return False, None
    if "e" in caja:
        raise caja["e"]
    return True, caja.get("r")


def _tiene_precio(fila) -> bool:
    """v1.5.123: la bajada guarda el precio como "precio_actual" (fetch_ticker_data); desde la v1.5.43 se miraba "precio",
    así que TODAS las empresas se tomaban como vacías y se les volvía a poner el dato anterior (cache congelado desde el 05-08/11)."""
    return bool(fila) and (fila.get("precio_actual") is not None or fila.get("precio") is not None)


def respuesta_distinta(antes: Optional[dict], ahora: Optional[dict]) -> bool:
    """24/12/2026 (Eni): Yahoo a veces contesta una versión incompleta de los trimestres. La misma empresa pasaba de una bajada a otra de usar la ganancia del
    negocio que sigue a no usarla, o de un resultado operativo al otro. Si cambia alguna de esas dos cosas, se pide de nuevo antes de darlo por bueno."""
    a, b = antes or {}, ahora or {}
    if not a or not b:
        return False
    return bool(a.get("per_continuas")) and not b.get("per_continuas") or \
        bool(a.get("ev_ebitda_familia") and b.get("ev_ebitda_familia") and a["ev_ebitda_familia"] != b["ev_ebitda_familia"])


def fetch_all_tickers_seguro(tickers: list, modo_sa: Optional[str] = None, tope_seg: int = 150, respaldo: Optional[dict] = None,
                             parcial: Optional[str] = None, avisar=print, max_colgados: int = 6) -> tuple:
    """v1.5.43 (la corrida del 07/11 quedó colgada 4 horas sin decir nada): igual que fetch_all_tickers, pero
    - muestra el avance empresa por empresa,
    - si una empresa tarda más de `tope_seg` segundos, la saltea y usa su dato anterior (`respaldo`: {ticker: fila del cache anterior}),
    - si se cuelgan `max_colgados` seguidas (Yahoo no responde), deja de pedir y usa el dato anterior para el resto,
    - guarda el avance en `parcial` cada 10 empresas: si se corta, la próxima corrida del mismo día sigue desde ahí.
    Devuelve (DataFrame, {"respaldo": [...], "error": [...], "cortado": bool})."""
    import json as _json
    import os as _os
    from datetime import date as _date
    respaldo = respaldo or {}
    hoy = _date.today().isoformat()
    hechos, frescos = {}, {}
    if parcial and _os.path.exists(parcial):
        try:
            with open(parcial, encoding="utf-8") as f:
                p = _json.load(f)
            if p.get("fecha") == hoy:
                hechos = {r["ticker"]: r for r in p.get("filas", []) if r.get("ticker")}
                frescos = dict(hechos)
                if hechos:
                    avisar(f"  Sigo desde donde se cortó: {len(hechos)} empresas ya estaban bajadas hoy.")
        except Exception:  # noqa: BLE001
            hechos, frescos = {}, {}

    def _guardar():
        if not parcial:
            return
        try:
            tmp = parcial + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                _json.dump({"fecha": hoy, "filas": list(frescos.values())}, f, ensure_ascii=False, default=str)   # solo lo bajado hoy
            _os.replace(tmp, parcial)
        except Exception:  # noqa: BLE001
            pass

    usados, errores, seguidos, cortado = [], [], 0, False
    total = len(tickers)
    for i, t in enumerate(tickers, 1):
        if t in hechos:
            continue
        if cortado:
            fila = None
        else:
            t0 = time.time()
            try:
                termino, fila = _con_tope(fetch_ticker_data, (t, modo_sa), tope_seg)
            except Exception as e:  # noqa: BLE001
                termino, fila = True, None
                errores.append(f"{t}: {type(e).__name__}")
            if not termino:
                seguidos += 1
                avisar(f"  [{i:3d}/{total}] {t:7s} no respondió en {tope_seg} s: se usa su dato anterior")
                if seguidos >= max_colgados:
                    cortado = True
                    avisar(f"  {max_colgados} empresas seguidas sin respuesta: Yahoo parece trabado. Para el resto se usa el dato anterior.")
            else:
                seguidos = 0
                if _tiene_precio(fila) and respuesta_distinta(respaldo.get(t), fila):
                    time.sleep(REQUEST_DELAY)
                    try:
                        otra_ok, otra = _con_tope(fetch_ticker_data, (t, modo_sa), tope_seg)
                        if otra_ok and _tiene_precio(otra) and not respuesta_distinta(respaldo.get(t), otra):
                            fila = otra
                            avisar(f"  [{i:3d}/{total}] {t:7s} Yahoo contestó distinto que antes: se pidió de nuevo")
                    except Exception:  # noqa: BLE001
                        pass
                if _tiene_precio(fila):
                    avisar(f"  [{i:3d}/{total}] {t:7s} ok ({time.time() - t0:.0f} s)")
                elif fila:
                    avisar(f"  [{i:3d}/{total}] {t:7s} sin precio")
        if _tiene_precio(fila):
            frescos[t] = fila
        else:
            ant = respaldo.get(t)
            if ant:
                fila = dict(ant)
                usados.append(t)
            elif fila is None:
                fila = {"ticker": t}
        hechos[t] = fila
        if i % 10 == 0:
            _guardar()
        if not cortado:
            time.sleep(REQUEST_DELAY)
    _guardar()
    filas = [hechos[t] for t in tickers if t in hechos]
    return pd.DataFrame(filas), {"respaldo": usados, "error": errores, "cortado": cortado}
