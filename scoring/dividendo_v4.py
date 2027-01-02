"""
Score de Seguridad del Dividendo — Versión 4.0 (cierre metodológico 07/12/2026). v1.5.118.

Programa el «Método final» de Guille (documento «Score de Seguridad del Dividendo · Método final», secciones 1 a 6), con la autorización
de Guille del 07/12/2026 («listo, te autorizo») y sus respuestas del mismo día sobre lo que el documento no fijaba:
  - la versión 4.0 es el cálculo principal y la versión 3 queda guardada para comparar (scoring/dividendo_v1.calcular(e, version=3));
  - EBITDA = resultado operativo + amortizaciones; mientras falte la fila de amortizaciones, el EBITDA de Yahoo con alerta;
  - extraordinarios fuera del payout de flujo libre: dividendos pagados × lo pagado regular ÷ lo pagado en total por acción, del mismo período;
  - dividendo anual de los payouts = último pago regular × frecuencia en la moneda en que paga la empresa; en las que pagan 2 veces por año,
    los 2 últimos pagos regulares (anticipo + final);
  - alertas privadas en un archivo (data/alertas_dividendo.json, lo escribe calibrar_dividendo.py); el mail automático, más adelante;
  - aviso de trampa de rendimiento con la mediana de 60 fines de mes;
  - moneda de las estimaciones de analistas: se reconoce comparando con la última ganancia por acción y se guarda; sin lectura clara, alerta.
Lo que el documento deja «a definir» (tolerancia del control del flujo libre, corte de los arrendamientos) no se aplica.

Entrada: la misma de la versión 3 (scoring/dividendo_v1.calcular) más, si están: "industria" (rótulo de Damodaran de la app), "registro"
(data/registro_dividendos.json ya cargado), "usd_por" ({moneda: dólares por unidad}), "rend_mediana_5a", "estimacion" con "fecha" y "base".
Salida: {"score", "categoria", "clasificable", "motivo", "variables", "pasos", "techos", "alertas", "avisos", "notas", ...}.
"""
import datetime as _dt
import math

from data import adr as ADR
from data import aumentos as AU
from data import bolsas as _bolsas
from data import ev_ebitda as EV
from data import moneda_dividendo as _MD
from data import registro_dividendos as RD
from scoring import dividendo as V0
from scoring import dividendo_v1 as V1

VERSION = "4.0"
CATEGORIAS = V1.CATEGORIAS
TECHO, FRENO, FRENO_AISLADA, TOPE_SCORE = 79, 19, 39, 99
MIN_POSIBLES = 40
RECORTE_RECIENTE, RECORTE_MEDIO = -25, -10          # menos de 5 años / de 5 a 10 años
RACHA_CORTA_ANIOS, RACHA_CORTA = 7, -10              # Guille 07/12/2026
PREMIO_ARISTOCRATA, PREMIO_ASPIRANTE = 10, 5
CRECIMIENTO_SIMBOLICO, CRECIMIENTO_ANIOS = 1.5, 3
CICLO = -10
VENTANA = 10
SUBA, QUIETO, QUIETO_CONVERTIDO = 0.001, -0.01, -0.05
SUSPENSION_MAX = 3                                   # más años sin pagar = historia nueva
VIGENCIA_ESTIMACION = 130                            # días; sin mínimo de analistas
TRAMPA_VECES = 2.0
COLAPSO = 1.5
LECTURA_MAX = 3.0                                    # estimación a más de 3 veces de toda base posible: no se reconoce su moneda
ADR_RELACIONES = (1, 2, 3, 4, 5, 6, 8, 10, 20, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 10)   # acciones por ADR posibles (Diageo 4, Korea Electric 1/2)
SUBUNIDADES = {"GBP", "ZAR", "ILS"}                  # la bolsa de origen las informa en peniques, centavos de rand y agorot
UNIDADES = 1.5                                       # control de unidades entre el payout en su moneda y el de la versión 3 (como _k de la versión 3)

# 4.1.1 Bloque de riesgo cíclico (Guille 06/12/2026; Precious Metals 07/12/2026): rótulos de la tabla de Damodaran de la app
CICLICAS = {"Auto & Truck", "Bank (Money Center)", "Banks (Regional)", "Brokerage & Investment Banking", "Building Materials",
            "Chemical (Basic)", "Air Transport", "Hotel/Gaming", "Metals & Mining", "Oil/Gas (Integrated)", "Oilfield Svcs/Equip.",
            "Packaging & Container", "Retail (Special Lines)", "Steel", "Telecom. Equipment", "Transportation",
            "Transportation (Railroads)", "Precious Metals"}

PRINCIPALES = ("cobertura", "cet1", "solvencia", "calificacion", "fcf_payout", "affo", "eps_payout", "deuda", "ffo_deuda")
CAPITAL_Y_PAYOUT = ("cobertura", "cet1", "solvencia", "calificacion", "fcf_payout", "affo", "eps_payout")


def zona(x, segura, critica, pts, menor_es_mejor):
    """Puntos de la zona. El valor exacto de un corte va a la gris (sección 2)."""
    if x is None:
        return None
    if menor_es_mejor:
        return pts[0] if x < segura else (pts[2] if x > critica else pts[1])
    return pts[0] if x > segura else (pts[2] if x < critica else pts[1])


def categoria(p):
    return None if p is None else V1.categoria(p)


def _hoy(e):
    ref = e.get("hoy") or _dt.date.today()
    return _dt.date.fromisoformat(str(ref)[:10]) if not isinstance(ref, _dt.date) else ref


def _primero(serie):
    """(período, valor) del primer dato: últimos 12 meses o, si falta, el último año fiscal con dato."""
    if serie.get("TTM") is not None:
        return "TTM", serie["TTM"]
    fy = [k for k, v in serie.items() if isinstance(k, int) and v is not None]
    return (max(fy), serie[max(fy)]) if fy else (None, None)


def _mismo(*series):
    """Primer período (12 meses o último año fiscal) en que TODAS las series tienen dato -> (período, [valores]) o (None, None)."""
    fy = sorted({k for s in series for k, v in s.items() if isinstance(k, int) and v is not None}, reverse=True)
    for p in (["TTM"] if any(s.get("TTM") is not None for s in series) else []) + fy[:1]:
        vals = [s.get(p) for s in series]
        if all(v is not None for v in vals):
            return p, vals
    return None, [None] * len(series)


# ---------------------------------------------------------------------------------------------------------------- historial (sección 3)
def _serie_registro(e, h):
    """Serie anual del dividendo regular y moneda por año: la del registro si la hay (reemplaza la de Yahoo desde su primer año), con los
    años corregidos del registro aplicados. -> (tasa {año: valor}, monedas {año: código} o None, forzados {año: estado}, fuente)."""
    t = e.get("ticker")
    reg = e.get("registro")
    tasa = {int(k): v for k, v in ((h or {}).get("tasa") or {}).items()}
    monedas, forzados, fuente = None, {}, e.get("fuente_historial")
    s = RD.serie(t, reg) if reg is not None else RD.serie(t)
    if s:
        vals = {int(k): v for k, v in s["valores"].items()}
        tasa = dict(vals)                       # la historia de Yahoo anterior al registro no se mezcla (otra unidad o moneda)
        mon = s.get("moneda")
        monedas = {int(k): v for k, v in mon.items()} if isinstance(mon, dict) else {a: mon for a in vals}
        forzados = {int(k): v for k, v in (s.get("estados_forzados") or {}).items()}
        fuente = "registro"
    a = RD.anios(t, reg) if reg is not None else RD.anios(t)
    if a:
        for k, v in a["valores"].items():
            if v is None:
                tasa.pop(int(k), None)
            else:
                tasa[int(k)] = v
    return tasa, monedas, forzados, fuente


