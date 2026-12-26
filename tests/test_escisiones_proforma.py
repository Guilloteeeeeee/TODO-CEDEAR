"""Escisiones grandes con los números sin el negocio separado (idea de Guille, 23/12/2026): HON, FDX, DD. Y los años viejos de las escisiones chicas."""
import datetime as dt
import json
import os
import sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
os.chdir(R)
from data import escisiones as ESC  # noqa: E402
from scoring import engine as EN  # noqa: E402
from ui import ficha as FI, tabla_visual as TV  # noqa: E402
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print("OK " if c else "MAL", t)


J = json.load(open("data/escisiones_proforma.json", encoding="utf-8"))
B = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
chk(set(J["empresas"]) == {"HON", "FDX", "DD", "IP"} and all(e["fuentes"] and e["cuenta"] and e["estimado"] and len(e["anios"]) >= 3 for e in J["empresas"].values()),
    "cada empresa con 3 años, su cuenta, lo estimado y sus fuentes")
f = dt.date.fromisoformat(J["empresas"]["HON"]["cargado"])
m = ESC.multiplos_proforma("HON", 230.0, hoy=f)
chk(abs(m["per"][0] - 230 * 317.36 / 1893) < 0.01 and m["per"][1] == 43.76 and 22 < m["ev_ebitda"][1] < 25, f"HON: P/E y EV/EBITDA contra su historia sin Aerospace {m['per'][:2]}")
chk(ESC.multiplos_proforma("HON", 230.0, hoy=f + dt.timedelta(days=201)) is None and ESC.multiplos_proforma("KO", 90.0) is None, "vence a los 200 días y no toca a las demás")
fila = {"ticker": "FDX", "precio_actual": 300.0, "escision_etapa": 1, "per_actual": 9.0, "per_mediana": 8.0, "p_fcf_actual": 5.0, "p_fcf_mediana": 6.0, "ev_ebitda_actual": 1.0,
        "ev_ebitda_mediana": 2.0, "historia_anual": {}, "anios_historia": {}, "ev_sobre_cap": 1.4}
antes = dict(fila)
if ESC.multiplos_proforma("FDX", 300.0):
    ESC.ajustar(fila)
    chk(fila["escision_proforma"] is True and fila["escision_etapa"] is None and fila["p_fcf_actual"] is None and fila["per_actual"] > 14, "la fila sale de la etapa 1")
    ESC.deshacer(fila)
    chk(all(fila[k] == v for k, v in antes.items()) and not fila.get("escision_proforma"), "deshacer vuelve todo a como estaba")
mi = ESC.multiplos_proforma("IP", 28.69, hoy=f)
chk(mi["per"] == (None, None, {}) and 11 < mi["ev_ebitda"][0] < 11.6 and mi["ev_ebitda"][1] == 12.04 and not ESC.chica("IP"), "IP (Guille 23/12/2026): solo EV/EBITDA, con los números sin DS Smith")
for t in ("HON", "FDX", "DD", "IP"):
    r = B[t]
    if r.get("escision_proforma") is True:
        h = FI._tile_valoracion(r)
        chk(r["score_total"] is not None and TV._nivel(r)[0] and FI.LEYENDA_ESCISION in h, f"{t}: con categoría y leyenda ({TV._nivel(r)[1]})")
        n = EN.rescorar_fila(dict(r, precio_cache=100.0, precio_actual=120.0))
        chk(n and n["score_total"] < r["score_total"], f"{t}: sigue al precio de hoy")
from data import capitalizacion as CAP
chk(CAP.del_anio("MMM", "2022-12-31", 53e9, {"MMM": {"cap": {"2022-12-31": 66.3e9}}}) == (66.3e9, True), "3M: el año anterior a la escisión con su precio completo (data/capitalizacion.py)")
_w = B["WDC"]["detalle"]["per"]
chk(f"{_w['mediana']:.1f}x".replace(".", ",") in FI._tile_estadisticas(B["WDC"], {}), "WDC: la referencia que se muestra es la que usa la cuenta")
print(f"\nOK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
