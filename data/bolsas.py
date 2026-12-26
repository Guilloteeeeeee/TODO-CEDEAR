"""
CEDEARs cuya acción no cotiza en Nueva York (tanda 4, Guille 25/12/2026: «¿por qué esperarías?»): cotizan en Fráncfort, París, San Pablo, Tokio, Taiwán o
Seúl, o como ADR del mercado abierto de EE.UU. (OTC). El símbolo de BYMA no existe en Yahoo o es de OTRA empresa (DTEA es DAVIDsTEA, BAS y ADS fueron de
otras), así que nadie tiene que pedirle a Yahoo ni a Stock Analysis con el símbolo de la app: todo pasa por acá.

Regla única: hacia adentro de la app cada una se comporta como un ADR en dólares. El precio, el valor en bolsa, los dividendos y el historial se pasan a
dólares con el tipo de cambio de ese día y se llevan a la unidad que representa el CEDEAR (Samsung: el certificado de Londres son 25 acciones). Los estados
contables quedan en su moneda y los convierte data/moneda.py, como en cualquier empresa de afuera.
"""
import datetime as _dt
import re
import threading
import time
from collections import namedtuple

# yahoo: símbolo en Yahoo · moneda: la de la cotización · unidades: acciones que representa el certificado del CEDEAR (solo si se parte de la acción
# local; en los ADR del OTC ya viene por ADR) · sa: dirección en Stock Analysis (quote/…) · bolsa: nombre corto para la ficha
Bolsa = namedtuple("Bolsa", "yahoo moneda unidades sa bolsa")
REGISTRO = {
    # Alemania y Francia (euros)
    "ADS": Bolsa("ADS.DE", "EUR", 1, "etr/ADS", "Fráncfort"),
    "BAS": Bolsa("BAS.DE", "EUR", 1, "etr/BAS", "Fráncfort"),
    "BAYN": Bolsa("BAYN.DE", "EUR", 1, "etr/BAYN", "Fráncfort"),
    "EOAN": Bolsa("EOAN.DE", "EUR", 1, "etr/EOAN", "Fráncfort"),
    "MBG": Bolsa("MBG.DE", "EUR", 1, "etr/MBG", "Fráncfort"),
    "BSN": Bolsa("BN.PA", "EUR", 1, "epa/BN", "París"),
    # ADR del mercado abierto de EE.UU. (dólares)
    "DTEA": Bolsa("DTEGY", "USD", 1, "otc/DTEGY", "OTC"),
    "NSAN": Bolsa("NSANY", "USD", 1, "tyo/7201", "OTC"),
    # Asia
    "PCRF": Bolsa("6752.T", "JPY", 1, "tyo/6752", "Tokio"),
    "NEC1": Bolsa("6701.T", "JPY", 1, "tyo/6701", "Tokio"),
    "HHPD": Bolsa("2317.TW", "TWD", 2, "tpe/2317", "Londres (certificado GDR)"),
    "SMSN": Bolsa("005930.KS", "KRW", 25, "krx/005930", "Londres (certificado GDR)"),
    # Brasil (reales)
    "BBAS3": Bolsa("BBAS3.SA", "BRL", 1, "bvmf/BBAS3", "San Pablo"),
    "BPA11": Bolsa("BPAC11.SA", "BRL", 1, "bvmf/BPAC11", "San Pablo"),
    "HAPV3": Bolsa("HAPV3.SA", "BRL", 1, "bvmf/HAPV3", "San Pablo"),
    "LREN3": Bolsa("LREN3.SA", "BRL", 1, "bvmf/LREN3", "San Pablo"),
    "MGLU3": Bolsa("MGLU3.SA", "BRL", 1, "bvmf/MGLU3", "San Pablo"),
    "NATU3": Bolsa("NATU3.SA", "BRL", 1, "bvmf/NATU3", "San Pablo"),
    "PRIO3": Bolsa("PRIO3.SA", "BRL", 1, "bvmf/PRIO3", "San Pablo"),
    "RENT3": Bolsa("RENT3.SA", "BRL", 1, "bvmf/RENT3", "San Pablo"),
    "WEGE3": Bolsa("WEGE3.SA", "BRL", 1, "bvmf/WEGE3", "San Pablo"),
    "B3SA3": Bolsa("B3SA3.SA", "BRL", 1, "bvmf/B3SA3", "San Pablo"),
    "RDOR3": Bolsa("RDOR3.SA", "BRL", 1, "bvmf/RDOR3", "San Pablo"),
    "EQTL3": Bolsa("EQTL3.SA", "BRL", 1, "bvmf/EQTL3", "San Pablo"),
}