def historial(e):
    """Sección 3 del Método final: estado de cada año, racha de subas, recorte o suspensión más reciente en la ventana, congelamiento,
    tendencia ascendente y errático. Medido en la moneda en que la empresa fija su dividendo."""
    h = e.get("historial") or {}
    t = e.get("ticker")
    reg = e.get("registro")
    tasa, monedas, forzados, fuente = _serie_registro(e, h)
    if not tasa:
        return None
    hoy = _hoy(e)
    U = h.get("ultimo_completo") or (hoy.year - 1)
    if fuente == "registro":
        U = min(U, hoy.year - 1)
    # volvió a pagar después de más de SUSPENSION_MAX años sin pagos (Carnival 2021-2025, Coeur 1998-2025): la lectura de pagos termina en
    # el último año completo con pagos; los años sin pago hasta el año pasado se completan con 0 para que valga la regla de historia nueva
    # (más de 3 años sin pagar = historia nueva). Con huecos de 3 años o menos no se completa nada (puede ser un dato que falta).
    relleno = False
    if fuente != "registro" and (hoy.year - 1) - U > SUSPENSION_MAX and V0._n(e.get("dividendo_anual")):
        relleno = True
        tasa = dict(tasa)
        for y in range(U + 1, hoy.year):
            if not tasa.get(y):
                tasa[y] = 0.0
        U = hoy.year - 1
    conv = fuente == "convertido"
    baja = QUIETO_CONVERTIDO if conv else QUIETO
    est = {}
    solo_cal = set(int(a) for a in (h.get("solo_calendario") or []))
    # con la serie de Yahoo valen las excepciones ya aprobadas de la lectura de pagos (scoring/dividendo.analizar_dividendos): cambio de
    # frecuencia (Accenture 2019), pagos que Yahoo perdió y semestrales leídas por ejercicio. Una baja que esa lectura no marcó como recorte
    # no se cuenta como recorte.
    yahoo = fuente != "registro"
    rec_y = set(int(a) for a in (h.get("recortes") or []))
    no_rec = solo_cal | set(int(a) for a in (h.get("datos_faltantes") or []))
    for y in sorted(tasa):
        p, c = tasa.get(y - 1), tasa.get(y)
        if (y - 1) not in tasa:
            continue
        if not p and not c:
            continue
        if y in forzados:
            est[y] = forzados[y]
        elif p and not c:
            est[y] = "sin_pago"
        elif (not p) and c:
            est[y] = "reanuda"
        elif monedas and monedas.get(y) != monedas.get(y - 1):
            est[y] = "neutro"                  # cambio de moneda de fijación sin dato de la empresa: no se mide
        else:
            ch = c / p - 1
            if yahoo and y in rec_y and y <= (h.get("ultimo_completo") or 0) and ch >= baja:
                est[y] = "recorte"             # suspensión a mitad de año (pagó menos veces y cobró menos): la mediana × frecuencia no la ve
                continue
            if ch < baja and yahoo and (y in no_rec or ("recortes" in h and y not in rec_y and y <= (h.get("ultimo_completo") or 0))):
                est[y] = "neutro"
            elif ch > SUBA:
                est[y] = "suba"
            elif ch >= baja:
                est[y] = "quieto"
            else:
                est[y] = "recorte"
    # 24/12/2026 (error de lectura corregido): la mediana de los pagos no ve el aumento hecho en el último trimestre y el año salía «quieto» (Exxon 2020 y
    # 2021, JPMorgan 2021 y 2023): si los pagos regulares del año sumaron más que los del anterior, es un año de aumento
    sr = {int(k): v for k, v in (h.get("suma_regular") or {}).items()} if yahoo and not conv else {}
    for y in est:
        if est[y] in ("quieto", "neutro") and sr.get(y) and sr.get(y - 1) and sr[y] > sr[y - 1] * (1 + SUBA):
            est[y] = "suba"
    W = range(U - VENTANA + 1, U + 1)
    # suspensiones: tramos de años sin pago
    tramos = []
    yrs = sorted(tasa)
    i = 0
    while i < len(yrs):
        y = yrs[i]
        if est.get(y) == "sin_pago":
            b = y
            while (b + 1) in tasa and not tasa.get(b + 1) and (b + 1) <= U:
                b += 1
            tramos.append((y, b))
            i = yrs.index(b) + 1
        else:
            i += 1
    cortes, nueva_desde = [], None
    for a, b in tramos:
        if b - a + 1 > SUSPENSION_MAX:
            nueva_desde = b + 1                # historia nueva: no es suspensión
        elif b in W:
            cortes.append(b)                   # fechada en el último año sin pago
    cortes += [y for y in W if est.get(y) == "recorte"]
    # recorte en el año en curso: decisión del registro, el valor del año en curso del registro, o la lectura de Yahoo
    actual = hoy.year
    if fuente == "registro":
        en_curso = bool(tasa.get(actual) is not None and tasa.get(U) and tasa[actual] < tasa[U] * (1 + baja))
    else:
        # con la historia nueva del año en curso, la lectura de pagos compara contra el nivel de antes de la suspensión: no es un recorte
        en_curso = bool(h.get("recorte_en_curso")) and not relleno
    if RD.en_curso(t, reg) if reg is not None else RD.en_curso(t):
        en_curso = True
    ultimo_corte = U + 1 if en_curso else (max(cortes) if cortes else None)
    # racha de subas hasta el último año completo (toda la historia); «neutro» no la corta ni la suma
    racha, y = 0, U
    while est.get(y) in ("suba", "neutro"):
        if est.get(y) == "suba":
            racha += 1
        y -= 1
    if ultimo_corte is None:
        racha = AU.racha(t, racha)                 # Reyes y Aristócratas: los años de la lista (data/aumentos.py)
    # congelamiento: años quietos que no vienen de un recorte y cuyo tramo no termina en baja (no en series convertidas)
    cong = 0
    if not conv:
        y = U - VENTANA + 1
        while y <= U:
            if est.get(y) == "quieto":
                a = y
                while est.get(y + 1) == "quieto" and y + 1 <= U:
                    y += 1
                b = y
                if est.get(a - 1) not in ("recorte", "sin_pago") and est.get(b + 1) not in ("recorte", "sin_pago"):
                    cong += b - a + 1
            y += 1
    subas = sum(1 for y in W if est.get(y) == "suba")
    tend = subas >= 6 and (tasa.get(U) or 0) > (tasa.get(U - VENTANA + 1) or 0)
    errat = False
    if not tend:
        rec_years = [y for y in W if est.get(y) in ("recorte", "sin_pago")]
        recuperados = []
        for c in rec_years:
            P = tasa.get(c - 1) or 0
            subio = False
            for z in range(c + 1, U + 1):
                v = tasa.get(z) or 0
                if P > 0 and v >= P:
                    recuperados.append((c, z))
                    break
                if est.get(z) == "suba":
                    subio = True
                elif subio and est.get(z) in ("recorte", "sin_pago", "quieto") and z - c >= 3:
                    errat = True
                    break
            if errat:
                break
        if not errat and len(recuperados) >= 2 and recuperados[1][1] - recuperados[0][0] >= 3:
            errat = True
    a0, b0 = tasa.get(U - CRECIMIENTO_ANIOS), tasa.get(U)
    crec = ((b0 / a0) ** (1 / CRECIMIENTO_ANIOS) - 1) * 100 if (a0 and b0 and a0 > 0 and b0 > 0) else None
    pagos = [y for y in tasa if tasa[y]]
    return {"ultimo_completo": U, "ultimo_corte": ultimo_corte, "en_curso": en_curso, "racha": racha, "congelamiento": cong,
            "tendencia": tend, "erratico": errat, "crecimiento_3a": crec, "primer_pago": nueva_desde or (min(pagos) if pagos else None),
            "historia_nueva_desde": nueva_desde, "estados": {y: est[y] for y in sorted(est) if y >= U - VENTANA}, "fuente": fuente,
            "tasa": {y: tasa[y] for y in sorted(tasa) if y >= U - VENTANA}, "monedas": monedas}


