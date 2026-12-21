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
chk("#FFCF4A" in I.ORO_CLARA and "#E09F0A" in I.ORO_CLARA and "#B8860B" not in I.ORO_CLARA, "Comenzar claro con el dorado intermedio (opción C, Guille 21/12)")
chk("color:var(--btntx)!important" in I.CSS, "el botón toma el color de letra de la paleta")
chk("--logo:" + I.CELESTE_CLARA in I.CSS and "--logo:" + I.CELESTE_OSCURA in I.CSS and "background:var(--logo)" in I.CSS, "«Cedears» celeste en el logo")
chk("Todo<span>Cedears</span>" in p and "color:var(--tx)!important" in I.CSS, "«Todo» del color del texto")
chk('<div class="ti-franja"></div>' in p and ".ti-franja{height:4px;background:" + I.FRANJA in I.CSS, "franja celeste-blanca-celeste arriba")
chk("rgba(246,180,14,.16)" in I.CSS and "rgba(246,180,14,.10)" in I.CSS, "resplandor dorado abajo a la izquierda en los dos modos")
chk("31CE91" not in I.CSS and "#059669" not in I.CSS, "ya no queda el verde en el inicio")
chk("stroke=\"var(--graf)\"" in p, "gráfico del celular en celeste")
chk("v===null){v='1'" in T.SCRIPT_TEMA and "prefers-color-scheme: light" in T.SCRIPT_TEMA and "<" not in T.SCRIPT_TEMA, "si el dispositivo no dice nada, arranca en oscuro (opción C, Guille 21/12)")
_fo = T.css_oscuro()
chk(".stApp::before" in _fo and I.CLARO["glow"] in _fo and I.OSCURO["glow"] in _fo and "html:has(.ti) .stApp::before{display:none}" in _fo, "fondo del inicio en toda la app, en los dos modos (Guille 21/12)")
chk("prefers-color-scheme: dark" in T.SCRIPT_TEMA and "if(v===null)" in T.SCRIPT_TEMA, "sin elección guardada, arranca según el dispositivo")
chk(T.SCRIPT_TEMA.index("getItem('mc-tema')") < T.SCRIPT_TEMA.index("prefers-color-scheme"), "la elección guardada manda sobre el dispositivo")
chk("v='0'" in T.SCRIPT_TEMA, "si no se puede saber, claro")
# 21/12 (Guille): todo entra en la pantalla, poco espacio entre la barra y el texto; la barra como estaba (todo el ancho)
chk('<div class="ti-tk"><div class="ti-it">' in I.pagina_html([{"nombre": "S&P 500", "valor": "1", "pct": "+1%", "signo": 1}], {}, None), "barra de cotizaciones como estaba")
chk("padding:104px" not in I.CSS and ".ti-hero{flex:0 0 auto" in I.CSS and "padding:32px 24px 44px" in I.CSS, "32 px entre la barra y el texto")
chk("(max-height:700px){.ti-hero{zoom:0.76" in I.CSS, "en pantallas bajas se achica para entrar")
chk('[data-testid="stMainBlockContainer"]{padding-bottom:0!important}' in I.CSS, "sin el espacio vacío de Streamlit abajo")
# v1.5.129 (Guille 21/12): inicio sin barra de cotizaciones; tabla de muestra sin ticker ni sector; Seg. Div. como cuadradito; celular centrado
src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py"), encoding="utf-8").read()
chk("_inicio.pagina_html(None, None, _toro())" in src and "_mk_ini" not in src, "el inicio no dibuja ni espera la barra de cotizaciones")
chk('class="ti-tk"' not in I.pagina_html(None, None, None), "sin barra de cotizaciones")
hi = I.hero_html()
chk(all(f["sub"] not in hi for f in I.FOTO), "tabla de muestra sin ticker ni sector")
chk(hi.count('class="ti-sc ti-sd2"') == 3 and "Muy seguro" not in hi, "Seg. Div. solo el cuadradito con el número")
chk(hi.count("align-items:center;text-align:center\"><small>") == 2, "celular: Dividendo y Seg. Div. centrados")
# 21/12 (Guille): «que quede más grande y ocupando también para abajo» → el bloque se agranda según la pantalla
chk("innerHeight" in I.SCRIPT_TAMANIO and "(W-48)/1290" in I.SCRIPT_TAMANIO and "Math.min(1.6" in I.SCRIPT_TAMANIO, "el tamaño se calcula con el alto y el ancho de la pantalla")
chk("<" not in I.SCRIPT_TAMANIO, "sin el signo «<» (Streamlit descarta el script entero si lo tiene)")
chk("{SCRIPT_TAMANIO}</script>" in src, "el script se carga con los demás (poner_esc)")
chk(".ti-hd-in{max-width:var(--ti-ancho,1296px)" in I.CSS, "la franja acompaña el ancho del bloque: el logo queda alineado")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
