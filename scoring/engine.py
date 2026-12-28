"""
Motor de scoring del CEDEAR Screener.

Lógica central:
  1. Para cada métrica del sector, calcula qué tan barata está la empresa
     comparando el valor ACTUAL vs la MEDIANA HISTÓRICA.
  2. Normaliza cada métrica a un score de 0-100:
       - 100 = muy barata (actual << mediana histórica)
       - 50  = bien valuada (actual ≈ mediana histórica)
       - 0   = muy cara (actual >> mediana histórica)
  3. Pondera los scores según los pesos del sector.
  4. Agrega el componente técnico (rango 52 semanas, 15%).
  5. Asigna categoría de color según el score final.

v1.2.11 — reglas de datos:
  - Una métrica con un valor imposible (ej.: PER histórico 0,13 por mezclar yenes con dólares)
    se DESCARTA y el score se arma con las métricas que sí funcionan (se reparte su peso).
  - Alcanza con 1 métrica fundamental; si no hay ninguna, la categoría sale del rango de 52 semanas.
  - El PEG se compara contra la mediana de su sector (antes se comparaba contra sí mismo).

v1.2.12 — respaldo de sector:
  - Si a una empresa le falta (o tiene imposible) la mediana histórica propia de una métrica,
    se usa la mediana de su sector (mediana de las medianas propias de sus pares, mínimo 5).
  - El PEG usa su propia historia cuando viene de Stock Analysis; si no, la mediana del sector.
  - Las extranjeras viejas del caché (sin 'fuentes') no usan respaldo, salvo el PEG, porque su
    valor actual también puede estar roto hasta que se actualicen.

Categorías de color (nombre interno -> cómo se lee en pantalla, ver NOMBRE_VISIBLE):
  🟢 VERDE OSCURO  — Podría estar significativamente infravalorada  (score >= 70)
  🟩 VERDE CLARO   — Podría estar moderadamente infravalorada       (score >= 58)
  🟡 AMARILLO      — Podría estar razonablemente valuada            (score >= 42)
  🟠 NARANJA       — Podría estar moderadamente sobrevalorada       (score >= 30)
  🔴 ROJO          — Podría estar significativamente sobrevalorada  (score < 30)
  ⚫ GRIS          — Sin datos                        (ni métricas ni rango de 52 semanas)
"""

import numpy as np
import pandas as pd
from typing import Optional
from config.sectors import (
    SECTOR_CONFIG, FUNDAMENTAL_WEIGHT, TECHNICAL_WEIGHT, TICKER_TO_SECTOR, metricas_de, PEG_CONDICIONAL,
    motivo_descarte, SECTOR_MIN_EMPRESAS, MIN_ANIOS_MEDIANA_PROPIA, METRICAS_EXCLUIDAS, factor_historia,
)


# ---------------------------------------------------------------------------
# UMBRALES DE CATEGORÍAS
# ---------------------------------------------------------------------------

CATEGORIAS = [
    (70, "PODRÍA ESTAR INFRAVALORADA",   "#15803d", "🟢"),  # verde oscuro
    (58, "TENDENCIA A INFRAVALORADA",    "#82b93f", "🟩"),  # verde claro (lima)
    (42, "PARECE BIEN VALUADA",          "#eab308", "🟡"),  # amarillo
    (30, "TENDENCIA A SOBREVALORADA",    "#f97316", "🟠"),  # naranja
    (0,  "PODRÍA ESTAR SOBREVALORADA",   "#dc2626", "🔴"),  # rojo
]
CATEGORIA_GRIS = ("DATOS INSUFICIENTES", "#6e7781", "⚫")

# Color de cada categoria por nombre (la pantalla lo usa para repintar caches viejos).
COLOR_POR_CATEGORIA = {nombre: color for _, nombre, color, _ in CATEGORIAS}
COLOR_POR_CATEGORIA[CATEGORIA_GRIS[0]] = CATEGORIA_GRIS[1]

# v1.2.33: como se LEE cada categoria en pantalla (escala de cinco niveles al estilo GuruFocus, con "Podria..."
# porque es una estimacion y no una afirmacion). El nombre interno de arriba NO cambia: es lo que guardan el cache
# y las copias del historial. Solo la pantalla usa estos textos.
NOMBRE_VISIBLE = {
    "PODRÍA ESTAR INFRAVALORADA": "Podría estar significativamente infravalorada",
    "TENDENCIA A INFRAVALORADA":  "Podría estar moderadamente infravalorada",
    "PARECE BIEN VALUADA":        "Podría estar razonablemente valuada",
    "TENDENCIA A SOBREVALORADA":  "Podría estar moderadamente sobrevalorada",
    "PODRÍA ESTAR SOBREVALORADA": "Podría estar significativamente sobrevalorada",
    "DATOS INSUFICIENTES":        "Datos insuficientes",
}


def puntaje_entero(score) -> str:
    """25/12/2026 (error de pantalla corregido): el puntaje sin decimales que se muestra, sin pasarse de categoría al redondear. Riot, con 69,9, decía «70» y
    «Moderadamente infravalorada», cuando desde 70 es «Significativamente» (pasaba en 9 empresas). La categoría sale siempre del número con decimales."""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return "—"
    if s != s:
        return "—"
    n = int(f"{s:.0f}")
    return str(next((corte - 1 for corte, *_r in CATEGORIAS if s < corte <= n), n))


def nombre_visible(categoria) -> str:
    """Texto de la categoria para mostrar en pantalla (el nombre interno, tal como esta en el cache, es la clave)."""
    if not isinstance(categoria, str) or not categoria.strip():
        return "—"
    return NOMBRE_VISIBLE.get(categoria, categoria.capitalize())


def nombre_corto(categoria) -> str:
    """Igual que nombre_visible pero sin el "Podría estar" del principio ("Significativamente infravalorada"): para
    filtros y tablas chicas, donde repetirlo cinco veces es ruido. El aviso de que es una estimacion queda en la etiqueta
    de cada empresa y en el aviso legal."""
    t = nombre_visible(categoria)
    pref = "Podría estar "
    return t[len(pref):].capitalize() if t.startswith(pref) else t

