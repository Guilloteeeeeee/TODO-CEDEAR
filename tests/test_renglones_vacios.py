"""24/12/2026 (errores corregidos): renglones y años de los Estados Financieros que quedaban vacíos teniendo el dato.
1) los que salen de una cuenta exacta con lo que Yahoo sí trae (control_filas.cerrar_cuentas); 2) el año que Yahoo carga a medias (completar_anio);
3) los que tiene la SEC (sec.huecos); 4) las 322 fichas: ninguna columna a medio cargar entre dos llenas.
Correr: python tests/test_renglones_vacios.py"""
import copy
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
from data import control_filas as CF, historico as H, paquetes_yahoo as PY, sec as S   # noqa: E402

OK = MAL = 0


def chk(cond, txt):
    global OK, MAL
    if cond:
        OK += 1
    else:
        MAL += 1
        print("MAL:", txt)


def fila(e, g, r):
    return next((f[1] for f in e[g]["filas"] if f[0] == r), None)


print("— cuentas exactas —")
e = {"moneda": "CLP", "flujo": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [("Inversión en activos fijos (CAPEX)", [-242.0, -277.0, None], "m"),
                                                                              ("Flujo de efectivo libre", [285.0, 183.0, 65.0], "t")]},
     "balance": {"anios": [2025, 2024], "filas": [("Activo total", [100.0, 90.0], "t"), ("Pasivo total", [None, 30.0], "t"), ("Patrimonio neto", [55.0, 58.0], "t"),
                                                   ("Participación minoritaria", [5.0, 2.0], "m")]}}
h = CF.cerrar_cuentas(e)
chk(fila(e, "flujo", "Flujo de efectivo operativo") == [527.0, 460.0, None], "Andina: operativo = libre + CAPEX, y sin CAPEX queda vacío")
chk(e["flujo"]["filas"][0][0] == "Flujo de efectivo operativo", "el renglón nuevo va en su lugar (primero del flujo)")
chk(fila(e, "balance", "Pasivo total") == [40.0, 30.0], "Alphabet: pasivo = activo − patrimonio − minoritaria; lo que ya estaba no se toca")
chk(set(h) == {"Flujo de efectivo operativo", "Pasivo total"}, h)
antes = copy.deepcopy(e)
chk(CF.cerrar_cuentas(e) == [] and e == antes, "la segunda pasada no cambia nada")

print("— el año que Yahoo carga a medias —")
rs = ["Ingresos", "Resultado neto", "Gasto por intereses", "EBITDA", "Resultado operativo", "Costo de ventas"]
y = {"moneda": "ZAR", "resultados": {"anios": [2026, 2025, 2024], "filas": [(r, [10.0 * k, 9.0 * k if k < 3 else None, 8.0 * k], "m") for k, r in enumerate(rs, 1)]}}
sa = {"moneda": "ZAR", "resultados": {r: {"anios": {2026: 10.0 * k * (1.0 if r != "EBITDA" else 1.4), 2025: 9.1 * k, 2024: 8.0 * k * (1.0 if r != "EBITDA" else 1.4)}} for k, r in enumerate(rs, 1)}}
h = CF.completar_anio(y, sa)
chk(fila(y, "resultados", "Gasto por intereses")[1] == 9.1 * 3 and fila(y, "resultados", "Resultado neto")[1] == 18.0, f"completa lo vacío y no pisa lo demás: {h}")
chk(fila(y, "resultados", "EBITDA")[1] is None, "con otra definición en el año vecino no se completa")
chk(CF.completar_anio(copy.deepcopy(y), {**sa, "moneda": "USD"}) == [], "en otra moneda no se completa")

print("— lo que tiene la SEC —")
act = {"Activo total": 1000e6}
yah = {"moneda": "USD", "balance": dict(act)}
reg = {"anios": {
    "2025": {**yah, "resultados": {"Ingresos": 500e6, "Resultado neto": 50e6}, "flujo": {"Flujo de efectivo operativo": 80e6, "Dividendos pagados": -10e6}},
    "2024": {**yah, "resultados": {"Ingresos": 480e6, "Resultado neto": 40e6}, "flujo": {"Flujo de efectivo operativo": 70e6}},
    "2023": {**yah, "resultados": {}, "flujo": {"Flujo de efectivo operativo": 60e6, "Dividendos pagados": -8e6}}}}
sec = {a: {"moneda": "USD", "presentado": f"{int(a) + 1}-02-01", "resultados": {"Ingresos": i, "Resultado neto": n, "Resultado operativo": 90e6}, "balance": dict(act),
           "flujo": {"Flujo de efectivo operativo": o, "Dividendos pagados": dv, "Recompra de acciones": rc}}
       for a, i, n, o, dv, rc in (("2025", 500e6, 50e6, 80e6, -10e6, -30e6), ("2024", 480e6, 40e6, 70e6, -9e6, -20e6), ("2023", 450e6, 35e6, 60e6, -8e6, -1e6))}
