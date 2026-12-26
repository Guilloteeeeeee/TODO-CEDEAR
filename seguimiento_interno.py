"""
¿El screener acierta? Herramienta interna, FUERA de la app (Guille, 25/12/2026: «ese debe ser trabajo nuestro, tras bastidores y de uso propio, para afinar
con información feedback»). Hasta la v1.5.140 era un panel de la app; ya no lo ve nadie desde la pantalla, ni con clave.

    python seguimiento_interno.py

Compara cada copia guardada de los datos (data/historial) con la siguiente: cuánto cambió el precio de las empresas según la categoría que tenían. Escribe
resultados_seguimiento.txt (no se sube). Solo precio, sin dividendos; con pocos meses no es concluyente.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
from scoring.engine import nombre_corto  # noqa: E402
from scoring.seguimiento import MIN_DIAS_ENTRE_COPIAS, cargar_copias, evaluar_copias, proxima_medicion  # noqa: E402

SALIDA = "resultados_seguimiento.txt"


def _n(x, d=1):
    return "—" if x is None or x != x else f"{x:+.{d}f}".replace(".", ",")


def texto(copias=None):
    copias = cargar_copias() if copias is None else copias
    r = evaluar_copias(copias)
    out = ["¿El screener acierta? Cambio de precio según la categoría que tenía cada empresa (sin dividendos; con pocos meses no es concluyente).",
           "Copias guardadas: " + (", ".join(f.strftime("%d/%m/%Y") for f, _ in copias) or "ninguna"), ""]
    if not r["pares"]:
        p = proxima_medicion(copias)
        return "\n".join(out + [f"Todavía no se puede medir: hacen falta dos copias separadas por {MIN_DIAS_ENTRE_COPIAS} días o más."
                                + (f" Sirve una copia hecha desde el {p.strftime('%d/%m/%Y')}." if p else "")])
    out.append("Por período (baratas − caras: cuántos puntos más subieron las infravaloradas que las sobrevaloradas; positivo = acertó)")
    for p in r["pares"]:
        out.append(f"  {p['desde']} → {p['hasta']} ({p['dias']} días, {p['empresas']} empresas): todas {_n(p['todas'])} %, baratas − caras {_n(p['spread_oficial'])} puntos"
                   f"; contra el sector {_n(p['spread_sector'])}")
    for clave, rot in (("oficial", "contra su propia historia (la categoría que muestra la app)"), ("sector", "contra las empresas de su sector (medición interna)")):
        t = r["tablas"].get(clave)
        if t is None:
            continue
        out += ["", f"Por categoría, {rot}:"]
        out += [f"  {nombre_corto(c):32} {int(f['Empresas']):4d} empresas  {_n(f['Variación media del precio (%)'])} %" for c, f in t.iterrows()]
    if r["todas"] is not None:
        out += ["", f"Todas las empresas en esos períodos: {_n(r['todas'])} %"]
    return "\n".join(out)


if __name__ == "__main__":
    t = texto()
    print(t)
    with open(SALIDA, "w", encoding="utf-8") as f:
        f.write(t + "\n")
