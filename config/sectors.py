"""
Configuración de sectores: métricas, pesos fundamentales y mapping de tickers.
Distribución: 85% fundamental (4 métricas ponderadas) + 15% técnico (rango 52 semanas).
"""

# ---------------------------------------------------------------------------
# PESOS POR SECTOR
# Cada sector define sus 4 métricas con peso fundamental.
# La suma de pesos fundamentales debe ser 1.0.
# El rango 52 semanas ya no pesa en el score total (v1.2.51; antes 0.15).
#
# Métricas disponibles:
#   ev_ebitda, per, p_fcf, p_b, dividend_yield, p_ffo, p_affo, peg, ps
#   (v1.2.50) ev_ventas y rend_total reemplazan a ps y dividend_yield cuando hay dato: ver SUSTITUCIONES
# ---------------------------------------------------------------------------

SECTOR_CONFIG = {
    # v1.5.124 (Guille, 13/12/2026: «adoptamos los múltiplos nuevos y las correcciones»): múltiplos y pesos nuevos por grupo (prueba de error de precio
    # con las 323 empresas + Damodaran y Dorsey) y grupos de valuación más finos. Estos son los GRUPOS DE VALUACIÓN (columna `grupo_valuacion` del cache):
    # en pantalla siguen los grupos de TICKER_UNIVERSE (columna `sector`). Ver grupo_valuacion() más abajo. «Bancos y seguros» y «Software y nube»
    # quedan solo para mostrar. El dividendo / rendimiento total cuenta solo si el Score de Seguridad del Dividendo dice Seguro o Muy seguro
    # (DIVIDENDO_SOLO_SI_SEGURO). Pesos anteriores: README, v1.5.123 y anteriores.
    "Materiales Básicos": {
        "metrics": {
            "ev_ebitda":     0.40,
            "per":           0.35,
            "p_fcf":         0.25,
        },
    },
    "REITs": {
        "metrics": {
            "p_ffo":         0.50,
            "p_affo":        0.30,
            "dividend_yield": 0.20,
        },
    },
    "Bancos": {
        "metrics": {
            "per":           0.45,
            "p_b":           0.35,
            "dividend_yield": 0.20,
        },
    },
    "Seguros, brokers y gestoras": {
        "metrics": {
            "per":           0.60,
            "p_b":           0.20,
            "dividend_yield": 0.20,
        },
    },
    "Pagos y datos": {
        "metrics": {
            "per":           0.50,
            "p_fcf":         0.50,
        },
    },
    "Minoristas": {
        "metrics": {
            "ev_ebitda":     0.60,
            "per":           0.40,
        },
    },
    "Consumo Discrecional": {
        "metrics": {
            "per":           0.50,
            "p_fcf":         0.25,
            "ev_ebitda":     0.25,
        },
    },
    "Consumo Básico": {
        "metrics": {
            "per":           0.40,
            "p_fcf":         0.30,
            "dividend_yield": 0.30,
        },
    },
    "Comunicación": {
        "metrics": {
            "per":           0.35,
            "peg":           0.35,
            "ev_ebitda":     0.30,
        },
    },
    "Telecomunicaciones": {
        "metrics": {
            "p_fcf":         0.40,
            "per":           0.30,
            "ev_ebitda":     0.30,
        },
    },
    "Industrial": {
        "metrics": {
            "per":           0.45,
            "ev_ebitda":     0.30,
            "p_fcf":         0.25,
        },
    },
    "Semiconductores": {
        "metrics": {
            "ev_ebitda":     0.35,
            "p_fcf":         0.35,
            "per":           0.30,
        },
    },
    "Software maduro": {
        "metrics": {
            "p_fcf":         0.40,
            "per":           0.30,
            "peg":           0.30,
        },
    },
    "Software de alto crecimiento": {
        "metrics": {
            "p_fcf":         0.50,
            "per":           0.50,
        },
    },
    "Hardware y servicios TI": {
        "metrics": {
            "ev_ebitda":     0.40,
            "per":           0.30,
            "p_fcf":         0.30,
        },
    },
    "Energía": {
        "metrics": {
            "p_fcf":         0.35,
            "per":           0.35,
            "p_b":           0.30,
        },
    },
    "Salud": {
        "metrics": {
            "per":           0.50,
            "ev_ebitda":     0.30,
            "p_fcf":         0.20,
        },
    },
    "Utilities": {
        "metrics": {
            "per":           0.50,
            "ev_ebitda":     0.30,
            "dividend_yield": 0.20,
        },
    },
}