hz, no = S.huecos(sec, reg)
chk(hz["2024"]["flujo"].get("Dividendos pagados") == -9e6, "hueco suelto: Yahoo trae el renglón en otros años")
chk(hz["2023"]["resultados"].get("Ingresos") == 450e6 and hz["2023"]["resultados"].get("Resultado neto") == 35e6, "falta el estado de resultados entero (Skyworks 2022)")
chk(hz["2025"]["flujo"].get("Recompra de acciones") == -30e6 and hz["2023"]["flujo"].get("Recompra de acciones") == -1e6, "un renglón que Yahoo no trae nunca entra si pesa (Equinor)")
chk("resultados" not in hz["2025"], "el resultado operativo que Yahoo no trae nunca (bancos) no se completa")
chico = copy.deepcopy(sec)
for a in chico:
    chico[a]["flujo"]["Recompra de acciones"] = -1e6
chk(all("Recompra de acciones" not in (x.get("flujo") or {}) for x in S.huecos(chico, reg)[0].values()), "y si no pesa, no entra (retenciones de impuestos)")
otro = copy.deepcopy(sec)
for a in otro:
    otro[a]["flujo"]["Dividendos pagados"] = -30e6
chk("Dividendos pagados" not in (S.huecos(otro, reg)[0].get("2024", {}).get("flujo") or {}), "con otra definición no se completa")

print("— las 322 fichas —")
D = PY.cargar()[0]
arch, sp = H.leer("estados.json", {}), H.leer("splits.json", {})
SIN_DATO = {("TLN", 2023): "salió de la quiebra en mayo de 2023 y presentó el año partido en dos empresas"}
medias, cuentas = [], []
for t, x in sorted(D.items()):
    est = (x or {}).get("estados") or {}
    if not est:
        continue
    if CF.cerrar_cuentas(copy.deepcopy(est)):
        cuentas.append(t)
    c = H.estados_completos(t, est, archivo=arch, splits=sp.get(t, []), misma_definicion=True)
    for g in ("resultados", "balance", "flujo"):
        d = c.get(g) or {}
        an = d.get("anios") or []
        for k, a in enumerate(an):
            if not isinstance(a, int) or a == min(z for z in an if isinstance(z, int)) or (arch[t]["anios"].get(str(a)) or {}).get("fuente") == "SEC":
                continue
            vec = [i for i, b in enumerate(an) if isinstance(b, int) and abs(b - a) == 1 and (arch[t]["anios"].get(str(b)) or {}).get("fuente") != "SEC"]
            llenas = [f for f in d["filas"] if any(f[1][i] is not None for i in vec)]
            vacias = [f[0] for f in llenas if f[1][k] is None]
            if len(llenas) >= 6 and len(vacias) > 0.75 * len(llenas) and (t, a) not in SIN_DATO:
                medias.append(f"{t} {g} {a}: {len(vacias)} de {len(llenas)} renglones vacíos")
chk(not cuentas, f"quedan renglones vacíos que salen de una cuenta exacta: {cuentas}")
chk(not medias, f"columnas a medio cargar: {medias}")
sw = {f[0]: f[1] for f in H.estados_completos("SWKS", D["SWKS"]["estados"], archivo=arch, splits=sp.get("SWKS", []), misma_definicion=True)["resultados"]["filas"]}
chk(all(v is not None for v in sw["Ingresos"]) and all(v is not None for v in sw["Resultado neto"]), "Skyworks: ventas y resultado neto en todos los años")
g = {f[0]: f[1] for f in D["GOOGL"]["estados"]["balance"]["filas"]}
chk([round(v / 1e6) for v in g["Pasivo total"][1:]] == [180016, 125172, 119013, 109120], "Alphabet: pasivo total igual al de la SEC en los cuatro años")
print("— la deuda neta es una sola —")
import json                                                    # noqa: E402

import control_coherencia as CC                                # noqa: E402
from data import af_v4 as AF, yahoo_extra as YX                # noqa: E402
from ui import estados_visual as EVIS, ficha as F              # noqa: E402

e = {"moneda": "USD", "resultados": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [["EBITDA", [100.0, 80.0, -5.0], "m"]]},
     "balance": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [["Caja e inversiones de corto plazo", [50.0, 400.0, 10.0], "m"], ["Deuda total", [300.0, 250.0, 20.0], "m"],
                                                              ["Deuda neta", [270.0, None, 15.0], "m"], ["Deuda por arrendamientos", [None, 40.0, 0.0], "m"]]},
     "ratios": {"anios": ["2026 (TTM)", 2025, 2024], "filas": [["Deuda neta / EBITDA", [2.7, None, None], "x"]]}}
