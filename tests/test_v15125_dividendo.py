"""v1.5.125 (Guille 13/12/2026): dividendo ÷ precio contra el rendimiento que publica Yahoo; más de medio punto → Stock Analysis + mail."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data import control_dividendo as CD  # noqa: E402
from data import stockanalysis as SA  # noqa: E402

OK = MAL = 0


def chk(c, m):
    global OK, MAL
    if c:
        OK += 1
    else:
        MAL += 1
        print("MAL:", m)


chk(not CD.no_cierra(2.0, 100, 2.5)[0] and CD.no_cierra(2.0, 100, 2.51)[0], "medio punto exacto cierra; más de medio punto no")
chk(not CD.no_cierra(2.0, 100, None)[0] and not CD.no_cierra(None, 100, 2.0)[0], "sin dato: no se controla")
chk(SA.leer_dividendo_anual('<div><span>Annual Dividend</span></div><div class="x">$0.68</div>') == 0.68, "Stock Analysis: dividendo anual")
chk(SA.leer_dividendo_anual("<p>Dividend Yield 2%</p>") is None, "Stock Analysis sin el dato")
filas = [{"ticker": "SBS", "annual_dividend": 0.28, "precio_actual": 4.76, "dy_yahoo_publicado": 2.2, "fuentes": {}},
         {"ticker": "KO", "annual_dividend": 2.04, "precio_actual": 70, "dy_yahoo_publicado": 2.95},
         {"ticker": "UGP", "annual_dividend": 0.56, "precio_actual": 5.34, "dy_yahoo_publicado": 5.5}]
al = CD.revisar(filas, lambda t: {"dividendo": 0.10} if t == "SBS" else {"error": "HTTP 404"}, {"UGP": {"annual_dividend": 0.38}})
chk([f["annual_dividend"] for f in filas] == [0.10, 2.04, 0.38], "SBS: Stock Analysis; KO cierra; UGP: último dato bueno")
chk(len(al) == 2 and "3.68 puntos" in al[0]["detalle"] and "último dato bueno" in al[1]["detalle"], "alertas con los números")
chk("Stock Analysis" in filas[0]["fuentes"]["annual_dividend"], "fuente marcada")
print(f"OK {OK} MAL {MAL}")
sys.exit(1 if MAL else 0)