# Peso del componente técnico (rango 52 semanas) sobre el score total
# v1.2.51 (decision de Guille, 25/10/2026): el rango de 52 semanas YA NO entra al puntaje (opcion C de los tres escenarios). Antes pesaba 0.15 y premiaba
# estar cerca del minimo. El dato sigue en el cache y se muestra (barrita en la tabla y en la pagina de la empresa), pero no mueve la categoria.
TECHNICAL_WEIGHT = 0.0
FUNDAMENTAL_WEIGHT = 1.0 - TECHNICAL_WEIGHT  # 1.0

# ---------------------------------------------------------------------------
# UNIVERSO DE TICKERS
# Sector -> lista de tickers.
# El usuario puede agregar/quitar desde la app; este dict es la base inicial.
# ---------------------------------------------------------------------------

TICKER_UNIVERSE = {
    "Materiales Básicos": ["LIN", "BHP", "RIO", "SCCO", "FCX", "SHW", "NEM", "VALE", "AEM", "ECL", "NUE", "MOS", "DD", "DOW", "IP", "IFF",
        "B", "KGC", "HMY", "GFI", "PAAS", "CDE", "HL", "MP", "LAC"],
    "REITs":              ["O", "PLD", "WELL"],
    "Bancos y seguros":   [
        "BRK-B", "JPM", "MUFG", "BAC", "MS", "GS", "HSBC", "C", "AXP", "SCHW", "BX", "HDB", "SAN",
        "IBN", "USB", "BBVA", "ITUB", "AIG", "BNY", "ING", "NU", "IBKR",
        "WFC", "BCS", "LYG",
        "HOOD", "XP", "KB",
    ],
    "Pagos y datos":      ["V", "MA", "SPGI", "PYPL", "COIN", "FISV", "MRSH", "UPST",   # MRSH = Marsh McLennan (antes MMC)
                           "STNE", "PAGS", "XYZ"],                                       # v1.5.125: antes en Software y nube (Guille, 13/12/2026)
    "Consumo Discrecional": [
        "AMZN", "TSLA", "HD", "BABA", "TM", "BKNG", "PDD", "MELI",
        "SONY", "RACE", "NKE", "MCD", "SBUX", "TJX", "ABNB", "ORLY", "GM", "ROST",
        "F", "EBAY", "CCL", "LVS", "DECK", "JD", "AVY",
        "XPEV", "NIO", "SE", "TCOM", "ETSY", "STLA", "HMC", "GT", "HOG", "ANF", "URBN", "TRIP",
    ],
    "Comunicación":       ["GOOGL", "META", "NFLX", "DIS", "SPOT", "NTES", "PINS", "SNAP", "BIDU", "RBLX", "NBIS", "YELP"],   # internet y medios
    "Telecomunicaciones": ["T", "VZ", "TMUS", "AMX", "VOD"],
    "Industrial":         [
        "CAT", "GE", "RTX", "SIEGY", "DE", "UNP", "UBER", "LMT",
        "HON", "BA", "MMM", "FDX", "GEV", "HWM", "PCAR",
        "JCI", "SNA", "DAL", "UAL", "AAL",
        "SPCX", "RKLB", "EFX",
    ],
    "Semiconductores":    [
        "NVDA", "TSM", "AVGO", "MU", "AMD", "ASML", "INTC", "AMAT", "ARM", "TXN",
        "MRVL", "ADI", "QCOM", "LRCX", "KLAC",
        "SWKS", "ALAB",
        "FSLR",
    ],
    "Software y nube":    [
        "MSFT", "ORCL", "PLTR", "PANW", "CRWD", "SAP", "SHOP", "CRM", "NOW", "ADBE", "SNOW",
        "DOCU", "TWLO", "TEAM", "VRSN",
        "MSTR", "CRWV", "ZM", "PATH", "AI",     # v1.5.125: STNE, PAGS y XYZ pasaron a Pagos y datos (Guille, 13/12/2026)
    ],
    "Hardware y servicios TI": [
        "AAPL", "CSCO", "ANET", "IBM", "ACN", "ADP", "INFY", "DELL", "MSI", "WDC",
        "HPQ", "GLW", "GRMN", "SNDK",
        "RGTI", "ERIC", "ASTS",
    ],
    "Energía":            ["XOM", "CVX", "SHEL", "TTE", "COP", "PBR", "SLB", "BP", "EQNR", "PSX", "OXY", "BKR", "HAL", "CCJ", "NXE"],
    "Consumo Básico":     ["WMT", "COST", "KO", "PG", "PM", "PEP", "UL", "TGT", "MDLZ", "MO", "CL", "DEO", "HSY", "KMB", "SYY", "BG", "FMX"],
    "Salud":              [
        "LLY", "JNJ", "ABBV", "MRK", "UNH", "NVS", "TMO", "AMGN",
        "GILD", "ABT", "PFE", "DHR", "ISRG", "VRTX", "NVO", "BMY", "MDT", "GSK", "AZN", "CVS",
        "BIIB", "MRNA", "CAH", "NTRA",
        "HIMS", "TEM", "PHG",
    ],
    "Utilities":          ["NEE", "CEG", "VST", "TLN", "OKLO", "NGG"],
}

