"""
Control obligatorio antes de publicar (Guille, 23/12/2026: «dejo estos controles como paso obligatorio antes de cada publicación. Esto sí»).

Compara la valoración con fuentes independientes y escribe `resultados_control.txt`. No cambia ningún dato. Uso:
    python control_antes_de_publicar.py            baja de nuevo Stock Analysis y la SEC (unos 20 minutos)
    python control_antes_de_publicar.py --guardado usa lo bajado (carpeta control_publicacion/, no se sube a GitHub)

1) Identidad: el P/E de Stock Analysis contra su propia capitalización ÷ ganancia, en las 322 y en todos los años (encontró a Embraer).
2) SEC: P/E, P/FCF y mediana del P/E recalculados con los balances oficiales (empresas de estados en dólares).
3) Puntaje rehecho con Stock Analysis en crudo: dónde cambia dos o más categorías.
4) Datos viejos: empresas que ya presentaron un balance más nuevo que el de la app.
5) Score de dividendos rehecho con los datos de hoy (tiene que dar igual al archivo). 6) Años fiscales que la SEC ya tiene y la app no.
7) Recortes del dividendo contra Stock Analysis (24/12/2026: encontró 9 falsos; HSBC, SAP, Infosys, Alibaba…).
8) Fechas: qué archivo de datos quedó viejo, hasta cuándo hay eventos en el calendario y qué decisiones con fecha vencen (informa, no frena).
9) Nivel de cada múltiplo contra Stock Analysis, hoy y mediana (24/12/2026: encontró a Petrobras y a Netflix; los pasos 1 a 3 no los veían).
10) Acciones en circulación contra la portada del último informe a la SEC (24/12/2026: encontró a Sysco y NovaGold).
11) Ventas, resultado, flujo, dividendos y activo de la ficha contra la SEC, 12 meses y cada año. 12) Valor de la empresa (bolsa + deuda − caja) contra Stock
    Analysis, hoy y cada año (24/12/2026: encontró a Honda sin su deuda de largo plazo y a Nebius con rublos sumados como dólares).
13) Las cuentas de cada columna de la ficha cierran entre sí y cada fila tiene la misma definición en todos sus años (24/12/2026: encontró a Nu, XP e ICICI).
14) El P/E de la app contra el precio ÷ la ganancia que esperan los analistas para este año y el próximo (25/12/2026: la ganancia «sin extraordinarios» sale solo de
    Stock Analysis y no tenía segunda fuente; encontró a E.ON y a Equatorial, que figuraban a la mitad de lo que valen).
15) El P/E de hoy contra su historia, y el P/E adelantado (el de la ganancia que esperaban los analistas en cada cierre) contra la suya: los dos sin
    extraordinarios, por caminos distintos. Informa, no frena (25/12/2026: encontró a BASF, barata en la app y cara con el otro).
Todo lo que aparece en la lista necesita una explicación escrita antes de publicar. FRENA si hay errores de identidad sin explicar.
"""
import copy
import datetime as dt
import json
import os
import re
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
CARPETA = os.path.join(AQUI, "control_publicacion")
CATS = ["PODRÍA ESTAR INFRAVALORADA", "TENDENCIA A INFRAVALORADA", "PARECE BIEN VALUADA", "TENDENCIA A SOBREVALORADA", "PODRÍA ESTAR SOBREVALORADA"]
RAT = {"per": "PE Ratio", "p_fcf": "P/FCF Ratio", "p_b": "PB Ratio", "ev_ebitda": "EV/EBITDA Ratio"}
SEC = {"ni": ["NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLoss", "ProfitLoss"],
       "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
       "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsToAcquireOtherPropertyPlantAndEquipment"],
       "ventas": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax", "RevenuesNetOfInterestExpense",
                  "RevenuesExcludingInterestAndDividends", "SalesRevenueNet"],
       "op": ["OperatingIncomeLoss"],
       "divid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends", "PaymentsOfOrdinaryDividends", "PaymentsOfDividendsCommonStockAndPreferredStock"]}
