"""Estados Financieros visuales (v1.5.47; v1.5.49 rehecho con Guille, 08/11/2026).

La solapa «Estados Financieros» de la ficha tiene subsolapas: Estado de Resultados · Balance · Estado de Flujo de Efectivo · Ratios Financieros.
Cada una muestra lo que dice ESE estado (montos); los cruces entre estados (márgenes, retornos, deuda sobre EBITDA…) van en Ratios. Arriba van
tarjetas con gráficos de barras (años fiscales y, en oscuro, los últimos 12 meses) y debajo la tabla de siempre.

Tipo de empresa (familia), porque no todo sirve para todas (pedido de Guille: «rigurosos y precisos»):
- general: la mayoría.
- financiera (bancos, aseguradoras, bancos de inversión): no tienen costo de ventas, resultado operativo ni EBITDA comparables, y su flujo
  operativo mueve préstamos y depósitos, así que el flujo libre no dice nada útil. Se miran el resultado neto, el patrimonio, el ROE y el ROA.
- reit (inmobiliarias que reparten casi todo): la amortización de los inmuebles achica mucho la ganancia contable; se miran el EBITDA, el flujo
  operativo por acción (lo más cercano al FFO que tenemos) y cuánto de ese flujo se va en dividendos.

Línea punteada = valor de SU industria según Damodaran (ene-2026), y solo cuando el número se calcula igual que el nuestro
(Damodaran suma las cifras de todas las empresas de la industria: no es un promedio simple). Sin texto de leyenda (Guille): el número va sobre
la línea y el detalle aparece al pasar el mouse. Si la industria no tiene ese dato, o se calcula distinto, no hay línea.
"""
import html

from data import af_tablas as _T
from ui.numeros import ar

try:
    from data.af_v4 import NOMBRES_MONEDA
except Exception:  # noqa: BLE001
    NOMBRES_MONEDA = {}

INDUSTRIAS_FIN = ("Bank (Money Center)", "Banks (Regional)", "Insurance (General)", "Insurance (Life)", "Insurance (Prop/Cas.)", "Reinsurance",
                  "Brokerage & Investment Banking")
# 25/12/2026 (error corregido): Marsh es corredora de seguros y consultora (en la app está en «Pagos y datos», no en «Bancos y seguros»): cobra comisiones, no presta ni
# asegura. Damodaran la pone entre las aseguradoras y la ficha le ocultaba el margen operativo y el EBITDA con el aviso de los bancos.
NO_FINANCIERAS = {"MRSH"}


