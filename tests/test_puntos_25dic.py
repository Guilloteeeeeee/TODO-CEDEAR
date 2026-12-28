# -*- coding: utf-8 -*-
"""Los puntos que Guille decidió el 25/12/2026: semestrales con 12 meses, aviso de un solo múltiplo, flujo sin la financiera, PagSeguro como banco, frases del
dividendo, columna de seguridad en «Dividendos Altos», los paneles internos solo con clave, coma decimal y fecha de los parámetros técnicos. Con los datos guardados."""
import json
import os
import re
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ".")
ok = mal = 0


def chk(c, t):
    global ok, mal
    ok, mal = ok + bool(c), mal + (not c)
    if not c:
        print("MAL:", str(t)[:600])


from ui import ficha as FI, ideas as ID, marca as MA, numeros as NU, tabla_visual as TV      # noqa: E402

C = {x["ticker"]: x for x in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
SD = json.load(open("data/score_dividendo.json", encoding="utf-8"))["datos"]
app = open("app.py", encoding="utf-8").read()

# 1) Las que pierden y no tienen historia propia van por ventas, con Fair Value topeado y la leyenda
for t in ("BA", "NIO", "NTRA"):
    chk(C[t].get("por_ventas") is True and C[t].get("fair_value"), f"{t}: por ventas y con Fair Value")
    h = FI._tile_valoracion(C[t])
    chk("Fair Value vs. precio" in h and "Sin Fair Value" not in h and FI.LEYENDA_PIERDE in h and FI.linea_precios_html(C[t]) == "", f"{t}: el Fair Value en pantalla")
# 2) El EV/EBITDA de las que informan cada seis meses, con 12 meses
for t in ("RIO", "VOD", "NGG", "GFI", "UL"):
    chk("12 meses a 2026-0" in str(C[t].get("ev_ebitda_fuente")) and "semestre" in str(C[t].get("ev_ebitda_fuente")), f"{t}: {C[t].get('ev_ebitda_fuente')}")
# 3) Con un solo múltiplo se valora igual, y la leyenda dice la causa (Guille 25/12: «que diga por qué es poco confiable la valoración»)
for t, l in (("BG", FI.LEYENDA_FLUJO_NEGATIVO), ("BAK", FI.LEYENDA_FLUJO_NEGATIVO), ("PAGS", FI.LEYENDA_FLUJO_IRREGULAR), ("STNE", FI.LEYENDA_FLUJO_IRREGULAR),
             ("XYZ", FI.LEYENDA_GANANCIA_IRREGULAR), ("PANW", FI.LEYENDA_GANANCIA_BAJA), ("IBKR", "")):
    chk(FI.leyenda_menos_confiable(C[t]) == l and C[t].get("score_total") is not None, f"{t}: {FI.leyenda_menos_confiable(C[t])!r}")
chk(not any("un solo múltiplo" in v for n, v in vars(FI).items() if n.startswith("LEYENDA_")), "la leyenda no dice «un solo múltiplo»")
# Natura (Guille 26/12/2026: «ok, pero poné la razón»): las dos causas; Bunge y Braskem, con un P/E o un EV/EBITDA que no saltó, siguen con la del flujo
# Guille, 28/12/2026: «siempre nombrar el peor, no 2», en todas las empresas
chk(all(FI.leyenda_menos_confiable(C[t]) == FI.LEYENDA_FLUJO_NEGATIVO for t in ("NATU3", "UPST")), [FI.leyenda_menos_confiable(C[t]) for t in ("NATU3", "UPST")])
chk(not [t for t in C if " y su " in FI.leyenda_menos_confiable(C[t])], "ninguna leyenda nombra dos causas")
# Precios de menos de 10 dólares con dos decimales (Guille 26/12/2026); de 10 para arriba, uno
from ui import criterios as CRI      # noqa: E402
for v, t in ((1.53, "1,53"), (9.96, "9,96"), (0.7, "0,70"), (12.75, "12,8"), (94.07, "94,1"), (1529.8, "1.529,8")):
    chk(TV._money(v).endswith(t) and CRI._money(v).endswith(t), f"{v}: {TV._money(v)}")
chk(all(C[t].get("metricas_usadas") == 1 for t, r in C.items() if (_l := FI.leyenda_menos_confiable(r)) != FI.LEYENDA_ANALISTAS and ("flujo de caja" in _l or "ganancia" in _l) and _l != FI.LEYENDA_GANANCIA_BAJA), "la causa va solo en las que usan uno")
# Guille, 28/12/2026: «a todas las que tengan este problema habría que ponerles la misma frase»: ganan la mitad o menos que en un año normal suyo y su P/E es el doble o más
from data import limpieza as LI      # noqa: E402
chk(FI.LEYENDA_GANANCIA_BAJA == "Valoración poco confiable: ganancia muy baja que amplifica artificialmente el múltiplo.", FI.LEYENDA_GANANCIA_BAJA)
_b = {t for t, r in C.items() if FI.leyenda_menos_confiable(r) == FI.LEYENDA_GANANCIA_BAJA}
chk(_b == {"PANW", "DOW", "TRIP", "TSLA", "TX"}, f"las de ganancia muy baja: {sorted(_b)}")
for t, r in C.items():      # ninguna que cumpla la regla queda con otra frase que no sea una causa peor
    p, g = (r.get("detalle") or {}).get("per") or {}, r.get("ganancia_vs_normal")
    if p.get("referencia") == "propia" and p.get("actual") and p.get("mediana") and g is not None and g <= 0.5 and p["actual"] / p["mediana"] >= 2:
        chk(FI.leyenda_menos_confiable(r) in (FI.LEYENDA_GANANCIA_BAJA, FI.LEYENDA_FLUJO_NEGATIVO, FI.LEYENDA_PIERDE, FI.LEYENDA_ESCISION), f"{t}: {FI.leyenda_menos_confiable(r)!r}")
chk(all(FI.zona_de(C[t]) is None for t in _b), "sin rango razonable en las poco confiables")
_x = {"inc": {"EBT Excluding Unusual Items": {"hoy": 100.0, "2025": 200.0, "2024": 300.0, "2023": 400.0, "2022": -50.0}, "Net Income to Common": {"hoy": 40.0, "2025": 80.0, "2024": 120.0, "2023": 160.0, "2022": -20.0},
              "Pretax Income": {"hoy": 100.0, "2025": 200.0, "2024": 300.0, "2023": 400.0}, "Income Tax Expense": {"hoy": 60.0, "2025": 120.0, "2024": 180.0, "2023": 240.0}}}
chk(LI.ganancia_contra_normal(_x) in (0.333, round(40 / 120, 3)), LI.ganancia_contra_normal(_x))
chk(LI.ganancia_contra_normal({}) is None and LI.ganancia_contra_normal(None) is None, "sin datos, nada")
# 5) Flujo libre sin la financiera (GM, Toyota, Honda)
fp = json.load(open("data/financieras_propias.json", encoding="utf-8"))
fp = fp.get("datos", fp)
chk(all(fp[t].get("flujo_libre") and fp[t].get("fuentes_flujo") for t in ("GM", "TM", "HMC")), "flujo libre con su fuente")
chk(SD["TM"]["score"] >= 60 and "sin contar su financiera" in SD["TM"]["protege"] and "fcf" not in SD["TM"]["cifras"], f"Toyota: {SD['TM']}")
# 7) PagSeguro como banco
b = json.load(open("data/cet1_bancos.json", encoding="utf-8"))["datos"]["PAGS"]
chk(b["cet1"] > b["requisito"] and len(b["fuentes"]) == 2 and "regulador" in SD["PAGS"]["protege"], f"PagSeguro: {SD['PAGS']}")
# 8) Frases
chk(SD["PCAR"]["protege"].startswith("Su negocio de camiones no tiene deuda: la que figura es la de su financiera."), SD["PCAR"])
chk(not any(re.search(r"equivalen al -", str(x.get("riesgo"))) for x in SD.values()), "sin porcentajes negativos en las ganancias acumuladas")
for t, x in SD.items():
    c = x.get("cifras") or {}
    if "Está recortando" in str(x.get("riesgo")) and c.get("aumentos"):
        chk(c.get("aumentos_hasta"), f"{t}: recorta y los años de aumentos no dicen hasta cuándo")
chk(', hasta {cif["aumentos_hasta"]}' in open("ui/ficha.py", encoding="utf-8").read(), "la ficha dice hasta qué año")
# 9) «Dividendos Altos» con la seguridad al lado del rendimiento; las otras listas, igual
chk(ID.columnas_lista("altos")[-2:] == ["dy", "seg"] and all("seg" not in ID.columnas_lista(k) for k in ("reyes", "aristocratas", "aspirantes", "fundamentales")), "columna solo en Dividendos Altos")
fs = [{"tipo": "empresa", "ticker": "VALE", "row": dict(C["VALE"], seg_div=0.0), "dato": .08, "dy": .0865}, {"tipo": "empresa", "ticker": "PBR", "row": dict(C["PBR"], seg_div=48.0), "dato": .11, "dy": .11},
      {"tipo": "etf", "ticker": "EWT", "row": {"ticker": "EWT", "nombre": "Taiwan", "categoria": "x"}, "dato": .09, "dy": .098}]
h = ID.lista_html("altos", fs, {}, celda_seguridad=TV.celda_seguridad)
chk("Muy inseguro" in h and "Límite" in h and "8,65%" in h and "id-tw-cel" in h, "la lista muestra el riesgo de recorte")
chk([f["ticker"] for f in ID.ordenar(fs, "seg", False)] == ["PBR", "VALE", "EWT"], "se ordena por seguridad y el ETF queda al final")
# 10) Los paneles internos salieron de la app, sin clave ni nada (Guille 25/12: «ni siquiera debería estar en la app»): quedan como herramienta aparte
chk(not any(x in app for x in ("render_seguimiento", "render_debug_panel", "_ve_lo_interno", "CLAVE_INTERNA", 'query_params.get("debug")')), "la app no tiene paneles internos")
import seguimiento_interno as SEGI  # noqa: E402
chk("baratas − caras" in SEGI.texto() and SEGI.texto([]).count("Todavía no se puede medir") == 1, "la herramienta interna mide con las copias guardadas")
# 11) Coma decimal
chk(NU.ar("1,234.56") == "1.234,56" and NU.ar("-0.5%") == "-0,5%", "ar()")
chk("Evaluá tu Portfolio</a>" in MA.encabezado_html("TodoCedears", links=True, home=True), "«Evaluá» en el menú")
# 12) «No debería decir "Datos al…" en ningún lado» (Guille 25/12/2026)
import glob as _gl  # noqa: E402
for p_ in ["app.py"] + sorted(_gl.glob("ui/*.py")) + ["data/precios_vivos.py"]:
    s_ = "\n".join(l for l in open(p_, encoding="utf-8").read().splitlines() if not l.strip().startswith("#"))
    s_ = re.sub(r'""".*?"""', "", s_, flags=re.S)
    chk(not re.search(r"[Dd]atos (técnicos )?al |Datos de hoy|Actualizado al ", s_), f"{p_}: sin «Datos al…»")
chk("Powered by" in MA.pie_html("9.9", aviso="a", fuente="b") and "Datos" not in MA.pie_html("9.9"), "el pie, sin la fecha de los datos")

print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
