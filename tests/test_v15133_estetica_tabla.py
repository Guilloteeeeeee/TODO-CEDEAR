"""Estética nueva de la tabla de empresas (Guille, 21/12/2026, opción 2 de Valoración). Correr: python tests/test_v15133_estetica_tabla.py"""
import sys, os
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import pandas as pd
from config import ajustes as A
from scoring.engine import CATEGORIAS
from ui import estilo as E, inicio as I, mercados as M, tabla_visual as TV, tema as T, variables as V
from ui.fuentes import css_condensada

ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)

base = {"ticker": "KO", "nombre": "The Coca-Cola Company", "pais": "Estados Unidos", "sector_macro": "Consumo Básico", "industria": "Bebidas sin alcohol",
        "precio_actual": 1234.5, "var_dia": -0.64, "market_cap": 3.991e11, "score_total": 36, "categoria": CATEGORIAS[3][1], "seg_div": 79.0, "metricas_usadas": 3, "metricas_total": 3}
h = TV.html_tabla_visual(pd.DataFrame([base, {**base, "ticker": "XX", "seg_div": None, "var_dia": None}]))
chk([c[0] for c in TV.COLUMNAS_BASE] == ["nombre", "ticker", "sector_txt", "pais", "market_cap", "precio_actual", "fv_upside", "score_total", "seg_div"], "columnas en el orden de la maqueta")
chk(dict((c[0], c[1]) for c in TV.COLUMNAS_BASE)["score_total"] == "Calidad de la Empresa", "título «Calidad de la Empresa»")
chk('<div class="c-nro">1</div>' in h and '<div class="c-nro">2</div>' in h, "columna Nro.")
chk("EE. UU." in h and "bandera" not in h and "mc-flag" not in h, "país con su nombre y sin bandera")
chk("<b>1.234,50</b>" in h and "US" not in TV._t_precio(base) and "-0,6%" in h, "precio sin signo, formato argentino, con la variación")
chk(TV._t_precio({"precio_actual": 10}) == '<div class="tn-pr"><b>10,00</b><span></span></div>', "sin variación no se inventa nada")
chk("399,1B" in h and "&#36;" not in TV._t_mcap(base), "capitalización sin signo y con coma")
v = TV._t_valoracion(base)
chk('class="k4"' in v and "left:64%" in v and 'title="Moderadamente Sobrevalorada"' in v, "puntito del color de la categoría, a la derecha lo caro")
chk(all(f'class="k{k}"' in TV._t_valoracion({**base, "categoria": c[1]}) for k, c in enumerate(CATEGORIAS, 1)), "las cinco categorías")
chk("left:3%" in TV._t_valoracion({**base, "score_total": 100}) and "left:97%" in TV._t_valoracion({**base, "score_total": 0}), "el puntito no se sale de la línea")
chk("tn-li" not in TV._t_valoracion({**base, "categoria": "DATOS INSUFICIENTES", "score_total": None}) and "tn-li" not in TV._t_valoracion({**base, "escision_etapa": 1}), "sin datos: texto, sin línea")
css = E.css()
chk(".tn .tn-ex,.tn .tn-no{display:none}" in css, "en la compu la Valoración va sin letras")
chk(".tn .tn-no{display:block" in css.split("@media (max-width:900px)")[-1] or ".tn .tn-no{display:block" in css, "en el celular se escribe la categoría")
chk("métr." not in h and "Muy seguro" not in h and "sdv-box" not in h, "puntajes sin letras: número y barrita")
chk(TV._t_puntaje(79) == '<div class="tn-sc"><b>79</b><span><i style="width:79%"></i></span></div>' and "—" in TV._t_puntaje(None), "barrita celeste o guion")
chk("#74ACDF" in E._OSCURA["barra"] and "#2A97E6" in E._CLARA["barra"], "barritas celestes en los dos modos")
chk([E._CLARA[f"f{k}"].lower() for k in range(1, 6)] == [c[2].lower() for c in CATEGORIAS], "los colores del puntito son los de las categorías")
chk("dividend_yield_actual" not in V.DEFECTO and "dividend_yield_actual" in V.CLAVES, "Dividend Yield: fuera de la tabla y para elegir en el Filtro")
chk(E._CLARA["oro"] == I.ORO_CLARA and E._OSCURA["oro"] == I.ORO_OSCURA, "«Evalúa tu Portfolio» en el mismo dorado que «Comenzar»")
chk(A.FUENTE_NUMEROS == "" and css_condensada() == "", "Inter en toda la app")
app = open(os.path.join(RAIZ, "app.py"), encoding="utf-8").read()
chk('"Resumen", "Nuestro Análisis", "Técnico", "Valuación"' in app and len(E.ICONOS_SOLAPAS) == 10, "solapas nuevas con un ícono cada una")
chk('st.container(key="cuerpo")' in app and "html.mc-oscuro{filter" not in T.CSS_OSCURO and ":not(:has(.tp-emp)) .st-key-cuerpo" in T.CSS_OSCURO, "el modo oscuro invierte el contenido, no la franja ni la tabla")
chk("<" not in css, "el CSS no lleva «<»")
it = M.armar({"BTC-USD": (45000.0, 46000.0)}, {"oficial": 1475.0})
chk(it[0]["valor"] == "$1.475,00" and it[1]["nombre"] == "Bitcoin" and it[1]["valor"] == "$45.000", "cotizaciones con $ adelante")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