# Tanda 3 (v1.5.37): grupo según el Excel de Guille (06/11/2026)
_TANDA3 = {
    "Consumo Discrecional": ["AAP", "ARCO", "JMIA", "SDA"],
    "Consumo Básico": ["ABEV", "AGRO", "AKO-B", "KOF", "LND"],
    "Bancos y seguros": ["AEG", "BBD", "BSBR", "MFG", "NMR", "TRV"],
    "Industrial": ["ASR", "CAAP", "CAR", "EMBJ", "PAC", "PBI", "SATL", "SPCE", "XRX"],
    "Materiales Básicos": ["BAK", "BIOX", "CX", "GGB", "LAR", "MUX", "NG", "PKX", "SID", "SUZ", "TX"],
    "Software y nube": ["BB"],
    "Pagos y datos": ["BMNR", "HUT", "IREN", "RIOT"],
    "Hardware y servicios TI": ["CLS", "GLOB", "KEEL", "NOK", "ONDS"],
    "Energía": ["E", "GLNG", "GPRK", "TS", "UGP", "VIST"],
    "Utilities": ["KEP", "SBS"],
    "Comunicación": ["JOYY", "TV", "WB"],
    "Telecomunicaciones": ["TIMB", "VIV"],
}
for _g, _t in _TANDA3.items():
    TICKER_UNIVERSE[_g] = TICKER_UNIVERSE[_g] + _t

# Tanda 4 (v1.5.141, Guille 25/12/2026: «¿por qué esperarías?»): los CEDEARs que faltaban
_TANDA4 = {
    "Semiconductores": ["SKHY"],
    "Software y nube": ["ANT"],
    "Pagos y datos": ["B3SA3"],
    "Hardware y servicios TI": ["SMSN", "HHPD", "NEC1"],
    "Consumo Discrecional": ["ADS", "MBG", "NSAN", "PCRF", "LREN3", "MGLU3"],
    "Consumo Básico": ["BSN", "NATU3"],
    "Materiales Básicos": ["BAS"],
    "Salud": ["BAYN", "HAPV3", "RDOR3"],
    "Utilities": ["EOAN", "EQTL3"],
    "Telecomunicaciones": ["DTEA"],
    "Energía": ["PRIO3"],
    "Industrial": ["RENT3", "WEGE3"],
    "Bancos y seguros": ["BBAS3", "BPA11"],
}
for _g, _t in _TANDA4.items():
    TICKER_UNIVERSE[_g] = TICKER_UNIVERSE[_g] + _t