# ------------------------------------------------------------------------------------------------------------- tipo de empresa (2.2)
def tipo(e):
    t, g = e.get("ticker"), e.get("grupo")
    reg = e.get("registro")
    tp = RD.tipo(t, reg) if reg is not None else RD.tipo(t)
    if tp:
        return tp
    if g in V1.REITS:
        return "reit"
    if g in V1.UTILITIES:
        return "utility"
    if g in V1.BANCOS:
        if V0._n(e.get("solvencia")) is not None:
            return "aseguradora"
        return "banco"
    return "general"


# ---------------------------------------------------------------------------------------------------------------------- el cálculo
def calcular(e):
    t = e.get("ticker")
    reg = e.get("registro")
    alertas, avisos, notas, pasos, vs = [], [], [], [], []
    ficha = {}                                # cifras que muestra la ficha y no puntúan

    def alerta(cod, detalle, grave=False):
        alertas.append({"ticker": t, "codigo": cod, "detalle": detalle, "puede_cambiar_categoria": grave})

    def fin(motivo, **extra):
        alerta("no_clasificable", motivo, True) if extra.pop("alertar", True) else None
        return dict({"score": None, "categoria": None, "clasificable": False, "motivo": motivo, "version": VERSION, "variables": vs,
                     "pasos": pasos, "techos": [], "alertas": alertas, "avisos": avisos, "notas": notas, "ficha": ficha}, **extra)

    if not V0._n(e.get("dividendo_anual")) and not (RD.serie(t, reg) if reg is not None else RD.serie(t)):
        return fin("no paga dividendo", alertar=False)
    tp = tipo(e)
    finp = e.get("financiera_propia") or {}
    est = e.get("estados") or {}
    S = lambda fila: V0.serie(est, fila)  # noqa: E731
    neto, op, inte = S("Resultado neto"), S("Resultado operativo"), S("Gasto por intereses")
    ebitda_y, da, ingresos, eps = S("EBITDA"), S("Depreciación y amortización"), S("Ingresos"), S("Ganancia por acción (diluida)")
    fcf, divp, cfo, capex = S("Flujo de efectivo libre"), S("Dividendos pagados"), S("Flujo de efectivo operativo"), S("Inversión en activos fijos (CAPEX)")
    int_pag, antes_imp = S("Intereses pagados"), S("Resultado antes de impuestos")
    deuda, caja, arrend, pasivo = S("Deuda total"), S("Caja e inversiones de corto plazo"), S("Deuda por arrendamientos"), S("Pasivo total")
    corto, largo = S("Deuda de corto plazo"), S("Deuda de largo plazo")
    rr, tes, at, recomp = S("Ganancias retenidas"), S("Acciones en tesorería"), S("Activo total"), S("Recompra de acciones")
    cont = S("Resultado de operaciones continuas")
    disc = S("Resultado de operaciones discontinuadas")
    # Guille 21/12/2026, opción 2: en los períodos con negocios vendidos o separados (más de 5 %) la ganancia por acción es la de las continuas;
    # el resultado que la acompaña en la cuenta de acciones por ADR también.
    neto_eps = {p_: (cont.get(p_) if (disc.get(p_) and cont.get(p_) is not None and abs(disc[p_]) > 0.05 * abs(cont[p_])) else v_)
                for p_, v_ in neto.items()}
    h = e.get("historial") or {}

    def var(clave, pts, mx, valor, principal, **extra):
        vs.append(dict(clave=clave, pts=pts, max=mx, valor=valor, principal=principal, **extra))

    # ---- EBITDA = resultado operativo + amortizaciones (6.3); sin amortizaciones, el de Yahoo con alerta (Guille 07/12/2026)
    # v1.5.127 (Guille 16/12/2026, opción C y «mismo EBITDA para todo»): con el resultado operativo OFICIAL si la empresa lo presenta, sin mezclar.
    # Guille 19/12/2026 (B1): la familia es la de la valuación (est["familia_ebitda"], la pone calibrar_dividendo desde el paquete); sin ella, la
    # regla de antes (oficial si Yahoo lo trae en el último año fiscal). E1: período con el oficial a más de 25 % del de Yahoo → Yahoo en ese
    # período; familia Yahoo sin dato de Yahoo en un período → el oficial. La cobertura de intereses usa este mismo resultado operativo.
    ofi = S("Resultado operativo oficial")
    anuales = [k for k in op if not isinstance(k, str)]
    fam = est.get("familia_ebitda") if isinstance(est, dict) else None
    if fam not in ("oficial", "yahoo"):
        fam = "oficial" if (ofi and anuales and ofi.get(max(anuales)) is not None) else "yahoo"
    op_e, extra_op, resp_op = EV.resultado_operativo(op, ofi, fam)
    if extra_op:
        notas.append("resultado operativo de Yahoo en " + ", ".join(str(k) for k in extra_op) + " (extraordinario en el oficial: más de 25 %)")
    if resp_op:
        notas.append("resultado operativo oficial en " + ", ".join(str(k) for k in resp_op) + " (Yahoo no trae el suyo)")
    fy_da = max((k for k, v in da.items() if isinstance(k, int) and v is not None), default=None)
    if da.get("TTM") is None and op_e.get("TTM") is not None and fy_da is not None and anuales and fy_da == max(anuales):
        da = {**da, "TTM": da[fy_da]}      # 24/12/2026 (error corregido): sin depreciación en los trimestres, la del último año fiscal, igual que la ficha y la valuación
    ebitda = {}
    for k in set(op_e) | set(ebitda_y):
        if op_e.get(k) is not None and da.get(k) is not None:
            ebitda[k] = op_e[k] + abs(da[k])
        elif ebitda_y.get(k) is not None and not (fam == "oficial" and op.get(k) is not None):   # sin el oficial de esa columna: no se mezcla
            ebitda[k] = ebitda_y[k]
    ebitda = {k: ebitda[k] for k in list(op_e) + [x for x in ebitda_y if x not in op_e] if k in ebitda}
    if not any(v is not None for v in da.values()):
        alerta("ebitda_yahoo", "sin la fila de amortizaciones: se usa el EBITDA de Yahoo (correr bajar_paquetes_yahoo.bat con la versión nueva)")
    # ---- dividendos pagados de 12 meses cargados a mano cuando Yahoo no los trae (registro; Guille 08/12/2026)
    dpm = RD.dividendos_pagados(t, reg, _hoy(e)) if reg is not None else RD.dividendos_pagados(t, hoy=_hoy(e))
    if dpm and divp.get(dpm[0].get("periodo", "TTM")) is None:
        divp = dict(divp)
        divp[dpm[0].get("periodo", "TTM")] = -abs(dpm[0]["valor"])
        notas.append(f"dividendos pagados de 12 meses del registro (a {dpm[0].get('hasta')})")
        if dpm[1]:
            alerta("dividendos_pagados_vencido", f"los dividendos pagados cargados a mano (a {dpm[0].get('hasta')}) tienen más de "
                   f"{RD.VIGENCIA_DIVIDENDOS} días: renovarlos")
    # ---- control de ingresos (6.3): 12 meses más de 20 % por debajo del último año fiscal
    fy_i = [k for k in ingresos if isinstance(k, int) and ingresos[k]]
    if ingresos.get("TTM") and fy_i and ingresos["TTM"] < 0.8 * ingresos[max(fy_i)]:
        alerta("ingresos_12m", f"los ingresos de 12 meses caen más de 20 % contra {max(fy_i)}: revisar (el dato no se reemplaza)")

    # ---- unidades y monedas (mismo esquema que la versión 3, para el control de unidades) ---------------------------------------
    mon = (e.get("moneda_estados") or "USD").upper()
    otra = mon != "USD" or bool(e.get("ajuste_adr"))
    fx_e = 1.0 if mon == "USD" else V0._n(e.get("fx"))
    pr_e, per_e, mc_e = V0._n(e.get("precio")), V0._n(e.get("per")), V0._n(e.get("market_cap"))
    ancla = pr_e / per_e if (pr_e and per_e and per_e > 0) else None

    def _k(r):
        return r if (r and r > 0 and not (1 / 1.5 <= r <= 1.5)) else 1.0

    def k_cap(per):
        n_, g_ = neto_eps.get(per), eps.get(per)
        return _k((n_ / g_) / (mc_e / pr_e)) if (n_ and g_ and mc_e and pr_e) else None

    if otra and fx_e and ancla and abs(math.log(fx_e)) > math.log(3):
        p0, g0 = _primero(eps)
        if g0 and g0 > 0:
            k0 = k_cap(p0) or 1.0
            if abs(math.log(g0 * k0 / ancla)) < math.log(1.5) and abs(math.log(g0 * fx_e * k0 / ancla)) > math.log(3):
                fx_e = 1.0
                notas.append(f"estados en dólares (Yahoo los marca en {mon})")

    # v1.5.127 (20/12/2026, error de lectura informado): la cuenta de acciones por ADR usa la capitalización de Yahoo; si esa capitalización
    # viene mal (BSBR: Yahoo multiplica las 7.490 millones de acciones por el precio del ADR, que es 1 unit = 2 acciones, y da el doble)
    # la cuenta da 1 y la ganancia por ADR queda a la mitad. Se usa la tabla fija de ADR (data/adr_relaciones.json) solo cuando con la tabla
    # la ganancia cierra con la de Yahoo por ADR (precio ÷ PER, 15 %) y con la cuenta no (más de 50 % de diferencia).
    n_tab = ADR.relacion(t) if otra else None
    usar_tabla = False

    # 21/12/2026 (error de lectura, OK de Guille): con la capitalización de Yahoo multiplicada por la relación de la tabla, cada período se lleva
    # a ADR según la unidad en que viene su ganancia: por acción común (× la tabla) o ya por ADR (× 1; BSBR: Stock Analysis da por unit).
    def k_tabla(per):
        n_, g_ = neto_eps.get(per), eps.get(per)
        if not (n_ and g_ and mc_e and pr_e) or (n_ / g_) <= 0:
            return n_tab
        r = (n_ / g_) / (mc_e / pr_e) * n_tab
        return min((1.0, n_tab), key=lambda c: abs(math.log(r / c)))

    if n_tab and ancla and fx_e:
        p0, g0 = _primero(eps)
        if g0 and g0 > 0:
            k0 = k_cap(p0)
            if k0 is None:
                k0 = _k(ancla / (g0 * fx_e))
            kt = k_tabla(p0)
            if (k0 != kt and abs(math.log(g0 * fx_e * kt / ancla)) < math.log(1.15)
                    and abs(math.log(g0 * fx_e * k0 / ancla)) > math.log(1.5)):
                usar_tabla = True
                notas.append(f"acciones por ADR de la tabla ({n_tab:g}): la capitalización de Yahoo no cierra")

    def acc_adr(per):
        if usar_tabla:
            return k_tabla(per)
        k = k_cap(per)
        if k is not None:
            return k
        g_ = eps.get(per)
        return _k(ancla / (g_ * fx_e)) if (ancla and g_ and g_ > 0 and fx_e) else 1.0

    def a_usd_adr(valor, per):
        if valor is None or not otra:
            return valor
        return None if fx_e is None else valor * fx_e * acc_adr(per)

    # ---- dividendo anual en la moneda en que paga la empresa (6.3; Guille 07/12/2026) -------------------------------------------
    usd_por = e.get("usd_por") or {}
    s_reg = RD.serie(t, reg) if reg is not None else RD.serie(t)
    div_or, mon_div, pag = None, None, 1.0
    if s_reg:
        ys = sorted(int(k) for k, v in s_reg["valores"].items() if v)
        if ys:
            y = ys[-1]
            m = s_reg["moneda"]
            m = m.get(str(y)) if isinstance(m, dict) else m
            div_or = s_reg["valores"][str(y)]
            if m in ("GBp", "USc"):
                div_or, m = div_or / 100, {"GBp": "GBP", "USc": "USD"}[m]
            mon_div = m
    elif h.get("anual_actual"):
        div_or = h["anual_actual"]
        f = e.get("fuente_historial")
        mon_div = "USD" if f in ("dolares", None) else (e.get("moneda_dividendo") or mon)
        if f == "local" and mon_div in SUBUNIDADES:
            div_or = div_or / 100
        if f == "variable":
            div_or = None
        pag = (h.get("anual_pagado") or h["anual_actual"]) / h["anual_actual"]      # lo pagado en 12 meses ÷ el dividendo anual del score (solo distinto si paga desparejo)

    # Payout «en la moneda de origen» (6.3, Guille 07/12/2026): dividendo y ganancia en la misma moneda y unidad, con el MISMO tipo de cambio.
    # Se llevan los dos a dólares por ADR con los tipos de cambio de hoy (una conversión constante y documentada: data/historico/monedas.json):
    # así el cociente es el de la moneda de origen y no mezcla el tipo de cambio de cada pago (caso Aegon). La relación entre la unidad del
    # dividendo y el ADR sale de comparar con el dividendo por ADR de Yahoo (1, o un entero: Diageo 4, Coca-Cola FEMSA 10).
    dpa_y = V0._n(e.get("dividendo_anual"))
    div_usd = None
    if div_or is not None and mon_div is not None:
        div_usd = div_or if mon_div == "USD" else (div_or * usd_por[mon_div] if usd_por.get(mon_div) else None)
        if div_usd is None:
            alerta("moneda_dividendo", f"sin tipo de cambio de {mon_div}: los payouts se leen en dólares (versión 3)")
    num_usd, n_div = None, None
    if div_usd and not s_reg and e.get("fuente_historial") in ("dolares", None):
        num_usd, n_div = div_usd, 1             # pagos del mismo ADR en dólares: la unidad es la del ADR
    elif div_usd and _bolsas.relacion_conocida(t):     # 25/12/2026: solo cotiza en la bolsa de su país (Samsung: 1 unidad = 25 acciones): no hace falta deducirla
        n_div = _bolsas.relacion_conocida(t)
        num_usd = div_usd * n_div
    elif div_usd and _MD.titulos_por_adr(t, e.get("fuente_historial"), bool(s_reg)):     # 29/12/2026: por documento (tabla de ADR), no por aproximación
        n_div = _MD.titulos_por_adr(t, e.get("fuente_historial"), bool(s_reg))
        num_usd = div_usd * n_div
    elif div_usd and dpa_y:
        r = (V0._n(e.get("dividendo_anual_app")) or dpa_y) / div_usd      # 24/12/2026: el de la app (HSBC: Yahoo da 2,00 dólares y paga 3,75)
        n_div = min(ADR_RELACIONES, key=lambda n: abs(math.log(r / n)))
        if abs(math.log(r / n_div)) > math.log(1.25):
            n_div = None
        if n_div is None:
            alerta("unidades_dividendo", f"el dividendo en {mon_div} ({div_or:g}) no cierra con el de Yahoo por ADR ({dpa_y:g} dólares): los payouts se leen en dólares")
        if n_div:
            num_usd = div_usd * n_div

    def payout_origen(p_usd, den_usd, nombre, cortes):
        if num_usd is None or den_usd is None:
            return p_usd, "dolares"
        p = num_usd / den_usd * 100 if den_usd > 0 else 999.0
        if p_usd is not None and p_usd < 999 and zona(p, *cortes) != zona(p_usd, *cortes):
            alerta("dos_lecturas_" + nombre, f"{nombre}: en su moneda {p:.1f} % y con el dividendo de Yahoo en dólares {p_usd:.1f} % caen en zonas distintas: revisar", True)
        return p, "moneda de origen" + (f" (ADR = {n_div:g} acciones)" if n_div and n_div != 1 else "")

    # 24/12/2026 (error corregido): payout de ganancias que muestra la ficha, NO puntúa. Es el dividendo anual del score sobre la ganancia por acción
    # informada; el que daba Yahoo tomaba un solo pago en las semestrales (Toyota 14 % en lugar de 29 %) y sumaba los extraordinarios.
    per_g, g_inf = _primero(eps)
    g_usd_f = a_usd_adr(g_inf, per_g) if g_inf is not None else None
    div_f = num_usd if num_usd is not None else (V0._n(e.get("dividendo_anual_app")) or dpa_y)
    if div_usd and abs(pag - 1) > 1e-9:                  # paga desparejo: lo pagado en 12 meses, como el dividendo anual que está en la pantalla
        q = (V0._n(e.get("dividendo_anual_app")) or dpa_y or 0) / (div_usd * pag)
        nf = 1 if e.get("fuente_historial") in ("dolares", None) else _bolsas.relacion_conocida(t) or _MD.titulos_por_adr(t, e.get("fuente_historial"), bool(s_reg)) or (
            min(ADR_RELACIONES, key=lambda x: abs(math.log(q / x))) if q > 0 else None)
        div_f = div_usd * pag * nf if nf else div_f
    if div_f and g_usd_f and g_usd_f > 0:
        ficha["eps"] = round(div_f / g_usd_f * 100, 1)


    # ====================================================================== variables (sección 2)
    # ---- cobertura de intereses / CET1 / solvencia / calificación (25, principal)
    cob = None
    if tp in ("general", "reit", "utility", "administradora"):
        # Guille 19/12/2026: el mismo resultado operativo que el EBITDA (oficial con E1); período sin él, el de Yahoo (como antes)
        base_s = ebitda if tp == "reit" else {k: (op_e.get(k) if op_e.get(k) is not None else op.get(k)) for k in set(op) | set(op_e)}
        if finp:
            trim = bool(finp.get("hasta"))
            try:
                if trim and (_hoy(e) - _dt.date.fromisoformat(str(finp["hasta"])[:10])).days > V1.VIGENCIA_FINANCIERA:
                    alerta("financiera_vencida", f"cifras del negocio industrial al {finp['hasta']}: renovar")
            except ValueError:
                pass
            i_f, b_f = V0._n(finp.get("intereses")), V0._n(finp.get("ebit"))
            if b_f is not None and b_f <= 0:
                cob = b_f / abs(i_f) if i_f else -1.0
                notas.append(f"negocio industrial con resultado negativo ({finp.get('hasta') or finp.get('anio')}), con cargos especiales")
            elif i_f is not None:
                b = b_f if b_f is not None else base_s.get("TTM" if trim else int(finp.get("anio") or 0))
                if b is not None:
                    cob = 99.0 if i_f == 0 else b / abs(i_f)
                    notas.append(f"cobertura del negocio sin su financiera ({finp.get('hasta') or finp.get('anio')})")
            if cob is None:
                alerta("financiera_sin_dato", "financiera propia sin intereses o resultado industrial: se usa el consolidado (alerta visible, 6.6)", True)
        man = e.get("intereses_manual")
        if cob is None:
            ints = {} if (man and man.get("solo_pagados")) else inte
            fy_b = ([a for a, v in base_s.items() if isinstance(a, int) and v is not None]
                    or [a for a, v in antes_imp.items() if isinstance(a, int) and v is not None])
            pers = (["TTM"] if (base_s.get("TTM") is not None or antes_imp.get("TTM") is not None) else []) + ([max(fy_b)] if fy_b else [])
            for p in pers:
                i, de = ints.get(p), "gasto"
                if i is None and int_pag.get(p) is not None:
                    i, de = int_pag[p], "pagados"
                if i is None:
                    continue
                b = base_s.get(p)
                if b is None and tp != "reit" and antes_imp.get(p) is not None:
                    b = antes_imp[p] + abs(i)
                if b is None:
                    continue
                cob = 99.0 if abs(i) == 0 else b / abs(i)
                if de == "pagados":
                    notas.append(f"intereses: los pagados ({p})")
                break
            if cob is None and man and V0._n(man.get("monto")) is not None:
                p = int(man.get("anio") or 0)
                b = base_s.get(p) if base_s.get(p) is not None else (antes_imp.get(p) + abs(V0._n(man["monto"])) if antes_imp.get(p) is not None else None)
                if b is not None:
                    cob = 99.0 if V0._n(man["monto"]) == 0 else b / abs(V0._n(man["monto"]))
                    notas.append(f"intereses cargados a mano ({p})")
            _, d = _primero(deuda)
            _, a = _primero(arrend)
            if cob is None and d is not None and (d <= 0 or (a is not None and d - abs(a) <= 0.01 * d)):
                cob = 99.0
                notas.append("sin deuda financiera ni intereses: cobertura máxima")
        if tp == "reit":
            var("cobertura", zona(cob, 3.0, 2.0, (25, 10, 0), False), 25, cob, True, nombre="EBITDA ÷ intereses")
        else:
            var("cobertura", zona(cob, 5.0, 2.0, (25, 10, 0), False), 25, cob, True)
    elif tp == "banco":
        c1, req = V0._n(e.get("cet1")), V0._n(e.get("cet1_requisito"))
        pts = None if (c1 is None or req is None) else (25 if c1 > req + 1.5 else (0 if c1 < req else 10))
        if c1 is not None and req is None:
            alerta("cet1_sin_requisito", "CET1 cargado sin el requisito regulatorio del banco: no se puede medir", True)
        var("cet1", pts, 25, c1, True, requisito=req)
    elif tp == "aseguradora":
        sv = V0._n(e.get("solvencia"))
        if sv is not None:
            var("solvencia", zona(sv, 150.0, 100.0, (25, 10, 0), False), 25, sv, True)
        else:
            c = RD.calificacion(t, reg, _hoy(e)) if reg is not None else RD.calificacion(t, hoy=_hoy(e))
            if c and c[2]:
                alerta("calificacion_vencida", "calificación con más de 200 días: verificarla (no cambia sola)")
            var("calificacion", c[0] if c else None, 25, c[1]["calificacion"] if c else None, True, agencia=c[1]["agencia"] if c else None)
    elif tp == "broker":
        c = RD.calificacion(t, reg, _hoy(e)) if reg is not None else RD.calificacion(t, hoy=_hoy(e))
        if c and c[2]:
            alerta("calificacion_vencida", "calificación con más de 200 días: verificarla (no cambia sola)")
        var("calificacion", c[0] if c else None, 25, c[1]["calificacion"] if c else None, True, agencia=c[1]["agencia"] if c else None)

    # ---- payout principal (20, principal)
    fcf_pay = None
    if tp == "reit":
        affo, pay = V0._n(e.get("affo")), V0._n(e.get("affo_payout"))
        if pay is None:
            pay = (dpa_y / affo * 100 if affo and affo > 0 else 999.0) if (dpa_y and affo is not None) else None
        var("affo", zona(pay, 80, 90, (20, 10, 0), True), 20, pay, True, nombre=e.get("affo_nombre") or "AFFO")
    elif tp in ("utility", "banco", "aseguradora", "broker", "administradora"):
        per, g = _primero(eps)
        p_usd = None
        if g is not None:
            g_usd = a_usd_adr(g, per)
            p_usd = (dpa_y / g_usd * 100 if g_usd and g_usd > 0 else 999.0) if (dpa_y and g_usd is not None) else None
        cortes = (70, 80, (20, 10, 0), True) if tp == "utility" else (50, 70, (20, 10, 0), True)
        pay, como = payout_origen(p_usd, a_usd_adr(g, per) if g is not None else None, "payout de ganancias", cortes)
        var("eps_payout", zona(pay, *cortes), 20, pay, True, lectura=como)
    else:
        p, (d12, f12) = _mismo(divp, fcf)
        if p is not None:
            # solo los dividendos regulares (6.3): proporción por acción del mismo período (Guille 07/12/2026)
            if p == "TTM":
                tot, ext = V0._n(h.get("pagado_12m")), V0._n(h.get("extra_12m"))
            else:
                tot, ext = V0._n((h.get("pagado") or {}).get(p)), V0._n((h.get("extra") or {}).get(p))
                if tot is None:
                    tot, ext = V0._n((h.get("pagado") or {}).get(str(p))), V0._n((h.get("extra") or {}).get(str(p)))
            prop = (1 - ext / tot) if (tot and ext is not None and tot > 0) else 1.0
            if s_reg and s_reg.get("solo_ordinario") and tot:      # 29/12/2026 (error corregido): la serie a mano es solo el ordinario y el extraordinario se paga junto (Femsa)
                ord_ = s_reg["valores"].get(str(p)) if p != "TTM" else s_reg["valores"][max(s_reg["valores"])]
                prop = min(1.0, ord_ / tot) if ord_ else prop
            if prop < 1:
                notas.append(f"sin extraordinarios: {prop * 100:.0f} % de los dividendos pagados ({p})")
            d_reg = abs(d12) * prop
            fcf_pay = d_reg / f12 * 100 if f12 > 0 else 999.0
            # control: flujo libre de Yahoo contra flujo operativo − inversiones (la tolerancia está «a fijar»: solo se informa)
        fl, dv = V0._n(finp.get("flujo_libre")), V0._n(finp.get("dividendos"))
        if fl is not None and dv is not None:
            # 25/12/2026 (Guille, punto 5): el flujo del negocio sin su financiera, como ya van la cobertura y la deuda. El consolidado resta los préstamos
            # que la financiera da a los clientes y los autos que alquila: Toyota parecía no generar caja (−1.181 mil millones de yenes; son 3.360)
            fcf_pay = abs(dv) / fl * 100 if fl > 0 else 999.0
            notas.append(f"flujo libre del negocio sin su financiera ({finp.get('flujo_periodo') or ''})")
        elif finp:
            alerta("perimetro_flujo", "financiera propia: el flujo libre es el consolidado (incluye la financiera)")
        var("fcf_payout", zona(fcf_pay, 60, 85, (20, 10, 0), True), 20, fcf_pay, True)

    # ---- payout futuro (15, secundaria; no en REITs)
    if tp != "reit":
        est_a = e.get("estimacion") or {}
        vig = True
        if est_a.get("fecha"):
            try:
                vig = (_hoy(e) - _dt.date.fromisoformat(str(est_a["fecha"])[:10])).days <= VIGENCIA_ESTIMACION
            except ValueError:
                vig = False
        g = V1.ntm(est_a, e.get("mes_cierre"), e.get("hoy")) if (est_a and vig) else None
        if est_a and not vig:
            alerta("estimacion_vencida", "estimación de analistas con más de 130 días: falta (techo 79)")
        fp, como, base = None, None, None
        if g is not None:
            # moneda y unidad de la estimación: la guardada al bajarla o, si no, la que cierra con la última ganancia por acción
            g_est, base = reconocer_estimacion(g, eps, fx_e, a_usd_adr, V0._n(e.get("n_inv")), est_a.get("base"), otra)
            if base == "sin_lectura":
                alerta("estimacion_moneda", "no se pudo reconocer la moneda de la estimación de analistas: falta (techo 79)", True)
            elif g_est is not None:
                g_usd = a_usd_adr(g_est, _primero(eps)[0]) if g_est > 0 else g_est
                p_usd = (dpa_y / g_usd * 100 if g_usd and g_usd > 0 else 999.0) if (dpa_y and g_usd is not None) else None
                if g_est <= 0:
                    fp, como = 999.0, "ganancia estimada negativa"
                    alerta("estimacion_negativa", "ganancia estimada cero o negativa: payout futuro en zona crítica", True)
                else:
                    cortes = (70, 80, (15, 7, 0), True) if tp == "utility" else ((50, 70, (15, 7, 0), True) if tp in ("banco", "aseguradora", "broker", "administradora") else (55, 75, (15, 7, 0), True))
                    fp, como = payout_origen(p_usd, g_usd, "payout futuro", cortes)
        elif not est_a:
            alerta("sin_estimacion", "sin estimación de analistas: el payout futuro falta (techo 79)")
        cortes = (70, 80, (15, 7, 0), True) if tp == "utility" else ((50, 70, (15, 7, 0), True) if tp in ("banco", "aseguradora", "broker", "administradora") else (55, 75, (15, 7, 0), True))
        var("payout_futuro", zona(fp, *cortes), 15, fp, False, analistas=est_a.get("analistas"), lectura=como,
            base_estimacion=None if base == "sin_lectura" else base)

    # ---- crecimiento de ventas (10, secundaria, todos los grupos)
    an = {k: v for k, v in ingresos.items() if isinstance(k, int) and v is not None}
    sgr = None
    if an:
        u = max(an)
        desde = V0._n((e.get("ventas_comparables") or {}).get("desde"))
        b = max(u - 3, int(desde)) if desde else u - 3
        if u - b >= 2 and b in an and an[b] > 0 and an[u] > 0:
            sgr = ((an[u] / an[b]) ** (1 / (u - b)) - 1) * 100
    var("ventas", zona(sgr, 3, 0, (10, 5, 0), False), 10, sgr, False)

    # ---- deuda neta ÷ EBITDA (15; 7,5 en utilities; principal; no en financieras)
    if tp in ("general", "reit", "utility"):
        nd, dn = None, None
        if finp and (V0._n(finp.get("deuda_neta")) is not None or (V0._n(finp.get("deuda")) is not None and V0._n(finp.get("caja")) is not None)):
            dn = V0._n(finp.get("deuda_neta"))
            if dn is None:
                dn = V0._n(finp["deuda"]) - V0._n(finp["caja"])
            eb = V0._n(finp.get("ebitda"))
            if eb is None:
                eb = ebitda.get("TTM") if finp.get("hasta") else ebitda.get(int(finp.get("anio") or 0))
                if dn > 0:
                    alerta("financiera_ebitda", "EBITDA del negocio industrial sin cargar: se usa el consolidado")
            notas.append(f"deuda del negocio sin su financiera ({finp.get('hasta') or finp.get('anio')})")
        else:
            # fórmula única (6.3): deuda total − arrendamientos incluidos − efectivo e inversiones de corto plazo, del mismo balance
            dd = dict(deuda)
            fy_d = [a for a in dd if isinstance(a, int) and dd[a]]
            if dd.get("TTM") is not None and fy_d:          # deuda del trimestre que no cierra con el pasivo (versión 3, v1.5.79)
                u_d = max(fy_d)
                caida = dd[u_d] - dd["TTM"]
                if (dd["TTM"] < 0.5 * dd[u_d] and pasivo.get(u_d) and pasivo.get("TTM") and caida > 0.1 * pasivo[u_d]
                        and pasivo[u_d] - pasivo["TTM"] < 0.25 * caida):
                    dd.pop("TTM")
                    alerta("deuda_trimestre", f"deuda del último trimestre descartada (no cierra con el pasivo): se usa la de {u_d}")
            p, (dt_, cj, eb) = _mismo(dd, caja, ebitda)       # deuda y caja del balance de cierre del mismo período que el EBITDA
            if p is not None:
                ar = arrend.get(p) or 0                 # el del último trimestre lo completa yahoo_extra.alquileres_del_trimestre en la bajada (25/12/2026)
                dn = dt_ - abs(ar) - cj
                c_, l_ = corto.get(p), largo.get(p)
                if c_ is not None and l_ is not None and dt_ and abs((c_ + l_) - dt_) > 0.01 * abs(dt_):
                    alerta("deuda_no_cierra", f"la deuda total ({p}) no cierra con corto + largo plazo")
        if dn is not None:
            if dn <= 0:
                nd = -1.0                       # caja neta: segura aunque el EBITDA sea negativo
            elif eb is not None:
                nd = dn / eb if eb > 0 else 99.0
        if tp == "reit":
            var("deuda", zona(nd, 5.5, 6.5, (15, 7, 0), True), 15, nd, True)
        elif tp == "utility":
            var("deuda", zona(nd, 5.0, 6.0, (7.5, 3.5, 0), True), 7.5, nd, True)
        else:
            var("deuda", zona(nd, 2.5, 4.5, (15, 7, 0), True), 15, nd, True)
    # ---- FFO ÷ Deuda publicado por la utility (7,5, principal)
    if tp == "utility":
        fd = V0._n((e.get("ffo_deuda_sp") or {}).get("ffo_deuda"))
        fuente_fd = "empresa"
        if fd is None:
            # sin el publicado por la empresa: la cuenta de la app, como en la versión 3 (flujo operativo ÷ deuda total del mismo
            # período) (Guille 08/12/2026: «calcularlo en la app»)
            _p, (o, d) = _mismo(cfo, deuda)
            fd = o / d * 100 if (o is not None and d) else None
            fuente_fd = "app"
            if fd is not None:
                notas.append(f"FFO ÷ Deuda calculado por la app: flujo operativo ÷ deuda total ({_p})")
        var("ffo_deuda", zona(fd, 15, 10, (7.5, 3.5, 0), False), 7.5, fd, True, fuente=fuente_fd)
    # ---- ganancias retenidas ajustadas ÷ activos (10, secundaria; generales, utilities y financiera propia)
    if tp in ("general", "utility"):
        man_r = RD.ganancias_retenidas(t, reg) if reg is not None else RD.ganancias_retenidas(t)
        an_r = {k: v for k, v in recomp.items() if isinstance(k, int) and v is not None}
        rec10 = sum(abs(v) for k, v in an_r.items() if k > max(an_r) - V1.RECOMPRAS_ANIOS) if an_r else 0.0
        if man_r:
            r_, t_, a_ = man_r["ganancias_retenidas"], man_r.get("tesoreria"), man_r["activo_total"]
            notas.append(f"ganancias retenidas: {man_r.get('renglon')} ({man_r.get('fecha')})")
        else:
            p, (r_, a_) = _mismo(rr, at)
            t_ = tes.get(p) if p is not None else None
        re_ta = (r_ + max(abs(t_ or 0), rec10)) / a_ * 100 if (r_ is not None and a_) else None
        var("re_ta", zona(re_ta, 35, 15, (10, 5, 0), False), 10, re_ta, False)

    # ====================================================================== base (sección 2)
    falt_p = [v["clave"] for v in vs if v["principal"] and v["pts"] is None]
    if falt_p:
        return fin("falta variable principal: " + ", ".join(falt_p))
    con = [v for v in vs if v["pts"] is not None]
    mx = sum(v["max"] for v in con)
    if mx < MIN_POSIBLES:
        return fin(f"menos de {MIN_POSIBLES} puntos posibles")
    base = sum(v["pts"] for v in con) / mx * 100
    falt_s = [v["clave"] for v in vs if not v["principal"] and v["pts"] is None]
    for k in falt_s:
        if k != "payout_futuro":
            alerta("falta_" + k, f"falta {k}: techo 79 hasta conseguir el dato")
    pasos.append(("base", round(base, 2), f"{sum(v['pts'] for v in con):g} de {mx:g} puntos"))
    sc = base

    # ====================================================================== historial, ajustes, frenos y techos (secciones 3 a 5)
    hv = historial(e)
    if hv is None:
        return fin("sin historial de dividendos")
    var_decl = (RD.variable_declarada(t, reg) if reg is not None else RD.variable_declarada(t)) or t in V1.VARIABLE_DECLARADA
    U = hv["ultimo_completo"]
    d_rec = 0
    if hv["ultimo_corte"] is not None and not var_decl:
        ant = U - hv["ultimo_corte"]
        d_rec = RECORTE_RECIENTE if ant < 5 else (RECORTE_MEDIO if ant <= 10 else 0)
    d_racha = RACHA_CORTA if hv["racha"] < RACHA_CORTA_ANIOS else 0
    if d_rec or d_racha:
        mayor, menor = min(d_rec, d_racha), max(d_rec, d_racha)
        sc += mayor + 0.5 * menor
        if d_rec and d_racha:
            pasos.append(("recorte y racha corta", mayor + 0.5 * menor, f"la mayor completa ({mayor:g}) más la mitad de la menor ({menor:g})"))
        elif d_rec:
            pasos.append(("recorte", d_rec, "en curso" if hv["en_curso"] else f"en {hv['ultimo_corte']}"))
        else:
            pasos.append(("racha corta", d_racha, f"{hv['racha']} años de subas"))
    cong = hv["congelamiento"] >= 3
    crit_cp = [v["clave"] for v in vs if v["clave"] in CAPITAL_Y_PAYOUT and v["pts"] == 0]
    if hv["racha"] >= 10 and not (hv["erratico"] or var_decl or cong or crit_cp):
        pr = PREMIO_ARISTOCRATA if hv["racha"] >= 25 else PREMIO_ASPIRANTE
        if hv["crecimiento_3a"] is not None and hv["crecimiento_3a"] < CRECIMIENTO_SIMBOLICO:
            pr /= 2
            notas.append(f"aumentos simbólicos ({hv['crecimiento_3a']:.1f} % por año en 3 años): medio premio")
        sc += pr
        pasos.append(("premio por racha", pr, f"{hv['racha']} años de subas"))
    ind = e.get("industria")
    if ind is None:
        alerta("industria", "sin industria verificable: no se aplica el bloque de ciclo")
    elif ind in CICLICAS:
        sc += CICLO
        pasos.append(("bloque de ciclo", CICLO, ind))
    # frenos (4.3)
    freno, motivo = frenos(e, tp, neto, cont, fcf, divp, h)
    if cob is not None and "cobertura" in [v["clave"] for v in vs] and cob < COLAPSO:
        freno, motivo = (FRENO, "colapso de solvencia (cobertura menor a 1,5)") if (freno is None or FRENO <= freno) else (freno, motivo)
    if freno is not None and sc > freno:
        sc = freno
        pasos.append(("freno", freno, motivo))
    elif freno is not None:
        notas.append(f"freno de {freno} ({motivo}) sin efecto: el puntaje ya está debajo")
    # techos (4.4)
    techos = []
    if hv["erratico"]:
        techos.append("dividendo errático")
    if var_decl:
        techos.append("dividendo variable declarado")
    if cong:
        techos.append(f"{hv['congelamiento']} años de congelamiento")
    crit_p = [v["clave"] for v in vs if v["principal"] and v["pts"] == 0]
    if crit_p:
        techos.append("variable principal en zona crítica: " + ", ".join(crit_p))
    if falt_s:
        techos.append("falta: " + ", ".join(falt_s))
    no_seg = [v["clave"] for v in vs if v["pts"] is not None and v["pts"] < v["max"]]
    if no_seg:
        techos.append("no todas las variables en zona segura: " + ", ".join(no_seg))
    if techos and sc > TECHO:
        sc = TECHO
        pasos.append(("techo", TECHO, "; ".join(techos)))
    score = max(0, min(TOPE_SCORE, math.floor(sc + 0.5)))
    # aviso de trampa de rendimiento (4.5, sin puntos)
    rend, med = V0._n(e.get("rend")), V0._n(e.get("rend_mediana_5a"))
    princ_pay = next((v for v in vs if v["clave"] in ("fcf_payout", "affo", "eps_payout")), None)
    if rend and med and rend >= TRAMPA_VECES * med and princ_pay and princ_pay["pts"] == 0:
        avisos.append(f"posible trampa de rendimiento: rinde {rend * 100:.1f} %, {rend / med:.1f} veces su mediana de 5 años, con el payout principal en zona crítica")
    return {"score": score, "categoria": categoria(score), "clasificable": True, "motivo": None, "version": VERSION, "tipo": tp,
            "base": round(base, 1), "variables": vs, "pasos": pasos, "techos": techos, "alertas": alertas, "avisos": avisos, "notas": notas,
            "historial": hv, "variable_declarada": var_decl, "ficha": ficha}


