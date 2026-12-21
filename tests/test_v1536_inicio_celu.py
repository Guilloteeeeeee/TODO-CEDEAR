"""v1.5.36: pantalla de inicio en celu (tortas + tabla), «Aguarde» antes de la barra de mercados, ASML por dominio."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui import inicio
ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)
h = inicio.hero_html()
# v1.5.127 (estética nueva, Guille 20/12/2026): en el celu se apilan texto y vista previa; tortas y tabla se ven, el celular y Dividendo/Seg. Div. se ocultan
m980 = re.search(r"@media \(max-width:980px\)\{(.*?)\n\}", inicio.CSS, re.S).group(1)
m640 = re.search(r"@media \(max-width:640px\)\{(.*?)\n\}", inicio.CSS, re.S).group(1)
chk("flex-direction:column" in m980 and ".hr-der" in m980, "en pantallas angostas el texto va arriba y la vista previa abajo")
for c in ("hr-tt", "hr-ley", "hr-tj", "hr-bar", "hr-cel"):
    chk(f'class="{c}"' in h, f"clase {c} en el HTML")
chk(".hr-tj{display:none}" not in inicio.CSS and ".ti-port{display:none}" not in inicio.CSS, "las tortas no se esconden en el celu")
chk(".hr-cel{display:none}" in m640 and "nth-child(4)" in m640, "en el celu se ocultan el celular y la columna Dividendo")
chk("container-type:inline-size" in inicio.CSS and "@container" in inicio.CSS, "las tarjetas de tortas se acomodan al ancho (nada se sale del cuadro)")
chk("Evalu" in h and "Microsoft" in h, "sigue la vista previa con empresas reales")
src = open("app.py", encoding="utf-8").read()
# v1.5.43: la barra ya no frena la página (se dibuja al final si no estaba guardada), así que no hace falta el «Aguarde» previo
chk("_mk.obtener(esperar=0)" in src and 'ctx["barra"] = st.empty()' in src, "la barra de mercados no frena la página (v1.5.43)")
chk('APP_VERSION = "1.5.' in src, "version")
d = open("descargar_logos.py", encoding="utf-8").read()
# v1.5.52: el logo de ASML es el que mandó Guille (azul sobre blanco) y el programa de logos no lo pisa
chk(re.search(r'MANUALES = \{[^}]*"ASML"', d) is not None, "ASML: logo puesto a mano, no se pisa")
from PIL import Image
_px = Image.open("static/logos/ASML.png").convert("RGB").getpixel((2, 2))
chk(min(_px) > 240, "ASML: logo con fondo blanco (no el oscuro)")
print(f"OK {ok} MAL {mal}")
__import__("sys").exit(1 if mal else 0)      # v1.5.70: una prueba con MAL termina con error
