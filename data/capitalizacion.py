"""
Capitalización de cada año y fusiones recientes (23/12/2026; salió del control que pidió Guille: «¿el resto de las empresas… también fueron revisadas de
acuerdo a este último hallazgo?»). Dos errores de lectura que inflaban o achicaban los múltiplos propios de la app:

1) Años de la mediana. La app arma la capitalización de cada año con precio × acciones de Yahoo. Falla si Yahoo descontó un negocio separado del precio
   viejo (3M), si trae las acciones de un año en otra unidad (Cemex 2023 y 2024 al doble, Televisa 2022 y 2023 a la mitad) o si la empresa emitió o recompró
   muchas acciones después del último balance (Harley). Si se aleja más de 10 % de la que publica Stock Analysis a esa misma fecha, va la de Stock Analysis.
   No corre en las escisiones grandes (data/escisiones.json): ahí los años ya vienen sin el negocio separado, precio y resultados.

2) Fusiones recientes (data/fusiones.json, con documento). Mientras el último balance sea anterior a la fusión, los resultados de 12 meses son de la empresa
   de antes: el valor en bolsa que les corresponde es el de las acciones de antes (Kimberly-Clark: 332,6 millones, no los 613,7 que quedaron al comprar
   Kenvue). Numerador y denominador, de la misma empresa.
"""
import datetime as _dt
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_FUSIONES = os.path.join(AQUI, "fusiones.json")
TOLERANCIA = 0.10          # más de 10 % de diferencia: error de lectura (redondeos y fechas de cierre mueven hasta 5-8 %)
TOLERANCIA_ESCISION = 0.02  # escisiones chicas registradas (3M, Danaher, S&P Global, Unilever): se sabe que Yahoo puede haber tocado el precio viejo
DIAS = 20                  # mismo cierre fiscal
AVISO = 0.10               # todos los años corridos en la misma proporción: posible fusión o emisión sin registrar
SIN_CAMBIO = {"TSM": "el ADR cotizó en 2024 y 2025 cerca de 20 % arriba de la acción de Taipéi; la app compara siempre contra el precio del ADR",
              "BPA11": "Stock Analysis cuenta mal las acciones de los units de BTG Pactual (data/bolsas.py, ACCIONES_POR_UNIT)"}
# 25/12/2026: el ADR de SK hynix cotiza en el Nasdaq 30 a 50 % más caro que su acción de Corea (medido del 10/07 al 24/12/2026). Stock Analysis hace los
# múltiplos de hoy con el valor en bolsa de Corea y el P/E con el precio del ADR: todos van al precio del ADR, que es el que paga quien compra el CEDEAR.
PRIMA_ADR = {"SKHY"}
POR_CAPITALIZACION = ("p_fcf", "p_b", "ps", "ev_ventas")      # múltiplos de hoy de Stock Analysis que usan la capitalización total (su P/E va por acción)
_CACHE = {}


def _json(ruta, clave):
    if clave not in _CACHE:
        try:
            with open(ruta, encoding="utf-8") as f:
                _CACHE[clave] = json.load(f)
        except (OSError, ValueError):
            _CACHE[clave] = {}
    return _CACHE[clave]


def _fecha(x):
    if isinstance(x, _dt.datetime):
        return x.date()
    if isinstance(x, _dt.date):
        return x
    try:
        return _dt.date.fromisoformat(str(x)[:10])
    except (TypeError, ValueError):
        return None


def fusion(ticker, ultimo_balance, reg=None):
    """Cuántas veces las acciones de antes son las de hoy (1,845 en KMB) si la fusión es posterior al último balance; si no, 1."""
    r = ((reg if reg is not None else _json(RUTA_FUSIONES, "f")).get("fusiones") or {}).get(str(ticker or "").upper())
    fin, fecha = _fecha(ultimo_balance), _fecha((r or {}).get("fecha"))
    if not r or not fin or not fecha or fin >= fecha:
        return 1.0
    return (r["acciones_antes"] + r["acciones_emitidas"]) / r["acciones_antes"]


def acciones_despues(ticker, reg=None):
    """Acciones en circulación después de la fusión registrada (en unidades), o None."""
    r = ((reg if reg is not None else _json(RUTA_FUSIONES, "f")).get("fusiones") or {}).get(str(ticker or "").upper())
    return (r["acciones_antes"] + r["acciones_emitidas"]) * 1e6 if r else None


def incluye(ticker, c, acciones_hoy, reg=None):
    """True si la capitalización de una fuente ya cuenta las acciones nuevas (Yahoo tardó varios días en sumar las de Sysco)."""
    r = ((reg if reg is not None else _json(RUTA_FUSIONES, "f")).get("fusiones") or {}).get(str(ticker or "").upper())
    return bool(r and c > 1 and acciones_hoy and acciones_hoy / 1e6 > r["acciones_antes"] * (1 + c) / 2)


def anuales(ticker, datos=None):
    """{fecha de cierre: capitalización en dólares} de Stock Analysis (data/limpieza_sa.json)."""
    if datos is None:
        from data import limpieza
        if "sa" not in _CACHE:
            _CACHE["sa"] = limpieza.leer().get("datos") or {}
        datos = _CACHE["sa"]
    return {k: v for k, v in ((datos.get(ticker) or {}).get("cap") or {}).items() if v and k != "hoy"}