# Mínimo de métricas fundamentales para armar el score fundamental.
# v1.2.11: con 1 alcanza ("mejor algo que nada"): las métricas descartadas por datos rotos
# no hacen caer a la empresa a "datos insuficientes"; el score se arma con las que sí funcionan.
# La columna "Métricas" (n/N) muestra cuán sólido es el resultado.
MIN_METRICAS = 1

# Cuántas métricas del sector debe tener disponibles (de 4) para armar el score fundamental
MIN_METRICAS_DEL_SECTOR = 1

# v1.2.50: métricas que no se completan con la mediana del sector cuando falta la historia propia.
SIN_RESPALDO_SECTOR = ("dividend_yield",)


# ---------------------------------------------------------------------------
# NORMALIZACIÓN DE MÉTRICAS
# ---------------------------------------------------------------------------

def _score_metrica(actual: Optional[float], mediana: Optional[float],
                   metrica: str) -> Optional[float]:
    """
    Convierte la comparación actual/mediana en score 0-100.

    Para métricas de precio (EV/EBITDA, PER, P/FCF, P/B, PEG, P/FFO, P/AFFO):
      - Menor actual que mediana = barata = score alto
      - ratio = actual / mediana
      - Usamos función sigmoide invertida centrada en 1.0

    Para dividend_yield:
      - Mayor actual que mediana = más rendimiento = score alto (lógica inversa)
    """
    # None o NaN = métrica faltante (pandas convierte None en NaN dentro de un DataFrame;
    # un NaN que se cuela contamina toda la suma ponderada y deja la empresa en gris)
    if actual is None or mediana is None:
        return None
    if pd.isna(actual) or pd.isna(mediana):
        return None
    if mediana <= 0 or actual < 0:
        return None
    # v1.2.11: dato imposible (moneda mezclada, ADR, etc.) -> la métrica se descarta
    if motivo_descarte(metrica, actual, mediana):
        return None

    YIELD_METRICS = {"dividend_yield", "rend_total"}     # v1.2.50: el rendimiento total (dividendo + recompras) se lee igual que el dividendo

    if metrica in YIELD_METRICS:
        # Mayor yield = mejor = score alto
        ratio = actual / mediana
    else:
        # Menor múltiplo = más barato = score alto → invertimos el ratio
        ratio = mediana / actual  # > 1 si actual < mediana (barata)

    # Sigmoide suavizada: score = 100 / (1 + e^(-k*(ratio-1)))
    # k=4 da una curva que va de ~12 en ratio=0.5 a ~88 en ratio=1.5 (corregido en la v1.2.50: el comentario decia ~18 y ~82)
    k = 4.0
    score = 100.0 / (1.0 + np.exp(-k * (ratio - 1.0)))
    return round(float(score), 1)


def _estado_metrica(metrica: str, actual, mediana) -> tuple[str, Optional[str]]:
    """('ok' | 'descartada' | 'sin dato', motivo) para mostrar por qué una métrica no cuenta."""
    def falta(v):
        return v is None or pd.isna(v)
    if falta(actual) and falta(mediana):
        return "sin dato", "sin valor actual ni mediana"
    if falta(actual):
        return "sin dato", "sin valor actual"
    if falta(mediana):
        return "sin dato", "sin mediana histórica"
    if mediana <= 0 or actual < 0:
        return "descartada", "valor no positivo"
    motivo = motivo_descarte(metrica, actual, mediana)
    if motivo:
        return "descartada", motivo
    return "ok", None


# ---------------------------------------------------------------------------
# SCORE TÉCNICO (RANGO 52 SEMANAS)
# ---------------------------------------------------------------------------

def _score_tecnico(posicion_52s: Optional[float]) -> Optional[float]:
    """
    Convierte la posición en el rango 52 semanas a score 0-100.

    posicion_52s = (precio - mínimo) / (máximo - mínimo), de 0 a 1.
      - 0.0 = precio en el mínimo del año → muy barata por precio → score 100
      - 1.0 = precio en el máximo del año → muy cara por precio  → score 0
      - 0.5 = mitad del rango → neutro → score 50
    """
    if posicion_52s is None or pd.isna(posicion_52s):
        return None
    # Inversión lineal simple: score = (1 - posicion) * 100
    return round((1.0 - posicion_52s) * 100.0, 1)


# ---------------------------------------------------------------------------
# SCORE FUNDAMENTAL POR EMPRESA
# ---------------------------------------------------------------------------

def _score_fundamental(row: dict, sector: str) -> tuple[Optional[float], int, int]:
    """
    Calcula el score fundamental ponderado para una empresa en su sector.

    Retorna:
      - score_fundamental (0-100) o None si no hay suficientes métricas
      - metricas_usadas: cantidad de métricas que aportaron al score
      - metricas_total: cantidad de métricas del sector
    """
    if sector not in SECTOR_CONFIG:
        return None, 0, 0

    config = metricas_de(row, sector)   # v1.2.44: puede traer el PEG si es creible para esta empresa
    metricas_total = len(config)

    scores_ponderados = []
    peso_acumulado = 0.0
    metricas_usadas = 0

    for metrica, peso in config.items():
        actual_key = f"{metrica}_actual"
        mediana_key = f"{metrica}_mediana"

        actual = row.get(actual_key)
        mediana = row.get(mediana_key)

        score = _score_metrica(actual, mediana, metrica)

        if score is not None:
            peso = peso * factor_historia(row, metrica)    # v1.2.50: con solo 3 años de historia la métrica pesa la mitad
            scores_ponderados.append(score * peso)
            peso_acumulado += peso
            metricas_usadas += 1

    if metricas_usadas < MIN_METRICAS_DEL_SECTOR or peso_acumulado == 0:
        return None, metricas_usadas, metricas_total

    # Renormalizar por el peso acumulado (por si faltan métricas)
    score_fund = sum(scores_ponderados) / peso_acumulado
    return round(score_fund, 1), metricas_usadas, metricas_total


# ---------------------------------------------------------------------------
# SCORE TOTAL Y CATEGORÍA
# ---------------------------------------------------------------------------