# El ADR empezó a cotizar hace poco y la empresa ya cotizaba en su bolsa: para el precio al cierre de cada año fiscal (medianas) vale la acción de origen
# en dólares, por ADR. No se usa para el gráfico del precio ni para el dato de hoy.
PREVIA = {"SKHY": Bolsa("000660.KS", "KRW", 0.1, "krx/000660", "Seúl")}

# Stock Analysis no sigue el ADR de Nissan: se usa la página de la acción de Tokio (yenes, 2 acciones por ADR)
SA_OTRA = {"NSAN": ("JPY", 2)}

# Units (certificados con varias acciones adentro) en los que Yahoo y Stock Analysis cuentan mal las acciones: cuántas acciones tiene cada unit. La
# capitalización y la ganancia por unit salen de las acciones del balance. BTG Pactual (BPAC11): 1 ordinaria + 2 preferidas; 11.587,7 millones de acciones =
# 3.862,6 millones de units. Yahoo le da 184.955 millones de reales de valor en bolsa y Stock Analysis 264.157; la cuenta, 212.016.
ACCIONES_POR_UNIT = {"BPA11": 3}

POR_ACCION = {"currentPrice", "regularMarketPrice", "previousClose", "regularMarketPreviousClose", "open", "regularMarketOpen", "dayLow", "dayHigh",
              "regularMarketDayLow", "regularMarketDayHigh", "fiftyTwoWeekLow", "fiftyTwoWeekHigh", "fiftyDayAverage", "twoHundredDayAverage", "bid", "ask",
              "dividendRate", "trailingAnnualDividendRate", "lastDividendValue", "targetHighPrice", "targetLowPrice", "targetMeanPrice",
              "targetMedianPrice", "trailingEps", "forwardEps", "epsTrailingTwelveMonths", "epsForward", "epsCurrentYear", "bookValue", "revenuePerShare",
              "totalCashPerShare", "allTimeHigh", "allTimeLow"}
EN_TOTAL = {"marketCap", "enterpriseValue", "nonDilutedMarketCap"}
ACCIONES = {"sharesOutstanding", "impliedSharesOutstanding", "floatShares"}
COLUMNAS = ("Open", "High", "Low", "Close", "Adj Close", "Dividends")
VIGENCIA_S = 600                 # el tipo de cambio de hoy se vuelve a pedir a los 10 minutos
_FX, _CANDADO = {}, threading.Lock()


def registro(ticker):
    return REGISTRO.get(str(ticker or "").upper())


def relacion_conocida(ticker):
    """Acciones por unidad del CEDEAR de las que solo cotizan en la bolsa de su país y de SK hynix (tabla data/adr_relaciones.json); None en las demás."""
    if not (es(ticker) or str(ticker or "").upper() in PREVIA):
        return None
    from data import adr
    return adr.relacion(ticker)


def es(ticker):
    return registro(ticker) is not None


def simbolo(ticker):
    """El símbolo con el que Yahoo conoce a la empresa."""
    r = registro(ticker)
    return r.yahoo if r else str(ticker)


def par(moneda):
    return f"{moneda}USD=X"


# ----------------------------------------------------------------------------------------------------------------------- tipo de cambio
def _serie(moneda, period, interval, obtener=None):
    """{fecha: dólares por unidad} de Yahoo, guardado un rato en memoria. {} si no responde."""
    k, ahora = (moneda, period, interval), time.time()
    with _CANDADO:
        g = _FX.get(k)
    if g and ahora - g[0] < VIGENCIA_S:
        return g[1]
    s = {}
    try:
        if obtener is not None:
            s = obtener(moneda, period, interval)
        else:
            import yfinance as yf
            h = yf.Ticker(par(moneda)).history(period=period, interval=interval)
            s = {i.date(): float(v) for i, v in h["Close"].dropna().items() if v > 0}
    except Exception:  # noqa: BLE001
        s = {}
    if not s:
        s = _archivo(moneda)
    if s:
        with _CANDADO:
            _FX[k] = (ahora, s)
    return s


def _archivo(moneda):
    """Respaldo: el tipo de cambio semanal guardado (data/historico/monedas.json)."""
    try:
        from data import historico as H
        d = ((H.leer("monedas.json", {}) or {}).get("monedas") or {}).get(moneda) or {}
        return {_dt.date.fromisoformat(f): float(v) for f, v in (d.get("usd_por_unidad") or {}).items() if v}
    except Exception:  # noqa: BLE001
        return {}


def en_fecha(serie, fecha, tope=45):
    """El valor de ese día o el último anterior (hasta `tope` días atrás); None si no hay."""
    f = fecha.date() if isinstance(fecha, _dt.datetime) else fecha
    if f in serie:
        return serie[f]
    for n in range(1, tope + 1):
        v = serie.get(f - _dt.timedelta(days=n))
        if v:
            return v
    return None


