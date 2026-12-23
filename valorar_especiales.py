"""
Valor estimado de las empresas que pierden dinero y no se pueden valorar por múltiplos ni por ventas (Guille, 23/12/2026).
Lee data/valor_especial_insumos.json (cifras con su fuente) y escribe data/valor_especial.json, que es lo único que lee la app.
Uso: python valorar_especiales.py            (muestra los valores y los guarda)
     python valorar_especiales.py --solo-ver (no guarda)

Tres métodos:
1. monedas: (monedas × precio de hoy + caja − deuda − preferidas) ÷ acciones (mNAV).
2. mina: valor actual del proyecto según su estudio técnico, con el descuento habitual de su etapa (P/NAV), más caja menos deuda.
3. escenarios: flujos a 10 años con tres escenarios ponderados 25/50/25 (Damodaran, «Valuing Young, Start-up and Growth Companies»; McKinsey, «Valuation»):
   - flujos: ventas y resultado del consenso; después el crecimiento se apaga y el margen va hacia el de la industria (Damodaran, enero de 2026).
   - contratos: centros de datos con alquileres firmados (HUT, RIOT): alquiler neto contratado menos lo que falta invertir y la deuda.
   En los dos se descuenta aparte la probabilidad de quiebra a 10 años (S&P, 1981-2024: BB 10 %, B 22 %, CCC 50 %).
Control del 23/12/2026: con 20 empresas sanas la mediana valor ÷ precio da 1,07 (10 usadas para ajustar) y 0,91 (10 de control); 10 de 20 quedan a ±30 %.
La categoría va con tope de un escalón por esa imprecisión.
"""
import datetime as dt
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
INSUMOS = os.path.join(AQUI, "data", "valor_especial_insumos.json")

G_FINAL, ROIC_FINAL = 4.0, 16.0        # crecimiento y retorno sobre el capital a perpetuidad (%)
PRIMA_JOVEN = 2.0                      # puntos sobre el costo de capital de la industria, que se van entre el año 5 y el 10
# probabilidad, parte del crecimiento del consenso, permanencia del crecimiento, parte del margen de la industria, tope de crecimiento
ESCENARIOS = [(.25, .75, .50, .50, .15), (.50, 1.0, .70, 1.0, .30), (.25, 1.1, .85, 1.25, .45)]
TOPE_GRANDES = (.10, .20, .30)         # el mismo tope cuando ya vende miles de millones (ley de los grandes números)


def costo_maduro(p):
    return p["bono_10_anios"] + 4.42 * 0.9


def _flujo(d, p, esc, dw=0.0, dm=1.0):
    _pr, parte, sigue, fm, tope = esc
    rev, ebit, capex = d["ventas"], d["resultado_operativo"], d["inversion_neta"]
    r = [rev[0]]
    for x in rev[1:]:
        r.append(rev[0] + (x - rev[0]) * parte if x > rev[0] else x * (1 if parte >= 1 else .9))
    n, gt = len(rev), G_FINAL / 100
    e = [b / v for b, v in zip(ebit, rev)]
    g = min(rev[-1] / rev[-2] - 1, tope / sigue)
    while len(r) < 11:
        g = gt + (g - gt) * sigue
        r.append(r[-1] * (1 + g))
    meta = d["margen_industria"] * dm * fm / 100
    m = [e[i] if i < n else e[-1] + (meta - e[-1]) * min(1, (i - n + 1) / (8 - n + 1 if n < 8 else 1)) for i in range(11)]
    w0, wf = d["costo_capital"] + PRIMA_JOVEN + dw, min(costo_maduro(p), d["costo_capital"]) + dw
    pv, f, perdida = 0.0, 1.0, 0.0
    for i in range(1, 11):
        f /= 1 + (w0 if i <= 5 else w0 + (wf - w0) * (i - 5) / 5) / 100
        op, imp = r[i] * m[i], 0.0
        if op < 0:
            perdida -= op
        else:
            u = min(perdida, op * .8)
            perdida -= u
            imp = (op - u) * .25
        inv = capex[i] if i < len(capex) else (r[i] - r[i - 1]) / d["ventas_sobre_capital"]
        pv += (op - imp - inv) * f
    nt = r[-1] * (1 + gt) * m[-1] * .75
    return pv + (nt * (1 - G_FINAL / ROIC_FINAL) / ((wf - G_FINAL) / 100) * f if nt > 0 else 0)


def flujos(d, p, **k):
    esc = [e[:4] + (t,) for e, t in zip(ESCENARIOS, TOPE_GRANDES)] if d.get("grande") else ESCENARIOS
    v = [max(0, (_flujo(d, p, e, **k) + d["caja_neta"]) / d["acciones"]) for e in esc]
    q = d["prob_quiebra"]
    return sum(e[0] * x for e, x in zip(esc, v)) * (1 - q) + q * .5 * max(0, d["caja_neta"]) / d["acciones"], v