def calcular_score(row: dict, sector: str) -> dict:
    """
    Calcula el score total y asigna categoría de color para una empresa.

    Retorna dict con:
      - score_fundamental, score_tecnico, score_total
      - metricas_usadas, metricas_total
      - categoria, color_hex, emoji
      - detalle: dict con score individual por métrica
    """
    resultado = {
        "score_fundamental": None,
        "score_tecnico": None,
        "score_total": None,
        "metricas_usadas": 0,
        "metricas_total": 0,
        "categoria": CATEGORIA_GRIS[0],
        "color_hex": CATEGORIA_GRIS[1],
        "emoji": CATEGORIA_GRIS[2],
        "detalle": {},
    }

    # Score fundamental
    score_fund, usadas, total = _score_fundamental(row, sector)
    resultado["metricas_usadas"] = usadas
    resultado["metricas_total"] = total

    # Score técnico
    score_tec = _score_tecnico(row.get("posicion_52s"))
    resultado["score_tecnico"] = score_tec

    if score_fund is None:
        # Ninguna métrica fundamental usable. Desde la v1.2.51 el rango de 52 semanas no entra al puntaje: sin métricas no hay categoría.
        if TECHNICAL_WEIGHT <= 0 or score_tec is None or sector not in SECTOR_CONFIG:
            return resultado
        score_total = score_tec
    else:
        resultado["score_fundamental"] = score_fund
        # Score total
        if score_tec is not None and TECHNICAL_WEIGHT > 0:
            score_total = (score_fund * FUNDAMENTAL_WEIGHT) + (score_tec * TECHNICAL_WEIGHT)
        else:
            # Si no hay dato técnico, el fundamental es el 100%
            score_total = score_fund

    resultado["score_total"] = round(score_total, 1)

    # Categoría de color
    for umbral, nombre, color, emoji in CATEGORIAS:
        if score_total >= umbral:
            resultado["categoria"] = nombre
            resultado["color_hex"] = color
            resultado["emoji"] = emoji
            break

    # Detalle por métrica (para el panel de desglose)
    if sector in SECTOR_CONFIG:
        for metrica, peso in metricas_de(row, sector).items():
            actual = row.get(f"{metrica}_actual")
            mediana = row.get(f"{metrica}_mediana")
            score_m = _score_metrica(actual, mediana, metrica)
            estado, motivo = _estado_metrica(metrica, actual, mediana)
            resultado["detalle"][metrica] = {
                "actual": actual,
                "mediana": mediana,
                "score": score_m,
                "peso": peso,
                "estado": estado,
                "motivo": motivo,
            }

    return resultado


# ---------------------------------------------------------------------------
# PROCESAR DATAFRAME COMPLETO
# ---------------------------------------------------------------------------

def _num_ok(v) -> bool:
    return v is not None and not pd.isna(v)


def _fuentes_de(row) -> dict:
    f = row.get("fuentes") if hasattr(row, "get") else None
    return f if isinstance(f, dict) else {}


def _mediana_propia_valida(row, metrica: str) -> Optional[float]:
    """
    Mediana historica PROPIA de la empresa si es utilizable; None si falta o es imposible.
    El PEG solo cuenta como propio si viene con historia real (Stock Analysis): en versiones
    anteriores se guardaba el PEG actual (o la mediana del sector) en ese campo.
    """
    med = row.get(f"{metrica}_mediana")
    if not _num_ok(med) or med <= 0:
        return None
    if motivo_descarte(metrica, None, med):
        return None
    if metrica == "peg" and _fuentes_de(row).get("peg") != "Stock Analysis":
        return None
    # v1.2.28: con menos de MIN_ANIOS_MEDIANA_PROPIA anios de historia la mediana propia no es confiable
    anios = row.get("anios_historia")
    n = anios.get(metrica) if isinstance(anios, dict) else None
    if n is not None and n < MIN_ANIOS_MEDIANA_PROPIA:
        return None
    return float(med)


def _actual_valido(row, metrica: str) -> bool:
    a = row.get(f"{metrica}_actual")
    return _num_ok(a) and a > 0 and not motivo_descarte(metrica, a, None)


def _apto_respaldo_sector(row) -> bool:
    """
    El respaldo de sector se aplica cuando el valor ACTUAL tambien es confiable:
    filas bajadas con la version nueva (traen 'fuentes') o empresas de EEUU. Las extranjeras
    viejas del cache pueden tener el valor actual roto (moneda / ADR) hasta que se actualicen.
    """
    if _fuentes_de(row):
        return True
    pais = row.get("pais")
    if not _num_ok(pais):
        return True
    return str(pais) in ("United States", "USA", "US")


def referencias_sector(df: pd.DataFrame, ticker_to_sector: dict = None,
                       referencia: Optional[pd.DataFrame] = None) -> dict:
    """
    {sector: {metrica: valor}}: lo que cuestan "normalmente" las empresas del sector, calculado
    como la mediana de las medianas historicas PROPIAS validas de sus pares (minimo
    SECTOR_MIN_EMPRESAS pares). Para el PEG, si no hay suficientes medianas propias se usa la
    mediana de los PEG actuales de los pares.
    `referencia` suma empresas que no estan en `df` (ej.: al actualizar un solo ticker).
    """
    if ticker_to_sector is None:
        ticker_to_sector = TICKER_TO_SECTOR
    base = df if referencia is None else pd.concat(
        [df, referencia[~referencia["ticker"].isin(df["ticker"])]], ignore_index=True)
    propias: dict = {}
    actuales_peg: dict = {}
    for _, r in base.iterrows():
        sector = ticker_to_sector.get(r.get("ticker", ""), "")
        cfg = SECTOR_CONFIG.get(sector, {}).get("metrics", {})
        for m in cfg:
            v = _mediana_propia_valida(r, m)
            if v is not None:
                propias.setdefault((sector, m), []).append(v)
            if m == "peg" and _num_ok(r.get("peg_actual")) and r["peg_actual"] > 0:
                actuales_peg.setdefault(sector, []).append(float(r["peg_actual"]))
    refs: dict = {}
    for (sector, m), vals in propias.items():
        if len(vals) >= SECTOR_MIN_EMPRESAS:
            refs.setdefault(sector, {})[m] = round(float(np.median(vals)), 4)
    for sector, vals in actuales_peg.items():
        if "peg" not in refs.get(sector, {}) and len(vals) >= SECTOR_MIN_EMPRESAS:
            refs.setdefault(sector, {})["peg"] = round(float(np.median(vals)), 4)
    return refs