def dolares(moneda, fecha=None):
    """Dólares por unidad de `moneda` hoy o en una fecha (date o «aaaa-mm-dd»); 1 para el dólar; None si no se consigue."""
    if moneda == "USD":
        return 1.0
    if fecha is None:
        s = _serie(moneda, "5d", "1d")
        return s[max(s)] if s else None
    f = _dt.date.fromisoformat(str(fecha)[:10])
    return en_fecha(_serie(moneda, "max", "1d"), f)


# ----------------------------------------------------------------------------------------------------------------------- Yahoo
def convertir_info(info, ticker, r, fx):
    """El `info` de la acción local como si fuera un ADR en dólares."""
    out = dict(info or {})
    if not out or not fx:
        return out
    for k, v in list(out.items()):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        if k in POR_ACCION:
            out[k] = v * fx * r.unidades
        elif k in EN_TOTAL:
            out[k] = v * fx
        elif k in ACCIONES:
            out[k] = v / r.unidades
    if out.get("companyOfficers"):                    # las remuneraciones vienen en la moneda de la bolsa (el CEO de Samsung: 5.099 millones de wones, 3,7 de dólares)
        out["companyOfficers"] = [{**o, "totalPay": o["totalPay"] * fx} if isinstance(o.get("totalPay"), (int, float)) else o for o in out["companyOfficers"]]
    out["currency"], out["symbol"], out["simbolo_origen"], out["moneda_origen"] = "USD", str(ticker).upper(), r.yahoo, r.moneda
    return out


def convertir_historial(h, r, serie, spot=None):
    """Precios y dividendos del historial a dólares por unidad del CEDEAR, cada fecha con su tipo de cambio (`spot` para lo de hoy, por minuto)."""
    if h is None or getattr(h, "empty", True):
        return h
    fx = [spot if spot else en_fecha(serie, i) for i in h.index]
    h = h[[f is not None for f in fx]].copy()
    fx = [f for f in fx if f is not None]
    for c in COLUMNAS:
        if c in h.columns:
            h[c] = [v * f * r.unidades for v, f in zip(h[c], fx)]
    return h


def _fila(df, nombre, col=0):
    try:
        v = float(df.loc[nombre].iloc[col])
        return v if v == v else None
    except Exception:  # noqa: BLE001
        return None


def por_unit(info, ticker, tk, fx):
    """Valor en bolsa, acciones y ganancia por unit contados con las acciones del último balance y el resultado neto de los últimos 4 trimestres."""
    n = ACCIONES_POR_UNIT.get(str(ticker).upper())
    acc, precio = _fila(tk.quarterly_balance_sheet, "Ordinary Shares Number"), info.get("currentPrice") or info.get("regularMarketPrice")
    if not n or not acc or not precio:
        return info
    units, q = acc / n, tk.quarterly_income_stmt
    info["sharesOutstanding"] = info["impliedSharesOutstanding"] = units
    info["marketCap"] = precio * units
    neto = [_fila(q, "Net Income Common Stockholders", i) for i in range(4)] if q is not None else []
    if len(neto) == 4 and None not in neto:
        info["trailingEps"] = sum(neto) / units * fx
        info["trailingPE"] = precio / info["trailingEps"] if info["trailingEps"] > 0 else None
    else:
        info["trailingEps"] = info["trailingPE"] = None
    return info


class Local:
    """Un yf.Ticker de la bolsa de origen que contesta en dólares. Los estados contables y todo lo demás pasan como vienen."""

    def __init__(self, ticker, tk=None):
        self.ticker, self._r, self._ya = str(ticker).upper(), registro(ticker), {}
        if tk is None:
            import yfinance as yf
            tk = yf.Ticker(self._r.yahoo)
        self._tk = tk

    def __getattr__(self, nombre):
        return getattr(self._tk, nombre)

    @property
    def info(self):
        if "info" not in self._ya:
            r, fx = self._r, dolares(self._r.moneda)
            i = convertir_info(self._tk.info, self.ticker, r, fx)
            self._ya["info"] = por_unit(i, self.ticker, self._tk, fx) if self.ticker in ACCIONES_POR_UNIT else i
        return self._ya["info"]

    def get_info(self):
        return self.info

    @property
    def fast_info(self):
        i, crudo = self.info, self._tk.fast_info
        out = {"last_price": i.get("regularMarketPrice") or i.get("currentPrice"), "market_cap": i.get("marketCap"), "currency": "USD"}
        try:
            out["exchange"] = crudo["exchange"]
        except Exception:  # noqa: BLE001
            out["exchange"] = i.get("exchange")
        return out

    def history(self, period="1mo", interval="1d", **k):
        h, r = self._tk.history(period=period, interval=interval, **k), self._r
        if r.moneda == "USD" and r.unidades == 1:
            return h
        if r.moneda == "USD" or re.search(r"\d(m|h)$", str(interval)):
            return convertir_historial(h, r, {}, dolares(r.moneda))
        largo = "max" if str(period) not in ("5d", "1mo", "3mo", "6mo", "1y") or k.get("start") else "2y"
        return convertir_historial(h, r, _serie(r.moneda, largo, interval))      # mismas barras: el cierre de un mes, con el cambio del cierre de ese mes

    @property
    def dividends(self):
        s, r = self._tk.dividends, self._r
        if s is None or len(s) == 0 or (r.moneda == "USD" and r.unidades == 1):
            return s
        serie = {} if r.moneda == "USD" else _serie(r.moneda, "max", "1d")
        fx = [1.0 if r.moneda == "USD" else en_fecha(serie, i) for i in s.index]
        s = s[[f is not None for f in fx]].copy()
        s[:] = [v * f * r.unidades for v, f in zip(s.values, [f for f in fx if f is not None])]
        return s