AFUERA = {"Ingresos": ["Revenue", "RevenueFromContractsWithCustomers", "RevenueAndOperatingIncome", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"],
          "Resultado neto": ["ProfitLossAttributableToOwnersOfParent", "ProfitLoss", "NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
          "Flujo de efectivo operativo": ["CashFlowsFromUsedInOperatingActivities", "CashFlowsFromUsedInOperatingActivitiesContinuingOperations",
                                          "NetCashProvidedByUsedInOperatingActivities"],
          "Dividendos pagados": ["DividendsPaidClassifiedAsFinancingActivities", "DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities",
                                 "PaymentsOfDividends", "PaymentsOfDividendsCommonStock"],
          "Activo total": ["Assets"]}
# Diferencias de identidad ya estudiadas, cada una con su porqué y hasta cuándo vale. Tener «algún ajuste» no alcanza como explicación.
EXPLICADAS = {
    ("CDE", "Current"): ("emitió acciones para comprar New Gold en marzo de 2026 (642 → 1.023 millones): el P/E por acción usa el promedio del año y la capitalización, las de hoy", "2027-06-30"),
    ("LAR", "Current"): ("causa sin averiguar; no afecta: la app no usa su P/E (el negocio opera a pérdida, va con valor estimado)", "2027-06-30"),
    ("BX", "Current"): ("varias clases: la ganancia es de la clase que cotiza y la capitalización suma todas", "2099-12-31"),
    ("SYY", "Current"): ("compró Jetro Restaurant Depot con acciones el 16/12/2026 (data/fusiones.json)", "2027-12-31"),
    ("SKHY", "Current"): ("su certificado de Nueva York cuesta 38 % más que la acción de Seúl (877 mil millones de dólares contra 634 mil): el P/E de Stock Analysis va "
                          "con el certificado y su valor en bolsa con la acción. La app usa el certificado, que es lo que representa el CEDEAR", "2027-06-30"),
}
# P/FCF ya estudiados contra la SEC (24/12/2026). Los de alquiler: igual definición hoy y en la mediana, así que no mueven el puntaje.
_ALQ = "Stock Analysis resta también los equipos que la empresa compra para alquilar a sus clientes ({}); la SEC los da aparte. Igual en la mediana"
SEC_EXPLICADOS = {
    ("CAT", "p_fcf"): _ALQ.format("4.568 millones contra 2.910"),
    ("DE", "p_fcf"): _ALQ.format("4.016 millones contra 1.144"),
    ("PCAR", "p_fcf"): _ALQ.format("1.500 millones contra 619"),
    ("XRX", "p_fcf"): "Stock Analysis resta también el software que desarrolla (94 millones contra 55); la SEC lo da aparte. Igual en la mediana",
    ("NTRA", "p_fcf"): "Stock Analysis resta también las compras de software y licencias (180,8 millones contra 160,3); con un flujo libre casi nulo cambia mucho",
    ("BB", "p_fcf"): "la SEC ya tiene el trimestre de noviembre de 2026; la página de múltiplos de Stock Analysis todavía usa el de agosto",
    ("HIMS", "p_fcf"): "decidido el 23/12/2026 (data/revision_e2.json): Stock Analysis no resta las compras de software (148 millones contra 172)",
}
# Recortes ya estudiados (24/12/2026): por qué la app y Stock Analysis no dicen lo mismo
RECORTES_EXPLICADOS = {
    "B": "en 2022 pagó una parte variable por encima de la base (0,25 dólares) que Stock Analysis no cuenta; en 2023 no la pagó",
    "TTE": "bajó de 2,68 a 2,64 euros (−1,5 %); en dólares no se ve",
    "BBVA": "2021: el Banco Central Europeo limitó los dividendos (0,16 → 0,139 euros); Stock Analysis lo asigna a otro ejercicio",
    "RACE": "2021: 1,13 → 0,867 euros, la baja es del ejercicio 2020, que Stock Analysis no muestra",
    "BP": "la baja es de 2020 (agosto); por año de pago el total siguió bajando en 2021",
    "WFC": "la baja es de julio de 2020; por año de pago el total siguió bajando en 2021",
    "VALE": "2026 en curso: pagó 5,61 reales en 12 meses contra 7,62 en 2025",
    "ABEV": "2026 en curso: pagó 0,53 reales contra 1,11 en 2025; Stock Analysis todavía no muestra 2026",
    "COP": "Stock Analysis suma el dividendo variable de 2022 y 2023; la base subió todos los años",
    "AKO-B": "Stock Analysis suma los dividendos adicionales; el trimestral subió todos los años",
    "AMX": "Stock Analysis suma en 2022 la escisión de Sitios",
    "GFI": "en rands subió; en dólares baja por la moneda",
    "ING": "por ejercicio en euros subió (tabla oficial); Stock Analysis lo da en dólares y corta distinto los ejercicios",
    "UL": "en euros no bajó; Stock Analysis lo da en dólares",
    "DD": "la baja de Stock Analysis es la escisión de Qnity",
    "BABA": "en dólares pagó 1,05 los dos años; Stock Analysis lo pasa a yuanes",
    "JD": "en dólares pagó 1,00 los dos años; Stock Analysis lo pasa a yuanes",
    "TIMB": "en 2025 pagó además extraordinarios (0,49 dólares en abril y 0,70 en diciembre)",
    "JOYY": "no pagó entre octubre de 2023 y marzo de 2025; Stock Analysis deja esos ejercicios sin dato",
    "PHG": "en 2023 y 2024 pagó solo en acciones, sin opción de efectivo; Stock Analysis lo cuenta como dividendo",
    "HMY": "la app lo mide en rands convertido desde dólares; Stock Analysis no muestra el ejercicio 2021",
    "EQTL3": "2026 en curso: 0,31 reales contra 2,37 en 2025. Bajó su dividendo mínimo del 25 % al 1 % de la ganancia (marzo de 2026) y no pagó el de mayo; "
             "Stock Analysis todavía no muestra 2026",
}
_d = dt.date.fromisoformat
# Múltiplos apagados a mano en config/sectors.py (METRICAS_EXCLUIDAS) hasta que salga un balance: para no olvidarse de prenderlos
APAGADOS = {("BA", "per"): "2027-01-31", ("GEV", "per"): "2027-04-30"}
# Cada cuántos días hay que renovar cada archivo (24/12/2026: los técnicos tenían 56 días, los ETFs 47 y el calendario se había quedado sin Argentina)
FECHAS = [
    ("Parámetros técnicos", "data/tecnicos.json", "fecha", 35, "bajar_tecnicos.bat"),
    ("ETFs", "data/etfs_yahoo.json", "fecha", 45, "bajar_etfs_yahoo.bat"),
    ("Fichas de empresas", "data/fichas.json", "fecha", 45, "bajar_fichas.bat"),
    ("Dividendos de afuera y monedas", "data/historico/monedas.json", "fecha", 45, "bajar_historico.bat"),
    ("Pagos de dividendos (Stock Analysis)", "data/historico/dividendos_sa.json", "fecha", 45, "bajar_historico.bat"),
    ("Contexto macro de los informes", "data/macro_numeros.json", "fecha", 45, "a mano, antes de escribir informes"),
    ("Múltiplos, puntaje y Fair Value", "data/cache_datos.json", "timestamp", 100, "generar_cache.bat"),
    ("Balances", "data/paquetes_yahoo.json", "fecha", 100, "bajar_paquetes_yahoo.bat"),
    ("Años viejos de la SEC", "data/historico/ev_sec.json", "fecha", 100, "bajar_sec.bat"),
    ("Ganancia que esperan los analistas", "data/estimaciones_analistas.json", "fecha", 100, "bajar_estimaciones.bat"),
    ("Múltiplos de cada año", "data/multiplos_anuales.json", "fecha", 100, "bajar_multiplos_anuales.bat"),
    ("Valor estimado de las que pierden", "data/valor_especial.json", "calculado", 100, "valorar_especiales.py"),
]


def moneda_bolsa(t):
    """La moneda en que Stock Analysis da el valor en bolsa: dólares, salvo las que cotizan en otra bolsa (data/bolsas.py), que van en la de esa bolsa."""
    from data import bolsas
    r = bolsas.registro(t)
    return bolsas.SA_OTRA.get(t, (r.moneda,))[0] if r else "USD"


def control_recortes(res, sa, b):
    """(la app marca un recorte que Stock Analysis no ve, Stock Analysis ve una baja que la app no marca), en los últimos 5 años. Lo que está en
    el registro con su fuente (data/registro_dividendos.json) no se controla: manda el documento de la empresa."""
    from data import registro_dividendos as RD
    de_mas, de_menos = [], []
    for t, x in sorted(res.items()):
        hv = ((x.get("v4") or {}).get("historial")) or {}
        inc = (sa.get(t) or {}).get("inc") or {}
        fila = next((v for k, v in inc.items() if k.lower().startswith("dividend per share")), None) or {}
        a = {int(c[3:]): num(v) for c, v in fila.items() if c.startswith("FY") and num(v)}
        ttm = num(fila.get("TTM") or "")
        if a and ttm and ttm > 0.5 * a[max(a)]:                     # en algunas (Home Depot, Eni) los «12 meses» de Stock Analysis traen un solo trimestre
            a[max(a) + 1] = ttm
        if not hv or len(a) < 3 or RD.serie(t):
            continue
        uc = hv.get("ultimo_corte")
        baja = [y for y in a if y - 1 in a and a[y] < a[y - 1] * 0.985]
        nota = f" (ya estudiado: {RECORTES_EXPLICADOS[t]})" if t in RECORTES_EXPLICADOS else ""
        if uc and uc > min(a) and hv.get("fuente") != "convertido" and not any(abs(y - uc) <= 1 for y in baja):
            de_mas.append(f"{t} {uc}{nota}")
        fuertes = [y for y in baja if a[y] < a[y - 1] * 0.95]
        if fuertes and (uc is None or uc < max(fuertes) - 1) and not hv.get("en_curso"):
            de_menos.append(f"{t} {max(fuertes)}{nota}")
    return de_mas, de_menos


# 24/12/2026: el NIVEL de cada múltiplo. Los pasos anteriores comparan puntajes (hoy contra su mediana): si el mismo error está en los dos lados se tapa
# solo. Petrobras tenía EV/EBITDA 11,6 contra 10,9 (es 2,9 contra 3,0) porque sus dólares se volvían a dividir por el real, y Netflix 7,9 contra
# 11,7 (es 16,8 contra 30) porque Yahoo le suma las series a la depreciación. Cada diferencia de más del doble se explica con un dato comprobado.
NIVELES = (("ev_ebitda", "EV/EBITDA Ratio"), ("per", "PE Ratio"), ("p_fcf", "P/FCF Ratio"), ("p_b", "PB Ratio"))
NIVEL_MAX = 2.0
NIVELES_EXPLICADOS = {
    ("STNE", "per", "hoy"): "decidido por Guille el 22/12/2026 (data/revision_e2.json): los 12 meses suman un crédito de impuestos (el impuesto da −963 millones de reales sobre 2.408 de "
                            "ganancia antes de impuestos) y la app divide por la mediana de los 3 últimos años. Saltó el 28/12 al pasar de 2,00 veces",
    ("AIG", "per", "mediana"): "vendió Corebridge: la app usa la ganancia del negocio que sigue (2022: 1.844 millones); Stock Analysis suma lo vendido (10.227)",
    ("BIDU", "ev_ebitda", "hoy"): "Stock Analysis suma a la depreciación el costo de las series de iQIYI (18.631 millones de yuanes); la app usa la de la SEC (7.746)",
    ("CAR", "ev_ebitda", "hoy"): "la app suma la depreciación de los autos (3.944 millones), igual hoy que en la mediana; Stock Analysis la deja afuera (152)",
    ("COIN", "ev_ebitda", "hoy"): "el resultado operativo de 12 meses es casi cero y cada fuente lo arma distinto: Yahoo 320 millones, la empresa 201, Stock Analysis 7",
    ("BAS", "per", "hoy"): "Stock Analysis suma lo que ganó al vender su negocio de recubrimientos (3.681 millones de euros en 12 meses); la app, la ganancia ajustada que publica "
                           "la empresa (data/cifras_empresa.json)",
    ("BRK-B", "per", "mediana"): "la app usa la ganancia operativa que publica Berkshire (data/cifras_empresa.json; Guille 27/12/2026); Stock Analysis, la contable, que suma lo que suben "
                                 "las acciones de su cartera (2023: 96.223 millones contra 37.350)",
    ("BAS", "per", "mediana"): "la app usa la ganancia ajustada que publica la empresa (2023: 2.481 millones de euros); Stock Analysis, la contable (225), con la pérdida de su "
                               "participación en Wintershall Dea",
    ("BBAS3", "p_fcf", "hoy"): "no entra en su puntaje ni se muestra: en un banco el flujo operativo son los depósitos y los préstamos",
    ("CX", "per", "mediana"): "la app usa la ganancia del negocio que sigue (2025: 394 millones); Stock Analysis suma lo vendido (566 más). Sin lo extraordinario queda 11,3",
    ("DD", "per", "mediana"): "ese número no se usa: DuPont va con los que publicó sin Qnity (data/escisiones_proforma.json), 27,7 contra 33,1",
    ("EMBJ", "ev_ebitda", "mediana"): "Stock Analysis cuenta la mitad de la depreciación (2024: 633 millones de reales, unos 117 de dólares; en el balance son 244)",
    ("EMBJ", "per", "hoy"): "Stock Analysis usa la relación vieja del ADR (4 acciones por certificado; hoy es 1)",
    ("ETSY", "per", "hoy"): "la app usa la ganancia del negocio que sigue (443 millones); Stock Analysis suma la del que vendió (987)",
    ("HON", "ev_ebitda", "hoy"): "la app usa los números sin Aerospace (data/escisiones_proforma.json); Stock Analysis divide el valor sin ese negocio por el EBITDA con él",
    ("INTC", "per", "mediana"): "quedan 2 años con ganancia (2022 y 2023); Stock Analysis suma 2021. Sin lo extraordinario son 3 años y 27,2",
    ("JOYY", "per", "mediana"): "la app usa la ganancia del negocio que sigue (2025: 223 millones); Stock Analysis suma la venta de YY Live (2.098)",
    ("LND", "ev_ebitda", "hoy"): "la app suma toda la depreciación del informe (77 millones de reales, con la de los campos alquilados); Stock Analysis, 28",
    ("MRK", "ev_ebitda", "hoy"): "antes de sacar lo extraordinario: Yahoo resta las compras de proyectos de investigación (6.199 millones contra 23.691). La app muestra 12,5",
    ("PAGS", "ev_ebitda"): "la app cuenta como deuda los depósitos y préstamos de su banco (45.066 millones de reales); Stock Analysis no. No entra en su puntaje",
    ("XYZ", "ev_ebitda"): "la app usa el resultado operativo de Yahoo, sin pérdidas por préstamos ni reestructuración (3.386 millones; la empresa informa 1.189). No entra en su puntaje",
}


def control_niveles(b, sa):
    """-> (textos para el resumen, casos sin explicar). El valor que se compara es el de antes de la limpieza de lo extraordinario (la limpieza tiene
    su propia comparación contra Stock Analysis); los años son los mismos cinco."""
    out, sin = ["\n9) NIVEL DE CADA MÚLTIPLO CONTRA STOCK ANALYSIS (más del doble o menos de la mitad)"], []
    n = 0
    for t, r in sorted(b.items()):
        rat = (sa.get(t) or {}).get("rat") or {}
        propias = ((r.get("cifras_empresa") or {}).get("antes") or {}) if isinstance(r.get("cifras_empresa"), dict) else {}
        for m, rot in NIVELES:
            fila = rat.get(rot) or {}
            antes = (r.get("limpieza") or {}).get(m) or {}
            if propias and propias.get(m + "_actual") != r.get(m + "_actual"):        # va con las cifras de la empresa: se controla lo que usa la app
                antes = {}
            hoy_a = antes.get("hoy") if antes else _n(r.get(m + "_actual"))
            med_a = antes.get("mediana") if antes else _n(r.get(m + "_mediana"))
            ys = [num(v) for k, v in fila.items() if k != "Current"][:5]
            ys = [y for y in ys if y and y > 0]
            for cual, a, q in (("hoy", hoy_a, num(fila.get("Current"))), ("mediana", med_a, st.median(ys) if len(ys) >= 3 else None)):
                if not a or not q or q <= 0 or a <= 0:
                    continue
                if cual == "mediana" and not _n(r.get(m + "_actual")):
                    continue                          # sin múltiplo de hoy la mediana no se usa
                n += 1
                if 1 / NIVEL_MAX < a / q < NIVEL_MAX:
                    continue
                mot = NIVELES_EXPLICADOS.get((t, m)) or NIVELES_EXPLICADOS.get((t, m, cual)) or ""
                if not mot:
                    sin.append(f"{t} {m} {cual}: app {a:.1f}, Stock Analysis {q:.1f}")
                out.append(f"   {t:6} {m:9} {cual:7} app {a:7.1f}  Stock Analysis {q:7.1f}  {mot or '*** SIN EXPLICAR'}")
    out.insert(1, f"   {n} múltiplos comparados; fuera de rango {len(out) - 1}; sin explicar {len(sin)}")
    return out, sin


# 24/12/2026: el valor en bolsa contra la portada del último informe presentado a la SEC (acciones en circulación). Encontró a Sysco y NovaGold, que Yahoo seguía
# mostrando con las acciones de antes de sus fusiones.
ACCIONES_MAX = 0.15
ACCIONES_EXPLICADAS = {
    "BX": "el valor en bolsa suma las unidades de los socios",
    "PBR": "la portada cuenta solo las ordinarias; el valor en bolsa suma las preferidas",
    "BAK": "la portada cuenta solo las ordinarias; el valor en bolsa suma las preferidas",
    "GGB": "la portada cuenta solo las ordinarias; el valor en bolsa suma las preferidas",
    "RIO": "suma Rio Tinto plc y Rio Tinto Limited",
    "BABA": "la portada del 20-F de 2026 trae 1.858 millones de acciones: le falta un cero (son 18.580)",
    "IREN": "emitió acciones después del informe de abril de 2026",
    "EMBJ": "el «split» 4 a 1 de 2026 fue un cambio del ADR (de 4 acciones a 1): las acciones de la empresa no cambiaron",
}


def bajar_acciones(tickers):
    import requests
    with open("data/sec_company_tickers.json", encoding="utf-8") as f:
        cik = {v["ticker"]: v["cik_str"] for v in json.load(f).values()}

    def uno(t):
        try:
            r = requests.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik[t]:010d}/dei/EntityCommonStockSharesOutstanding.json",
                             headers={"User-Agent": _agente()}, timeout=30)
            xs = r.json()["units"].get("shares") or []
            f = max(x["filed"] for x in xs)
            e = max(x["end"] for x in xs if x["filed"] == f)
            return t, [e, f, sorted({x["val"] for x in xs if x["filed"] == f and x["end"] == e})]
        except Exception:  # noqa: BLE001
            return t, None
    with ThreadPoolExecutor(4) as ex:
        d = {t: x for t, x in ex.map(uno, [t for t in tickers if t in cik]) if x}
    _guardar("acciones.json", d)
    return d


