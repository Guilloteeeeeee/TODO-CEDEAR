"""v1.5.127 (21/12/2026): pantalla de inicio con los colores de Argentina y tema según el dispositivo. Correr: python tests/test_v15127_inicio_argentina.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui import inicio as I
from ui import tema as T

ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)

p = I.pagina_html([], {}, None)
chk("--acc:#1A8FE0" in I.CSS and "--acc:#74ACDF" in I.CSS, "mensaje celeste: vivo en la clara, de la bandera en la oscura")
chk("--btn:" + I.ORO_CLARA in I.CSS and "--btn:" + I.ORO_OSCURA in I.CSS and "--btntx:#1A1206" in I.CSS, "Comenzar dorado con letra oscura")
chk("color:var(--btntx)!important" in I.CSS, "el botón toma el color de letra de la paleta")
chk("--logo:" + I.CELESTE_CLARA in I.CSS and "--logo:" + I.CELESTE_OSCURA in I.CSS and "background:var(--logo)" in I.CSS, "«Cedears» celeste en el logo")
chk("Todo<span>Cedears</span>" in p and "color:var(--tx)!important" in I.CSS, "«Todo» del color del texto")
chk('<div class="ti-franja"></div>' in p and ".ti-franja{height:4px;background:" + I.FRANJA in I.CSS, "franja celeste-blanca-celeste arriba")
chk("rgba(246,180,14,.16)" in I.CSS and "rgba(246,180,14,.10)" in I.CSS, "resplandor dorado abajo a la izquierda en los dos modos")
chk("31CE91" not in I.CSS and "#059669" not in I.CSS, "ya no queda el verde en el inicio")
chk("stroke=\"var(--graf)\"" in p, "gráfico del celular en celeste")
chk("prefers-color-scheme: dark" in T.SCRIPT_TEMA and "if(v===null)" in T.SCRIPT_TEMA, "sin elección guardada, arranca según el dispositivo")
chk(T.SCRIPT_TEMA.index("getItem('mc-tema')") < T.SCRIPT_TEMA.index("prefers-color-scheme"), "la elección guardada manda sobre el dispositivo")
chk("v='0'" in T.SCRIPT_TEMA, "si no se puede saber, claro")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