def del_anio(ticker, fin, cap_app, datos=None):
    """(capitalización de ese cierre, True si se reemplazó la de la app)."""
    from data import escisiones as ESC
    if (ESC.registro(ticker) and not ESC.chica(ticker)) or ticker in SIN_CAMBIO:
        return cap_app, False
    f = _fecha(fin)
    if not f or not cap_app or cap_app <= 0:
        return cap_app, False
    for k, v in anuales(ticker, datos).items():
        if abs((_fecha(k) - f).days) <= DIAS:
            return (v, True) if abs(cap_app / v - 1) > (TOLERANCIA_ESCISION if ESC.registro(ticker) else TOLERANCIA) else (cap_app, False)
    return cap_app, False


def ajustar_hoy(fila, x=None):
    """Fusión reciente: múltiplos de hoy de Stock Analysis que usan la capitalización total, llevados a las acciones de antes. Reversible."""
    c, antes, t = fila.get("fusion_registrada"), {}, fila.get("ticker")
    cap, pr = ((x or {}).get("cap") or {}).get("hoy"), fila.get("precio_actual")
    if t in PRIMA_ADR and cap and fila.get("market_cap"):
        c = cap / fila["market_cap"]                    # menos de 1: el valor en bolsa de Corea sobre el del ADR
        pr = None
        ps = fila.get("ps_actual")
        for m in POR_CAPITALIZACION:
            y = fila.get(f"{m}_actual")
            if isinstance(y, (int, float)) and y == y and str((fila.get("fuentes") or {}).get(m, "")).startswith("Stock Analysis"):
                antes[f"{m}_actual"] = y
                # valor de la empresa ÷ ventas: la deuda y la caja no cambian, solo se corre el valor en bolsa
                fila[f"{m}_actual"] = round(y / c, 3) if m != "ev_ventas" else round(y + (ps or 0) * (1 / c - 1), 3)
    if isinstance(c, (int, float)) and c == c and c > 1 and cap and pr and incluye(t, c, cap / pr):
        for m in POR_CAPITALIZACION:
            y = fila.get(f"{m}_actual")
            if isinstance(y, (int, float)) and y == y and str((fila.get("fuentes") or {}).get(m, "")).startswith("Stock Analysis"):
                antes[f"{m}_actual"] = y
                fila[f"{m}_actual"] = round(y / c, 3)
    if antes:
        fila["ajuste_fusion"] = antes


def deshacer(fila):
    for k, v in (fila.get("ajuste_fusion") or {}).items() if isinstance(fila.get("ajuste_fusion"), dict) else ():
        fila[k] = v
    if "ajuste_fusion" in fila:
        fila["ajuste_fusion"] = None


VARIAS_CLASES = {"BX": "su ganancia es solo la de la clase que cotiza y la capitalización suma todas"}
IDENTIDAD = (0.75, 1.33)


def per_de_hoy(fila, x, filas=None):
    """Control del 23/12/2026 (caso Embraer): el P/E de Stock Analysis tiene que dar lo mismo que capitalización ÷ ganancia de 12 meses de esa misma
    fuente. Si se aleja más de un tercio (ADR con relación vieja), va la cuenta. Devuelve (P/E corregido, texto del aviso) o (None, None)."""
    lim = (fila.get("limpieza") or {}).get("per") if isinstance(fila.get("limpieza"), dict) else None
    v = lim.get("hoy") if lim else fila.get("per_actual")
    n, cap = (((x or {}).get("inc") or {}).get("Net Income to Common") or {}).get("hoy"), ((x or {}).get("cap") or {}).get("hoy")
    if fila.get("ticker") in VARIAS_CLASES or fila.get("ticker") in PRIMA_ADR or fila.get("per_continuas") is True or fila.get("fusion_registrada") or not str(
            (fila.get("fuentes") or {}).get("per", "")).startswith("Stock Analysis") or not isinstance(v, (int, float)) or v != v or not n or n <= 0 or not cap:
        return None, None
    from data import control_e2 as E2
    fx = E2.usd_de_sa(fila, x, filas)
    if not fx:
        return None, None
    cuenta = cap / (n * 1e6 * fx)
    if IDENTIDAD[0] <= v / cuenta <= IDENTIDAD[1]:
        return None, None
    return round(cuenta, 2), (f"P/E de hoy corregido: Stock Analysis daba {v:.1f} y su propia capitalización ÷ ganancia da {cuenta:.1f}. Revisar si cambió la "
                              "relación del ADR (data/adr_relaciones.json) y el ratio del CEDEAR.")


def aviso(ticker, razones):
    """Texto para el mail si TODOS los años quedan corridos en la misma proporción (fusión o emisión reciente sin registrar)."""
    v = [x for x in razones if x]
    if len(v) >= 2 and min(v) > 1 + AVISO and max(v) / min(v) < 1.12:
        return (f"las acciones de hoy son unas {sum(v) / len(v):.2f} veces las del último balance: posible fusión o emisión grande sin registrar en "
                "data/fusiones.json. Para revisar.")
    return None
