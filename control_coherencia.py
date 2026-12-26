# -*- coding: utf-8 -*-
"""
Control de coherencia entre pantallas (24/12/2026): el mismo dato, visto en dos lugares de la app, tiene que dar lo mismo.

Nació porque los controles anteriores rehacían las cuentas de la valoración y del score de dividendos, pero nadie comparaba lo que muestra una solapa
de la ficha con lo que muestra otra (ese día: ingresos en yenes con el signo de dólares en el Resumen de Toyota; payout de 45 % arriba y de 972 % abajo
en los Dividendos de Microsoft; Estados de Petrobras y Embraer en dólares con el rótulo «reales»). No baja nada: lee lo guardado en data/.

    python control_coherencia.py          -> resumen por control y las empresas que no cierran (resultados_coherencia.txt)

Lo que no cierra no siempre es un error: Stock Analysis y Yahoo miden distinto el flujo libre o el patrimonio. Hay que mirarlo y explicarlo.
"""
import datetime as dt
import json
import sys

from data import cifras as CI
from data import historico as H
from data import moneda as MO
from data import paquetes_yahoo as PQ
from data import score_dividendo as SDV
from data import yahoo_extra as YX
from ui import estados_visual as EVIS

TOLERANCIA = 0.15
_n = CI._n


def estados_en_pantalla(t, paquetes, archivo, splits):
    """Los estados como los muestra la ficha cuando Yahoo no contesta (paquete guardado + años del archivo), con la moneda que dice la pantalla."""
    est = ((paquetes.get(t) or {}).get("estados")) or None
    fam = ((est or {}).get("fuentes") or {}).get("familia_ebitda") if isinstance(est, dict) else None
    est = H.estados_completos(t, est, archivo=archivo, splits=splits.get(t, []), misma_definicion=True)
    if isinstance(est, dict) and est:
        est = YX.reparar_roic(YX.ratios_completos(YX.operativo_unico(est, fam)))
        if EVIS.familia(t, est) != "financiera":
            est = YX.deuda_neta_unica(est)
        est = YX.tasa_efectiva(est)
        est = {**est, "moneda": MO.moneda_estados(t, est.get("moneda"))}
    return est or {}


def ultimo(est, parte, nombre):
    """El valor de los 12 meses (o del último año) de una fila de los estados, o None."""
    s = CI._fila(est, parte, nombre)
    return s[0][1] if s else None


def _capitalizacion(row):
    """Valor en bolsa con el que se hicieron los múltiplos (en una fusión reciente, el de las acciones de antes)."""
    mc = _n(row.get("market_cap"))
    return mc / (_n(row.get("fusion_factor")) or 1.0) if mc else None


def _antes(row, m):
    """Múltiplo de hoy antes de la limpieza de lo extraordinario (el limpio es distinto a propósito)."""
    g = row.get("limpieza").get(m) if isinstance(row.get("limpieza"), dict) else None
    return _n(g.get("hoy")) if isinstance(g, dict) else _n(row.get(f"{m}_actual"))


def multiplos(row, est):
    """{control: (lo que muestra Valuación, el valor en bolsa dividido por lo que muestran los Estados)}."""
    fx, cap = (1.0 if (est.get("moneda") or "USD") == "USD" else CI.fx_de(row)), _capitalizacion(row)
    o = {}
    if not fx or not cap or row.get("valor_especial") or row.get("escision_proforma") or row.get("escision_etapa"):
        return o
    neto = "Resultado de operaciones continuas" if row.get("per_continuas") else "Resultado neto para accionistas comunes"
    for clave, mult, parte, fila in (("P/E", "per", "resultados", neto), ("P/S", "ps", "resultados", "Ingresos"),
                                     ("P/FCF", "p_fcf", "flujo", "Flujo de efectivo libre"), ("P/Book", "p_b", "balance", "Patrimonio neto")):
        v, a = ultimo(est, parte, fila), _antes(row, mult)
        if v is None and clave == "P/E":
            v = ultimo(est, parte, "Resultado neto")
        if a and v and v > 0:
            o[clave] = (a, cap / (v * fx))
    return o


def pagado_12m(paq, precio, hoy):
    """Lo que pagó por acción en los últimos 12 meses ÷ precio, en %."""
    u = ((paq or {}).get("dividendos") or {}).get("ultimos") or []
    s = sum(m for f, m in u if f and (hoy - f).days <= 365)
    return 100 * s / precio if s and precio else None


def aumentos(t, paq, lista):
    """Años seguidos de aumentos del dividendo: (lo que muestra la ficha, lo que usa el score, la lista de Guille) o None si no está en la lista."""
    if t not in lista:
        return None
    return (((paq or {}).get("dividendos") or {}).get("trayectoria") or {}).get("anios_crece"), lista[t]