def peg_mediana_por_sector(df: pd.DataFrame, ticker_to_sector: dict = None,
                           referencia: Optional[pd.DataFrame] = None) -> dict:
    """Mediana de referencia del PEG por sector (compatibilidad con v1.2.11)."""
    return {sec: m["peg"] for sec, m in referencias_sector(df, ticker_to_sector, referencia).items()
            if "peg" in m}


def valores_actuales_por_sector(df: pd.DataFrame, ticker_to_sector: dict = None,
                                referencia: Optional[pd.DataFrame] = None) -> dict:
    """{(sector, metrica): [(ticker, valor actual valido), ...]} para el puntaje en sombra vs sector."""
    if ticker_to_sector is None:
        ticker_to_sector = TICKER_TO_SECTOR
    base = df if referencia is None else pd.concat(
        [df, referencia[~referencia["ticker"].isin(df["ticker"])]], ignore_index=True)
    pool: dict = {}
    for _, r in base.iterrows():
        sector = ticker_to_sector.get(r.get("ticker", ""), "")
        for m in SECTOR_CONFIG.get(sector, {}).get("metrics", {}):
            if _actual_valido(r, m):
                pool.setdefault((sector, m), []).append((r["ticker"], float(r[f"{m}_actual"])))
    return pool


def puntaje_vs_sector(datos: dict, sector: str, ticker: str, pool: dict) -> dict:
    """
    Puntaje "en sombra" (v1.2.13): la misma cuenta del puntaje oficial, pero comparando cada metrica
    contra la mediana de los valores ACTUALES de sus pares del sector (sin la propia empresa), en
    lugar de su historia. No afecta la categoria oficial: se guarda para medir en el historial
    mensual cual de las dos formas acierta mas.
    """
    vacio = {"score_total_sector": None, "categoria_sector": CATEGORIA_GRIS[0], "metricas_usadas_sector": 0}
    if sector not in SECTOR_CONFIG:
        return vacio
    calc = dict(datos)
    calc["_sin_sustitucion"] = True     # v1.2.50: el puntaje en sombra usa las métricas base (no hay referencia de sector para las nuevas)
    if sector in PEG_CONDICIONAL["sectores"]:
        calc["peg_mediana"] = None      # v1.2.44: el puntaje vs sector no usa el PEG condicional (no hay referencia de sector para el)
    for m in SECTOR_CONFIG[sector]["metrics"]:
        vals = [v for t, v in pool.get((sector, m), []) if t != ticker]
        calc[f"{m}_mediana"] = float(np.median(vals)) if len(vals) >= SECTOR_MIN_EMPRESAS else None
    r = calcular_score(calc, sector)
    return {"score_total_sector": r["score_total"], "categoria_sector": r["categoria"],
            "metricas_usadas_sector": r["metricas_usadas"]}


def aplicar_respaldo_sector(datos: dict, sector: str, refs: dict) -> dict:
    """
    Si a una empresa le falta (o tiene imposible) la mediana historica propia de una metrica
    de su sector, y su valor actual es creible, usa la mediana del sector.
    Modifica `datos` (una copia de trabajo) y devuelve {metrica: valor_usado}.
    """
    usados: dict = {}
    if sector not in SECTOR_CONFIG:
        return usados
    apto = _apto_respaldo_sector(datos)
    for m in SECTOR_CONFIG[sector]["metrics"]:
        # v1.2.50: sin respaldo de sector (Dividend Yield): si la mediana propia no sirve (pocos anios o imposible) la metrica queda sin dato
        # y su peso se reparte entre las demas. Hay que borrarla: el puntaje y el Fair Value leen la mediana tal como esta en la fila.
        if m in SIN_RESPALDO_SECTOR:
            if _mediana_propia_valida(datos, m) is None:
                datos[f"{m}_mediana"] = None
            continue
        # El PEG lo calcula Yahoo/Stock Analysis como cociente de ratios y no se vio roto por moneda
        # o ADR: se permite siempre. Las demas metricas, solo si el valor actual tambien es confiable.
        if not apto and m != "peg":
            continue

        if _mediana_propia_valida(datos, m) is not None or not _actual_valido(datos, m):
            continue
        ref = refs.get(sector, {}).get(m)
        if ref is None:
            continue
        datos[f"{m}_mediana"] = ref
        usados[m] = ref
    return usados


def _grupos_valuacion(dfs, ticker_to_sector: dict) -> dict:
    """{ticker: grupo de valuación} para las filas de los DataFrames dados (v1.5.124). La industria sale de fichas.json (`industria_yahoo`)."""
    from config.sectors import grupo_valuacion
    from data import fichas as _fichas
    fch = _fichas.cargar()[0]
    ganancia = _anios_con_ganancia()
    out = {}
    for d in dfs:
        if d is None or len(d) == 0:
            continue
        for _, r in d.iterrows():
            t = r.get("ticker", "")
            out[t] = grupo_valuacion(t, ticker_to_sector.get(t, ""), r.get("per_actual"),
                                     (fch.get(str(t).upper()) or {}).get("industria_yahoo"), ganancia.get(str(t).upper()))
    return out


def _anios_con_ganancia(estados=None) -> dict:
    """{TICKER: años con resultado neto positivo entre los últimos SOFTWARE_ANIOS_MIRADOS años fiscales con resultados} del archivo histórico
    (data/historico/estados.json). Un año sin el dato no suma ni resta. Empresa sin años guardados: no figura (solo se mira su P/E). v1.5.125."""
    from config.sectors import SOFTWARE_ANIOS_MIRADOS
    if estados is None:
        try:
            from data import historico as _hist
            estados = _hist.leer("estados.json", {}) or {}
        except Exception:  # noqa: BLE001
            return {}
    out = {}
    for t, reg in (estados or {}).items():
        anios = (reg or {}).get("anios") if isinstance(reg, dict) else None
        if not isinstance(anios, dict):
            continue
        con = [a for a in sorted(anios) if isinstance((anios[a] or {}).get("resultados"), dict) and (anios[a]["resultados"])]
        if not con:
            continue
        ult = con[-SOFTWARE_ANIOS_MIRADOS:]
        out[str(t).upper()] = sum(1 for a in ult if _num_ok(anios[a]["resultados"].get("Resultado neto"))
                                  and anios[a]["resultados"]["Resultado neto"] > 0)
    return out