def Ticker(ticker):
    """yf.Ticker para todas: el de siempre o, en las de otra bolsa, el que contesta en dólares."""
    if es(ticker):
        return Local(ticker)
    import yfinance as yf
    return yf.Ticker(str(ticker))


def con_historia_previa(ticker, hist, period="7y", interval="1mo"):
    """Historial mensual para las medianas: a un ADR recién listado se le suman los meses anteriores de su acción de origen, en dólares y por ADR."""
    r = PREVIA.get(str(ticker or "").upper())
    if not r or hist is None or getattr(hist, "empty", True):
        return hist
    try:
        import pandas as pd
        import yfinance as yf
        h = convertir_historial(yf.Ticker(r.yahoo).history(period=period, interval=interval, auto_adjust=False), r, _serie(r.moneda, "max", interval))
        corte = (hist.index[0].year, hist.index[0].month)
        h = h[[(i.year, i.month) < corte for i in h.index]].copy()
        h.index = pd.DatetimeIndex([pd.Timestamp(i.date(), tz=hist.index.tz) for i in h.index])
        return pd.concat([h[[c for c in hist.columns if c in h.columns]], hist]) if len(h) else hist
    except Exception:  # noqa: BLE001
        return hist


# ----------------------------------------------------------------------------------------------------------------------- precios del día
def pedidos(tickers):
    """Símbolos de Yahoo para una lista de la app: los de otra bolsa van con el suyo y se suman los tipos de cambio que hagan falta."""
    out, monedas = [], []
    for t in tickers:
        r = registro(t)
        out.append(r.yahoo if r else t)
        if r and r.moneda != "USD" and r.moneda not in monedas:
            monedas.append(r.moneda)
    return out + [par(m) for m in monedas]


def a_dolares(crudo, tickers):
    """{símbolo de Yahoo: (precio, fecha, variación %)} → {ticker de la app: (dólares por unidad del CEDEAR, fecha, variación en su bolsa)}."""
    out = {}
    for t in tickers:
        r = registro(t)
        if r is None:
            if t in crudo:
                out[t] = crudo[t]
            continue
        v, fx = crudo.get(r.yahoo), (1.0,) if r.moneda == "USD" else crudo.get(par(r.moneda))
        if v and v[0] and fx and fx[0]:
            out[t] = (v[0] * fx[0] * r.unidades,) + tuple(v[1:])
    return out


# ----------------------------------------------------------------------------------------------------------------------- Stock Analysis
_STOCKS = re.compile(r"^https://stockanalysis\.com/stocks/([^/?#]+)")


def url_sa(url):
    """La dirección de Stock Analysis que corresponde: stocks/ads/… → quote/etr/ADS/…. Las demás quedan igual."""
    m = _STOCKS.match(str(url))
    r = registro(m.group(1)) if m else None
    return url[:m.start(1) - len("stocks/")] + "quote/" + r.sa + url[m.end(1):] if r else url


def sa_a_dolares(ticker, valor, fecha=None, por_accion=False):
    """Un monto que Stock Analysis publica en la moneda de la bolsa de origen → dólares: total (capitalización) o, con `por_accion`, el dividendo o el
    precio de una acción, por unidad del CEDEAR. `fecha` = la del dato (sin fecha, el tipo de cambio de hoy)."""
    r = registro(ticker)
    if valor is None or not r:
        return valor
    mon, unidades = SA_OTRA.get(str(ticker).upper(), (r.moneda, r.unidades))
    fx = dolares(mon, fecha)
    return valor * fx * (unidades if por_accion else 1) if fx else None


_MONTO = re.compile(r"(?:^|[^\d.,])(\d[\d,]*(?:\.\d+)?)")


def monto(texto):
    """El número de un importe en cualquier moneda («€2.80», «0.90 BRL», «5,347.00 KRW», «¥40.00») o None."""
    m = _MONTO.search(" " + str(texto or ""))
    return float(m.group(1).replace(",", "")) if m else None
