"""22/12/2026 (Guille: «limpieza de lo extraordinario, todo OK»): data/limpieza.py — P/E y EV/EBITDA sin lo que pasa una sola vez."""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.sectors import SECTOR_CONFIG  # noqa: E402
from data import control_e2 as E2, limpieza as L, paquetes_yahoo as P  # noqa: E402
from ui import ficha as FI  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    print(("OK  " if c else "MAL ") + t)


def tabla(cols, **filas):
    return {k.replace("_", " "): dict(zip(cols, v)) for k, v in filas.items()}


COL = ["TTM", "FY 2025", "FY 2024", "FY 2023"]
INC = {"Revenue": dict(zip(COL, ["1,000"] * 4)), "EBT Excluding Unusual Items": dict(zip(COL, ["100", "100", "100", "100"])),
       "Pretax Income": dict(zip(COL, ["20", "100", "100", "100"])), "Income Tax Expense": dict(zip(COL, ["5", "25", "25", "25"])),
       "Net Income": dict(zip(COL, ["15", "75", "75", "75"]))}
RAT = {"PE Ratio": dict(zip(["Current"] + COL[1:], ["100", "20", "18", "16"])), "PS Ratio": dict(zip(["Current"] + COL[1:], ["1.5", "1.5", "1.35", "1.2"]))}
x = L.compacto(INC, RAT)
fila = {"ticker": "PRUEBA", "grupo_valuacion": "Industrial", "per_actual": 100.0, "per_mediana": 18.0, "anios_historia": {"per": 3},
        "fuentes": {"per": "Stock Analysis"}}
f = copy.deepcopy(fila)
L.aplicar([f], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(f["per_actual"] == 20.0, "cargo de una sola vez en los 12 meses: P/E 100 → 20 (1.500 ÷ 75)")
chk(f["per_mediana"] == 18.0 and f["limpieza"]["per"]["periodos"] == ["hoy"], "sin extraordinarios en los años: la mediana no se toca")
g = copy.deepcopy(f)
L.aplicar([g], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(g == f, "aplicarla dos veces da lo mismo")
f2 = copy.deepcopy(f)
L.aplicar([f2], {}, SECTOR_CONFIG, {}, {"decisiones": {}})
chk(f2["per_actual"] == 100.0, "sin los datos de Stock Analysis vuelve al dato de siempre")
f3 = copy.deepcopy(fila)
L.aplicar([f3], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {"PRUEBA": {"per": {"decision": "promedio", "fecha": "2026-12-22"}}}}, hoy="2026-12-22")
chk({k: v for k, v in f3.items() if k in fila} == fila, "lo que decidió Guille a mano no se toca")
f4 = dict(copy.deepcopy(fila), escision_etapa=2)
L.aplicar([f4], {}, SECTOR_CONFIG, {"PRUEBA": x}, {"decisiones": {}})
chk(f4["per_actual"] != 100.0 and all(f4.get(k) == fila.get(k) for k in ("per_mediana", "historia_anual")), "escisión en etapa 2 (Guille 23/12/2026, WDC): se limpia solo el dato de hoy")
chk(not L.se_aleja(100, 85) and L.se_aleja(100, 70) and L.se_aleja(-1, 10), "umbral de 25 % y signo distinto")
y = L.compacto({k: {c: v for c, v in d.items() if c != "TTM"} for k, d in INC.items()}, RAT)
chk(y["inc"]["Net Income"]["hoy"] == 75.0, "sin columna de 12 meses: hoy = último año fiscal")
nor = {"inc": {"Pretax Income": {"a": 100, "b": 100}, "Income Tax Expense": {"a": 72, "b": 70}}, "rat": {}}
chk(L.tasa(nor) == 0.71, "tasa alta de las petroleras noruegas: se respeta")

with open(os.path.join("data", "cache_datos.json"), encoding="utf-8") as fh:
    B = {r["ticker"]: r for r in json.load(fh)["data"]}
chk("limpieza" not in B["TCOM"] or not B["TCOM"]["limpieza"], "TCOM queda como está (Guille)")
for t, tope in (("VALE", 10), ("MRK", 25), ("PFE", 12), ("GM", 12)):
    chk((B[t]["per_actual"] or 0) < tope and "hoy" in B[t]["limpieza"]["per"]["periodos"], f"{t}: P/E de hoy sin los cargos ({B[t]['per_actual']})")
chk(B["LAC"]["per_actual"] is None and (B["LAC"]["score_total"] is None or B["LAC"]["valor_especial"] is True), "LAC: sin P/E; solo valor estimado (Guille 23/12)")
c2 = copy.deepcopy(list(B.values()))
L.aplicar(c2, P.cargar()[0] or {}, SECTOR_CONFIG)
chk(all(a["per_actual"] == b["per_actual"] and a["per_mediana"] == b["per_mediana"] and a["ev_ebitda_actual"] == b["ev_ebitda_actual"]
        for a, b in zip(c2, B.values())), "el cache guardado ya está limpio (rehacerlo no cambia nada)")
an = FI.anuales_coherentes(B["MRK"], {"per": {2023: 999.0}})
chk(an["per"].get(2023) != 999.0, "ficha: los años que se muestran son los que armaron la mediana limpia")
# Guille 22/12/2026: escisiones con 80 %, negocio en pérdida sin P/E, texto de la tabla, dividendo solo si cambia la categoría, ficha que cierra
from data import escisiones as ESC, historico as H, yahoo_extra as Y  # noqa: E402
from ui import tabla_visual as TV  # noqa: E402
chk({t for t in ESC.leer()["escisiones"] if ESC.chica(t)} == {"SPGI", "UL", "DHR", "MMM"}, "escisiones de hasta 20 %: SPGI, UL, DHR y MMM con su propia historia")
chk(ESC.etapa("UL", hoy="2026-12-22") == (None, None) and ESC.etapa("GE", ["2024-09-30"], [], hoy="2026-12-22")[0] == 1, "GE (20,7 %) sigue con las etapas")
chk(ESC.ajuste("SPGI", ["2026-09-30"], hoy="2026-12-22") == 1.0515 and ESC.ajuste("UL", hoy="2026-12-22") is None
    and ESC.ajuste("MMM", ["2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30"], hoy="2026-12-22") is None, "corrección solo en SPGI hasta tener 4 trimestres propios")
chk(B["SPGI"]["score_total"] and B["UL"]["score_total"] and B["UL"]["rend_total_actual"] is None and "dividend_yield" in B["UL"]["detalle"],
    "UL: la consolidación de acciones no cuenta como recompra")
chk(all(B[t]["per_actual"] is None for t in ("MOS", "LAR", "MUX", "CRWD")), "resultado operativo negativo: sin P/E")
_sin = {"pierde_dinero": True, "score_total": None, "categoria": "DATOS INSUFICIENTES"}
chk(TV._nivel(_sin) == (None, "No Se Puede Valorar: Pierde Dinero") and "Escisión" in TV._nivel(dict(B["FDX"], escision_etapa=1))[1] and TV._nivel(B["KO"])[0], "texto de las que pierden dinero")
sd = json.load(open(os.path.join("data", "score_dividendo.json"), encoding="utf-8"))["datos"]
chk(sd["VOD"]["score"] == 38 and sd["WELL"]["score"] == 85 and sd["MRK"]["score"] == 79, "dividendo: cambia Vodafone; los REIT y las demás no")
paq, arch, spl, no = P.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {}), []
for t in B:
    pe = (paq.get(t) or {}).get("estados")
    e = Y.operativo_unico(H.estados_completos(t, pe, archivo=arch, splits=spl.get(t, [])), ((pe or {}).get("fuentes") or {}).get("familia_ebitda"))
    a, d, b = (E2.serie({"estados": e}, p, f)[0] for p, f in (("resultados", "Resultado operativo"), ("flujo", "Depreciación y amortización"), ("resultados", "EBITDA")))
    if a is not None and d and b and abs(a + abs(d) - b) > 0.05 * abs(b):
        no.append(t)
