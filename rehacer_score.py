"""25/12/2026 — Rehace data/score_dividendo.json con los datos guardados y vuelve a puntuar el caché (el rendimiento por dividendo cuenta en la valoración solo si el
dividendo es seguro). Lo usan las renovaciones de tareas/. No baja nada.   python rehacer_score.py"""
import json
import os
import runpy
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.chdir(AQUI)


def main():
    import calibrar_dividendo as C
    from data import historico as H, paquetes_yahoo
    with open("data/cache_datos.json", encoding="utf-8") as f:
        cache = {r["ticker"]: r for r in json.load(f)["data"]}
    antes = {}
    try:
        with open("data/score_dividendo.json", encoding="utf-8") as f:
            antes = json.load(f)["datos"]
    except (OSError, ValueError, KeyError):
        pass
    print("\n".join(C.score_para_la_app(cache, paquetes_yahoo.cargar()[0], H.leer("estados.json", {}), H.leer("splits.json", {}), H.leer("dividendos.json", {}),
                                        H.leer("precios_mensuales.json", {}))))
    with open("data/score_dividendo.json", encoding="utf-8") as f:
        ahora = json.load(f)["datos"]
    for t in sorted(set(antes) | set(ahora)):
        a, b = (antes.get(t) or {}).get("score"), (ahora.get(t) or {}).get("score")
        if a != b:
            print(f"  {t}: {a} → {b}")
    runpy.run_path("rescorar_cache.py", run_name="__main__")


if __name__ == "__main__":
    main()