def control_acciones(b, dei):
    from data import adr, capitalizacion as CAP, historico as H
    sp = H.leer("splits.json", {})
    sp = sp.get("datos") or sp
    out, sin, n = [], [], 0
    for t, (corte, _pres, vals) in sorted(dei.items()):
        r = b.get(t) or {}
        m, p = _n(r.get("market_cap")), _n(r.get("precio_actual"))
        if not m or not p or corte < str(dt.date.today() - dt.timedelta(days=400)):
            continue
        q = sum(vals) / (adr.relacion(t) or 1)
        for x in (sp.get(t) or []):
            f, k = (x[0], x[1]) if isinstance(x, (list, tuple)) else (x.get("fecha"), x.get("factor") or x.get("ratio"))
            if f and k and str(f)[:10] > corte:
                q *= float(k)
        if r.get("fusion_registrada") and CAP.acciones_despues(t):
            q = CAP.acciones_despues(t)
        n += 1
        if abs(m / p / q - 1) > ACCIONES_MAX:
            mot = ACCIONES_EXPLICADAS.get(t, "")
            out.append(f"   {t:6} app {m / p / 1e6:9.1f}  SEC {q / 1e6:9.1f} millones ({corte})  {mot or '*** SIN EXPLICAR'}")
            if not mot:
                sin.append(f"{t}: {m / p / 1e6:.0f} millones de acciones contra {q / 1e6:.0f} de la SEC")
    return [f"\n10) ACCIONES EN CIRCULACIÓN contra la portada del último informe a la SEC: {n} comparadas, {len(out)} con más de 15 % de diferencia, "
            f"{len(sin)} sin explicar"] + out, sin


# 24/12/2026: la columna de 12 meses de la ficha contra lo que presentó cada empresa a la SEC. Es el control que mostró que Yahoo y Stock Analysis cuentan dos veces
# el negocio vendido (los dos hacen «año + acumulado − acumulado del año anterior» con el anterior vuelto a presentar). Sirve cualquiera de las cuentas correctas:
# con la última presentación, con la original o la suma de los trimestres. El CAPEX de Yahoo suma software, licencias o equipos para alquilar: solo se mira si da de menos.
DOCE = (("Ingresos", "ventas", 1), ("Resultado operativo oficial", "op", 1), ("Resultado neto", "ni", 1), ("Flujo de efectivo operativo", "ocf", 1),
        ("Inversión en activos fijos (CAPEX)", "capex", -1), ("Dividendos pagados", "divid", -1))
