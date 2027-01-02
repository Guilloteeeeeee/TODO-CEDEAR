"""Tu cartera (v1.2.73): la persona pone su edad y su perfil, sube su cartera (Excel o CSV, o la pega como texto) y la app devuelve una ORIENTACION: en qué
tipo de activo se está pasando o le falta peso, cómo está repartida la renta variable (geografía y tipo de empresa), si hay posiciones muy concentradas y
qué dice el screener de las empresas que tiene. Sin recomendaciones de compra o venta y SIN mostrar las carteras de referencia (data/carteras_modelo.py).
Todo se calcula con reglas (sin IA paga) y la cartera no se guarda. Las funciones de acá no usan Streamlit: se prueban solas."""
import html
import io
import datetime
import re
import unicodedata

from data import carteras_modelo as CM
from data.gemelos import GEMELOS

CLASES = {"rf": "Renta Fija", "rv": "Renta Variable", "oro": "Oro", "cripto": "Criptoactivos", "efectivo": "Liquidez", "otros": "Otras materias primas"}

SUPERSECTOR_DE = {   # sector de la app -> supersector (estructura Cíclico / Sensible / Defensivo)
    "Materiales Básicos": "ciclico", "REITs": "ciclico", "Bancos y seguros": "ciclico", "Pagos y datos": "ciclico", "Consumo Discrecional": "ciclico",
    "Comunicación": "sensible", "Telecomunicaciones": "sensible", "Industrial": "sensible", "Semiconductores": "sensible", "Software y nube": "sensible",
    "Hardware y servicios TI": "sensible", "Energía": "sensible",
    "Consumo Básico": "defensivo", "Salud": "defensivo", "Utilities": "defensivo",
    # v1.5.98: nombres GICS directos (los usan los ETFs de un solo sector)
    "Tecnología": "sensible", "Industria": "sensible", "Finanzas": "ciclico", "Inmobiliario": "ciclico", "Servicios Públicos": "defensivo",
}
GICS_DE = {   # sector de la app -> sector GICS (solo sectores, sin industrias)
    "Materiales Básicos": "Materiales Básicos", "REITs": "Inmobiliario", "Bancos y seguros": "Finanzas", "Pagos y datos": "Finanzas", "Consumo Discrecional": "Consumo Discrecional",
    "Comunicación": "Comunicación", "Telecomunicaciones": "Comunicación", "Industrial": "Industria", "Semiconductores": "Tecnología", "Software y nube": "Tecnología",
    "Hardware y servicios TI": "Tecnología", "Energía": "Energía", "Consumo Básico": "Consumo Básico", "Salud": "Salud", "Utilities": "Servicios Públicos",
    "Tecnología": "Tecnología", "Industria": "Industria", "Finanzas": "Finanzas", "Inmobiliario": "Inmobiliario", "Servicios Públicos": "Servicios Públicos",
}
# v1.5.98 (decisión de Guille, 05/12/2026, opción A): los ETFs de UN solo sector cuentan en la Diversificación Sectorial como ese sector.
# Los ETFs amplios (SPY, VEA, QQQ…) no se abren por dentro: ya vienen repartidos entre todos los sectores.
SECTOR_ETF = {"XLB": "Materiales Básicos", "XLRE": "Inmobiliario", "XLF": "Finanzas", "XLY": "Consumo Discrecional", "XLC": "Comunicación", "XLI": "Industria",
              "XLK": "Tecnología", "XLE": "Energía", "XLP": "Consumo Básico", "XLV": "Salud", "XLU": "Servicios Públicos",
              "XME": "Materiales Básicos", "URA": "Energía", "SMH": "Tecnología"}      # v1.5.103 (Guille): SMH (semiconductores) = Tecnología      # v1.5.101 (Guille): XME = Materiales Básicos; URA (uranio) = Energía
SECTORES_GICS = ("Materiales Básicos", "Inmobiliario", "Finanzas", "Consumo Discrecional", "Comunicación", "Industria", "Tecnología", "Energía", "Consumo Básico",
                 "Salud", "Servicios Públicos")      # los 11 sectores del GICS
SECTOR_FALTA_MIN_ETF, SECTOR_FALTA_MAX = 3, 2      # v1.5.101 (Guille): con 3 o más ETFs sectoriales y 1 o 2 sectores sin nada, se nombran
_SECTOR_YAHOO = {"Tecnología": "Tecnología", "Comunicaciones": "Comunicación", "Industriales": "Industria", "Energía": "Energía", "Servicios financieros": "Finanzas",
                 "Consumo discrecional": "Consumo Discrecional", "Inmobiliario": "Inmobiliario", "Materiales básicos": "Materiales Básicos", "Salud": "Salud",
                 "Consumo defensivo": "Consumo Básico", "Servicios públicos": "Servicios Públicos"}
# v1.5.98 (decisión de Guille, 05/12/2026): emisor de cada Obligación Negociable por las 2 primeras letras del ticker de BYMA (emisor + clase + moneda: YMCXO = YM + CX + O).
# Solo códigos verificados (resúmenes de broker, listados de ARCA y notas de mercado); un código que no está acá queda sin ubicar y no se adivina.
EMISOR_ON = {"YM": ("YPF", "Energía"), "YC": ("YPF", "Energía"), "VS": ("Vista Energy", "Energía"), "TT": ("Tecpetrol", "Energía"), "PL": ("Pluspetrol", "Energía"),
             "TS": ("TGS", "Energía"), "CP": ("CGC", "Energía"), "MG": ("Pampa Energía", "Servicios Públicos"), "GN": ("Genneia", "Servicios Públicos"),
             "CM": ("Central Térmica Roca", "Servicios Públicos"), "IR": ("IRSA", "Inmobiliario"), "TL": ("Telecom Argentina", "Comunicación"),
             "BY": ("Banco Galicia", "Finanzas"), "TN": ("Tarjeta Naranja", "Finanzas"), "AE": ("Aeropuertos Argentina 2000", "Industria"),
             # v1.5.105: verificados en el resumen de Balanz (PN42O «ON PAN AMERICAN ENERGY», DNC7O «ON EDENOR», RUCDO «MSU ENERGY»)
             "PN": ("Pan American Energy", "Energía"), "DN": ("Edenor", "Servicios Públicos"), "RU": ("MSU Energy", "Servicios Públicos"),
             "MR": ("Generación Mediterránea", "Servicios Públicos"),      # v1.5.106: generadora eléctrica del grupo Albanesi (MR35O, MR39O, MRCAO)
             # v1.5.107: verificados con el emisor en el «Informe diario de renta fija» de Inviu que pasó Guille (15/05/2025); sector GICS
             "RC": ("Arcor", "Consumo Básico"), "MT": ("Mastellone Hermanos", "Consumo Básico"), "SN": ("San Miguel", "Consumo Básico"),
             "LO": ("Loma Negra", "Materiales Básicos"), "LM": ("Aluar", "Materiales Básicos"), "NP": ("Central Puerto", "Servicios Públicos"),
             "TB": ("Central Térmica Barragán", "Servicios Públicos"), "HB": ("Banco Hipotecario", "Finanzas"), "BA": ("Banco Macro", "Finanzas"),
             "AR": ("Aeropuertos Argentina 2000", "Industria"), "CL": ("CLISA", "Industria"),
             "CA": ("Capex", "Energía"), "CS": ("Cresud", "Industria")}      # v1.5.108 (Guille): Capex = Energía; Cresud = conglomerado (Industria)
SECTOR_MIN_UBICADO = 25.0     # v1.5.99 (Guille): con menos de este % de la Renta Variable ubicado por sector, no hay conclusiones de sectores
ON_CONCENTRADA = 50.0         # % de lo que hay en ONs a partir del cual se avisa que están concentradas en un sector
VENCE_PRONTO_DIAS = 30        # bonos u ONs que vencen dentro de estos días: esa plata vuelve pronto como liquidez
RF_LARGO_ANIOS, RF_LARGO_PCT = 5, 50.0   # v1.5.108 (Guille): observación si la Renta Fija con vencimiento en más de 5 años (solo la que tiene fecha) supera el 50% de la Renta Fija
NOMBRE_SUPER = {"ciclico": "cíclico", "sensible": "sensible", "defensivo": "defensivo"}
_USA = {"united states", "estados unidos", "usa", "ee uu", "eeuu", "us"}
_EMERGENTES = {"brazil", "brasil", "china", "india", "taiwan", "taiwán", "mexico", "méxico", "south korea", "corea del sur", "south africa", "sudafrica", "sudáfrica",
               "argentina", "uruguay", "chile", "colombia", "peru", "perú", "indonesia", "thailand", "tailandia", "turkey", "turquia", "turquía", "saudi arabia", "arabia saudita",
               "united arab emirates", "emiratos arabes unidos", "philippines", "filipinas", "hong kong"}


def norm(t):
    s = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9%.,\- ]", " ", s)).strip()


def clave_tk(t):
    return re.sub(r"[^A-Z0-9]", "", str(t or "").upper())


# --- lectura de la cartera --------------------------------------------------------------------------------------------------------

def numero(x):
    """Numero desde 1.234,56 / 1,234.56 / 12,5% / 3000; None si no se puede."""
    if isinstance(x, (int, float)):
        return float(x) if x == x else None
    t = str(x or "").strip().replace("%", "").replace("$", "").replace("US", "").replace("u$s", "").strip()
    if not t or not re.search(r"\d", t):
        return None
    t = re.sub(r"[^\d,.\-]", "", t)
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        partes = t.split(",")
        t = t.replace(",", ".") if len(partes) == 2 and len(partes[1]) != 3 else t.replace(",", "")
    elif t.count(".") > 1 or (t.count(".") == 1 and re.fullmatch(r"-?[1-9]\d{0,2}\.\d{3}", t)):      # 1.500 = mil quinientos (punto de miles); 0.125 o 1.5 son decimales
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


# Palabras que identifican cada columna (se comparan contra el encabezado sin tildes ni mayusculas). Van por PRIORIDAD: se prueba la primera palabra en todas las columnas, despues la segunda...
_K_TICKER = ("ticker", "simbolo", "especie", "codigo", "nemonico", "symbol", "activo", "instrumento", "papel", "descripcion", "denominacion", "nombre", "name")
_K_MONTO = ("valuacion", "valorizado", "valorizacion", "valor actual", "valor de mercado", "valor mercado", "market value", "monto", "importe", "capital invertido", "invertido", "tenencia valorizada", "total", "valor",
            "tenencia", "saldo", "position value")
_K_MONTO_MAL = ("precio", "variacion", "resultado", "ganancia", "perdida", "rendimiento", "costo", "compra", "ppc", "inicial", "coste", "diario", "dia", "%", "pnl", "p l", "tna", "tir",
                "cantidad", "nominal", "disponible", "cotiz")
_K_PAIS = ("pais", "country", "region", "origen", "emisor pais")
_K_TIPO = ("tipo", "clase", "categoria", "rubro", "panel", "mercado", "asset class", "sector")
_K_CANT = ("cantidad", "nominales", "cant", "tenencia", "quantity", "unidades", "titulos")
_K_PRECIO = ("ultimo", "precio actual", "precio", "cotizacion", "price")
_K_PRECIO_MAL = ("compra", "ppc", "costo", "coste", "base", "promedio", "variacion", "cierre anterior", "apertura")
_K_MONEDA = ("moneda", "divisa", "currency")
_K_PESO = ("peso", "ponderacion", "% de la cartera", "% cartera", "participacion", "porcentaje")


def _buscar(n, claves, excluir=(), usados=()):
    for k in claves:
        for i, c in enumerate(n):
            if i in usados or not c:
                continue
            if (k in c if " " in k or len(k) > 3 else k in c.split()) and not any((x in c.split()) if (len(x) <= 3 and x.isalpha()) else (x in c) for x in excluir):
                return i
    return None


def _columnas(cols):
    """Devuelve un diccionario con los indices de las columnas segun los encabezados (None si no hay): ticker, monto (lista de (indice, moneda del encabezado)),
    tipo, cantidad, precio, moneda, peso. Los Excel de los brokers traen nombres muy distintos (Especie, Símbolo, Valuación, Total valorizado, Nominales...)."""
    n = [norm(c) for c in cols]
    it = _buscar(n, _K_TICKER)
    # columnas de monto: puede haber una en pesos y otra en dolares (Balanz, IOL); se guardan todas, en orden de prioridad
    montos = []
    for k in _K_MONTO:
        for i, c in enumerate(n):
            if i == it or any(i == m[0] for m in montos) or not c:
                continue
            if (k in c) and not any((x in c.split()) if (len(x) <= 3 and x.isalpha()) else (x in c) for x in _K_MONTO_MAL):
                montos.append((i, _moneda_encabezado(cols[i])))
    ic = _buscar(n, _K_CANT, usados=(it,))
    ip = _buscar(n, _K_PRECIO, excluir=_K_PRECIO_MAL, usados=(it, ic))
    # "Tenencia" a secas es ambiguo: si ya hay una columna de monto mas clara, es la cantidad
    solo = [m for m in montos if m[0] != ic]
    montos = solo if solo else ([] if (ic is not None and ip is not None) else montos)
    montos.sort(key=lambda m: {"usd": 0, None: 1, "ars": 2}[m[1]])        # si el archivo trae pesos y dolares, se prefiere dolares (no hace falta convertir)
    ipeso = _buscar(n, _K_PESO, usados=(it,))
    if not montos and ipeso is not None and not (ic is not None and ip is not None):
        montos = [(ipeso, None)]                                            # archivo con solo porcentajes de cada posicion
    return {"ticker": it, "monto": montos, "tipo": _buscar(n, _K_TIPO, usados=(it,)), "pais": _buscar(n, _K_PAIS, usados=(it,)), "cantidad": ic, "precio": ip,
            "moneda": _buscar(n, _K_MONEDA, usados=(it,)), "peso": ipeso}


def _moneda_encabezado(txt):
    """Moneda que dice el encabezado de una columna de monto ('Valuación USD', 'Total en pesos', 'Valorizado ($)'); None si no dice."""
    t = norm(txt)
    if re.search(r"\b(usd|u s|us|dolar|dolares|dollar|dollars|mep|ccl|usdt)\b", t) or "u$s" in str(txt).lower() or "us$" in str(txt).lower():
        return "usd"
    if re.search(r"\b(ars|peso|pesos|arg)\b", t) or "($)" in str(txt) or re.search(r"(^|\s)\$(\s|$)", str(txt)):
        return "ars"
    return None


def _puntaje_encabezado(fila):
    c = _columnas(fila)
    if c["ticker"] is None:
        return 0
    if c["monto"]:
        return 3 + (1 if c["tipo"] is not None else 0) + (1 if c["moneda"] is not None else 0)
    if c["cantidad"] is not None and c["precio"] is not None:
        return 3
    return 0


_TOTALES = re.compile(r"^(sub ?total|total|totales|suma|saldo total|resumen|valor total|total general|cartera|patrimonio|disponible)\b")


def _ticker_limpio(txt):
    """'AAPL - Apple Inc' -> 'AAPL'; 'AAPL.BA' queda igual; 'ON YPF' queda igual."""
    t = re.sub(r"^(etf|cedear)\s+(?=[A-Za-z0-9.]{2,10}$)", "", str(txt or "").strip(), flags=re.I)
    m = re.match(r"^([A-Za-z0-9.]{2,10})\s*(?:[-–—:(]\s+|\()", t)
    if m and not re.match(r"^(ON|FCI|BONO|LETRA|PLAZO)$", m.group(1), re.I):
        return m.group(1)
    return t


def _es_numerica(col, filas):
    v = [numero(f[col]) for f in filas if col < len(f) and str(f[col] or "").strip()]
    return len(v) >= 1 and sum(x is not None for x in v) / len(v) >= 0.7


def moneda_ticker(tk):
    """Los bonos argentinos terminan en D (dólar MEP) o C (dólar cable/CCL): AL30D, GD30C. Sin esa letra cotizan en pesos. Para el resto no se deduce nada (None)."""
    t = str(tk or "").strip().upper()
    if re.fullmatch(r"[A-Z]{2,3}\d{2}[DC]", t):
        return "usd"
    return None


_USD_GLOBAL = re.compile(r"(?:\ben|expresad[oa]s? en|valores en|montos en|importes en|valuado en|valorizado en)\s+(?:dolares|dolar|usd|u\$s|us\$|u s d)\b")
_ARS_GLOBAL = re.compile(r"(?:\ben|expresad[oa]s? en|valores en|montos en|importes en|valuado en|valorizado en)\s+(?:pesos|ars|\$)(?:\s|$)")


def _moneda_global(filas):
    """Moneda declarada en los títulos de arriba de la tabla ('Valores expresados en dólares'); None si no dice."""
    for f in filas:
        t = norm(" ".join(str(c or "") for c in f))
        if _USD_GLOBAL.search(t):
            return "usd"
        if _ARS_GLOBAL.search(t):
            return "ars"
    return None