# Mapeo inverso: ticker -> sector (se genera automáticamente)
# Pais de respaldo: solo se usa cuando Yahoo Finance no informa el pais de la empresa (ej.: FISV, que
# cambio de ticker, o MRSH). Los nombres van como los entrega Yahoo (en ingles).
PAIS_MANUAL = {
    "FISV": "United States",   # Fiserv (Milwaukee, EEUU)
    "MRSH": "United States",   # Marsh McLennan (Nueva York, EEUU)
}


TICKER_TO_SECTOR = {
    ticker: sector
    for sector, tickers in TICKER_UNIVERSE.items()
    for ticker in tickers
}


# ---------------------------------------------------------------------------
# SECTOR / INDUSTRIA (v1.2.20) - solo para mostrar en pantalla
# Los grupos de arriba (SECTOR_CONFIG / TICKER_UNIVERSE) son los que se usan para puntuar. Algunos son
# una industria dentro de un sector mas grande; en las tablas se muestran como "Sector / Industria".
# Los grupos que no figuran aca (Salud, Industrial, Energia, etc.) se muestran solo con su nombre.
# ---------------------------------------------------------------------------
SECTOR_E_INDUSTRIA = {
    "Bancos y seguros":        ("Financiero", "Bancos y seguros"),
    "Pagos y datos":           ("Financiero", "Pagos y datos"),
    "Semiconductores":         ("Tecnología", "Semiconductores"),
    "Software y nube":         ("Tecnología", "Software y nube"),
    "Hardware y servicios TI": ("Tecnología", "Hardware y servicios TI"),
    "Comunicación":            ("Comunicación", "Internet y medios"),
    "Telecomunicaciones":      ("Comunicación", "Telecomunicaciones"),
}


def partes_sector(grupo):
    """(sector, industria) para mostrar. La industria es None si el grupo no tiene subgrupo."""
    if not isinstance(grupo, str) or not grupo:
        return None, None
    return SECTOR_E_INDUSTRIA.get(grupo, (grupo, None))


def etiqueta_sector(grupo) -> str:
    """Texto plano: 'Financiero (Pagos y datos)', o solo 'Salud' si el grupo no tiene industria."""
    sector, industria = partes_sector(grupo)
    if not sector:
        return "—"
    return f"{sector} ({industria})" if industria else sector


# ---------------------------------------------------------------------------
# REGLAS DE DATOS (v1.2.11)
# ---------------------------------------------------------------------------
# Rango en el que un multiplo (actual o mediana historica) es creible. Fuera de este rango
# el dato casi seguro esta roto (moneda mezclada, ADR, ganancia casi cero) y la metrica
# se DESCARTA: el score y el Fair Value se calculan con las metricas que si funcionan,
# repartiendo su peso. Solo se cortan los valores IMPOSIBLES (ej.: PER 0,13 o EV/EBITDA 0,01);
# los multiplos muy altos pero posibles (PER 350, P/FCF 800) se mantienen: son empresas caras de verdad.
# El PEG no tiene limites (sus valores extremos son reales).
RANGOS_PLAUSIBLES = {
    "ev_ebitda":      (1.0, 500.0),
    "per":            (3.0, 2000.0),
    "p_fcf":          (3.0, 2000.0),
    "p_b":            (0.3, 200.0),
    "dividend_yield": (0.0005, 0.5),
    "p_ffo":          (3.0, 2000.0),
    "p_affo":         (3.0, 2000.0),
    "ev_ventas":      (0.05, 500.0),     # v1.2.50
    "rend_total":     (0.0005, 0.5),     # v1.2.50 (dividendo + recompras netas, como fraccion)
}

