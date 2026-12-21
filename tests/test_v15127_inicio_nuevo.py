"""v1.5.127 (estética nueva de la pantalla de inicio, maqueta aprobada por Guille el 20/12/2026)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from ui import inicio as I
from ui import mercados as M
ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)
items = [{"nombre": "Dólar MEP", "valor": "$ 1.661,30", "var": "", "pct": "", "signo": 0},
         {"nombre": "S&P 500", "valor": "7.301,33", "var": "+104,73", "pct": "+1,46%", "signo": 1}]
p = I.pagina_html(items, {"S&P 500": [1, 2, 3, 2, 4, 5]}, "data:image/png;base64,xx")
chk(p.count('href="?inicio=0"') == 1 and ">Comenzar" in p, "un solo botón Comenzar")
chk("Powered by <b>Claude AI</b>" in p, "Powered by Claude AI")
chk("Aviso legal" not in p and "Developed by" not in p, "sin pie ni aviso legal en el inicio")
chk(all(x not in p for x in ("Mapa de Calor", "Buscar empresa", "mc-menu", "322 empresas")), "sin links, buscador, menú ni línea de datos")
chk('class="mc-tema ti-tema"' in p and 'href="?pagina=quienes"' in p, "interruptor de tema y toro")
chk("Todo<span>Cedears</span>" in p and "'Source Sans'" in I.CSS and "font-weight:800" in I.CSS, "logo con la letra de la app")
chk("No compres CEDEARs<br>a ciegas.<br><span>Conocelos antes de<br>invertir.</span>" in p, "título en 4 renglones")
chk("$ 1.661,30" in p and "+1,46%" in p and '<svg class="ti-sp"' in p, "barra de mercados con minigráfico")
chk("html.mc-oscuro:has(.ti){filter:none!important" in I.CSS, "en el inicio el modo oscuro tiene paleta propia (sin invertir)")
src = open("app.py", encoding="utf-8").read()
chk('("" if en_landing else' in src and "_inicio.pagina_html(" in src and "pie_html(APP_VERSION, aviso=aviso), unsafe_allow_html=True)\n        return\n\n    # v1.2.83" not in src, "app.py: franja propia y sin pie en el inicio")
idx = pd.date_range("2026-11-20", periods=6)
df = pd.concat({"^GSPC": pd.DataFrame({"Close": [1.0, 2, 3, 4, 5, 6]}, index=idx)}, axis=1)
chk(M._series_mes(df, ["^GSPC", "^NOEXISTE"]) == {"^GSPC": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]}, "serie del mes para los minigráficos")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
