"""
v1.5.58 (Guille, 10/11/2026: «SÍ, DE ACUERDO» con sumar años desde la SEC): años fiscales viejos de la SEC (data.sec.gov, «companyfacts», gratis)
para el archivo histórico propio. Lo usa bajar_sec.py (en la PC de Guille: data.sec.gov está bloqueado desde la nube).

Reglas (las mismas que probó piloto_sec.py el 08/11/2026):
- Solo informes anuales (10-K, 20-F, 40-F y sus correcciones) y, en los flujos, solo períodos de un año completo (350 a 380 días).
- Si un año aparece en varios informes (cada informe repite los años anteriores, a veces corregidos), gana el presentado más nuevo.
- Las empresas cambian de concepto con los años (por ejemplo, ventas de SalesRevenueNet a RevenueFromContractWithCustomer… en 2018):
  se usa el primero de la lista que tenga ese año.
- Los signos se dejan como los muestra Yahoo: CAPEX y dividendos pagados en negativo. El flujo de efectivo libre = operativo − CAPEX.
- La ganancia por acción de la SEC está ajustada por los splits ocurridos hasta la fecha en que se presentó el informe. Esa fecha se guarda como
  «captura_acc» del año: al leerlo, data/historico.estados_completos la ajusta por los splits posteriores (mismo mecanismo que para Yahoo).
"""
import datetime as _dt

