"""v1.5.127 — Prueba de la valuación EV/EBITDA propia (Guille 15/12/2026). NO CAMBIA NINGÚN DATO: solo mide.

Decisiones de Guille que esta prueba prepara:
- EV/EBITDA con NUESTRO EBITDA en todos lados (dato de hoy, años de la mediana, archivo y años de la ficha).
- Años viejos de la mediana desde la SEC (opción B): hacen falta depreciación, caja, deuda y acciones de cada año.
- EV = capitalización + deuda + participación minoritaria + acciones preferidas − (caja + inversiones de corto plazo) (fórmula completa).
- Alquileres, opción A (según la norma de cada empresa): US GAAP → deuda sin alquileres operativos (con los financieros);
  IFRS → deuda con alquileres. En las IFRS no entran años anteriores a 2019 (cambio de norma).
- Empresas con menos de 3 años: sin EV/EBITDA.

Para cada empresa con datos en la SEC compara, en los años que tienen los dos, lo de la SEC con lo que guarda el archivo (Yahoo),
dice qué incluye la «Deuda total» de Yahoo (sin alquileres, con los financieros o con todos) y cuenta cuántos años completos
habría para la mediana. Resultado: bloque en resultados_sec.txt (`texto`) y detalle en data/medicion_ev.json.
"""
import datetime as _dt

from data import sec as S

TOL = S.TOLERANCIA_SOLAPE          # 5 %, la misma tolerancia que ya usa la SEC para sumar años
ANIOS_MEDIANA = 10                 # se cuentan años completos dentro de los últimos 10
IFRS_DESDE = 2019                  # Guille 15/12: en las IFRS no entran años anteriores a 2019
MIN_ANIOS = 3                      # con menos, sin EV/EBITDA (Guille 15/12)

DA = [("us-gaap", "DepreciationDepletionAndAmortization"), ("us-gaap", "DepreciationAmortizationAndAccretionNet"),
      ("us-gaap", "DepreciationAndAmortization"), ("us-gaap", "DepreciationAmortizationAndOther"),
      ("ifrs-full", "AdjustmentsForDepreciationAndAmortisationExpense"), ("ifrs-full", "DepreciationAndAmortisationExpense"),
      ("ifrs-full", "AdjustmentsForDepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss"),
      ("ifrs-full", "DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss")]
DA.insert(4, ("us-gaap", "Depreciation"))       # v1.5.127 (16/12): Alphabet informa solo «Depreciation» (2021 en adelante)
DA_SUMA = (("us-gaap", "Depreciation"), ("us-gaap", "AmortizationOfIntangibleAssets"))
# v1.5.127 (16/12): sumas que reproducen la depreciación de Yahoo (con 160 de 205 empresas coinciden todos los años en común)
DA_SUMAS = [("Depreciation", "AmortizationOfIntangibleAssets"), ("Depreciation", "AdjustmentForAmortization"),
            ("Depreciation", "FinanceLeaseRightOfUseAssetAmortization"),
            ("Depreciation", "AmortizationOfIntangibleAssets", "FinanceLeaseRightOfUseAssetAmortization"),
            ("DepreciationDepletionAndAmortization", "AmortizationOfIntangibleAssets")]

# v1.5.127 (Guille 16/12/2026): la deuda de la SEC se lee AÑO POR AÑO. Las empresas cambian de rótulo con los años (Broadcom usó LongTermDebt
# hasta 2021 y después otros): con un solo rótulo para todos los años la deuda reciente quedaba vacía. Por año: el primer total con dato; si no
# hay, largo + corto; con o sin préstamos de corto plazo según cuál coincide con la deuda financiera de Yahoo (deuda total − alquileres).
DEUDA_ANUAL = {
    "US GAAP": {"tax": "us-gaap",
                "total": ["LongTermDebt", "DebtLongtermAndShorttermCombinedAmount", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
                          "DebtAndCapitalLeaseObligations"],
                "largo": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermNotesPayable", "SeniorLongTermNotes",
                          "ConvertibleNotesPayableNoncurrent", "OtherLongTermDebtNoncurrent"],
                "corto": ["LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "ConvertibleNotesPayableCurrent",
                          "NotesPayableCurrent"],
                "otros": ["ShortTermBorrowings", "CommercialPaper"]},
    "IFRS": {"tax": "ifrs-full", "total": ["Borrowings"],
             "largo": ["NoncurrentPortionOfNoncurrentBorrowings", "LongtermBorrowings", "NoncurrentBorrowings"],
             "corto": ["CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings", "ShorttermBorrowings", "CurrentPortionOfLongtermBorrowings",
                       "CurrentBorrowings"],
             "otros": []}}