# Un metodo de Fair Value que dice que la empresa vale mas de 3 veces (o menos de 1/3) su precio
# no se promedia: es mas probable un dato roto que una oportunidad. No se toca el score.
FV_RATIO_MIN = 1.0 / 3.0
FV_RATIO_MAX = 3.0

# Cantidad minima de empresas de un sector con dato propio valido para usar la mediana del sector
# como respaldo cuando a una empresa le falta (o tiene imposible) su mediana historica.
SECTOR_MIN_EMPRESAS = 5
PEG_MIN_EMPRESAS_SECTOR = SECTOR_MIN_EMPRESAS   # nombre anterior (v1.2.11)

# v1.2.28: anios minimos de historia propia para usar la mediana historica de una metrica.
# Con menos anios (empresas recien cotizadas, como GEV) se usa la mediana de su sector.
# El dato "anios_historia" lo guarda generar_cache.py; si una fila no lo trae, no se aplica la regla.
MIN_ANIOS_MEDIANA_PROPIA = 3

# v1.2.45 (23/10/2026, decisión del dueño: "volvamos un paso para atrás"): la regla de abajo está APAGADA ("sectores" vacío) y el
# puntaje vuelve a ser el de la v1.2.43 (P/S 0,40 y sin PEG en Semiconductores y Hardware). Para volver a prenderla, poner de nuevo
# ("Semiconductores", "Hardware y servicios TI") en "sectores" y re-puntuar el caché. Se deja el código porque está probado.
# v1.2.44 (decidido por el dueño el 23/10/2026): en Semiconductores y Hardware el PEG volvió, pero SOLO para las empresas
# donde es creíble. Entra con peso 0,25 (el resto de los pesos se reduce a 0,75 de lo que tenía) si se cumplen LAS CUATRO:
#   1) la mediana propia del PEG viene de Stock Analysis con 3 años de historia o más (misma regla que las otras métricas);
#   2) esa mediana está entre 0,3 y 3 (fuera de ese rango la historia del PEG está rota: WDC 170, INTC 6,4, TXN 4,0);
#   3) el PEG de hoy es 0,1 o más (por debajo, el crecimiento sale de un piso del ciclo y el cociente no significa nada: MU 0,07);
#   4) el PEG de hoy es al menos 2 veces más bajo que su mediana (ratio mediana / actual >= 2).
# Si no se cumplen, esa empresa se puntúa sin PEG (P/S 0,40 + P/FCF + EV/EBITDA + PER). La regla se armó DESPUÉS de ver el caso
# de AVGO: hay que VALIDARLA el 1/12 con una lista nueva de GuruFocus y con los retornos reales (ver README v1.2.44).
PEG_CONDICIONAL = {
    "sectores": (),   # v1.2.45: APAGADA. Antes: ("Semiconductores", "Hardware y servicios TI")
    "peso": 0.25,
    "peg_min": 0.1,
    "mediana_min": 0.3,
    "mediana_max": 3.0,
    "ratio_min": 2.0,
}