CONCEPTOS = {
    # 24/12/2026: primero los ingresos netos de intereses, que son el total de los bancos y brokers que los informan; «de contratos» es solo su parte de
    # comisiones (Interactive Brokers 2025: 6.205 millones y no 2.440)
    "Ingresos": [("us-gaap", "RevenuesNetOfInterestExpense"), ("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
                 ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"), ("us-gaap", "SalesRevenueNet"), ("ifrs-full", "Revenue")],
    "Resultado operativo": [("us-gaap", "OperatingIncomeLoss"), ("ifrs-full", "ProfitLossFromOperatingActivities")],
    "Resultado neto": [("us-gaap", "NetIncomeLoss"), ("ifrs-full", "ProfitLossAttributableToOwnersOfParent"), ("ifrs-full", "ProfitLoss")],
    "Ganancia por acción (diluida)": [("us-gaap", "EarningsPerShareDiluted"), ("us-gaap", "EarningsPerShareBasicAndDiluted"),
                                      ("ifrs-full", "DilutedEarningsLossPerShare"), ("ifrs-full", "BasicAndDilutedEarningsLossPerShare")],
    "Activo total": [("us-gaap", "Assets"), ("ifrs-full", "Assets")],
    "Patrimonio neto": [("us-gaap", "StockholdersEquity"), ("ifrs-full", "EquityAttributableToOwnersOfParent"), ("ifrs-full", "Equity")],
    "Flujo de efectivo operativo": [("us-gaap", "NetCashProvidedByUsedInOperatingActivities"), ("ifrs-full", "CashFlowsFromUsedInOperatingActivities")],
    "Inversión en activos fijos (CAPEX)": [("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"),
                                           ("ifrs-full", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities")],
    "Dividendos pagados": [("us-gaap", "PaymentsOfDividendsCommonStock"), ("us-gaap", "PaymentsOfDividends"),
                           ("ifrs-full", "DividendsPaidClassifiedAsFinancingActivities")],
    # v1.5.72 (Guille 17/11/2026: el gasto por intereses «tiene que estar sí o sí»; también para el futuro score de calidad)
    "Gasto por intereses": [("us-gaap", "InterestExpense"), ("us-gaap", "InterestExpenseNonoperating"), ("us-gaap", "InterestExpenseDebt"),
                            ("us-gaap", "InterestAndDebtExpense"), ("ifrs-full", "InterestExpense"), ("ifrs-full", "FinanceCosts")],
    "Intereses pagados": [("us-gaap", "InterestPaidNet"), ("us-gaap", "InterestPaid"), ("ifrs-full", "InterestPaidClassifiedAsOperatingActivities"),
                          ("ifrs-full", "InterestPaidClassifiedAsFinancingActivities")],
    # v1.5.74 (Guille 17/11/2026, ganancias retenidas de las «caníbales»): recompras de 10 años
    "Recompra de acciones": [("us-gaap", "PaymentsForRepurchaseOfCommonStock"), ("ifrs-full", "PaymentsToAcquireOrRedeemEntitysShares")],
}
GRUPO = {"Ingresos": "resultados", "Resultado operativo": "resultados", "Resultado neto": "resultados", "Ganancia por acción (diluida)": "resultados",
         "Activo total": "balance", "Patrimonio neto": "balance",
         "Flujo de efectivo operativo": "flujo", "Inversión en activos fijos (CAPEX)": "flujo", "Dividendos pagados": "flujo",
         "Gasto por intereses": "resultados", "Intereses pagados": "flujo", "Recompra de acciones": "flujo"}
# v1.5.72: filas que la SEC completa también en los años que trae Yahoo, cuando Yahoo las deja vacías (ver huecos)
HUECOS = ("Gasto por intereses", "Intereses pagados")
TIPO = {"Ganancia por acción (diluida)": "eps"}          # el resto, montos ("m"), como en paquetes_yahoo
NEGATIVOS = ("Inversión en activos fijos (CAPEX)", "Dividendos pagados", "Recompra de acciones")   # Yahoo los muestra en negativo
INSTANTANEOS = {"Activo total", "Patrimonio neto"}      # se miden a una fecha (balance), no durante un año
FORMULARIOS = ("10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A")
TOLERANCIA_SOLAPE = 0.05                                 # en el año que tienen los dos, SEC y Yahoo tienen que coincidir dentro de 5 %
EPS_ROT, NETO_ROT = "Ganancia por acción (diluida)", "Resultado neto"
EPS_MINIMA = 0.10                                        # para medir la base por acción no se usan ganancias casi nulas (el redondeo pesa)
BASE_MIN, BASE_MAX = 0.8, 1.25                           # v1.5.63: un factor entre 0,8 y 1,25 no es otra base (los ADR van de 0,25 a 80): se toma 1
SALTO_UNION = (0.6, 1.6)                                 # v1.5.63: control de la unión SEC → Yahoo (acciones implícitas = resultado neto ÷ ganancia por acción)


def anio_fiscal(fin):
    """El año al que pertenece un ejercicio que cierra en `fin`. Los que cierran la primera semana de enero son del año anterior, como los rotula Yahoo.
    24/12/2026 (error corregido): Johnson & Johnson cerró 2020 el 03/01/2021, 2021 el 02/01/2022 y 2022 el 01/01/2023; quedaban corridos un año (lo mismo
    Avery Dennison, Advance Auto Parts y Snap-on)."""
    return int(fin[:4]) - (1 if fin[5:7] == "01" and int(fin[8:10]) <= 7 else 0)


def norma_por_informe(facts):
    """{número del informe: "us-gaap" / "ifrs-full"}: con qué norma está hecho cada informe (la que usa la mayoría de sus renglones). 24/12/2026, error de
    lectura corregido: Eni presenta con IFRS pero en un cuadro de sus participadas usa el rótulo us-gaap «NetIncomeLoss» (36, 44 y 129 millones), y la
    app lo tomaba como la ganancia de Eni en 2016-2018 (−1.464, 3.374 y 4.126). De cada informe se leen solo los conceptos de su norma."""
    hechos = facts.get("facts") or {}
    n = {}
    for conceptos in CONCEPTOS.values():
        for tax, c in conceptos:
            for filas in (((hechos.get(tax) or {}).get(c) or {}).get("units") or {}).values():
                for f in filas:
                    if f.get("accn"):
                        n.setdefault(f["accn"], {}).setdefault(tax, set()).add(c)
    out = {}
    for accn, x in n.items():
        u, i = len(x.get("us-gaap") or ()), len(x.get("ifrs-full") or ())
        if u != i:
            out[accn] = "us-gaap" if u > i else "ifrs-full"
    return out


def de_otra_norma(facts, rotulo, norma=None):
    """Informes en los que un rótulo de la otra norma no se lee: los que traen ese mismo dato con la suya (Eni). Si no lo traen, el de la otra norma sirve
    (Aeropuertos del Sudeste cargó el activo total de 2017 con el rótulo de EE.UU.)."""
    norma = norma_por_informe(facts) if norma is None else norma
    out = set()
    for tax, c in CONCEPTOS[rotulo]:
        for filas in ((((facts.get("facts") or {}).get(tax) or {}).get(c) or {}).get("units") or {}).values():
            out |= {f["accn"] for f in filas if f.get("accn") and norma.get(f["accn"]) == tax}
    return out


ESCALA = 90          # un mismo año que en dos informes difiere en 90 veces o más está en otra escala (centavos, miles), no es un split


def errores_de_escala(por_inf):
    """{presentado: {año: valor}} -> {(presentado, año)} cargados en otra escala por error. 24/12/2026: Ternium puso 1.950 en lugar de 1,95 en su informe de
    marzo de 2022 y toda su ganancia por acción anterior quedaba dividida por 1.000. Se comparan de a dos informes que tienen al menos dos años en común: si
    un año difiere 1.000 veces y el otro coincide, ese año está mal en el informe más viejo. Si los dos difieren igual, es la unidad de todo el informe
    (Rio Tinto pasó de centavos a dólares): eso lo resuelve el factor de cada informe."""
    malos = set()
    ps = sorted(por_inf)
    for i, p in enumerate(ps):
        for q in ps[i + 1:]:
            r = {a: abs(v / por_inf[q][a]) for a, v in por_inf[p].items() if v and por_inf[q].get(a)}
            if len(r) < 2:
                continue
            base = min(r.values(), key=lambda x: max(x, 1 / x))
            malos |= {(p, a) for a, x in r.items() if max(x, base) / min(x, base) >= ESCALA}
    return malos


def cierres(facts):
    """Fechas de cierre de los años fiscales: el final de cada período anual informado (ventas, resultado neto, flujo operativo). Un saldo de otra fecha no es
    el del cierre: Embraer y Abercrombie muestran también el del día siguiente, ya con la norma contable nueva (24/12/2026)."""
    out = set()
    for rot in ("Resultado neto", "Ingresos", "Flujo de efectivo operativo"):
        for tax, concepto in CONCEPTOS[rot]:
            for filas in ((((facts.get("facts") or {}).get(tax) or {}).get(concepto) or {}).get("units") or {}).values():
                for f in filas:
                    if f.get("form") in FORMULARIOS and f.get("start") and f.get("end") and \
                            350 <= (_dt.date.fromisoformat(f["end"]) - _dt.date.fromisoformat(f["start"])).days <= 380:
                        out.add(f["end"])
    return out


def anuales(facts, rotulo):
    """{año: (valor, moneda, concepto, fecha fin, formulario, presentado)} de los informes anuales."""
    out = {}
    norma = norma_por_informe(facts)
    propios = de_otra_norma(facts, rotulo, norma)
    cierre = cierres(facts) if rotulo in INSTANTANEOS else set()
    for tax, concepto in CONCEPTOS[rotulo]:
        c = ((facts.get("facts") or {}).get(tax) or {}).get(concepto)
        if not c:
            continue
        este, vistos = {}, {}
        for unidad, filas in (c.get("units") or {}).items():
            for f in filas:
                if f.get("form") not in FORMULARIOS or f.get("val") is None or not f.get("end"):
                    continue
                if f.get("accn") in propios and norma[f["accn"]] != tax:
                    continue
                fin = f["end"]
                if rotulo not in INSTANTANEOS:
                    ini = f.get("start")
                    if not ini:
                        continue
                    dias = (_dt.date.fromisoformat(fin) - _dt.date.fromisoformat(ini)).days
                    if not 350 <= dias <= 380:      # solo años completos (no trimestres)
                        continue
                vistos.setdefault(anio_fiscal(fin), []).append(
                    (float(f["val"]), unidad.split("/")[0], f"{tax}:{concepto}", fin, f.get("form"), f.get("filed", "")))
        por_inf = {}
        for anio, xs in vistos.items():
            if rotulo in INSTANTANEOS:
                xs[:] = [x for x in xs if x[3] in cierre] or xs
            for x in xs:
                por_inf.setdefault(x[5], {}).setdefault(anio, x[0])
        malos = errores_de_escala(por_inf)
        for anio, xs in vistos.items():
            for x in xs:
                if (x[5], anio) not in malos and (anio not in este or x[5] > este[anio][5]):
                    este[anio] = x
        for anio, v in este.items():
            out.setdefault(anio, v)
    if rotulo == "Ingresos" and facts.get("cik") in IMPUESTO_AL_CONSUMO:
        us, imp = (facts.get("facts") or {}).get("us-gaap") or {}, {}
        for con in IMPUESTO_AL_CONSUMO[facts["cik"]]:
            for f in ((us.get(con) or {}).get("units") or {}).get("USD") or []:
                if f.get("form") in FORMULARIOS and f.get("start") and 350 <= (_dt.date.fromisoformat(f["end"]) - _dt.date.fromisoformat(f["start"])).days <= 380:
                    imp.setdefault(anio_fiscal(f["end"]), float(f["val"]))
        out = {a: (v[0] - imp[a],) + tuple(v[1:]) for a, v in out.items() if a in imp}
    return out


# 24/12/2026: Altria informa las ventas con el impuesto al tabaco adentro; van sin él, como los años de Yahoo (yahoo_limpio.sin_impuesto_al_consumo)
IMPUESTO_AL_CONSUMO = {764180: ("OtherCostOfOperatingRevenue", "ExciseAndSalesTaxes")}
MISMA_FILA = 0.10


OTRA_FIJA = {"TM": ("Inversión en activos fijos (CAPEX)",), "GM": ("Gasto por intereses",), "ING": ("Ingresos",), "MUFG": ("Ingresos",)}      # sin ningún año en común para comparar: el informe viejo de
#                                 Toyota no suma los autos que alquila (1.408 contra 3.706) y el de General Motors suma los de su financiera (4.121 contra 987)
#                                 ING y MUFG: la SEC lleva otra contabilidad que la que publica el banco (ver control_ventas.SA_OTRA_DEFINICION)
MISMA_FIJA = {"NIO": ("Ingresos",), "WB": ("Inversión en activos fijos (CAPEX)",)}      # lo raro es el año en común, no los viejos: en NIO la lectura de la SEC de
#                                 2022 y 2023 toma otro renglón (123 millones de yuanes) y en Weibo es Yahoo el que en 2022 suma otra compra (197 contra 43)
SALTO_ENTRE_FUENTES = 2.0


def otra_definicion(sec_anios, reg, ticker=None):
    """24/12/2026 (error corregido; regla de Guille del 15/12: toda definición se aplica igual en los años que muestra la ficha): las filas en que la SEC y lo
    guardado miden cosas distintas, o sea que difieren más de 10 % en TODOS los años que tienen los dos. General Motors: el CAPEX de la SEC no suma los autos
    que alquila y parecía que pasaba de 7.509 millones en 2021 a 21.187 en 2022. La ficha no muestra los años viejos de esas filas
    (historico.estados_completos, misma_definicion=True); el score de dividendos las sigue usando igual que antes. «Resultado operativo» no entra: la ficha
    muestra el oficial, que es el de la SEC. También entra la fila que difiere en el año en común más viejo y además pega un salto de más del doble justo donde
    se unen las dos fuentes: los intereses de Ford (4.593 → 1.282 millones: los viejos suman su financiera), las ventas de Lloyds, los intereses de Alibaba."""
    anios, out = (reg or {}).get("anios") or {}, []
    propios = sorted(a for a, x in anios.items() if x.get("fuente") != "SEC")
    for rot, g in GRUPO.items():
        if rot in TIPO or rot == "Resultado operativo":
            continue
        if rot in OTRA_FIJA.get(str(ticker or "").upper(), ()):
            out.append(rot)
        if rot in OTRA_FIJA.get(str(ticker or "").upper(), ()) + MISMA_FIJA.get(str(ticker or "").upper(), ()):
            continue
        r = []
        for a, x in sorted(anios.items()):
            s = sec_anios.get(a)
            if x.get("fuente") == "SEC" or not s or s.get("moneda") != x.get("moneda", "USD"):
                continue
            y, z = (x.get(g) or {}).get(rot), (s.get(g) or {}).get(rot)
            if y and z:
                r.append(abs(abs(y) / abs(z) - 1))
        if not r:
            continue
        viejo = next((abs(v) for a in sorted(sec_anios, reverse=True) if propios and a < propios[0] and sec_anios[a].get("moneda") == anios[propios[0]].get("moneda", "USD")
                      for v in [(sec_anios[a].get(g) or {}).get(rot)] if v), None)
        nuevo = next((abs(v) for a in propios for v in [(anios[a].get(g) or {}).get(rot)] if v), None)
        salto = viejo and nuevo and max(viejo / nuevo, nuevo / viejo) > SALTO_ENTRE_FUENTES
        if min(r) > MISMA_FILA or (r[0] > MISMA_FILA and salto):
            out.append(rot)
    if "Inversión en activos fijos (CAPEX)" in out or "Flujo de efectivo operativo" in out:
        out.append("Flujo de efectivo libre")
    return sorted(out)


def serie(facts, tax, concepto, instantaneo=False):
    """v1.5.127 (prueba de la valuación propia, Guille 15/12): {año: (valor, unidad, fecha fin, presentado)} de un concepto suelto de la SEC,
    con las mismas reglas que `anuales` (informes anuales; flujos de un año completo; balances a la fecha de cierre más nueva del año)."""
    c = ((facts.get("facts") or {}).get(tax) or {}).get(concepto)
    out = {}
    if not c:
        return out
    for unidad, filas in (c.get("units") or {}).items():
        for f in filas:
            if f.get("form") not in FORMULARIOS or f.get("val") is None or not f.get("end"):
                continue
            fin = f["end"]
            if not instantaneo:
                ini = f.get("start")
                if not ini:
                    continue
                if not 350 <= (_dt.date.fromisoformat(fin) - _dt.date.fromisoformat(ini)).days <= 380:
                    continue
            anio = anio_fiscal(fin)
            prev = out.get(anio)
            clave = (fin, f.get("filed", ""))
            if not prev or clave > (prev[2], prev[3]):
                out[anio] = (float(f["val"]), unidad.split("/")[0], fin, f.get("filed", ""))
    return out


def a_anios(facts):
    """companyfacts -> {"2015": {"moneda", "presentado", "resultados": {rot: v}, "balance": {…}, "flujo": {…}}} con los rótulos de la app.
    La moneda de cada año es la de sus ingresos (o la más repetida); los datos en otra moneda ese año se descartan."""
    por_rot = {r: anuales(facts, r) for r in CONCEPTOS}
    anios = sorted({a for v in por_rot.values() for a in v})
    out = {}
    for a in anios:
        vals = {r: por_rot[r][a] for r in CONCEPTOS if a in por_rot[r]}
        monedas = [v[1] for v in vals.values()]
        moneda = vals["Ingresos"][1] if "Ingresos" in vals else max(set(monedas), key=monedas.count)
        rec = {"moneda": moneda}
        for r, v in vals.items():
            if v[1] != moneda:
                continue
            x = -abs(v[0]) if r in NEGATIVOS and v[0] else v[0]              # sin «−0»
            rec.setdefault(GRUPO[r], {})[r] = x
        fl = rec.get("flujo") or {}
        if fl.get("Flujo de efectivo operativo") is not None and fl.get("Inversión en activos fijos (CAPEX)") is not None:
            fl["Flujo de efectivo libre"] = fl["Flujo de efectivo operativo"] + fl["Inversión en activos fijos (CAPEX)"]
        eps = vals.get("Ganancia por acción (diluida)")
        rec["presentado"] = (eps[5] if eps else max((v[5] for v in vals.values()), default="")) or ""
        if any(rec.get(g) for g in ("resultados", "balance", "flujo")):
            out[str(a)] = rec
    return out


def coincide(sec_anios, reg):
    """¿La SEC y lo guardado (Yahoo) dicen lo mismo en los años que tienen los dos? -> (True/False/None si no hay año en común, detalle).
    Se mira el año en común más nuevo, en la misma moneda: alcanza con que coincida el resultado neto o los ingresos (dentro de 5 %).
    v1.5.61: primero el resultado neto. Los ingresos solos dejaban afuera a bancos, financieras y empresas con impuestos especiales
    (Altria, Diageo, Morgan Stanley, American Express, Berkshire…), donde cada fuente arma la cifra de ventas a su manera."""
    guard = (reg or {}).get("anios") or {}
    comunes = sorted((a for a in set(sec_anios) & set(guard) if guard[a].get("fuente") != "SEC"), reverse=True)
    for a in comunes:
        s, g = sec_anios[a], guard[a]
        if s.get("moneda") != g.get("moneda", "USD"):
            return False, f"{a}: la SEC informa en {s.get('moneda')} y lo guardado está en {g.get('moneda', 'USD')}"
        dets, alguno = [], False
        for rot in (NETO_ROT, "Ingresos"):
            vs, vg = (s.get("resultados") or {}).get(rot), (g.get("resultados") or {}).get(rot)
            if vs is None or vg in (None, 0):
                continue
            dif = abs(vs - vg) / abs(vg)
            dets.append(f"{rot}: SEC {vs:,.0f} vs guardado {vg:,.0f} ({dif:.1%})")
            alguno = alguno or dif <= TOLERANCIA_SOLAPE
        if dets:
            return alguno, f"{a} " + "; ".join(dets)
    return None, "sin año en común para comparar"


def _cifras_coinciden(s, g):
    """Resultado neto o ingresos dentro de TOLERANCIA_SOLAPE (sin mirar la etiqueta de moneda)."""
    for rot in (NETO_ROT, "Ingresos"):
        vs, vg = (s.get("resultados") or {}).get(rot), (g.get("resultados") or {}).get(rot)
        if vs is not None and vg not in (None, 0) and abs(vs - vg) / abs(vg) <= TOLERANCIA_SOLAPE:
            return True
    return False


def con_etiqueta_de_lo_guardado(sec_anios, reg):
    """v1.5.90: Yahoo a veces rotula mal la moneda: Vale, Embraer y Petrobras vienen en dólares con la etiqueta BRL (Petrobras 2024:
    resultado neto 7,5 mil millones, que son dólares; en reales fueron 36,6). La SEC trae esos años bien rotulados en USD y la comparación
    los salteaba por la etiqueta. Si todo lo guardado (no SEC) tiene una sola etiqueta, distinta de la de la SEC, y en el año en común más
    nuevo el resultado neto o los ingresos coinciden (5 %), las cifras están en la misma moneda: los años de la SEC en esa moneda pasan a
    llevar la etiqueta de lo guardado (y "moneda_sec" con la original), así la serie queda pareja y el resto de la app la trata como a
    los años de Yahoo. -> (sec_anios, detalle o "")."""
    guard = {a: r for a, r in ((reg or {}).get("anios") or {}).items() if r.get("fuente") != "SEC"}
    etiquetas = {r.get("moneda", "USD") for r in guard.values()}
    if len(etiquetas) != 1:
        return sec_anios, ""
    eg = etiquetas.pop()
    comunes = sorted(set(sec_anios) & set(guard), reverse=True)
    if not comunes:
        return sec_anios, ""
    a = comunes[0]
    es = sec_anios[a].get("moneda")
    if es == eg or not _cifras_coinciden(sec_anios[a], guard[a]):
        return sec_anios, ""
    out = {k: (dict(r, moneda=eg, moneda_sec=es) if r.get("moneda") == es else r) for k, r in sec_anios.items()}
    return out, f"lo guardado dice {eg} pero las cifras de {a} son las de la SEC en {es} (Yahoo rotula mal la moneda): se usan con la etiqueta {eg}"


# 24/12/2026 (error corregido): los demás renglones que Yahoo deja vacíos en sus años y la SEC tiene. Pasa cuando Yahoo carga un año a medias (Harmony y
# BrasilAgro 2025: sin resultado neto, flujo ni balance), cuando el año quedó guardado sin una parte (Skyworks 2022, sin el estado de resultados) o cuando no
# trae nunca un renglón (las recompras de Equinor, unos 5.900 millones de dólares por año).
COMPLETAR = tuple(r for r in CONCEPTOS if r not in HUECOS)
MISMO_ANIO = (("resultados", NETO_ROT), ("resultados", "Ingresos"), ("balance", "Activo total"), ("flujo", "Flujo de efectivo operativo"))
MISMA_BASE_EPS = 0.02
MONTO_MINIMO = 1e5
NUNCA_LO_TRAE = {"Recompra de acciones": 0.005}      # un renglón que Yahoo no trae en ningún año entra solo si pesa: 0,5 % del activo en 2 años o más


def _eps_misma_base(sec_anios, guard):
    """¿La ganancia por acción de la SEC y la guardada son la misma en todos los años que tienen las dos? (en los ADR no: por acción contra por ADR)"""
    r = []
    for a, g in guard.items():
        x, y = (g.get("resultados") or {}).get(EPS_ROT), ((sec_anios.get(a) or {}).get("resultados") or {}).get(EPS_ROT)
        if g.get("fuente") != "SEC" and x and y:
            r.append(abs(x / y - 1) <= MISMA_BASE_EPS)
    return bool(r) and all(r)


def _completables(sec_anios, reg):
    """{año: {renglones de COMPLETAR que se pueden completar}}: 1) el hueco suelto: Yahoo trae ese renglón en otro año; 2) la parte entera (resultados, balance o
    flujo) que falta, si la SEC trae al menos dos de sus renglones; 3) el renglón que Yahoo no trae nunca, si pesa (NUNCA_LO_TRAE)."""
    guard = {a: g for a, g in ((reg or {}).get("anios") or {}).items() if g.get("fuente") != "SEC"}
    otra, eps_ok, out = set(otra_definicion(sec_anios, reg)), _eps_misma_base(sec_anios, guard), {}
    trae = {r: any((g.get(GRUPO[r]) or {}).get(r) is not None for g in guard.values()) for r in COMPLETAR}
    for a, g in guard.items():
        s, r = sec_anios.get(a) or {}, set()
        for rot in COMPLETAR:
            gr = GRUPO[rot]
            v = (s.get(gr) or {}).get(rot)
            if v is None or (g.get(gr) or {}).get(rot) is not None or rot in otra or (rot == EPS_ROT and not eps_ok):
                continue
            if rot != EPS_ROT and 0 < abs(v) < MONTO_MINIMO:                 # Moderna 2025: recompras de «2 dólares» (están en millones)
                continue
            vacia = not any(x is not None for x in (g.get(gr) or {}).values())
            if (trae[rot] and not vacia) or (vacia and sum(GRUPO[q] == gr and (s.get(gr) or {}).get(q) is not None for q in COMPLETAR) >= 2):
                r.add(rot)
            elif rot in NUNCA_LO_TRAE and not trae[rot]:
                pesa = [b for b in guard if abs(((sec_anios.get(b) or {}).get(gr) or {}).get(rot) or 0) >= NUNCA_LO_TRAE[rot] * ((guard[b].get("balance") or {}).get("Activo total") or 9e99)]
                if len(pesa) >= 2:
                    r.add(rot)
        if r:
            out[a] = r
    return out


def huecos(sec_anios, reg):
    """v1.5.72: celdas de HUECOS (gasto por intereses, intereses pagados) que Yahoo deja vacías en sus años y la SEC sí tiene. 24/12/2026: también las de
    COMPLETAR (_completables), con la misma definición que lo guardado (otra_definicion) y, en la ganancia por acción, en la misma base.
    Cada año se controla por separado: misma moneda y resultado neto, ingresos, activo o flujo operativo dentro de 5 % (así es el mismo año fiscal).
    Los intereses se guardan en positivo (como el gasto por intereses de Yahoo). -> ({año: {grupo: {rot: v}, "moneda", "presentado"}}, [años que no coinciden])."""
    guard = (reg or {}).get("anios") or {}
    mas = _completables(sec_anios, reg)
    out, no = {}, []
    for a in sorted(guard):
        g = guard[a]
        if g.get("fuente") == "SEC" or a not in sec_anios:
            continue
        s = sec_anios[a]
        faltan = {}
        for rot in HUECOS + COMPLETAR:
            gr = GRUPO[rot]
            if (g.get(gr) or {}).get(rot) is not None or (rot in COMPLETAR and rot not in mas.get(a, ())):
                continue
            v = (s.get(gr) or {}).get(rot)
            if v is not None:
                faltan.setdefault(gr, {})[rot] = abs(v) if rot in HUECOS else v
        if not faltan:
            continue
        if s.get("moneda") != g.get("moneda", "USD") and not _cifras_coinciden(s, g):     # v1.5.90: etiqueta distinta, cifras iguales = vale
            no.append(f"{a}: la SEC informa en {s.get('moneda')} y lo guardado está en {g.get('moneda', 'USD')}")
            continue
        ok = False
        for gr, rot in MISMO_ANIO[:2] if not mas.get(a) else MISMO_ANIO:
            vs, vg = (s.get(gr) or {}).get(rot), (g.get(gr) or {}).get(rot)
            if vs is not None and vg not in (None, 0) and abs(vs - vg) / abs(vg) <= TOLERANCIA_SOLAPE:
                ok = True
                break
        if not ok:
            no.append(f"{a}: resultado neto e ingresos de la SEC no coinciden con lo guardado")
            continue
        fl = {**(g.get("flujo") or {}), **(faltan.get("flujo") or {})}      # flujo libre = operativo + CAPEX, con lo que haya de cada fuente
        o, c = fl.get("Flujo de efectivo operativo"), fl.get("Inversión en activos fijos (CAPEX)")
        if mas.get(a) and o is not None and c is not None and (g.get("flujo") or {}).get("Flujo de efectivo libre") is None:
            faltan.setdefault("flujo", {})["Flujo de efectivo libre"] = o - abs(c)
        out[a] = {**faltan, "moneda": g.get("moneda", "USD"), "presentado": s.get("presentado")}
    return out, no


def factor_por_accion(sec_anios, reg, splits=None):
    """v1.5.61: ¿la ganancia por acción de la SEC está en la misma base que la de lo guardado (Yahoo)? En los ADR muchas veces no: la SEC informa
    por acción ordinaria y Yahoo por ADR (TSMC: 1 ADR = 5 acciones; Coca-Cola FEMSA: 1 ADR = 80 acciones). También pasa cuando Yahoo rehízo
    sus cifras por un cambio en la cantidad de acciones que no figura como split.
    Se mide en el año más nuevo que tienen los dos, con el resultado neto coincidiendo (dentro de 5 %) y las dos ganancias por acción llevadas a
    hoy por los splits posteriores a su fecha: factor = Yahoo / SEC. Dentro de 5 % se toma 1 (misma base).
    -> (factor, detalle); factor None = no hay con qué comparar (se deja como viene)."""
    from data.historico import factor_despues
    guard = (reg or {}).get("anios") or {}
    for a in sorted((a for a in set(sec_anios) & set(guard) if guard[a].get("fuente") != "SEC"), reverse=True):
        s, g = sec_anios[a], guard[a]
        rs, rg = s.get("resultados") or {}, g.get("resultados") or {}
        es, ey, ns, ny = rs.get(EPS_ROT), rg.get(EPS_ROT), rs.get(NETO_ROT), rg.get(NETO_ROT)
        if None in (es, ey, ns, ny) or not ny or min(abs(es), abs(ey)) < EPS_MINIMA:
            continue
        if abs(ns - ny) / abs(ny) > TOLERANCIA_SOLAPE:
            continue
        es_hoy = es / factor_despues(splits, s.get("presentado") or "")
        ey_hoy = ey / factor_despues(splits, g.get("captura_acc", g.get("captura", "")))
        f = ey_hoy / es_hoy
        if f <= 0:
            continue
        if BASE_MIN <= f <= BASE_MAX:
            return 1.0, f"{a}: misma base por acción" + (f" (diferencia de {abs(f - 1):.0%}, no es otra base)" if abs(f - 1) > TOLERANCIA_SOLAPE else "")
        return round(f, 4), f"{a}: por acción, Yahoo {ey:,.4g} y SEC {es:,.4g} (factor {f:,.3g})"
    return None, "sin año en común con ganancia por acción para comparar"


def diagnostico(facts):
    """Para «sin datos»: qué trae el archivo de la SEC (nombre, cantidad de conceptos y cuáles de los nuestros tiene, con sus formularios)."""
    f = facts.get("facts") or {}
    partes = [f"entidad «{facts.get('entityName', '?')}»"] + [f"{tax}: {len(v)} conceptos" for tax, v in f.items()]
    vistos = []
    for rot, lista in CONCEPTOS.items():
        for tax, concepto in lista:
            c = (f.get(tax) or {}).get(concepto)
            if c:
                formas = sorted({x.get("form") for filas in (c.get("units") or {}).values() for x in filas if x.get("form")})
                vistos.append(f"{concepto} ({', '.join(formas[:4])})")
                break
    return "; ".join(partes) + ("; nuestros conceptos: " + ", ".join(vistos[:5]) if vistos else "; ninguno de nuestros conceptos")


def union_por_accion(reg, splits=None):
    """v1.5.63: control final de la unión entre el último año de la SEC y el primero de Yahoo. Compara las acciones implícitas
    (resultado neto ÷ ganancia por acción, ya ajustadas por splits) de los dos años: si cambian más de lo normal (menos de 0,6 o más de 1,6
    veces), la ganancia por acción de la SEC quedó en otra base. -> (True/False/None si no hay con qué comparar, relación)."""
    from data.historico import factor_despues
    an = (reg or {}).get("anios") or {}

    def acciones(a):
        r = an[a].get("resultados") or {}
        e, n = r.get(EPS_ROT), r.get(NETO_ROT)
        if not e or not n or e <= 0 or n <= 0:
            return None
        return n / (e / factor_despues(splits, an[a].get("captura_acc", an[a].get("captura", ""))))

    sec = [a for a in sorted(an, reverse=True) if an[a].get("fuente") == "SEC" and acciones(a)]
    yah = [a for a in sorted(an) if an[a].get("fuente") != "SEC" and acciones(a)]
    if not sec or not yah:
        return None, None
    rel = acciones(sec[0]) / acciones(yah[0])
    return SALTO_UNION[0] <= rel <= SALTO_UNION[1], round(rel, 2)


def quitar_por_accion(reg):
    """Saca la ganancia por acción de los años de la SEC (cuando no se pudo poner en la base de Yahoo). -> años tocados."""
    tocados = []
    for a, r in ((reg or {}).get("anios") or {}).items():
        if r.get("fuente") == "SEC" and EPS_ROT in (r.get("resultados") or {}):
            r["resultados"] = {k: v for k, v in r["resultados"].items() if k != EPS_ROT}
            r["sin_por_accion"] = True
            tocados.append(a)
    return sorted(tocados)


def por_informe(facts, rotulo=None):
    """v1.5.66/67: {presentado: {año: valor}} de un rótulo (por defecto la ganancia por acción) tal como vino en CADA informe anual (cada
    10-K/20-F trae 2 o 3 años). Sirve para saber en qué base está cada informe: entre dos informes la base cambia si hubo un split o un cambio
    de acciones por ADR."""
    rotulo = rotulo or EPS_ROT
    out = {}
    norma = norma_por_informe(facts)
    propios = de_otra_norma(facts, rotulo, norma)
    for tax, concepto in CONCEPTOS[rotulo]:
        c = ((facts.get("facts") or {}).get(tax) or {}).get(concepto)
        if not c:
            continue
        for unidad, filas in (c.get("units") or {}).items():
            for f in filas:
                if f.get("form") not in FORMULARIOS or f.get("val") is None or not f.get("end") or not f.get("start") or not f.get("filed"):
                    continue
                if f.get("accn") in propios and norma[f["accn"]] != tax:
                    continue
                dias = (_dt.date.fromisoformat(f["end"]) - _dt.date.fromisoformat(f["start"])).days
                if not 350 <= dias <= 380:
                    continue
                out.setdefault(f["filed"], {}).setdefault(anio_fiscal(f["end"]), float(f["val"]))
    for p, a in errores_de_escala(out):
        out[p].pop(a, None)
    return {p: d for p, d in out.items() if d}


def eps_por_informe(facts):
    return por_informe(facts, EPS_ROT)


def _parecidos(a, b, tol=TOLERANCIA_SOLAPE):
    return a is not None and b is not None and b != 0 and abs(a - b) / abs(b) <= tol


def factores_por_informe(facts, reg, splits=None):
    """v1.5.66: factor de cada informe de la SEC para llevar su ganancia por acción a la base de HOY de Yahoo.
    - directo: el informe comparte años con Yahoo -> mediana de (Yahoo llevado a hoy ÷ SEC) en esos años;
    - encadenado: el informe no comparte años con Yahoo -> se encadena con el informe más nuevo que ya tiene factor y comparte un año.
    v1.5.67: solo cuentan los años en que el RESULTADO NETO también coincide (dentro de 5 %) entre los dos lados: si un informe cuenta la
    ganancia de otra forma (por ejemplo, con o sin un negocio vendido o escindido, como Johnson & Johnson con Kenvue), ese año no sirve para
    medir la base. Y los años que se usan tienen que dar el mismo factor (dentro de 10 %); si no, el informe no se puede verificar.
    Un factor entre 0,8 y 1,25 se toma como 1; uno fuera de 1/250 a 250 se descarta. -> {presentado: (factor, "directo"/"encadenado")}"""
    from statistics import median

    from data.historico import factor_despues
    yh, yn = {}, {}
    for a, g in ((reg or {}).get("anios") or {}).items():
        if g.get("fuente") == "SEC":
            continue
        r = g.get("resultados") or {}
        e = r.get(EPS_ROT)
        if e is not None and abs(e) >= EPS_MINIMA:
            yh[int(a)] = e / factor_despues(splits, g.get("captura_acc", g.get("captura", "")))
            yn[int(a)] = r.get(NETO_ROT)
    inf, net = por_informe(facts, EPS_ROT), por_informe(facts, NETO_ROT)

    def coherente(rs):
        return rs and max(rs) / min(rs) <= 1.10 if all(x > 0 for x in rs) else False

    fac = {}
    for p in inf:
        rs = [yh[y] / v for y, v in inf[p].items() if y in yh and abs(v) >= EPS_MINIMA and yh[y] * v > 0
              and _parecidos((net.get(p) or {}).get(y), yn.get(y))]
        if coherente(rs):
            fac[p] = (median(rs), "directo")
    for p in sorted(inf, reverse=True):
        if p in fac:
            continue
        for q in sorted(q for q in fac if q > p):          # el informe más nuevo y más cercano primero
            rs = [inf[q][y] / v for y, v in inf[p].items() if y in inf[q] and abs(v) >= EPS_MINIMA and abs(inf[q][y]) >= EPS_MINIMA
                  and inf[q][y] * v > 0 and _parecidos((net.get(p) or {}).get(y), (net.get(q) or {}).get(y))]
            if coherente(rs):
                fac[p] = (fac[q][0] * median(rs), "encadenado")
                break
    out = {}
    for p, (f, modo) in fac.items():
        if not 1 / 250 <= f <= 250:
            continue
        out[p] = (1.0 if BASE_MIN <= f <= BASE_MAX else round(f, 4), modo)
    return out


def llevar_a_base(sec_anios, facts, reg, splits=None, hoy=None):
    """v1.5.66: pasa la ganancia por acción de cada año de la SEC a la base de hoy de Yahoo con el factor de SU informe. El año queda con
    "base_acc" = hoy (ya no se le aplican los splits anteriores a hoy), "factor_accion" si no es 1 y "modo_accion". Un año cuyo informe no se
    pudo llevar a la base de Yahoo queda sin ganancia por acción ("sin_por_accion"). -> (años, factores, años sin base)"""
    hoy = hoy or _dt.date.today().isoformat()
    fac = factores_por_informe(facts, reg, splits)
    out, sin = {}, []
    for a, rec in sec_anios.items():
        rec = {k: (dict(v) if isinstance(v, dict) else v) for k, v in rec.items()}
        r = rec.get("resultados") or {}
        if EPS_ROT in r:
            p = rec.get("presentado")
            if p in fac:
                f, modo = fac[p]
                r[EPS_ROT] = r[EPS_ROT] * f
                rec["base_acc"], rec["modo_accion"] = hoy, modo
                if f != 1.0:
                    rec["factor_accion"] = f
            else:
                r.pop(EPS_ROT)
                rec["sin_por_accion"] = True
                sin.append(a)
        out[a] = rec
    return out, fac, sorted(sin)


def doce_meses(vs, fin):
    """{forma: valor} de los 12 meses que terminan en «fin» (fecha), con los períodos que informa un concepto de la SEC."""
    import datetime as dt

    def _fecha(x):
        return dt.date.fromisoformat(str(x)[:10])
    p, out = {}, {}
    for s, e, v, f in vs:
        if s:
            p.setdefault((s, e), []).append((f, v))
    p = {k: [v for _, v in sorted(x)] for k, x in p.items()}
    dias = {k: (_fecha(k[1]) - _fecha(k[0])).days for k in p}

    def cerca(a, b, t=10):
        return abs((a - b).days) <= t
    anios = [k for k in p if 350 <= dias[k] <= 380]
    for k in anios:
        if cerca(_fecha(k[1]), fin):
            out["año"] = p[k][-1]
    ant = [k for k in anios if 20 < (fin - _fecha(k[1])).days < 360]
    if ant:
        a = max(ant, key=lambda k: k[1])
        y = next((k for k in p if cerca(_fecha(k[1]), fin) and cerca(_fecha(k[0]), _fecha(a[1]), 12)), None)
        un = dt.timedelta(days=365)
        q = y and next((k for k in p if cerca(_fecha(k[1]), _fecha(y[1]) - un, 12) and cerca(_fecha(k[0]), _fecha(y[0]) - un, 12)), None)
        if q:
            out["última presentación"] = p[a][-1] + p[y][-1] - p[q][-1]
            out["presentación original"] = p[a][0] + p[y][-1] - p[q][0]
    tri = {k[1]: (p[k][-1], p[k][0]) for k in p if 80 <= dias[k] <= 100}
    for a in p:
        for b in p:
            if a[0] == b[0] and 80 <= (_fecha(a[1]) - _fecha(b[1])).days <= 100 and a[1] not in tri:
                tri[a[1]] = (p[a][-1] - p[b][-1], p[a][0] - p[b][0])
    s = [next((t for t in tri if cerca(_fecha(t), fin - dt.timedelta(days=91 * i), 14)), None) for i in range(4)]
    if all(s):
        out["cuatro trimestres"], out["cuatro trimestres originales"] = sum(tri[x][0] for x in s), sum(tri[x][1] for x in s)
    return out


FLUJO_12M = {"Flujo de efectivo operativo": ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
             "Inversión en activos fijos (CAPEX)": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
             "Gasto por intereses": ("InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestAndDebtExpense")}


def flujo_12m(facts, fin):
    """24/12/2026: {rótulo: (12 meses que terminan en `fin`, {año fiscal: valor})} con lo presentado a la SEC, en dólares, última presentación de cada período.
    Lo usan control_filas.arbitrar_12m cuando las dos cuentas de Yahoo no coinciden (DuPont después de separar Qnity: 2.646 y 204 millones; la SEC, 1.129)
    y control_filas.completar_12m para los intereses que Yahoo deja vacíos (NextEra: Stock Analysis da 585 millones, un solo trimestre)."""
    import datetime as dt
    out, us = {}, ((facts or {}).get("facts") or {}).get("us-gaap") or {}
    for rot, conceptos in FLUJO_12M.items():
        for con in conceptos:
            vs = [(y.get("start"), y["end"], y["val"], y.get("filed") or "") for y in ((us.get(con) or {}).get("units") or {}).get("USD") or [] if y.get("start")]
            v = doce_meses(vs, fin).get("última presentación")
            if v is None:
                continue
            anios = {}
            for s, e, x, f in sorted(vs, key=lambda z: z[3]):
                if 350 <= (dt.date.fromisoformat(e) - dt.date.fromisoformat(s)).days <= 380:
                    anios[anio_fiscal(e)] = x
            out[rot] = (v, anios)
            break
    return out