def leer_tabla_info(filas):
    """(posiciones, notas). Ver `leer_tabla`. Las notas avisan de cosas que la persona tiene que saber (por ejemplo, que el monto es lo que pagó y no el valor de hoy)."""
    filas = [list(f) for f in filas if f and any(str(c or "").strip() for c in f)]
    if not filas:
        return [], []
    mejor, mejor_p = None, 0
    for i, f in enumerate(filas[:30]):
        p = _puntaje_encabezado(f)
        if p > mejor_p:
            mejor, mejor_p = i, p
    notas = []
    mon_global = None
    if mejor is not None:
        mon_global = _moneda_global(filas[:mejor + 1])
        c = _columnas(filas[mejor])
        datos = filas[mejor + 1:]
        for im, _ in c["monto"][:1]:
            if re.search(r"invertido|costo|coste|compra", norm(filas[mejor][im])):
                notas.append(f"Usé la columna «{str(filas[mejor][im]).strip()}»: es lo que pagaste, no el valor de hoy, así que los porcentajes salen sobre ese costo.")
    else:           # sin encabezado: ticker = primera columna, monto = primera columna que tenga numeros
        ancho = max(len(f) for f in filas)
        im = next((j for j in range(1, ancho) if _es_numerica(j, filas)), 1)
        c = {"ticker": 0, "monto": [(im, None)], "tipo": next((j for j in range(1, ancho) if j != im and not _es_numerica(j, filas)), None), "pais": None, "cantidad": None, "precio": None,
             "moneda": None, "peso": None}
        datos = filas
    it = c["ticker"]
    idesc = next((j for j, x in enumerate(filas[mejor]) if norm(x) in ("descripcion", "denominacion", "nombre")), None) if mejor is not None else None
    ipct = next((j for j, x in enumerate(filas[mejor]) if "tenencia" in norm(x) and ("porcentaje" in norm(x) or "%" in str(x))), None) if mejor is not None else None
    out, seccion, ultimo, pcts = [], "", "", []
    for f in datos:
        tk = str(f[it] or "").strip() if it < len(f) else ""
        if tk and _TOTALES.match(norm(tk)):
            seccion, ultimo = "", ""                      # fila de total o subtotal: no es una posicion y corta el grupo
            continue
        m, mo_enc = None, None
        for im, mon in c["monto"]:
            v = numero(f[im]) if im < len(f) else None
            if v is not None and v > 0:
                m, mo_enc = v, mon
                break
        if m is None and c["cantidad"] is not None and c["precio"] is not None and max(c["cantidad"], c["precio"]) < len(f):
            c_, p_ = numero(f[c["cantidad"]]), numero(f[c["precio"]])
            m = c_ * p_ if c_ and p_ and c_ > 0 and p_ > 0 else None
        if m is None:
            # titulo de grupo ("Acciones", "Bonos", "Renta Fija"): sin ningun numero en la fila y que diga de que tipo es
            if tk and not any(numero(x) is not None for j, x in enumerate(f) if j != it and str(x or "").strip()) and len(tk) <= 40:
                seccion = tk if clase_de_tipo(tk) else ""      # un grupo que no se entiende ("Fondos") corta el anterior
            continue
        if not tk:
            tk = ultimo                                    # varias compras de la misma empresa: la primera fila lleva el ticker y las otras lo dejan vacio
            if not tk:
                continue
        else:
            ultimo = tk
        tipo = str(f[c["tipo"]] or "").strip() if c["tipo"] is not None and c["tipo"] < len(f) else ""
        if seccion and (not tipo or not clase_de_tipo(tipo)):
            tipo = seccion              # el título de grupo ("Renta Fija") vale más que una columna que no se entiende
        if re.match(r"^etf\s+", tk, re.I) and not clase_de_tipo(tipo):
            tipo = "ETF"
        if idesc is not None and idesc < len(f) and re.search(r"money market|mercado de dinero", norm(f[idesc])) and not clase_de_tipo(tipo):
            tipo = "Money Market"       # v1.5.61: un fondo «Money Market» es liquidez (el Excel de IOL/Balanz solo dice «Fondos»)
        pct_f = None
        if ipct is not None and ipct < len(f) and numero(f[ipct]) and numero(f[ipct]) > 0:
            pct_f = numero(f[ipct])
            pcts.append((m, pct_f))
        mo = mo_enc or (moneda_de(f[c["moneda"]]) if c["moneda"] is not None and c["moneda"] < len(f) else None) or moneda_ticker(tk) or mon_global
        pais = str(f[c["pais"]] or "").strip() if c.get("pais") is not None and c["pais"] < len(f) else ""
        q = {"ticker": _ticker_limpio(tk), "monto": m, "tipo": tipo, "moneda": mo, "pais": pais}
        # v1.5.70: datos para controlar la moneda (ver revisar_monedas y chequeo_monedas): % del archivo, cantidad y precio por unidad
        if pct_f:
            q["pct_archivo"] = pct_f
        if c["cantidad"] is not None and c["precio"] is not None and max(c["cantidad"], c["precio"]) < len(f):
            c_, p_ = numero(f[c["cantidad"]]), numero(f[c["precio"]])
            if c_ and p_ and c_ > 0 and p_ > 0 and abs(c_ * p_ / m - 1) <= 0.05:      # solo si cantidad × precio da el monto (misma moneda)
                q["cantidad"], q["precio"] = c_, p_
        out.append(q)
    # una empresa con varias compras (lotes) es UNA posicion: se suman
    agr, orden = {}, []
    for p in out:
        k = (clave_tk(p["ticker"]) or p["ticker"].upper(), p["moneda"])
        if k in agr:
            agr[k]["monto"] += p["monto"]
            agr[k]["tipo"] = agr[k]["tipo"] or p["tipo"]
            agr[k]["pais"] = agr[k].get("pais") or p.get("pais")
            if p.get("pct_archivo"):
                agr[k]["pct_archivo"] = (agr[k].get("pct_archivo") or 0) + p["pct_archivo"]
            if "cantidad" in agr[k] and "cantidad" in p:
                agr[k]["cantidad"] += p["cantidad"]
                agr[k]["precio"] = agr[k]["monto"] / agr[k]["cantidad"]
            else:
                agr[k].pop("cantidad", None)
                agr[k].pop("precio", None)
        else:
            agr[k] = dict(p)
            orden.append(k)
    res = [agr[k] for k in orden]
    # v1.5.61: el «Porcentaje de tenencia» de IOL se calcula sobre la cuenta ENTERA (con el efectivo disponible, que el Excel no lista).
    # Si los porcentajes suman menos de 100, la diferencia se estima como liquidez; la persona la confirma o corrige en la tabla.
    if len(pcts) >= 5 and 50 <= sum(p for _, p in pcts) < 99:
        tots = sorted(m / (p / 100.0) for m, p in pcts)
        total = tots[len(tots) // 2]
        liq = total - sum(m for m, _ in pcts)
        if liq > 0.01 * total:
            res.append({"ticker": "Liquidez de la cuenta (estimada)", "monto": round(liq, 2), "tipo": "Efectivo", "moneda": max({p.get("moneda") for p in res}, key=lambda x: sum(1 for p in res if p.get("moneda") == x)) if res else None, "pais": ""})
            notas.append(f"Los porcentajes de tenencia de tu archivo suman {sum(p for _, p in pcts):.0f}%: el resto (≈ {100 * liq / total:.0f}% de la cuenta) debe ser efectivo disponible que el archivo no lista. "
                         "Lo agregamos como «Liquidez de la cuenta (estimada)»: corregilo o borralo en la tabla si no es así.")
    res, nota_mon = revisar_monedas(res)
    if nota_mon:
        notas.insert(0, nota_mon)
    return res, notas


# --- v1.5.70: control de la moneda de los montos (pedido de Guille, 16/11/2026: «el sistema no sabe detectar la o las monedas que están siendo
# presentadas»). Caso real: el Excel de IOL dice «Dólares» en la columna Moneda de los bonos (es la moneda del bono), pero su «Valor actual» está en
# pesos en todas las filas. Si se toma la columna Moneda al pie de la letra, esos bonos valen 1.645 veces más y la Renta Fija da 99,5%.
# Idea: si el archivo trae el porcentaje de cada posición, ese porcentaje es proporcional al monto EN UNA MISMA MONEDA. Con r = % ÷ monto:
#   - si todos los montos están en la misma moneda, r es parecido en todas las filas (sean «Dólares» o «Pesos» según la columna);
#   - si de verdad hay montos en dólares y otros en pesos, r de las filas en dólares es ≈ «dólar» veces el de las filas en pesos.
BANDA_MISMA_MONEDA = (0.5, 2.0)      # r(filas «en dólares») ÷ r(filas «en pesos») dentro de esta banda = es la misma moneda
BANDA_FILA = (0.67, 1.5)             # una fila cuyo r se aparta de la mediana más que esto no cierra con el % del archivo


PCT_MIN_CONTROL = 0.3                # una posición de menos de 0,3% no sirve para controlar: el archivo redondea el % a dos decimales


def _r_pct(p):
    pc, m = p.get("pct_archivo"), p.get("monto")
    return (pc / m) if pc and pc >= PCT_MIN_CONTROL and m and m > 0 else None


def _mediana(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


def revisar_monedas(posiciones):
    """(posiciones, nota o None). Si la columna Moneda mezcla dólares y pesos pero el % del archivo muestra que todos los montos están en la misma moneda,
    se pone una sola moneda: la que declaran las filas de CEDEARs y acciones (las que cotizan en la moneda del monto en los resúmenes de los brokers);
    si no hay CEDEARs ni acciones, la moneda queda vacía y la persona la elige. No cambia nada si no hay % en el archivo (ver chequeo_monedas)."""
    con = [p for p in posiciones if _r_pct(p) and p.get("moneda") in ("usd", "ars")]
    usd = [_r_pct(p) for p in con if p["moneda"] == "usd"]
    ars = [_r_pct(p) for p in con if p["moneda"] == "ars"]
    if len(con) < 5 or not usd or not ars:
        return posiciones, None
    rel = _mediana(usd) / _mediana(ars)
    if not (BANDA_MISMA_MONEDA[0] <= rel <= BANDA_MISMA_MONEDA[1]):
        return posiciones, None          # de verdad hay montos en dos monedas
    acc = [p["moneda"] for p in con if clase_de_tipo(p.get("tipo")) == "rv" or re.search(r"cedear|accion", norm(p.get("tipo")))]
    mon = max(set(acc), key=acc.count) if acc else None
    n_cambian = sum(1 for p in posiciones if p.get("moneda") != mon)
    out = [dict(p, moneda=mon) for p in posiciones]
    nom = {"usd": "dólares", "ars": "pesos"}
    if mon:
        nota = (f"Tu archivo dice «Dólares» en algunas filas y «Pesos» en otras, pero los porcentajes de tenencia muestran que todos los montos están en "
                f"la misma moneda (la columna Moneda indica la moneda de cada instrumento, no la del monto). Tomamos todos los montos en {nom[mon]} "
                f"({n_cambian} filas cambiadas). Si no es así, corregilo en la tabla.")
    else:
        nota = ("Tu archivo dice «Dólares» en algunas filas y «Pesos» en otras, pero los porcentajes de tenencia muestran que todos los montos están en "
                "la misma moneda. Elegí arriba en qué moneda está el archivo.")
    return out, nota


def moneda_por_precio(p, empresas, ratios):
    """'ars' | 'usd' | None según el precio por unidad de un CEDEAR (cantidad × precio = monto): precio × ratio ÷ precio en dólares de la acción
    da el dólar implícito (≈ 1.000 a 2.500 si el precio está en pesos, ≈ 1 si está en dólares). `empresas`: {clave: {'precio_usd'}}; `ratios`: {clave: ratio}."""
    k = clave_tk(p.get("ticker"))
    pu, r, usd = p.get("precio"), (ratios or {}).get(k), ((empresas or {}).get(k) or {}).get("precio_usd")
    try:
        imp = float(pu) * float(r) / float(usd)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if 200 <= imp <= 20000:
        return "ars"
    if 0.5 <= imp <= 2.0:
        return "usd"
    return None


def chequeo_monedas(posiciones, empresas=None, ratios=None):
    """Avisos para el paso «Esto es lo que leímos», con la moneda que quedó en la tabla (la persona puede haberla cambiado).
    Devuelve [texto]: (1) filas con «Dólares» y «Pesos» cuyos % del archivo dicen que es la misma moneda; (2) filas cuyo % no cierra con su monto;
    (3) CEDEARs cuyo precio por unidad dice otra moneda que la elegida."""
    avisos = []
    con = [p for p in posiciones if _r_pct(p) and p.get("moneda") in ("usd", "ars")]
    usd = [_r_pct(p) for p in con if p["moneda"] == "usd"]
    ars = [_r_pct(p) for p in con if p["moneda"] == "ars"]
    if len(con) >= 5 and usd and ars and BANDA_MISMA_MONEDA[0] <= _mediana(usd) / _mediana(ars) <= BANDA_MISMA_MONEDA[1]:
        nd = [p["ticker"] for p in con if p["moneda"] == "usd"]
        avisos.append("Los porcentajes de tu archivo indican que **todos los montos están en la misma moneda**, pero en la tabla hay filas en dólares y en pesos. "
                      "Revisá la columna **Moneda** de: " + ", ".join(nd[:12]) + ("…" if len(nd) > 12 else "") + ".")
    elif len(con) >= 5:
        for mon in ("usd", "ars"):
            grupo = [p for p in con if p["moneda"] == mon]
            med = _mediana([_r_pct(p) for p in grupo])
            fuera = [p["ticker"] for p in grupo if med and not (BANDA_FILA[0] <= _r_pct(p) / med <= BANDA_FILA[1])]
            if fuera and len(grupo) >= 5:
                avisos.append("El monto de estas filas no cierra con el porcentaje que figura en tu archivo: " + ", ".join(fuera[:12]) + ("…" if len(fuera) > 12 else "")
                              + ". Revisá el monto y la moneda.")
    otra = [p["ticker"] for p in posiciones if p.get("moneda") in ("usd", "ars") and moneda_por_precio(p, empresas, ratios) not in (None, p["moneda"])]
    if otra:
        avisos.append("Por el precio por unidad, el monto de estos CEDEARs parece estar en otra moneda que la elegida: " + ", ".join(otra[:12])
                      + ("…" if len(otra) > 12 else "") + ". Revisá la columna **Moneda**.")
    return avisos


def leer_tabla(filas):
    """`filas`: lista de listas. Se adapta a lo que venga: el encabezado puede estar en cualquiera de las primeras 30 filas (se saltean títulos y datos de la cuenta),
    las columnas se reconocen por sus nombres (Símbolo, Especie, Valuación, Total valorizado, Capital invertido, Cantidad × Precio…), puede haber una columna de monto en pesos y otra en dólares,
    se ignoran las filas de totales y subtotales, los títulos de grupo ("Acciones", "Bonos"…) se usan como Tipo, las filas sin ticker son otra compra del ticker de arriba y las compras
    repetidas se suman. Sin encabezado: primera columna = ticker, primera columna con números = monto. Devuelve [{'ticker', 'monto', 'tipo', 'moneda'}] con monto > 0."""
    return leer_tabla_info(filas)[0]


def moneda_de(txt):
    """'usd' | 'ars' | None según lo escrito en la columna Moneda (USD, U$S, dólares, MEP, CCL, ARS, $, pesos...)."""
    if str(txt).strip() == "$":
        return "ars"
    t = norm(txt)
    if not t:
        return None
    if re.search(r"\b(usd|u s|us|u\$s|dolar|dolares|dollar|dollars|mep|ccl|cable|usdt)\b", t) or "us$" in str(txt).lower() or "u$s" in str(txt).lower():
        return "usd"
    if re.search(r"\b(ars|peso|pesos|pesos argentinos|arg)\b", t) or str(txt).strip() == "$":
        return "ars"
    return None


def convertir(posiciones, base, tc):
    """Pasa todos los montos a dólares. `base`: moneda de los montos sin Moneda ('usd' o 'ars'); `tc`: pesos por dólar (necesario si hay algo en pesos).
    Devuelve (posiciones en dólares, cantidad convertida desde pesos, True si faltó el tipo de cambio)."""
    out, n, falta = [], 0, False
    for p in posiciones:
        q = dict(p)
        mon = p.get("moneda") or base
        if mon == "ars":
            if tc and tc > 0:
                q["monto"] = p["monto"] / tc
                n += 1
            else:
                falta = True
        out.append(q)
    return out, n, falta


def leer_texto_info(texto):
    """(posiciones, notas) de una cartera pegada como texto: una posicion por linea ('AAPL 1500', 'SPY: 20%', 'AL30;2000;bono soberano') o una tabla copiada de Excel (separada por tabulaciones)."""
    filas = []
    for linea in str(texto or "").splitlines():
        if not linea.strip():
            continue
        if "\t" in linea:
            partes = [p.strip() for p in linea.rstrip("\r\n").split("\t")]          # tabla de Excel: las celdas vacias cuentan (si no, las columnas se corren)
        elif re.search(r"[;|]", linea):
            partes = [p.strip() for p in re.split(r"[;|]", linea.strip())]
        else:
            linea = linea.strip()
            m = re.match(r"^([A-Za-z0-9.\-]+)\s*[:=\-]?\s+(.+)$", linea)
            partes = [m.group(1), m.group(2)] if m else [linea]
        filas.append(partes)
    return leer_tabla_info(filas)


def leer_texto(texto):
    return leer_texto_info(texto)[0]


def _filas_csv(datos):
    """Filas de un .csv / .txt: detecta la codificacion (UTF-8 o Windows) y el separador (; , tab |) mirando las primeras lineas."""
    import csv
    if isinstance(datos, (bytes, bytearray)):
        try:
            txt = bytes(datos).decode("utf-8-sig")
        except UnicodeDecodeError:
            txt = bytes(datos).decode("cp1252", "replace")
    else:
        txt = str(datos)
    lineas = [l for l in txt.splitlines() if l.strip()][:40]
    mejor, mejor_p = ",", -1
    for d in (";", "\t", "|", ","):
        cuentas = [l.count(d) for l in lineas]
        if not any(cuentas):
            continue
        moda = max(set(c for c in cuentas if c), key=lambda c: cuentas.count(c))
        p = cuentas.count(moda) * 10 + (1 if d == ";" else 0)
        if p > mejor_p:
            mejor, mejor_p = d, p
    return [list(r) for r in csv.reader(io.StringIO(txt), delimiter=mejor)]


def _inviu_filas(filas):
    """v1.5.102: «Tenencias» de INVIU (Excel). Sus columnas «Monto $» y «Equivalente U$S» son fórmulas sin el resultado guardado, así que el monto se calcula
    con la misma fórmula de INVIU: cantidad (Garantía + Disponibles) × Precio actual, pasado a dólares con su TC MEP (y CCL para la moneda «USDC»).
    Devuelve [] si el archivo no tiene ese formato."""
    def txt(x):
        return str(x if x is not None else "").strip()
    mep = ccl = None
    for f in filas[:12]:
        c = [txt(x) for x in f]
        if c and norm(c[0]).startswith("tc usd mep"):
            mep = numero(c[1]) if len(c) > 1 else None
        if c and norm(c[0]).startswith("tc usd ccl"):
            ccl = numero(c[1]) if len(c) > 1 else None
    if not mep or mep <= 0:
        return []
    out, tipo, col = [], "", None
    for f in filas:
        c = [txt(x) for x in f]
        if not any(c):
            continue
        if norm(c[0]).startswith("tipo de activo") and ":" in c[0]:
            tipo = c[0].split(":", 1)[1].strip()
            continue
        n = [norm(x) for x in c]
        if n and n[0] == "ticker" and "disponibles" in n and "precio actual" in n:
            col = {k: n.index(k) for k in ("ticker", "nombre", "garantia", "disponibles", "moneda", "precio actual") if k in n}
            continue
        if not col or not c[col["ticker"]]:
            continue
        cant = (numero(c[col["garantia"]]) or 0.0) + (numero(c[col["disponibles"]]) or 0.0) if "garantia" in col else (numero(c[col["disponibles"]]) or 0.0)
        precio = numero(c[col["precio actual"]])
        if not cant or not precio:
            continue
        mon = c[col["moneda"]].upper() if "moneda" in col else "ARS"
        usd = cant * precio * (ccl or mep) / mep if mon == "USDC" else (cant * precio / mep if mon == "ARS" else cant * precio)
        if usd <= 0:
            continue
        tk, nom = c[col["ticker"]].upper(), c[col["nombre"]] if "nombre" in col else ""
        t_ = norm(tipo)
        if t_ == "moneda":
            out.append({"ticker": "Efectivo en pesos" if tk == "ARS" else "Efectivo en dólares", "monto": usd, "tipo": "Efectivo", "moneda": "usd"})
            continue
        if t_ == "bonos":
            # INVIU pone bonos y ONs juntos: una ON de BYMA es emisor (2 letras) + clase (2) + moneda (O/D/C), y no es un bono soberano
            _r = rf_tabla().get(clave_tk(tk))
            if _r:      # v1.5.109: la lista de Guille manda
                tipo_p = "Obligación negociable" if _r.get("tipo") == "on" else "Bonos"
            else:
                tipo_p = "Obligación negociable" if (not _es_rf_ar(clave_tk(tk)) and re.fullmatch(r"[A-Z]{2}[A-Z0-9]{2}[ODC]", tk)) else "Bonos"
        elif t_ in ("cedear", "cedears"):
            tipo_p = "Cedear"
        else:
            tipo_p = tipo
        q = {"ticker": _ticker_limpio(tk), "monto": usd, "tipo": tipo_p, "moneda": "usd"}
        vto = vencimiento_de(nom) if clase_de_tipo(tipo_p) == "rf" else None
        if vto:
            q["vence"] = vto.isoformat()
        out.append(q)
    return _agrupar_pdf(out) if len(out) >= 2 else []


def leer_archivo_info(nombre, datos):
    """(posiciones, nota) desde un .xlsx / .xlsm / .xls / .csv / .txt (bytes). Si el Excel tiene varias hojas usa la que tenga más posiciones y lo avisa en `nota`.
    Lanza ValueError con un mensaje claro si no se puede leer."""
    import pandas as pd
    n = str(nombre or "").lower()
    if n.endswith(".pdf"):
        pos, notas, _tc = leer_pdf_info(datos)
        return pos, " ".join(notas)
    if n.endswith((".csv", ".txt", ".tsv")):
        try:
            pos, notas = leer_tabla_info(_filas_csv(datos))
            return pos, " ".join(notas)
        except Exception as e:  # noqa: BLE001
            raise ValueError("No pude leer el archivo. Probá con el Excel de ejemplo (botón de arriba) o guardalo como .csv.") from e
    try:
        hojas = pd.read_excel(io.BytesIO(datos), header=None, dtype=str, keep_default_na=False, sheet_name=None)
    except ImportError as e:
        raise ValueError("Ese formato de Excel viejo (.xls) no se puede leer acá: guardalo como .xlsx o .csv y subilo de nuevo.") from e
    except Exception as e:  # noqa: BLE001
        raise ValueError("No pude leer el archivo. Probá con el Excel de ejemplo (botón de arriba) o guardalo como .xlsx o .csv.") from e
    for nom, df in hojas.items():      # v1.5.102: Tenencias de INVIU (montos con fórmulas sin resultado guardado)
        inv = _inviu_filas(df.values.tolist())
        if inv:
            return inv, ("Incluí el efectivo que figura en tu resumen." if any(p["tipo"] == "Efectivo" for p in inv) else "")
    mejor, mejor_n, mejor_t = None, 0, 0.0
    for nom, df in hojas.items():
        try:
            pos, notas = leer_tabla_info(df.values.tolist())
        except Exception:  # noqa: BLE001
            continue
        t = sum(p["monto"] for p in pos)
        if len(pos) > mejor_n or (len(pos) == mejor_n and t > mejor_t):
            mejor, mejor_n, mejor_t = (nom, pos, notas), len(pos), t
    if mejor is None:
        return [], ""
    nota = f"Tu archivo tiene {len(hojas)} hojas: usé «{mejor[0]}», que es la que tiene más posiciones." if len(hojas) > 1 else ""
    return mejor[1], " ".join([nota] + mejor[2]).strip()


def leer_archivo(nombre, datos):
    """Posiciones desde un .xlsx / .xls / .csv (bytes). Lanza ValueError con un mensaje claro si no se puede leer."""
    return leer_archivo_info(nombre, datos)[0]


# --- PDF del broker (resumen de cuenta / tenencias) -----------------------------------------------------------------------------------------------------------

_SIMB = {"$": "ars", "ars": "ars", "ar$": "ars", "usd": "usd", "us$": "usd", "u$s": "usd", "us": "usd"}
_TK_PDF = re.compile(r"^[A-Z0-9][A-Z0-9.\-/]{0,11}$")
_ENC_PDF = re.compile(r"(especie|ticker|simbolo|instrumento|activo|descripcion)")
_EFECTIVO_TIT = ("monedas", "efectivo", "liquidez", "disponible", "disponibilidades", "saldos", "caja", "cuentas")


def _texto_pdf(datos):
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise ValueError("Para leer PDFs falta un componente en el servidor. Mientras tanto subí el Excel o pegá tu cartera como texto.") from e
    try:
        lector = PdfReader(io.BytesIO(datos))
        if getattr(lector, "is_encrypted", False):
            try:
                lector.decrypt("")
            except Exception:  # noqa: BLE001
                pass
        return "\n".join((pg.extract_text() or "") for pg in lector.pages)
    except Exception as e:  # noqa: BLE001
        raise ValueError("No pude abrir ese PDF. Probá con el Excel del broker o pegá tu cartera como texto.") from e


def _cola_numerica(linea):
    """Separa una línea en (texto, [(moneda, número)...]) tomando los números del final: 'AO28 BONO … USD 546,00 0.00 $ 1.417,50 $ 773.955' -> texto + 4 números."""
    tok = linea.split()
    cola, i = [], len(tok)
    while i > 0:
        t = tok[i - 1]
        if re.fullmatch(r"-?\d[\d.,]*", t) and numero(t) is not None:
            mon = None
            if i - 1 > 0 and tok[i - 2].lower() in _SIMB:
                mon = _SIMB[tok[i - 2].lower()]
                i -= 1
            elif re.match(r"^(\$|us\$|u\$s)", t.lower()):
                mon = "ars" if t.startswith("$") else "usd"
            cola.append((mon, numero(t)))
            i -= 1
        else:
            m = re.fullmatch(r"(\$|US\$|U\$S)(-?\d[\d.,]*)", t, re.I)
            if m and numero(m.group(2)) is not None:
                cola.append((_SIMB[m.group(1).lower()], numero(m.group(2))))
                i -= 1
            else:
                break
    cola.reverse()
    return " ".join(tok[:i]), cola


def tipo_cambio_texto(texto):
    """Dólar MEP/CCL que figura en el resumen ('Tipo de cambio para esa fecha: MEP $ 1.564,29'); None si no hay."""
    m = re.search(r"\b(?:MEP|CCL|contado con liqui\w*)\s*[:=]?\s*\$?\s*(\d[\d.]*,\d+|\d+\.\d{2})", texto or "", re.I)
    v = numero(m.group(1)) if m else None
    return v if v and v > 50 else None


# Resumen de IOL (InvertirOnline): "Cedear Apple Inc. AAPL BCBA 27,0000 AR$ 28620,000 772740,000" (título, símbolo, mercado, cantidad, moneda, cotización, importe).
# Esos números llevan coma decimal y NO llevan punto de miles ("772740,000" = 772.740), así que se leen aparte.
_IOL_FILA = re.compile(r"^(?P<tit>.+?)\s+(?P<tk>[A-Z0-9][A-Z0-9.\-]{0,11})\s+(?P<mkt>[A-Z]{3,8})\s+(?P<cant>\d[\d,]*)\s+(?P<mon>AR\$|US\$|U\$S)\s+(?P<cot>\d[\d,]*)\s+(?P<imp>\d[\d,]*)$")
_FONDOS_TIT = ("fondos", "fondos comunes de inversion", "fci", "fondos comunes")


def _num_coma(t):
    """'772740,000' -> 772740.0 (coma decimal, sin puntos de miles)."""
    try:
        return float(str(t).replace(",", "."))
    except ValueError:
        return None


def _agrupar_pdf(out):
    """Suma las filas repetidas (mismo ticker y moneda)."""
    agr, orden = {}, []
    for p in out:
        k = (clave_tk(p["ticker"]) or p["ticker"].upper(), p["moneda"])
        if k in agr:
            agr[k]["monto"] += p["monto"]
        else:
            agr[k] = dict(p)
            orden.append(k)
    return [dict(agr[k], monto=round(agr[k]["monto"], 2)) for k in orden]


def _iol_filas(texto):
    """Posiciones de un resumen de IOL; [] si el PDF no tiene ese formato. Chequea que cantidad x cotización dé el importe (los bonos cotizan cada 100 nominales)."""
    out = []
    for linea in texto.splitlines():
        m = _IOL_FILA.match(linea.strip())
        if not m:
            continue
        cant, cot, imp = _num_coma(m["cant"]), _num_coma(m["cot"]), _num_coma(m["imp"])
        if not cant or imp is None or imp <= 0 or not re.search(r"[A-Z]", m["tk"]):
            continue
        if cot and abs(cant * cot - imp) > max(1.0, imp * 0.02) and abs(cant * cot / 100 - imp) > max(1.0, imp * 0.02):
            continue
        d = norm(m["tit"])
        tipo = "Cedear" if d.startswith("cedear") else ("Bono" if re.search(r"\b(bono|letra|lecap|boncap|obligacion)\b", d) else "Acción")
        out.append({"ticker": _ticker_limpio(m["tk"]), "monto": imp, "tipo": tipo, "moneda": _SIMB[m["mon"].lower()]})
    return out


def _iol_efectivo(texto):
    """Efectivo del encabezado de IOL: las etiquetas ('Disponible Pesos', 'Disponible Dólares'…), las monedas y los importes vienen en tres bloques de líneas, en el mismo orden."""
    lin = [l.strip() for l in texto.splitlines() if l.strip()]
    etiquetas = [i for i, l in enumerate(lin) if re.match(r"^(Disponible|Efectivo Caucionado|T[ií]tulos Valorizados)\b", l)]
    if not etiquetas:
        return []
    n = len(etiquetas)
    fin = etiquetas[-1] + 1
    cola = [l for l in lin[fin:] if not l.startswith("*")]
    monedas, importes = cola[:n], cola[n:2 * n]
    out = []
    if len(monedas) != n or len(importes) != n:
        return out
    for i, idx in enumerate(etiquetas):
        et = norm(lin[idx])
        if "operable" in et or "titulos" in et or monedas[i].lower() not in _SIMB:
            continue
        v = numero(importes[i].replace(".", "").replace(",", ".")) if re.fullmatch(r"-?\d[\d.,]*", importes[i]) else None
        if v and v > 0:
            mon = _SIMB[monedas[i].lower()]
            out.append({"ticker": "Efectivo en pesos" if mon == "ars" else "Efectivo en dólares", "monto": round(v, 2), "tipo": "Efectivo", "moneda": mon})
    return out


def leer_pdf_info(datos):
    """(posiciones, notas, tipo de cambio del resumen) desde el PDF de un broker. Entiende los resúmenes con tablas por tipo de activo (Bonos, Cedears, Corporativos… con
    especie, descripción, cantidad, precio y valor actual) y la sección de monedas/efectivo; la moneda de cada valor sale del símbolo ($ o USD). Si no encuentra ese formato,
    prueba con las tablas en columnas. No se guardan datos personales: solo se toman tickers y montos."""
    texto = _texto_pdf(datos)
    if not texto.strip():
        raise ValueError("Ese PDF no tiene texto que pueda leer (parece una foto o un escaneo). Subí el Excel del broker o pegá tu cartera como texto.")
    iol = _iol_filas(texto)
    if len(iol) >= 2:
        extra = _iol_efectivo(texto)
        pos = _agrupar_pdf(iol + extra)
        return pos, (["Incluí el efectivo que figura en tu resumen."] if extra else []), tipo_cambio_texto(texto)
    out, seccion, modo, hay_efectivo = [], "", "", False
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        n = norm(linea)
        sin_num = not re.search(r"\d", linea)
        if sin_num and len(linea) <= 45:
            if n in _EFECTIVO_TIT:
                modo, seccion = "efectivo", ""
                continue
            if clase_de_tipo(linea) and n not in ("monedas",):
                modo, seccion = "tabla", linea
                continue
            if n in _FONDOS_TIT:
                modo, seccion = "tabla", "Fondos"
                continue
            if modo == "efectivo" or re.search(r"evolucion|distribucion|resumen|informacion|instrumentos|composicion", n):
                modo = "" if modo == "efectivo" else modo
                continue
        if _ENC_PDF.search(n) and re.search(r"(valor|monto|importe|valuacion|total)", n) and sin_num:
            modo = "tabla"
            continue
        if _TOTALES.match(n) or re.search(r"tipo de cambio|cotizacion|dolar mep|\|", n):
            continue
        texto_l, cola = _cola_numerica(linea)
        if not cola or not texto_l:
            continue
        mon, valor = cola[-1]
        if valor <= 0:
            continue
        if modo == "efectivo":
            if mon is None and not moneda_de(texto_l):
                continue
            mon = mon or moneda_de(texto_l)
            if len(cola) != 1 or not re.search(r"peso|dolar|dollar|usd|cable|mep|ccl|euro|real", n):
                continue
            nombre = "Efectivo en pesos" if mon == "ars" else "Efectivo en dólares"
            out.append({"ticker": nombre, "monto": round(valor, 2), "tipo": "Efectivo", "moneda": mon})
            hay_efectivo = True
        elif modo == "tabla":
            tk, _, desc = texto_l.partition(" ")
            if not _TK_PDF.match(tk) or not re.search(r"[A-Z]", tk) or len(cola) < 2 or re.fullmatch(r"\d+", tk):
                continue
            tipo = seccion
            if norm(seccion) in _FONDOS_TIT:
                if "corto plazo" in norm(desc) and not re.search(r"money market|liquidez|plazo fijo|caucion", norm(desc)):
                    tipo = "Renta fija corto plazo"      # v1.5.103/104 (Guille): «Ahorro corto plazo» (BCAHA) y «Dólar Corto Plazo» (ESTRA1A) de Balanz son Renta Fija de corto plazo de Argentina, no liquidez
                else:
                    tipo = "Money Market" if re.search(r"money market|liquidez|ahorro|plazo fijo|caucion", norm(desc)) else "Fondo común de inversión"
            elif not clase_de_tipo(tipo):
                d = norm(desc)
                tipo = "Cedear" if d.startswith("cedear") else ("Obligación negociable" if re.search(r"\bon\b", d) else ("Bono" if re.search(r"\b(bono|letra|lecap|boncap)\b", d) else ""))
            q_ = {"ticker": _ticker_limpio(tk), "monto": valor, "tipo": tipo, "moneda": mon}
            if tipo == "Renta fija corto plazo":
                q_["pais"] = "Argentina"
            vto_ = vencimiento_de(desc) if clase_de_tipo(tipo) == "rf" else None      # v1.5.98: para avisar de lo que vence pronto
            if vto_:
                q_["vence"] = vto_.isoformat()
            out.append(q_)
    notas = []
    if out:
        out = _agrupar_pdf(out)
        if hay_efectivo:
            notas.append("Incluí el efectivo que figura en tu resumen.")
        return out, notas, tipo_cambio_texto(texto)
    # sin el formato "una tabla por tipo de activo": se prueba con las filas en columnas (separadas por 2+ espacios) del PDF
    try:
        from pypdf import PdfReader
        filas = []
        for pg in PdfReader(io.BytesIO(datos)).pages:
            for l in (pg.extract_text(extraction_mode="layout") or "").splitlines():
                celdas = [c.strip() for c in re.split(r"\s{2,}", l.strip()) if c.strip()]
                if len(celdas) >= 2:
                    filas.append(celdas)
        pos, notas = leer_tabla_info(filas)
    except Exception:  # noqa: BLE001
        pos, notas = [], []
    return pos, notas, tipo_cambio_texto(texto)



def rentabilidad_anual(aportado, final, anios, retirado=0):
    """Rentabilidad anualizada ESTIMADA de una cartera cuando no se conocen las fechas exactas de los aportes.
    Devuelve {'total': ganancia % sobre lo aportado, 'anual_inicio': anual si todo se aportó al principio, 'anual_parejo': anual si se aportó en cuotas iguales, una por mes}.
    Si se aportó de a poco, el dinero estuvo menos tiempo invertido y la tasa verdadera es mayor que la de 'todo al principio' (cuando hubo ganancia): por eso se muestran las dos.
    v1.4.4: `retirado` es lo que el inversor sacó en total; se cuenta como si lo hubiera sacado hoy (capital final + retirado).
    None si los datos no sirven (aportes o capital <= 0, o menos de un mes)."""
    try:
        a, f, y = float(aportado), float(final), float(anios)
        ret = float(retirado or 0)
    except (TypeError, ValueError):
        return None
    if a <= 0 or f <= 0 or ret < 0 or y < 1 / 12:
        return None
    f = f + ret
    r0 = (f / a) ** (1 / y) - 1
    n = max(1, int(round(y * 12)))
    c = a / n

    def valor_final(r):
        return sum(c * (1 + r) ** (y - i / 12) for i in range(n))
    lo, hi = -0.95, 20.0
    if valor_final(lo) > f or valor_final(hi) < f:
        r1 = None
    else:
        for _ in range(200):
            mid = (lo + hi) / 2
            if valor_final(mid) < f:
                lo = mid
            else:
                hi = mid
        r1 = (lo + hi) / 2
    return {"total": (f / a - 1) * 100, "anual_inicio": r0 * 100, "anual_parejo": r1 * 100 if r1 is not None else None, "anios": y}


def duracion_txt(dias):
    """Cuánto tiempo pasó, en palabras: '5 días', '3 semanas y 2 días', '4 meses y 12 días', '1 año y 3 meses', '3 años'."""
    d = int(max(0, round(dias)))

    def u(n, uno, varios):
        return f"{n} {uno if n == 1 else varios}"
    if d < 14:
        return u(d, "día", "días")
    if d < 60:
        sem, rest = divmod(d, 7)
        return u(sem, "semana", "semanas") + (f" y {u(rest, 'día', 'días')}" if rest else "")
    if d < 365:
        mes = int(d / 30.4375)
        rest = int(round(d - mes * 30.4375))
        if rest >= 30:
            mes, rest = mes + 1, max(0, rest - 30)
        return u(mes, "mes", "meses") + (f" y {u(rest, 'día', 'días')}" if rest > 0 else "")
    anios = int(d / 365.25)
    mes = int(round((d - anios * 365.25) / 30.4375))
    if mes >= 12:
        anios, mes = anios + 1, 0
    return u(anios, "año", "años") + (f" y {u(mes, 'mes', 'meses')}" if mes else "")


def rentabilidad_con_fechas(movimientos, final, hoy):
    """Rentabilidad con las fechas EXACTAS de cada aporte y retiro (v1.4.4).
    movimientos: [(fecha, monto)], monto > 0 = aporte, monto < 0 = retiro. final: lo que vale la cartera hoy (misma moneda). hoy: fecha de hoy.
    Devuelve un dict {aportado, retirado, final, ganancia, total_pct (ganancia sobre lo aportado), dias, periodo_pct (rendimiento del período, método Dietz modificado:
    ganancia / dinero medio invertido, sirve también para períodos cortos), anual (% por año con TIR por fechas; None si pasó menos de 1 año o no converge)}
    o {"error": "texto"} si los datos no sirven."""
    try:
        movs = sorted(((m[0], float(m[1])) for m in (movimientos or []) if m and m[0] is not None and m[1] not in (None, 0)), key=lambda x: x[0])
        fin = float(final)
    except (TypeError, ValueError):
        return {"error": "Revisá los montos: tienen que ser números."}
    if not movs:
        return {"error": "Cargá al menos un aporte con su fecha."}
    if fin < 0:
        return {"error": "El capital final no puede ser negativo."}
    if any(f > hoy for f, _ in movs):
        return {"error": "Hay una fecha posterior a hoy: revisá la tabla."}
    if movs[0][1] < 0:
        return {"error": "El primer movimiento tiene que ser un aporte (no se puede retirar antes de haber puesto plata)."}
    aportado = sum(m for _, m in movs if m > 0)
    retirado = -sum(m for _, m in movs if m < 0)
    f0 = movs[0][0]
    dias = (hoy - f0).days
    if dias < 1:
        return {"error": "Para calcular necesito que el primer aporte sea de ayer o antes."}
    ganancia = fin + retirado - aportado
    ponderado = sum(m * (dias - (f - f0).days) / dias for f, m in movs)       # dinero medio invertido durante el período
    if ponderado <= 0:
        return {"error": "Con esos retiros no hay dinero invertido para medir el rendimiento: revisá la tabla."}
    out = {"aportado": aportado, "retirado": retirado, "final": fin, "ganancia": ganancia, "total_pct": ganancia / aportado * 100,
           "dias": dias, "periodo_pct": ganancia / ponderado * 100, "anual": None}
    if dias >= 365:
        taus = [((hoy - f).days / 365.0, m) for f, m in movs]

        def valor(r):
            return sum(m * (1 + r) ** t for t, m in taus)
        lo, hi = -0.9999, 50.0
        if (valor(lo) - fin) * (valor(hi) - fin) < 0:
            for _ in range(300):
                mid = (lo + hi) / 2
                if (valor(lo) - fin) * (valor(mid) - fin) <= 0:
                    hi = mid
                else:
                    lo = mid
            out["anual"] = (lo + hi) / 2 * 100
    return out


def plantilla_excel():
    """Bytes de un .xlsx de ejemplo (Ticker, Monto, Tipo)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "Cartera"
    ws.append(["Ticker", "Monto", "Moneda (opcional)", "Tipo (opcional)", "País (opcional)"])
    for r in (("AAPL", 1500, "USD", "", ""), ("KO", 800, "USD", "", ""), ("SPY", 3000, "USD", "", ""), ("AL30", 2000000, "ARS", "Renta fija soberana", "Argentina"),
              ("ON YPF", 1000, "USD", "Renta fija corporativa", "Argentina"), ("Bono del Tesoro EE.UU.", 1000, "USD", "Renta fija soberana", "Estados Unidos"),
              ("GLD", 500, "USD", "Oro", ""), ("BTC", 300, "USD", "Cripto", ""), ("Caución", 500000, "ARS", "Efectivo", "Argentina")):
        ws.append(list(r))
    ws.append([])
    ws.append(["Monto: el valor actual de cada tenencia. Moneda: USD o ARS (si la dejás vacía se usa la que elijas en la página); todo se pasa a dólares automáticamente con el dólar CCL. "
               "Tipo y País: solo hacen falta para lo que no es un CEDEAR, una empresa o un ETF de la lista (bonos, obligaciones negociables, fondos, efectivo)."])
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 26
    ws.column_dimensions["E"].width = 18
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# --- clasificacion ----------------------------------------------------------------------------------------------------------------

def clase_de_tipo(tipo):
    """Clase ('rf', 'rv', 'oro', 'cripto', 'efectivo') a partir de lo que escribió la persona en 'Tipo' (o lo que trae el Excel del broker); None si no se entiende."""
    t = norm(tipo)
    if not t:
        return None
    if any(k in t for k in ("cripto", "bitcoin", "ether", "btc", "eth")):
        return "cripto"
    if re.search(r"\b(oro|gold)\b", t):
        return "oro"
    if any(k in t for k in ("efectivo", "cash", "liquidez", "plazo fijo", "money market", "caucion", "cuenta remunerada", "cuentas remuneradas", "billetera")):
        return "efectivo"
    if (any(k in t for k in ("renta fija", "bono", "sobera", "corpor", "obligacion", "letra", "lecap", "boncap", "boncer", "lecer", "tesoro", "treasury", "titulo publico",
                             "titulos publicos", "dolar linked", "dollar linked", "bonar"))
            or re.search(r"\b(rf|on|ons|cer)\b", t)):
        return "rf"
    if any(k in t for k in ("accion", "cedear", "etf", "renta variable")) or re.search(r"\brv\b", t):
        return "rv"
    if re.search(r"\b(dolar|dolares|peso|pesos|caja)\b", t):
        return "efectivo"
    # sectores y rubros de renta variable (planillas que traen una columna "Sector": Technology, Consumer Def, Energy, Healthcare, REIT...)
    if (re.search(r"\b(technology|tecnologia|healthcare|health care|salud|financial|financials|financiero|financieras|utilities|utility|energy|energia|industrial|industrials|industrial goods|"
                  r"communication|communications|comunicacion|comunicaciones|telecom|telecomunicaciones|consumer|consumo|basic materials|materials|materiales|reit|reits|real estate|inmobiliario|"
                  r"mlp|mlps|divis|dividend|dividendos|emergentes|acciones)\b", t)):
        return "rv"
    return None          # por ejemplo "FCI" a secas: depende de en que invierta, asi que se pide aclararlo


# Renta fija argentina por formato de ticker (BYMA). No es una lista completa: lo que no se reconoce se pide en la columna Tipo.
_RF_AR = (
    r"^(AL|GD|AE|GE)\d{2}[DC]?$",                     # Bonares y Globales: AL29, AL30, AL35, AE38, AL41, GD29, GD30, GD35, GD38, GD41, GD46 (y sus versiones D / C); GE = Globales en euros (v1.5.107)
    r"^[ST]\d{1,2}[A-Z]\d[DC]?$",                     # Letras y Bonos capitalizables (LECAP / BONCAP): S31G6, S30S6, T15E7...
    r"^X\d{2}[A-Z]\d$",                               # Letras ajustadas por CER (LECER)
    r"^TZX[A-Z0-9]{2,3}[DC]?$", r"^TX\d{2}[DC]?$",      # Bonos ajustados por CER (Boncer): TZX26, TZXD6, TX26, TX28
    r"^TZV[A-Z0-9]{2,3}[DC]?$", r"^TM[A-Z]{2}\d[DC]?$",  # v1.5.98: dólar linked cupón cero (TZV27) y duales TAMAR / dólar linked (TMVE8)
    r"^(DICP|PARP|CUAP|DIP0|PAP0|CUAP)[DC]?$",          # Discount, Par y Cuasipar
    r"^TT[A-Z]\d{2}[DC]?$", r"^TV\d{2}[DC]?$", r"^TY\d{2}P$",   # Duales, dolar linked y Bonte
    r"^AO\d{2}[DC]?$",                                # Bonos del Tesoro Nacional en dólares (AO27, AO28)
    r"^BPO[A-Z]\d[DC]?$", r"^CO\d{2}[DC]?$",           # BOPREAL del BCRA (BPOA7...) y Córdoba (CO26...)
    # v1.5.107: del «Informe diario de renta fija» de Inviu (15/05/2025)
    r"^BP([A-D][78]|J5|Y6)[DC]$", r"^BP(J25|Y26)$",        # BOPREAL en dólares (BPA7D…BPD7D, BPJ5D, BPY6D) y series 2 y 3
    r"^TO\d{2}[DC]?$", r"^D\d{2}[A-Z]\d[DC]?$",         # Bonte tasa fija (TO26) y letras dólar linked (D16E6)
    r"^(BA|CH|COR|ERF|JUS|NDT|PMM|PUL|RND|SA|SF|TFU)\d{2}[DC]?$",   # provincias y ciudades: CABA (BA27), Chaco (CH24D), Ciudad de Córdoba (COR27), Entre Ríos (ERF25), Jujuy (JUS22), Neuquén (NDT25), Mendoza (PMM29), Chubut (PUL26), Río Negro (RND25), Salta (SA24D), Santa Fe (SF27D), Tierra del Fuego (TFU27)
)
# Acciones argentinas mas comunes (panel lider y algunas del general) -> sector de la app, para poder evaluar la diversificacion. Pais: Argentina.
ACCIONES_AR = {"GGAL": "Bancos y seguros", "BMA": "Bancos y seguros", "BBAR": "Bancos y seguros", "SUPV": "Bancos y seguros", "BYMA": "Bancos y seguros",
               "YPFD": "Energía", "TGSU2": "Energía", "TGNO4": "Energía", "PAMP": "Utilities", "CEPU": "Utilities", "EDN": "Utilities", "TRAN": "Utilities",
               "ALUA": "Materiales Básicos", "TXAR": "Materiales Básicos", "LOMA": "Materiales Básicos", "TECO2": "Telecomunicaciones", "IRSA": "REITs", "ECOG": "Utilities",
               "CRES": "Industria", "COME": None, "VALO": None, "MIRG": None, "AGRO": None, "CVH": None, "HARG": None, "METR": None, "BHIP": None}


_RF_TABLA = None


def rf_tabla():
    """v1.5.109: lista de ONs y bonos argentinos que pasó Guille (Club FCI, 06/12/2026) en data/rf_argentina.json:
    ticker → tipo (on / soberano / bcra / provincial), vencimiento y, en las ONs, emisor y sector GICS (None = a decidir por Guille)."""
    global _RF_TABLA
    if _RF_TABLA is None:
        import json
        import os
        try:
            ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "rf_argentina.json")
            _RF_TABLA = json.load(open(ruta, encoding="utf-8")).get("bonos") or {}
        except Exception:
            _RF_TABLA = {}
    return _RF_TABLA


def _de_tabla(ticker):
    return rf_tabla().get(clave_tk(re.sub(r"\.BA$", "", str(ticker or "").strip(), flags=re.I)))


def vence_tabla(ticker):
    """v1.5.109: fecha de vencimiento (aaaa-mm-dd) según la lista de Guille, o None."""
    r = _de_tabla(ticker)
    return r.get("vence") if r else None


def _es_rf_ar(tk):
    r = rf_tabla().get(tk)
    if r:      # v1.5.109: manda la lista (una ON no es bono soberano aunque su ticker se parezca)
        return r.get("tipo") != "on"
    return any(re.match(p, tk) for p in _RF_AR)


# Tickers con que los brokers argentinos nombran CEDEARs que en la app figuran con otro símbolo (DISN = DIS, BRKB = BRK-B…; sale de data/cedears.csv) + algunos alias a mano.
# 25/12/2026 (error corregido): de las brasileñas con dos tickers solo se reconocía PETR3; VALE3, ITUB3, ABEV3… quedaban sin sector ni país (data/gemelos.py)
_ALIAS_BYMA = {_loc: _adr for _adr, (_loc, _m) in GEMELOS.items()}
# Empresas con CEDEAR/acción que no están en la lista de la app: sector (GICS de la app) y país, para poder ubicarlas igual.
_EXTRA_EMPRESAS = {"VIST": ("Energía", "Argentina"), "B": ("Materiales Básicos", "Canadá")}


def _alias_tk(tk, empresas):
    if tk in empresas:
        return tk
    if tk in _ALIAS_BYMA and _ALIAS_BYMA[tk] in empresas:
        return _ALIAS_BYMA[tk]
    try:
        from data import cedears as _CE
        for t, d in _CE.cargar().items():
            if clave_tk(d.get("simbolo")) == tk and clave_tk(t) in empresas:
                return clave_tk(t)
    except Exception:  # noqa: BLE001
        pass
    return tk


def clasificar(pos, empresas, etfs):
    """Agrega a la posicion: 'clase' (o None), 'fuente' ('empresa' | 'etf' | 'tipo' | 'regla'), 'info' (datos de la empresa si es una de la lista).
    `empresas`: {CLAVE_TICKER: {nombre, sector, pais, categoria}}; `etfs`: {CLAVE_TICKER: {categoria, ...}}."""
    crudo = re.sub(r"\.BA$", "", str(pos["ticker"]).strip(), flags=re.I)
    tk = _alias_tk(clave_tk(crudo), empresas)
    pos = dict(pos)
    m_suf = re.fullmatch(r"(.+)\.[EDC]", crudo.upper())
    if tk not in empresas and tk not in etfs and m_suf:
        # v1.5.106: especie en dólares con sufijo (Balanz: «SCHD.E»). Solo se quita si sin el sufijo es una empresa o un ETF conocido
        # (así «BA.C» sigue siendo Bank of America y no Boeing)
        base = _alias_tk(clave_tk(m_suf.group(1)), empresas)
        if base in empresas or base in etfs:
            tk, pos["ticker"] = base, m_suf.group(1)
    pos["clase"], pos["fuente"], pos["info"] = None, None, None
    por_tipo = clase_de_tipo(pos.get("tipo"))
    nom = norm(pos["ticker"])
    if tk in empresas and por_tipo in (None, "rv"):
        info = empresas[tk]
        if tk in _EXTRA_EMPRESAS:       # v1.5.70: Vista Energy tiene sede legal en México (Yahoo) pero su negocio está en Argentina (Vaca Muerta)
            info = dict(info, pais=_EXTRA_EMPRESAS[tk][1])
        pos.update(clase="rv", fuente="empresa", info=info, ticker=str(pos["ticker"]).upper())
    elif tk in etfs and por_tipo in (None, "rv", "oro", "cripto"):
        cat = norm(etfs[tk].get("categoria"))
        clase = "oro" if tk in ("GLD", "IAU", "GLDM") else "cripto" if "cripto" in cat else "otros" if "materias primas" in cat else "rv"
        pos.update(clase=clase, fuente="etf", ticker=str(pos["ticker"]).upper())
    elif tk in ACCIONES_AR and por_tipo in (None, "rv"):
        pos.update(clase="rv", fuente="empresa", info={"nombre": tk, "sector": ACCIONES_AR[tk], "pais": "Argentina", "categoria": None}, ticker=str(pos["ticker"]).upper())
    elif tk in _EXTRA_EMPRESAS and por_tipo in (None, "rv"):
        sct, pa = _EXTRA_EMPRESAS[tk]
        pos.update(clase="rv", fuente="empresa", info={"nombre": tk, "sector": sct, "pais": pa, "categoria": None}, ticker=str(pos["ticker"]).upper())
    elif por_tipo:
        pos.update(clase=por_tipo, fuente="tipo")
    elif _es_rf_ar(tk) or tk in rf_tabla():      # v1.5.109: también las ONs de la lista de Guille
        pos.update(clase="rf", fuente="regla")
    elif (" " in nom or len(nom) >= 5 or nom in ("oro", "cash", "on")) and clase_de_tipo(pos["ticker"]):      # el nombre mismo lo dice: "Dólares", "ON YPF", "Bono AL30", "Plazo fijo", "Caución"
        pos.update(clase=clase_de_tipo(pos["ticker"]), fuente="tipo")
    elif tk in ("BTC", "ETH", "BTCUSD", "ETHUSD", "BITCOIN", "ETHEREUM"):
        pos.update(clase="cripto", fuente="regla")
    return pos


def region(pais):
    """v1.5.92 (Guille, 30/11/2026): Argentina va aparte («argentina»): MSCI la clasifica como mercado aislado (Standalone), no como emergente.
    Para comparar con la cartera teórica suma dentro del 20% «Internacional no USA» (junto con otros desarrollados)."""
    p = norm(pais)
    if p in ("argentina", "arg", "ar"):
        return "argentina"
    if p in ("global", "mundial", "mundo", "internacional", "world"):
        return "global"
    if p in ("emergentes", "emergente", "mercados emergentes", "latam", "latinoamerica", "america latina"):
        return "emergentes"
    return "usa" if p in _USA else "emergentes" if p in _EMERGENTES else "desarrollados" if p else None


def valoracion(categoria):
    c = str(categoria or "").upper()
    return "infravalorada" if "INFRAVALORADA" in c else "sobrevalorada" if "SOBREVALORADA" in c else "bien valuada" if "BIEN VALUADA" in c else None


# --- analisis ---------------------------------------------------------------------------------------------------------------------

EMP_MIN, EMP_MAX = 20, 30          # guía de cantidad de empresas individuales (pedido de Guille 01/11/2026)
RV_POSICIONES_MAX = 40             # v1.5.107 (Guille): con más empresas + ETFs de Renta Variable que esto, aviso de atomización
NOM_SUPER = {"ciclico": "cíclicas", "sensible": "sensibles", "defensivo": "defensivas"}
PESO_MIN, PESO_MAX = 2.0, 5.0      # ideal de diversificación (no es una regla obligatoria): cada empresa (acción o CEDEAR) entre 2% y 5% de la Renta Variable (v1.5.70); los ETFs no entran
BETA_ALTO, BETA_BAJO = 1.05, 0.95      # v1.5.93 (Guille: «corte más o menos 1»): por encima, más volátil que el mercado; por debajo, menos volátil; en el medio, en línea
BETA_TXT_PERFIL = {      # v1.5.93: textos de Guille (beta mayor a 1), aprobados el 01/12/2026
    "conserv": "Por definición, tu perfil de riesgo busca menos sobresaltos. Por eso sería prudente darle más lugar a empresas o ETFs más estables para que el Beta de tu cartera sea menor a 1.",
    "moder": "Según tu perfil de riesgo, tu cartera debería buscar equilibrio entre crecimiento y estabilidad. Por eso sumar algunas empresas o ETFs más estables con Beta menor a 1 puede ayudar.",
    "agres": "Si bien la naturaleza de tu perfil de riesgo permite más volatilidad, no deberías perder de vista la estabilidad. Por eso tener en cuenta empresas o ETFs con Beta menor a 1 puede ayudar.",
}
ARG_RF_MAX = 20.0     # 07/12/2026 (Guille): % de la Renta Fija en Argentina a partir del cual sale el ajuste de bonos con grado de inversión
GEO_OTROS_DES_MIN = 5                       # v1.5.147 (Guille, 29/12/2026): menos de 5% en otros desarrollados = «bien encaminada», no «muy bien equilibrada»
ARG_RV_MAX = 20.0     # 07/12/2026 (Guille): % de la Renta Variable en acciones argentinas a partir del cual sale el ajuste de Argentina
UMBRAL = 5.0          # puntos de diferencia a partir de los cuales se avisa (la devolución es una orientación, no un cálculo fino)
TARJETA = "[[tarjeta:"            # v1.5.95: prefijo de un párrafo que se muestra como tarjeta («[[tarjeta:oro]]**Oro 3% (GLD).** …»)
TIT_BETA = "Sensibilidad del Portfolio (Beta)"      # v1.5.96 (Guille; antes «Sensibilidad al mercado (beta)»)


LEYENDA_ESTRUCTURA = "Porcentajes sobre lo invertido. No se contempla la liquidez."      # v1.5.98: texto de Guille, debajo del gráfico de Estructura


def leyenda_estructura(res):
    """v1.5.98: la aclaración va solo cuando hay liquidez y la torta no la incluye (en 70+ la liquidez es parte de la cartera de referencia)."""
    return LEYENDA_ESTRUCTURA if res and not res.get("efectivo_propio") and (res.get("liquidez") or 0) >= 0.05 else ""


def tarjeta(x):
    """«[[tarjeta:oro]]**Oro 3%.** texto» -> ("oro", "**Oro 3%.** texto"); cualquier otro párrafo -> None."""
    m = re.match(r"^\[\[tarjeta:(\w+)\]\](.*)$", str(x or ""), re.S)
    return (m.group(1), m.group(2)) if m else None

GEO_CLAVES = ("usa", "desarrollados", "argentina", "emergentes", "fuera_sd", "global")
NOM_GEO = {"usa": "Estados Unidos (USA)", "desarrollados": "Desarrollados No USA",      # v1.5.95 (Guille)
            "argentina": "Argentina", "emergentes": "Emergentes", "fuera_sd": "Fuera de EE.UU. (sin detalle)",
           "global": "Global (mezcla)", "sin": "Sin ubicar"}
_CAT_ETF_GEO = {"usa": "usa", "usa segun sectores": "usa", "internacionales no usa": "fuera_sd", "internacionales con usa": "global"}


def _geo_rf(p):
    """Bucket geográfico de una posición de renta fija que no es ETF: bonos y ONs argentinos -> argentina (v1.5.92); Tesoro de EE.UU. -> usa; Bund o Gilt -> desarrollados; el resto, sin ubicar."""
    sub = subtipo_rf(p["ticker"], p.get("tipo"))
    if sub in ("ar", "on"):
        return "argentina"
    if sub == "ext":
        t = norm(f"{p['ticker']} {p.get('tipo') or ''}")
        return "desarrollados" if re.search(r"\b(bund|bunds|gilt|europa|europeo)\b", t) else "usa"
    return None


# v1.5.62: ETFs de «Internacionales no USA» que no son de un solo país pero sí de una región conocida (antes caían en «fuera de EE.UU., sin detalle»).
_REGION_ETF = {"EEM": "emergentes", "IEMG": "emergentes", "VWO": "emergentes", "ILF": "emergentes",
               "VEA": "desarrollados", "EFA": "desarrollados", "IEUR": "desarrollados", "EZU": "desarrollados", "BBAX": "desarrollados"}


def _geo_de(p, etfs):
    """Bucket geográfico de una posición de renta variable: 'usa' | 'desarrollados' | 'emergentes' | 'fuera_sd' (fuera de EE.UU., sin detalle) | 'global' (mezcla) | None."""
    if p["fuente"] == "empresa":
        return region(p["info"].get("pais"))
    if p["fuente"] == "etf":
        e = etfs.get(clave_tk(p["ticker"])) or {}
        if clave_tk(p["ticker"]) in _REGION_ETF:
            return _REGION_ETF[clave_tk(p["ticker"])]
        return region(e.get("pais")) if e.get("pais") else _CAT_ETF_GEO.get(norm(e.get("categoria")))
    return None


TENENCIAS_MIN = 25.0      # % del ETF que tienen que cubrir las tenencias con país conocido para repartirlo por países…
TENENCIAS_FRAC = 0.5      # …y al menos la mitad de las tenencias que informa Yahoo
# Sufijo de la bolsa en el símbolo de Yahoo -> región (la bolsa dice el país: .TO Toronto, .AX Australia, .SS Shanghái…). Clasificación MSCI: Corea, Taiwán, Polonia, Brasil, Sudáfrica y China, emergentes.
_SUFIJO_REGION = {"TO": "desarrollados", "V": "desarrollados", "AX": "desarrollados", "L": "desarrollados", "MC": "desarrollados", "T": "desarrollados", "CO": "desarrollados",
                  "ST": "desarrollados", "PA": "desarrollados", "DE": "desarrollados", "AS": "desarrollados", "SW": "desarrollados", "MI": "desarrollados", "HE": "desarrollados",
                  "OL": "desarrollados", "BR": "desarrollados", "IR": "desarrollados", "SS": "emergentes", "SZ": "emergentes", "HK": "emergentes", "SA": "emergentes",
                  "JO": "emergentes", "KS": "emergentes", "KQ": "emergentes", "TW": "emergentes", "TWO": "emergentes", "WA": "emergentes", "MX": "emergentes", "BO": "emergentes",
                  "NS": "emergentes", "BA": "argentina"}


def _geo_tenencias(e, empresas):
    """v1.5.92: ETF sin región (Temáticos, Minería…: SMH, CIBR, GDX…) -> {bucket: fracción} según el país de sus principales tenencias (las 10 que da Yahoo,
    data/etfs_yahoo.json): país de la empresa en la app o, si no está, la bolsa del símbolo (.TO, .AX…). Lo que no se conoce se reparte en proporción.
    None si no hay tenencias suficientes."""
    hs = (e or {}).get("holdings") or []
    rep, cub, lst = {}, 0.0, 0.0
    for h in hs:
        sim = str(h.get("simbolo") or "").upper()
        v = _flt(h.get("pct")) or 0.0
        lst += max(v, 0.0)
        info = (empresas or {}).get(clave_tk(sim))
        g = region(info.get("pais")) if info else (_SUFIJO_REGION.get(sim.rsplit(".", 1)[1]) if "." in sim else None)
        if g and v > 0:
            rep[g] = rep.get(g, 0.0) + v
            cub += v
    if cub < TENENCIAS_MIN or not lst or cub / lst < TENENCIAS_FRAC:
        return None
    return {g: v / cub for g, v in rep.items()}


# v1.5.107 (Guille): ETFs que no son CEDEAR ni van en la tabla de ETFs, pero que la evaluación de carteras tiene que reconocer como ETF
# (se compran directo en el exterior o por la mesa del broker). Amplios: no se abren por sector.
ETFS_EVALUACION = {"SCHD": {"ticker": "SCHD", "nombre": "Schwab U.S. Dividend Equity ETF", "categoria": "USA", "pais": "Estados Unidos",
                            "descripcion": "Empresas de Estados Unidos que pagan dividendos."}}


def etfs_con_yahoo(etfs, ruta=None):
    """v1.5.92: suma a cada ETF (data/etfs.csv) el beta y las principales tenencias de data/etfs_yahoo.json (los baja bajar_etfs_yahoo.bat),
    para el beta de la cartera y para ubicar por país los ETFs temáticos. No pisa lo que ya trae el ETF.
    v1.5.107: suma también los ETFs que solo reconoce la evaluación (ETFS_EVALUACION)."""
    import json
    import os
    etfs = dict(etfs or {})
    for k, e in ETFS_EVALUACION.items():
        etfs.setdefault(k, dict(e))
    ruta = ruta or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "etfs_yahoo.json")
    try:
        with open(ruta, encoding="utf-8") as fh:
            yh = (json.load(fh) or {}).get("datos") or {}
    except Exception:  # noqa: BLE001
        return etfs
    out = {}
    for k, e in (etfs or {}).items():
        y = yh.get(k) or yh.get(str(e.get("ticker") or "").upper()) or {}
        e = dict(e)
        if e.get("beta") is None and _flt(y.get("beta")) is not None:
            e["beta"] = _flt(y.get("beta"))
        if not e.get("holdings") and y.get("holdings"):
            e["holdings"] = y["holdings"]
        if not e.get("sectores") and y.get("sectores"):
            e["sectores"] = y["sectores"]
        out[k] = e
    return out


# --- porcentajes para mostrar (v1.5.92): el mismo número en el gráfico, en la lista y en el texto ---------------------------------------------

# v1.5.111 (Guille, 07/12/2026): ETFs de mercado amplio que se nombran en la frase de exposición indirecta a los sectores que faltan
# (como SPY, IEUR, VEA, QQQ, RSP, SPHQ, DIA y EEM). Temáticos, minería, apalancados, etc.: pendiente de decisión de Guille, no se nombran.
CATEGORIAS_MERCADO = {"usa", "internacionales no usa", "internacionales con usa"}
# v1.5.112 (Guille, 07/12/2026, opción B): temáticos y de minería se nombran solo si su composición (Yahoo) tiene el sector que falta, diciendo a cuál expone.
# Los apalancados no van (Guille, 07/12/2026).
CATEGORIAS_TEMATICAS = {"tematicos", "mineria"}


def sectores_de_etf(tk, etfs):
    """v1.5.112: sectores GICS (de la app) con peso mayor a 0 en la composición del ETF según Yahoo (etfs_yahoo.json)."""
    out = set()
    for x in (etfs.get(clave_tk(tk)) or {}).get("sectores") or []:
        g = _SECTOR_YAHOO.get(str(x.get("nombre") or ""))
        try:
            if g and float(x.get("pct") or 0) > 0:
                out.add(g)
        except (TypeError, ValueError):
            pass
    return out


# v1.5.110 (Guille, 07/12/2026): cómo figuran en la tabla del paso 3 los ETFs de países desarrollados (todos cuentan como Desarrollados No USA)
ZONA_ETF = {"VEA": "Desarrollados No USA", "IEUR": "Europa", "EFA": "Desarrollados No USA No Canadá", "EZU": "Europa",
            "BBAX": "Desarrollados Asia Pacífico No Japón"}


def pct_txt(v):
    """v1.5.110 (Guille, 07/12/2026: «un decimal en todo»): siempre con un decimal y coma, «34,2%», «0,3%»; así las partes de una tarjeta o torta suman 100,0%."""
    v = float(v or 0)
    return f"{v:.1f}".replace(".", ",") + "%"


def repartir(valores):
    """{clave: %} -> {clave: % para mostrar} con un decimal que suman exactamente 100,0 (método del mayor resto en décimas), así la lista no da 99,7% ni 100,1%.
    v1.5.110 (Guille: «un decimal en todo»): lo que existe nunca figura 0,0% (mínimo 0,1%, que se descuenta de la parte más grande)."""
    vals = {k: max(float(v or 0), 0.0) for k, v in valores.items()}
    tot = sum(vals.values())
    if tot <= 0:
        return {k: 0.0 for k in vals}
    dec = {k: v / tot * 1000 for k, v in vals.items()}          # en décimas de punto
    base = {k: int(v) for k, v in dec.items()}
    falta = 1000 - sum(base.values())
    for k in sorted(dec, key=lambda k: -(dec[k] - int(dec[k])))[:max(falta, 0)]:
        base[k] += 1
    for k in dec:
        if dec[k] > 0 and base[k] == 0:
            base[k] = 1
            base[max(base, key=base.get)] -= 1
    return {k: v / 10 for k, v in base.items()}


# Aviso legal de la devolución de cartera (texto de Guille, 01/11/2026). Va en pantalla y en el PDF, y NO se agrega el aviso largo del sitio.
# v1.5.70 (auditoría, aprobado por Guille): aviso corto al principio de la evaluación (pantalla y PDF), además del aviso legal del final
AVISO_INICIO = ("Esta evaluación es educativa y automática: compara tu cartera con una cartera de referencia para tu edad y tu perfil. "
                "No es una recomendación personalizada de inversión. "
                # v1.5.93 (idea de Guille, 01/12/2026)
                "La intención no es que cambies tus tenencias si tenés motivos para tenerlas, sino ayudarte a tomar conciencia de cómo está armado hoy tu portfolio.")

AVISO_CARTERA = (
    "Recordá que tenés absoluta responsabilidad de tus operaciones. Por lo tanto, hacé tus propios análisis y definí si las ideas descriptas en esta devolución son adecuadas para tus objetivos individuales. "
    "Finanzas para Médicos se deslinda de cualquier responsabilidad por las acciones que puedan derivar de la mala interpretación del material precedente. "
    "Esta evaluación es automática y puede cometer errores o no contemplar algún dato de tu cartera. Este informe es de carácter personal, no queda guardado y no podemos usarlo como parte de nuestras actividades. "
    "Si tenés dudas o querés una devolución personalizada, podés contactarnos por nuestras vías de comunicación.",
)


def _flt(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def subtipo_rf(ticker, tipo=""):
    """'ar' (soberano o letra argentina), 'on' (obligación negociable / corporativo), 'ext' (Tesoro de EE.UU. o Europa) u 'otros'. Solo por el nombre o el tipo: no se opina sobre la calidad del emisor."""
    tk = clave_tk(re.sub(r"\.BA$", "", str(ticker or "").strip(), flags=re.I))
    t = norm(f"{ticker} {tipo or ''}")
    if re.search(r"\b(treasury|treasuries|t bill|tbill|bund|bunds|gilt)\b", t) or "tesoro de ee" in t or "tesoro de estados" in t or "tesoro estadounidense" in t:
        return "ext"
    if (rf_tabla().get(tk) or {}).get("tipo") == "on":      # v1.5.109
        return "on"
    if _es_rf_ar(tk) or "sobera" in t or re.search(r"\b(bonar|bonares|global|globales|letra|letras|lecap|boncap|lecer|boncer|bopreal|tesoro nacional|bono argentino)\b", t):
        return "ar"
    if "corpor" in t or "obligacion" in t or "negociable" in t or re.search(r"\b(on|ons)\b", t):
        return "on"
    return "otros"


def fusionar(posiciones):
    """Suma las posiciones repetidas (el mismo activo en dos brokers o dos archivos). Devuelve (posiciones, cantidad de repetidas que se unieron)."""
    agr, orden, n = {}, [], 0
    for p in posiciones:
        k = (clave_tk(p["ticker"]) or str(p["ticker"]).upper(), p.get("moneda") or "")
        if k in agr:
            agr[k]["monto"] += p["monto"]
            agr[k]["tipo"] = agr[k].get("tipo") or p.get("tipo")
            agr[k]["pais"] = agr[k].get("pais") or p.get("pais")
            n += 1
        else:
            agr[k] = dict(p)
            orden.append(k)
    return [agr[k] for k in orden], n


def resumen_guardable(res, edad, perfil, fecha):
    """Lo mínimo de una evaluación para poder comparar la próxima vez (el inversor lo baja y lo vuelve a subir: no guardamos nada nosotros)."""
    pe = res["peso_inv"]
    g = res.get("geo") or {}
    return {"formato": "evaluacion_cartera_v1", "fecha": str(fecha), "edad": int(edad), "perfil": perfil, "peso": {k: round(v, 1) for k, v in pe.items()},
            "liquidez": round(res.get("liquidez", 0.0), 1), "n_empresas": res.get("n_empresas", 0), "n_posiciones": len(res.get("posiciones", [])),
            "usa_pct": round(g.get("usa", 0.0), 1) if g else None, "defensivo_pct": round((res.get("super") or {}).get("defensivo", 0.0), 1) if res.get("super") else None,
            "desvio": {k: round(v, 1) for k, v in res.get("desvio", {}).items()}}


_MARCA_PDF = "TCRESUMEN1:"


def resumen_para_pdf(res, edad, perfil, fecha):
    """Texto que se guarda adentro del PDF de la evaluación (en sus datos internos, sin que se vea) para poder compararla la próxima vez."""
    import base64
    import json
    return _MARCA_PDF + base64.b64encode(json.dumps(resumen_guardable(res, edad, perfil, fecha), ensure_ascii=False).encode("utf-8")).decode("ascii")


def resumen_de_pdf(datos):
    """Resumen guardado adentro de un PDF de evaluación nuestro, o None si el PDF no es de una evaluación (por ejemplo, el resumen del broker)."""
    import base64
    import json
    try:
        from pypdf import PdfReader
        meta = PdfReader(io.BytesIO(datos)).metadata
        txt = str(getattr(meta, "subject", "") or "")
        if not txt.startswith(_MARCA_PDF):
            return None
        d = json.loads(base64.b64decode(txt[len(_MARCA_PDF):]).decode("utf-8"))
        return d if isinstance(d, dict) else None
    except Exception:  # noqa: BLE001
        return None


def comparar(previa, res):
    """Frases que comparan la evaluación anterior (el archivo que subió el inversor) con la de hoy. [] si el archivo no sirve."""
    if not isinstance(previa, dict) or previa.get("formato") != "evaluacion_cartera_v1" or not isinstance(previa.get("peso"), dict):
        return []
    f = []
    ahora = res["peso_inv"]
    nom = {"rv": "Renta Variable", "rf": "Renta Fija", "oro": "Oro", "cripto": "Criptoactivos", "efectivo": "Liquidez (cuentas remuneradas y cauciones)", "otros": "otras materias primas"}
    cambios = []
    for k in ("rv", "rf", "oro", "cripto", "efectivo", "otros"):
        a, b = _flt(previa["peso"].get(k)) or 0.0, ahora.get(k, 0.0)
        if abs(b - a) >= 2:
            cambios.append(f"{nom[k]} pasó de {pct_txt(a)} a {pct_txt(b)}")
    fp = str(previa.get("fecha", ""))
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", fp)
    fp = f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else (fp or "una fecha que no figura")
    f.append(f"Tu evaluación anterior es del {fp}. " + ("Qué cambió en los grandes grupos: " + "; ".join(cambios) + "." if cambios else "Los grandes grupos casi no cambiaron."))
    dprev = previa.get("desvio") if isinstance(previa.get("desvio"), dict) else {}
    cerca, lejos = [], []
    for k, d in res["desvio"].items():
        dp = _flt(dprev.get(k))
        if dp is None or k not in nom:
            continue
        if abs(d) <= abs(dp) - 2:
            cerca.append(nom[k])
        elif abs(d) >= abs(dp) + 2:
            lejos.append(nom[k])
    if cerca:
        f.append("**Te acercaste a lo que suele ser razonable para tu edad y perfil en:** " + ", ".join(cerca) + ". Se nota el trabajo.")
    if lejos:
        f.append("Te alejaste un poco en: " + ", ".join(lejos) + ". No es bueno ni malo en sí: puede ser una decisión tuya; solo es para que lo tengas presente.")
    ne_p, ne = previa.get("n_empresas"), res.get("n_empresas", 0)
    if isinstance(ne_p, int) and ne_p != ne:
        f.append(f"Cantidad de empresas individuales: antes {ne_p}, ahora {ne}.")
    lp = _flt(previa.get("liquidez"))
    if lp is not None and abs(lp - res.get("liquidez", 0.0)) >= 2:
        f.append(f"Liquidez: antes {pct_txt(lp)}, ahora {pct_txt(res.get('liquidez', 0.0))}.")
    return f


def sector_de_etf(ticker, etfs=None):
    """v1.5.98: sector GICS de un ETF de UN solo sector (XLK → Tecnología); None para los amplios. Usa la tabla SECTOR_ETF y, para otros ETFs de la categoría
    «USA según Sectores», el sector de Yahoo que pese 80% o más."""
    k = clave_tk(ticker)
    if k in SECTOR_ETF:
        return SECTOR_ETF[k]
    e = (etfs or {}).get(k) or {}
    if e.get("categoria") == "USA según Sectores":
        top = max(e.get("sectores") or [], key=lambda x: x.get("pct") or 0, default=None)
        if top and (top.get("pct") or 0) >= 80:
            return _SECTOR_YAHOO.get(top.get("nombre"))
    return None


def emisor_de_on(tk):
    """07/12/2026 («R2»): nombre del emisor de una ON (aunque no tenga sector): primero la lista de Guille, después el código de 2 letras de BYMA. None si no se conoce."""
    t = _de_tabla(tk)
    if t and t.get("tipo") == "on" and t.get("emisor"):
        return t["emisor"]
    em = emisor_on(tk)
    return em[0] if em else None


def emisor_on(ticker):
    """v1.5.98: (emisor, sector GICS) de una ON por las 2 primeras letras del ticker de BYMA; None si el código no está verificado."""
    t = clave_tk(re.sub(r"\.BA$", "", str(ticker or "").strip(), flags=re.I))
    r = rf_tabla().get(t)
    if r:      # v1.5.109: la lista de Guille manda (así AEC3O es AES y no Aeropuertos); sin sector decidido → None
        return (r["emisor"], r["sector"]) if r.get("tipo") == "on" and r.get("sector") else None
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{2}[ODC]", t):
        return EMISOR_ON.get(t[:2])
    return None


RF_LARGO_TXT = ("La mayoría de los componentes de la porción de Renta Fija de tu cartera tiene plazos largos, lo cual hace que su precio suba y baje más "
                "cuando cambian las tasas de interés o la confianza en el país. Si cobrás los bonos al vencimiento, los cambios en el precio no te afectan; "
                "pero si necesitás vender antes, podrías tener que hacerlo a un precio más bajo o más alto del que pagaste.")      # redacción final de Guille (05/12/2026)


# 07/12/2026 (Guille, «M2»): un solo punto en las Conclusiones (antes eran dos seguidos: la observación y el ajuste)
RF_LARGO_AJUSTE = ("Considerar sumar bonos u ONs de plazos más cortos si podrías necesitar parte de ese dinero antes de los vencimientos. "
                   "**Por qué:** la mayor parte de tu Renta Fija es de plazo largo (vencimientos a más de 5 años); si la cobrás al vencimiento no te afecta, "
                   "pero los plazos cortos se mueven menos cuando cambian las tasas o la confianza en el país.")


def rf_largo(res):
    """v1.5.108 (regla de Guille): % de la Renta Fija (bonos de gobierno y corporativos) que vence dentro de más de RF_LARGO_ANIOS años, sobre toda
    la Renta Fija. Solo cuentan como largos los que tienen la fecha de vencimiento registrada (la del resumen del broker); los demás, no."""
    tot = res.get("rf_tot") or 0.0
    if not tot:
        return None
    hoy = res.get("hoy") or datetime.date.today()
    m, tks = 0.0, []
    for tk, vto, monto in res.get("rf_venc") or []:
        try:
            d = datetime.date.fromisoformat(str(vto))
        except ValueError:
            continue
        if (d - hoy).days > RF_LARGO_ANIOS * 365.25:
            m += monto
            tks.append(tk)
    return {"pct": m / tot * 100, "tk": tks}


def vencimiento_de(texto):
    """v1.5.98: fecha de vencimiento (date) que figura en la descripción del broker («15/12/26», «VTO. 31/01/2028», «V30/06/27»); None si no hay una fecha completa."""
    import datetime as _dt
    for d, m, a in re.findall(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})(?!\d)", str(texto or "")):
        a = int(a) + (2000 if len(a) == 2 else 0)
        try:
            return _dt.date(a, int(m), int(d))
        except ValueError:
            continue
    return None


def analizar(posiciones, edad, perfil, empresas, etfs):
    """Resultado con los porcentajes de la cartera, los desvios contra la referencia (interna) y los detalles; None si la edad no es valida o no hay nada para analizar."""
    ref = CM.referencia(edad, perfil)
    if not ref or not posiciones:
        return None
    cl = [clasificar(p, empresas, etfs) for p in posiciones]
    sin = [p for p in cl if not p["clase"]]
    ok = [p for p in cl if p["clase"]]
    total = sum(p["monto"] for p in ok)
    if total <= 0:
        return {"sin_clasificar": sin, "total": 0}
    peso = {k: 0.0 for k in CLASES}
    for p in ok:
        peso[p["clase"]] += p["monto"] / total * 100
    nombre_rango, carts = ref
    sep_efectivo = carts.get("efectivo", 0) > 0          # solo la cartera de 70+ tiene efectivo propio (cuentas remuneradas y cauciones)
    # v1.2.85: el efectivo es LIQUIDEZ, no renta fija: nunca se suma a la renta fija. Cuando la referencia no tiene liquidez propia, lo invertido (renta variable, renta fija,
    # oro y criptoactivos) se compara sobre lo que queda sin la liquidez; la liquidez se evalúa aparte (10 a 15% está bien tolerado).
    liq = peso["efectivo"]
    base = 100.0 if sep_efectivo else max(100.0 - liq, 1.0)
    cmp_real = {k: peso[k] / base * 100 for k in ("rf", "rv", "oro", "cripto")}
    if sep_efectivo:
        cmp_real["efectivo"] = peso["efectivo"]
    desvio = {k: cmp_real[k] - carts.get(k, 0) for k in cmp_real}
    rv = [p for p in ok if p["clase"] == "rv"]
    rv_total = sum(p["monto"] for p in rv)
    emp = [p for p in rv if p["fuente"] == "empresa"]
    geo = {k: 0.0 for k in GEO_CLAVES}
    arg_rf = 0.0      # 07/12/2026 (Guille): Renta Fija argentina, para el ajuste de bonos con grado de inversión
    arg_rv = 0.0      # 07/12/2026 (Guille): acciones argentinas (Renta Variable en la región Argentina), para el ajuste de Argentina
    rf_pos = [p for p in ok if p["clase"] == "rf"]
    rf_total = sum(p["monto"] for p in rf_pos)
    for p in rv + rf_pos:                     # v1.4.6: la geografía contempla renta variable Y renta fija
        if p["fuente"] in ("tipo", "regla") and str(p.get("pais") or "").strip():
            g = region(p["pais"])                 # v1.4.9: el país que la persona puso en la columna «País»
        else:
            g = _geo_de(p, etfs) if (p["clase"] == "rv" or p["fuente"] == "etf") else _geo_rf(p)
        if not g and p["fuente"] == "etf":        # v1.5.92: ETF temático o de minería: se reparte por el país de sus tenencias
            rep = _geo_tenencias(etfs.get(clave_tk(p["ticker"])), empresas)
            if rep:
                for gg, fr in rep.items():
                    geo[gg] += p["monto"] * fr
                continue
        if g:
            geo[g] += p["monto"]
            if g == "argentina" and p["clase"] == "rv":
                arg_rv += p["monto"]
            elif g == "argentina" and p["clase"] == "rf":
                arg_rf += p["monto"]
    geo_tot = sum(geo.values())
    geo_base = rv_total + rf_total
    sup = {"ciclico": 0.0, "sensible": 0.0, "defensivo": 0.0}
    sect, sect_tk, gics = {}, {}, {}
    etf_sec = []
    for p in rv:
        if p["fuente"] == "etf":
            sct = sector_de_etf(p["ticker"], etfs)
            if sct:
                etf_sec.append(dict(p, info={"sector": sct}))
    for p in sorted(emp + etf_sec, key=lambda q: -q["monto"]):
        s = p["info"].get("sector")
        if SUPERSECTOR_DE.get(s):
            sup[SUPERSECTOR_DE[s]] += p["monto"]
            sect[s] = sect.get(s, 0.0) + p["monto"]
            gics[GICS_DE[s]] = gics.get(GICS_DE[s], 0.0) + p["monto"]
            sect_tk.setdefault(s, []).append(str(p["ticker"]))
    st_ = sum(sup.values())
    por_pos = sorted(ok, key=lambda p: -p["monto"])
    # v1.4.5: los grandes grupos SIN la liquidez (la liquidez es optativa y va aparte; solo entra en el 100% cuando la referencia tiene efectivo propio, 70+)
    peso_inv = {k: peso[k] / base * 100 for k in peso if k != "efectivo" or sep_efectivo}
    etf_m = sum(p["monto"] for p in rv if p["fuente"] == "etf")
    rf_det = {}
    for p in ok:
        if p["clase"] == "rf":
            sub = subtipo_rf(p["ticker"], p.get("tipo"))
            rf_det.setdefault(sub, []).append((str(p["ticker"]), p["monto"] / total * 100))
    num_b = den_b = 0.0
    for p in rv:
        b = None
        if p["fuente"] == "empresa":
            # v1.5.92 (Guille, 30/11/2026): las acciones argentinas NO entran al beta (VIST incluida): se mueven por lo que pasa en Argentina, no por el S&P 500,
            # y sus betas (casi cero o negativos) harían ver la cartera más tranquila de lo que es.
            if region((p.get("info") or {}).get("pais")) != "argentina":
                b = _flt((p.get("info") or {}).get("beta"))
        elif p["fuente"] == "etf":
            b = _flt((etfs.get(clave_tk(p["ticker"])) or {}).get("beta"))
        if b is not None and b > 0:
            num_b += b * p["monto"]
            den_b += p["monto"]
    beta = {"valor": num_b / den_b, "cubierto_pct": den_b / rv_total * 100} if den_b and rv_total and den_b / rv_total >= 0.5 else None
    # v1.5.98: ONs por sector del emisor y bonos/ONs con fecha de vencimiento (la lee el resumen del broker)
    on_sec, on_tot = {}, 0.0
    on_em = {}      # 07/12/2026 (Guille, «R2»): ONs por emisor
    rf_venc = []      # v1.5.108
    venc = []
    for p in rf_pos:
        if subtipo_rf(p["ticker"], p.get("tipo")) == "on":
            on_tot += p["monto"]
            em = emisor_on(p["ticker"])
            if em:
                d = on_sec.setdefault(em[1], {"monto": 0.0, "tk": []})
                d["monto"] += p["monto"]
                d["tk"].append(str(p["ticker"]))
            _en = emisor_de_on(p["ticker"])
            if _en:
                d = on_em.setdefault(_en, {"monto": 0.0, "tk": []})
                d["monto"] += p["monto"]
                d["tk"].append(str(p["ticker"]))
        _vto = p.get("vence") or vence_tabla(p["ticker"])      # v1.5.109: si el resumen del broker no trae la fecha, la de la lista de Guille
        if _vto:
            rf_venc.append((str(p["ticker"]), _vto, p["monto"]))      # v1.5.108: para la observación de Renta Fija de plazo largo
            venc.append((str(p["ticker"]), _vto, p["monto"] / total * 100 / base * 100))      # % de lo invertido (misma base que la Estructura)
    return {
        "on_sectores": {k: {"pct": v["monto"] / on_tot * 100, "tk": v["tk"]} for k, v in on_sec.items()} if on_tot else {},
        "on_emisores": {k: {"pct": v["monto"] / on_tot * 100, "tk": list(dict.fromkeys(v["tk"]))} for k, v in on_em.items()} if on_tot else {}, "n_on": sum(1 for p in rf_pos if subtipo_rf(p["ticker"], p.get("tipo")) == "on"),
        "vencimientos": venc, "rf_venc": rf_venc, "rf_tot": sum(p["monto"] for p in rf_pos), "n_etf_sector": len(etf_sec), "etf_amplios": [str(p["ticker"]) for p in rv if p["fuente"] == "etf" and not sector_de_etf(p["ticker"], etfs)],
        "etf_mercado": list(dict.fromkeys(str(p["ticker"]) for p in sorted(rv, key=lambda p: -p["monto"]) if p["fuente"] == "etf" and not sector_de_etf(p["ticker"], etfs)
                                          and norm((etfs.get(clave_tk(p["ticker"])) or {}).get("categoria")) in CATEGORIAS_MERCADO)),
        "etf_apalancados": list(dict.fromkeys(str(p["ticker"]) for p in sorted(rv, key=lambda p: -p["monto"]) if p.get("fuente") == "etf"
                                              and norm((etfs.get(clave_tk(p["ticker"])) or {}).get("categoria")) == "apalancados")),
        "etf_inversos": list(dict.fromkeys(str(p["ticker"]) for p in sorted(rv, key=lambda p: -p["monto"]) if p.get("fuente") == "etf"
                                           and norm((etfs.get(clave_tk(p["ticker"])) or {}).get("categoria")) == "inversos")),
        "etf_volatilidad": list(dict.fromkeys(str(p["ticker"]) for p in sorted(rv, key=lambda p: -p["monto"]) if p.get("fuente") == "etf"
                                              and norm((etfs.get(clave_tk(p["ticker"])) or {}).get("categoria")) == "volatilidad")),
        "etf_tematicos": [(t, sorted(sectores_de_etf(t, etfs))) for t in dict.fromkeys(str(p["ticker"]) for p in sorted(rv, key=lambda p: -p["monto"]) if p["fuente"] == "etf"
                          and not sector_de_etf(p["ticker"], etfs) and norm((etfs.get(clave_tk(p["ticker"])) or {}).get("categoria")) in CATEGORIAS_TEMATICAS)],
        "peso_inv": peso_inv, "etf_rv_pct": (etf_m / rv_total * 100) if rv_total else 0.0, "n_etfs": sum(1 for p in rv if p["fuente"] == "etf"), "rf_det": rf_det, "beta": beta,
        "rango": nombre_rango, "efectivo_propio": sep_efectivo, "liquidez": liq, "total": total, "peso": peso, "desvio": desvio, "rv_total": rv_total, "n_empresas": len(emp),
        "arg_rv_pct": (arg_rv / rv_total * 100) if rv_total else 0.0,
        "arg_rf_pct": (arg_rf / rf_total * 100) if rf_total else 0.0,
        "geo": ({k: v / geo_base * 100 for k, v in geo.items()} if geo_base and geo_tot else None), "geo_ubicado_pct": (geo_tot / geo_base * 100) if geo_base else 0.0,
        "sectores_gics": sorted(((k, v / st_ * 100) for k, v in gics.items()), key=lambda kv: -kv[1]) if st_ else [],
        "super": {k: v / st_ * 100 for k, v in sup.items()} if st_ else None, "sector_ubicado_pct": (st_ / rv_total * 100) if rv_total else 0.0,
        "sectores": sorted(((k, v / st_ * 100) for k, v in sect.items()), key=lambda kv: -kv[1]) if st_ else [],
        "sector_tk": sect_tk,
        "sector_top": (max(sect.items(), key=lambda kv: kv[1])[0], max(sect.values()) / st_ * 100) if sect and st_ else None,
        "liq_rinde": sum(p["monto"] for p in por_pos if p["clase"] == "efectivo" and re.search(r"money market|\bmm\b|caucion|remunerad|\bfci\b|fondo|plazo fijo", norm(f"{p['ticker']} {p.get('tipo') or ''}"))) / total * 100,
        "liq_det": [(str(p["ticker"]).strip() or str(p.get("tipo") or "liquidez"), p["monto"] / total * 100) for p in por_pos if p["clase"] == "efectivo" and p["monto"] > 0],
        "posiciones": [{"ticker": p["ticker"], "pct": p["monto"] / total * 100, "clase": p["clase"], "fuente": p.get("fuente")} for p in por_pos],
        "sin_clasificar": sin, "pct_sin_clasificar": (sum(p["monto"] for p in sin) / (total + sum(p["monto"] for p in sin)) * 100) if sin else 0.0,
    }


NOM_SUP = {"defensivo": "Defensivo", "sensible": "Sensible", "ciclico": "Cíclico"}


def tortas(res):
    """v1.5.92: lo que muestran los gráficos (pantalla y PDF) y lo que cita el texto, con UN solo redondeo: {'clases'|'geo'|'super'|'gics': [(clave, nombre, % para mostrar)]}.
    Cada torta suma exactamente 100 y lo menor de 1% va con un decimal (0,2%)."""
    out = {"clases": [], "geo": [], "super": [], "gics": []}
    if not res or not res.get("total"):
        return out
    pi = res.get("peso_inv") or res["peso"]
    ef = res.get("efectivo_propio")
    ks = [k for k in ("rv", "rf", "efectivo", "oro", "cripto", "otros") if pi.get(k, 0) >= 0.05 and (ef or k != "efectivo")]
    r = repartir({k: pi[k] for k in ks})
    out["clases"] = [(k, CLASES[k], r[k]) for k in ks]
    g = res.get("geo")
    if g:
        vals = {k: g.get(k, 0.0) for k in GEO_CLAVES}
        vals["sin"] = max(0.0, 100 - sum(vals.values()))
        vals = {k: v for k, v in vals.items() if v >= 0.05}
        r = repartir(vals)
        out["geo"] = [(k, NOM_GEO[k], r[k]) for k in vals]
    sp = res.get("super")
    if sp and res.get("sector_ubicado_pct", 100) < SECTOR_MIN_UBICADO:
        sp = None          # v1.5.102 (Guille): con muy poco ubicado por sector, sin tortas de sectores
    if sp:
        r = repartir({k: sp[k] for k in ("defensivo", "sensible", "ciclico")})
        out["super"] = [(k, NOM_SUP[k], r[k]) for k in ("defensivo", "sensible", "ciclico")]
        gi = res.get("sectores_gics") or []
        if gi:
            r = repartir(dict(gi))
            out["gics"] = [(n, n, r[n]) for n, _ in gi]
    return out


def _pts(x):
    return f"{abs(x):.0f}"


LIQ_MIN, LIQ_MAX = 5.0, 15.0      # v1.4.5 (regla de Guille, 01/11/2026): una liquidez de 5 a 15% está perfecta; es optativa y va aparte del 100% invertido
_NOMBRE_CLASE = {"rv": "Renta Variable", "oro": "Oro", "cripto": "Criptoactivos", "efectivo": "Liquidez (cuentas remuneradas y cauciones)"}


_PQ_SUBIR = {"oro": "el Oro suele funcionar como reaseguro contra la inflación y como sostén de la cartera en momentos de incertidumbre, cuando las acciones caen",
             "rf": "la Renta Fija aporta ingresos más previsibles y amortigua las caídas de las acciones",
             "rv": "a largo plazo la Renta Variable es lo que más hace crecer el capital por encima de la inflación",
             "cripto": "en una posición pequeña puede sumar crecimiento, aunque es muy volátil",
             "efectivo": "la liquidez da margen para imprevistos y para aprovechar oportunidades"}
_PQ_BAJAR = {"rv": "hoy tenés más riesgo de caída del que suele ser razonable para tu edad y tu perfil",
             "rf": "con tanta Renta Fija el capital crece más despacio de lo que suele ser razonable para tu edad y tu perfil",
             "oro": "el Oro no genera ingresos y su precio puede quedarse años sin moverse",
             "cripto": "son muy volátiles y una caída fuerte se siente mucho en el total",
             "efectivo": "la liquidez rinde poco y puede perder poder de compra frente a la inflación"}


def _nom(lst, n=None):
    """v1.5.93 (Guille: «tenés que ser más preciso, no puede decir 2 más»): se nombran TODOS, nunca «y N más». `n` queda por compatibilidad."""
    lst = list(dict.fromkeys(str(x) for x in lst))
    if not lst:
        return ""
    return lst[0] if len(lst) == 1 else ", ".join(lst[:-1]) + " y " + lst[-1]


def _y(lst, n=None):
    """Lista en castellano con «y» (o «e» antes de palabra que empieza con i / hi): «BTC e IBIT»."""
    t = _nom(lst, n)
    return re.sub(r" y ((?:[IiÍí]|[Hh][IiÍí])\w*)$", r" e \1", t)


_CONT = {"ciclico": "Cíclico", "sensible": "Sensible", "defensivo": "Defensivo"}      # v1.5.93 (Guille): sectores, supersectores e industrias siempre con mayúscula
_SUPERS_TXT = {"ciclico": "Materiales Básicos, REITs, Financiero y Consumo Discrecional", "sensible": "Comunicación, Industrial, Tecnología y Energía",
               "defensivo": "Consumo Básico, Salud y Servicios Públicos"}
_POR_QUE_SUMAR = {
    "rf": "la Renta Fija aporta ingresos más previsibles y disminuye la volatilidad. Idealmente apuntar a bonos soberanos y corporativos de alto grado de inversión, que son los de menor riesgo de default.",
    "oro": "el Oro le da equilibrio al portfolio en momentos de incertidumbre y contextos de alta inflación.",
    "rv": "la Renta Variable es la que más hace crecer el capital a largo plazo. Idealmente de forma diversificada, con empresas sólidas o ETFs.",
    "cripto": "en una posición pequeña, los criptoactivos pueden sumar crecimiento, siempre sabiendo que son muy volátiles.",
    "efectivo": "las cuentas remuneradas y las cauciones dan estabilidad y disponibilidad inmediata.",
}
_POR_QUE_ACERCAR = {
    "rv": "acercarla a la de referencia le baja volatilidad a la cartera, algo acorde a tu momento como inversor.",
    "rf": "acercarla a la de referencia le da más lugar al crecimiento del capital, algo acorde a tu momento como inversor.",
    "oro": "el Oro no genera ingresos y su precio puede quedarse años sin moverse.",
    "cripto": "son muy volátiles y, con esa ponderación, un movimiento fuerte se siente mucho en el total.",
    "efectivo": "la liquidez rinde poco y puede perder poder de compra frente a la inflación.",
}


def devolucion(res, edad, perfil, nombre=""):
    """[(titulo, [párrafos])] (v1.5.0, con el tono y la estructura del modelo escrito por Guille, 02/11/2026): Objetivo como inversor, Estructura de tu cartera,
    Diversificación geográfica, Diversificación sectorial, Liquidez, (beta si hay dato) y Conclusiones finales. En cada apartado primero lo que NOTAMOS en la cartera
    (observación, sin dar malas noticias ni castigar) y después la base teórica, que va SIEMPRE. Los ajustes se proponen en positivo (sumar, aumentar, considerar),
    en el orden de la devolución y con su porqué. Sin recomendar activos puntuales, sin opinar sobre emisores y sin autores."""
    sec = []
    if not res or not res.get("total"):
        return sec
    pe, d = res["peso"], res["desvio"]
    pi = res.get("peso_inv") or pe
    ef = res.get("efectivo_propio")
    ps = res["posiciones"]
    ref = CM.referencia(edad, perfil)
    refk = ref[1] if ref else {}
    varios = any(len(c[3]) > 1 for c in CM.RANGOS if c[0] <= int(edad) <= c[1])
    tu_edad = "tu edad y perfil de riesgo" if varios else "tu edad"
    claves = ("rv", "rf", "efectivo", "oro", "cripto") if ef else ("rv", "rf", "oro", "cripto")
    nombres = dict(_NOMBRE_CLASE, rf="Renta Fija")
    ajustes, bien = [], []
    aj_rf = []      # (Guille, 07/12/2026): las Conclusiones siguen el orden de la devolución; lo de Renta Fija va después de la ponderación
    tor = tortas(res)                       # v1.5.92: los mismos números que muestran los gráficos
    dc = dict((k, v) for k, _, v in tor["clases"])
    P = lambda k: pct_txt(dc.get(k, 0.0))   # noqa: E731

    def _de(k):
        n = _y([p["ticker"] for p in ps if p.get("clase") == k])
        return f" ({n})" if n else ""
    # ---------------- Objetivo como inversor
    f = []
    if ref:
        res_obj = CM.OBJETIVO_RESUMEN.get(ref[0])
        if res_obj:
            f.append("**Objetivo:** " + re.sub(r"^normalmente ", "generalmente ", res_obj) + " Esta premisa es la base de nuestra devolución.")
    sec.append(("Objetivo como inversor", f))
    # ---------------- Estructura de tu cartera
    f = []
    # v1.5.95 (Guille, 01/12/2026): Renta Variable, Renta Fija, Oro y Criptomonedas van como TARJETAS debajo del gráfico (prefijo TARJETA + clave),
    # con el % directo en el título («Oro 3% (GLD).», sin «en un»)
    for k in ("rv", "rf"):
        v = pi.get(k, 0.0)
        if d.get(k, 0) > UMBRAL:
            t = "Ocupa un lugar considerable en tu portfolio."
        elif d.get(k, 0) < -UMBRAL:
            t = "No tiene presencia en tu portfolio." if v < 0.5 else "Tiene una presencia menor."
        else:
            t = "Está en línea con la cartera de referencia para " + tu_edad + "."
        f.append(f"{TARJETA}{k}]]**{nombres[k]} {P(k)}.** {t}")
    if all(abs(d.get(k, 0)) <= UMBRAL for k in ("rv", "rf")):
        bien.append("**La distribución entre Renta Variable y Renta Fija** está muy en línea con la de referencia.")
    _oro_txt = "El Oro suele funcionar como reaseguro contra la inflación y como sostén de la cartera en momentos de incertidumbre."
    if pi.get("oro", 0) >= 0.5:
        f.append(f"{TARJETA}oro]]**Oro {P('oro')}{_de('oro')}.** {_oro_txt}")
    elif pi.get("oro", 0) > 0 and refk.get("oro", 0) > 0:
        # v1.5.70 (redacción de Guille, 16/11/2026): con menos de 0,5% ya tiene algo de oro; no se lo trata como si no tuviera
        f.append(f"{TARJETA}oro]]**Oro {P('oro')}{_de('oro')}.** Tu exposición a Oro es pequeña. Sería prudente aumentar tu exposición a Oro. {_oro_txt}")
    elif refk.get("oro", 0) > 0:
        f.append(f"{TARJETA}oro]]**Oro 0%.** Sería importante considerar al Oro. {_oro_txt}")
    if pi.get("cripto", 0) >= 0.5:
        f.append(f"{TARJETA}cripto]]**Criptomonedas {P('cripto')}{_de('cripto')}.** Los criptoactivos pueden sumar crecimiento pero son muy volátiles.")
    elif refk.get("cripto", 0) > 0:
        f.append(f"{TARJETA}cripto]]**Criptomonedas 0%.** Podría considerarse una posición pequeña: pueden sumar crecimiento, aunque son muy volátiles.")
    det = res.get("rf_det") or {}
    if det.get("ar"):
        # v1.5.93 (redacción de Guille, 01/12/2026)
        f.append("Los bonos argentinos tienen más riesgo que los bonos de Estados Unidos o de Europa con grado de inversión (los de mejor calificación crediticia). "
                 "En general, los bonos de plazos más cortos sufren menos que los más largos si en el país cambian las condiciones macroeconómicas.")
    if det.get("on"):
        f.append("El programa no evalúa la calidad de cada empresa emisora de los bonos corporativos (Obligaciones Negociables): sería prudente mirar la calificación crediticia de cada una.")
        # v1.5.98 (decisión de Guille, 05/12/2026): ONs concentradas en un solo sector
        top_on = max((res.get("on_sectores") or {}).items(), key=lambda kv: kv[1]["pct"], default=None)
        if top_on and res.get("n_on", 0) >= 2 and len(top_on[1]["tk"]) >= 2 and top_on[1]["pct"] >= ON_CONCENTRADA:
            f.append(f"Tus Obligaciones Negociables se concentran en el sector **{top_on[0]}**: el =={pct_txt(top_on[1]['pct'])}== de lo que tenés en ONs ({_y(top_on[1]['tk'])}). "
                     "Si a ese sector le va mal, varias de tus ONs se ven afectadas al mismo tiempo.")
            aj_rf.append(f"Considerar sumar Obligaciones Negociables de otros sectores además de {top_on[0]}. **Por qué:** así una mala racha de un solo sector no afecta a buena parte de tu Renta Fija.")
        # 07/12/2026 (Guille, «R2»): un solo emisor con el 50% o más de las ONs, también con una sola ON; va junto con el de sector si saltan los dos
        top_em = max((res.get("on_emisores") or {}).items(), key=lambda kv: kv[1]["pct"], default=None)
        if top_em and top_em[1]["pct"] >= ON_CONCENTRADA:
            f.append(f"Tus Obligaciones Negociables se concentran en un solo emisor: el =={pct_txt(top_em[1]['pct'])}== de lo que tenés en ONs es de {top_em[0]} ({_y(top_em[1]['tk'])}). "
                     "Si a esa empresa le va mal, buena parte de tus ONs se ve afectada.")
            aj_rf.append("Considerar sumar Obligaciones Negociables de otros emisores. **Por qué:** así un problema de una sola empresa no afecta a buena parte de tu Renta Fija.")
    # v1.5.108 (regla de Guille, 05/12/2026): Renta Fija de plazo largo, sin porcentajes; desde el 07/12 también dos puntos en las Conclusiones (D2 + D3)
    _l = rf_largo(res)
    if _l and _l["pct"] > RF_LARGO_PCT:
        f.append(RF_LARGO_TXT)
        # (Guille, 07/12/2026: en las Conclusiones, en el lugar de la Renta Fija; «M2»: un solo punto)
        aj_rf.append(RF_LARGO_AJUSTE)
    # v1.5.98 (decisión de Guille, 05/12/2026): bonos u ONs que vencen pronto vuelven como liquidez
    _hoy = res.get("hoy") or datetime.date.today()
    pronto = []
    for tk_, vto_, pc_ in res.get("vencimientos") or []:
        try:
            d_ = datetime.date.fromisoformat(str(vto_))
        except ValueError:
            continue
        if 0 <= (d_ - _hoy).days <= VENCE_PRONTO_DIAS:
            pronto.append((tk_, d_, pc_))
    for tk_, d_, pc_ in sorted(pronto, key=lambda x: x[1]):
        dias = (d_ - _hoy).days
        cuando = "hoy" if dias == 0 else ("mañana" if dias == 1 else f"dentro de {dias} días")
        f.append(f"**{tk_} vence el {d_.strftime('%d/%m/%Y')}** ({cuando}): esa parte de tu cartera (=={pct_txt(pc_)}== de lo invertido) va a volver pronto como liquidez.")
    if det.get("ext") and not det.get("ar") and not det.get("on"):
        bien.append("**Tu Renta Fija está en bonos de Estados Unidos o Europa**, que suelen ser de los de menor riesgo.")
    if pe["otros"] >= 5:
        f.append(f"Tenés {pct_txt(pe['otros'])} en otras materias primas (metales, granos, energía): no las comparamos con la cartera de referencia.")
    if res["sin_clasificar"]:
        n_ = ", ".join(dict.fromkeys(str(p["ticker"]) for p in res["sin_clasificar"]))
        f.append(f"No pudimos ubicar: {n_} ({pct_txt(res['pct_sin_clasificar'])} del total), así que quedaron afuera del análisis. Si son bonos, obligaciones negociables, fondos o efectivo, completá las columnas **Tipo** y **País** del Excel.")
    # v1.5.113 (textos y regla de Guille, 07/12/2026): advertencia por ETFs apalancados e inversos, con cualquier monto, justo antes de la Nota de la cartera de referencia
    _apal, _inv = res.get("etf_apalancados") or [], res.get("etf_inversos") or []
    if _apal:
        f.append(f"Tenés ETFs apalancados ({_y(_apal)}). Estos productos buscan multiplicar el resultado del día del índice en cuestión y se recalculan todos los días. "
                 "Por eso, a lo largo de meses o años su resultado puede ser muy distinto del que da el índice multiplicado, sobre todo cuando el mercado sube y baja mucho. "
                 "Están pensados para plazos cortos, no para mantener a largo plazo.")
    if _inv:
        f.append(f"Tenés ETFs inversos ({_y(_inv)}). Estos productos buscan dar el resultado opuesto al del día del índice en cuestión y se recalculan todos los días. "
                 "Por eso, a lo largo de meses o años su resultado puede ser muy distinto del opuesto del índice, sobre todo cuando el mercado sube y baja mucho. "
                 "Están pensados para plazos cortos, no para mantener a largo plazo.")
    _vol = res.get("etf_volatilidad") or []      # (Guille, 07/12/2026: VXX también lleva advertencia; texto «corto»)
    if _vol:
        f.append(f"Tenés ETFs de volatilidad ({_y(_vol)}). Estos productos siguen contratos de futuros sobre el índice de volatilidad (VIX) que van renovando todo el tiempo. "
                 "Por eso, a lo largo de meses o años pueden perder valor aunque el VIX no cambie. "
                 "Están pensados para plazos cortos, no para mantener a largo plazo.")
    if ref:
        partes = [f"{CLASES[k]} {refk[k]:.0f}%" for k in ("rv", "rf", "oro", "cripto", "efectivo") if refk.get(k, 0) > 0]
        f.append(f"__Nota: La cartera teórica de referencia para una persona de {tu_edad} tiene: " + ", ".join(partes[:-1]) + (" y " if len(partes) > 1 else "") + partes[-1] + ".__")
    sec.append(("Estructura de tu cartera", f))
    # 07/12/2026 (Guille, «C1»): los Criptoactivos entran igual que el Oro: con 0% y la referencia los incluye
    falta = [k for k in ("rf", "rv", "oro", "cripto", "efectivo") if k in claves and (d[k] < -UMBRAL or (k == "oro" and pi.get("oro", 0) < 0.5 and refk.get("oro", 0) >= 5)
                                                                   or (k == "cripto" and pi.get("cripto", 0) < 0.5 and refk.get("cripto", 0) > 0))]
    pasa = sorted((k for k in claves if d[k] > UMBRAL), key=lambda k: -d[k])
    aj_geo, aj_liq, aj_beta = [], [], []
    if falta:
        nom_f = [{"rf": "Renta Fija", "rv": "Renta Variable", "oro": "Oro", "cripto": "Criptoactivos", "efectivo": "Liquidez"}[k] for k in falta]
        pq = [_POR_QUE_SUMAR[k] for k in falta]
        pq_txt = pq[0] + "".join(" " + x[0].upper() + x[1:] for x in pq[1:])
        pq_txt = pq_txt.replace(" El Oro le da", " El Oro, por su parte, le da")
        ajustes.append(f"Aumentar progresivamente la ponderación de {_y(nom_f)}. **Por qué:** {pq_txt}")
    if pasa:      # 07/12/2026 (Guille, «P2»): también cuando falta otra clase (antes solo salía si no faltaba nada)
        k = pasa[0]
        ajustes.append(f"Ir acercando de a poco la ponderación de {nombres[k]} a la de la cartera de referencia. **Por qué:** {_POR_QUE_ACERCAR[k]}")
    # 07/12/2026 (Guille): con más del 20% de la Renta Fija en Argentina, primer ajuste de la Renta Fija: bonos con grado de inversión
    if res.get("arg_rf_pct", 0) > ARG_RF_MAX:
        aj_rf.insert(0, "Si tenés la opción, considerar derivar parte de tu Renta Fija argentina hacia bonos soberanos y corporativos con grado de inversión "
                        "(por ejemplo, del Tesoro de Estados Unidos o de empresas grandes de países desarrollados). "
                        "**Por qué:** son los de menor riesgo de default y tu Renta Fija deja de depender de un solo país.")
    ajustes += aj_rf
    # ---------------- Diversificación geográfica
    g = res.get("geo")
    f = []
    GU, GD, GE = CM.GEOGRAFIA["usa"], CM.GEOGRAFIA["desarrollados"], CM.GEOGRAFIA["emergentes"]
    if pi.get("rv", 0) < 1 and pi.get("rf", 0) < 1:
        f.append("Como no tenés Renta Variable ni Renta Fija, no hay países para analizar.")
    elif not g:
        f.append("No pudimos ubicar por país tus posiciones, así que no podemos analizar este punto. Si cargás la columna **País** del Excel, lo incluimos.")
    else:
        # v1.5.92: Argentina va aparte en el gráfico pero, para comparar con la cartera teórica, suma dentro del 20% «Internacional no USA» (decisión de Guille).
        # Las comparaciones se hacen sobre lo ubicado; los números que se escriben son los del gráfico (mismo redondeo, suman 100).
        base_g = g["usa"] + g["desarrollados"] + g["argentina"] + g["emergentes"] + g["fuera_sd"]
        dg = dict((k, v) for k, _, v in tor["geo"])
        G = lambda k: pct_txt(dg.get(k, 0.0))   # noqa: E731
        if base_g > 0:
            usa, emer = g["usa"] / base_g * 100, g["emergentes"] / base_g * 100
            arg, intl = g["argentina"] / base_g * 100, (g["desarrollados"] + g["argentina"]) / base_g * 100
            obs_g = False
            if usa >= 97:
                obs_g = True
                f.append("**Estás expuesto puramente a Estados Unidos**. Si bien es la economía más importante del mundo, es importante estar diversificado en otros mercados.")
            elif usa > GU + 10:
                obs_g = True
                f.append(f"**Tu cartera está muy concentrada en Estados Unidos** (=={G('usa')}==). Si bien es la economía más importante del mundo, es importante estar diversificado en otros mercados.")
            elif usa < GU - 15:
                obs_g = True
                f.append(f"**Estados Unidos tiene una presencia menor** en tu cartera (=={G('usa')}==). Al ser la economía más importante del mundo, suele ser conveniente que ocupe el lugar principal.")
            if arg > 15 and intl > GD + 10:
                obs_g = True
                f.append(f"**Argentina tiene una presencia importante** (=={G('argentina')}==), que suele ser más volátil por su moneda, su política y su economía más cambiantes.")
            if emer > GE + 10:
                obs_g = True
                f.append(f"**Los mercados emergentes tienen una presencia importante** (=={G('emergentes')}==), que suelen ser más volátiles por sus monedas, su política y su economía más cambiantes.")
            if usa > GU + 10:
                aj_geo.append("Sumar otros países desarrollados (Europa, Japón, Canadá) y, en menor medida, emergentes. **Por qué:** hoy todo depende de una sola economía y de una sola moneda; repartir en otros países reduce ese riesgo.")
            elif usa < GU - 15:
                aj_geo.append("Darle más lugar a Estados Unidos, sin dejar de lado otros países desarrollados y emergentes. **Por qué:** es la economía más importante del mundo y donde están las empresas más grandes y líquidas.")
            # 07/12/2026 (Guille): el ajuste de Argentina sale solo si la desproporción viene de la Renta Variable (acciones argentinas > 20% de la
            # Renta Variable), también junto al de Estados Unidos; con Argentina alta por bonos y ONs, no se avisa
            if res.get("arg_rv_pct", 0) > ARG_RV_MAX:
                aj_geo.append("Ir llevando parte de lo invertido en Argentina hacia otros países desarrollados (Estados Unidos, Europa, Japón, Canadá). **Por qué:** los desarrollados aportan más estabilidad a la cartera.")
            if emer > GE + 10:
                aj_geo.append("Ir dándole más lugar a países desarrollados frente a los emergentes. **Por qué:** los desarrollados aportan más estabilidad a la cartera.")
            # v1.5.147 (Guille, 29/12/2026: «texto ok»): con menos de 5% en otros desarrollados no se dice «muy bien equilibrada», porque Argentina sola ocupa su lugar.
            # Lo que está en fondos mundiales o «fuera de EE.UU. sin detalle» puede tener desarrollados adentro: se cuenta a favor.
            otros_des = (g["desarrollados"] + g["fuera_sd"] + g.get("global", 0)) / (base_g + g.get("global", 0)) * 100
            if not obs_g and otros_des < GEO_OTROS_DES_MIN:
                _fuera = [f"en {n} ({G(k)})" for k, n in (("argentina", "Argentina"), ("emergentes", "emergentes")) if dg.get(k, 0) > 0]
                _des = f"tenés apenas {G('desarrollados')}" if dg.get("desarrollados", 0) > 0 else "tenés 0%"
                f.append(f"**Tu distribución geográfica está bien encaminada**: Estados Unidos tiene el lugar principal ({G('usa')}). "
                         f"Fuera de Estados Unidos, casi todo está {' y '.join(_fuera)}, y en otros países desarrollados {_des}.")
                aj_geo.append("Considerar sumar otros países desarrollados (Europa, Japón, Canadá). **Por qué:** tienen monedas y economías más estables, y así la parte "
                              "de tu cartera que está fuera de Estados Unidos no depende solo de Argentina y de los emergentes.")
            elif not obs_g:
                _arg_txt = f", Argentina {G('argentina')}" if dg.get("argentina", 0) > 0 else ""
                f.append(f"**Tu distribución geográfica está muy bien equilibrada** (Estados Unidos {G('usa')}, Desarrollados No USA {G('desarrollados')}{_arg_txt}, emergentes {G('emergentes')}).")
                bien.append("**Tu distribución geográfica** está muy bien equilibrada.")
        if dg.get("sin", 0) > 0:
            f.append(f"El =={G('sin')}== de tu Renta Variable y Renta Fija no pudo ubicarse por país (en el gráfico figura como «Sin ubicar»). "
                     "Si nos indicás el país en el paso 3 («Esto es lo que leímos»), lo afinamos.")      # v1.5.101: texto aprobado por Guille
    f.append(f"__Nota: La diversificación geográfica es clave. Nuestro enfoque teórico pone a Estados Unidos como el país con más asignación ({GU}%), sin dejar de lado otros países desarrollados y Argentina ({GD}%) y mercados emergentes ({GE}%).__")
    sec.append(("Diversificación geográfica", f))
    ajustes += aj_geo
    # ---------------- Diversificación sectorial: primero los supersectores y después el detalle por sector GICS (+ empresas individuales)
    f, f2 = [], []
    s = res.get("super")
    SC, SS, SD = CM.SUPERSECTOR["ciclico"], CM.SUPERSECTOR["sensible"], CM.SUPERSECTOR["defensivo"]
    nota_sup = (f"__Nota: Morningstar divide a la economía en 3 supersectores: Cíclico, Sensible y Defensivo. A su vez, cada uno está conformado por los sectores del GICS: "
                f"Cíclico ({_SUPERS_TXT['ciclico']}), Sensible ({_SUPERS_TXT['sensible']}) y Defensivo ({_SUPERS_TXT['defensivo']}). "
                f"Una estructura de cartera que permite soportar los diferentes momentos de los ciclos del mercado con la menor volatilidad posible debería ponderar "
                f"Defensivo {SD}%, Cíclico {SC}% y Sensible {SS}%.__")
    # (texto de Guille, 07/12/2026): los ETFs amplios de la cartera no entran en el cálculo de sectores; va debajo de la Nota de Morningstar
    _amp = list(res.get("etf_mercado") or [])
    # «Nota 2» (Guille): donde el texto de arriba ya habla de los ETFs amplios (sin tortas de sectores), la versión corta «como especificamos anteriormente»
    notas_sec = [nota_sup] + ([f"__Nota: Los ETFs amplios (como {_y(_amp)}) no se consideran para el cálculo de la diversificación sectorial.__"] if _amp else [])
    notas_sec_corta = [nota_sup] + (["__Nota: Los ETFs amplios, como especificamos anteriormente, no se consideran para el cálculo de la diversificación sectorial.__"] if _amp else [])
    if pi.get("rv", 0) < 1:      # v1.5.4: se mira lo invertido (la misma base del texto de arriba), no el total con liquidez
        f.append("Como no tenés Renta Variable, no hay sectores para analizar.")
    elif not s:
        f.append("No pudimos ubicar por sector tus posiciones de Renta Variable (los ETFs amplios no se abren por dentro), así que este punto queda sin analizar.")
        f.extend(notas_sec_corta)
    elif res.get("sector_ubicado_pct", 0) < SECTOR_MIN_UBICADO:
        # v1.5.99 (Guille, 05/12/2026): si lo que se puede ubicar por sector es menos del 25% de la Renta Variable, no se sacan conclusiones de sectores
        # v1.5.103: texto aprobado por Guille (05/12/2026)
        f.append("La mayor parte de tu Renta Variable está en ETFs amplios, que ya vienen diversificados entre sectores. El resto de tus posiciones (acciones sueltas y "
                 f"ETFs de un solo sector) son apenas el =={pct_txt(res.get('sector_ubicado_pct', 0))}== de tu Renta Variable: sacar conclusiones de sectores con una "
                 "parte tan chica daría una idea equivocada de cómo está ponderada tu cartera.")
        f.extend(notas_sec_corta)
    else:
        dif = {k: s[k] - CM.SUPERSECTOR[k] for k in s}
        dsu = dict((k, v) for k, _, v in tor["super"])
        S = lambda k: pct_txt(dsu.get(k, 0.0))   # noqa: E731
        dgi = dict((k, v) for k, _, v in tor["gics"])
        sobre = [k for k in ("sensible", "ciclico", "defensivo") if dif[k] > 20]
        sub = [k for k in ("defensivo", "sensible", "ciclico") if dif[k] < -20]
        gtop = (res.get("sectores_gics") or [None])[0]
        sup_g = next((SUPERSECTOR_DE[sct] for sct in SUPERSECTOR_DE if gtop and GICS_DE.get(sct) == gtop[0]), None)
        if sobre or sub:
            partes_s = []
            # v1.5.93 (Guille): «Tu cartera tiene las empresas del supersector Sensible sobreponderadas (54%) y las del supersector Defensivo infraponderadas (27%).»
            for k in sobre:
                t = f"**{'las del' if partes_s else 'las empresas del'} supersector {_CONT[k]} sobreponderadas** (=={S(k)}==)"
                if gtop and gtop[1] > 35 and sup_g == k:
                    t += f" a expensas del sector {gtop[0]}"
                partes_s.append(t)
            for k in sub:
                if s[k] >= 0.5:
                    partes_s.append(f"**{'las del' if partes_s else 'las empresas del'} supersector {_CONT[k]} infraponderadas** (=={S(k)}==)")
                else:
                    partes_s.append(f"**ninguna empresa del supersector {_CONT[k]}**")
            f.append("Tu cartera tiene " + " y ".join(partes_s) + ".")
            for k in sub:
                if k == "defensivo":
                    ajustes.append("Sumar empresas defensivas (Consumo Básico, Salud y Servicios Públicos) para balancear la cartera. **Por qué:** son las que mejor aguantan cuando la economía se enfría, blindando tu cartera ante recesiones. Además se sostienen muy bien ante correcciones del mercado.")
                else:
                    ajustes.append(f"Sumar empresas del supersector {_CONT[k]} ({_SUPERS_TXT[k]}) para balancear la cartera. **Por qué:** así la cartera no depende tanto de un solo tipo de empresa y se acerca a una estructura que soporta mejor los distintos momentos del ciclo.")
        else:
            # v1.5.100 (texto de Guille, 05/12/2026): si no hay acciones sueltas, las empresas están dentro de los ETFs
            # v1.5.102 (Guille): con acciones y ETFs de un sector, «Tus empresas y ETFs están muy bien repartidos»
            _tus, _rep = (("Tus empresas (vía ETFs)", "repartidas") if not res.get("n_empresas")
                          else ("Tus empresas y ETFs", "repartidos") if res.get("n_etf_sector") else ("Tus empresas", "repartidas"))
            f.append(f"**{_tus} están muy bien {_rep} entre los supersectores** (Defensivo {S('defensivo')}, Sensible {S('sensible')}, Cíclico {S('ciclico')}).")
            bien.append(f"**{_tus} están muy bien {_rep}** entre los supersectores.")
        # v1.5.101 (aprobado por Guille, 05/12/2026): el o los sectores que faltan
        faltan_s = [g for g in SECTORES_GICS if g not in dict(res.get("sectores_gics") or [])]
        if res.get("n_etf_sector", 0) >= SECTOR_FALTA_MIN_ETF and 1 <= len(faltan_s) <= SECTOR_FALTA_MAX:
            # v1.5.111 (texto de Guille, 07/12/2026): exposición indirecta por los ETFs de mercado amplio, todos y de mayor a menor peso; el ajuste se queda
            _em = list(res.get("etf_mercado") or [])
            _tem = [(t, [g for g in faltan_s if g in secs]) for t, secs in (res.get("etf_tematicos") or [])]
            _tem = [(t, gs) for t, gs in _tem if gs]      # v1.5.112: solo los temáticos que tienen alguno de los sectores que faltan
            _indirecta = ""
            if not _em and _tem:
                # v1.5.112 (Guille: «va adaptada»): sin ETFs de mercado amplio, «ITA te expone en forma indirecta a Industria», y cada grupo con su sector
                _grupos = ([([t for t, gs in _tem if len(gs) == len(faltan_s) > 1], "los dos")] if len(faltan_s) > 1 else []) + \
                          [([t for t, gs in _tem if gs == [g]], g) for g in faltan_s]
                _grupos = [(ts, g) for ts, g in _grupos if ts]
                _ts0, _g0 = _grupos[0]
                _indirecta = f" Si bien no tenés exposición directa, {_y(_ts0)} te {'exponen' if len(_ts0) > 1 else 'expone'} en forma indirecta a {_g0}"
                for i, (ts, g) in enumerate(_grupos[1:]):
                    e = f"{_y(ts)}, a {g}"
                    _indirecta += ", " + ((("e " if re.match(r"(?:[IiÍí]|[Hh][IiÍí])", e) else "y ") + e) if i == len(_grupos) - 2 else e)
                _indirecta += "."
            elif _em:
                if len(faltan_s) == 1:
                    _orden = [t for t in dict.fromkeys(str(p["ticker"]) for p in sorted(ps, key=lambda p: -p.get("pct", 0)))]
                    _lista = sorted(_em + [t for t, _ in _tem], key=lambda t: _orden.index(t) if t in _orden else 999)
                    _indirecta = f" Si bien no tenés exposición directa, los ETFs amplios como {_y(_lista)} te exponen en forma indirecta."
                else:
                    _dos = _em + [t for t, gs in _tem if len(gs) == len(faltan_s)]
                    _extras = [f"{_y([t for t, gs in _tem if gs == [g]])}, a {g}" for g in faltan_s if any(gs == [g] for _, gs in _tem)]
                    _indirecta = f" Si bien no tenés exposición directa, los ETFs amplios como {_y(_dos)} te exponen en forma indirecta a los dos"
                    for i, e in enumerate(_extras):
                        _ult = i == len(_extras) - 1
                        _indirecta += ", " + ((("e " if re.match(r"(?:[IiÍí]|[Hh][IiÍí])", e) else "y ") + e) if _ult else e)
                    _indirecta += "."
            if len(faltan_s) == 1:
                f.append(f"De los 11 sectores, el único que no tenés es **{faltan_s[0]}**." + _indirecta)
                ajustes.append(f"Considerar sumar empresas o ETFs del sector {faltan_s[0]}. **Por qué:** así tu Renta Variable abarca todos los sectores de la economía.")
            else:
                f.append(f"De los 11 sectores, los únicos que no tenés son **{faltan_s[0]}** y **{faltan_s[1]}**." + _indirecta)
                ajustes.append(f"Considerar sumar empresas o ETFs de los sectores {faltan_s[0]} y {faltan_s[1]}. **Por qué:** así tu Renta Variable abarca todos los sectores de la economía.")
        f.extend(notas_sec)
        if gtop and gtop[1] > 35:
            # v1.5.93: todas las empresas del sector, de mayor a menor peso (antes iban agrupadas por industria), y la oración va justo arriba del gráfico de sectores
            _peso_tk = {str(p["ticker"]): p.get("pct", 0) for p in ps}
            tk_g = sorted((t for sct, lst in (res.get("sector_tk") or {}).items() if GICS_DE.get(sct) == gtop[0] for t in lst), key=lambda t: -_peso_tk.get(t, 0))
            f.append(f"Dentro del supersector {_CONT.get(sup_g, '')}, **{gtop[0]}**{f' ({_y(tk_g)})' if tk_g else ''} constituye el =={pct_txt(dgi.get(gtop[0], gtop[1]))}== de tus posiciones.")
            ajustes.append(f"Considerar otros sectores además de {gtop[0]}. **Por qué:** si a ese sector le va mal, arrastra a buena parte de tus empresas al mismo tiempo.")
    if pe["rv"] >= 1:
        # v1.5.70 (decisión de Guille, 16/11/2026): el peso de cada empresa se mide sobre la Renta Variable, no sobre toda la cartera.
        # Ej.: con 40% de Renta Variable, 20 empresas al 2% del total ya la llenan; al 2% de la Renta Variable, ocupan el 40% de ella.
        _k_rv = (res.get("total") or 0) / res["rv_total"] if res.get("rv_total") else 1.0
        emp_ps = [dict(p, pct=p["pct"] * _k_rv) for p in ps if p.get("clase") == "rv" and p.get("fuente") in ("empresa", "regla")]
        n_emp, n_etf = res.get("n_empresas", 0), res.get("n_etfs", 0)
        arriba = [p for p in emp_ps if p["pct"] > PESO_MAX + 0.05]
        abajo = [p for p in emp_ps if p["pct"] < PESO_MIN - 0.05]
        partes_e = []
        if n_emp:
            partes_e.append(f"{n_emp} empresa{'s' if n_emp != 1 else ''} individual{'es' if n_emp != 1 else ''}")
        if n_etf:
            partes_e.append(f"{n_etf} ETF{'s' if n_etf != 1 else ''} de Renta Variable")
        if partes_e:
            t = "En cuanto a tus posiciones, tenés " + " y ".join(partes_e) + "."
            if arriba:
                t += f" {_y([p['ticker'] for p in arriba])} {'superan' if len(arriba) > 1 else 'supera'} el {PESO_MAX:.0f}% de tu Renta Variable."
            if len(abajo) >= 2:
                t += f" {_y([p['ticker'] for p in abajo])} pesan menos del {PESO_MIN:.0f}% de tu Renta Variable."
            f2.append(t)
        if emp_ps and not arriba and len(abajo) < 2 and n_emp >= EMP_MIN:
            bien.append(f"**Tenés {n_emp} empresas individuales** y cada una pesa entre {PESO_MIN:.0f} y {PESO_MAX:.0f}% de tu Renta Variable.")
        elif n_etf and n_emp < EMP_MIN:
            bien.append("**Invertís en ETFs**, lo cual resuelve buena parte de la diversificación.")      # v1.5.96: redacción de Guille
        if 0 < n_emp < EMP_MIN and not n_etf:
            ajustes.append(f"Sumar de a poco más empresas, o algún ETF, para acercarte a las {EMP_MIN} posiciones. **Por qué:** con más posiciones, una sola que tenga un mal momento pesa menos en el total.")
        if n_emp + n_etf > RV_POSICIONES_MAX:
            # v1.5.107 (Guille): atomización con la regla simple (empresas + ETFs de Renta Variable), no con el monto promedio de cada posición
            _det = " y ".join(x for x in (f"{n_emp} empresa{'s' if n_emp != 1 else ''}" if n_emp else "", f"{n_etf} ETF{'s' if n_etf != 1 else ''}" if n_etf else "") if x)
            f2.append(f"Tu Renta Variable tiene **{n_emp + n_etf} posiciones** ({_det}). Más allá de {RV_POSICIONES_MAX}, sumar posiciones ya no baja el riesgo de forma apreciable "
                      "y hace más difícil seguir y rebalancear la cartera.")
            ajustes.append("Considerar agrupar las posiciones más chicas en menos instrumentos. **Por qué:** con menos posiciones, cada una pesa lo suficiente para mover tu cartera "
                           "y es más simple de seguir y de rebalancear.")
        if arriba:
            ajustes.append(f"Para reducir el riesgo propio de cada empresa, ir llevando de a poco las que superan el {PESO_MAX:.0f}% de tu Renta Variable ({_y([p['ticker'] for p in arriba])}) hacia el rango de {PESO_MIN:.0f} a {PESO_MAX:.0f}%. **Por qué:** si una sola empresa tiene un mal momento, con ese peso arrastra mucho al total.")
        if len(abajo) >= 2:
            ajustes.append(f"Las empresas que pesan menos de {PESO_MIN:.0f}% de tu Renta Variable casi no mueven tu cartera: es una decisión tuya si las subís hacia el rango de {PESO_MIN:.0f} a {PESO_MAX:.0f}% o las dejás como están. **Por qué:** con menos de ese peso, aunque la empresa suba mucho, casi no cambia el resultado total.")
        f2.append(f"__Respecto a la distribución de empresas individuales, la teoría marca que idealmente hay que tener entre {EMP_MIN} y {EMP_MAX} posiciones, con un peso de {PESO_MIN:.0f} a {PESO_MAX:.0f}% de la Renta Variable en cada una. "
                  "Más de 40 a 50 acciones no disminuye el riesgo de la cartera y expone al inversor a sobrediversificación, lo cual puede atentar contra la rentabilidad. "
                  "Importante destacar que los ETFs participan en la diversificación, ya que traen muchas empresas dentro contemplando una correcta distribución del riesgo.__")
    sec.append(("Diversificación sectorial", f))
    sec.append(("Diversificación sectorial (detalle GICS)", f2))
    # ---------------- Liquidez (primero la base teórica y después lo que notamos)
    liq = pe["efectivo"]
    rinde_frac = (res.get("liq_rinde", 0.0) / liq) if liq > 0 else 0.0     # v1.5.12: parte de la liquidez que está en instrumentos que pagan rendimiento (Money Market, caución, cuenta remunerada)
    f = []
    _est = sum(v for n, v in (res.get("liq_det") or []) if "estimad" in norm(n))
    liq_estimada = liq > 0 and _est >= 0.5 * liq          # v1.5.70: la mayor parte de la liquidez es la que estimamos con los % del archivo
    if ef:
        f.append(f"Para tu edad, la cartera de referencia incluye la liquidez (cuentas remuneradas y cauciones) como parte central de la cartera: hoy tenés {pct_txt(liq)}.")
    else:
        f.append(f"La liquidez (efectivo, cuentas remuneradas, cauciones) es optativa, pero en general habría que contemplar entre un {LIQ_MIN:.0f} y {LIQ_MAX:.0f}% para aprovechar oportunidades del mercado.")
        if liq < 0.5:
            # v1.5.92: redacción de Guille. 07/12/2026 (Guille, «L1»): si se muestra algo (0,1% a 0,4%), «Tenés apenas X de liquidez»
            f.append(("No tenés liquidez cargada." if pct_txt(liq) == "0,0%" else f"Tenés apenas =={pct_txt(liq)}== de liquidez.") +
                     " Es una decisión completamente tuya, por supuesto. "
                     "Tené en cuenta que un colchón de liquidez te posiciona en el lugar en el que queremos estar cuando surgen las oportunidades.")
            aj_liq.append(f"Considerar armar un colchón de liquidez de {LIQ_MIN:.0f} a {LIQ_MAX:.0f}%. **Por qué:** te da margen para imprevistos y para aprovechar oportunidades del mercado sin vender inversiones a destiempo.")
        elif liq > LIQ_MAX:
            if rinde_frac >= 0.5:
                f.append(f"Tenés =={pct_txt(liq)}== de liquidez, unos {liq - LIQ_MAX:.0f} puntos por encima del rango sugerido. Como buena parte está en instrumentos que pagan un rendimiento, no es plata quieta; aun así, ese rendimiento suele ser menor al que puede dar la inversión a largo plazo, y conviene mirar si alcanza para sostener su poder de compra frente a la inflación. "
                         "Si tu decisión de tener más liquidez disponible es deliberada y consciente está perfecto, respetá tu plan.")
            else:
                f.append(f"Tenés =={pct_txt(liq)}== de liquidez, unos {liq - LIQ_MAX:.0f} puntos por encima del rango sugerido. Es seguridad, pero sin rendimiento propio y con la inflación en contra puede ser un lastre para tu cartera. "
                         "Si tu decisión de tener más liquidez disponible es deliberada y consciente está perfecto, respetá tu plan.")
            aj_liq.append(f"Llevar la liquidez de a poco hacia el rango de {LIQ_MIN:.0f} a {LIQ_MAX:.0f}% a no ser que intencionalmente hayas decidido tener liquidez alta. **Por qué:** la liquidez rinde poco y puede perder poder de compra frente a la inflación.")
        elif liq >= LIQ_MIN and liq_estimada:
            # v1.5.70 (redacción de Guille): la liquidez la estimó la app con los % del archivo; no se elogia como un dato leído
            f.append(f"Según el archivo proporcionado, cerca del =={pct_txt(liq)}== de tu cartera estaría en efectivo; si es así, **está dentro del rango sugerido.**")
        elif liq >= LIQ_MIN:
            f.append(f"Tenés =={pct_txt(liq)}== de liquidez, **dentro del rango sugerido: está perfecto.**")
            bien.append(f"**Tu liquidez ({pct_txt(liq)})** está en un muy buen nivel.")
        else:
            f.append(f"Tenés =={pct_txt(liq)}== de liquidez, un poco por debajo del rango sugerido.")
    # v1.5.11: aclarar DÓNDE está la liquidez (a veces es un fondo Money Market y la persona no lo reconoce como liquidez)
    todas = [(n, v) for n, v in (res.get("liq_det") or []) if "estimad" not in norm(n)]      # v1.5.70: la estimada ya se explicó arriba
    det = [(n, v) for n, v in todas if v >= 0.5]
    if det and liq >= 0.5:
        # v1.5.104 (Guille): las partes suman exactamente el total que se muestra (mismo método que las tortas: mayor resto)
        grupos = [(n, v) for n, v in todas[:4]] + ([("otras posiciones menores", sum(v for _, v in todas[4:]))] if len(todas) > 4 else [])
        # v1.5.110 (Guille: «un decimal en todo»): en décimas, así las partes suman el total con un decimal
        meta = round((liq if len(todas) == len(res.get("liq_det") or []) else sum(v for _, v in todas)) * 10)
        ent = {i: int(v * 10) for i, (_, v) in enumerate(grupos)}
        for i in sorted(range(len(grupos)), key=lambda i: -(grupos[i][1] * 10 - int(grupos[i][1] * 10)))[:max(meta - sum(ent.values()), 0)]:
            ent[i] += 1
        partes = [f"{n} ({pct_txt(ent[i] / 10)})" for i, (n, _) in enumerate(grupos) if ent[i] >= 1]
        f.append(f"Esa liquidez está en {_y(partes, 5)}. Los fondos Money Market, las cauciones y las cuentas remuneradas cuentan como liquidez porque se pueden rescatar rápido y casi no varían de precio.")
    sec.append(("Liquidez", f))
    # ---------------- Beta (solo si hay datos)
    b = res.get("beta")
    if b:
        v = b["valor"]
        lec = ("se movió bastante más que el mercado" if v > 1.2 else "se movió algo más que el mercado" if v > BETA_ALTO else "se movió casi igual que el mercado" if v >= BETA_BAJO
               else "se movió algo menos que el mercado" if v >= 0.8 else "se movió bastante menos que el mercado")
        v_txt = f"{v:.2f}".replace(".", ",")         # v1.5.92: coma decimal
        fb = [f"El beta aproximado de tu Renta Variable es {v_txt}. "      # v1.5.92 (Guille): sin el % sobre el que se calculó
              f"Históricamente, ese nivel significa que tu Renta Variable {lec}: si el mercado se mueve 10%, tu Renta Variable tendió a moverse alrededor de {v * 10:.0f}%. Es una aproximación basada en el pasado, no una predicción."]
        # v1.5.93 (Guille: «tenemos que decir algo del beta alto o bajo según el caso, si no para qué lo mostramos»): qué significa, y si va o no con su perfil
        p_n = norm(perfil)
        if v > BETA_ALTO:
            fb.append("**La porción de Renta Variable de tu cartera es más volátil que el mercado de referencia**. "      # redacción de Guille (01/12)
                      "Esto quiere decir que en las subas suele ganar más, pero en las caídas también suele perder más.")
            txt_p = next((t_ for k_, t_ in BETA_TXT_PERFIL.items() if p_n.startswith(k_)), None)
            if txt_p:
                fb.append(txt_p)
            if p_n.startswith("conserv") and not any(a.startswith("Sumar empresas defensivas") for a in ajustes):
                aj_beta.append("Darle más lugar a empresas o ETFs más estables, para que el Beta de tu cartera sea menor a 1. **Por qué:** por definición, tu perfil de riesgo busca menos sobresaltos.")
        elif v < BETA_BAJO:
            t = ("**La porción de Renta Variable de tu cartera es menos volátil que el mercado de referencia**. "
                 "Esto quiere decir que en las caídas suele perder menos, aunque en las subas fuertes también suele ganar menos.")
            if p_n.startswith("agres"):
                t += " Según el objetivo para tu edad y perfil de riesgo, es un dato para tener en cuenta."      # v1.5.102 (Guille): no choca con el Objetivo por edad
            fb.append(t)
        else:
            fb.append("**La porción de Renta Variable de tu cartera se mueve en línea con el mercado de referencia**: ni mucho más ni mucho menos volátil.")
        fb.append("__Nota: El beta mide cuánto se movieron tus acciones cuando se movió el mercado (el S&P 500). Un beta de 1 se mueve igual que el mercado; "
                  "más de 1, más que el mercado (sube más y cae más); menos de 1, menos que el mercado.__")
        sec.append((TIT_BETA, fb))
    # ---------------- Conclusiones finales (Guille, 07/12/2026): lo positivo primero y los ajustes en el orden de la devolución
    # (Estructura con su Renta Fija, Geografía, Sectores, Posiciones, Liquidez, Beta) y al final el de los ETFs apalancados, inversos o de volatilidad
    ajustes += aj_liq + aj_beta
    _esp = (res.get("etf_apalancados") or []) + (res.get("etf_inversos") or []) + (res.get("etf_volatilidad") or [])
    if _esp:      # v1.5.113 (Guille): siempre nombra los tres tipos; desde el 07/12 va al final
        ajustes.append(f"Considerar si los ETFs apalancados, inversos o de volatilidad ({_y(_esp)}) siguen teniendo sentido "
                          "en tu cartera de largo plazo. **Por qué:** se recalculan todos los días y están pensados para plazos cortos.")
    f = ["Armar una cartera lleva tiempo, estudio y decisiones, y detrás de cada posición hay un esfuerzo que se reconoce. "
         "Puede que tu cartera tenga este diseño intencionalmente y lo respetamos. Recordá que nuestro análisis es una guía educativa y no una recomendación de inversión."]
    # v1.5.93 (Guille): lo positivo y lo a mejorar en UNA sola lista (antes «Lo que no tocaríamos» quedaba suelto con un solo ítem)
    items = list(dict.fromkeys(bien)) + ajustes      # v1.5.96 (Guille): lo positivo sin rótulo, con su idea en negrita (antes «Punto a favor:» / «Lo que no tocaríamos:»)
    if items:
        f.append("##Comparada con la cartera de referencia para tu edad y perfil de riesgo, esto es lo que vemos:")      # v1.5.96: texto de Guille, sin negrita; 07/12/2026: sin «en orden de importancia»
        f += [f"{n}. {a}" for n, a in enumerate(items, 1)]
    if not ajustes:
        f.append("En tu caso no vemos ajustes importantes para proponerte. Te sugerimos revisarla una o dos veces al año para que las ponderaciones no se vayan corriendo.")
    sec.append(("Conclusiones finales", f))
    # 07/12/2026 (Guille): las notas van numeradas de corrido en todo el informe: «Nota 1:», «Nota 2:»…
    _n = 0
    for _t, _ps in sec:
        for _i, _x in enumerate(_ps):
            if isinstance(_x, str) and _x.startswith("__Nota:"):
                _n += 1
                _ps[_i] = f"__Nota {_n}:" + _x[len("__Nota:"):]
    return sec


def despedida(nombre=""):
    """Cierre de la devolución (texto de Guille, 01/12/2026; `nombre` queda por compatibilidad: el cierre ya no lo usa)."""
    return ("Hasta aquí nuestro aporte. Esperamos te sirva para tener otra mirada sobre tu portfolio. "
            "Si necesitás una consulta personalizada, contactanos.", "Abrazo grande.")


def saludo(nombre, edad=None, perfil=None):
    """Encabezado de la devolución (texto de Guille). v1.5.3: solo «Hola Nombre.» (sin edad ni perfil)."""
    n = (nombre or "").strip()
    return (f"Hola {n}" if n else "Hola, colega inversor", "Todo inversor de éxito evalúa periódicamente su portfolio. Agradecemos que lo hagas con nosotros.")


_WARN = ("pasan de", "pesan menos de", "te pasás", "te faltan", "muy concentrada", "poco estados", "los emergentes pesan", "hay poco", "hay mucho", "un solo sector", "tu mayor posición", "posiciones más grandes",
         "tenés ", "no pude ubicar", "ojo:", "volátiles", "no tenés renta variable", "no pude ubicar por")
_OK = ("están dentro de lo habitual", "estás en línea", "reparto razonable", "es razonable", "razonablemente", "dentro de la guía", "dentro del rango", "está perfecto", "dentro del ideal", "bien resuelta", "está en línea")


def nivel(frase):
    """'ok' | 'warn' | 'info' según la frase (para los iconos y colores de la pantalla)."""
    t = str(frase).lower()
    if t.startswith("en tu caso tenés"):
        return "info"
    if any(k in t for k in _OK):
        return "ok"
    if any(k in t for k in _WARN) and not t.startswith("para una persona"):
        return "warn"
    return "info"


def devolucion_html(secciones):
    out = []
    for titulo, frases in secciones:
        li = "".join(f'<li class="cr-n">{_negrita(html.escape(x))}</li>' if re.match(r"^\d+\. ", x) else f"<li>{_negrita(html.escape(x))}</li>" for x in frases)
        out.append(f'<div class="cr-s"><h4>{html.escape(titulo)}</h4><ul>{li}</ul></div>')
    return "".join(out)


def _negrita(t):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


CSS = """
.cr{font-family:inherit;color:#1f2937;margin:0}
.cr h1{font-size:1.5rem;margin:.2em 0 .3em}.cr .cr-i{color:#475569;font-size:.95rem;line-height:1.55;margin:0 0 .8em}
.cr-s{background:#fff;border-radius:14px;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px rgba(15,23,42,.07);padding:12px 18px 8px;margin:0 0 12px}
.cr-s h4{margin:.2em 0 .4em;font-size:1rem;color:#1e3a8a}.cr-s ul{margin:0 0 .6em 1.1em;padding:0}.cr-s li{margin:0 0 .45em;line-height:1.55;font-size:.95rem;text-align:justify}
.cr-s li.cr-n{list-style:none;margin-left:-.4em}
.cr-av{background:#f8fafc;border:1px solid #e5e9f0;border-radius:12px;padding:10px 14px;color:#64748b;font-size:.82rem;line-height:1.5;margin-top:8px}
"""
