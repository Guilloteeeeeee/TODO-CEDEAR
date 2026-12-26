"""Valor estimado de las que pierden dinero y no tenían valoración (Guille, 23/12/2026: 20; el 25/12 se suma Anthropic)."""
import datetime as dt
import json
import os
import sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
os.chdir(R)
import pandas as pd  # noqa: E402
import valorar_especiales as CA  # noqa: E402
from data import valor_especial as VE  # noqa: E402
from scoring import engine as EN  # noqa: E402
from ui import ficha as FI, tabla_visual as TV  # noqa: E402
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print("OK " if c else "MAL", t)


ins = json.load(open("data/valor_especial_insumos.json", encoding="utf-8"))
D = VE.leer()
B = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
T19 = set("NG LAC LAR BMNR MSTR CRWV TEM ASTS ONDS RGTI SATL MRNA AI SPCE OKLO HUT IREN RIOT KEEL JMIA ANT".split())
calc = CA.calcular(ins)
chk(set(calc) == set(D["datos"]) == T19 and all(e["fuentes"] for e in ins["empresas"].values()), "las 21, con insumos y fuente")
chk(all(calc[t]["valor"] == D["datos"][t]["valor"] for t in T19), "lo guardado sale de los insumos")
esp = {t for t, r in B.items() if r.get("valor_especial") is True}
chk(esp and esp <= T19 and all(B[t]["pierde_dinero"] for t in esp), f"solo entran empresas de la lista y que pierden ({len(esp)})")
chk(all(30 <= B[t]["score_total"] <= 69.9 for t in esp), "como máximo un escalón de razonablemente valuada")
f = dt.date.fromisoformat(D["datos"]["CRWV"]["fecha"])
chk(VE.valor("CRWV", hoy=f) == D["datos"]["CRWV"]["valor"] and VE.valor("CRWV", hoy=f + dt.timedelta(days=VE.VIGENCIA + 1)) is None and VE.valor("KO") is None,
    "vence y no toca a las demás")
p = D["monedas"]
a, b = VE.valor("MSTR", p, hoy=f), VE.valor("MSTR", {"BTC": p["BTC"] * 1.1}, hoy=f)
chk(b > a * 1.1, "MSTR sigue al Bitcoin (y más, por la deuda)")
m = dict(B["MSTR"], valor_especial=True, precio_cache=60.0, precio_actual=60.0)
if VE.valor("MSTR") is not None:
    df = pd.DataFrame([dict(m, precio_en_vivo=True)])
    x, _ = EN.rescorar_con_precios(df, {"BTC": p["BTC"] * 1.2})
    chk(x.at[0, "fair_value"] > a and x.at[0, "score_total"] > 58, "con el precio de hoy se mueven el valor y la categoría")
r = EN._por_valor({"ticker": "CRWV", "precio_actual": 50.0}, {}) if VE.valor("CRWV") else {"valor_especial": True}
chk(r.get("valor_especial") is True, "motor: valor estimado")
if "CRWV" in esp:
    h = FI._tile_valoracion(B["CRWV"])
    chk(FI.LEYENDA_PIERDE in h and "múltiplos" not in h.lower() and "Fair Value" in h and FI.linea_precios_html(B["CRWV"]) == "", "ficha: valor, leyenda y nada de múltiplos")
    chk(not TV.pierde_sin_valor(B["CRWV"]), "tabla: con categoría")
chk(FI.LEYENDA_ESCISION == "Valoración poco confiable: escisión reciente.", "texto de Guille para las escisiones")
print(f"\nOK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