def frenos(e, tp, neto, cont, fcf, divp, h):
    """4.3: pérdida repetida o sin cobertura → 19; pérdida aislada y cubierta → 39. Excepción: pérdida de operaciones discontinuadas con las
    que siguen ganando lo suficiente para cubrir los dividendos pagados (caso Sony)."""
    an = sorted(((k, v) for k, v in neto.items() if isinstance(k, int) and v is not None), reverse=True)[:3]
    if not an or an[0][1] >= 0:
        return None, None
    y0 = an[0][0]
    dv = abs(divp.get(y0) or 0)
    c0 = cont.get(y0)
    if c0 is not None and c0 > 0 and c0 >= dv:
        return None, None
    previa = any(v < 0 for _, v in an[1:3])
    if tp in ("utility", "banco", "aseguradora", "broker", "administradora"):
        return (FRENO, "pérdida en 2 de los últimos 3 ejercicios") if previa else (FRENO_AISLADA, "pérdida aislada")
    if tp == "reit":
        pay = V0._n(e.get("affo_payout"))
        cubierto = pay is None or pay <= 100
    else:
        f0 = fcf.get(y0)
        prop = 1.0
        tot, ext = V0._n((h.get("pagado") or {}).get(y0)), V0._n((h.get("extra") or {}).get(y0))
        if tot and ext is not None and tot > 0:
            prop = 1 - ext / tot
        cubierto = f0 is not None and f0 >= dv * prop
    if previa or not cubierto:
        return FRENO, ("pérdida repetida" if previa else "pérdida sin cobertura del dividendo")
    return FRENO_AISLADA, "pérdida aislada y cubierta"


