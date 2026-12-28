"""v1.5.54: referencias de respaldo de GuruFocus (PER, P/FCF, P/B, P/S) y Finviz (PEG) por industria, con franja anti-disparates;
EV/EBITDA con la app; PER de Boeing descartado hasta enero de 2027."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)
from data import referencias_externas as RX
T = RX.tablas()
chk(len(T["gurufocus"].get("industrias", {})) == 55 and len(T["gurufocus"].get("sectores", {})) >= 11, "tabla de GuruFocus (55 industrias, 11 sectores)")
chk(len(T["finviz"].get("industrias", {})) == 144 and len(T["finviz"].get("sectores", {})) == 11, "tabla de Finviz (144 industrias, 11 sectores)")
chk(all(v in T["gurufocus"]["industrias"] for v in RX.INDUSTRIA_GURUFOCUS.values()), "cada industria de Yahoo apunta a un grupo que existe en GuruFocus")
from data import fichas
F, _ = fichas.cargar()
inds = {v.get("industria_yahoo") for v in F.values() if v.get("industria_yahoo")}
chk(inds <= set(RX.INDUSTRIA_GURUFOCUS), f"todas las industrias de la app tienen su grupo de GuruFocus ({sorted(inds - set(RX.INDUSTRIA_GURUFOCUS))})")
# franja
chk(RX.en_franja("per", 23.7) and not RX.en_franja("per", 64.24) and not RX.en_franja("p_fcf", 210.25) and not RX.en_franja("peg", 22.24)
    and not RX.en_franja("per", None), "la franja deja afuera los disparates")
CL = {"UPST": ("Financial Services", "Credit Services"), "HIMS": ("Healthcare", "Drug Manufacturers - Specialty & Generic"),
      "KEP": ("Utilities", "Utilities - Regulated Electric"), "XX": (None, None)}
app = {"per": 26.88, "p_fcf": 26.17, "ev_ebitda": 24.61, "peg": 1.1}
r, o = RX.referencias("UPST", app, CL)
# v1.5.127 (Guille 19/12/2026): PER y P/FCF = promedio de la industria en GuruFocus y Finviz; si falta una, la otra sola
chk(abs(r["per"] - (8.64 + 23.24) / 2) < 1e-9 and o["per"] == "promedio industria GuruFocus + Finviz", "PER: promedio de la industria en GuruFocus y Finviz")
chk(r["p_fcf"] == 16.45 and o["p_fcf"] == "industria Finviz", "P/FCF: la de GuruFocus fuera de franja (4,66) → la de Finviz sola")
chk(r["ev_ebitda"] == 24.61 and o["ev_ebitda"] == "app", "EV/EBITDA: siempre la referencia de la app")
chk(o["peg"] == "industria Finviz" and r["peg"] == T["finviz"]["industrias"]["Credit Services"]["peg"], "PEG: Finviz")
r, o = RX.referencias("HIMS", {}, CL)
chk(o["per"] == "industria Finviz" and r["per"] == 37.33, "sin PER de la industria en GuruFocus → la industria en Finviz (v1.5.127)")
r, o = RX.referencias("KEP", {}, CL)
chk("p_fcf" not in r, "servicios públicos: P/FCF disparate en GuruFocus (falta) y sin referencia de la app → no se usa")
chk(RX.referencias("XX", app, CL) == (app, {m: "app" for m in app}), "empresa sin industria conocida: todo como antes")
# score
import pandas as pd
from scoring import engine as E
from config.sectors import METRICAS_EXCLUIDAS
df = pd.DataFrame(json.load(open("data/cache_datos.json", encoding="utf-8"))["data"])
n = E.score_dataframe(df).set_index("ticker")
chk("per" in METRICAS_EXCLUIDAS.get("BA", {}) and "2027" in METRICAS_EXCLUIDAS["BA"]["per"], "PER de Boeing descartado a mano hasta enero de 2027")
# con los datos del 19/12/2026 Boeing está en «Datos insuficientes» (EBITDA de 12 meses negativo) y su detalle puede no traer el PER
chk((n.loc["BA", "detalle"] or {}).get("per", {"estado": "descartada"})["estado"] == "descartada", "Boeing: el PER no cuenta")
chk("per" in METRICAS_EXCLUIDAS.get("GEV", {}) and "2027" in METRICAS_EXCLUIDAS["GEV"]["per"] and n.loc["GEV", "detalle"]["per"]["estado"] == "descartada",
    "v1.5.55: PER de GE Vernova descartado hasta abril de 2027 (Prolec GE)")
chk(n.loc["UPST", "detalle"]["per"].get("referencia_origen") == "promedio industria GuruFocus + Finviz", "el detalle guarda de dónde salió la referencia")
cache = pd.DataFrame(json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]).set_index("ticker")
chk(all(cache.loc[t, "categoria"] == n.loc[t, "categoria"] for t in n.index), "el cache ya está puntuado con la regla nueva")
chk(sum(1 for x in n["respaldo_sector"] if x) == 34, "34 empresas usan respaldo (la nueva, Hapvida; ARM salió el 27/12: ya tiene sus tres años de EV/EBITDA) tras la limpieza, el 80 % de las escisiones del 22/12 y las que pierden por ventas del 25/12 (Boeing, NIO y Natera salen; antes 54: 15 perdían plata y se comparaban con un P/E estimado, o recuperan su historia)")
src = open("ui/ficha.py", encoding="utf-8").read()
chk("de su industria" in src, "la ficha dice «de su industria» cuando corresponde")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