import copy                                                    # noqa: E402

ee = copy.deepcopy(e)
chk(YX.alquileres_del_trimestre(ee, "DHR", "US GAAP") and fila(ee, "balance", "Deuda por arrendamientos") == [0.0, 40.0, 0.0] and fila(YX.deuda_neta_unica(ee), "balance", "Deuda neta")[0] == 250.0,
    "norma de EE.UU.: la deuda del trimestre viene sin los alquileres operativos (Danaher), no se restan dos veces")
for tk, nor in (("SHEL", "IFRS"), ("XOM", "US GAAP")):
    ee = copy.deepcopy(e)
    chk(YX.alquileres_del_trimestre(ee, tk, nor) and fila(ee, "balance", "Deuda por arrendamientos")[0] == 40.0, f"{tk}: la deuda del trimestre los incluye → los del último año")
chk(not YX.alquileres_del_trimestre(ee, "XOM", "US GAAP"), "si el trimestre ya trae el dato, no se toca")
sin = [t for t, x in D.items() if (lambda b: b and isinstance((b.get("anios") or [0])[0], str) and any(f[0] == YX.ALQ_ROT and f[1][0] is None and f[1][1] is not None for f in b.get("filas") or []))(((x or {}).get("estados") or {}).get("balance"))]
chk(not sin, f"los guardados ya tienen los alquileres del trimestre: {sin}")
dn_ = {t: fila(YX.deuda_neta_unica(D[t]["estados"]), "balance", "Deuda neta")[0] / 1e6 for t in ("DHR", "SHEL", "XOM", "CL")}
chk(round(dn_["DHR"]) == 20800 and round(dn_["SHEL"]) == 10717 and round(dn_["XOM"]) == 15784 and round(dn_["CL"]) == 6189, f"deuda neta del último trimestre: {dn_}")
e["balance"]["filas"][3][1][0] = 40.0
n = YX.deuda_neta_unica(e)
chk(fila(n, "balance", "Deuda neta") == [210.0, -190.0, 10.0], "deuda total − alquileres − caja e inversiones; negativa si hay más caja")
chk([None if v is None else round(v, 3) for v in fila(n, "ratios", "Deuda neta / EBITDA")] == [2.1, -2.375, None], "y el ratio con ella; con EBITDA negativo, vacío")
chk(fila(e, "balance", "Deuda neta") == [270.0, None, 15.0], "los datos guardados no cambian")
inf = AF.estados_del_informe(n, e)
chk(fila(inf, "balance", "Deuda neta") == [210.0, -190.0, 10.0] and not inf.get("sin_cargos"), "los informes también van con la deuda neta de la ficha (25/12/2026)")
sd = json.load(open("data/score_dividendo.json", encoding="utf-8"))["datos"]
mal, menor = [], []
for t, x in D.items():
    est = CC.estados_en_pantalla(t, D, arch, sp)
    r, dn = CC.ultimo(est, "ratios", "Deuda neta / EBITDA"), ((sd.get(t) or {}).get("cifras") or {}).get("deuda")
    rat = next((f[1] for f in (est.get("ratios") or {}).get("filas") or [] if f[0] == "Deuda neta / EBITDA"), [])
    if dn is not None and not any(v is not None and abs(v - dn) <= 0.02 * max(1, dn) for v in rat[:2]):
        mal.append((t, dn, rat[:2]))
    if EVIS.familia(t, est) != "financiera":
        fr = {f[0]: f[1] for f in est["resultados"]["filas"]}
        menor += [(t, a) for a, eb, op in zip(est["resultados"]["anios"], fr.get("EBITDA") or [], fr.get("Resultado operativo") or []) if eb is not None and op is not None and eb < op - 0.01 * abs(op)]
chk(not mal, f"«Deuda neta / EBITDA» distinta en Dividendos y en Ratios: {mal}")
chk(not menor, f"EBITDA menor que el resultado operativo: {menor}")

print("— años enteros en blanco —")
t0 = {"anios": ["2026 (TTM)", 2025, 2024, 2023, 2018], "filas": [["Ingresos", [None, 5.0, None, 4.0, None], "t"], ["Intereses pagados", [1.0, 1.0, 1.0, 1.0, 1.0], "m"]]}
t1 = F._sin_puntas_en_blanco(t0, F.SOLO_SCORE)
chk(t1["anios"] == [2025, 2024, 2023] and t1["filas"][0][1] == [5.0, None, 4.0], "saca los de las puntas y deja el del medio")

print(f"\nOK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