def contratos(d, p, dw=0.0, dm=1.0):
    neto = d["caja_neta"] + d.get("btc", 0) * p["monedas"]["BTC"] / 1e6

    def uno(tasa, renueva, sobrecosto, atraso):
        v = 0.0
        for alquiler, ini, anios in d["tramos"]:
            v += sum(alquiler * (1 - .21 * .7) * 1.02 ** (y - 1) / (1 + tasa) ** (ini + atraso + y - .5) for y in range(1, anios + 1))
            v += alquiler * 1.02 ** anios * renueva / tasa * .79 / (1 + tasa) ** (ini + atraso + anios)
        v -= d["inversion_pendiente"] * sobrecosto / (1 + tasa) ** .75 + d["gastos_centrales"] * (1 - (1 + tasa) ** -15) / tasa
        return max(0, (v + neto) / d["acciones"])
    t = dw / 100
    v = [uno(.10 + t, 0, 1.15 / dm, 1), uno(.085 + t, .4, 1 / dm, .5), uno(.07 + t, .7, 1 / dm, 0)]
    return (.25 * v[0] + .5 * v[1] + .25 * v[2]) * (1 - d["prob_quiebra"]), v


def _entre(x, tabla):
    tabla = sorted(tabla)
    for (a, u), (b, w) in zip(tabla, tabla[1:]):
        if x <= b or (b, w) == tabla[-1]:
            return u + (w - u) * (x - a) / (b - a)


def ng(d, p):
    f = lambda pn, o=None: (_entre(o or p["oro_promedio_3_anios"], d["van"]) * pn + d["caja"]) / d["acciones"]
    a, b, c = d["p_nav"]
    return f(b), [f(a), f(b), f(c)], [f(b, 3000), f(b, p["oro"]), f(a), f(c)]


def lac(d, p):
    def f(litio, r=.08):
        ops = sum(((litio * .97 - d["costo"]) * d["toneladas"] / 1e6 * .75 - d["sostenimiento"] * .75) / (1 + r) ** (d["arranque"] + y - .5) for y in range(1, 41))
        jv = ops - d["inversion_pendiente"] / (1 + r) ** .5 - d["deuda_proyecto"] + d["caja_proyecto"]
        return max(0, (d["parte"] * jv + d["caja_matriz"]) / d["acciones"])
    b, m, a = (f(x) for x in p["litio"])
    return (b + 2 * m + a) / 4, [b, m, a], [b, f(14000), f(16000), a]


def lar(d, p):
    def f(litio, r=.11):
        e = ((litio * .95 - d["costo"]) * d["toneladas"] / 1e6) * .75 - d["sostenimiento"]
        e1 = d["parte"] * sum(e / (1 + r) ** (y - .5) for y in range(1, 36)) - d["deuda_operadora"]
        k = .08 / r                    # las etapas futuras, a una tasa mayor que la de su estudio
        (pe, p2, pp) = d["p_nav"]
        return (pe * e1 + p2 * k * d["parte"] * _entre(litio, d["van_etapa_2"]) + pp * k * d["parte_ppg"] * _entre(litio, d["van_ppg"]) + d["caja_matriz"]) / d["acciones"]
    b, m, a = (f(x) for x in p["litio"])
    return (b + 2 * m + a) / 4, [b, m, a], [b, f(14000), f(p["litio"][1], .14), a]


def calcular(ins):
    """{ticker: registro para data/valor_especial.json}, con el rango al mover los supuestos (interno, para el control de cada trimestre)."""
    p, out = ins["generales"], {}
    for t, d in ins["empresas"].items():
        reg = {"metodo": d["metodo"], "fecha": d["fecha"]}
        if d["metodo"] == "monedas":
            v = lambda x: (sum(n * p["monedas"][k] * x for k, n in d["monedas"].items()) / 1e6 + d["neto"]) / d["acciones"]
            reg.update(monedas=d["monedas"], neto=d["neto"], acciones=d["acciones"])
            val, esc, mov = v(1), [v(.9), v(1), v(1.1)], [v(.9), v(1.1)]
        elif d["metodo"] == "mina":
            val, esc, mov = {"NG": ng, "LAC": lac, "LAR": lar}[t](d, p)
        else:
            fn = contratos if d["metodo"] == "contratos" else flujos
            val, esc = fn(d, p)
            mov = [fn(d, p, **k)[0] for k in (dict(dw=1), dict(dw=-1), dict(dm=.8 if fn is flujos else 1 / 1.1), dict(dm=1.2 if fn is flujos else 1 / .9))]
        reg.update(valor=round(val, 2), escenarios=[round(x, 2) for x in esc], rango=[round(min(mov + [val]), 2), round(max(mov + [val]), 2)])
        out[t] = reg
    return out


def main():
    with open(INSUMOS, encoding="utf-8") as f:
        ins = json.load(f)
    datos = calcular(ins)
    for t, r in datos.items():
        print(f"{t:5} {r['metodo']:10} valor {r['valor']:8.2f}   escenarios {r['escenarios']}   rango {r['rango']}")
    if "--solo-ver" not in sys.argv:
        from data import valor_especial as VE
        with open(VE.RUTA, "w", encoding="utf-8") as f:
            json.dump({"nota": "Lo escribe valorar_especiales.py. Uso interno: los supuestos no se muestran en pantalla.", "calculado": dt.date.today().isoformat(),
                       "monedas": ins["generales"]["monedas"], "datos": datos}, f, ensure_ascii=False, indent=1)
        print("Guardado en data/valor_especial.json. Falta: python rescorar_cache.py")


if __name__ == "__main__":
    main()