def _n(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def familia(ticker, est=None):
    """'reit', 'financiera' o 'general', según la industria de Damodaran y, si no está, según los datos (sin resultado operativo = financiera)."""
    ind = ""
    try:
        from data import damodaran as _D
        ind = _D.industria_de(ticker) or ""
    except Exception:  # noqa: BLE001
        pass
    if "REIT" in ind or "R.E.I.T" in ind:      # Damodaran usa «Retail (REITs)» y «R.E.I.T.»
        return "reit"
    if str(ticker or "").upper() in NO_FINANCIERAS:
        return "general"
    if ind in INDUSTRIAS_FIN:
        return "financiera"
    if est:      # sin resultado operativo informado (como los bancos): se trata como financiera aunque Damodaran la ponga en otra industria
        op = _T._serie(est, "resultados", "Resultado operativo")
        if not any(v is not None for v in op.values()):
            return "financiera"
    return "general"


def series(est):
    """(años con el TTM al final, clave del TTM, {clave: {año: valor}}) con todo lo que dibujan los gráficos."""
    fy, ttm = _T._anios(est)
    anios = fy + ([ttm] if ttm else [])
    S = lambda g, r: _T._serie(est, g, r)      # noqa: E731
    R = lambda r: S("ratios", r)               # noqa: E731
    ing, acc = S("resultados", "Ingresos"), S("resultados", "Acciones promedio (diluidas)")
    op, neto, ebitda = S("resultados", "Resultado operativo"), S("resultados", "Resultado neto"), S("resultados", "EBITDA")
    tasa, intereses = S("resultados", "Tasa de impuesto"), S("resultados", "Gasto por intereses")
    caja, deuda, pat, activo = (S("balance", "Caja e inversiones de corto plazo"), S("balance", "Deuda total"), S("balance", "Patrimonio neto"),
                                S("balance", "Activo total"))
    fco, fcf = S("flujo", "Flujo de efectivo operativo"), S("flujo", "Flujo de efectivo libre")
    div, capex, recompra = S("flujo", "Dividendos pagados"), S("flujo", "Inversión en activos fijos (CAPEX)"), S("flujo", "Recompra de acciones")
    crec = {}
    for i, a in enumerate(fy):
        if i and ing.get(a) and ing.get(fy[i - 1]) and ing[fy[i - 1]] > 0:
            crec[a] = ing[a] / ing[fy[i - 1]] - 1
    # (sin barra de 12 meses en el crecimiento: comparar 12 meses con el último año fiscal mezclaría trimestres repetidos)

    sin_intereses = [a for a in fy if op.get(a) is not None and intereses.get(a) is None]
    return anios, ttm, {
        "ing": ing, "crec": crec, "op": op, "neto": neto, "ebitda": ebitda,
        "eps": S("resultados", "Ganancia por acción (diluida)"), "acc": acc,
        "caja": caja, "deuda": deuda, "dneta": S("balance", "Deuda neta"), "pat": pat, "activo": activo,
        "good": S("balance", "Plusvalía (goodwill)"), "liq": R("Liquidez corriente (activo / pasivo corriente)"),
        "fco": fco, "capex": {a: abs(v) for a, v in capex.items() if v is not None}, "fcf": fcf,
        "fps": {a: fcf[a] / acc[a] for a in anios if fcf.get(a) is not None and acc.get(a)},
        "fcops": {a: fco[a] / acc[a] for a in anios if fco.get(a) is not None and acc.get(a)},
        "div": {a: abs(v) for a, v in div.items() if v is not None},
        "rec": {a: abs(v) for a, v in recompra.items() if v is not None},
        "mbr": R("Margen bruto"), "mop": R("Margen operativo"), "mne": R("Margen neto"), "mfcf": R("Margen de flujo de efectivo libre"),
        "mebitda": {a: ebitda[a] / ing[a] for a in anios if ebitda.get(a) is not None and ing.get(a)},
        "roe": R("Retorno sobre el patrimonio (ROE)"),
        "roic": R("Retorno sobre el capital invertido (ROIC)"),      # el mismo de la tabla (capital invertido según Yahoo)
        "roa": {a: neto[a] / activo[a] for a in anios if neto.get(a) is not None and activo.get(a)},
        "solv": {a: pat[a] / activo[a] for a in anios if pat.get(a) is not None and activo.get(a)},
        "dne": R("Deuda neta / EBITDA"), "cob": R("Cobertura de intereses (resultado operativo / intereses)"),
        "pay": {a: abs(div[a]) / fcf[a] for a in anios if div.get(a) is not None and fcf.get(a) and fcf[a] > 0},
        "payn": {a: abs(div[a]) / neto[a] for a in anios if div.get(a) is not None and neto.get(a) and neto[a] > 0},
        "payfco": {a: abs(div[a]) / fco[a] for a in anios if div.get(a) is not None and fco.get(a) and fco[a] > 0},
        "_sin_intereses": sin_intereses,
    }


# Tarjeta: (clave, título, explicación, tipo)   tipo: "$" monto · "pct" · "x" veces · "ps" por acción · "acc" acciones
_T_ING = ("ing", "Ingresos", "Lo que vende la empresa en el año. Un negocio sano los hace crecer con el tiempo, sin saltos bruscos.", "$")
_T_CREC = ("crec", "Crecimiento de los ingresos", "Cuánto crecieron las ventas contra el año anterior. Subas parejas indican un negocio estable; saltos grandes, uno cíclico.", "pct")
_T_OP = ("op", "Resultado operativo", "Lo que gana el negocio en sí: ventas menos todos los costos de producir, vender y administrar, antes de intereses e impuestos.", "$")
_T_NETO = ("neto", "Resultado neto", "La ganancia final, después de intereses e impuestos. Es la que corresponde a los accionistas.", "$")
_T_EPS = ("eps", "Ganancia por acción", "El resultado neto dividido por la cantidad de acciones. Si crece año tras año, sostiene la suba del precio y del dividendo.", "ps")
_T_ACC = ("acc", "Acciones en circulación", "Si baja, la empresa recompra acciones y cada accionista es dueño de una porción mayor. Si sube, hay dilución.", "acc")
_T_EBITDA = ("ebitda", "EBITDA", "El resultado operativo antes de amortizaciones. En las inmobiliarias se mira mucho porque la amortización de los edificios achica la ganancia contable aunque los inmuebles no pierdan valor.", "$")
_T_CAJA = ("caja", "Caja e inversiones de corto plazo", "El dinero disponible: efectivo e inversiones que se pueden vender rápido.", "$")
_T_DEUDA = ("deuda", "Deuda total", "Todo lo que debe a bancos y tenedores de bonos, de corto y largo plazo.", "$")
_T_DNETA = ("dneta", "Deuda neta", "La deuda menos la caja. Si es negativa, la empresa tiene más caja que deuda.", "$")
_T_PAT = ("pat", "Patrimonio neto", "Lo que les pertenece a los accionistas: todo lo que tiene la empresa menos todo lo que debe. Las recompras de acciones lo achican.", "$")
_T_GOOD = ("good", "Plusvalía (goodwill)", "Lo que pagó de más, por encima del valor contable, al comprar otras empresas. Si es grande, buena parte del crecimiento vino de compras.", "$")
_T_LIQ = ("liq", "Liquidez corriente", "Lo que tiene para el corto plazo dividido por lo que vence en el año. Más de 1 indica que puede cubrir lo que vence.", "x")
_T_ACT = ("activo", "Activo total", "Todo lo que tiene la empresa. En un banco son, sobre todo, los préstamos que dio y los bonos que compró.", "$")
_T_SOLV = ("solv", "Patrimonio sobre activo", "Qué parte de lo que tiene está financiada con plata de los accionistas y no con depósitos o deuda. Cuanto más alto, más colchón frente a pérdidas.", "pct")
_T_FCO = ("fco", "Flujo de efectivo operativo", "El efectivo que genera el negocio con su actividad habitual. Es más difícil de maquillar que la ganancia contable.", "$")
_T_CAPEX = ("capex", "Inversión en activos fijos (CAPEX)", "Lo que gasta en fábricas, equipos y tecnología para mantener y hacer crecer el negocio.", "$")
_T_FCF = ("fcf", "Flujo de efectivo libre", "Flujo operativo menos CAPEX: lo que queda para dividendos, recompras o pagar deuda.", "$")
_T_FPS = ("fps", "Flujo libre por acción", "La caja libre que le corresponde a cada acción. Si crece, crece lo que la empresa puede devolver al accionista.", "ps")
_T_FCOPS = ("fcops", "Flujo operativo por acción", "El efectivo que genera el negocio por cada acción. En las inmobiliarias es lo más parecido al FFO (la medida que usa el sector) que tenemos.", "ps")
_T_DIV = ("div", "Dividendos pagados", "Lo que repartió en efectivo a los accionistas en el año.", "$")
_T_REC = ("rec", "Recompra de acciones", "Lo que usó para comprar sus propias acciones. Es otra forma de devolver dinero al accionista.", "$")
_T_MBR = ("mbr", "Margen bruto", "De cada 100 que vende, cuánto le queda después del costo de lo vendido. Un margen alto suele indicar marca o poder de precio.", "pct")
_T_MOP = ("mop", "Margen operativo", "De cada 100 que vende, cuánto le queda después de pagar todos los costos del negocio.", "pct")
_T_MNE = ("mne", "Margen neto", "De cada 100 que vende, cuánto termina como ganancia final, después de intereses e impuestos.", "pct")
_T_MEBITDA = ("mebitda", "Margen EBITDA", "De cada 100 que factura, cuánto le queda antes de intereses, impuestos y amortizaciones.", "pct")
_T_MFCF = ("mfcf", "Margen de flujo libre", "Qué parte de las ventas se convierte en caja libre. Las mejores empresas lo mantienen alto y estable.", "pct")
_T_ROE = ("roe", "Retorno sobre el patrimonio (ROE)", "Cuánto gana por cada dólar que pusieron los accionistas. La deuda lo puede inflar: conviene mirarlo junto al ROIC.", "pct")
_T_ROIC = ("roic", "Retorno sobre el capital invertido (ROIC)", "Cuánto rinde cada dólar que pusieron accionistas y acreedores. Mide qué tan bien invierte la gerencia.", "pct")
_T_ROA = ("roa", "Retorno sobre el activo (ROA)", "Resultado neto ÷ activo total. En un banco, ganar un poco más de 1% sobre todo lo que tiene ya es un buen número.", "pct")
_T_DNE = ("dne", "Deuda neta / EBITDA", "Cuántos años de EBITDA haría falta para pagar la deuda neta. Si es negativo, tiene más caja que deuda.", "x")
_T_COB = ("cob", "Cobertura de intereses", "Cuántas veces el resultado operativo paga los intereses del año. Cuanto más alta, más tranquila está frente a la deuda.", "x")
_T_PAY = ("pay", "Dividendos / flujo libre", "Qué parte de la caja libre se va en dividendos. Si se acerca al 100%, el dividendo queda con poco margen.", "pct")
_T_PAYN = ("payn", "Dividendos / resultado neto", "Qué parte de la ganancia reparte como dividendo (payout).", "pct")
_T_PAYFCO = ("payfco", "Dividendos / flujo operativo", "Qué parte del efectivo que genera el negocio se va en dividendos. En las inmobiliarias suele ser alto por ley, pero cerca del 100% deja poco margen.", "pct")

TARJETAS = {
    "general": {
        "resultados": [_T_ING, _T_CREC, _T_OP, _T_NETO, _T_EPS, _T_ACC],
        "balance": [_T_CAJA, _T_DEUDA, _T_DNETA, _T_PAT, _T_GOOD, _T_LIQ],
        "flujo": [_T_FCO, _T_CAPEX, _T_FCF, _T_FPS, _T_DIV, _T_REC],
        "ratios": [_T_MBR, _T_MOP, _T_MNE, _T_MFCF, _T_ROE, _T_ROIC, _T_DNE, _T_COB, _T_PAY],
    },
    "financiera": {
        "resultados": [_T_ING, _T_CREC, _T_NETO, _T_EPS, _T_ACC],
        "balance": [_T_ACT, _T_PAT, _T_SOLV, _T_DEUDA, _T_GOOD],
        "flujo": [_T_DIV, _T_REC],
        "ratios": [_T_MNE, _T_ROE, _T_ROA, _T_PAYN],
    },
    "reit": {
        "resultados": [_T_ING, _T_CREC, _T_OP, _T_EBITDA, _T_NETO, _T_ACC],
        "balance": [_T_ACT, _T_DEUDA, _T_DNETA, _T_PAT],
        "flujo": [_T_FCO, _T_FCOPS, _T_DIV, _T_PAYFCO],
        "ratios": [_T_MOP, _T_MEBITDA, _T_MNE, _T_ROE, _T_DNE, _T_COB],
    },
}
AVISO_FAMILIA = {
    "financiera": ("En bancos y aseguradoras no se muestran el costo de ventas, el resultado operativo, el EBITDA ni el flujo libre: por cómo funciona "
                   "el negocio (su «mercadería» es el dinero), esos números no significan lo mismo que en otras empresas."),
    "reit": ("En las inmobiliarias (REITs) la amortización de los edificios achica mucho la ganancia contable; por eso pesan más el EBITDA, el flujo "
             "operativo por acción y cuánto de ese flujo se va en dividendos."),
}

# Dato de la industria de Damodaran comparable con cada gráfico: (planilla, columna). Solo los que se calculan igual que el nuestro.
_DAMODARAN = {"mbr": ("margin", "Gross Margin"), "mop": ("margin", "Pre-tax Unadjusted Operating Margin"), "mne": ("margin", "Net Margin"),
              "mebitda": ("margin", "EBITDA/Sales"), "roe": ("pbvdata", "ROE")}
# Sin línea, a propósito: ROIC (Damodaran resta la caja del capital y el nuestro no), cobertura de intereses (Damodaran usa el resultado operativo
# DESPUÉS de impuestos), deuda neta / EBITDA, liquidez corriente, margen de flujo libre y dividendos / flujo libre (no están en las planillas cargadas).


# v1.5.53: líneas «Ideal» apagadas (eran sumas de industria de Damodaran, no ideales). v1.5.56: vuelven con los PUNTOS DE CORTE de Guille
# (data/puntos_corte.py, Excel del 09/11/2026): una frase en negrita «Más de X es nuestra preferencia para …» y la línea punteada con el número al costado.
MOSTRAR_REFERENCIAS = True

# gráfico -> variable del Excel de puntos de corte
CORTE_DE = {"roic": "roic", "cob": "cobertura", "dne": "dn_ebitda", "liq": "liquidez", "mfcf": "margen_fcf", "crec": "crec_ingresos_5a",
            "payn": "payout", "pay": "div_fcf", "payfco": "div_fco", "roa": "roa", "solv": "pat_activo", "roe": "roe", "mop": "margen_op"}
# Ratios en los que lo bueno es estar POR DEBAJO del corte (lo confirma el «sentido» del Excel)
_MENOS_ES_MEJOR = {"dne", "pay", "payn", "payfco"}


def referencias(ticker, fam="general"):
    """{clave del gráfico: (corte, sentido "min"/"max", grupo)} según los puntos de corte de la industria de la empresa."""
    try:
        from data import puntos_corte as _PC
        c = _PC.cortes(ticker)
    except Exception:  # noqa: BLE001
        c = None
    if not c:
        return {}
    out = {}
    for k, var in CORTE_DE.items():
        x = _n(c["cortes"].get(var))
        if x is not None:
            out[k] = (x, c["sentido"].get(var, "max" if k in _MENOS_ES_MEJOR else "min"), c["grupo"])
    return out


def redondear_corte(v, tipo):
    """Guille (10/11/2026): con una sola cifra entera el corte lleva un decimal (1,4%; 2,7x); de 10 para arriba, entero (13,1% → 13%)."""
    x = v * 100 if tipo == "pct" else v
    x = round(x, 1) if abs(x) < 10 else float(round(x))
    return x / 100 if tipo == "pct" else x


def _fmt_corte(v, tipo):
    x = redondear_corte(v, tipo) * (100 if tipo == "pct" else 1)
    txt = f"{x:.0f}" if abs(x - round(x)) < 1e-9 else f"{x:.1f}"
    return ar(txt) + ("%" if tipo == "pct" else "x")


def frase_corte(clave, tipo, ref):
    """(parte en negrita, resto): («Más de 13% es nuestra preferencia», «para los fabricantes de maquinaria.»)"""
    v, sentido, grupo = ref
    pal = "Menos de" if sentido == "max" else "Más de"
    num = _fmt_corte(v, tipo) + (" anual en promedio de 5 años" if clave == "crec" else "")
    return f"{pal} {num} es nuestra preferencia", f"para {grupo}."


def _escala(vals):
    """(divisor, texto) para montos: miles de millones si algún valor pasa los mil millones; si no, millones. 24/12/2026 (error de pantalla corregido): billones
    desde los diez billones (yenes y wones): «43,205» no entraba arriba de su barra y se pisaba con los de al lado."""
    m = max((abs(v) for v in vals if v is not None), default=0)
    return (1e12, "billones") if m >= 1e13 else (1e9, "miles de millones") if m >= 1e9 else (1e6, "millones")


def _fmt(v, tipo, div=1.0):
    if v is None:
        return "—"
    if tipo == "pct":
        x = v * 100
        return ar((f"{x:.1f}%" if abs(x) < 10 else f"{x:,.0f}%").replace("-0%", "0%").replace("-0.0%", "0.0%"))
    if tipo == "x":
        return ar(f"{v:.1f}x" if abs(v) < 100 else f"{v:,.0f}x")
    if tipo == "ps":
        return ar(f"{v:.2f}" if abs(v) < 100 else f"{v:,.0f}")
    x = v / div
    if tipo == "acc" and abs(x) < 10:
        return ar(f"{x:.2f}")
    return ar(f"{x:,.1f}" if abs(x) < 100 else f"{x:,.0f}")


def tarjeta(clave, tit, txt, tipo, anios, ttm, s, moneda=None, ref=None, extra_txt=""):
    serie = s.get(clave) or {}
    vals = [(a, serie.get(a)) for a in anios]
    vals = [(a, v) for a, v in vals if not (a == ttm and v is None)]
    if not any(v is not None for _, v in vals):
        return ""
    nm = NOMBRES_MONEDA.get(moneda, moneda) if moneda and moneda != "USD" else "dólares"
    div, unidad = 1.0, ""
    if tipo == "$":
        div, esc = _escala([v for _, v in vals])
        unidad = f" ({esc} de {nm})"
    elif tipo == "acc":
        div, esc = _escala([v for _, v in vals])
        unidad = f" ({esc})"
    elif tipo == "ps":
        unidad = f" ({nm})"
    if ref:
        ref = (redondear_corte(ref[0], tipo),) + tuple(ref[1:])
    barras_v = [v / div for _, v in vals if v is not None]
    nums = barras_v + ([ref[0]] if ref else [])
    lo, hi = min(0.0, min(nums)), max(0.0, max(nums))
    H = 124
    # si el corte queda por encima de todas las barras, se deja aire arriba para que la línea no pase por la fila de los números
    if ref and ref[0] >= max(barras_v) and ref[0] > lo:
        hi = lo + (ref[0] - lo) * H / (H - 14)
    if hi == lo:
        hi = lo + 1
    rango = hi - lo

    def y(v):
        return H * (v - lo) / rango

    ult = vals[-1][0]
    barras = []
    for a, v in vals:
        etq = "Últimos<br>12 meses" if a == ttm else html.escape(_T._etq(a))
        if v is None:
            barras.append(f'<div class="ev-b"><div class="ev-v">—</div><div class="ev-c"></div><div class="ev-a">{etq}</div></div>')
            continue
        x = v / div
        h, z = abs(y(x) - y(0)), y(0)
        oscuro = a == ult and a == ttm
        color = "#f59e0b" if x < 0 else ("#0e7490" if oscuro else "#a5e3f3")
        barras.append(f'<div class="ev-b{" ev-bu" if a == ttm else ""}"><div class="ev-v{" ev-vu" if oscuro else ""}">{_fmt(v, tipo, div)}</div>'
                      f'<div class="ev-c"><div class="ev-bb" style="height:{max(h, 1.5):.0f}px;bottom:{(z - h) if x < 0 else z:.0f}px;background:{color}"></div></div>'
                      f'<div class="ev-a">{etq}</div></div>')
    linea, frase = "", ""
    if ref:
        # v1.5.56 (Guille): como Simply Safe Dividends: frase en negrita con nuestra preferencia y línea punteada con el número al costado
        neg, resto = frase_corte(clave, tipo, ref)
        frase = f'<span class="ev-pref"><b>{html.escape(neg)}</b> {html.escape(resto)}</span>'
        linea = (f'<div class="ev-ref" style="bottom:{y(ref[0]) + 34:.0f}px"><span>{_fmt_corte(ref[0], tipo)}</span></div>')
    cero = f'<div class="ev-cero" style="bottom:{y(0) + 34:.0f}px"></div>' if lo < 0 else ""
    return (f'<div class="ev-t"><h4>{html.escape(tit)}<small>{html.escape(unidad)}</small></h4><p>{html.escape(txt)}{html.escape(extra_txt)}{frase}</p>'
            f'<div class="ev-g{" ev-gr" if ref else ""}">{linea}{cero}{"".join(barras)}</div></div>')


def graficos_html(est, clave, ticker=None):
    """La grilla de tarjetas de una subsolapa ('' si no hay datos), según el tipo de empresa."""
    if not est:
        return ""
    fam = familia(ticker, est) if ticker else "general"
    lista = TARJETAS[fam].get(clave)
    if not lista:
        return ""
    anios, ttm, s = series(est)
    if not anios:
        return ""
    refs = referencias(ticker, fam) if (ticker and MOSTRAR_REFERENCIAS) else {}
    piezas = []
    for k, tit, txt, tipo in lista:
        extra = ""
        if k == "cob" and s.get("_sin_intereses"):
            ys = [str(a) for a in s["_sin_intereses"]]
            ys = ys[0] if len(ys) == 1 else ", ".join(ys[:-1]) + " y " + ys[-1]
            extra = f" En {ys} la fuente no trae el gasto por intereses por separado, así que no se puede calcular."
        piezas.append(tarjeta(k, tit, txt, tipo, anios, ttm, s, est.get("moneda"), refs.get(k), extra))
    t = "".join(piezas)
    aviso = f'<div class="fch-nota" style="margin:0 0 10px">{html.escape(AVISO_FAMILIA[fam])}</div>' if fam in AVISO_FAMILIA else ""
    return f'{aviso}<div class="ev-grid">{t}</div>' if t else aviso


CSS = """
.ev-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:0 0 14px}
.ev-t{background:#fff;border:1px solid #e3e8ee;border-radius:14px;padding:14px 14px 10px;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.ev-t h4{margin:0 0 4px;font-size:16.5px;font-weight:700;text-align:center;color:#0f172a;padding:0!important}
.ev-t h4 small{display:block;font-size:12px;font-weight:400;color:#64748b}
.ev-t p{margin:0 0 8px;font-size:13.5px;line-height:1.38;color:#475569;text-align:justify;min-height:56px}
.ev-g{position:relative;display:flex;align-items:flex-end;gap:6px;height:192px;border-bottom:1px solid #cbd5e1}
.ev-b{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.ev-v{font-size:12.5px;color:#475569;margin-bottom:3px;white-space:nowrap;position:relative;z-index:2;background:#fff;padding:0 2px;border-radius:3px}
.ev-vu{font-weight:800;color:#0f172a}
.ev-c{position:relative;width:100%;height:124px}
.ev-bb{position:absolute;left:12%;right:12%;border-radius:4px 4px 0 0}
.ev-a{font-size:11.5px;color:#64748b;margin-top:4px;text-align:center;line-height:1.15;height:28px}
.ev-t p b{color:#0f172a;font-weight:700}
.ev-pref{display:block;text-align:left;margin-top:2px}
.ev-gr{padding-left:34px}
.ev-ref{position:absolute;left:30px;right:0;border-top:2px dashed #64748b;z-index:1;pointer-events:none}
.ev-ref span{position:absolute;left:-34px;top:-9px;width:30px;text-align:right;font-size:11.5px;color:#334155;line-height:16px}
.ev-cero{position:absolute;left:0;right:0;border-top:1px solid #cbd5e1}
/* 24/12/2026 (error de pantalla corregido): con 10 años y los 12 meses, en pantallas de 1200 a 1366 px y en tabletas las barras no entraban en su tarjeta y pisaban
   a la de al lado. Según el ancho de cada tarjeta (no el de la pantalla), letra y separación más chicas. */
.ev-t{container-type:inline-size}
.ev-b{min-width:0}
@container (max-width:455px){.ev-g{gap:3px}.ev-v{font-size:10.5px;padding:0 1px}.ev-a{font-size:10px;white-space:nowrap}.ev-bu{flex:1.5}
 .ev-gr{padding-left:28px}.ev-gr .ev-v{font-size:10px}.ev-ref{left:26px}.ev-ref span{left:-28px;width:26px;font-size:10.5px}}
@media (max-width:1100px){.ev-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.ev-grid{grid-template-columns:1fr}}
"""
