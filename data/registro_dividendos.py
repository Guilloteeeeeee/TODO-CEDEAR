"""
v1.5.118 — Registro de correcciones y datos cargados a mano del Score de Seguridad del Dividendo (Método final, versión 4.0, secciones 6.2 a 6.5).

El archivo data/registro_dividendos.json guarda cada corrección con su fuente, motivo, fecha de carga y vencimiento. La bajada original
(Yahoo, SEC) no se pisa nunca: las correcciones se aplican al calcular.
- pagos: pagos individuales mal copiados por Yahoo (se corrigen o se borran) en la serie en dólares o en la de la bolsa de origen.
- anios: dividendo regular de un año reemplazado (None = sin dato; 0 = no pagó).
- series: historial completo del dividendo regular por año, en la moneda en que la empresa lo fija (reemplaza al de Yahoo).
- recorte_en_curso, variable_declarada, tipos, calificaciones, ganancias_retenidas: decisiones y datos de Guille con su fuente.
- dividendos_pagados (v1.5.118, Guille 08/12/2026): dividendos pagados de 12 meses que Yahoo no trae (CCL, CDE, GFI); vigencia 200 días.
"""
import datetime as _dt
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "registro_dividendos.json")
VIGENCIA_CALIFICACION = 200      # días (sección 6.4): al vencer abre una alerta para verificarla; no la cambia sola
VIGENCIA_DIVIDENDOS = 200        # días: dividendos pagados cargados a mano; al vencer abre una alerta (se renuevan cada trimestre)

_CACHE = {}


def cargar(ruta=None):
    ruta = ruta or RUTA
    if ruta not in _CACHE:
        try:
            with open(ruta, encoding="utf-8") as f:
                _CACHE[ruta] = json.load(f)
        except (OSError, ValueError):
            _CACHE[ruta] = {}
    return _CACHE[ruta]


def corregir_pagos(ticker, pagos, serie, reg=None, solo_errores=False):
    """Pagos [[fecha, monto], ...] con las correcciones del registro para esa serie («dolares» o «local»). `solo_errores`: para lo que se muestra
    en la ficha, que es el total pagado; las de tipo «extraordinario» son para medir el dividendo regular en el score."""
    reg = reg if reg is not None else cargar()
    if serie == "dolares" and pagos:
        # 24/12/2026: los pagos que Yahoo perdió, desde el segundo registro (data/pagos_sa.py); antes de corregir, para que un pago borrado a mano no vuelva
        from data import pagos_sa
        pagos = pagos_sa.completos(ticker, pagos)
    cs = [c for c in reg.get("pagos", []) if c.get("ticker") == ticker and c.get("serie") == serie
          and not (solo_errores and c.get("tipo") == "extraordinario")]
    if not cs or not pagos:
        return pagos
    out = []
    for p in pagos:
        c = next((c for c in cs if str(p[0])[:10] == c["fecha"] and abs(float(p[1]) - c["valor_original"]) < 1e-6), None)
        if c is None:
            out.append(p)
        elif c.get("valor_corregido") is not None:
            out.append([p[0], c["valor_corregido"]])
    return out


def serie(ticker, reg=None):
    return (reg if reg is not None else cargar()).get("series", {}).get(ticker)


def anios(ticker, reg=None):
    return (reg if reg is not None else cargar()).get("anios", {}).get(ticker)


def en_curso(ticker, reg=None):
    return ticker in (reg if reg is not None else cargar()).get("recorte_en_curso", {})


def variable_declarada(ticker, reg=None):
    return ticker in (reg if reg is not None else cargar()).get("variable_declarada", {})


def tipo(ticker, reg=None):
    return (reg if reg is not None else cargar()).get("tipos", {}).get(ticker)


# Escalas de la sección 2.2 (aseguradoras de EE.UU. sin índice de solvencia y brokers sin CET1)
_SP = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+"]
_BEST = ["A++", "A+", "A", "A-", "B++"]


def puntos_calificacion(agencia, calif):
    """S&P: AA− o mejor → 25; A+ a A− → 10; BBB+ o peor → 0. AM Best: A++ o A+ → 25; A o A− → 10; B++ o peor → 0."""
    c = (calif or "").strip().replace("−", "-")
    if (agencia or "").upper().startswith("S&P"):
        if c in _SP[:4]:
            return 25
        if c in ("A+", "A", "A-"):
            return 10
        return 0
    if "BEST" in (agencia or "").upper():
        if c in ("A++", "A+"):
            return 25
        if c in ("A", "A-"):
            return 10
        return 0
    return None


def calificacion(ticker, reg=None, hoy=None):
    """(puntos, registro, vencida) de la calificación cargada, o None."""
    c = (reg if reg is not None else cargar()).get("calificaciones", {}).get(ticker)
    if not c:
        return None
    vencida = False
    try:
        f = _dt.date.fromisoformat((str(c.get("fecha")) + "-01")[:10]) if len(str(c.get("fecha"))) == 7 else _dt.date.fromisoformat(str(c["fecha"])[:10])
        ref = hoy or _dt.date.today()
        vencida = (ref - f).days > VIGENCIA_CALIFICACION
    except (KeyError, ValueError, TypeError):
        pass
    return puntos_calificacion(c.get("agencia"), c.get("calificacion")), c, vencida


def ganancias_retenidas(ticker, reg=None):
    return (reg if reg is not None else cargar()).get("ganancias_retenidas", {}).get(ticker)


def dividendos_pagados(ticker, reg=None, hoy=None):
    """(registro, vencido) de los dividendos pagados de 12 meses cargados a mano, o None (Guille 08/12/2026)."""
    c = (reg if reg is not None else cargar()).get("dividendos_pagados", {}).get(ticker)
    if not c or c.get("valor") is None:
        return None
    vencido = False
    try:
        ref = hoy or _dt.date.today()
        vencido = (ref - _dt.date.fromisoformat(str(c["hasta"])[:10])).days > VIGENCIA_DIVIDENDOS
    except (KeyError, ValueError, TypeError):
        pass
    return c, vencido