DOCE_TOLERANCIA = 0.02
DOCE_EXPLICADOS = {
    ("MO", "Ingresos"): "la SEC suma el impuesto al tabaco; la app lo saca, como en las otras que lo informan aparte",
    ("TLN", "Ingresos"): "la empresa suma a las ventas el resultado no realizado de sus coberturas de energía (2022: 677 millones); la app lo saca, igual que Stock "
                         "Analysis, porque la utilidad bruta y el resultado operativo no lo tienen",
    ("LAC", "Resultado neto"): "la SEC suma la parte de General Motors, su socia en la mina; la app muestra la de los accionistas",
    ("NEE", "Ingresos"): "la SEC da por separado las ventas por contratos, redondeadas; la app muestra el total",
    ("IBKR", "Ingresos"): "2022: Stock Analysis da 3 % más que la SEC, dentro del 5 % de la regla de ventas",
    ("T", "Flujo de efectivo operativo"): "2022: la app muestra el del negocio que sigue; la SEC suma el que separó (WarnerMedia)",
    ("LVS", "Flujo de efectivo operativo"): "2022: la app muestra el del negocio que sigue; la SEC suma el que vendió (Las Vegas)",
    ("JCI", "Flujo de efectivo operativo"): "la app muestra el del negocio que sigue; la SEC suma el que vendió (equipos residenciales)",
    ("OKLO", "Resultado neto"): "2022: en la SEC figura la sociedad vehículo con la que se fusionó",
    ("OKLO", "Resultado operativo oficial"): "2022: en la SEC figura la sociedad vehículo con la que se fusionó",
    ("OKLO", "Flujo de efectivo operativo"): "2022: en la SEC figura la sociedad vehículo con la que se fusionó",
    **{(t, "Dividendos pagados"): "Yahoo suma lo que cobran las acciones preferidas" for t in ("AIG", "BNY", "USB", "VST", "WDC", "WFC", "BMNR")},
    # las de afuera
    ("ASR", "Resultado neto"): "la SEC trae el total con la parte de los socios; la app, la de los accionistas",
    ("FMX", "Resultado neto"): "la SEC trae el total con la parte de los socios; la app, la de los accionistas",
    ("DEO", "Resultado neto"): "la SEC trae el total con la parte de los socios; la app, la de los accionistas",
    ("HMY", "Resultado neto"): "la empresa volvió a presentar 2024 en octubre de 2026 (8.196 millones, nota 38 del 20-F); la base de datos de la SEC trae el original",
    ("HSBC", "Resultado neto"): "la SEC trae el total con la parte de los socios; la app, la de los accionistas",
    ("DEO", "Ingresos"): "la SEC suma los impuestos internos a las bebidas; la app los saca",
    ("TTE", "Ingresos"): "la SEC suma los impuestos a los combustibles; la app los saca",
    ("ING", "Resultado neto"): "el informe para la SEC usa la norma internacional completa y el banco publica con la europea, que es la de la app",
    ("ING", "Ingresos"): "el informe para la SEC usa la norma internacional completa (30.418 millones en 2022 y 18.121 en 2023) y el banco publica con la europea "
                         "(22.615 en 2024 y 23.035 en 2025), que es la de la app",
    ("MFG", "Resultado neto"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("MFG", "Activo total"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("MFG", "Flujo de efectivo operativo"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("MUFG", "Resultado neto"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("MUFG", "Activo total"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("MUFG", "Flujo de efectivo operativo"): "el informe para la SEC usa la norma de EE.UU.; la app, la japonesa que publica el banco",
    ("BIOX", "Ingresos"): "vueltos a presentar sin el negocio que discontinuó (20-F del 30/10/2026)",
    ("SONY", "Ingresos"): "vueltos a presentar sin la financiera que separó en 2025",
    ("STNE", "Ingresos"): "vueltos a presentar sin el negocio de software que vendió",
    ("KGC", "Flujo de efectivo operativo"): "2022: la app suma 48 millones de las minas que vendió",
    ("NGG", "Flujo de efectivo operativo"): "2023: año en que vendió la red de gas; dos presentaciones distintas",
    ("CX", "Flujo de efectivo operativo"): "la ficha coincide con el último informe (20-F del 24/04/2026: 2.288 en 2023, 1.979 en 2024 y 1.975 en 2025), que volvió a presentar los años anteriores por los negocios que vendió; la base de la SEC todavía tiene el anterior (2.222 y 1.894)",
}


def control_12m(P, sec, sectores=None):
    """Los 12 meses y cada año fiscal de la ficha contra la SEC -> (textos, casos sin explicar)."""
    from data import sec as SEC_
    n, na, out, sin = 0, 0, [], []
    for t in sorted(P):
        e, o = (P[t] or {}).get("estados") or {}, sec.get(t) or {}
        if (e.get("moneda") or "USD") != "USD":
            continue
        fin = _d(str(e["fin_12m"])[:10]) if e.get("fin_12m") else None
        for bloque in ("resultados", "flujo"):
            d = e.get(bloque) or {}
            f = {x[0]: x[1] for x in d.get("filas") or []}
            for rot, k, signo in DOCE:
                if rot not in f or not o.get(k):
                    continue
                mot, malos = DOCE_EXPLICADOS.get((t, rot)) or "", []
                for i, a in enumerate(d.get("anios") or []):
                    if f[rot][i] is None or (isinstance(a, str) and fin is None):
                        continue
                    x, c = f[rot][i] * signo, {}
                    for con, vs in o[k].items():
                        if isinstance(a, str):
                            c.update({f"{w} · {con}": y for w, y in SEC_.doce_meses(vs, fin).items()})
                        else:
                            c.update({f"{e_} · {con} · {fl}": v for s, e_, v, fl in vs     # el que cierra el 1.º de enero es el año anterior (J&J)
                                      if s and (_d(e_) - dt.timedelta(days=7)).year == a and 350 <= (_d(e_) - _d(s)).days <= 380})
                    if not c:
                        continue
                    n, na = n + isinstance(a, str), na + isinstance(a, int)
                    if any(abs(x - y) <= max(DOCE_TOLERANCIA * abs(y), 3e6) for y in c.values()) or (k == "capex" and x > min(c.values())):
                        continue
                    malos.append(f"{'12 meses' if isinstance(a, str) else a}: {x / 1e6:,.0f} contra {min(c.values(), key=lambda y: abs(y - x)) / 1e6:,.0f}")
                if malos:
                    if not mot:
                        sin.append(f"{t} {rot}: " + "; ".join(malos))
                    out.append(f"   {t:6} {rot[:30]:30} {'; '.join(malos)}  {mot or '*** SIN EXPLICAR'}")
    nf, bancos = 0, {t for t in P if ((sectores or {}).get(t) or "").startswith(("Bancos", "Seguros"))}
    for t in sorted(P):
        e, o = (P[t] or {}).get("estados") or {}, (sec.get(t) or {}).get("afuera") or {}
        mon = e.get("moneda") or "USD"
        if mon == "USD" and any((sec.get(t) or {}).get(k) for k in SEC):
            continue                                          # ya está en la comparación de arriba
        cierres = {en for r in ("Resultado neto", "Flujo de efectivo operativo") for w in (o.get(r) or {}).values() for en, _ in w}      # saldos solo al cierre del año
        for bloque in ("resultados", "balance", "flujo"):
            d = e.get(bloque) or {}
            f = {x[0]: x[1] for x in d.get("filas") or []}
            for rot in AFUERA:
                if rot not in f or not o.get(rot) or (rot in ("Ingresos", "Dividendos pagados") and t in bancos):
                    continue
                malos = []
                for a, x in zip(d.get("anios") or [], f[rot]):
                    y = [abs(v) for en, v in o[rot].get(mon) or [] if isinstance(a, int) and (_d(en) - dt.timedelta(days=7)).year == a
                         and (rot != "Activo total" or en in cierres)] if x is not None else []
                    if not y:
                        continue
                    nf += 1
                    if not any(abs(abs(x) - z) <= max(DOCE_TOLERANCIA * z, 3e6 if mon == "USD" else 3e7) for z in y):
                        malos.append(f"{a}: {x / 1e6:,.0f} contra {min(y, key=lambda z: abs(z - abs(x))) / 1e6:,.0f}")
                if malos:
                    mot = DOCE_EXPLICADOS.get((t, rot)) or ""
                    if not mot:
                        sin.append(f"{t} {rot}: " + "; ".join(malos))
                    out.append(f"   {t:6} {rot[:30]:30} {mon} {'; '.join(malos)}  {mot or '*** SIN EXPLICAR'}")
    return [f"\n11) LOS 12 MESES Y CADA AÑO FISCAL DE LA FICHA CONTRA LA SEC (ventas, resultado operativo, resultado neto, flujo operativo, CAPEX y dividendos pagados; app contra SEC)"
            f"\n   {n} cifras de 12 meses y {na} anuales comparadas, y {nf} anuales de las de afuera en su moneda (con el activo total); "
            f"filas que no coinciden {len(out)}; sin explicar {len(sin)}"] + out, sin


# 24/12/2026: el valor de la empresa que usa la app contra el de Stock Analysis. Las dos definiciones difieren en los alquileres operativos (la app los saca en
# las de EE.UU., Guille 15/12/2026) y en la parte de los socios minoritarios: se compara con y sin eso y cuenta la diferencia más chica.
EV_MAX = 0.30
EBITDA_MAX = 0.25                  # el tipo de cambio de los años de una devaluación (Brasil y México en 2024) explica hasta 18 %
EV_EXPLICADOS = {
    "PAGS": "Yahoo cuenta como deuda los depósitos de sus clientes; su EV/EBITDA no se usa (va por P/E y P/FCF)",
    "HOG": "2025: Stock Analysis usa la deuda de antes de vender los préstamos de su financiera (la SEC da 2.967 millones); no se usa: sin EBITDA positivo",
    "STNE": "2024: la app resta también las inversiones de corto plazo (9.300 millones de reales) y Stock Analysis no; su EV/EBITDA no se usa",
    "SKHY": "hoy: su certificado de Nueva York cuesta 38 % más que la acción de Seúl, que es la que usa Stock Analysis para el valor en bolsa",
}


def control_ev(b, sa, P):
    """-> (textos para el resumen, casos sin explicar)."""
    from data import cifras_empresa, ev_ebitda as EV
    sec, CE, iguales = EV.leer_sec(), cifras_empresa.leer(), []
    out, sin, n = [f"\n12) VALOR DE LA EMPRESA CONTRA STOCK ANALYSIS (más de {EV_MAX:.0%} de diferencia)"], [], 0
    for t, r in sorted(b.items()):
        s = sa.get(t) or {}
        rat, inc, est = s.get("rat") or {}, s.get("inc") or {}, (P.get(t) or {}).get("estados") or {}
        if r.get("escision_proforma") or r.get("escision_etapa") or r.get("fusion_factor"):
            continue                                       # escisiones y fusiones: números propios, a propósito distintos

        def fila(g, rot):
            d = est.get(g) or {}
            v = next((f[1] for f in d.get("filas") or [] if f[0] == rot), [])
            return {str(a): x for a, x in zip(d.get("anios") or [], v)}
        mino, alq, ebitda = fila("balance", "Participación minoritaria"), fila("balance", "Deuda por arrendamientos"), fila("resultados", "EBITDA")
        deuda, caja, pref = fila("balance", "Deuda total"), fila("balance", "Caja e inversiones de corto plazo"), fila("balance", "Acciones preferidas")
        ifrs = (sec.get(t) or {}).get("norma") == "IFRS"
        antes = (r.get("limpieza") or {}).get("ev_ebitda") or {}
        q = re.search(r"fx spot ([\d.eE+-]+)", str(r.get("moneda_nota") or ""))
        fx = float(q[1].rstrip(".")) if q and (r.get("moneda_estados") or "USD") != "USD" else 1.0
        casos = []
        m, e, ev = _n(antes.get("hoy") if antes else r.get("ev_ebitda_actual")), _n(r.get("ebitda_12m")), num((rat.get("Enterprise Value") or {}).get("Current"))
        cap = num((rat.get("Market Capitalization") or {}).get("Current"))
        k = fx if moneda_bolsa(t) == (r.get("moneda_estados") or "USD") else 1.0          # 26/12/2026: Stock Analysis lo da en la moneda de esa bolsa
        ult = next((a for a in (est.get("balance") or {}).get("anios") or [] if isinstance(a, str)), None)
        emp = CE.get(t) if isinstance(r.get("cifras_empresa"), dict) and ((CE.get(t) or {}).get("hoy") or {}).get("deuda_neta") is not None else None
        if emp:                                                                          # va con la deuda y el EBITDA que publica la empresa: se controla esa cuenta
            if ev and cap:
                casos.append(("hoy", (r["precio_actual"] / fx * emp["acciones"] + emp["hoy"]["deuda_neta"]) * 1e6 * fx, None, ev * 1e6 * k, cap * 1e6 * k, fx))
            for a, x in emp["anios"].items():
                q1, q2, y = (num((d.get(z) or {}).get(f"FY {a}")) for d, z in ((rat, "EV/Sales Ratio"), (rat, "PS Ratio"), (inc, "Revenue")))
                if q1 and q2 and y and x.get("deuda_neta") is not None:
                    casos.append((a, (x["precio"] * x["acciones"] + x["deuda_neta"]) * 1e6, None, q1 * y * 1e6, q2 * y * 1e6, 1.0))
        elif m and e and ev and cap:
            casos.append(("hoy", m * e * fx, ult, ev * 1e6 * k, cap * 1e6 * k, fx))
        if not emp and (s.get("mon_inc") or "USD")[-3:] == (r.get("moneda_estados") or "USD"):
            entera = ((r.get("negocio_vendido") or {}).get("antes") or r) if isinstance(r.get("negocio_vendido"), dict) else r      # 28/12/2026: la cuenta de la empresa entera
            for a, v in ((antes.get("historia") if antes else (entera.get("historia_anual") or {}).get("ev_ebitda")) or {}).items():
                x, w, y = (num((d.get(k) or {}).get(f"FY {a}")) for d, k in ((rat, "EV/Sales Ratio"), (rat, "PS Ratio"), (inc, "Revenue")))
                if x and w and y and v and ebitda.get(a):
                    casos.append((a, v * ebitda[a], a, x * y * 1e6, w * y * 1e6, 1.0))
                # 26/12/2026: el EBITDA de cada año de la mediana tiene que ser el de la ficha. Con la capitalización de Stock Analysis y la deuda y la caja de
                # la ficha se despeja cuál usó la valuación. Lojas Renner: 4.749 millones contra 3.195 (Yahoo deja gastos afuera y la ficha ya lo corregía).
                if w and y and v and (ebitda.get(a) or 0) > 0 and not r.get("valor_especial"):
                    vale = w * y * 1e6 + (deuda.get(a) or 0) - (caja.get(a) or 0) + (mino.get(a) or 0) + (pref.get(a) or 0) - (0 if ifrs or not sec.get(t) else alq.get(a) or 0)
                    q = vale / v / ebitda[a]
                    if vale > 0:
                        iguales.append(t)
                        if abs(q - 1) > EBITDA_MAX:
                            sin.append(f"{t} {a}: la valuación usó un EBITDA de {q * ebitda[a] / 1e6:,.0f} millones y la ficha muestra {ebitda[a] / 1e6:,.0f}")
                            out.append(f"   {t:6} {a:5} EBITDA de la valuación {q * ebitda[a] / 1e6:12,.0f}  de la ficha {ebitda[a] / 1e6:12,.0f}  {q - 1:+5.0%}  *** SIN EXPLICAR")
        for cual, app, col, otro, bolsa, f in casos:
            n += 1
            mi, al = (mino.get(col) or 0) * f, 0 if ifrs else ((alq.get(col) if alq.get(col) is not None else next((x for x in alq.values() if x), 0)) or 0) * f
            d = min(((x - otro) / max(abs(otro), bolsa) for x in (app, app - mi, app + al, app - mi + al)), key=abs)
            if abs(d) <= EV_MAX:
                continue
            mot = EV_EXPLICADOS.get(t, "")
            if not mot:
                sin.append(f"{t} {cual}: app {app / 1e6:,.0f}, Stock Analysis {otro / 1e6:,.0f} millones ({d:+.0%})")
            out.append(f"   {t:6} {cual:5} app {app / 1e6:14,.0f}  Stock Analysis {otro / 1e6:14,.0f}  {d:+5.0%}  {mot or '*** SIN EXPLICAR'}")
    out.insert(1, f"   {n} valores comparados; fuera de rango {len(out) - 1}; sin explicar {len(sin)}. El EBITDA de cada año de la mediana, contra el de la ficha: "
                  f"{len(iguales)} años de {len(set(iguales))} empresas")
    return out, sin


DEF_MAX = 0.12                     # una fila cambia de definición si nuestra cifra ÷ la de Stock Analysis salta más de 12 % entre un año y otro
DEF_EXPLICADAS = {
    "LND": "Stock Analysis suma la ganancia por vender campos y el cambio de valor de los cultivos; la ficha, las ventas que informa la empresa (20-F)",
    "MP": "Stock Analysis suma desde 2025 lo que le paga el Gobierno por el precio mínimo garantizado (51 millones); la ficha, las ventas del 10-K (224)",
    "HL": "vendió un negocio: los 12 meses de Stock Analysis lo cuentan dos veces (1.823 y no 1.588 millones; controlado con la SEC)",
    "IFF": "vendió un negocio: los 12 meses de Stock Analysis lo cuentan dos veces (controlado con la SEC)",
    "NU": "Stock Analysis resta además las provisiones, que cambian de un año a otro; la ficha, ingresos − intereses que paga en todos los años (SEC)",
    "ING": "Stock Analysis usa la contabilidad del informe para la SEC (norma internacional completa); la ficha, la europea que publica el banco (22.615 en 2024 y 23.035 en 2025)",
    "MUFG": "Stock Analysis usa la contabilidad del informe para la SEC (norma de EE.UU.); la ficha, la japonesa que publica el banco, igual que su ganancia (4.819.305 millones de yenes en 2025 y 5.944.464 en 2026)",
    "HDB": "Stock Analysis usa la norma india; la ficha, la de EE.UU., igual que su ganancia y su balance (20-F: 2.371.508 millones de rupias en 2025)"}
# 25/12/2026: los ingresos y la ganancia tienen que salir de la misma contabilidad (ING: ingresos del informe para la SEC y ganancia del que publica el banco; la app decía
# que sus ventas caían 5,7 % por año; MUFG y HDFC Bank, corregidos el mismo día). Hoy no queda ninguna.
CONTABILIDAD_EXPLICADAS = {}
CUENTAS_EXPLICADAS = {
    ("LND", "ingresos − costo = utilidad bruta"): "su utilidad bruta incluye la venta de campos y el cambio de valor de los cultivos, como la informa (IFRS, agro)",
    ("SATL", "ganancia por acción"): "la SEC confirma −0,18 y −0,66: la diluida descuenta la ganancia contable de los warrants",
    ("RGTI", "ganancia por acción"): "la diluida descuenta la ganancia contable de los warrants (básica −0,12; Yahoo y Stock Analysis, −0,26 y −0,27)",
    ("MP", "ganancia por acción"): "la diluida descuenta la ganancia por recomprar sus bonos convertibles (básica −0,39)",
    ("KMB", "antes de impuestos − impuesto = neto"): "la diferencia es su parte en la ganancia de Kimberly-Clark de México y otras asociadas (196 millones)",
    ("TCOM", "antes de impuestos − impuesto = neto"): "la diferencia es su parte en la ganancia de las empresas en las que participa",
    ("NEE", "antes de impuestos − impuesto = neto"): "la diferencia es la pérdida que les toca a los socios de sus parques eólicos y solares (minoritarios)",
    ("SPOT", "ganancia por acción"): "la diluida descuenta el cambio de valor de sus bonos canjeables (Stock Analysis da lo mismo)"}


def _fines_sa(x):
    """{"TTM" o "FY 2026": fecha de cierre} de Stock Analysis."""
    out = {}
    for c, v in ((((x or {}).get("inc") or {}).get("Period Ending")) or {}).items():
        q = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4})\s*$", str(v or ""))
        if q:
            out[c] = dt.datetime.strptime(q[1], "%b %d, %Y").date()
    return out


def control_cuentas(b, sa, P, sec=None):
    """13) Las cuentas de cada columna de la ficha, tal como se muestran, tienen que cerrar, y una fila no puede cambiar de definición de un año a otro (24/12/2026: Nu
    y XP mezclaban dos definiciones de ingresos; ICICI 2023 mostraba como «antes de impuestos» la ganancia después de pagarlos). -> (textos, casos sin explicar)."""
    import control_coherencia as CC
    from data import historico as H, moneda as MO
    from ui import estados_visual as EVIS
    A, S = H.leer("estados.json", {}), H.leer("splits.json", {})
    casos, n, atras = [], 0, []
    for t in sorted(b):
        est = CC.estados_en_pantalla(t, P, A, S)
        if not est:
            continue
        fin, fines = ((P.get(t) or {}).get("estados") or {}).get("fin_12m"), _fines_sa(sa.get(t))
        fin_sa, fy = fines.get("TTM"), next((a for a in (est.get("resultados") or {}).get("anios") or [] if isinstance(a, int)), None)
        llega = _d(str(fin)[:10]) if fin else fines.get(f"FY {fy}")            # sin columna de 12 meses, la ficha llega hasta el último año cerrado
        ult = max([d for d in fines.values()] + [_d(z[1]) for v in (((sec or {}).get(t) or {}).get("ni") or {}).values() for z in v[-40:]], default=None)
        atrasada = bool(llega and ult and (ult - llega).days > 20)
        if atrasada:
            atras.append(t)

        def F(g, rot):
            d = est.get(g) or {}
            v = next((f[1] for f in d.get("filas") or [] if f[0] == rot), None)
            return dict(zip(d.get("anios") or [], v)) if v else {}
        R, B, C = (lambda r: F("resultados", r)), (lambda r: F("balance", r)), (lambda r: F("flujo", r))
        fina = EVIS.familia(t, est) == "financiera"

        def caso(cual, a, txt):
            casos.append((t, cual, str(a), txt))
        ing, cos, bru, pre, imp, net, con = (R(x) for x in ("Ingresos", "Costo de ventas", "Utilidad bruta", "Resultado antes de impuestos", "Impuesto a las ganancias",
                                                            "Resultado neto", "Resultado de operaciones continuas"))
        eps, acc, com = R("Ganancia por acción (diluida)"), R("Acciones promedio (diluidas)"), R("Resultado neto para accionistas comunes")
        for a in ing or net:
            n += 1
            i, c, u = ing.get(a), cos.get(a), bru.get(a)
            if not fina and None not in (i, c, u) and i and abs(i - c - u) > 0.03 * abs(i):
                caso("ingresos − costo = utilidad bruta", a, f"{i / 1e6:,.0f} − {c / 1e6:,.0f} ≠ {u / 1e6:,.0f}")
            q, z, w = pre.get(a), imp.get(a), con.get(a) if con.get(a) is not None else net.get(a)
            if None not in (q, z, w) and q and abs(q - z - w) > 0.10 * abs(q) and abs(q - w) < 0.10 * abs(q) and abs(z) > 0.15 * abs(q):
                caso("antes de impuestos − impuesto = neto", a, f"{q / 1e6:,.0f} − {z / 1e6:,.0f} ≠ {w / 1e6:,.0f}")
            e, k = eps.get(a), acc.get(a)
            if e is not None and k and abs(e) > 0.10 and not (atrasada and isinstance(a, str)) and t not in ("PKX",):
                cs = [x / k for x in (con.get(a), net.get(a), com.get(a)) if x is not None]
                if cs and min(abs(x - e) / max(abs(x), abs(e)) for x in cs) > 0.25:
                    caso("ganancia por acción", a, f"{e:.2f} y resultado ÷ acciones da {cs[0]:.2f}")
        act, pas, pat, mino = B("Activo total"), B("Pasivo total"), B("Patrimonio neto"), B("Participación minoritaria")
        cp, lp, tot, cor, caja = B("Deuda de corto plazo"), B("Deuda de largo plazo"), B("Deuda total"), B("Activo corriente"), B("Caja e inversiones de corto plazo")
        for a in act or tot:
            x, y, z = act.get(a), pas.get(a), pat.get(a)
            m = mino.get(a) if mino.get(a) is not None else next((v for v in mino.values() if v is not None), 0)      # (en la columna del trimestre no viene)
            if None not in (x, y, z) and x and min(abs(x - y - z - m), abs(x - y - z)) > (0.03 if mino.get(a) is not None else 0.08) * x:
                caso("activo = pasivo + patrimonio", a, f"{x / 1e6:,.0f} ≠ {y / 1e6:,.0f} + {z / 1e6:,.0f} + {m / 1e6:,.0f}")
            if None not in (cp.get(a), lp.get(a), tot.get(a)) and tot[a] and cp[a] + lp[a] > 1.10 * tot[a]:
                caso("deuda de corto + largo = total", a, f"{cp[a] / 1e6:,.0f} + {lp[a] / 1e6:,.0f} ≠ {tot[a] / 1e6:,.0f}")
            if cor.get(a) and x and cor[a] > 1.001 * x or caja.get(a) and cor.get(a) and caja[a] > 1.02 * cor[a]:
                caso("la parte es mayor que el total", a, "caja, activo corriente y activo total")
        o, x, li = C("Flujo de efectivo operativo"), C("Inversión en activos fijos (CAPEX)"), C("Flujo de efectivo libre")
        for a in o:
            if None not in (o.get(a), x.get(a), li.get(a)) and abs(o[a] - abs(x[a]) - li[a]) > 0.03 * max(abs(o[a]), 1):
                caso("operativo − inversión = libre", a, f"{o[a] / 1e6:,.0f} − {abs(x[a]) / 1e6:,.0f} ≠ {li[a] / 1e6:,.0f}")
        inc = (sa.get(t) or {}).get("inc") or {}
        fila_sa = next((inc[k] for k in ("Revenues Before Loan Losses", "Revenue Before Loan Losses", "Revenue") if inc.get(k)), {})
        if t not in MO.MONEDA_ESTADOS_CORREGIDA:                            # (Stock Analysis las pasa a reales con el tipo de cambio de cada año)
            r = {}
            for a, v in ing.items():
                w = num(fila_sa.get("TTM" if isinstance(a, str) else f"FY {a}"))
                if v and w and not (isinstance(a, str) and (not fin_sa or not fin or abs((fin_sa - _d(str(fin)[:10])).days) > 20)):
                    r[a] = v / 1e6 / w
            if len(r) > 1 and min(r.values()) > 0 and max(r.values()) / min(r.values()) - 1 > DEF_MAX:
                caso("una sola definición de ingresos", "", ", ".join(f"{a}: {v:.2f}" for a, v in r.items()))
        fu, nsa = (((P.get(t) or {}).get("estados") or {}).get("fuentes") or {}).get("Ingresos") or {}, inc.get("Net Income") or {}
        dos = {a: num(nsa.get(f"FY {a}")) * 1e6 / v - 1 for a, v in net.items() if isinstance(a, int) and v and num(nsa.get(f"FY {a}")) is not None
               and str(fu.get(a) or fu.get(str(a)) or "").startswith("Stock Analysis")}
        if sum(abs(x) > 0.04 for x in dos.values()) >= 3:
            caso("ingresos y ganancia de la misma contabilidad", "", "ganancia de Stock Analysis contra la de la ficha: " + ", ".join(f"{a}: {x:+.0%}" for a, x in dos.items()))
    out, sin = [], []
    for t, cual, a, txt in casos:
        mot = DEF_EXPLICADAS.get(t) if cual.startswith("una sola") else CONTABILIDAD_EXPLICADAS.get(t) if cual.endswith("contabilidad") else CUENTAS_EXPLICADAS.get((t, cual))
        if not mot:
            sin.append(f"{t} {a}: {cual} ({txt})")
        out.append(f"   {t:6} {a:11} {cual}: {txt}  {mot or '*** SIN EXPLICAR'}")
    return ([f"\n13) LAS CUENTAS DE LA FICHA CIERRAN Y CADA FILA TIENE UNA SOLA DEFINICIÓN\n   {n} columnas controladas; no cierran {len(casos)}; sin explicar {len(sin)}",
             f"   Con los Estados Financieros un trimestre atrás, porque Yahoo todavía no cargó el último: {len(atras)} {', '.join(atras)} (la ganancia por acción de 12 meses sí está al día)"] + out), sin


ANALISTAS_MIN, ANALISTAS_MAX = 0.45, 1.35      # P/E con la ganancia esperada ÷ P/E de la app (con estos límites salían E.ON y Equatorial, y otras 7 de 239)
ANALISTAS_EXPLICADOS = {
    # 27/12/2026: con los pronósticos de las 348 (antes, solo las que pagan dividendo) aparecieron las tecnológicas. Causa comprobada con el flujo de efectivo de Yahoo: los
    # analistas no descuentan lo que la empresa paga en acciones a sus empleados. Entre paréntesis, nuestra ganancia por acción sumándole ese gasto (sin impuesto) contra la de ellos
    "ARM": "los analistas no descuentan el pago en acciones, 1.265 millones en 12 meses (1,80 contra 2,26)",
    "DOCU": "los analistas no descuentan el pago en acciones, 606 millones en 12 meses (4,27 contra 4,69)",
    "INTC": "piso del ciclo; los analistas no descuentan el pago en acciones (2.432 millones) ni las amortizaciones (900) (1,16 contra 1,49)",
    "PANW": "los analistas no descuentan el pago en acciones, 2.000 millones en 12 meses (2,14 contra 2,16 del año próximo)",
    "PINS": "los analistas no descuentan el pago en acciones, 1.078 millones en 12 meses (1,95 contra 1,94)",
    "TRIP": "los analistas no descuentan el pago en acciones, 74 millones en 12 meses (0,58 contra 0,53)",
    "TWLO": "los analistas no descuentan el pago en acciones, 586 millones en 12 meses (4,89 contra 4,89 del último año cerrado)",
    "UPST": "los analistas no descuentan el pago en acciones, 152 millones en 12 meses (1,57 contra 1,85)",
    "XYZ": "los analistas no descuentan el pago en acciones, 1.165 millones en 12 meses (2,43 contra 2,37 del último año cerrado)",
    "BRK-B": "la ganancia contable suma lo que sube su cartera de acciones (77.084 millones en 12 meses); los analistas esperan solo la de sus negocios, unos 49.000",
    "AEG": "un solo analista, con 0,27 por acción; la aseguradora ganó 0,63 euros en los últimos 12 meses",
    "DOW": "ganancia limpia casi nula en 12 meses (piso del ciclo químico); los analistas esperan que se recupere",
    "MRVL": "la ganancia contable descuenta la amortización de lo que compró; los analistas esperan la ajustada, y en fuerte suba",
    "NKE": "su ganancia viene cayendo (3.219 millones en 2025, 2.844 en los últimos 12 meses) y los analistas esperan otra baja",
    "SWKS": "fusión con Qorvo: los 12 meses traen sus gastos y los analistas esperan la ganancia ajustada de las dos",
    "NATU3": "ganancia limpia casi nula en 12 meses (integración de Avon); dos analistas esperan que se recupere",
    "NSAN": "viene de perder plata (reestructuración); un analista espera que se recupere",
}


def _usd_de(moneda):
    """Dólares por unidad de una moneda, el último valor guardado (data/historico/monedas.json)."""
    try:
        with open("data/historico/monedas.json", encoding="utf-8") as f:
            v = json.load(f)["monedas"][moneda]["usd_por_unidad"]
        return float(v[max(v)])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def control_analistas(b, estim):
    """14) P/E de la app contra el de la ganancia esperada (este año fiscal y el próximo): se marca si ninguno de los dos se le acerca."""
    from data import adr
    out, sin, n = [], [], 0
    for t, r in sorted(b.items()):
        pe, e = _n(((r.get("detalle") or {}).get("per") or {}).get("actual")), estim.get(t)
        if not pe or not e:
            continue
        m = re.search(r"fx spot ([\d.]+)", str(r.get("moneda_nota") or ""))
        fx, k, base = float(m[1]) if m else 1.0, adr.relacion(t) or 1, e.get("base") or ""
        qs, su = [], _usd_de(e.get("moneda")) if not base and e.get("moneda") not in (None, "USD", r.get("moneda_estados")) else None
        for g in (_n(e.get("actual")), _n(e.get("proximo"))):
            if not g or g <= 0:
                continue
            # «por acción» en la base guardada es la misma unidad que la ganancia contable de la app, que en las de afuera ya viene por ADR (27/12/2026: el control la
            # volvía a multiplicar por las acciones del ADR; no se veía porque casi ninguna tenía la base guardada): valen las dos unidades y manda la que cierra
            c = {"usd": 1.0, "usd acción": k, "local ADR": fx, "local acción": fx * k}
            if "estados por ADR" in base:
                c = {"": fx}
            elif "estados por acción" in base:
                c = {"por ADR": fx, "por acción": fx * k}
            elif base or ((r.get("moneda_estados") or "USD") == "USD" and k == 1):
                c = {"por ADR": 1.0, "por acción": k}
            if su:                                   # Yahoo dice en qué moneda la da (Vista, en pesos mexicanos)
                c.update({"su moneda": su, "su moneda, por acción": su * k})
            qs.append(min((r["precio_actual"] / (g * x) / pe for x in c.values()), key=lambda q: abs(q - 1) if q >= 1 else abs(1 / q - 1)))
        if not qs:
            continue
        n += 1
        if not any(ANALISTAS_MIN <= q <= ANALISTAS_MAX for q in qs):
            mot = ANALISTAS_EXPLICADOS.get(t)
            out.append(f"   {t:6} app {pe:6.1f}  con la ganancia esperada {', '.join(f'{q * pe:.1f}' for q in qs)}  {mot or '*** SIN EXPLICAR'}")
            if not mot:
                sin.append(f"{t} (app {pe:.1f}, analistas {', '.join(f'{q * pe:.1f}' for q in qs)})")
    return [f"\n14) P/E CONTRA LA GANANCIA QUE ESPERAN LOS ANALISTAS: {n} comparables, {len(out)} lejos, {len(sin)} sin explicar"] + out, sin


def control_adelantado(b, sa):
    """15) ¿El P/E de la app y el P/E adelantado de Stock Analysis dicen lo contrario contra su propia historia? Uno barato (menos de 0,8 veces su mediana) y el otro
    caro (más de 1,25). Muchas son por el ciclo (los analistas miran el año que viene): es una lista para mirar, no un error."""
    out, n = [], 0
    for t, r in sorted(b.items()):
        d, q = (r.get("detalle") or {}).get("per") or {}, ((sa.get(t) or {}).get("rat") or {}).get("Forward PE") or {}
        a, m, h = _n(d.get("actual")), _n(d.get("mediana")), num(q.get("Current"))
        v = [x for x in (num(y) for k, y in q.items() if str(k).startswith("FY")) if x and 0 < x < 300][:5]
        if not (a and m and h and len(v) >= 3) or d.get("referencia") != "propia" or d.get("score") is None:
            continue
        n += 1
        x, y = a / m, h / st.median(v)
        if (x < 0.8 and y > 1.25) or (x > 1.25 and y < 0.8):
            out.append(f"   {t:6} app {a:.1f} contra {m:.1f} ({x:.2f} veces) · adelantado {h:.1f} contra {st.median(v):.1f} ({y:.2f}) · {r.get('score_total')}")
    return [f"\n15) P/E CONTRA SU HISTORIA Y P/E ADELANTADO CONTRA LA SUYA: {n} comparables, {len(out)} dicen lo contrario (informa, no frena)"] + out


def _fecha_de(x):
    x = str(x or "")[:10]
    return dt.date(*map(int, reversed(x.split("/")))) if "/" in x else _d(x)


def control_fechas(hoy=None):
    """8) Qué dato quedó viejo o está por vencer -> lista de renglones (vacía si está todo al día)."""
    hoy, out = hoy or dt.date.today(), []
    for nombre, ruta, campo, dias, como in FECHAS:
        try:
            with open(ruta, encoding="utf-8") as f:
                edad = (hoy - _fecha_de(json.load(f).get(campo))).days
        except (OSError, ValueError, TypeError):
            out.append(f"{nombre}: no se pudo leer la fecha ({ruta})")
            continue
        if edad > dias:
            out.append(f"{nombre}: {edad} días (tope {dias}); se renueva con {como}")
    with open("data/historico/precios_mensuales.json", encoding="utf-8") as f:
        act = sorted(str(x.get("act") or "") for x in json.load(f).values() if isinstance(x, dict))
    if act and (hoy - _d(act[len(act) // 2])).days > 45:
        out.append(f"Historia de precios y dividendos: del {act[len(act) // 2]}; se renueva con bajar_historico.bat")
    with open("data/calendario_economico.json", encoding="utf-8") as f:
        ev = json.load(f)["eventos"]
    for pais in sorted({e["p"] for e in ev}):
        ult = max(_d(e["f"]) for e in ev if e["p"] == pais)
        if (ult - hoy).days < 45:
            out.append(f"Calendario: el último evento de {pais} es del {ult:%d/%m/%Y}; cargar el calendario oficial nuevo en data/calendario_economico.json")
    from config.sectors import METRICAS_EXCLUIDAS
    out += [f"{t}: volver a prender su {m} (config/sectors.py) con el balance que sale cerca del {h}" for (t, m), h in APAGADOS.items()
            if m in (METRICAS_EXCLUIDAS.get(t) or {}) and (_d(h) - hoy).days < 15]
    with open("data/revision_e2.json", encoding="utf-8") as f:
        dec = json.load(f)["decisiones"]
    for t, ms in dec.items():
        for m, x in (ms.items() if isinstance(ms, dict) else []):
            h = x.get("hasta") if isinstance(x, dict) else None
            if h and str(x.get("decision") or "") != "mantener" and (_d(str(h)[:10]) - hoy).days < 45:
                out.append(f"Decisión de {t} en {m} ({x.get('decision')}): vence el {str(h)[:10]}")
    with open("data/dividendos_manuales.json", encoding="utf-8") as f:             # 25/12/2026: los dividendos cargados a mano (Skyworks, Xerox, Corporación América)
        man = json.load(f)["datos"]
    out += [f"Dividendo de {t} cargado a mano ({x['dividendo']}): vence el {x['hasta']} (data/dividendos_manuales.json)"
            for t, x in man.items() if x.get("hasta") and (_d(x["hasta"]) - hoy).days < 45]
    return out


def num(x):
    return float(x.replace(",", "").replace("%", "")) if isinstance(x, str) and re.match(r"^-?[\d,.]+%?$", x) else None


def _leer(n):
    try:
        with open(os.path.join(CARPETA, n), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _guardar(n, d):
    os.makedirs(CARPETA, exist_ok=True)
    with open(os.path.join(CARPETA, n), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)


def bajar_sa(tickers):
    from data import limpieza as L, stockanalysis as SA
    out = {}
    for t in tickers:
        b = f"https://stockanalysis.com/stocks/{t.lower().replace('-', '.')}/financials/"
        try:
            h1 = SA._fetch_html(b + "income-statement/", None)
            time.sleep(SA.REQUEST_DELAY)
            h2 = SA._fetch_html(b + "ratios/", None)
            time.sleep(SA.REQUEST_DELAY)
            m = re.search(r"Financials in millions ([A-Z]{3})", re.sub(r"<[^>]+>", "", h1 or ""))
            out[t] = {"inc": L._tablas(h1), "rat": L._tablas(h2), "mon_inc": m[1] if m else ""}
        except Exception as e:  # noqa: BLE001
            out[t] = {"error": str(e)[:80]}
    _guardar("sa.json", out)
    return out


def _agente():
    """Con qué nombre se le pide a la SEC: el contacto de `.sec_contacto` si está (en la PC de Guille); si no, solo el nombre de la app."""
    try:
        with open(".sec_contacto", encoding="utf-8") as f:
            return f"TodoCedears {f.read().strip()}"
    except OSError:
        return "TodoCedears app"


def bajar_sec(tickers):
    import requests
    agente = _agente()
    with open("data/sec_company_tickers.json", encoding="utf-8") as f:
        cik = {v["ticker"]: v["cik_str"] for v in json.load(f).values()}

    def uno(t):
        for _ in range(3):
            try:
                r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[t]:010d}.json", headers={"User-Agent": agente}, timeout=60)
                if r.status_code == 404:
                    return t, None
                if r.status_code == 200:
                    todo = r.json()["facts"]
                    u, ifrs = todo.get("us-gaap") or {}, todo.get("ifrs-full") or {}
                    d = {n: {x: [(y.get("start"), y["end"], y["val"], y["filed"]) for y in (u[x]["units"].get("USD") or []) if y["end"] >= "2020-06"]
                             for x in cs if x in u} for n, cs in SEC.items()}
                    # 24/12/2026: las de afuera (IFRS o US GAAP en su moneda), años completos y saldos, para el paso 11
                    d["afuera"] = {}
                    for rot, cs in AFUERA.items():
                        for base, x in [(ifrs, k) for k in cs] + [(u, k) for k in cs]:
                            for mon, ys in ((base.get(x) or {}).get("units") or {}).items():
                                for y in ys:
                                    if y["end"] >= "2022-01" and len(mon) == 3 and (not y.get("start") or 350 <= (_d(y["end"]) - _d(y["start"])).days <= 380):
                                        d["afuera"].setdefault(rot, {}).setdefault(mon, []).append((y["end"], y["val"]))
                    return t, d
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)
        return t, None
    with ThreadPoolExecutor(4) as ex:
        d = dict(ex.map(uno, [t for t in tickers if t in cik]))
    _guardar("sec.json", d)
    return d


def ttm_sec(o):
    """(cierre, 12 meses, {cierre fiscal: valor}): último año + lo que va del año − el mismo período del año anterior."""
    mejor = None
    for vs in o.values():
        m = {}
        for s, e, v, f in vs:
            if s and ((s, e) not in m or f >= m[(s, e)][1]):
                m[(s, e)] = (v, f)
        an = {e: v[0] for (s, e), v in m.items() if 350 <= (_d(e) - _d(s)).days <= 380 and v[0]}
        if not an:
            continue
        u = max(an)
        h, val = u, an[u]
        c = [(s, e, v[0]) for (s, e), v in m.items() if e > u and abs((_d(s) - _d(u)).days) <= 10]
        if c:
            s, e, v = max(c, key=lambda z: z[1])
            p = [y[0] for (a, b), y in m.items() if abs((_d(b) - _d(e)).days + 365) <= 12 and abs((_d(a) - _d(s)).days + 365) <= 12]
            if p:
                h, val = e, an[u] + v - p[0]
        if mejor is None or h > mejor[0]:
            mejor = (h, val, an)
    return mejor


def motivo(r, m):
    """Ajuste aprobado que explica una diferencia, o ''."""
    x = []
    lim = r.get("limpieza") if isinstance(r.get("limpieza"), dict) else {}
    if lim.get(m):
        x.append("sin lo extraordinario")
    if m == "per" and r.get("per_continuas") is True:
        x.append("ganancia del negocio que sigue")
    if r.get("escision_proforma") is True or r.get("escision_etapa") in (1, 2):
        x.append("escisión")
    if r.get("fusion_registrada"):
        x.append("fusión")
    from data.capitalizacion import VARIAS_CLASES
    if r.get("ticker") in VARIAS_CLASES or r.get("ticker") == "IBKR":
        x.append("varias clases de acciones")
    if m == "ev_ebitda":
        x.append("EBITDA y EV propios")
    if r.get("cap_corregida"):
        x.append("capitalización corregida")
    return ", ".join(x)


def main(guardado=False):
    import pandas as pd
    from data import control_e2 as E2
    from scoring.engine import score_dataframe
    with open("data/cache_datos.json", encoding="utf-8") as f:
        filas = json.load(f)["data"]
    b = {r["ticker"]: r for r in filas}
    sa = (_leer("sa.json") if guardado else None) or bajar_sa(list(b))
    sec = (_leer("sec.json") if guardado else None) or bajar_sec(list(b))
    out, frena = [f"CONTROL ANTES DE PUBLICAR — {dt.datetime.now():%d/%m/%Y %H:%M} — {len(b)} empresas"], []

    # 1) identidad
    spot = {}
    for r in filas:
        q = re.search(r"Estados en ([A-Z]{3}) convertidos a USD \(fx spot ([\d.]+)", r.get("moneda_nota") or "")
        if q:
            spot[q[1]] = float(q[2])
    with open("data/historico/monedas.json", encoding="utf-8") as f:
        MON = json.load(f)["monedas"]

    def fx_de(mon, fin):
        """Tipo de cambio promedio de los 12 meses hasta el cierre (el que corresponde a la ganancia) y el del cierre."""
        serie = (MON.get(mon) or {}).get("usd_por_unidad") or {}
        v = [y for k, y in serie.items() if 0 <= (fin - _d(k)).days <= 366]
        u = [y for k, y in serie.items() if 0 <= (fin - _d(k)).days <= 20]
        return [z for z in (st.mean(v) if v else None, u[-1] if u else None) if z]
    raras, n = [], 0
    for t, r in b.items():
        x = sa.get(t) or {}
        cap, pe, ni = ((x.get("rat") or {}).get(k) or {} for k in ("Market Capitalization", "PE Ratio", "_"))
        ni = (x.get("inc") or {}).get("Net Income to Common") or (x.get("inc") or {}).get("Net Income") or {}
        m = re.search(r"([A-Z]{3})\s*$", x.get("mon_inc") or "")
        fx = 1.0 if not m or m[1] in ("USD", moneda_bolsa(t)) else spot.get(m[1])        # 26/12/2026: en las de otra bolsa las dos cifras están en su moneda
        for c, v in cap.items():
            v, p, g = num(v), num(pe.get(c)), num(ni.get("TTM" if c == "Current" else c))
            if not (v and p and g and g > 0 and fx):
                continue
            n += 1
            fxs = [fx]
            if fx != 1.0 and c != "Current":
                k = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4})\s*$", ((x.get("rat") or {}).get("Period Ending") or {}).get(c) or "")
                fxs = (fx_de(m[1], dt.datetime.strptime(k[1], "%b %d, %Y").date()) if k else []) or [fx]
            qs = [v / (g * z) for z in fxs]
            if not any(0.87 <= q / p <= 1.15 for q in qs):
                raras.append((t, c, p, qs[0]))
    out.append(f"\n1) IDENTIDAD DEL P/E: {n} períodos controlados, {len(raras)} no cierran")
    for t, c, p, q in raras:
        r, a = b[t], ((b[t].get("detalle") or {}).get("per") or {}).get("actual")
        bien = c == "Current" and a and abs(a / q - 1) < 0.1
        ex = EXPLICADAS.get((t, c))
        mot = "ya corregido en la app" if bien else (ex[0] if ex and str(dt.date.today()) <= ex[1] else "")
        if not mot:
            frena.append(f"{t} {c}: Stock Analysis {p:.1f}, su propia cuenta {q:.1f}")
        out.append(f"   {t:6} {c:8} Stock Analysis {p:7.1f}  cuenta {q:7.1f}  app {a}  {mot or '*** SIN EXPLICAR'}")

    # 2) SEC
    comp = {"per": [], "p_fcf": [], "mediana P/E": []}
    for t, o in sec.items():
        r = b.get(t)
        if not o or not o.get("ni") or not r or (r.get("moneda_estados") or "USD") != "USD" or not r.get("market_cap"):
            continue
        det, mc = r.get("detalle") or {}, r["market_cap"] / (r.get("fusion_factor") or 1)
        hoy = _d(str(r.get("fecha_dato") or dt.date.today())[:10])
        ni, ocf, cx = (ttm_sec(o.get(k) or {}) for k in ("ni", "ocf", "capex"))
        dato = lambda m, c="actual": _n((det.get(m) or {}).get(c))   # noqa: E731
        if ni and (hoy - _d(ni[0])).days < 200:
            if dato("per"):
                comp["per"].append((t, dato("per"), mc / ni[1] if ni[1] > 0 else None))
            caps = {k[5:]: num(v) for k, v in (((sa.get(t) or {}).get("rat") or {}).get("Market Capitalization") or {}).items()}
            per = ((sa.get(t) or {}).get("rat") or {}).get("Period Ending") or {}
            caps = {str(per.get(k, ""))[-4:]: num(v) for k, v in (((sa.get(t) or {}).get("rat") or {}).get("Market Capitalization") or {}).items() if k != "Current"}
            y = [caps[e[:4]] * 1e6 / v for e, v in sorted(ni[2].items()) if v > 0 and caps.get(e[:4])][-5:]
            if dato("per", "mediana") and (det.get("per") or {}).get("referencia") == "propia" and len(y) >= 3:
                comp["mediana P/E"].append((t, dato("per", "mediana"), st.median(y)))
        if ocf and cx and ocf[0] == cx[0] and (hoy - _d(ocf[0])).days < 200 and dato("p_fcf"):
            f = ocf[1] - cx[1]
            comp["p_fcf"].append((t, dato("p_fcf"), mc / f if f > 0 else None))
    out.append("\n2) CONTRA LA SEC")
    for k, v in comp.items():
        mal = [z for z in v if not z[2] or abs(z[1] / z[2] - 1) > 0.15]
        ex = [z for z in mal if (z[0], k) in SEC_EXPLICADOS]
        sin = [z for z in mal if not motivo(b[z[0]], "per" if "P/E" in k else k) and z not in ex]
        out.append(f"   {k}: {len(v)} comparables, {len(v) - len(mal)} coinciden, {len(mal) - len(sin) - len(ex)} con un ajuste aprobado (este control no prueba que alcance), "
                   f"{len(ex)} ya estudiados, {len(sin)} para mirar")
        out += [f"      {t:6} app {a:8.1f}  SEC {q and round(q, 1)}  {SEC_EXPLICADOS.get((t, k), '')}" for t, a, q in ex + sin]

    # 3) puntaje en crudo
    F, usa = copy.deepcopy(filas), {}
    for r in F:
        q = (sa.get(r["ticker"]) or {}).get("rat") or {}
        for m, k in RAT.items():
            d = (r.get("detalle") or {}).get(m) or {}
            if _n(d.get("score")) is None or d.get("referencia") != "propia":
                continue
            x = q.get(k) or {}
            v = [z for z in [num(x[c]) for c in x if c.startswith("FY")][:5] if z and 0 < z < 2000]
            if num(x.get("Current")) and num(x["Current"]) > 0 and len(v) >= 3:
                r[f"{m}_actual"], r[f"{m}_mediana"] = num(x["Current"]), st.median(v)
                usa.setdefault(r["ticker"], []).append(m)
        r["historia_anual"] = {}
    d = {r["ticker"]: r for r in score_dataframe(pd.DataFrame(F)).to_dict(orient="records")}
    g = {t: abs(CATS.index(d[t]["categoria"]) - CATS.index(b[t]["categoria"])) for t in usa if d[t]["categoria"] in CATS and b[t]["categoria"] in CATS}
    out.append(f"\n3) PUNTAJE CON STOCK ANALYSIS EN CRUDO: {len(g)} comparables, {sum(v == 0 for v in g.values())} la misma categoría, "
               f"{sum(v == 1 for v in g.values())} a un escalón, {sum(v > 1 for v in g.values())} más lejos")
    for t in sorted(k for k, v in g.items() if v > 1):
        out.append(f"   {t:6} app {b[t]['score_total']:5}  crudo {d[t]['score_total']:5}  {'; '.join(sorted({motivo(b[t], m) for m in usa[t]} - {''})) or '*** SIN EXPLICAR'}")

    # 4) datos viejos: el múltiplo de Stock Analysis que guardó la app contra el de ahora
    viejas = []
    for t, r in b.items():
        q = (sa.get(t) or {}).get("rat") or {}
        a, h = _n(r.get("p_fcf_actual")), num((q.get("P/FCF Ratio") or {}).get("Current"))
        if a and h and str((r.get("fuentes") or {}).get("p_fcf", "")).startswith("Stock Analysis") and not r.get("ajuste_fusion") and abs(a / h - 1) > 0.25:
            viejas.append(f"{t} ({a:.0f} → {h:.0f})")
    out.append(f"\n4) P/FCF GUARDADO QUE YA CAMBIÓ MÁS DE 25 % (balance nuevo): {len(viejas)} {', '.join(viejas)}")
    # 5) y 6) score de dividendos (23/12/2026)
    import calibrar_dividendo as CD
    from data import historico as H, paquetes_yahoo
    P = paquetes_yahoo.cargar()[0]
    with open("data/score_dividendo.json", encoding="utf-8") as f:
        pub = json.load(f)["datos"]
    with open("data/estimaciones_analistas.json", encoding="utf-8") as f:
        estim = json.load(f)["datos"]
    pagan = [t for t, x in b.items() if (x.get("annual_dividend") or 0) > 0]
    res = CD.calcular_todo(pagan, b, P, H.leer("estados.json", {}), H.leer("splits.json", {}), H.leer("dividendos.json", {}), H.leer("precios_mensuales.json", {}), estim)
    dif = [f"{t}: guardado {(pub.get(t) or {}).get('score')}, con los datos de hoy {(x.get('v4') or {}).get('score')}" for t, x in res.items()
           if (pub.get(t) or {}).get("score") != (x.get("v4") or {}).get("score")]
    dif += [f"{t}: figura con score y ya no paga" for t in pub if t not in res]
    out.append(f"\n5) SCORE DE DIVIDENDOS REHECHO: {len(res)} empresas, {len(dif)} distintas del archivo {'; '.join(dif)}")
    frena += [f"score de dividendos desactualizado: {x}" for x in dif]
    # 7) recortes del dividendo contra el dividendo por acción de Stock Analysis (24/12/2026)
    ra, rs = control_recortes(res, sa, b)
    out.append(f"\n7) RECORTES DEL DIVIDENDO contra el dividendo por acción de cada ejercicio de Stock Analysis\n   La app marca uno que Stock Analysis no ve: "
               f"{len(ra)} {'; '.join(ra)}\n   Stock Analysis ve una baja que la app no marca: {len(rs)} {'; '.join(rs)}")
    frena += [f"recorte sin explicar: {x}" for x in ra + rs if "ya estudiado" not in x]
    falta = []
    for t in b:
        z = ttm_sec(((sec.get(t) or {}).get("ni")) or {})
        a = [y for y in ((((P.get(t) or {}).get("estados") or {}).get("resultados") or {}).get("anios") or []) if isinstance(y, int)]
        ant = [e for e in (z[2] if z else {}) if e < max(z[2])]
        mismo = ant and abs((int(max(z[2])[5:7]) - int(max(ant)[5:7]) + 6) % 12 - 6) <= 1     # Amazon informa 12 meses corridos cada trimestre: no es un año fiscal
        if z and a and mismo and int(max(z[2])[:4]) > max(a) and max(z[2])[5:7] > "02":
            falta.append(f"{t} ({max(z[2])})")
    out.append(f"\n6) LA SEC YA TIENE UN AÑO FISCAL QUE LA APP NO: {len(falta)} {', '.join(falta)}\n   Se corrige con bajar_paquetes_yahoo.bat cuando Yahoo lo cargue; mientras tanto afecta el crecimiento de ventas del score de dividendos.")
    na, ns = control_niveles(b, sa)
    out += na
    frena += [f"nivel sin explicar: {x}" for x in ns]
    aa, as_ = control_acciones(b, (_leer("acciones.json") if guardado else None) or bajar_acciones(list(b)))
    out += aa
    frena += [f"valor en bolsa sin explicar: {x}" for x in as_]
    ad, ds = control_12m(P, sec, {t: r.get("grupo_valuacion") for t, r in b.items()})
    out += ad
    frena += [f"12 meses sin explicar: {x}" for x in ds]
    ae, es = control_ev(b, sa, P)
    out += ae
    frena += [f"valor de la empresa sin explicar: {x}" for x in es]
    ac, cs = control_cuentas(b, sa, P, sec)
    out += ac
    frena += [f"cuenta que no cierra: {x}" for x in cs]
    an, ns_ = control_analistas(b, estim)
    out += an
    frena += [f"P/E lejos de lo que esperan los analistas: {x}" for x in ns_]
    out += control_adelantado(b, sa)
    fe = control_fechas()
    out.append(f"\n8) FECHAS: {len(fe)} para renovar" + "".join(f"\n   {x}" for x in fe))
    out.append("\n" + ("FRENA: hay errores sin explicar\n   " + "\n   ".join(frena) if frena else "PASA: ningún error de identidad sin explicar."))
    txt = "\n".join(out)
    with open("resultados_control.txt", "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    print(txt)
    return 1 if frena else 0


def _n(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else None


if __name__ == "__main__":
    sys.exit(main("--guardado" in sys.argv))
