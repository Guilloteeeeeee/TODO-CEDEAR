"""
Segunda opinión (Guille, 27/12/2026: «esto me gusta, habría que ver de aplicarlo y cómo, tratando de extrapolarlo a los otros múltiplos»): los mismos
múltiplos de la valoración, con lo que los analistas esperan para los próximos 12 meses en lugar de lo ya publicado, y cada uno contra su propia historia
hecha de la misma manera. No cambia el puntaje, la categoría ni el Fair Value: es otra lectura, al lado. Método y pruebas: auditoria/pronosticos/LEEME.md.

Cómo se llega de la ganancia y las ventas (lo único que se pronostica gratis) a los demás renglones:
  - P/E: directo.
  - EV/EBITDA: el EBITDA de hoy + lo que cambiaría la ganancia ajustada, antes de impuestos + la depreciación, que crece con las ventas.
  - P/FCF: el flujo libre de hoy + lo que cambiaría la ganancia ajustada (es el menos preciso: ver LEEME.md).
  - P/Book: el patrimonio de hoy + la ganancia que viene − dividendos y recompras.
  - P/FFO y P/AFFO (los REIT): lo que la empresa y los analistas esperan del FFO, cargado con su fuente (data/ffo_reit.json, «esperado»); su ganancia no sirve.
  - EV/Ventas: directo.
  - Dividendo y PEG quedan como están: uno es lo que la empresa paga y el otro ya lleva lo que esperan los analistas.
Tres analistas o más. Los que dicen cuánto cambiaría la ganancia son tres cálculos y vale el del medio (`tres_mediciones`).

La historia adelantada: la verdadera del P/E donde Stock Analysis la publica; en lo demás, la mediana de siempre ÷ lo que esa empresa suele crecer.

`calcular_adelantados.py` arma data/adelantados.json; la app solo lee ese archivo (`de`) y lo pone al precio de hoy.
"""
import datetime as _dt
import json
import math
import os
import re
import statistics as _st

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adelantados.json")
MIN_ANALISTAS = 3
BAJARON = -0.10                     # en 90 días bajaron el pronóstico más de 10 %: no se cuenta la suba (regla 4, Guille 27/12/2026)
SUELE = {"per": 0.10, "p_fcf": 0.10, "ev_ebitda": 0.08, "p_b": 0.06, "p_ffo": 0.06, "p_affo": 0.06, "ev_ventas": 0.08}      # la mitad pareja de «lo que suele crecer»
UN_SOLO_CALCULO = 0.6               # con un solo cálculo, un cambio de más de 60 % no se usa, salvo que las ventas esperadas lo acompañen
TESTIGO = 0.5                       # … con la mitad de ese cambio o más (Broadcom: ganancia +83 %, ventas +56 %; Nissan: +67 % y +2 %, no)
BASE_CASI_CERO = 2.0                # si la ganancia se multiplicaría por más de 3, la de hoy es casi cero y el porcentaje no dice nada (Natura: +1.485 %)
PARECIDA = 1.30                     # de las tres mediciones, la del medio vale si otra le da parecido (hasta 30 % de diferencia)
# Su P/E va con otra contabilidad que la de los analistas: se mide contra lo que ganó con la de ellos, que es la de la ficha (MUFG: la de EE.UU. y la japonesa; ING: 2,78 euros
# en 2025 para Stock Analysis y 2,12 para el banco y sus analistas)
CUENTA_PROPIA = {"MUFG", "ING"}
# El pronóstico es de otra empresa que la que cotiza hoy. Siemens: 11,76 euros por acción en 2026 con Healthineers y 9,27 sin ella; en 2027 espera 10,20 a 10,80 sin ella
# (comunicado del 12/11/2026). Cómo detectar otra: las ventas esperadas bajan más de 15 % de un ejercicio al otro y la ganancia, menos de la mitad.
OTRA_EMPRESA = {"SIEGY"}
MISMA_EMPRESA = 0.15                # en las que se partieron hace poco: los dos ejercicios de los analistas son de la que quedó si las ventas no saltan más de 15 %
DISTANCIA = 10                      # puntos: lo que se equivoca la historia reconstruida (12 % en el múltiplo); con menos, las dos opiniones coinciden
MIN_PARTE = 0.3                     # si se puede adelantar menos de un tercio del puntaje, no hay segunda opinión
VIEJO = 300                         # días: si los últimos 12 meses publicados terminan antes, los que vienen se cuentan desde hoy
VIGENCIA = 130                      # días: el mismo plazo que las estimaciones del score de dividendos
# Bolsas de origen que no están en data/moneda_dividendo.LOCAL (ahí van solo las que hacen falta para el dividendo)
MAS_ORIGEN = {"HSBC": "HSBA.L", "BAK": "BRKM5.SA", "SID": "CSNA3.SA", "STLA": "STLAM.MI", "VOD": "VOD.L", "DEO": "DGE.L", "AZN": "AZN.L", "BHP": "BHP.AX",
              "RIO": "RIO.L", "EQNR": "EQNR.OL", "CX": "CEMEXCPO.MX", "BP": "BP.L", "SHEL": "SHEL.L", "NG": "NG.TO", "LAR": "LAR.TO", "LAC": "LAC.TO", "BB": "BB.TO"}