def main(argv=()):
    C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
    P, fecha = PQ.cargar()
    A, S = H.leer("estados.json", {}), H.leer("splits.json", {})
    E = {t: estados_en_pantalla(t, P, A, S) for t in C}
    hoy = dt.datetime.strptime(fecha, "%d/%m/%Y").date() if fecha else dt.date.today()
    L = [f"CONTROL DE COHERENCIA ENTRE PANTALLAS (balances del {fecha}, {len(C)} empresas)"]

    # 1) Resumen: el valor de empresa contra el valor en bolsa, y los ingresos contra el P/S (también dice si el rótulo de la moneda está mal)
    raros = []
    for t, r in C.items():
        ev, mc, ing, ps = CI.ev(r), _n(r.get("market_cap")), CI.ingresos(r, E[t]), _n(r.get("ps_actual"))
        if ev and mc and not .3 < ev / mc < 8:
            raros.append(f"   {t:6} EV {ev / 1e9:,.1f} contra {mc / 1e9:,.1f} de valor en bolsa")
        if ing and ps and _capitalizacion(r) and not .5 < ing[0] / (_capitalizacion(r) / ps) < 2:
            raros.append(f"   {t:6} ingresos {ing[0] / 1e9:,.1f} contra {_capitalizacion(r) / ps / 1e9:,.1f} según el P/S ({E[t].get('moneda')})")
    L += ["", f"1) RESUMEN: valor de empresa e ingresos en dólares. No cierran {len(raros)}"] + raros

    # 2) Valuación contra Estados Financieros
    L += ["", f"2) VALUACIÓN contra ESTADOS FINANCIEROS: múltiplos que se alejan más de {TOLERANCIA:.0%}".replace("%", " %")]
    fuera = {}
    for t, r in C.items():
        for k, (a, b) in multiplos(r, E[t]).items():
            fuera.setdefault(k, []).append((t, a, b, a / b - 1))
    fte = {"P/E": "per", "P/S": "ps", "P/FCF": "p_fcf", "P/Book": "p_b"}
    for k, v in fuera.items():
        malos = sorted((x for x in v if abs(x[3]) > TOLERANCIA), key=lambda x: -abs(x[3]))
        L.append(f"  {k}: {len(malos)} de {len(v)}")
        L += [f"   {t:6} {a:>9.2f} contra {b:>9.2f}  ({d:+.0%}; {(C[t].get('fuentes') or {}).get(fte[k], '')})" for t, a, b, d in malos]

    # 3) Dividendos: lo que se muestra contra lo pagado, y los años de aumentos
    dy = []
    for t, r in C.items():
        a, b = _n(r.get("dividend_yield_actual")), pagado_12m(P.get(t), _n(r.get("precio_actual")), hoy)
        c = 100 * _n(r.get("annual_dividend")) / _n(r.get("precio_actual")) if _n(r.get("annual_dividend")) and _n(r.get("precio_actual")) else None
        if a and b and c and abs(100 * a / b - 1) > .2 and abs(100 * a / c - 1) > .2:
            dy.append(f"   {t:6} se muestra {100 * a:.2f} %  pagó {b:.2f} %  anual ÷ precio {c:.2f} %")
    L += ["", f"3) DIVIDENDOS: el rendimiento que se muestra no es lo pagado ni el anual: {len(dy)}"] + dy
    ls = json.load(open("data/ideas_listas.json", encoding="utf-8"))
    lista = {**ls["aristocratas"]["anios"], **ls["reyes"]["anios"]}
    sd = (json.load(open("data/score_dividendo.json", encoding="utf-8")).get("datos")) or {}
    au = [(t, ((sd.get(t) or {}).get("cifras") or {}).get("aumentos"), lista[t]) for t in C if t in lista]      # 24/12/2026: el número que muestra la ficha (data/aumentos.py)
    mal = [f"{t} {x} contra {y}" for t, x, y in au if x is None or abs(x - y) > 0]
    L += ["", f"4) AÑOS DE AUMENTOS: la ficha contra la lista de Reyes y Aristócratas. No coinciden {len(mal)} de {len(au)}", "   " + " · ".join(mal)]
    sin = [t for t in C if (SDV.de(t) or {}).get("clasificable") and "cifras" not in (SDV.de(t) or {})]
    L += ["", f"5) MÉTRICAS CLAVE DEL DIVIDENDO: {len(sin)} empresas con puntaje no muestran payout de flujo ni deuda (bancos, seguros, sin flujo libre o con más caja que deuda)"]
    # 6) La ganancia por acción de la ficha contra el precio y el P/E (24/12/2026): si no cierran, está mal la unidad (ADR, moneda) o quedó un dato viejo
    from data import control_e2 as E2
    fxs = {}
    for r in C.values():
        v = E2._usd_por_moneda(r)
        if v:
            fxs.setdefault((r.get("moneda_estados") or "USD").upper(), v)
    ga = []
    for t, r in C.items():
        res = E[t].get("resultados") or {}
        fila = next((x[1] for x in res.get("filas") or [] if x[0] == "Ganancia por acción (diluida)"), None)
        eps, pe, fx = (fila or [None])[0], _antes(r, "per"), fxs.get((E[t].get("moneda") or "USD").upper())
        if not eps or eps <= 0 or not pe or not fx:
            continue
        q = r["precio_actual"] / (eps * fx)
        if not 0.87 <= q / pe <= 1.15:
            ga.append((max(q / pe, pe / q), f"   {t:6} precio ÷ ganancia por acción {q:.1f} contra P/E {pe:.1f}  ({eps:g} {E[t].get('moneda')}{'; negocio que sigue' if r.get('per_continuas') else ''})"))
    L += ["", f"6) GANANCIA POR ACCIÓN: no cierra con el precio y el P/E en {len(ga)}"] + [x[1] for x in sorted(ga, reverse=True)]
    txt = "\n".join(L)
    print(txt)
    with open("resultados_coherencia.txt", "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