def _sin_dividendo_inseguro(df):
    """(copia de df, {tickers}) con el dividendo y el rendimiento total en blanco y la marca `sin_dividendo_seguridad` en las empresas que pagan
    dividendo (figuran en data/score_dividendo.json) y cuya categoría no es Seguro ni Muy seguro (v1.5.124, decisión de Guille del 13/12/2026).
    Las que no pagan dividendo no figuran en ese archivo y siguen igual (conservan el rendimiento total, que mide recompras)."""
    from config.sectors import DIVIDENDO_SOLO_SI_SEGURO
    from data import score_dividendo as _sd
    if df is None:
        return None, set()
    seg = _sd.cargar().get("datos") or {}
    d = df.copy()
    d["sin_dividendo_seguridad"] = False
    marcados = set()
    for i in d.index:
        t = str(d.at[i, "ticker"] if "ticker" in d.columns else "").upper()
        reg = seg.get(t)
        if isinstance(reg, dict) and reg.get("categoria") not in DIVIDENDO_SOLO_SI_SEGURO:
            for m in ("dividend_yield", "rend_total"):
                for suf in ("_actual", "_mediana"):
                    if f"{m}{suf}" in d.columns:
                        d.at[i, f"{m}{suf}"] = None
            d.at[i, "sin_dividendo_seguridad"] = True
            marcados.add(d.at[i, "ticker"])
    return d, marcados


_REG_E2 = {}


def excluidas_de(ticker) -> dict:
    """Métricas descartadas para una empresa: las de METRICAS_EXCLUIDAS (a mano) más las exclusiones vigentes de la revisión del control E2
    (v1.5.127, data/revision_e2.json)."""
    out = dict(METRICAS_EXCLUIDAS.get(ticker, {}))
    try:
        from data import control_e2 as _E2
        if "r" not in _REG_E2:
            _REG_E2["r"] = _E2.leer()
        out.update(_E2.exclusiones(ticker, registro=_REG_E2["r"]))
    except Exception:  # noqa: BLE001
        pass
    return out


def _por_ventas(datos, resultado, k=1.0):
    """Valoración por ventas (data/valor_ventas.py) sobre `resultado`. k = precio de hoy ÷ precio del cache. El Fair Value (Guille, 25/12/2026) se calcula solo
    con el precio de los datos (k = 1) y queda fijo hasta los próximos, como el de las demás."""
    from data import valor_ventas as _VV
    d0 = datos.get("ventas_ev")
    if not isinstance(d0, dict) or not d0.get("mediana"):
        return resultado
    e = d0.get("ev_cap") if _num_ok(d0.get("ev_cap")) else datos.get("ev_sobre_cap")
    ref = dict(d0, mediana=d0.get("adelantada") or d0["mediana"])      # v1.5.143: con lo que los analistas esperan que venda (data/precio_justo.py)
    d = dict(ref, hoy=d0["hoy"] * factor_metrica("ev_ventas", k, e), mediana=_VV.referencia(ref))
    s, _x = _VV.puntaje({"ventas_ev": d}, _score_metrica)
    if s is None:
        return resultado
    esp = {"esperado": round(d["hoy"] / d0["crece"], 3), "cuenta": round(d0["mediana"] * d["hoy"] / d["mediana"], 3)} if d0.get("adelantada") else {}
    cat = next(c for c in CATEGORIAS if s >= c[0])
    resultado.update({"score_fundamental": s, "score_total": s, "categoria": cat[1], "color_hex": cat[2], "emoji": cat[3], "metricas_usadas": 1,
                      "metricas_total": 1, "por_ventas": True,
                      "detalle": {"ev_ventas": {"actual": round(d["hoy"], 3), "mediana": d0["mediana"], "score": s, "estado": "ok", "motivo": None, **esp}}})
    if k == 1.0:
        resultado["fair_value"] = _VV.fair_value(datos.get("precio_actual"), dict(ref, ev_cap=e))
    return resultado


def _con_lo_que_esperan(fila, resultado, a, precio, k=1.0):
    """v1.5.143 (propuesta de Guille, 27/12/2026): cambia en `resultado` (calcular_score con ese precio) el puntaje y la categoría por los que salen con lo que los analistas
    esperan para los próximos 12 meses. `a` = fila["adelanto"]; k = precio ÷ precio del caché. Devuelve los precios por método, para el Fair Value."""
    from data import precio_justo as _PJ
    e = _PJ._k(fila)
    r = _PJ.aplicar(fila, resultado["detalle"], a, precio, (k + e - 1.0) / k)
    if not r:
        return {}
    s, precios = r
    cat = next(c for c in CATEGORIAS if s >= c[0])
    resultado.update({"score_fundamental": s, "score_total": s, "categoria": cat[1], "color_hex": cat[2], "emoji": cat[3]})
    return precios


def _solo_con_la_industria(resultado, usados):
    """True si tiene puntaje y todos los múltiplos que cuentan se comparan con la industria (ninguno con su propia historia)."""
    cuentan = [m for m, d in (resultado.get("detalle") or {}).items() if d.get("score") is not None]
    return bool(resultado.get("score_total") is not None and cuentan and all(m in usados for m in cuentan))


def _por_valor(datos, resultado, monedas=None):
    """Valoración con el valor estimado de data/valor_especial.py (Guille 23/12/2026) sobre `resultado`; suma "fair_value". Sin valor vigente, no toca nada."""
    from data import valor_especial as _VE
    v = _VE.valor(datos.get("ticker"), monedas)
    s = _VE.puntaje(datos.get("precio_actual"), v, _score_metrica)
    if s is None:
        return resultado
    cat = next(c for c in CATEGORIAS if s >= c[0])
    resultado.update({"score_fundamental": s, "score_total": s, "categoria": cat[1], "color_hex": cat[2], "emoji": cat[3], "metricas_usadas": None,
                      "metricas_total": None, "valor_especial": True, "fair_value": v})
    resultado.setdefault("detalle", {})
    return resultado


