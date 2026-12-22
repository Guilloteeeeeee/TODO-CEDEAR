"""Estética nueva de la tabla de empresas (Guille, 21/12/2026, opción 2 de Valoración). Correr: python tests/test_v15133_estetica_tabla.py"""
import sys, os, re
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
chk('class="k4"' in v and "left:64.0%" in v and 'title="Moderadamente Sobrevalorada"' in v, "puntito del color de la categoría, a la derecha lo caro")
chk(all(f'class="k{k}"' in TV._t_valoracion({**base, "categoria": c[1]}) for k, c in enumerate(CATEGORIAS, 1)), "las cinco categorías")
chk("left:3.0%" in TV._t_valoracion({**base, "score_total": 100}) and "left:97.0%" in TV._t_valoracion({**base, "score_total": 0}), "el puntito no se sale de la línea")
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
chk("<" not in M.SCRIPT_FLECHA and "SCRIPT_FLECHA}" in app and '<button type="button" class="mk-fl"' in M.barra_html(it), "la flecha de las cotizaciones es un botón que corre la barra")
# 22/12/2026 (Guille): difuminado, solapa elegida celeste y la misma estética en los ETFs
from ui import etfs as UE
chk(".mk-bar::after" in css and ".mk-bar.mk-izq::before" in css, "difuminado a los dos lados de las cotizaciones")
chk("mk-fi" in M.barra_html(it) and "mk-fi" in M.SCRIPT_FLECHA and "\n" not in M.SCRIPT_FLECHA and "mk-todo" in css, "flecha para volver y barra que se acomoda al ancho")
chk("--sol:#0F6FB8" in css and "--sol:#2B6396" in css, "solapa elegida en el celeste del título elegido de la tabla")
_te = UE.tabla_html([{"ticker": "SPY", "nombre": "SPDR S&P 500 ETF Trust", "categoria": "USA", "gestor": "State Street"}], {}, {}, {})
chk('class="tv2 tn te"' in _te and "US$" not in _te and "SPY" in _te, "tabla de ETFs con las piezas de la de empresas, sin signo en el precio")
chk('"analisis": "Nuestro Análisis"' in app and '"grafico": "Técnico"' in app and len(re.findall("mask", E.css_iconos_etf(["resumen", "composicion", "grafico", "noticias"]))) > 3, "ETF: solapas con los nombres y los íconos de las empresas")
chk(not any(".mc-oscuro" in open(os.path.join(RAIZ, "ui", f), encoding="utf-8").read() for f in ("estados_visual.py", "precio_vs.py", "ficha.py")), "la ficha no tiene un oscuro propio encima de la inversión (quedaba en claro)")
chk("min-height:48px}" in css and "min-height:62px" not in css and "padding:7px 12px;box-shadow:var(--t-orosh)" in css, "pantalla compacta (opción C) y botón «Evalúa tu Portfolio» ajustado al texto")
chk(abs(sum(c[2] for c in UE.COLUMNAS) + UE.ANCHO_NRO - 100) < 5, "ETFs: los anchos de las columnas siguen cerrando")
# progresión de los puntitos: el orden real de la app, con los datos guardados
import json, types
src = app[app.index("def filtrar_ordenar("):]; src = src[:src.index("\ndef ", 5)]
from ui import criterios as K
from scoring.seguimiento import CATEGORIAS_ORDEN
ns = {"pd": pd, "_criterios": K, "_normalizar": str, "st": None, "CATEGORIAS_ORDEN": CATEGORIAS_ORDEN, "COLUMNAS_BASE": TV.COLUMNAS_BASE, "ORDEN_INICIAL": ("market_cap", False), "MIN_METRICAS": 1}
exec(src, ns)
df = pd.DataFrame(json.load(open(os.path.join(RAIZ, "data", "cache_datos.json"), encoding="utf-8"))["data"])
df["sector_macro"] = "x"; df["industria"] = ""
fil = {"sectores": ["x"], "industrias": [], "categorias": list(df["categoria"].dropna().unique()), "paises": [], "mktcap_minimo": 0}
for asc in (False, True):
    ns["st"] = types.SimpleNamespace(session_state={"sort_col": "fv_upside", "sort_asc": asc})
    r = ns["filtrar_ordenar"](df, fil)
    con = r[r["categoria"].isin(CATEGORIAS_ORDEN) & (r["categoria"] != "DATOS INSUFICIENTES")]["score_total"].tolist()
    chk(len(con) > 200 and con == sorted(con, reverse=not asc), f"puntitos en progresión perfecta (asc={asc}, {len(con)} empresas)")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
