"""Herramienta de la auditoría del 25/11/2026 (solo lectura: no escribe nada en el repo).
Recalcula las 5 versiones con los datos guardados y deja a mano las entradas de cada empresa para probar variantes.
Uso, desde la carpeta del repo:
    python auditoria/anexos/herramienta_auditoria.py          -> controla que el recálculo dé igual que auditoria/resultado_5_versiones.json
    from auditoria.anexos import herramienta_auditoria as B   (o con sys.path) y después:
    res, ent_v1, ent_v3 = B.calcular()
    B.V1.calcular(ent_v3["KO"])            versión 3  ·  B.V1.calcular(ent_v3["KO"], version=2)  versión 2  ·  B.SD.calcular(ent_v1["KO"])  versión 1
    B.capa(B.datos()["cache"]["KO"], res["KO"]["historial"], B.V1.calcular(ent_v3["KO"]), B.OP1)   versión 3.1 (B.OP2 = 3.2)
"""
import json, os, sys
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "auditoria"))
os.chdir(REPO)
import calibrar_dividendo as C          # noqa: E402
from data import historico as H, paquetes_yahoo as PY   # noqa: E402
from scoring import dividendo as SD, dividendo_v1 as V1  # noqa: E402
import calcular_5_versiones as C5       # noqa: E402  (solo se importa: su bloque principal no corre)
capa, cat, OP1, OP2, CIC, PRINC = C5.capa, C5.cat, C5.OP1, C5.OP2, C5.CIC, C5.PRINC
_D = {}


def datos():
    if not _D:
        cache = {r["ticker"]: r for r in json.load(open("data/cache_datos.json", encoding="utf-8"))["data"]}
        ssd = {t: v for t, v in json.load(open("data/referencias/ssd_2026-11-21.json", encoding="utf-8"))["scores"].items() if isinstance(v, (int, float))}
        est = json.load(open("data/estimaciones_analistas.json", encoding="utf-8"))["datos"]
        _D.update(cache=cache, ssd=ssd, est=est, tks=[t for t in ssd if t in cache], paquetes=PY.cargar()[0], archivo=H.leer("estados.json", {}),
                  splits=H.leer("splits.json", {}), divs=H.leer("dividendos.json", {}), precios=H.leer("precios_mensuales.json", {}))
    return _D


def calcular(tks=None):
    """calibrar_dividendo.calcular_todo + las entradas de cada versión. -> (res, ent_v1, ent_v3)"""
    d = datos()
    ent_v1, ent_v3 = {}, {}
    o1, o3 = SD.calcular, V1.calcular

    def w1(e):
        ent_v1[e.get("ticker")] = e
        return o1(e)

    def w3(e, version=3):
        if version == 3:
            ent_v3[e.get("ticker")] = e
        return o3(e, version)
    SD.calcular, V1.calcular = w1, w3
    try:
        res = C.calcular_todo(tks or d["tks"], d["cache"], d["paquetes"], d["archivo"], d["splits"], d["divs"], d["precios"], d["est"])
    finally:
        SD.calcular, V1.calcular = o1, o3
    return res, ent_v1, ent_v3


if __name__ == "__main__":
    g = json.load(open("auditoria/resultado_5_versiones.json", encoding="utf-8"))
    res, e1, e3 = calcular()
    d = datos()
    mal = 0
    for t, x in g.items():
        r3 = V1.calcular(e3[t])
        got = (SD.calcular(e1[t])["score"], V1.calcular(e3[t], version=2)["score"], r3["score"],
               capa(d["cache"][t], res[t]["historial"], r3, OP1)[0], capa(d["cache"][t], res[t]["historial"], r3, OP2)[0])
        if got != (x["v1"], x["v2"], x["v3"], x["v31"], x["v32"]):
            mal += 1
            print("distinta:", t, got)
    print(f"{len(g)} empresas recalculadas; distintas del archivo guardado: {mal}")