def score_dataframe(df: pd.DataFrame, ticker_to_sector: dict = None,
                    referencia: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """
    Aplica el scoring a todo el DataFrame de tickers.
    Agrega columnas: score_fundamental, score_tecnico, score_total,
                     categoria, color_hex, emoji, metricas_usadas, metricas_total,
                     fair_value, fair_value_detalle, fair_value_metodos,
                     respaldo_sector, score_total_sector, categoria_sector (puntaje en sombra).

    v1.2.12: si la mediana propia de una metrica falta o es imposible, se compara contra la
    mediana de su sector (ver referencias_sector). Los datos originales de la fila no se pisan:
    el valor usado queda en `detalle[metrica]` y en `respaldo_sector`.
    """
    from data.fetcher import calc_fair_value
    from data import referencias_externas as _rx

    if ticker_to_sector is None:
        ticker_to_sector = TICKER_TO_SECTOR

    # v1.5.124 (Guille, 13/12/2026): se puntúa con el GRUPO DE VALUACIÓN (config/sectors.grupo_valuacion) y el dividendo cuenta solo si el Score de
    # Seguridad del Dividendo es Seguro o Muy seguro. La fila guardada conserva sus datos (la tabla sigue mostrando el dividendo) y el grupo de pantalla
    # en `sector`; el grupo de cálculo queda en `grupo_valuacion` y la marca en `sin_dividendo_seguridad`.
    grupos = _grupos_valuacion([df, referencia], ticker_to_sector)
    df_calc, sin_div = _sin_dividendo_inseguro(df)
    ref_calc = _sin_dividendo_inseguro(referencia)[0] if referencia is not None else None

    try:                                 # v1.5.143 (Guille, 28/12/2026): lo que esperan los analistas, adentro del puntaje y del Fair Value
        from config.ajustes import VALORACION_CON_ANALISTAS as _analistas
    except ImportError:
        _analistas = False
    from data import precio_justo as _PJ

    refs = referencias_sector(df_calc, grupos, ref_calc)
    pool_sombra = valores_actuales_por_sector(df_calc, grupos, ref_calc)

    rows = []
    for (_, row), (_, row_calc) in zip(df.iterrows(), df_calc.iterrows()):
        ticker = row.get("ticker", "")
        sector_pantalla = ticker_to_sector.get(ticker, "")
        sector = grupos.get(ticker, sector_pantalla)
        datos = row.to_dict()
        base_calc = row_calc.to_dict()
        calc = dict(base_calc)
        a_an = _PJ.de(datos) if _analistas else None
        datos.pop("adelanto", None)
        if isinstance(datos.get("ventas_ev"), dict):
            datos["ventas_ev"] = {c: v for c, v in datos["ventas_ev"].items() if c not in ("adelantada", "crece")}
            if a_an and (v_an := _PJ.ventas_adelantadas(datos["ventas_ev"], a_an, float(datos["precio_actual"]))):
                datos["ventas_ev"].update(adelantada=round(v_an, 4), crece=a_an["crece"]["ev_ventas"])
        # v1.2.28: metricas excluidas a mano para esta empresa (ver METRICAS_EXCLUIDAS)
        excluidas = excluidas_de(ticker)
        for m in excluidas:
            calc[f"{m}_actual"] = None
            calc[f"{m}_mediana"] = None
        # v1.5.127 (Guille 19/12/2026): escisión en etapa 2 → sin medianas propias (referencia de respaldo) hasta 3 años fiscales puros
        etapa_esc = _num_ok(datos.get("escision_etapa")) and int(datos.get("escision_etapa"))
        if etapa_esc == 2:
            for c in list(calc):
                if c.endswith("_mediana"):
                    calc[c] = None
        # v1.5.54: la referencia de respaldo sale de GuruFocus (PER, P/FCF, P/B, P/S) y Finviz (PEG) por industria, con la franja
        # anti-disparates; lo demás (EV/EBITDA…) sigue con la de la app. Ver data/referencias_externas.py
        refs_emp, origen = _rx.referencias(ticker, refs.get(sector, {}))
        usados = aplicar_respaldo_sector(calc, sector, {sector: refs_emp})
        resultado = calcular_score(calc, sector)
        fv_resultado = calc_fair_value(calc, sector)
        for m, motivo in excluidas.items():
            d = resultado["detalle"].get(m)
            if d is not None:
                d.update({"actual": datos.get(f"{m}_actual"), "mediana": datos.get(f"{m}_mediana"),
                          "score": None, "estado": "descartada", "motivo": motivo})
            desc = fv_resultado.get("fair_value_descartados")
            if isinstance(desc, dict) and m in SECTOR_CONFIG.get(sector, {}).get("metrics", {}):
                desc[m] = motivo
        if etapa_esc == 1:
            # v1.5.127: escisión en etapa 1 → «Datos insuficientes por escisión reciente» (sin puntaje ni Fair Value hasta 4 trimestres propios)
            resultado.update({"score_fundamental": None, "score_total": None, "categoria": CATEGORIA_GRIS[0], "color_hex": CATEGORIA_GRIS[1],
                              "emoji": CATEGORIA_GRIS[2]})
            fv_resultado = {k: (None if k.startswith("fair_value") else v) for k, v in fv_resultado.items()}
        elif etapa_esc != 2 and datos.get("negocio_a_perdida") is True and _solo_con_la_industria(resultado, usados):
            # 25/12/2026 (Guille, Boeing: «ok a todo»): si el negocio pierde y no hay historia propia para comparar, un EBITDA o un flujo apenas positivos contra
            # la industria no dicen nada (Boeing 72,5 contra 12,4; Natera 1.424 contra 35). Va por ventas si pasa los filtros; si no, queda como estaba.
            r_v = _por_ventas(datos, {})
            if not r_v:                        # 25/12/2026 (Anthropic): tampoco tiene historia de ventas → el valor estimado, si lo tiene
                r_v = _por_valor(datos, {})
                if r_v:
                    r_v["detalle"] = {m: dict(d, score=None, estado="descartada", motivo="pierde dinero y no tiene historia propia para comparar")
                                      if d.get("score") is not None else d for m, d in resultado["detalle"].items()}
            if r_v:
                fv_resultado = {k: (None if k.startswith("fair_value") else v) for k, v in fv_resultado.items()}
                fv_resultado["fair_value"] = r_v.pop("fair_value", None)
                resultado.update(r_v)
                usados = {}
        elif resultado["score_total"] is None and datos.get("pierde_dinero") is True:
            _por_ventas(datos, resultado)      # 23/12/2026 (Guille): pierde dinero y ningún múltiplo de su grupo sirve → por ventas, con filtros
            if resultado["score_total"] is not None:
                fv_resultado["fair_value"] = resultado.pop("fair_value", None)
            if resultado["score_total"] is None:
                r_ve = _por_valor(datos, {})   # 23/12/2026 (Guille): si tampoco sirve por ventas, valor estimado (transitorio, hasta que tenga múltiplos)
                if r_ve:
                    fv_resultado["fair_value"] = r_ve.pop("fair_value")
                    r_ve.pop("detalle", None)
                    resultado.update(r_ve)
        if a_an and (resultado["score_total"] is None or resultado.get("valor_especial") is True
                     or (resultado.get("por_ventas") is True and not datos["ventas_ev"].get("adelantada"))):
            a_an = None
        if a_an and resultado.get("por_ventas") is not True:
            fvd = fv_resultado.get("fair_value_detalle") or {}
            pr = _con_lo_que_esperan({**datos, "fair_value_detalle": fvd}, resultado, a_an, float(datos["precio_actual"]))
            if pr:
                fvd = {m: {"precio": pr.get(m, d["precio"]), "peso": d["peso"]} if m in pr else d for m, d in fvd.items()}
                fv_resultado.update(fair_value_detalle=fvd, fair_value=round(sum(d["precio"] * d["peso"] for d in fvd.values()) / sum(d["peso"] for d in fvd.values()), 2))
        fuentes = _fuentes_de(row)
        for m, d in resultado["detalle"].items():
            d["fuente"] = fuentes.get(m)
            d["referencia"] = "sector" if m in usados else "propia"
            if m in usados:
                d["referencia_origen"] = origen.get(m, "app")
        datos_sombra = dict(base_calc)
        for m in excluidas:
            datos_sombra[f"{m}_actual"] = None
            datos_sombra[f"{m}_mediana"] = None
        sombra = puntaje_vs_sector(datos_sombra, sector, ticker, pool_sombra)
        datos.pop("por_ventas", None)
        datos.pop("valor_especial", None)
        rows.append({**datos, "por_ventas": False, "valor_especial": False, **resultado, **fv_resultado, "sector": sector_pantalla, "grupo_valuacion": sector,
                     "sin_dividendo_seguridad": ticker in sin_div, "respaldo_sector": usados, **sombra,
                     **({"adelanto": a_an, "sin_adelanto": None if a_an else _PJ.porque_no(ticker)} if _analistas else {})})

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# v1.5.70: VALORACIÓN CON EL PRECIO DE HOY (decisión de Guille, 16/11/2026)
# ---------------------------------------------------------------------------
# La valuación (medianas, Fair Value) sale de los últimos datos contables y dura hasta el próximo balance; lo que cambia todos los días es el
# precio, y con él los múltiplos y la categoría. Acá se recalcula el puntaje de cada empresa con su precio de hoy, sin bajar nada.

PRECIO_PROPORCIONAL = {"per", "ps", "p_b", "p_fcf", "peg", "p_ffo", "p_affo"}   # se mueven igual que el precio
SEGUN_EV = {"ev_ebitda", "ev_ventas"}                                           # el EV cambia solo en la parte de las acciones (la deuda no)
RENDIMIENTOS = {"dividend_yield", "rend_total"}                                 # el dividendo no cambia: el rendimiento se mueve al revés


def factor_metrica(metrica: str, k: float, ev_sobre_cap=None) -> float:
    """Cuánto cambia el valor actual de `metrica` si el precio se multiplica por `k`.
    EV/EBITDA y EV/Ventas: EV = capitalización + deuda neta; con e = EV / capitalización, el EV nuevo / el viejo = (k + e − 1) / e.
    Ej.: deuda neta igual a la mitad de la capitalización (e = 1,5) y precio +10% (k = 1,1): (1,1 + 0,5) / 1,5 = 1,067 → +6,7%."""
    if metrica in RENDIMIENTOS:
        return 1.0 / k
    if metrica in SEGUN_EV:
        try:
            e = float(ev_sobre_cap)
        except (TypeError, ValueError):
            e = None
        if e is not None and not np.isnan(e) and e > 0:
            return (k + e - 1.0) / e
        return k
    return k


def rescorar_fila(row: dict, monedas: dict = None) -> Optional[dict]:
    """Puntaje de una fila del cache con su precio de hoy (`precio_actual`) en lugar del del cache (`precio_cache`).
    Usa las mismas métricas y las mismas medianas (propias o de respaldo) que el cache; solo mueve los valores actuales.
    Devuelve el resultado de calcular_score o None si no corresponde (sin precio nuevo, sin detalle, o el precio cambiaría
    qué métricas se usan: en ese caso queda la categoría del cache)."""
    try:
        p0, p1 = float(row.get("precio_cache")), float(row.get("precio_actual"))
    except (TypeError, ValueError):
        return None
    if not (p0 > 0 and p1 > 0) or np.isnan(p0) or np.isnan(p1):
        return None
    if _num_ok(row.get("escision_etapa")) and int(row.get("escision_etapa")) == 1:
        return None                     # v1.5.127: «Datos insuficientes por escisión reciente» no se rehace con el precio de hoy
    k = p1 / p0
    if row.get("por_ventas") is True:
        r = _por_ventas(row, {}, k)
        return r or None
    if row.get("valor_especial") is True:
        r = _por_valor(row, {"detalle": row.get("detalle")}, monedas)
        return r if r.get("score_total") is not None else None
    gv = row.get("grupo_valuacion")      # v1.5.124: el grupo de cálculo (el de pantalla queda en `sector`)
    sector = (gv if isinstance(gv, str) and gv else None) or row.get("sector") or TICKER_TO_SECTOR.get(row.get("ticker", ""), "")
    det = row.get("detalle")
    if sector not in SECTOR_CONFIG or not isinstance(det, dict) or not det:
        return None
    calc = dict(row)
    ev_cap = row.get("ev_sobre_cap")
    for m, d in det.items():
        a = d.get("actual") if isinstance(d, dict) else None
        calc[f"{m}_actual"] = (float(a) * factor_metrica(m, k, ev_cap)) if _num_ok(a) else None
        calc[f"{m}_mediana"] = d.get("mediana") if isinstance(d, dict) else None
    for m in excluidas_de(row.get("ticker", "")):
        calc[f"{m}_actual"] = None
        calc[f"{m}_mediana"] = None
    r = calcular_score(calc, sector)
    usadas_cache = row.get("metricas_usadas")
    if r["score_total"] is None or set(r["detalle"]) != set(det) or (_num_ok(usadas_cache) and int(usadas_cache) != r["metricas_usadas"]):
        return None
    for m, d in r["detalle"].items():          # se conservan las marcas del cache (fuente, referencia, descartadas a mano)
        viejo = det.get(m) or {}
        for clave in ("fuente", "referencia", "referencia_origen"):
            if clave in viejo:
                d[clave] = viejo[clave]
        if viejo.get("estado") == "descartada":
            d.update({"actual": viejo.get("actual"), "mediana": viejo.get("mediana"), "score": None,
                      "estado": "descartada", "motivo": viejo.get("motivo")})
    if isinstance(row.get("adelanto"), dict):
        _con_lo_que_esperan(row, r, row["adelanto"], p1, k)
    return r


def zona_razonable(row: dict) -> Optional[tuple]:
    """(desde, hasta): los precios entre los que la app llama a la empresa «Razonablemente Valuada», con sus mismos múltiplos y medianas (26/12/2026). No es un
    margen de error: es la franja amarilla dicha en dólares, así que nunca puede contradecir al color. None si no se puede calcular (o si no va por múltiplos)."""
    if row.get("por_ventas") is True or row.get("valor_especial") is True or not _num_ok(row.get("precio_actual")):
        return None
    hoy = float(row["precio_actual"])
    f = dict(row, precio_cache=hoy)
    e, p0 = row.get("ev_sobre_cap"), row.get("precio_cache")
    if _num_ok(e) and _num_ok(p0) and float(p0) > 0 and row.get("precio_en_vivo"):      # el detalle ya va con el precio de hoy: el EV ÷ capitalización, también
        k0 = hoy / float(p0)
        f["ev_sobre_cap"] = (k0 + float(e) - 1.0) / k0

    def puntos(precio):
        r = rescorar_fila(dict(f, precio_actual=precio))
        return None if r is None else r["score_total"]

    def borde(corte):          # el precio en que el puntaje cruza el corte (baja cuando el precio sube)
        s = puntos(hoy)
        if s is None:
            return None
        sube, a = s >= corte, hoy
        for _ in range(140):
            b = a * (1.04 if sube else 1 / 1.04)
            s = puntos(b)
            if s is None:
                return None
            if (s < corte) if sube else (s >= corte):
                break
            a = b
        else:
            return None
        lo, hi = min(a, b), max(a, b)
        for _ in range(14):
            m = (lo * hi) ** 0.5
            s = puntos(m)
            if s is None:
                return None
            lo, hi = (m, hi) if s >= corte else (lo, m)
        return (lo * hi) ** 0.5

    desde, hasta = borde(58), borde(42)
    return (desde, hasta) if desde and hasta else None


def rescorar_con_precios(df: pd.DataFrame, monedas: dict = None) -> tuple:
    """Copia de `df` (ya pasado por precios_vivos.aplicar_precios) con puntaje y categoría recalculados con el precio de hoy en las filas con
    precio en vivo. El puntaje y la categoría del cache quedan en `score_cache` y `categoria_cache`. Devuelve (df, cantidad_que_cambió_de_categoría)."""
    if df is None or len(df) == 0 or "precio_cache" not in df.columns:
        return df, 0
    df = df.copy()
    if "score_cache" not in df.columns:
        df["score_cache"] = df.get("score_total")
        df["categoria_cache"] = df.get("categoria")
    if "precio_en_vivo" not in df.columns:
        return df, 0
    cambios = 0
    for i in df.index:
        if not bool(df.at[i, "precio_en_vivo"]):
            continue
        r = rescorar_fila(df.loc[i].to_dict(), monedas)
        if r is None:
            continue
        if r["categoria"] != df.at[i, "categoria_cache"]:
            cambios += 1
        for c in ("score_fundamental", "score_total", "categoria", "color_hex", "emoji", "metricas_usadas"):
            df.at[i, c] = r[c]
        df.at[i, "detalle"] = r["detalle"]
        if "fair_value" in r:                  # valor estimado de las que valen por sus monedas: sigue al precio de Bitcoin y Ether de hoy
            df.at[i, "fair_value"] = r["fair_value"]
    return df, cambios


# ---------------------------------------------------------------------------
# UTILIDADES DE VISUALIZACIÓN
# ---------------------------------------------------------------------------

def get_categoria_label(score: Optional[float]) -> tuple[str, str, str]:
    """
    Dado un score, retorna (categoria, color_hex, emoji).
    Útil para tests y generación de leyendas.
    """
    if score is None:
        return CATEGORIA_GRIS

    for umbral, nombre, color, emoji in CATEGORIAS:
        if score >= umbral:
            return nombre, color, emoji

    return CATEGORIA_GRIS


def leyenda_categorias() -> list[dict]:
    """Retorna la leyenda completa para mostrar en la app."""
    leyenda = []
    thresholds = [
        ("🟢", "PODRÍA ESTAR INFRAVALORADA",   "#15803d", "Score ≥ 70"),
        ("🟩", "TENDENCIA A INFRAVALORADA",    "#82b93f", "Score 58–69"),
        ("🟡", "PARECE BIEN VALUADA",          "#eab308", "Score 42–57"),
        ("🟠", "TENDENCIA A SOBREVALORADA",    "#f97316", "Score 30–41"),
        ("🔴", "PODRÍA ESTAR SOBREVALORADA",   "#dc2626", "Score < 30"),
        ("⚫", "DATOS INSUFICIENTES",          "#6e7781", "Sin métricas ni rango de 52 semanas"),
    ]
    for emoji, nombre, color, rango in thresholds:
        leyenda.append({
            "emoji": emoji,
            "nombre": nombre,
            "visible": nombre_visible(nombre),
            "color": color,
            "rango": rango,
        })
    return leyenda