def _num(v):
    """float válido y finito, o None (acepta NaN y textos raros)."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


# v1.2.50 (auditoría del 25/10/2026, decidido por el dueño): en el PUNTAJE y en el Fair Value, dos métricas se reemplazan por una versión
# mejor cuando la empresa tiene el dato (misma fuente, Stock Analysis, con al menos MIN_ANIOS_MEDIANA_PROPIA años de historia):
#   P/S            -> EV/Ventas        (incluye la deuda: P/S hace parecer baratas a las endeudadas; Damodaran, cap. 5, p. 57-58)
#   Dividend Yield -> Rendimiento total (dividendo + recompras netas; Damodaran, p. 39 y 140). No en REITs: ahí emitir acciones es parte del negocio.
# Si la empresa no tiene el dato nuevo, sigue con la métrica de siempre. La tabla y las columnas siguen mostrando P/S y Dividend Yield.
SUSTITUCIONES = {"ps": "ev_ventas", "dividend_yield": "rend_total"}
SUSTITUCION_NO_APLICA = {"REITs": ("dividend_yield",)}

# v1.2.50: con la mediana armada con solo 3 de los 5 años (2 o más años faltan: pérdidas o empresa recién cotizada) la métrica pesa la mitad.
# No se muestra nada en pantalla. Con menos de 3 años la mediana propia ya no se usa (MIN_ANIOS_MEDIANA_PROPIA).
FACTOR_HISTORIA_CORTA = 0.5
ANIOS_HISTORIA_CORTA = 3


def factor_historia(row, metrica) -> float:
    """1,0 salvo que la mediana propia de `metrica` se haya armado con exactamente ANIOS_HISTORIA_CORTA años: entonces FACTOR_HISTORIA_CORTA.
    Si la fila no trae los años (caché viejo), no se toca el peso."""
    anios = row.get("anios_historia") if hasattr(row, "get") else None
    n = anios.get(metrica) if isinstance(anios, dict) else None
    if n is not None and MIN_ANIOS_MEDIANA_PROPIA <= n <= ANIOS_HISTORIA_CORTA:
        return FACTOR_HISTORIA_CORTA
    return 1.0


def _metrica_nueva_usable(row, nueva) -> bool:
    """La métrica sustituta sirve si tiene valor actual y mediana positivos y creíbles, de Stock Analysis y con historia suficiente."""
    a, m = _num(row.get(f"{nueva}_actual")), _num(row.get(f"{nueva}_mediana"))
    if a is None or m is None or a <= 0 or m <= 0 or motivo_descarte(nueva, a, m):
        return False
    fuentes = row.get("fuentes")
    if not isinstance(fuentes, dict) or fuentes.get(nueva) != "Stock Analysis":
        return False
    anios = row.get("anios_historia")
    n = anios.get(nueva) if isinstance(anios, dict) else None
    return n is None or n >= MIN_ANIOS_MEDIANA_PROPIA


def peg_creible(row) -> bool:
    """True si el PEG de esta empresa cumple las cuatro condiciones de PEG_CONDICIONAL (no mira el sector)."""
    c = PEG_CONDICIONAL
    actual, med = _num(row.get("peg_actual")), _num(row.get("peg_mediana"))
    if actual is None or med is None or actual < c["peg_min"]:
        return False
    fuentes = row.get("fuentes")
    if not isinstance(fuentes, dict) or fuentes.get("peg") != "Stock Analysis":
        return False
    anios = row.get("anios_historia")
    n = anios.get("peg") if isinstance(anios, dict) else None
    if n is not None and n < MIN_ANIOS_MEDIANA_PROPIA:   # si la fila no trae los anios, no se aplica (igual que el motor)
        return False
    if not (c["mediana_min"] <= med <= c["mediana_max"]):
        return False
    return med / actual >= c["ratio_min"]


def metricas_de(row, sector) -> dict:
    """
    {metrica: peso} que se usa para ESTA empresa. Casi siempre es SECTOR_CONFIG[sector]["metrics"]; en los sectores de
    PEG_CONDICIONAL suma el PEG (0,25) cuando es creíble para la empresa, y (v1.2.50) cambia P/S por EV/Ventas y Dividend Yield por
    Rendimiento total cuando la empresa tiene el dato nuevo. Los pesos siempre suman 1,0.
    """
    base = dict(SECTOR_CONFIG.get(sector, {}).get("metrics", {}))
    # v1.5.124: dividendo solo si es seguro. La marca la pone el motor (scoring/engine.py) en las que pagan dividendo y no son Seguro / Muy seguro;
    # el dividendo (y el rendimiento total que lo reemplaza) sale de los métodos de ESTA empresa y su peso se reparte en proporción entre los demás.
    if row is not None and hasattr(row, "get") and es_verdadero(row.get("sin_dividendo_seguridad")):
        base = {m: p for m, p in base.items() if m not in ("dividend_yield", "rend_total")}
        tot = sum(base.values())
        if tot > 0:
            base = {m: round(p / tot, 6) for m, p in base.items()}
    if sector in PEG_CONDICIONAL["sectores"] and "peg" not in base and row is not None and peg_creible(row):
        w = PEG_CONDICIONAL["peso"]
        base = {m: round(p * (1.0 - w), 6) for m, p in base.items()}
        base["peg"] = w
    # v1.2.50: P/S -> EV/Ventas y Dividend Yield -> Rendimiento total, si la empresa tiene el dato nuevo
    if row is not None and hasattr(row, "get") and not row.get("_sin_sustitucion"):
        base = {(SUSTITUCIONES[m] if (m in SUSTITUCIONES and m not in SUSTITUCION_NO_APLICA.get(sector, ()) and
                                      _metrica_nueva_usable(row, SUSTITUCIONES[m])) else m): p for m, p in base.items()}
    return base


# ---------------------------------------------------------------------------
# v1.5.124 (Guille, 13/12/2026): GRUPOS DE VALUACIÓN
# El grupo de pantalla (TICKER_UNIVERSE, columna `sector`) no cambia (decisión de Guille: «seguir mostrando esos nombres y usar los grupos nuevos
# solo por dentro, para el cálculo»). Para el puntaje y el Fair Value algunos grupos se abren en dos:
#   Bancos y seguros     -> Bancos (industria de Yahoo que empieza con «Banks») / Seguros, brokers y gestoras (el resto)
#   Consumo Discrecional -> Minoristas (industria de Yahoo con «Retail» o «Stores») / Consumo Discrecional (el resto)
#   Software y nube      -> Software maduro (P/E de 12 meses positivo y menor que SOFTWARE_PER_MADURO y, desde la v1.5.125, resultado neto positivo en
#                           al menos SOFTWARE_ANIOS_GANANCIA de los últimos SOFTWARE_ANIOS_MIRADOS años fiscales; un año sin dato no suma) /
#                           Software de alto crecimiento (el resto). Guille, 13/12/2026: opción 1 (resultado neto, «lo más simple»).
#   STNE, PAGS y XYZ     -> Pagos y datos (desde la v1.5.125 también en pantalla: TICKER_UNIVERSE)
# ---------------------------------------------------------------------------
SOFTWARE_PER_MADURO = 40
SOFTWARE_ANIOS_GANANCIA = 3     # v1.5.125: años con resultado neto positivo que hacen falta…
SOFTWARE_ANIOS_MIRADOS = 5      # …de los últimos 5 años fiscales guardados en data/historico/estados.json
A_PAGOS_Y_DATOS = {"STNE", "PAGS", "XYZ"}
DIVIDENDO_SOLO_SI_SEGURO = {"Seguro", "Muy seguro"}   # categorías del Score de Seguridad del Dividendo con las que el dividendo cuenta


def es_verdadero(v) -> bool:
    """True solo para un verdadero de Python o de numpy (en un DataFrame la marca puede venir como numpy.bool_; NaN o None = False)."""
    return v is True or (type(v).__module__ == "numpy" and type(v).__name__ in ("bool_", "bool") and bool(v))


def grupo_valuacion(ticker, sector, per_actual=None, industria=None, anios_ganancia=None) -> str:
    """Grupo con el que se puntúa y se calcula el Fair Value (claves de SECTOR_CONFIG). `sector` = grupo de pantalla; `industria` = la de Yahoo
    (fichas.json, `industria_yahoo`). Ej.: JPM (Banks - Diversified) -> «Bancos»; TRV (Insurance) -> «Seguros, brokers y gestoras»;
    MSFT con P/E 35 -> «Software maduro»; SNOW con pérdida -> «Software de alto crecimiento». `anios_ganancia` = años con resultado neto
    positivo entre los últimos SOFTWARE_ANIOS_MIRADOS (v1.5.125): TWLO, con P/E 20 pero ganancia en 1 de 5 años -> «Software de alto crecimiento».
    Sin el dato (None) solo se mira el P/E."""
    t = str(ticker or "").upper()
    ind = industria if isinstance(industria, str) else ""
    if t in A_PAGOS_Y_DATOS:
        return "Pagos y datos"
    if sector == "Bancos y seguros":
        return "Bancos" if ind.startswith("Banks") else "Seguros, brokers y gestoras"
    if sector == "Consumo Discrecional":
        return "Minoristas" if ("Retail" in ind or "Stores" in ind) else "Consumo Discrecional"
    if sector == "Software y nube":
        pe = _num(per_actual)
        maduro = pe is not None and 0 < pe < SOFTWARE_PER_MADURO
        if maduro and anios_ganancia is not None and anios_ganancia < SOFTWARE_ANIOS_GANANCIA:
            maduro = False
        return "Software maduro" if maduro else "Software de alto crecimiento"
    return sector or ""


# v1.2.28: metricas que NO se usan para una empresa puntual (el peso se reparte entre las demas
# y el motivo se ve en el detalle). Es una lista corta y a mano: solo para casos revisados.
METRICAS_EXCLUIDAS = {
    "MELI": {
        "p_fcf": ("descartada a mano: su flujo de caja libre es unas 6,5 veces su ganancia y parece incluir "
                  "fondos de clientes de Mercado Pago, así que no mide lo que le queda al accionista"),
    },
    # v1.2.35 (aprobado por el dueño el 22/10): el P/B de hoy (6,2) y los de los años anteriores en la fuente (0,6 a 1,4)
    # parecen calculados con distinta base de capitalización (otra fuente lo ubica en 4,0 hace un año y 5,4 en el
    # 1.er trimestre de 2026), así que su comparación contra la mediana no sirve.
    "IBKR": {
        "p_b": ("descartada a mano: el P/B de hoy (6,2) y los de años anteriores en la fuente (0,6 a 1,4) parecen "
                "calculados con distinta base, así que compararlos no tiene sentido"),
    },
    # v1.5.54 (aprobado por Guille el 09/11/2026): la ganancia de los últimos 12 meses incluye la venta de Jeppesen (4.º trimestre de 2025).
    # SACAR con los resultados del 4.º trimestre de 2026 (fines de enero de 2027), cuando ese trimestre sale de los 12 meses.
    "BA": {
        "per": ("descartada a mano hasta los resultados de fines de enero de 2027: la ganancia de los últimos 12 meses está inflada "
                "por la venta de Jeppesen (fines de 2025), mientras sus negocios principales daban pérdida"),
    },
    # v1.5.55 (aprobado por Guille el 09/11/2026): la ganancia de los últimos 12 meses incluye 3.992 millones por revaluar Prolec GE y 330 por vender
    # Proficy (1.er trimestre de 2026). SACAR con los resultados del 1.er trimestre de 2027 (fines de abril de 2027).
    "GEV": {
        "per": ("descartada a mano hasta los resultados de fines de abril de 2027: la ganancia de los últimos 12 meses está inflada "
                "por una ganancia contable de una sola vez (la compra de Prolec GE, principios de 2026)"),
    },
}


def motivo_descarte(metrica, actual, mediana):
    """
    Si el par (actual, mediana) de una metrica no es creible devuelve un texto con el motivo;
    si es utilizable (o falta algun dato, que es otro caso) devuelve None.
    """
    rango = RANGOS_PLAUSIBLES.get(metrica)
    if rango is None:
        return None
    lo, hi = rango
    for etiqueta, v in (("valor actual", actual), ("mediana histórica", mediana)):
        try:
            if v is None or v != v:      # None o NaN: no es un descarte, es un dato faltante
                continue
            if v < lo or v > hi:
                return f"{etiqueta} fuera de rango ({v:g})"
        except TypeError:
            continue
    return None