def reconocer_estimacion(g, eps, fx_e, a_usd_adr, n_inv=None, base_guardada=None, otra_moneda=True):
    """Moneda y unidad de la estimación de analistas (Guille 07/12/2026: se reconoce y se guarda). Se compara con la última ganancia por
    acción positiva en cada base posible: moneda de los estados por acción, dólares por acción, dólares por ADR y moneda de los estados por
    ADR (y por n acciones si la nota del cache lo dice). -> (estimación en la moneda de los estados y por la acción de la ganancia contable, base)
    o (None, "sin_lectura") si ninguna base queda a menos de 2 veces o si dos bases distintas quedan igual de cerca."""
    if g is None:
        return None, "sin_lectura"
    pos = [(p, eps[p]) for p in list(eps)[:4] if eps.get(p) is not None and eps[p] > 0]
    if not otra_moneda:
        return g, "moneda de los estados por acción"
    if not pos:
        return (g, "moneda de los estados") if g <= 0 else (None, "sin_lectura")
    per_c, c = pos[0]
    c_usd = a_usd_adr(c, per_c)
    bases = {"moneda de los estados por acción": c}
    if fx_e and c_usd:
        bases.update({"dólares por acción": c * fx_e, "dólares por ADR": c_usd, "moneda de los estados por ADR": c_usd / fx_e})
    if n_inv and n_inv > 0:
        bases.update({k + f" ÷ {n_inv:g}": v / n_inv for k, v in list(bases.items())})
    if base_guardada and base_guardada in bases:
        return g * c / bases[base_guardada], base_guardada
    if g <= 0:
        return g * c / bases["moneda de los estados por acción"], "moneda de los estados por acción"
    vals = list(bases.values())
    if max(vals) / min(vals) < 1.2:
        return g, "moneda de los estados por acción"
    orden = sorted(bases.items(), key=lambda kv: abs(math.log(g / kv[1])))
    mejor = orden[0]
    d1 = abs(math.log(g / mejor[1]))
    if d1 > math.log(LECTURA_MAX):
        return None, "sin_lectura"                    # ninguna base cierra
    seg = next((kv for kv in orden[1:] if abs(math.log(kv[1] / mejor[1])) > math.log(1.2)), None)
    if d1 > math.log(1.25) and seg is not None and abs(math.log(g / seg[1])) - d1 < math.log(1.2):
        return None, "sin_lectura"                    # dos bases distintas cierran parecido
    return g * c / mejor[1], mejor[0]