_MEMO = {}


# --------------------------------------------------------------------------------------------------------------------- lo que lee la app
def cargar(ruta=None):
    ruta = ruta or RUTA
    try:
        clave = (ruta, os.path.getmtime(ruta))
        if clave not in _MEMO:
            _MEMO.clear()
            with open(ruta, encoding="utf-8") as f:
                _MEMO[clave] = json.load(f)
        return _MEMO[clave]
    except (OSError, ValueError):
        return {}


def _n(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def puntos(mediana, actual):
    """La misma escala del puntaje de la app (scoring/engine._score_metrica)."""
    return 100.0 / (1.0 + math.exp(-4.0 * (mediana / actual - 1.0)))


def de(row, datos=None, hoy=None):
    """{"score", "categoria", "color", "valores": {múltiplo: adelantado}, "medianas", "parte", "analistas"} al precio de hoy, o None si no hay segunda opinión."""
    d = datos if datos is not None else cargar()
    x = (d.get("datos") or {}).get(row.get("ticker")) if hasattr(row, "get") else None
    if not x:
        return None
    try:
        if ((hoy or _dt.date.today()) - _dt.date.fromisoformat(d["fecha"])).days > VIGENCIA:
            return None
    except (KeyError, ValueError, TypeError):
        return None
    det, precio = row.get("detalle"), _n(row.get("precio_actual"))
    det = det if isinstance(det, dict) else {}
    suma, pesos, adel, val, med = 0.0, 0.0, 0.0, {}, {}
    for m, y in x["multiplos"].items():
        q = det.get(m) if isinstance(det.get(m), dict) else {}
        a, s = _n(q.get("actual")), _n(q.get("score"))
        if y.get("ade") is None:                                # queda con lo publicado
            if s is None:
                continue
            suma, pesos = suma + s * y["peso"], pesos + y["peso"]
            continue
        k = a / y["hoy"] if (a and y.get("hoy")) else (precio / x["precio"] if precio and x.get("precio") else 1.0)       # al precio de hoy
        v = y["ade"] * k
        if v <= 0:
            continue
        val[m], med[m] = v, y["mediana"]
        suma, pesos, adel = suma + puntos(y["mediana"], v) * y["peso"], pesos + y["peso"], adel + y["peso"]
    if not pesos or adel / pesos < MIN_PARTE:
        return None
    from data import valor_ventas as VV
    from scoring.engine import get_categoria_label
    s, base = round(suma / pesos, 1), _n(row.get("score_total"))
    if row.get("por_ventas") is True:
        s = min(max(s, VV.TOPE[0]), VV.TOPE[1])
    igual = base is not None and abs(s - base) < DISTANCIA                # menos que el error de la cuenta: las dos opiniones coinciden
    cat, color = (row.get("categoria"), row.get("color_hex")) if igual else get_categoria_label(s)[:2]
    return {"score": s, "categoria": cat, "color": color, "coincide": igual, "valores": val, "medianas": med, "parte": adel / pesos, "analistas": x.get("analistas")}


def lado(score):
    s = _n(score)
    return None if s is None else "barata" if s >= 58 else "razonable" if s >= 42 else "cara"


def contradice(row, opinion):
    """¿Las dos opiniones dicen cosas distintas? Cambia de lado (barata, razonable, cara) y se mueve DISTANCIA puntos o más. -> "barata", "cara", "razonable" (lo que
    dice la segunda) o "" """
    a = _n(row.get("score_total"))
    if not opinion or a is None or opinion["coincide"] or lado(a) == lado(opinion["score"]):
        return ""
    return lado(opinion["score"])


# --------------------------------------------------------------------------------------------------------------------------- la cuenta
def bolsa_de_origen(ticker):
    """El símbolo de Yahoo en la bolsa donde la empresa nació, si es otro que el del certificado (HSBC: HSBA.L), o None."""
    from data import bolsas, moneda_dividendo as M
    if ticker in bolsas.REGISTRO:                                    # ya se baja de su bolsa: es la única en la que cotiza
        return None
    y = MAS_ORIGEN.get(ticker) or M.LOCAL.get(ticker)
    return y if y and y.upper() != str(ticker).upper() else None


def ganancia_limpia(est, x=None, cifra=None, limpiar=True):
    """{período: ganancia por acción sin lo de una sola vez}, en la moneda y la unidad de la ficha. «hoy» = los últimos 12 meses, que son el último ejercicio cuando la
    empresa lo acaba de cerrar. `x` = lo de data/limpieza_sa.json; `cifra` = las cifras ajustadas que publica la empresa (E.ON, Bayer, Equatorial y BASF)."""
    from data import limpieza as LI
    r = (est or {}).get("resultados") or {}
    d = next((q[1] for q in r.get("filas") or [] if q[0] == "Ganancia por acción (diluida)"), None) or []
    e = {("hoy" if "TTM" in str(k) else str(k)): v for k, v in zip(r.get("anios") or [], d) if v is not None}
    o = dict(e)
    if cifra:
        o = {"hoy": cifra["hoy"]["neto"] / cifra["acciones"],
             **{k: v["neto"] / (v.get("acciones") or cifra["acciones"]) for k, v in cifra["anios"].items() if v.get("neto")}}
    elif limpiar and x and x.get("inc"):
        try:
            g = LI.ganancias(x)
        except (KeyError, TypeError):
            g = {}
        for k, v in e.items():
            i, li = g.get(k) or (None, None)
            if i and li is not None and v and (v > 0) == (i > 0):
                o[k] = v * li / i                                    # la parte limpia, con la misma cantidad de acciones
    anios = [k for k in o if k != "hoy"]
    if "hoy" not in o and anios:
        o["hoy"] = o[max(anios)]
    return o


def ffo_esperado(ticker, hoy=None, ruta=None):
    """Cuánto crecería el FFO por acción de un REIT en 12 meses (data/ffo_reit.json, «esperado»), o None si no está o venció."""
    try:
        with open(ruta or os.path.join(os.path.dirname(RUTA), "ffo_reit.json"), encoding="utf-8") as f:
            e = json.load(f)["datos"][ticker]["esperado"]
        return e["crecimiento"] if ((hoy or _dt.date.today()) - _dt.date.fromisoformat(e["cargado"])).days <= VIGENCIA else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def pronostico(e):
    """El pronóstico de la bolsa donde más analistas la siguen: el del certificado de Nueva York o el de su bolsa de origen (HSBC: 2 y 13)."""
    n = lambda x: max((x.get("contable") or {}).get("analistas") or 0, (x.get("ajustado") or {}).get("analistas") or 0)      # noqa: E731
    e = e or {}
    o = e.get("origen") or {}
    return ({**o, "fecha": e.get("fecha")}, n(o)) if n(o) > n(e) else (e, n(e))


def informados(x):
    """[(fecha, ganancia)] de los últimos trimestres que informó la empresa, con esa misma cuenta (Yahoo, «earnings history»)."""
    q = [(_dt.date.fromisoformat(k), _n(v)) for k, v in ((x or {}).get("informados") or {}).items()]
    return sorted((f, v) for f, v in q if v is not None)


def doce_meses(x, cierre, desde):
    """Los 12 meses que siguen a `desde` (el último trimestre publicado). Con los trimestres que ya informó, la cuenta es exacta: a lo que esperan para el ejercicio en
    curso se le resta lo que ya ganó, y del que viene entra la parte que falta para los 12 meses (Gilead: esperan −0,99 para todo 2026 por un gasto de junio; para
    los tres meses que quedan, +1,18). Sin ellos, por el tiempo: lo que queda del ejercicio en curso y el resto, del que viene."""
    if not x or x.get("actual") is None or x.get("proximo") is None or not cierre:
        return None
    c = _dt.date.fromisoformat(cierre)
    w = min(max((c - desde).days / 365, 0), 1)
    ya = [v for f, v in informados(x) if c - _dt.timedelta(days=345) < f <= desde + _dt.timedelta(days=20)]
    if ya and len(ya) == round((1 - w) * 4):
        s, parte = sum(ya), 1 - w
        if x["actual"] > 0 and s > 0:                       # los trimestres no pesan lo mismo (Target vende más en las fiestas): la parte que tuvieron este año
            parte = min(max(s / x["actual"], 0.6 * parte), 1.4 * parte, 1.0)
        return x["actual"] - s + parte * x["proximo"]
    return w * x["actual"] + (1 - w) * x["proximo"]


def ya_pasados(x, cierre, fin):
    """Los últimos 12 meses publicados, con la cuenta de los analistas: la suma de los cuatro trimestres que informó o, si no están, parte del último ejercicio y parte
    del que está en curso."""
    if not x or not fin:
        q = []
    else:
        f = _dt.date.fromisoformat(str(fin)[:10])
        q = [z for z in informados(x) if z[0] <= f + _dt.timedelta(days=20)][-4:]
        q = q if len(q) == 4 and (f - q[-1][0]).days <= 20 and 250 <= (q[-1][0] - q[0][0]).days <= 300 else []
    if q:
        return sum(v for _, v in q)
    if not x or x.get("anterior") is None or x.get("actual") is None or not cierre:
        return None
    f = min(max(1 - (_dt.date.fromisoformat(cierre) - _dt.date.fromisoformat(str(fin)[:10])).days / 365, 0), 1) if fin else 0
    return (1 - f) * x["anterior"] + f * x["actual"]


class Empresa:
    """Lo que hace falta de una empresa para la cuenta. `fila` = la del cache; `est` = estados guardados; `limpia` = {período: ganancia por acción sin lo de una
    sola vez} en la unidad de la ficha; `sa` = P/E adelantado de Stock Analysis {"hoy", "2025"…}; `relacion` = acciones por ADR; `industria` = P/E adelantado ÷ P/E de su
    industria, para las que se comparan con ella; `ffo` = lo que crecería el FFO de un REIT."""

    def __init__(self, fila, est, limpia, e, sa=None, relacion=1.0, usd_moneda=None, industria=0.85, ffo=None, x=None):
        self.x = x or {}
        self.r, self.est, self.o, self.sa, self.rel, self.ind, self.ffo = fila, est or {}, limpia or {}, sa or {}, relacion or 1.0, industria, ffo
        self.e, self.n = pronostico(e)
        self.usd = usd_moneda or (lambda m: 1.0 if m == "USD" else None)
        self.e = {**self.e, "cierre": self.ejercicio_en_curso()}
        m = re.search(r"fx spot ([\d.]+)", str(fila.get("moneda_nota") or ""))
        self.fx = float(m[1]) if m else 1.0
        self.hoy = _dt.date.fromisoformat(self.e["fecha"]) if self.e.get("fecha") else _dt.date.today()
        self.uf = max((k for k in self.o if k != "hoy"), default=None)
        self.fin = self.fin_del_pe()
        # Los 12 meses que vienen se cuentan desde el último trimestre publicado, no desde hoy: es contra lo que se comparan (los últimos 12 meses publicados). Contando desde
        # hoy entraban 15 meses de crecimiento. Así se midió en la prueba histórica (justo_10) y así cuenta Stock Analysis su P/E adelantado.
        f = _dt.date.fromisoformat(self.fin) if self.fin else None
        self.desde = f if f and 0 <= (self.hoy - f).days <= VIEJO else self.hoy

    def ejercicio_en_curso(self):
        """Cuándo termina el ejercicio que Yahoo llama «en curso». Si la fecha ya pasó y las ventas del «año anterior» no son las del ejercicio previo, ese año ya se publicó
        y la fecha quedó vieja: es un año más tarde. Broadcom: 31/10/2026 con ventas anteriores de 106.531 millones, que ya son las de 2026 (las de 2025 fueron 63.887)."""
        c, v = self.e.get("cierre"), (self.e.get("ventas") or {}).get("anterior")
        if not c or not v or c >= str(self.e.get("fecha") or ""):
            return c
        mia = self.fila("resultados", "Ingresos").get(str(int(c[:4]) - 1))
        return f"{int(c[:4]) + 1}{c[4:]}" if mia and abs(v / mia - 1) > 0.10 else c

    def fin_del_pe(self):
        """Hasta qué mes llegan los 12 meses del P/E. Stock Analysis suele tener un trimestre más que el paquete de Yahoo (Micron, Costco, Nike, Broadcom): si se mide
        contra el trimestre anterior, se cuenta dos veces lo que ya creció (Micron: +150 % y es +90 %)."""
        f, c = str(self.est.get("fin_12m") or "")[:10] or None, self.e.get("cierre")
        if not f and c and self.uf:
            f = f"{int(c[:4]) - 1}{c[4:]}" if int(c[:4]) - 1 >= int(self.uf) else None
        if not f:
            return None
        f, sa = _dt.date.fromisoformat(f if f[5:] != "02-29" else f[:8] + "28"), ((self.x.get("inc") or self.x.get("sin") or {}).get("Revenue") or {})
        mia = self.fila("resultados", "Ingresos")
        a = max((k for k in mia if k != "hoy" and sa.get(k)), default=None)
        if a and sa.get("hoy") and mia[a] and abs((sa["hoy"] / sa[a]) / (mia.get("hoy", mia[a]) / mia[a]) - 1) > 0.003:
            while (self.hoy - f).days > 100:
                f += _dt.timedelta(days=91)
        return f.isoformat()

    def crecio(self):
        """Cuánto ganó en los 12 meses del P/E contra el último ejercicio, con la misma ganancia que usa el P/E (la limpia donde la informada se aleja más de 25 %)."""
        from data import limpieza as LI
        if self.x.get("inc") and self.uf and not self.r.get("per_continuas"):
            g = LI.ganancias(self.x)
            v = [(li if LI.se_aleja(i, li) else i) for i, li in (g.get(k) or (None, None) for k in ("hoy", self.uf))]
            if all(z and z > 0 for z in v):
                return v[0] / v[1] if 0.1 <= v[0] / v[1] <= 10 else None         # de casi cero a normal, o al revés: no es un crecimiento (PetroRio)
        a, b = self.o.get("hoy"), self.o.get(self.uf)
        return a / b if a and b and a > 0 and b > 0 else None

    def pasados(self, x):
        """Los últimos 12 meses con la cuenta de los analistas. En las que se partieron hace poco el año anterior es de la empresa entera: vale el ejercicio en curso, si
        ya es de la que quedó, como el que viene (Honeywell, FedEx y DuPont; International Paper no: sus ventas de 2026 todavía suman DS Smith)."""
        if self.r.get("escision_proforma") is True:
            v = self.e.get("ventas") or {}
            return (x or {}).get("actual") if v.get("actual") and v.get("proximo") and abs(v["proximo"] / v["actual"] - 1) <= MISMA_EMPRESA else None
        return ya_pasados(x, self.e.get("cierre"), self.fin)

    def proximos(self, x):
        """Los 12 meses que siguen a los que cuenta `pasados`: en las que se partieron hace poco, el ejercicio que viene entero contra el que está en curso."""
        if self.r.get("escision_proforma") is True:
            return (x or {}).get("proximo")
        return doce_meses(x, self.e.get("cierre"), self.desde)

    def fila(self, grupo, rotulo):
        r = self.est.get(grupo) or {}
        d = next((x[1] for x in r.get("filas") or [] if x[0] == rotulo), None) or []
        return {("hoy" if "TTM" in str(k) else str(k)): v for k, v in zip(r.get("anios") or [], d) if v is not None}

    def ultimo(self, grupo, rotulo):
        d = self.fila(grupo, rotulo)
        return d.get("hoy", d[max(d)] if d else None)

    def unidad(self, suya, mia):
        """Del pronóstico a la unidad de la ficha (moneda y acciones por ADR): la que mejor cierra con el último ejercicio cerrado. Vista y Gold Fields presentan en dólares
        y sus analistas de la bolsa de origen pronostican en pesos mexicanos y en rands."""
        mf, me = self.e.get("moneda") or "USD", self.r.get("moneda_estados") or "USD"
        otra = self.usd(mf) / self.fx if mf not in ("USD", me) and self.usd(mf) else None
        if self.fx == 1.0 and self.rel == 1 and me == "USD" and not otra:
            return 1.0
        if not suya or not mia or suya <= 0 or mia <= 0:
            return None
        u = {otra, otra * self.rel} if otra else {1.0, self.rel} if mf == me else {1.0, self.rel, 1 / self.fx, self.rel / self.fx}     # la misma moneda: solo el certificado
        return min(u, key=lambda z: abs(math.log(mia / (suya * z))))

    def pe(self):
        """El P/E de hoy, si la app lo usa. Uno que descartó (Block, GE Vernova, Nissan, Palo Alto: ganancia de hoy casi cero o de una sola vez) tampoco sirve de base acá."""
        q = (self.r.get("detalle") or {}).get("per") or {}
        p = _n(self.r.get("per_actual"))
        return p if p and p > 0 and q.get("estado") == "ok" and q.get("score") is not None else None

    def lo_que_ganaria(self):
        """(cuenta oficial, cuenta ajustada): la ganancia por acción que esperan para los próximos 12 meses, en dólares y por certificado, o None."""
        c, a, o = self.e.get("contable") or {}, self.e.get("ajustado") or {}, []
        eps, partida = self.fila("resultados", "Ganancia por acción (diluida)"), self.r.get("escision_proforma") is True
        y = [self.proximos(z) if (z.get("analistas") or 0) >= MIN_ANALISTAS else None for z in (c, a)]
        k = 1.0 if partida else self.unidad(c.get("anterior"), eps.get(self.uf)) or self.unidad(y[0], self.o.get("hoy")) or self.unidad(a.get("anterior"), self.o.get(self.uf))
        return tuple(z * k * self.fx if z is not None and k else None for z in y)

    def tres_mediciones(self):
        """Cuánto cambiaría la ganancia en 12 meses, medido de tres maneras (como la presión: vale la del medio):
          ajustada: lo que esperan contra lo que ya ganó, las dos sin gastos de una sola vez (la cuenta de los analistas);
          contable: lo que esperan, con la cuenta oficial, contra la ganancia del P/E que muestra la app;
          cruzada: lo que esperan que crezca desde el último ejercicio, menos lo que ya creció la nuestra."""
        c, a, cierre, v = self.e.get("contable") or {}, self.e.get("ajustado") or {}, self.e.get("cierre"), {}
        px, pe = _n(self.r.get("precio_actual")), self.pe()
        x = self.proximos(a) if (a.get("analistas") or 0) >= MIN_ANALISTAS else None
        b, partida = self.pasados(a), self.r.get("escision_proforma") is True
        if x is not None and b and b > 0:
            v["ajustada"] = x / b - 1
        y = self.lo_que_ganaria()[0]
        if y is not None and self.r.get("ticker") in CUENTA_PROPIA:
            b = self.fila("resultados", "Ganancia por acción (diluida)").get("hoy")
            if b and b > 0:
                v["contable"] = y / (b * self.fx) - 1
        elif y is not None and px and pe:
            v["contable"] = y / (px / pe) - 1
        # el «año anterior» de los analistas y nuestro último ejercicio tienen que ser el mismo (Deere, Broadcom, Applied Materials, Analog Devices y HP ya publicaron 2026 y Yahoo no lo cargó)
        mismo = cierre and self.uf and int(self.uf) == int(cierre[:4]) - 1 - (1 if cierre[5:7] == "01" and int(cierre[8:10]) <= 7 else 0)
        z = self.crecio() if pe else None
        if x is not None and mismo and not partida and (a.get("anterior") or 0) > 0 and z:
            v["cruzada"] = (x / a["anterior"]) / z - 1
        return v

    def ganancia(self, cruda=False):
        """Cuánto cambiaría la ganancia en 12 meses (0,05 = 5 %) o None si no hay una medición en la que confiar. Vale la del medio, si otra de las tres le da parecido (si
        ninguna se parece pero las tres van para el mismo lado, la más chica; si no, la de la cuenta de los analistas, que es la que se probó con la historia: Trip.com, −3,
        +30 y +94 %; Constellation, +5, +42 y −52 %); con dos, la más chica (si una sube y la otra baja,
        el promedio, solo si se parecen); con una, hasta 60 % o con las ventas acompañando. Y nunca más que lo que espera nadie:
        ni la cuenta oficial ni la ajustada (Alibaba: la del medio daba +60 % y con ninguna de las dos pasa de +19 %). `cruda` = sin la regla de los recortes."""
        m = self.tres_mediciones()
        v = sorted(m.values())
        cerca = lambda p, q: max(1 + p, 0.01) / max(1 + q, 0.01) <= PARECIDA                    # noqa: E731
        px, pe, (c, a) = _n(self.r.get("precio_actual")), self.pe(), self.lo_que_ganaria()
        # el tope pide la cuenta oficial, que es la del P/E: la ajustada sola es otra ganancia (Berkshire: la operativa, sin lo que suben sus acciones)
        tope = max(c, a or 0.0, 0.0) / (px / pe) - 1 if c is not None and px and pe and self.r.get("ticker") not in CUENTA_PROPIA else 99.0
        if not v or self.sin_testigo(v) or self.r.get("ticker") in OTRA_EMPRESA:
            return None
        if len(v) == 3:
            if cerca(v[1], v[0]) or cerca(v[2], v[1]):
                g = v[1]
            elif v[0] >= 0 or v[2] <= 0:                      # no coinciden en cuánto, pero las tres van para el mismo lado: la más chica (AMD: +83, +147 y +233 %)
                g = min(v, key=abs)
            elif tope < 0:                                    # no coinciden, pero nadie espera que gane lo que ya ganó (NextEra: 5,55 dólares, y esperan 4,37)
                g = tope
            else:                                             # justo_10_medida.py midió esta: lo que esperan contra lo que ya ganó, las dos en la cuenta de ellos
                g = m["ajustada"]
        elif len(v) == 2:
            if (v[0] < 0) != (v[1] < 0) and not cerca(v[1], v[0]):
                return tope if tope < 0 else None
            g = min(v, key=abs) if (v[0] < 0) == (v[1] < 0) else sum(v) / 2
        else:
            g = v[0]
        g = max(min(g, tope), -0.95)
        if g > BASE_CASI_CERO:
            return None
        return 0.0 if g > 0 and not cruda and self.lo_bajaron() else g

    def sin_testigo(self, v=None):
        """¿Hay un solo cálculo de la ganancia, dice un cambio muy grande y nadie más lo confirma? Lo confirman las ventas esperadas, si crecen al menos la mitad (Broadcom),
        o el P/E adelantado que publica Stock Analysis, si da la misma ganancia con hasta 15 % de diferencia (Uber: 4,09 dólares contra 4,35)."""
        v = list(self.tres_mediciones().values()) if v is None else v
        if len(v) != 1 or abs(v[0]) <= UN_SOLO_CALCULO:
            return False
        px, a, y = _n(self.r.get("precio_actual")), _n(self.sa.get("hoy")), [z for z in self.lo_que_ganaria() if z]
        otra = bool(px and a and a > 0 and any(abs(px / a / z - 1) <= 0.15 for z in y if z > 0))
        return not otra and (self.ventas() or 0) * (1 if v[0] > 0 else -1) < TESTIGO * abs(v[0])

    def lo_bajaron(self):
        h, p = (self.e.get("hace_90") or {}).get("proximo"), self.e.get("proximo")
        return bool(h and h > 0 and p is not None and p / h - 1 < BAJARON)

    def ventas(self):
        """Cuánto crecerían las ventas en 12 meses, de dos maneras, y vale la más prudente: contra las de los últimos 12 meses, y un ejercicio contra el otro. La primera
        sola se equivoca cuando Yahoo trae un trimestre como si fuera el año (Honda, Nissan, Panasonic) o cuando la empresa compró o separó un negocio (Skyworks)."""
        v = self.e.get("ventas") or {}
        x, b = self.proximos(v), self.pasados(v)
        if not x or not v.get("actual") or v["actual"] <= 0 or (b is None and self.r.get("escision_proforma") is True):
            return None
        c = [v["proximo"] / v["actual"] - 1] + ([x / b - 1] if b and b > 0 else [])
        g = 0.0 if min(c) < 0 < max(c) else min(c, key=abs)
        return max(min(g, 1.5), -0.6)

    def en_dolares(self, cruda=False):
        """(ganancia de 12 meses, cuánto cambiaría), en dólares y del total de la empresa, o (None, None) si no se puede."""
        cap, pe = _n(self.r.get("market_cap")), self.pe()
        if not cap:
            return None, None
        if pe:
            g = self.ganancia(cruda)
            return cap / pe, (cap / pe * g if g is not None else None)
        return self.ajustada(cruda)

    def ajustada(self, cruda=False):
        """Lo mismo con la ganancia ajustada (sin gastos de una sola vez ni la amortización de lo que compró) de los dos lados: es la que se parece al EBITDA y a la caja.
        Contra lo que los analistas pronostican directo para el EBITDA (8 empresas, 27/12/2026), 2 % de diferencia típica; sin adelantar, 12 %."""
        cap, px, c = _n(self.r.get("market_cap")), _n(self.r.get("precio_actual")), self.e.get("ajustado") or {}
        if (c.get("analistas") or 0) < MIN_ANALISTAS:
            c = self.e.get("contable") or {}
        x, b = self.proximos(c), self.pasados(c)
        if x is None or b is None or (c.get("analistas") or 0) < MIN_ANALISTAS or not cap or not px:
            return None, None
        u = 1.0 if self.r.get("escision_proforma") is True else self.unidad(c.get("anterior"), self.o.get(self.uf))
        if u:
            k = u * self.fx
        else:                                                    # perdió plata el último ejercicio: por la moneda y las acciones por ADR
            us = self.usd(self.e.get("moneda") or "USD")
            k = us * (self.rel if self.e.get("simbolo") else 1.0) if us else None        # en su bolsa de origen viene por acción
        if not k:
            return None, None
        d = x - b
        return b * k * cap / px, (0.0 if d > 0 and not cruda and self.lo_bajaron() else d) * k * cap / px

    def del_negocio(self, cruda=False):
        """El cambio que va al EBITDA y a la caja: de las dos cuentas, la más chica (si una sube y la otra baja, ninguno). La contable exagera cuando la empresa viene de
        gastos por una compra (Abbott); la ajustada, cuando los analistas cuentan como gasto la investigación comprada (Gilead, Merck). Sin una ganancia medible (hoy
        pierde, las mediciones no coinciden o hay una sola y salta) no se deduce nada: esos métodos quedan contra su historia."""
        if self.ganancia(cruda) is None:
            return None
        a, b = self.en_dolares(cruda)[1], self.ajustada(cruda)[1]
        if a is None or b is None:
            return a if b is None else b
        return 0.0 if min(a, b) < 0 < max(a, b) else min(a, b, key=abs)

    def suele(self, m, serie):
        """Lo que suele crecer por año: mitad lo que creció en sus años guardados, mitad un crecimiento parejo. Es lo que mejor reconstruye la historia verdadera
        del P/E adelantado (175 empresas: correlación 0,78, del mismo lado en 80 de cada 100)."""
        y = sorted(k for k, v in serie.items() if k != "hoy" and v and v > 0)
        if len(y) < 3:
            return SUELE[m]
        c = (serie[y[-1]] / serie[y[0]]) ** (1 / (int(y[-1]) - int(y[0]))) - 1
        return 0.5 * min(max(c, -0.10), 0.40) + 0.5 * SUELE[m]

    def verdadero(self):
        """(P/E adelantado de hoy, mediana de los de sus últimos cierres), o None. La historia es la que publica Stock Analysis (precio de cada cierre ÷ lo que se esperaba
        ese día). El de hoy, precio ÷ lo que se espera para los próximos 12 meses, con la misma cuenta (la ajustada); el que publica Stock Analysis, si Yahoo no la tiene:
        a veces va con un ejercicio que ya terminó (Broadcom: 20,2 y es 12,9). Con una historia que no se parece a sí misma (Natura: 8, 13, 44, 52 y 283), no hay."""
        h = {k: v for k, v in sorted(self.sa.items(), reverse=True) if k != "hoy" and v and 0 < v < 300}
        propios = [h[k] for k in sorted((self.r.get("historia_anual") or {}).get("per") or {}, reverse=True)[:5] if k in h]
        h = propios if len(propios) >= 3 else list(h.values())[:5]       # los mismos años que la mediana de la app (sin los que perdió plata; StoneCo: los últimos 3)
        if len(h) < 3:
            return None
        med = _st.median(h)
        if sum(med / 2 <= v <= med * 2 for v in h) < 3:
            return None
        a, px = self.sa.get("hoy"), _n(self.r.get("precio_actual"))
        a = a if a and a > 0 else None
        c = self.e.get("ajustado") or (self.e.get("contable") if (self.r.get("moneda_estados") or "USD") != "USD" else None) or {}
        x = self.proximos(c) if (c.get("analistas") or 0) >= MIN_ANALISTAS else None
        if x is not None and self.lo_bajaron():                                  # regla 4: si lo vienen bajando, no se cuenta la suba
            b = ya_pasados(c, self.e.get("cierre"), self.fin)
            x = min(x, b) if b is not None else x
        if x is not None and px:
            if x <= 0:
                return None                                                      # esperan que pierda (con la suba descontada): no hay P/E
            if a and (self.fx != 1.0 or self.rel != 1):                          # moneda y acciones por ADR: la lectura que cierra con el publicado
                u = min({1.0, self.rel, 1 / self.fx, self.rel / self.fx}, key=lambda z: abs(math.log(px / (x * z * self.fx) / a)))
            else:
                u = self.unidad(c.get("anterior"), self.o.get(self.uf))
            if u:
                return px / (x * u * self.fx), med
        return (a, med) if a else None

    def crecimientos(self, cruda=False):
        """{múltiplo: (cuánto sería en 12 meses su renglón: 1,10 = 10 % más, su historia)}: solo los que la app usa hoy y se pueden adelantar. `cruda` = con la suba
        aunque la vengan bajando (data/precio_justo.py la descuenta de otra manera)."""
        r, out = self.r, {}
        g, gv, (gan, dg), da_ = self.ganancia(cruda), self.ventas(), self.en_dolares(cruda), self.del_negocio(cruda)
        dg = dg if g is not None else None
        cap, t = _n(r.get("market_cap")), _n(self.ultimo("resultados", "Tasa de impuesto")) or 0
        t = min(max(t / 100 if t > 1 else t, 0), 0.35) or 0.21
        for m, q in (r.get("detalle") or {}).items():
            if not isinstance(q, dict) or q.get("estado") != "ok" or q.get("score") is None:
                continue
            a, f, serie = _n(q.get("actual")), None, {}
            if m == "per" and g is not None:
                f, serie = 1 + g, self.o
            elif m == "ev_ebitda" and a and cap and da_ is not None:
                eb = cap * (_n(r.get("ev_sobre_cap")) or 1.0) / a
                serie = self.fila("resultados", "EBITDA")
                da, et = self.ultimo("flujo", "Depreciación y amortización"), self.ultimo("resultados", "EBITDA")
                parte = min(max(da / et, 0), 1) if da and et and et > 0 else 0
                f = min(max(1 + da_ / (1 - t) / eb + parte * (gv or 0), 0.4), 2.5)
            elif m == "p_fcf" and a and cap and da_ is not None:
                f, serie = min(max(1 + da_ / (cap / a), 0.4), 2.5), self.o
            elif m == "p_b" and a and cap and dg is not None:
                serie = self.fila("balance", "Patrimonio neto")
                pat = self.ultimo("balance", "Patrimonio neto")
                sale = abs(self.ultimo("flujo", "Dividendos pagados") or 0) + abs(self.ultimo("flujo", "Recompra de acciones") or 0)
                f = min(max(1 + (gan + dg) / (cap / a) - sale / pat, 0.7), 1.6) if pat and pat > 0 else None
            elif m in ("p_ffo", "p_affo") and self.ffo is not None:
                f = 1 + self.ffo
            elif m == "ev_ventas" and gv is not None:
                f, serie = 1 + gv, self.fila("resultados", "Ingresos")
            if f and f > 0:
                out[m] = (f, serie)
        return out

    def multiplos(self, pesos_sector=None):
        """{múltiplo: {"hoy", "ade", "mediana", "peso"}}; `ade` None = queda con lo publicado."""
        r, det, out = self.r, self.r.get("detalle") or {}, {}
        if r.get("escision_proforma") is True:            # HON, FDX, DD e IP: los pronósticos y su historia todavía mezclan la empresa de antes y la de ahora
            return {}
        crece_ = self.crecimientos()
        usados = {k: q for k, q in det.items() if isinstance(q, dict) and q.get("estado") == "ok" and q.get("score") is not None}
        for m, q in usados.items():
            a, med, f, serie = _n(q.get("actual")), _n(q.get("mediana")), None, {}
            propia = q.get("referencia") == "propia" or r.get("por_ventas") is True
            v = self.verdadero() if m == "per" and propia else None
            y = {"hoy": a, "peso": q.get("peso") or 1.0, "ade": None}
            if v:
                y.update(ade=v[0], mediana=v[1])
            else:
                f, serie = crece_.get(m) or (None, {})
            if f and f > 0 and a and med:
                sube = 1 / self.ind - 1                    # lo que se espera que crezca la ganancia de su industria; el EBITDA, más o menos la mitad
                crece = self.suele(m, serie) if propia else sube if m in ("per", "p_fcf") else 0.55 * sube if m == "ev_ebitda" else SUELE[m]
                ref = med / (1 + crece)
                y.update(ade=a / f, mediana=ref)
            out[m] = y
        # hoy pierde dinero (o su P/E no sirve) y esperan que gane: el P/E que viene existe aunque el de siempre no
        v = self.verdadero()
        if usados and "per" not in usados and v and (pesos_sector or {}).get("per") and not r.get("por_ventas"):
            out["per"] = {"hoy": None, "peso": pesos_sector["per"], "ade": v[0], "mediana": v[1]}
        return out if any(y["ade"] for y in out.values()) else {}
