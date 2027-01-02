"""v1.5.147 (Guille, 29/12/2026): la evaluación de cartera no dice «muy bien equilibrada» si en otros países desarrollados hay menos de 5 %.
Correr: python tests/test_v15147_paises.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ui import cartera as C  # noqa: E402
import data.etfs as DE  # noqa: E402

ok = mal = 0


def chk(c, t):
    global ok, mal
    if c:
        ok += 1
    else:
        mal += 1
        print("MAL:", t)


rows = json.load(open(os.path.join(ROOT, "data", "cache_datos.json"), encoding="utf-8"))["data"]
emp = {C.clave_tk(r["ticker"]): {"nombre": r.get("nombre"), "sector": r.get("sector"), "pais": r.get("pais"), "categoria": r.get("categoria"), "beta": r.get("beta")} for r in rows}
etfs = C.etfs_con_yahoo({C.clave_tk(e["ticker"]): e for e in DE.cargar()})


def dev(*pos):
    res = C.analizar([{"ticker": t, "monto": m, "tipo": "", "moneda": "USD", "usd": m} for t, m in pos], 45, "Moderado", emp, etfs)
    d = dict(C.devolucion(res, 45, "Moderado", "Ana"))
    return " ".join(d["Diversificación geográfica"]), " ".join(d["Conclusiones finales"])


SUMAR = "Considerar sumar otros países desarrollados (Europa, Japón, Canadá). **Por qué:** tienen monedas y economías más estables"
g, c = dev(("KO", 3000), ("MSFT", 3500), ("GGAL", 2000), ("BABA", 1200), ("PBR", 300))
chk("**Tu distribución geográfica está bien encaminada**: Estados Unidos tiene el lugar principal (65,0%). Fuera de Estados Unidos, casi todo está en Argentina (20,0%) "
    "y en emergentes (15,0%), y en otros países desarrollados tenés 0%." in g, "sin otros desarrollados: " + g[:300])
chk("muy bien equilibrada" not in g + c, "no se felicita")
chk(SUMAR in c, "el ajuste va en las Conclusiones")
g, c = dev(("KO", 3000), ("MSFT", 3400), ("GGAL", 2000), ("BABA", 1400), ("SAP", 200))
chk("y en otros países desarrollados tenés apenas 2,0%." in g and SUMAR in c, "con 2 %: " + g[:300])
g, c = dev(("KO", 3500), ("MSFT", 3500), ("GGAL", 1000), ("SAP", 1000), ("BABA", 1000))
chk("está muy bien equilibrada** (" in g and "está muy bien equilibrada." in c and SUMAR not in c, "con 10 % en otros desarrollados, sigue equilibrada: " + g[:300])
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
