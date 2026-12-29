# -*- coding: utf-8 -*-
"""Zona razonable (Guille, 26/12/2026: «me gusta, de acuerdo»): los precios entre los que la app llama a la empresa «Razonablemente Valuada». Nunca contradice al color,
no se mueve con el precio del día y no va en las de valoración poco confiable. Con los datos guardados."""
import json
import os
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ".")
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", str(t)[:600])


import pandas as pd      # noqa: E402
from scoring import engine as E      # noqa: E402
from ui import ficha as F      # noqa: E402
from scoring.engine import zona_razonable      # noqa: E402

C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
AMARILLO = "PARECE BIEN VALUADA"
Z = {t: F.zona_de(r) for t, r in C.items()}
con = {t: z for t, z in Z.items() if z}
# 1) Está en todas las que no llevan la leyenda, y en ninguna de las que la llevan
EN_EL_TOPE = {t for t, r in C.items() if F.CON_ANALISTAS and not F.leyenda_menos_confiable(r) and r.get("fair_value") and (z := zona_razonable(r)) and not z[0] <= r["fair_value"] <= z[1]}      # con los analistas, el Fair Value llegó a su tope: el rango no se muestra
sin = [t for t, r in C.items() if not F.leyenda_menos_confiable(r) and not Z[t] and t not in EN_EL_TOPE]
chk(not sin and len(EN_EL_TOPE) <= 12, f"sin zona y sin leyenda: {sin}; en el tope: {sorted(EN_EL_TOPE)}")
chk(not [t for t in con if F.leyenda_menos_confiable(C[t])], "ninguna con leyenda lleva zona")
# 2) El precio está adentro si y solo si la categoría es «Razonablemente Valuada»
malas = [(t, z, C[t]["precio_actual"], C[t]["categoria"]) for t, z in con.items() if (z[0] <= C[t]["precio_actual"] <= z[1]) != (C[t]["categoria"] == AMARILLO)]
chk(not malas, f"la zona contradice al color: {malas[:5]}")
# 3) Se corre el precio y la zona queda en el mismo lugar (los balances no cambian); adentro de ella el color es amarillo
for t in ("KO", "GOOGL", "BABA", "XOM", "JPM"):
    r = C[t]
    for f in (0.9, 1.12):
        d = pd.DataFrame([dict(r, precio_cache=r["precio_actual"], precio_actual=r["precio_actual"] * f, precio_en_vivo=True)])
        n = E.rescorar_con_precios(d)[0].iloc[0].to_dict()
        z = E.zona_razonable(n)
        chk(z and all(abs(a / b - 1) < 0.002 for a, b in zip(z, Z[t])), f"{t} con el precio × {f}: {z} contra {Z[t]}")
    for p, s in ((Z[t][0] * 1.01, True), (Z[t][1] * 0.99, True), (Z[t][0] * 0.98, False), (Z[t][1] * 1.02, False)):
        c = E.rescorar_fila(dict(r, precio_cache=r["precio_actual"], precio_actual=p))["categoria"]
        chk((c == AMARILLO) is s, f"{t} a {p:.2f}: {c}")
# 4) Los múltiplos que se contradicen (uno da más del triple que otro) llevan el texto de Guille y ninguna zona
chk(F.LEYENDA_NO_COINCIDEN == "Valoración poco confiable: no hay concordancia entre sus múltiplos.", F.LEYENDA_NO_COINCIDEN)
for t, r in C.items():
    ps = [p for _, _, p, _ in F.metodos_fair_value(r)[0]]
    if F.leyenda_menos_confiable(r) == F.LEYENDA_NO_COINCIDEN:
        chk(max(ps) > 3 * min(ps), f"{t}: {ps}")
chk(F.leyenda_menos_confiable(C["HAPV3"]) == F.LEYENDA_NO_COINCIDEN and F.leyenda_menos_confiable(C["KO"]) == "", "Hapvida sí, Coca-Cola no")
# 5) En pantalla: debajo del Fair Value y en el gráfico; sin zona, nada
h, g = F._tile_valoracion(C["KO"]), F.linea_precios_html(C["KO"])
chk("Rango de Fair Value razonable según nuestras estimaciones" in h and 'class="zr"' in h and "margen de error" in h and "pl-zn" in g and "Rango de Fair Value razonable:" in g, "Coca-Cola la muestra en los dos lugares")
for t in ("HAPV3", "BA", "MSTR", "NATU3"):
    x = F._tile_valoracion(C[t]) + F.linea_precios_html(C[t])
    chk('class="zr"' not in x and 'class="pl-zn"' not in x and "Valoración poco confiable" in x, f"{t}: sin zona y con su leyenda")
print(f"con zona {len(con)} de {len(C)}; ancho medio: {sum((z[1] - z[0]) / C[t]['fair_value'] for t, z in con.items()) / len(con) * 50:.1f} % para cada lado")
print("OK", ok, "MAL", mal)
sys.exit(1 if mal else 0)