chk(not no, f"ficha: resultado operativo + depreciación = EBITDA en todas {no}")
# Guille 23/12/2026: valoración por ventas de las que pierden, con filtros, y leyenda
from data import valor_ventas as VV  # noqa: E402
from scoring import engine as EN  # noqa: E402
pv = {t: r["categoria"] for t, r in B.items() if r.get("por_ventas")}
chk(pv == {"XPEV": "TENDENCIA A INFRAVALORADA", "RBLX": "TENDENCIA A INFRAVALORADA", "BA": "TENDENCIA A INFRAVALORADA",
           "RKLB": "TENDENCIA A SOBREVALORADA"}, f"por ventas: 4 empresas, sin categorías extremas {pv}")
chk(B["AI"]["ventas_ev"]["motivo"] == "ventas muy chicas" and B["JMIA"]["ventas_ev"]["motivo"] == "ventas muy chicas" and B["JMIA"]["por_ventas"] is not True and "cripto" in B["MSTR"]["ventas_ev"]["motivo"], "los filtros dejan afuera a AI, JMIA (vende menos de 325 millones) y MSTR")
h = EN.rescorar_fila(dict(B["RBLX"], precio_cache=100.0, precio_actual=130.0))
chk(h and h["score_total"] < B["RBLX"]["score_total"], "por ventas: sigue al precio de hoy")
_L = FI.leyenda_menos_confiable
chk(_L(B["RBLX"]) == _L(B["NIO"]) == FI.LEYENDA_PIERDE and _L(B["GEV"]) == FI.LEYENDA_POCA_HISTORIA and _L(B["GE"]) == FI.LEYENDA_ESCISION
    and _L(B["CRWV"]) == FI.LEYENDA_PIERDE and _L(B["KO"]) == "" and _L(B["HON"]) == FI.LEYENDA_ESCISION, "leyenda con la causa exacta")
chk(FI.LEYENDA_PIERDE in FI._tile_valoracion(B["RBLX"]) and "poco confiable" not in FI._tile_valoracion(B["KO"]), "leyenda de menor confiabilidad en pantalla")
una = E2.una_metrica(list(B.values()))
chk(len(una) == 29 and all(a["clave"].startswith("UNA|") and "Quedaron afuera" in a["detalle"] for a in una), "aviso de una sola métrica, con el porqué (29 el 23/12)")
from scoring import dividendo as SD  # noqa: E402
chk(SD._per_informado(B["MRK"]) == B["MRK"]["limpieza"]["per"]["hoy"] and SD._per_informado(B["KO"]) == B["KO"]["per_actual"],
    "score de dividendos: reconoce la unidad del ADR con el P/E informado, no con el limpio")
print(f"\nOK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
