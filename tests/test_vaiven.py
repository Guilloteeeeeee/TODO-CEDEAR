"""28/12/2026 (Guille: «hacelo y pasame»). El aviso «Valoración menos confiable: beneficios irregulares que no permiten un cálculo fiable.» (data/limpieza.vaiven, ui/ficha.aviso_vaiven)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import af_v4 as A, limpieza as L
from ui import ficha as F
ok = mal = 0
def chk(c, n=""):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL", n)
FILAS = json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]; C = {r["ticker"]: r for r in FILAS}; D = L.leer()["datos"]
# la cuenta, a mano: ganancias 100, 50, 150, 100 (millones) y vale 2.000 → cambios 50, 100, 50; promedio 66,7; 3,33 %
x = {"sin": {"Net Income": {"hoy": 90, "2025": 100, "2024": 150, "2023": 50, "2022": 100}}, "mon": "USD"}; r = {"ticker": "ZZZ", "market_cap": 2e9, "moneda_estados": "USD"}
chk(L.vaiven(r, x, [], None, {}) == 0.0333, L.vaiven(r, x, [], None, {}))
chk(L.vaiven(dict(r, market_cap=4e9), x, [], None, {}) == 0.0167, "el doble de valor en bolsa, la mitad")
chk(L.vaiven(r, {"sin": {"Net Income": {"2025": 100, "2024": 150, "2023": 50}}, "mon": "USD"}, [], None, {}) is None, "con menos de 4 ejercicios no se mide")
chk(L.vaiven(dict(r, sector="REITs"), x, [], None, {}) is None and L.vaiven(dict(r, market_cap=None), x, [], None, {}) is None, "REIT o sin valor en bolsa")
chk(L.vaiven(r, {"sin": {"Net Income": {str(y): v for y, v in zip(range(2019, 2026), (9e6, 9e6, 100, 100, 100, 100, 100))}}, "mon": "USD"}, [], None, {}) == 0, "solo los últimos 5 ejercicios")
# Petrobras: Stock Analysis la publica en reales. Con sus cinco ganancias y el valor en bolsa llevado a reales da lo mismo que la app
p = L._las_del_pe(D["PBR"]); ys = [p[k] for k in sorted(k for k in p if k != "hoy")]; usd = float(__import__("data.control_e2", fromlist=["x"]).usd_de_sa(C["PBR"], D["PBR"], FILAS))
chk(.15 < usd < .25 and abs(sum(abs(b - a) for a, b in zip(ys, ys[1:])) / 4 / (C["PBR"]["market_cap"] / 1e6 / usd) - C["PBR"]["vaiven_ganancia"]) < 1e-3, "Petrobras en reales")
con = {t for t, f in C.items() if F.aviso_vaiven(f)}
chk(all(C[t]["vaiven_ganancia"] >= L.VAIVEN and F.aviso_vaiven(dict(C[t], score_total=60.0)) for t in ("PBR", "VALE", "PFE", "BP", "CCL")) and not {"KO", "PG", "JNJ", "MSFT", "AAPL", "NFLX", "WMT", "BRK-B", "EOAN"} & con, "a quién le toca")
chk(15 <= len(con) <= 60, len(con))
chk(C["SUZ"]["vaiven_ganancia"] > .3 and not F.aviso_vaiven(dict(C["SUZ"], score_total=41.9)) and F.aviso_vaiven(dict(C["SUZ"], score_total=42.0)) and not [t for t in con if C[t]["score_total"] < 42], "en las sobrevaloradas no va")
chk(not [t for t in con if F.leyenda_menos_confiable(C[t]) or C[t].get("score_total") is None], "una sola frase: con la otra leyenda no va")
chk(all(C[t].get("vaiven_ganancia") is not None or t in ("O", "PLD", "WELL", "SPCX", "ANT", "GE") or "REITs" in (C[t].get("grupo_valuacion"), C[t].get("sector")) or F.leyenda_menos_confiable(C[t]) for t in C),
    [t for t in C if C[t].get("vaiven_ganancia") is None])
P = {t: dict(C[t], score_total=60.0) for t in ("PBR", "PFE")}      # con el puntaje fijo: la categoría de hoy se mueve con el precio
for t in P:
    h = F._tile_valoracion(P[t])
    chk(h.count(F.AVISO_VAIVEN) == 1 and F.AYUDA_VAIVEN in h and "poco confiable" not in h, t)
    chk(F.zona_de(P[t]) is None or F.RANGO_FV in h, f"{t} conserva su rango")
chk(F.AVISO_VAIVEN not in F._tile_valoracion(C["KO"]) and "%" not in F.AVISO_VAIVEN + F.AYUDA_VAIVEN, "Coca-Cola no; el método no va en pantalla")
chk("menos confiable" in A.valuacion_hoy_texto(P["PBR"]) and "menos confiable" not in A.valuacion_hoy_texto(C["KO"]), "quien escribe un informe nuevo lo sabe")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