SIN_DEUDA_MAX = 1e6        # deuda financiera de Yahoo por debajo de 1 millón en todos sus años = empresa sin deuda (Guille 16/12)

CAJA = ("us-gaap", "CashAndCashEquivalentsAtCarryingValue")
CAJA_IFRS = ("ifrs-full", "CashAndCashEquivalents")
CAJA_CP = ("us-gaap", "CashCashEquivalentsAndShortTermInvestments")
CP = [("us-gaap", "ShortTermInvestments"), ("us-gaap", "MarketableSecuritiesCurrent"),
      ("us-gaap", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"), ("us-gaap", "OtherShortTermInvestments")]
CP_IFRS = [("ifrs-full", "CurrentInvestments"), ("ifrs-full", "ShorttermInvestments"), ("ifrs-full", "OtherCurrentFinancialAssets")]

DEUDA_US = {"total": [("us-gaap", "LongTermDebt"), ("us-gaap", "DebtLongtermAndShorttermCombinedAmount")],
            "largo": [("us-gaap", "LongTermDebtNoncurrent")],
            "corto": [("us-gaap", "LongTermDebtCurrent"), ("us-gaap", "DebtCurrent")],
            "otros": [("us-gaap", "ShortTermBorrowings"), ("us-gaap", "CommercialPaper")]}
DEUDA_IFRS = {"total": [("ifrs-full", "Borrowings")],
              "largo": [("ifrs-full", "NoncurrentPortionOfNoncurrentBorrowings"), ("ifrs-full", "LongtermBorrowings")],
              "corto": [("ifrs-full", "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings"), ("ifrs-full", "ShorttermBorrowings")],
              "otros": []}
ALQ_FIN = {"total": [("us-gaap", "FinanceLeaseLiability")], "largo": [("us-gaap", "FinanceLeaseLiabilityNoncurrent")],
           "corto": [("us-gaap", "FinanceLeaseLiabilityCurrent")]}
ALQ_OP = {"total": [("us-gaap", "OperatingLeaseLiability")], "largo": [("us-gaap", "OperatingLeaseLiabilityNoncurrent")],
          "corto": [("us-gaap", "OperatingLeaseLiabilityCurrent")]}
ALQ_IFRS = {"total": [("ifrs-full", "LeaseLiabilities")], "largo": [("ifrs-full", "NoncurrentLeaseLiabilities")],
            "corto": [("ifrs-full", "CurrentLeaseLiabilities")]}

ACCIONES = [("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"), ("ifrs-full", "AdjustedWeightedAverageShares"),
            ("ifrs-full", "WeightedAverageShares")]
MINORITARIA = [("us-gaap", "MinorityInterest"), ("ifrs-full", "NoncontrollingInterests")]
PREFERIDAS = [("us-gaap", "PreferredStockValue"), ("us-gaap", "PreferredStockValueOutstanding"),
              ("us-gaap", "PreferredStockIncludingAdditionalPaidInCapital")]
OPERATIVO = [("us-gaap", "OperatingIncomeLoss"), ("ifrs-full", "ProfitLossFromOperatingActivities")]


def norma(facts):
    """«IFRS» si el último informe anual está hecho con la taxonomía ifrs-full; si no, «US GAAP». 24/12/2026 (error corregido): se contaban los renglones de
    toda la historia y ganaba la norma vieja: Toyota, Honda y Sony (con IFRS desde 2015-2021), Agnico Eagle y Gold Fields figuraban con US GAAP y la app les
    sacaba los alquileres de la deuda, que en IFRS van adentro (Guille, 15/12/2026)."""
    f, n = facts.get("facts") or {}, {}
    for tax in ("us-gaap", "ifrs-full"):
        for c in (f.get(tax) or {}).values():
            for filas in (c.get("units") or {}).values():
                for x in filas:
                    if x.get("form") in S.FORMULARIOS and x.get("filed"):
                        n.setdefault(x["filed"], {"us-gaap": 0, "ifrs-full": 0})[tax] += 1
    if n:
        u = n[max(n)]
        return "IFRS" if u["ifrs-full"] > u["us-gaap"] else "US GAAP"
    return "IFRS" if len(f.get("ifrs-full") or {}) > len(f.get("us-gaap") or {}) else "US GAAP"


def primero_la_norma(tags, nor):
    """Los rótulos de la norma de la empresa antes que los de la otra (Honda tiene resultado operativo de EE.UU. solo hasta 2014)."""
    tax = "ifrs-full" if nor == "IFRS" else "us-gaap"
    return sorted(tags, key=lambda x: x[0] != tax)


def _primero(facts, tags, inst=False):
    """(serie {año: (valor, unidad)}, concepto) del primer concepto con datos."""
    for tax, c in tags:
        s = S.serie(facts, tax, c, inst)
        if s:
            return {a: (v[0], v[1]) for a, v in s.items()}, f"{tax}:{c}"
    return {}, None


def _bloque(facts, partes, inst=True):
    """Total de un pasivo: el concepto total, o largo + corto (+ otros) año por año. Devuelve ({año: (valor, unidad)}, cómo se armó)."""
    tot, c = _primero(facts, partes.get("total", []), inst)
    if tot:
        out = dict(tot)
        for t in partes.get("otros", []):
            s = _primero(facts, [t], inst)[0]
            for a, (v, u) in s.items():
                if a in out and out[a][1] == u:
                    out[a] = (out[a][0] + v, u)
        return out, c
    lar, cl = _primero(facts, partes.get("largo", []), inst)
    cor, cc = _primero(facts, partes.get("corto", []), inst)
    out = {}
    for a in set(lar) | set(cor):
        vs = [x for x in (lar.get(a), cor.get(a)) if x]
        if len({u for _, u in vs}) == 1:
            out[a] = (sum(v for v, _ in vs), vs[0][1])
    for t in partes.get("otros", []):
        s = _primero(facts, [t], inst)[0]
        for a, (v, u) in s.items():
            if a in out and out[a][1] == u:
                out[a] = (out[a][0] + v, u)
    return out, " + ".join(x for x in (cl, cc) if x) or None


def _serie_inst(facts, tax, c):
    return {a: (v[0], v[1]) for a, v in S.serie(facts, tax, c, True).items()}


def _deuda_por_anio(facts, nor, con_otros):
    """{año: (valor, unidad)} de la deuda financiera de la SEC, eligiendo el rótulo año por año (v1.5.127, Guille 16/12)."""
    P = DEUDA_ANUAL["IFRS" if nor == "IFRS" else "US GAAP"]
    tax = P["tax"]
    sT, sL, sC, sO = ([_serie_inst(facts, tax, c) for c in P[k]] for k in ("total", "largo", "corto", "otros"))
    anios = set().union(*[set(x) for x in sT + sL + sC])
    out = {}
    for a in anios:
        t = next((x[a] for x in sT if a in x), None)
        if t is None:
            vs = [v for v in (next((x[a] for x in sL if a in x), None), next((x[a] for x in sC if a in x), None)) if v]
            if not vs or len({u for _, u in vs}) > 1:
                continue
            t = (sum(v for v, _ in vs), vs[0][1])
        if con_otros:
            o = next((x[a] for x in sO if a in x), None)
            if o and o[1] == t[1]:
                t = (t[0] + o[0], t[1])
        out[a] = t
    return out


def _sumar(*series):
    """Suma año por año las series que tienen dato ese año (misma unidad); la primera manda los años."""
    if not series or not series[0]:
        return {}
    out = {}
    for a, (v, u) in series[0].items():
        tot = v
        for s in series[1:]:
            x = (s or {}).get(a)
            if x and x[1] == u:
                tot += x[0]
        out[a] = (tot, u)
    return out


def _ok(x, y):
    return x is not None and y is not None and abs(x - y) <= TOL * max(abs(y), 1)


def _yahoo(reg, grupo, fila):
    """{año: (valor, moneda)} de una fila del archivo, solo años bajados de Yahoo (no los que ya vinieron de la SEC)."""
    out = {}
    for a, d in ((reg or {}).get("anios") or {}).items():
        if d.get("fuente") == "SEC":
            continue
        v = (d.get(grupo) or {}).get(fila)
        if v is not None:
            out[int(a)] = (float(v), d.get("moneda"))
    return out


def _comparar(sec, yah, absoluto=False):
    """(años en común, años que coinciden) entre una serie de la SEC y una de Yahoo (misma moneda; para acciones no se mira moneda)."""
    comun = ok = 0
    for a, (y, mon) in yah.items():
        s = sec.get(a)
        if not s or (not absoluto and s[1] != mon):
            continue
        comun += 1
        ok += _ok(abs(s[0]) if absoluto else s[0], abs(y) if absoluto else y)
    return comun, ok


def medir(facts, reg, mcap=None, hoy=None):
    """Mide una empresa. reg = su entrada en data/historico/estados.json; mcap = capitalización del cache (dólares)."""
    hoy = hoy or _dt.date.today()
    nor = norma(facts)
    r = {"norma": nor}

    # --- depreciación: el concepto de la SEC que más coincide con la de Yahoo ---
    y_da = _yahoo(reg, "flujo", "Depreciación y amortización")
    cands = [(f"{t}:{c}", _primero(facts, [(t, c)])[0]) for t, c in DA]
    for combo in DA_SUMAS:                                  # v1.5.127 (16/12): sumas que arma Yahoo (depreciación + amortización de intangibles…)
        partes = [_primero(facts, [("us-gaap", c)])[0] for c in combo]
        if all(partes):
            base = partes[0]
            suma = {a: (sum(abs(p[a][0]) for p in partes), base[a][1]) for a in base if all(a in p and p[a][1] == base[a][1] for p in partes)}
            if suma:
                cands.append(("us-gaap:" + " + ".join(combo), suma))
    mejor = None
    for nombre, s in cands:
        if not s:
            continue
        comun2, ok2 = _comparar({a: (abs(v), u) for a, (v, u) in s.items()}, {a: (abs(v), m) for a, (v, m) in y_da.items()})
        clave = (ok2, comun2, len(s))
        if mejor is None or clave > mejor[0]:
            mejor = (clave, nombre, {a: (abs(v), u) for a, (v, u) in s.items()})
    da_sec = mejor[2] if mejor else {}
    r["depreciacion"] = {"concepto": mejor[1] if mejor else None, "comun": mejor[0][1] if mejor else 0,
                         "coinciden": mejor[0][0] if mejor else 0, "anios_sec": sorted(da_sec), "anios_yahoo": sorted(y_da)}

    # --- caja + inversiones de corto plazo (Guille 15/12) ---
    y_caja = _yahoo(reg, "balance", "Caja e inversiones de corto plazo")
    if nor == "IFRS":
        solo, _ = _primero(facts, [CAJA_IFRS], True)
        cp, ccp = _primero(facts, CP_IFRS, True)
        opciones = {"caja + inversiones de corto plazo": _sumar(solo, cp) if cp else {}, "solo caja": solo}
    else:
        solo, _ = _primero(facts, [CAJA], True)
        junta, _ = _primero(facts, [CAJA_CP], True)
        cp, ccp = _primero(facts, CP, True)
        opciones = {"caja + inversiones de corto plazo": junta or (_sumar(solo, cp) if cp else {}), "solo caja": solo}
    r["caja"] = {k: _comparar(v, y_caja) for k, v in opciones.items()}
    caja_sec = opciones["caja + inversiones de corto plazo"] or opciones["solo caja"]
    r["caja_usa"] = "caja + inversiones de corto plazo" if opciones["caja + inversiones de corto plazo"] else ("solo caja (la SEC no separa las inversiones)" if caja_sec else None)

    # --- deuda: qué incluye la «Deuda total» de Yahoo y la deuda de la regla A ---
    y_deuda = _yahoo(reg, "balance", "Deuda total")
    y_alq = _yahoo(reg, "balance", "Deuda por arrendamientos")
    if nor == "IFRS":
        fin, cfin = _bloque(facts, DEUDA_IFRS)
        alq, calq = _bloque(facts, ALQ_IFRS)
        variantes = {"sin alquileres": fin, "con todos los alquileres": _sumar(fin, alq) if alq else {}}
        regla_a = variantes["con todos los alquileres"] or fin
        alquileres = {"alquileres (IFRS)": alq}
    else:
        fin, cfin = _bloque(facts, DEUDA_US)
        afin, _ = _bloque(facts, ALQ_FIN)
        aop, _ = _bloque(facts, ALQ_OP)
        variantes = {"sin alquileres": fin, "con alquileres financieros": _sumar(fin, afin) if afin else {},
                     "con todos los alquileres": _sumar(fin, afin, aop) if (afin or aop) else {}}
        regla_a = variantes["con alquileres financieros"] or fin
        alquileres = {"alquileres financieros": afin, "alquileres operativos": aop,
                      "financieros + operativos": _sumar(afin, aop) if afin else aop}
    comp = {k: _comparar(v, y_deuda) for k, v in variantes.items() if v}
    ult = max(y_deuda) if y_deuda else None
    incluye = None
    if ult is not None:
        y = y_deuda[ult]
        cerca = [(abs(v[ult][0] - y[0]), k) for k, v in variantes.items() if v and ult in v and v[ult][1] == y[1] and _ok(v[ult][0], y[0])]
        incluye = min(cerca)[1] if cerca else "no coincide con ninguna"
    r["deuda"] = {"concepto": cfin, "yahoo_incluye": incluye, "anio": ult, "comparacion": comp,
                  "yahoo_ultimo": y_deuda.get(ult, (None,))[0] if ult else None,
                  "sec_ultimo": {k: v[ult][0] for k, v in variantes.items() if v and ult in v} if ult else {},
                  "alq_yahoo_vs_sec": {k: _comparar(v, y_alq) for k, v in alquileres.items() if v}}

    # --- v1.5.127 (Guille 16/12): deuda de la SEC año por año, controlada contra la deuda financiera de Yahoo (regla 5A) ---
    # US GAAP: deuda financiera de Yahoo = deuda total − fila de alquileres; la de la regla A suma los alquileres financieros de la SEC.
    # IFRS: la regla A es deuda + todos los alquileres, que es la deuda total de Yahoo.
    y_fin = {a: (v - (y_alq.get(a, (0,))[0] or 0), m) for a, (v, m) in y_deuda.items()}
    mejor_d = None
    for con_otros in (False, True):
        base = _deuda_por_anio(facts, nor, con_otros)
        if nor == "IFRS":
            serie_a = _sumar(base, alq) if (base and alq) else base
            comp_d = _comparar(serie_a, y_deuda)
        else:
            serie_a = _sumar(base, afin) if (base and afin) else base
            comp_d = max(_comparar(base, y_fin), _comparar(serie_a, y_fin), key=lambda x: (x[1], x[0]))
        clave = (comp_d[1], comp_d[0], not con_otros)
        if mejor_d is None or clave > mejor_d[0]:
            mejor_d = (clave, con_otros, base, serie_a, comp_d)
    _, con_otros, deuda_base, deuda_regla_a, comp_d = mejor_d
    sin_deuda_yahoo = bool(y_fin) and all(abs(v) < SIN_DEUDA_MAX for v, _ in y_fin.values())
    # ISRG (Guille 16/12, opción A): Yahoo no trae el renglón de deuda en ningún año y la SEC no tiene deuda financiera → cero
    anios_y = [k for k, d in ((reg or {}).get("anios") or {}).items() if d.get("fuente") != "SEC"]
    sin_renglon = bool(anios_y) and not y_deuda and not deuda_base
    r["deuda_anual"] = {"con_prestamos_cp": con_otros, "comparacion_financiera": comp_d,
                        "coincide_todos": bool(comp_d[0]) and comp_d[0] == comp_d[1],
                        "sin_deuda": sin_deuda_yahoo or sin_renglon, "sin_deuda_motivo": ("Yahoo: deuda financiera cero en todos sus años" if sin_deuda_yahoo
                                                                                           else ("Yahoo sin renglón de deuda y la SEC sin deuda financiera" if sin_renglon else None)),
                        "anios_sec": sorted(deuda_regla_a)}

    # --- acciones, participación minoritaria y preferidas ---
    acc, cacc = _primero(facts, primero_la_norma(ACCIONES, nor))
    y_acc = _yahoo(reg, "resultados", "Acciones promedio (diluidas)")
    r["acciones"] = {"concepto": cacc, "comparacion": _comparar(acc, y_acc, absoluto=True)}
    mino, cmino = _primero(facts, primero_la_norma(MINORITARIA, nor), True)
    pref, cpref = _primero(facts, primero_la_norma(PREFERIDAS, nor), True)
    um, up = (max(mino) if mino else None), (max(pref) if pref else None)
    r["minoritaria"] = {"concepto": cmino, "anio": um, "valor": mino[um][0] if um else None, "moneda": mino[um][1] if um else None,
                        "pct_cap": round(100 * mino[um][0] / mcap, 1) if um and mcap and mino[um][1] == "USD" else None,
                        "yahoo": _comparar(mino, _yahoo(reg, "balance", "Participación minoritaria"))}
    r["preferidas"] = {"concepto": cpref, "anio": up, "valor": pref[up][0] if up else None,
                       "pct_cap": round(100 * pref[up][0] / mcap, 1) if up and mcap and pref[up][1] == "USD" else None}

    # --- años completos para la mediana (últimos 10; IFRS desde 2019) ---
    op_sec = _primero(facts, primero_la_norma(OPERATIVO, nor))[0]
    arch = (reg or {}).get("anios") or {}
    # v1.5.127 (Guille 16/12, reglas 4A y 5A): los años viejos de la SEC entran solo si la fila coincide con Yahoo en TODOS los años en común
    da_ok = r["depreciacion"]["comun"] > 0 and r["depreciacion"]["coinciden"] == r["depreciacion"]["comun"]
    deuda_ok = r["deuda_anual"]["coincide_todos"]
    sin_deuda = r["deuda_anual"]["sin_deuda"]                       # sin deuda = cero (Guille 16/12)
    desde = hoy.year - ANIOS_MEDIANA
    if nor == "IFRS":
        desde = max(desde, IFRS_DESDE)
    completos, solo_yahoo, falta = [], [], {}
    for a in range(desde, hoy.year + 1):
        d = arch.get(str(a)) or {}
        res, bal, flu = d.get("resultados") or {}, d.get("balance") or {}, d.get("flujo") or {}
        de_yahoo = d.get("fuente") != "SEC"
        tiene = {
            "resultado operativo": res.get("Resultado operativo") is not None or a in op_sec,
            "depreciación": (de_yahoo and flu.get("Depreciación y amortización") is not None) or (da_ok and a in da_sec),
            "caja": (de_yahoo and bal.get("Caja e inversiones de corto plazo") is not None) or a in caja_sec,
            "deuda": (de_yahoo and bal.get("Deuda total") is not None) or (deuda_ok and a in deuda_regla_a) or sin_deuda,
            "acciones": (de_yahoo and res.get("Acciones promedio (diluidas)") is not None) or a in acc,
        }
        if not any(tiene.values()):
            continue
        if all(tiene.values()):
            completos.append(a)
            if de_yahoo and all([res.get("Resultado operativo") is not None, flu.get("Depreciación y amortización") is not None,
                                 bal.get("Caja e inversiones de corto plazo") is not None, bal.get("Deuda total") is not None]):
                solo_yahoo.append(a)
        else:
            for k, v in tiene.items():
                if not v:
                    falta[k] = falta.get(k, 0) + 1
    r["mediana"] = {"desde": desde, "completos": completos, "solo_yahoo": solo_yahoo, "faltan": falta,
                    "depreciacion_sin_comparar": not y_da, "sec_depreciacion": da_ok, "sec_deuda": deuda_ok, "sin_deuda": sin_deuda}
    return r


def texto(medidas, usan_ev=None):
    """Bloque para resultados_sec.txt. medidas = {ticker: medir(...)}; usan_ev = tickers cuyo grupo de valuación usa EV/EBITDA."""
    usan_ev = set(usan_ev or [])
    n = len(medidas)
    L = ["", "■ Prueba de la valuación EV/EBITDA propia (Guille 15/12; no cambia datos)",
         f"   Empresas con datos en la SEC: {n} ({sum(1 for m in medidas.values() if m['norma'] == 'IFRS')} IFRS, "
         f"{sum(1 for m in medidas.values() if m['norma'] != 'IFRS')} US GAAP)"]
    # depreciación
    con = [(t, m["depreciacion"]) for t, m in medidas.items() if m["depreciacion"]["comun"]]
    ok_emp = [t for t, d in con if d["coinciden"] == d["comun"]]
    parcial = [f"{t} {d['coinciden']}/{d['comun']}" for t, d in con if 0 < d["coinciden"] < d["comun"]]
    nada = [t for t, d in con if d["coinciden"] == 0]
    sin_sec = [t for t, m in medidas.items() if not m["depreciacion"]["concepto"]]
    L += ["", "   Depreciación y amortización (SEC contra Yahoo, años en común, 5 %):",
          f"      coinciden todos los años: {len(ok_emp)} de {len(con)}",
          f"      coinciden algunos: {len(parcial)}" + (f" ({', '.join(parcial)})" if parcial else ""),
          f"      no coincide ninguno: {len(nada)}" + (f" ({', '.join(nada)})" if nada else ""),
          f"      sin depreciación en la SEC: {len(sin_sec)}" + (f" ({', '.join(sin_sec)})" if sin_sec else "")]
    conceptos = {}
    for t, d in con:
        conceptos[d["concepto"]] = conceptos.get(d["concepto"], 0) + 1
    L += [f"      concepto más usado: " + ", ".join(f"{k} ({v})" for k, v in sorted(conceptos.items(), key=lambda x: -x[1])[:4])]
    # caja
    L += ["", "   Caja (SEC contra «Caja e inversiones de corto plazo» de Yahoo):"]
    for k in ("caja + inversiones de corto plazo", "solo caja"):
        c = [m["caja"].get(k, (0, 0)) for m in medidas.values()]
        L.append(f"      {k}: coinciden {sum(x[1] for x in c)} de {sum(x[0] for x in c)} años en común")
    # deuda
    L += ["", "   Qué incluye la «Deuda total» de Yahoo (último año, contra la SEC):"]
    for nor in ("US GAAP", "IFRS"):
        cuenta = {}
        for t, m in medidas.items():
            if m["norma"] == nor and m["deuda"]["yahoo_incluye"]:
                cuenta.setdefault(m["deuda"]["yahoo_incluye"], []).append(t)
        L.append(f"      {nor}: " + "; ".join(f"{k} {len(v)}" for k, v in sorted(cuenta.items(), key=lambda x: -len(x[1]))))
        nc = cuenta.get("no coincide con ninguna", [])
        if nc:
            L.append(f"         no coincide: {', '.join(sorted(nc))}")
    # v1.5.127 (16/12): deuda año por año contra la deuda financiera de Yahoo
    L += ["", "   Deuda de la SEC año por año contra la deuda financiera de Yahoo (regla 5A: entra solo si coincide en todos los años en común):"]
    for nor in ("US GAAP", "IFRS"):
        cuenta = {}
        for t, m in medidas.items():
            d = m.get("deuda_anual") or {}
            if m["norma"] != nor or not d:
                continue
            c, o = d["comparacion_financiera"]
            k = ("sin deuda" if d["sin_deuda"] else "sin años en común" if not c else "todos" if o == c else "ninguno" if not o else "algunos")
            cuenta.setdefault(k, []).append(t)
        L.append(f"      {nor}: " + "; ".join(f"{k} {len(v)}" for k, v in sorted(cuenta.items(), key=lambda x: -len(x[1]))))
        for k in ("ninguno", "algunos", "sin deuda"):
            if cuenta.get(k):
                L.append(f"         {k}: {', '.join(sorted(cuenta[k]))}")
    # acciones
    a = [m["acciones"]["comparacion"] for m in medidas.values()]
    L += ["", f"   Acciones diluidas (SEC contra Yahoo): coinciden {sum(x[1] for x in a)} de {sum(x[0] for x in a)} años en común "
          "(en los ADR la SEC da acciones y Yahoo puede dar ADR: se revisa aparte)"]
    # minoritaria
    mi = sorted(((m["minoritaria"]["pct_cap"], t) for t, m in medidas.items() if m["minoritaria"]["pct_cap"]), reverse=True)
    L += ["", f"   Participación minoritaria en la SEC: {sum(1 for m in medidas.values() if m['minoritaria']['valor'])} empresas; "
          f"las que más pesan contra su capitalización: " + ", ".join(f"{t} {p:.1f} %" for p, t in mi[:15])]
    pr = sorted(((m["preferidas"]["pct_cap"], t) for t, m in medidas.items() if m["preferidas"]["pct_cap"]), reverse=True)
    L.append(f"   Acciones preferidas en la SEC: {sum(1 for m in medidas.values() if m['preferidas']['valor'])} empresas"
             + (f"; las que más pesan: " + ", ".join(f"{t} {p:.1f} %" for p, t in pr[:10]) if pr else ""))
    # años para la mediana
    ev = {t: m for t, m in medidas.items() if not usan_ev or t in usan_ev}
    dist, dist_y = {}, {}
    for t, m in ev.items():
        k = len(m["mediana"]["completos"])
        dist[k] = dist.get(k, 0) + 1
        k2 = len(m["mediana"]["solo_yahoo"])
        dist_y[k2] = dist_y.get(k2, 0) + 1
    L += ["", f"   Años completos para la mediana (empresas que usan EV/EBITDA: {len(ev)}; últimos {ANIOS_MEDIANA} años, IFRS desde {IFRS_DESDE}):",
          "      con la SEC: " + ", ".join(f"{k} años: {v}" for k, v in sorted(dist.items())),
          "      solo con Yahoo: " + ", ".join(f"{k} años: {v}" for k, v in sorted(dist_y.items())),
          f"      llegan a 5 o más con la SEC: {sum(v for k, v in dist.items() if k >= 5)}; menos de {MIN_ANIOS} (sin EV/EBITDA): "
          + ", ".join(sorted(t for t, m in ev.items() if len(m['mediana']['completos']) < MIN_ANIOS))]
    faltas = {}
    for m in ev.values():
        for k, v in m["mediana"]["faltan"].items():
            faltas[k] = faltas.get(k, 0) + v
    if faltas:
        L.append("      años incompletos por falta de: " + ", ".join(f"{k} {v}" for k, v in sorted(faltas.items(), key=lambda x: -x[1])))
    L.append("   Detalle empresa por empresa en data/medicion_ev.json")
    return L
