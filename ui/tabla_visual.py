"""
Tabla visual (definitiva desde v1.2.28). Una pieza de HTML (sin JavaScript) con una fila por empresa.
Los titulos son botones de Streamlit (los dibuja app.py, con los mismos anchos) y ordenan al tocarlos. Al pasar el mouse por un titulo
se ve su explicacion (v1.2.47: ya no hay signos de pregunta).

Columnas por defecto (v1.2.47), en este orden:
  Empresa              logo y nombre en negrita; abajo, la bandera del pais y el ticker. Al tocarlos se abre la pagina de la empresa (?empresa=TICKER)
  Sector e industria   informativo (no cambia la valoracion): el sector y, abajo, la industria
  Precio               precio de hoy, en dolares
  Capitalizacion bursatil
  Valoracion           solo la categoria, en letras de color y negrita (el Fair Value ya no va aca: esta en la pagina de la empresa o se suma
                       desde "Variables a ver en la tabla")
  Puntaje de calidad   caja con el puntaje (0-100) y, abajo, cuantas metricas se pudieron usar (por ahora es el puntaje de precio del screener)
Columnas opcionales: las que la persona suma desde "Variables a ver en la tabla" (ui/variables.py; los criterios son los de ui/criterios.py: Dividend Yield,
Fair Value, P/E...). Desde la v1.2.49 el titulo Empresa lleva un "?" con su explicacion, y ya no hay "Cómo leer la tabla".

Los signos $ se escriben como &#36; para que el markdown no los tome como formulas.
"""
import base64
import html
import math
import re
import statistics
from urllib.parse import quote

import pandas as pd

from config.industrias import industria_de
from config.sectors import etiqueta_sector, partes_sector
from ui.banderas import bandera_html
from ui.logos import logo_html
from ui.numeros import ar

# Color de texto (para leer sobre blanco) de cada color de categoria, y color del texto sobre el relleno de la etiqueta
_TEXTO_OSCURO = {"#eab308": "#a16207",      # v1.5.70: amarillo más tostado (contraste 4,9 a 1 sobre blanco; antes #ca8a04, 2,9 a 1)
                  "#82b93f": "#4d7a12", "#f97316": "#c2410c", "#dc2626": "#b91c1c"}
_TEXTO_EN_RELLENO = {"#15803d": "#ffffff", "#82b93f": "#1a2e05", "#eab308": "#3b2f00", "#f97316": "#2b1300", "#dc2626": "#ffffff"}

try:
    from config.ajustes import RANGO_FV_MARGEN, ESCALA_BARRA_VECES
except ImportError:      # ajustes.py viejo
    RANGO_FV_MARGEN, ESCALA_BARRA_VECES = 0.20, 1.8
try:
    from config.ajustes import AVISO_PODRIA_EN_TABLA
except ImportError:      # ajustes.py viejo
    AVISO_PODRIA_EN_TABLA = False


def texto_categoria(color):
    """Color de texto legible sobre blanco para una categoria con ese color de relleno."""
    return _TEXTO_OSCURO.get(str(color).lower(), color)


def sector_html(grupo, en_linea=False):
    """Sector en negrita y la industria entre parentesis (detalle de la empresa). Dos lineas, o una sola si en_linea."""
    sector, industria = partes_sector(grupo)
    if not sector:
        return "—"
    s = f"<b>{html.escape(sector)}</b>"
    if not industria:
        return s if en_linea else f'<div class="tv-sec">{s}</div>'
    ind = html.escape(industria)
    return f'{s} <span class="tv-ind">({ind})</span>' if en_linea else f'<div class="tv-sec">{s}<span class="tv-ind">({ind})</span></div>'


def sector_plano(grupo):
    """Sector (industria) en texto normal, sin negrita: es lo que va debajo del nombre en la tabla."""
    sector, industria = partes_sector(grupo)
    if not sector:
        return ""
    return html.escape(sector) + (f" ({html.escape(industria)})" if industria else "")


def escala_valoracion_html(mostrar_gris=False):
    """Escala de valoracion: cinco tramos de color con el nombre de cada categoria, de la mas barata (izquierda) a la mas cara
    (derecha) - el mismo orden y los mismos colores que el medidor de cada fila. El rango de puntaje de cada tramo queda en
    el texto que aparece al pasar el mouse."""
    from scoring.engine import CATEGORIAS, CATEGORIA_GRIS, nombre_visible
    rangos = ["70 o más", "58 a 69", "42 a 57", "30 a 41", "menos de 30"]
    tramos = []
    for (umbral, nombre, color, _), rango in zip(CATEGORIAS, rangos):
        txt = _TEXTO_EN_RELLENO.get(color.lower(), "#ffffff")
        aviso, principal = _partes_nombre(nombre_visible(nombre))
        hd = f'<span class="esc-hd">{html.escape(aviso)}</span>' if aviso else ""
        tramos.append(f'<div class="esc-s" style="background:{color};color:{txt}" title="Puntaje {rango}">'
                      f'<div>{hd}<b>{html.escape(_mayusculas(principal))}</b></div></div>')
    gris = (f'<div class="esc-gp"><span class="esc-gc" style="background:{CATEGORIA_GRIS[1]}">{html.escape(nombre_visible(CATEGORIA_GRIS[0]))}</span>'
            f'<span class="esc-gt">sin métricas suficientes</span></div>') if mostrar_gris else ""
    return ('<div class="esc"><div class="esc-t"><b>Escala de valoración</b></div>'
            f'<div class="esc-b">{"".join(tramos)}</div>'
            '<div class="esc-ej"><span>◀ Más barata</span><span>Más cara ▶</span></div>'
            f'{gris}</div>')

# Ayuda de cada titulo de la tabla: se ve al pasar el mouse por el titulo (v1.2.47; antes habia un signo de pregunta al lado de cada uno).
# clave de columna -> (titulo, texto). Las columnas que se suman desde "Variables a ver en la tabla" usan el texto de ui/criterios.py.
# Empresa (v1.2.49) va sin titulo adelante: es la frase tal cual, con la ultima oracion en azul.
# v1.5.143 (Guille, 28/12/2026): config/ajustes.VALORACION_CON_ANALISTAS
from config import ajustes as _aj                                                    # noqa: E402
_CON_ANALISTAS = bool(getattr(_aj, "VALORACION_CON_ANALISTAS", False))
AYUDA_COLUMNAS = {
    "nombre": ("Empresa", "Presioná en la empresa para información detallada."),
    "sector_txt": ("Sector e Industria", "A qué se dedica la empresa: su sector y su industria. Es solo información: no cambia la valoración ni el puntaje."),
    "precio_actual": ("Precio", "Lo que cuesta una acción en su mercado de origen, en dólares (US$). Se actualiza con Yahoo Finance cada pocos minutos "
                                "(puede tener demora); si no responde, queda el de la última actualización de los datos. "
                                "No es el precio del CEDEAR en pesos: ese está en la página de cada empresa."),
    "market_cap": ("Capitalización bursátil", "Lo que vale la empresa entera en la bolsa (precio × cantidad de acciones), en dólares (US$). "
                                              "M = millón, B = mil millones, T = un billón."),
    "fv_upside": ("Valoración", ("Una estimación: si la empresa cotiza barata, razonable o cara frente a sus propios múltiplos históricos y frente a lo proyectado por analistas para los próximos 12 meses. "
                                 if _CON_ANALISTAS else "Una estimación, no una recomendación: si la empresa cotiza barata, razonable o cara frente a sus propios múltiplos históricos. ") +
                                "El Fair Value (el precio que resultaría de esos múltiplos) está en la página de cada empresa; también lo podés sumar a la tabla "
                                "desde “Variables a ver en la tabla”, en el Filtro de empresas."),
    "ticker": ("Ticker", "El código con el que la empresa cotiza en su bolsa de origen."),
    "pais": ("País", "El país de la empresa."),
    "score_total": ("Calidad de la Empresa", "De 0 (más cara) a 100 (más barata). Por ahora es el puntaje de precio del screener; más adelante sumará la "
                                          "calidad del negocio."),
    # v1.5.119: frase de la maqueta aprobada el 10/11/2026
    "seg_div": ("Seguridad del Dividendo", "Estima el riesgo de que la empresa recorte su dividendo, con un puntaje de 0 a 100."),
}


def ayuda_texto(clave):
    """Texto que se ve al pasar el mouse por el titulo de una columna (titulo y explicacion), o '' si no hay."""
    from ui.criterios import POR_CLAVE
    if clave in AYUDA_COLUMNAS:
        titulo, texto = AYUDA_COLUMNAS[clave]
    elif clave in POR_CLAVE:
        titulo, texto = POR_CLAVE[clave]["nombre"], POR_CLAVE[clave]["ayuda"]
    else:
        return ""
    if clave == "nombre":
        return texto
    return f"**{titulo}.** {texto}"


def css_ayudas(pares):
    """v1.5.34 (pedido de Guille): la explicación de cada título de columna se abre HACIA ABAJO (el globito de Streamlit salía hacia arriba y tapaba la franja).
    `pares`: [(clave_del_botón, texto)] en el orden de las columnas; devuelve el CSS (un globito por botón, con :hover)."""
    n = len(pares)
    out = ['[class*="st-key-tvh_"]{position:relative}',
           '@keyframes tvtip{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}']
    for i, (clave, texto) in enumerate(pares):
        t = str(texto or "").replace("**", "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
        if not t:
            continue
        if i == 0:
            pos = "left:0"
        elif i >= n - 2:
            pos = "right:0"
        else:
            pos = "left:50%;margin-left:-135px"
        out.append(f'.st-key-tvh_{clave}:hover::after{{content:"{t}";position:absolute;top:calc(100% + 6px);{pos};width:270px;box-sizing:border-box;z-index:300;'
                   'background:#1f2937;color:#fff;font-size:.8rem;font-weight:400;line-height:1.4;text-align:left;white-space:normal;padding:9px 12px;border-radius:8px;'
                   'box-shadow:0 8px 22px rgba(15,23,42,.35);pointer-events:none;animation:tvtip .16s ease .3s both}')
    return "".join(out)


def css_ayuda_solapas(clave, textos):
    """v1.5.52 (pedido de Guille): la explicación de cada solapa aparece HACIA ARRIBA al pasar el mouse por su título (antes iba como texto fijo
    arriba de cada solapa). `clave`: key del st.container que envuelve a st.tabs; `textos`: uno por solapa, en orden (vacío = sin globito).
    Solo en pantallas con mouse: en el celular no hay «pasar el mouse», así que ahí sigue el texto de siempre (clase fch-intro) arriba de cada solapa.
    Las solapas de adentro de otra solapa (por ejemplo, las de Estados Financieros) llevan su propio contenedor y su CSS va DESPUÉS del de afuera
    (a igual especificidad gana el último)."""
    n = len(textos)
    out = ["@keyframes soltip{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}",
           "@media (hover:hover) and (min-width:700px){",
           f'.st-key-{clave} [role="tablist"]{{overflow:visible!important}}',
           f'.st-key-{clave} [role="tablist"]:hover{{z-index:60!important}}',      # la barra de solapas arma su propia capa (z-index 0): sin esto la tapa el encabezado
           f'.st-key-{clave} [role="tab"]{{position:relative}}',
           f".st-key-{clave} .fch-intro{{display:none}}"]
    for i, texto in enumerate(textos, 1):
        t = str(texto or "").replace("**", "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
        if not t:
            continue
        pos = "left:0" if i <= (n + 1) // 2 else "right:0"
        out.append(f'.st-key-{clave} [role="tablist"] > [role="tab"]:nth-child({i}):hover::after{{content:"{t}";position:absolute;bottom:calc(100% + 8px);{pos};'
                   "width:320px;box-sizing:border-box;z-index:1000;background:#1f2937;color:#fff;font-size:.8rem;font-weight:400;line-height:1.45;"
                   "text-align:left;white-space:normal;padding:9px 12px;border-radius:8px;box-shadow:0 8px 22px rgba(15,23,42,.35);pointer-events:none;"
                   "animation:soltip .16s ease .25s both}")
    out.append("}")
    return "".join(out)


# Columnas por defecto (clave de orden, titulo, ancho relativo). Los encabezados (botones de Streamlit) y las filas (grilla CSS) usan los mismos anchos.
COLUMNAS_BASE = [
    # Guille 21/12/2026 (maqueta aprobada): Nro. · Empresa · Ticker · Sector e Industria · País · Cap. · Precio · Valoración · Calidad · Seguridad del Dividendo
    ("nombre", "Empresa", 17.2), ("ticker", "Ticker", 6.6), ("sector_txt", "Sector e Industria", 13.4), ("pais", "País", 7.2),
    ("market_cap", "Capitalización bursátil", 8.0), ("precio_actual", "Precio", 10.6), ("fv_upside", "Valoración", 17.0),
    ("score_total", "Calidad de la Empresa", 7.9), ("seg_div", "Seguridad del Dividendo", 8.5),
]
ANCHO_NRO = 3.4         # la primera columna, «Nro.»: el lugar de la empresa en la tabla tal como está ordenada
ANCHO_EXTRA = 8.5
# v1.2.48: se puede sacar cualquier columna menos Empresa (v1.2.49: desde "Variables a ver en la tabla"). (clave, titulo) de las que se pueden sacar:
OPCIONALES = [(k, t) for k, t, _ in COLUMNAS_BASE if k != "nombre"]


def columnas_base(visibles=None):
    """Las columnas de siempre que se ven, en su orden. `visibles`: claves elegidas (None = todas). Empresa se ve siempre."""
    return [c for c in COLUMNAS_BASE if c[0] == "nombre" or visibles is None or c[0] in visibles]


def anchos(n_extra=0, visibles=None):
    """Anchos relativos de todas las columnas visibles (las de siempre que se ven y las agregadas)."""
    return [ANCHO_NRO] + [w for _, _, w in columnas_base(visibles)] + [ANCHO_EXTRA] * int(n_extra)


def css_columnas(n_extra=0, visibles=None):
    """Plantilla de la grilla de las filas para la cantidad de columnas visibles (solo vale en pantallas anchas: en el celular cada fila es una tarjeta)."""
    css = ".tv2-r{grid-template-columns:" + " ".join(f"minmax(0,{w}fr)" for w in anchos(n_extra, visibles)) + "}"
    # con columnas agregadas la tabla necesita más ancho: si no entra en la pantalla, se desliza de costado
    ancho = int(round(12.6 * sum(anchos(n_extra, visibles))))
    if int(n_extra):
        css += (f'@media (min-width:901px){{.stApp .st-key-tabla_emp{{overflow-x:auto}}.stApp .st-key-tabla_emp div[data-testid="stHorizontalBlock"]:has(.st-key-tvh_nombre),'
                f'.stApp .st-key-tabla_emp [data-testid="stElementContainer"]:has(>[data-testid="stMarkdown"] .tn){{min-width:{ancho}px!important;flex:none!important}}}}')
    return css


def css_movil(visibles=None):
    """Tarjeta del celular (v1.2.48): si se saco el Puntaje, el nombre de la empresa ocupa todo el ancho de la tarjeta."""
    if visibles is None or "score_total" in visibles:
        return ""
    return ('@media (max-width:900px){.tv2 .tv2-r,.tv2 .tv2-r:first-child{grid-template-areas:"emp emp emp" "sec sec sec" "val val val" "pre cap sdv"}}')


CSS = """
.tv2{border:0;border-radius:0 0 14px 14px;background:#fff;color:#1f2328;overflow:hidden;font-family:inherit;box-shadow:0 1px 2px rgba(15,23,42,.05),0 8px 22px rgba(15,23,42,.07)}
.tv2-r{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2.6fr) minmax(0,1.3fr) minmax(0,1.6fr) minmax(0,2fr) minmax(0,1.3fr);align-items:stretch;border-top:1px solid #f0f2f5}
.tv2-r:first-child{border-top:0}
.tv2-r>div{padding:5px 12px;min-width:0;display:flex;flex-direction:column;justify-content:center}
.tv2-r:nth-child(even){background:#f3f6f9}   /* v1.2.52: filas alternadas (antes la columna Valoracion tenia otro tono) */
.tv2-r:hover>div{background:#f8fafc}
.tv2-r:hover>.tv2-v{background:#eef2f6}
.tv2-c{align-items:center;text-align:center}
.tv2-emp{display:flex;align-items:center;gap:10px;min-width:0}
.tv2-ec{min-width:0;flex:1}
.tv2-l1{display:flex;align-items:center;gap:6px;min-width:0}
.tv2-pt{flex:none;color:#9ca3af;font-weight:400;margin:0 1px}
.tv2-nm{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px;font-weight:700;color:#111827;text-decoration:underline;text-decoration-color:rgba(75,85,99,.4);text-decoration-thickness:1px;text-underline-offset:3px}
.tv2-tk{flex:none;font-size:12.5px;font-weight:400;color:#4b5563;letter-spacing:.3px}
.tv2-mc{font-size:14px;font-weight:400;color:#111827;white-space:nowrap}
.tv2-l2{margin-top:2px;font-size:11.5px;font-weight:400;color:#4b5563;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tv2-dy{text-align:center}
.tv2-dyn{font-size:15px;font-weight:400;color:#111827;line-height:1.15}
.tv2-dy img{display:block;margin:4px auto 0}
.tv2-dyc .tv2-dyr{display:flex;align-items:center;justify-content:center;gap:8px}
.tv2-dyc img{margin:0}
.tv2-dym{font-size:11px;color:#4b5563;margin-top:2px}
.tv2-dym b{color:#374151;font-weight:400}
.tv-cat{display:flex;justify-content:center;margin-bottom:8px}
.tv2-vc{display:flex;flex-direction:column;align-items:center;gap:2px}
.tv2-vc .tv-cat{margin-bottom:0}
.tv-vl{text-align:center;line-height:1.2}
.tv-vh{display:block;font-size:12px;font-weight:600;opacity:.85}
.tv-vn{display:block;font-size:14px;font-weight:700}
.tv-up{font-weight:400;color:#374151}
.tv2-vc .tv-vn{font-size:15px;font-weight:700}
.tv2-fvs{font-size:12px;font-weight:400;color:#6b7280;white-space:nowrap}
.tv2-fvs span{color:#6b7280}
.tv2-pr{font-size:14px;font-weight:400;color:#111827;white-space:nowrap}
.tv2-fvc{font-size:14px;font-weight:400;color:#111827;white-space:nowrap}
.tv2-fvc span{font-size:13px;color:#4b5563}
a.tv2-l1,a.tv2-lg{text-decoration:none!important;color:inherit!important}
a.tv2-lg{flex:none;display:flex}
a.tv2-l1:hover .tv2-nm{text-decoration-color:#1d4ed8;color:#1d4ed8}
a.tv2-bd{text-decoration:none!important;color:inherit!important}
a.tv2-bd:hover .tv2-tk{color:#1d4ed8;text-decoration:underline}
a.tv2-tkc{text-decoration:none!important;color:inherit!important}
.tv-v2{position:relative;height:66px;margin:0 10px}
.tv-pl{position:absolute;top:0;transform:translateX(-50%);font-size:13px;font-weight:700;color:#111827;white-space:nowrap}
.tv-line{position:absolute;left:0;right:0;top:30px;height:4px;border-radius:2px;background:#bcd2e6}
.tv-band{position:absolute;top:-7px;height:18px;background:rgba(47,127,184,.24);border:1px solid rgba(31,106,165,.6);border-radius:4px;box-sizing:border-box}
.tv-fv{position:absolute;top:-9px;left:50%;width:3px;height:22px;background:#1f6aa5;border-radius:1px;transform:translateX(-50%)}
.tv-dot{position:absolute;top:-7px;width:18px;height:18px;border-radius:50%;border:2.5px solid #fff;box-shadow:0 0 0 1px #475569,0 1px 3px rgba(15,23,42,.35);transform:translateX(-50%);box-sizing:border-box}
.tv-fl{position:absolute;top:46px;left:50%;transform:translateX(-50%);font-size:13px;font-weight:600;color:#1f4e79;white-space:nowrap}
.tv-lbls{display:flex;justify-content:space-between;font-size:11.5px;color:#4b5563;margin-top:5px}
.tv-sub{font-size:12px;color:#4b5563;margin-top:4px}
.sdv-box{margin:0 auto;width:64px;height:64px;box-sizing:border-box;border:2px solid #d1d5db;border-radius:6px;overflow:hidden;display:flex;flex-direction:column;background:#fff}
.sdv-n{flex-grow:1;display:flex;align-items:center;justify-content:center;font-size:21px;font-weight:800;color:#111827;line-height:1}
.sdv-c{padding:2px 0;text-align:center;font-size:10px;font-weight:700;white-space:nowrap;line-height:1.25}
.sdv-no{font-size:16px;color:#9ca3af;text-align:center}
.tv-score{margin:0 auto;width:56px;border-radius:7px;overflow:hidden;border:2px solid #d1d5db;text-align:center;background:#fff}
.tv-num{font-size:17px;font-weight:700;line-height:26px;color:#111827}
.tv-met{font-size:10px;font-weight:400;color:#fff;line-height:15px}
.tv-t2{position:relative;height:8px;border-radius:4px;background:#e5e7eb;margin-top:12px}
.tv-d2{position:absolute;top:-3px;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px #94a3b8;transform:translateX(-50%);box-sizing:border-box}
.tv-dy{font-weight:700;font-size:15px}
/* v1.2.52 (prueba estetica): puntaje en pildora gris suave; Valoracion = estado en negrita y de color, calificador mas chico y gris debajo */
.tv2 .tv-score{width:auto;min-width:54px;border:0;border-radius:999px;background:#e9edf2;padding:3px 12px 4px;overflow:visible}
.tv2 .tv-num{font-size:19px;line-height:22px;font-weight:700;color:#1f2937}
.tv2 .tv-met{background:transparent!important;color:#6b7280;font-size:10.5px;line-height:12px}
/* Valoracion: dos lineas (calificador arriba, estado abajo), las dos de color y en negrita */
.tv2-r .tv-vn .tv-ln1,.tv2-r .tv-vn .tv-ln2{font-weight:700}
}

.b52{max-width:190px;margin:0 auto}
.b52-top{position:relative;height:15px}
.b52-hoy{position:absolute;top:0;transform:translateX(-50%);white-space:nowrap;font-size:11.5px;font-weight:700;color:#0f172a;line-height:15px}
.b52-bar{position:relative;height:6px;border-radius:3px;background:#d5dbe3;margin:2px 0 0}
.b52-mid{position:absolute;left:50%;top:-2px;width:2px;height:10px;background:#9aa4b2;transform:translateX(-50%)}
.b52-dot{position:absolute;top:-3px;width:12px;height:12px;border-radius:50%;background:#475569;border:2px solid #fff;box-shadow:0 0 0 1px #94a3b8;transform:translateX(-50%);box-sizing:border-box}
.b52-x{display:grid;grid-template-columns:1fr 1fr 1fr;margin-top:4px;font-size:11px;color:#4b5563;line-height:1.25}
.b52-x span:nth-child(2){text-align:center}.b52-x span:nth-child(3){text-align:right}
.b52-x small{display:block;font-size:10.5px;color:#9ca3af}
.b52.grande{max-width:none}
.b52.grande .b52-hoy{font-size:13px;height:18px;line-height:18px}.b52.grande .b52-top{height:18px}
.b52.grande .b52-bar{height:8px;border-radius:4px}.b52.grande .b52-dot{width:16px;height:16px;top:-4px}
.b52.grande .b52-mid{height:14px;top:-3px}
.b52.grande .b52-x{font-size:13px;font-weight:600;color:#111827;margin-top:6px}
.b52.grande .b52-x small{font-size:11px;font-weight:400;color:#6b7280}
.tv-dy small{font-weight:600;font-size:12px;display:block;margin-top:2px}
.tv-mc{font-size:14px;font-weight:700;color:#111827}
.tv-sec{line-height:1.25}
.tv-sec b{display:block;font-size:14px;color:#111827}
.tv-ind{display:block;margin-top:1px;font-size:12px;color:#4b5563}
.tv-meta .tv-ind{display:inline;margin:0}
.tv-emp .tv-meta b{color:#374151;font-weight:700}
.emp-vol{display:inline-block;margin:14px 0 6px;font-size:14.5px;font-weight:600;color:#1d4ed8!important;text-decoration:none!important}
.emp-vol:hover{text-decoration:underline!important}
.emp-h{display:flex;align-items:center;gap:16px;margin:8px 0 4px}
.emp-n{font-size:2rem;font-weight:800;line-height:1.15;color:#0f172a;letter-spacing:-.4px}
.emp-n span{font-weight:700;color:#475569;font-size:1.5rem}
.emp-s{margin-top:5px;font-size:14.5px;color:#374151}
.emp-s b{color:#111827}
.emp-k{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:14px 0 6px}
.emp-b{border:0;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px rgba(15,23,42,.07);border-radius:14px;padding:12px 14px 14px;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:flex-start}
.emp-bt{font-size:12.5px;font-weight:600;color:#4b5563;margin-bottom:8px;letter-spacing:.2px;text-align:center}
.emp-bt small{display:block;font-size:10.5px;font-weight:500;color:#6b7280;letter-spacing:0;margin-top:1px}
.emp-b .tv2-pr,.emp-b .tv2-fvc{font-size:22px}
.emp-b .tv-score{width:66px;border-radius:8px}
.emp-b .tv-num{font-size:21px;line-height:36px}
.emp-b .tv-met{font-size:11px;line-height:19px}
.emp-b .tv2-dyn{font-size:22px}
.emp-b .tv2-dym{font-size:12px;margin-top:3px}
.emp-b .tv2-dy img{margin:5px auto 0}
.emp-b .tv2-fvc span{font-size:16px}
.emp-b .tv-vn{font-size:17px}
.emp-barra{border:0;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px rgba(15,23,42,.07);border-radius:14px;padding:14px 18px 6px;margin:10px 0;background:#fff}
.emp-barra .tv-v2{margin:0 24px}
.emp-barra small{display:block;color:#4b5563;font-size:12.5px;margin:2px 0 10px;line-height:1.4}
.esc{margin:14px 0 4px}
.esc-t{display:flex;align-items:baseline;gap:10px;margin-bottom:6px;font-size:14px;color:#111827}
.esc-t span{font-size:12px;color:#4b5563}
.esc-b{display:flex;flex-wrap:nowrap;gap:2px}
.esc-s{flex:1 1 0;min-width:0;padding:10px 6px;text-align:center;line-height:1.25;display:flex;align-items:center;justify-content:center;overflow-wrap:anywhere}
.esc-s:first-child{border-radius:8px 0 0 8px}
.esc-s:last-child{border-radius:0 8px 8px 0}
.esc-s b{display:block;font-size:13px;font-weight:700}
.esc-hd{display:block;font-size:11px;font-weight:500;opacity:.9}
.esc-ej{display:flex;justify-content:space-between;margin-top:4px;font-size:11.5px;font-weight:600;color:#4b5563}
.esc-gp{margin-top:6px}
.esc-gc{display:inline-block;color:#fff;font-size:11.5px;font-weight:700;padding:2px 10px;border-radius:10px;margin-right:8px}
.esc-gt{font-size:12px;color:#4b5563}
@media (max-width:700px){
.esc-b{flex-direction:column}
.esc-s{flex:none;padding:8px 10px}
.esc-s:first-child{border-radius:8px 8px 0 0}
.esc-s:last-child{border-radius:0 0 8px 8px}
.esc-s b{display:inline;font-size:13.5px}
.esc-hd{display:inline;margin-right:5px}
.esc-ej{display:none}
}
.st-key-descarga_excel button{font-size:13px;color:#4b5563;padding:2px 0;min-height:0}
.st-key-descarga_excel button:hover{color:#111827;text-decoration:underline}
.tv-ini{font-family:inherit}
.flt-t{font-size:13px;font-weight:700;color:#374151;margin:12px 0 2px}
.crit-t{font-size:13px;font-weight:700;color:#374151;margin:0 0 4px}
.crit-t span{font-weight:500;color:#6b7280}
.st-key-buscador{margin:10px 0 4px}
.st-key-buscador input{padding-left:44px!important;height:48px;font-size:15.5px;border-radius:14px;background-color:#fff;border:0!important;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px rgba(15,23,42,.07);background-repeat:no-repeat;background-position:15px center;background-size:20px;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'><circle cx='11' cy='11' r='7'/><line x1='21' y1='21' x2='16.65' y2='16.65'/></svg>")}
.st-key-buscador [data-baseweb='input'],.st-key-buscador [data-baseweb='base-input']{background:transparent!important;border:0!important}
/* v1.2.51: la lupa es un boton (envia la busqueda; Enter tambien) que se apoya sobre el dibujo de la lupa */
.st-key-buscador{position:relative}.st-key-buscador [data-testid='stForm']{border:0!important;padding:0!important}
.st-key-buscador [data-testid='stFormSubmitButton']{position:absolute;left:0;top:0;bottom:0;width:46px;z-index:5}
.st-key-buscador [data-testid='stFormSubmitButton'] button{width:46px;height:100%;min-height:36px;background:transparent!important;border:0!important;box-shadow:none!important;color:transparent!important;padding:0;cursor:pointer}
.st-key-buscador [data-testid='stFormSubmitButton'] button *{opacity:0}
.st-key-buscador [data-testid='stElementContainer']{width:100%}
.st-key-buscador input::placeholder{color:#6b7280;opacity:1}
/* v1.2.64: buscador con sugerencias (un selectbox que se escribe): sin la flechita, con la lupa de fondo; las sugerencias salen debajo */
.st-key-buscador button[aria-label='Open'],.st-key-buscador [data-baseweb='select'] svg,.st-key-buscador [data-testid='stSelectbox'] svg{display:none!important}
.st-key-buscador [role='group'],.st-key-buscador [data-baseweb='select']>div{background:transparent!important;border:0!important;box-shadow:none!important}
}
[data-testid="stButtonGroup"] button{border:1px solid #cfd8e3;border-radius:18px;background-color:#fff;color:#374151;padding:3px 13px;font-size:13.5px;transition:background .12s,border-color .12s}
[data-testid="stButtonGroup"] button:hover{background:#eef3f8;border-color:#9fb3c8;color:#222d36}
[data-testid="stButtonGroup"] button[aria-pressed="true"],[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"]{background:#222d36!important;border-color:#222d36!important;color:#fff!important;font-weight:600}
[data-testid="stButtonGroup"] button[aria-pressed="true"] p,[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"] p{color:#fff}
[data-testid="stButtonGroup"] button[aria-pressed="true"]:hover{background:#33414d!important;border-color:#33414d!important;color:#fff!important}
/* Celular y pantallas angostas (v1.2.47): cada fila pasa a ser una tarjeta; el encabezado de botones se esconde y aparece el selector
   "Ordenar por" (st-key-orden_movil_caja). Cada celda tiene su clase (c-emp, c-sec, c-pre, c-cap, c-val, c-pts; c-x = criterios agregados) */
.st-key-orden_movil_caja{display:none}
.tv2-lbl{display:none}
.tv2-bd{display:flex;align-items:center;gap:6px;margin-top:2px;font-size:12px;color:#4b5563;white-space:nowrap}
.tv2-sc{font-size:13.5px;font-weight:400;color:#111827;line-height:1.25;overflow-wrap:break-word;word-break:normal;hyphens:none}
.tv2-sc .tv2-pt{margin:0 6px}
.tv2-si{font-size:12.5px;font-weight:400;color:#4b5563}
.tv2-ni{font-size:12.5px;color:#6b7280}
.tv-buscar{margin:6px 0 4px}
/* v1.5.8: sin leyenda ni link de Excel arriba. La ayuda "Presioná en la empresa..." va en un "?" del título Empresa; el Excel es un ícono (flecha + logo)
   que no ocupa lugar: la caja mide 0 y el botón flota sobre la esquina derecha de los títulos. En el celular (sin títulos) vuelve a su lugar, chico y a la derecha. */
.st-key-fila_excel{position:relative;display:block!important;height:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:visible!important;z-index:6}
[data-testid="stLayoutWrapper"]:has(>.st-key-fila_excel){margin-bottom:-0.22rem!important}
.st-key-fila_excel .st-key-descarga_excel{position:absolute!important;right:0;top:-26px;width:auto!important;margin:0!important}
.st-key-fila_excel .st-key-descarga_excel button{width:52px;min-height:32px;height:32px;padding:0!important;border:1px solid #d5dde6;border-radius:9px;font-size:0!important;color:transparent!important;box-shadow:0 1px 3px rgba(15,23,42,.18);
  background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 46 32'%3E%3Cpath d='M11 6v14M5.5 14.5 11 20l5.500-5.500' fill='none' stroke='%23374151' stroke-width='2.8' stroke-linecap='round' stroke-linejoin='round'/%3E%3Crect x='22' y='3' width='21' height='26' rx='3' fill='%231D6F42'/%3E%3Cpath d='M28 10.500l9 11M37 10.500l-9 11' stroke='%23fff' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E") center/38px 26px no-repeat}
.st-key-fila_excel .st-key-descarga_excel button *{font-size:0!important;color:transparent!important}
.st-key-fila_excel .st-key-descarga_excel button:hover{background-color:#eef2f7;border-color:#9fb3c8}
/* v1.5.10: interruptor Empresas | ETFs a la izquierda de la misma franja (el de la tabla en la que estás va en verde) */
.st-key-sw_tablas{position:absolute!important;left:0;top:-26px;display:flex!important;flex-direction:row!important;flex-wrap:nowrap;gap:0!important;width:auto!important;height:32px;border:1px solid #c3ccd8;border-radius:9px;overflow:hidden;background:#fff;box-sizing:border-box}
.st-key-sw_tablas [data-testid="stElementContainer"]{width:auto!important;flex:0 0 auto;margin:0!important}
.st-key-sw_tablas button{min-height:30px;height:30px;padding:0 20px;border:0!important;border-radius:0!important;box-shadow:none!important;background:#fff;color:#374151}
.st-key-sw_tablas button p{font-size:14.5px;font-weight:700;color:inherit!important;white-space:nowrap;margin:0}
.st-key-sw_tablas button:hover{background:#eef2f7;color:#111827}
.st-key-sw_tablas button[kind="primary"],.st-key-sw_tablas [data-testid="stBaseButton-primary"]{background:#15803d!important;color:#fff!important}
.st-key-sw_tablas button[kind="primary"]:hover,.st-key-sw_tablas [data-testid="stBaseButton-primary"]:hover{background:#166534!important;color:#fff!important}
/* v1.5.14: en la misma fila, a la derecha del interruptor: el buscador (lupita) y el botón «Filtro de Empresas / ETFs» que despliega el filtro */
.st-key-fila_excel .st-key-buscador{position:absolute!important;left:188px;top:-26px;width:250px;margin:0!important;z-index:7}
.st-key-fila_excel .st-key-buscador input{height:32px;font-size:14.5px;border-radius:9px;border:1px solid #c3ccd8!important;box-shadow:none;padding-left:36px!important;background-position:11px center;background-size:17px}
.st-key-fila_excel .st-key-buscador [data-baseweb='select']{min-height:32px}
.st-key-btn_filtro{position:absolute!important;left:450px;top:-26px;margin:0!important;width:auto!important;z-index:7}
.st-key-btn_filtro [data-testid="stElementContainer"]{width:auto!important}
.fl-btn{display:flex;align-items:center;gap:8px;height:32px;padding:0 14px;border:1px solid #c3ccd8;border-radius:9px;background:#fff;font-weight:700;font-size:14.5px;color:#1e3a5f;cursor:pointer;box-sizing:border-box;white-space:nowrap;user-select:none}
.fl-btn:hover{background:#eef2f7;border-color:#9fb3c8}
.fl-btn svg{flex:none;display:block}
.fl-btn .fl-c{transition:transform .15s}
body:has(#bn-filtro:checked) .fl-btn{background:#e6efff;border-color:#1d4ed8}
body:has(#bn-filtro:checked) .fl-btn .fl-c{transform:rotate(180deg)}
/* el "?" del título Empresa / ETF (la explicación se ve al pasar el mouse) */
.st-key-tvh_nombre button p::after,.st-key-tvh_e_nombre button p::after{content:"?";display:inline-block;width:16px;height:16px;line-height:15px;margin-left:6px;border:1.5px solid currentColor;border-radius:50%;font-size:11px;font-weight:700;text-align:center;vertical-align:1px;opacity:.85}
@media (max-width:900px){
.st-key-fila_excel{height:auto!important;margin:0 0 .25rem!important;display:flex!important;flex-direction:row!important;flex-wrap:wrap;gap:10px!important;align-items:center!important;justify-content:space-between!important}
.st-key-fila_excel [data-testid="stLayoutWrapper"]{width:auto!important}
.st-key-fila_excel>[data-testid="stLayoutWrapper"]:has(.st-key-sw_tablas){order:1}
.st-key-fila_excel>[data-testid="stElementContainer"]:has(.st-key-descarga_excel),.st-key-fila_excel>.st-key-descarga_excel{order:2}
.st-key-fila_excel::after{content:"";order:2;flex:0 0 100%;height:0;width:0}      /* corte de línea: arriba interruptor + Excel; abajo buscador + Filtro */
.st-key-fila_excel>[data-testid="stLayoutWrapper"]:has(.st-key-buscador){order:3;flex:1 1 0;min-width:130px}
.st-key-fila_excel .st-key-buscador{position:static!important;width:100%}
.st-key-fila_excel .st-key-buscador input{height:44px;font-size:16px}
.st-key-fila_excel>[data-testid="stLayoutWrapper"]:has(.st-key-btn_filtro){order:4;flex:0 0 auto}
.st-key-btn_filtro{position:static!important}
.fl-btn{height:44px;font-size:16px}
.st-key-sw_tablas{position:static!important;height:40px}
.st-key-sw_tablas button{min-height:38px;height:38px;padding:0 22px}
[data-testid="stLayoutWrapper"]:has(>.st-key-fila_excel){margin-bottom:0!important}
.st-key-fila_excel .st-key-descarga_excel{position:static!important}
}
/* "Variables a ver en la tabla" (v1.2.49): pastillas que se prenden y se apagan; las elegidas llevan tilde y van en negrita */
.vars-t{font-size:14px;font-weight:700;color:#111827;margin:2px 0 6px}
.st-key-vars_chips,.st-key-vars_chips_mult,.st-key-vars_chips_tec{display:flex!important;flex-direction:row!important;flex-wrap:wrap;gap:7px 8px!important;margin:4px 0 6px}
.st-key-vars_chips>div,.st-key-vars_chips_mult>div,.st-key-vars_chips_tec>div{width:auto!important;flex:0 0 auto}
.st-key-vars_chips button,.st-key-vars_chips_mult button,.st-key-vars_chips_tec button{min-height:34px;padding:2px 13px;border-radius:18px;font-size:13.5px;transition:background .12s,border-color .12s}
.st-key-vars_chips button p,.st-key-vars_chips_mult button p,.st-key-vars_chips_tec button p{font-size:13.5px;margin:0}
.vars-g{font-size:11.5px;font-weight:600;letter-spacing:.4px;text-transform:uppercase;color:#6b7280;margin:8px 0 0}
[class*="st-key-varoff_"] button{background:#fff;border:1px solid #cfd8e3;color:#4b5563;font-weight:400}
[class*="st-key-varoff_"] button:hover{background:#eef3f8;border-color:#9fb3c8;color:#222d36}
[class*="st-key-varon_"] button{background:#e8f0fe;border:1px solid #1d4ed8;color:#1e3a8a}
[class*="st-key-varon_"] button p{font-weight:700}
[class*="st-key-varon_"] button:hover{background:#dbe7fd;border-color:#1d4ed8;color:#1e3a8a}
.st-key-vars_reiniciar{margin:0 0 4px}
[class*="st-key-fb_"]{margin:0}
@media (max-width:900px){
div[data-testid="stHorizontalBlock"]:has(.st-key-tvh_nombre){display:none!important}
.st-key-orden_movil_caja{display:block}
div[data-testid="stElementContainer"]:has(.tv2){margin-top:0!important}
.tv2{border:0;background:transparent;border-radius:0;overflow:visible;box-shadow:none}
.tv2 .tv2-r,.tv2 .tv2-r:first-child{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-areas:"emp emp pts" "sec sec sec" "val val val" "pre cap sdv";
 gap:0;border:0;border-radius:14px;background:#fff;margin:0 0 12px;padding:4px 2px;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px rgba(15,23,42,.08)}
.tv2-r>div{padding:6px 10px}
.tv2-r:hover>div,.tv2-r:hover>.tv2-v,.tv2-r>.tv2-v{background:transparent}
.tv2-r>.c-emp{grid-area:emp}
.tv2-r>.c-pts{grid-area:pts;align-items:flex-end}
.tv2-r>.c-pts .tv2-lbl{text-align:right;white-space:nowrap;font-size:10px}
.tv2-r>.c-sec{grid-area:sec}
.tv2-r>.c-val{grid-area:val}
.tv2-r>.c-pre{grid-area:pre}
.tv2-r>.c-cap{grid-area:cap}
.tv2-r>.c-sdv{grid-area:sdv;border-top:1px solid #f0f2f5;padding-top:8px}
.tv2-r>.c-sdv .sdv-box{margin:0}
.tv2-r>.c-x{grid-area:auto}
.tv2-r>.c-sec,.tv2-r>.c-val,.tv2-r>.c-pre,.tv2-r>.c-cap,.tv2-r>.c-x{align-items:flex-start;justify-content:flex-start;text-align:left;border-top:1px solid #f0f2f5;padding-top:8px}
.tv2-lbl{display:block;font-size:10.5px;font-weight:400;color:#4b5563;margin-bottom:2px;letter-spacing:.2px}
.tv2-r>.c-val .tv2-vc,.tv2-r>.c-val .tv-vl{align-items:flex-start;text-align:left}
.tv2-r>.c-val .tv-cat{justify-content:flex-start}
.tv2-nm{font-size:15px}
.tv2-l2{white-space:normal}
.tv-ln1,.tv-ln2{display:inline}
}
span[data-baseweb="tag"]{background:#e8eef5!important;border-radius:14px!important}
span[data-baseweb="tag"],span[data-baseweb="tag"] span{color:#1f2937!important}
span[data-baseweb="tag"] svg{fill:#475569!important}
"""

# Colores del encabezado (barra gris pizarra oscura, la misma gama del logo, con titulos blancos centrados; la columna Valoracion un poco mas oscura)
_BARRA = "#d3e6fa"      # v1.2.83: celeste suave (antes gris oscuro), para que no se funda con la franja negra de arriba; los titulos van en azul oscuro
_BARRA_VAL = "#c2dbf6"
_TXT_BARRA = "#1e3a5f"


def _css_flechas(sort_col=None, sort_asc=True):
    """v1.2.52: flechitas chicas de orden en TODOS los titulos (apagadas: se puede ordenar por cualquiera; la columna activa la lleva prendida y
    apunta hacia donde se ordena). Se dibujan con CSS, no en el texto del boton."""
    base = '[class*="st-key-tvh_"] button [data-testid="stMarkdownContainer"]'
    css = (f'{base}{{display:flex;align-items:center;justify-content:center;gap:5px}}'
           f'{base}::after{{content:"\\25BE";font-size:9px;line-height:1;opacity:.45}}')
    if sort_col and re.fullmatch(r"[A-Za-z0-9_]+", str(sort_col)):
        css += (f'.st-key-tvh_{sort_col} button [data-testid="stMarkdownContainer"]::after'
                f'{{content:"{chr(92) + ("25B4" if sort_asc else "25BE")}";font-size:10px;opacity:1}}')
    return css


def css_encabezado(sort_col=None, n_extra=0, visibles=None, sort_asc=True):
    """CSS de la fila de titulos (botones de Streamlit con la clave 'tvh_<columna>') y de la grilla de las filas para `n_extra` criterios agregados.
    Gris oscuro neutro con titulos blancos; la columna Valoracion un poco mas oscura. La columna por la que se ordena se reconoce por la flecha.
    v1.2.47: sin los globitos "?" (la explicacion se ve al pasar el mouse por el titulo) y sin "(Cotizacion origen)" debajo de Precio.
    `sort_col` se acepta por compatibilidad. v1.2.48: `visibles` son las columnas de siempre que se ven (None = todas)."""
    base = 'div[data-testid="stHorizontalBlock"]:has(.st-key-tvh_nombre)'
    return (
        css_columnas(n_extra, visibles) + css_movil(visibles)
        + f'{base}{{gap:0!important;background:{_BARRA};border:1px solid {_BARRA};border-radius:14px 14px 0 0;align-items:stretch!important}}'
        f'{base} [data-testid="stColumn"]{{min-width:0!important;padding:0!important}}'
        f'{base} [data-testid="stElementContainer"]{{width:100%}}'
        '[class*="st-key-tvh_"] button{width:100%;min-height:46px;background:transparent;border:0;border-radius:0;box-shadow:none;color:' + _TXT_BARRA + '}'
        '[class*="st-key-tvh_"] button p{font-size:14.5px;font-weight:600;color:' + _TXT_BARRA + ';margin:0;padding:0 2px;letter-spacing:0;white-space:normal;word-break:keep-all;overflow-wrap:normal;text-overflow:clip;overflow:visible;line-height:1.2;text-align:center}'
        '[class*="st-key-tvh_"] button div,[class*="st-key-tvh_"] button [data-testid="stMarkdownContainer"]{white-space:normal;overflow:visible;text-overflow:clip}'
        '[class*="st-key-tvh_"] button:hover{background:rgba(30,64,120,.10);color:' + _TXT_BARRA + '}'
        '[class*="st-key-tvh_"] button:focus,[class*="st-key-tvh_"] button:active{color:' + _TXT_BARRA + ';box-shadow:none;background:rgba(30,64,120,.10)}'
        f'{base} [data-testid="stColumn"] [data-testid="stVerticalBlock"]{{gap:0!important}}'
        '[class*="st-key-tvh_"] button{padding-left:3px!important;padding-right:3px!important}'
        'div[data-testid="stElementContainer"]:has(.tv2){margin-top:-1rem}'
        + _css_flechas(sort_col, sort_asc)
    )


def _n(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def _txt(x, defecto=""):
    """Texto no vacio o `defecto` (los vacios de pandas llegan como NaN y no deben verse como 'nan')."""
    return x if isinstance(x, str) and x.strip() else defecto


def _money(x):
    v = _n(x)
    if v is None:
        return "—"
    return "US&#36;&nbsp;" + ar(f"{v:,.1f}" if abs(v) >= 10 else f"{v:,.2f}")      # un decimal (US$ 192,3); debajo de 10 dólares, dos (US$ 1,53; Guille 26/12/2026)


def _mcap(x):
    v = _n(x)
    if not v or v <= 0:
        return "—"
    for lim, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if v >= lim:
            return "US&#36;&nbsp;" + ar(f"{v / lim:.1f}") + suf
    return "US&#36;&nbsp;" + ar(f"{v:,.0f}")


def _clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def _nombre_limpio(nombre, ticker):
    """Nombre sin comas ni puntos colgados al final (Yahoo viejo lo cortaba a ~30 letras: 'Financial Group,')."""
    n = _txt(nombre, ticker).strip()
    while n and n[-1] in ",;:-/ ":
        n = n[:-1].rstrip()
    return n or ticker


def _href_empresa(ticker, estado=None):
    """Link a la pagina de una empresa. `estado` (opcional) lleva los filtros para poder volver a la tabla tal como estaba."""
    h = "?empresa=" + quote(str(ticker), safe="")
    return h + ("&f=" + estado if estado else "")


def _celda_empresa(row, estado=None):
    """v1.2.59: una sola linea: logo chico, nombre en negrita, punto, ticker y la bandera del pais al lado del ticker (todo es un link a la pagina de la empresa)."""
    t = _txt(row.get("ticker"), "—")
    nombre = html.escape(_nombre_limpio(row.get("nombre"), t))
    pais = row.get("pais")
    bandera = bandera_html(pais, chica=True) if isinstance(pais, str) and pais else ""
    href = html.escape(_href_empresa(t, estado), quote=True)
    ttl = f'Ver la página de {nombre}'
    return (f'<div class="tv2-emp"><a class="tv2-lg" href="{href}" target="_self" title="{ttl}">{logo_html(t, 26)}</a><div class="tv2-ec">'
            f'<a class="tv2-l1" href="{href}" target="_self" title="{ttl}"><span class="tv2-nm">{nombre}</span><span class="tv2-pt">·</span>'
            f'<span class="tv2-tk">{html.escape(t)}</span>{bandera}</a></div></div>')


def sector_industria(row):
    """(sector, industria) para mostrar en la tabla: el sector es el de siempre (config/sectors.py) y la industria sale de config/industrias.py.
    Es informacion: no interviene en ningun calculo. Si la fila ya trae las columnas `sector_macro` e `industria`, se usan esas."""
    sector = _txt(row.get("sector_macro"), "")
    industria = _txt(row.get("industria"), "")
    if not sector:
        sector = partes_sector(row.get("sector"))[0] or ""
    if not industria:
        industria = industria_de(row.get("ticker")) or partes_sector(row.get("sector"))[1] or ""
    return sector, industria


def _celda_sector(row):
    sector, industria = sector_industria(row)
    if not sector:
        return '<span class="tv2-ni">—</span>'
    ind = f'<span class="tv2-pt">·</span><span class="tv2-si">{html.escape(industria)}</span>' if industria else ""
    return f'<div class="tv2-sc">{html.escape(sector)}{ind}</div>'


def _celda_mcap(row):
    return f'<span class="tv2-mc">{_mcap(row.get("market_cap"))}</span>'


def _mayusculas(texto):
    """Cada palabra con su inicial en mayuscula ("significativamente sobrevalorada" -> "Significativamente Sobrevalorada")."""
    return " ".join(w[:1].upper() + w[1:] for w in str(texto).split(" "))


def _partes_nombre(texto):
    """('Podría estar', 'significativamente infravalorada'): el aviso de que es una estimacion va chico arriba y la categoria
    grande abajo. Si el nombre no empieza con 'Podría estar' (p. ej. 'Datos insuficientes'), no hay aviso."""
    pref = "Podría estar "
    if texto.startswith(pref):
        return pref.strip(), texto[len(pref):]
    return "", texto


def _pos_barra(x, fv):
    """Posicion (0 a 100) de un precio en la barra: el Fair Value queda siempre en el 50. La escala es logaritmica, asi
    la mitad y el doble del Fair Value quedan a la misma distancia del centro."""
    k = math.log(ESCALA_BARRA_VECES)
    return 50.0 + 50.0 * _clamp(math.log(x / fv) / k, -1.0, 1.0)


def _dos_lineas(texto):
    """v1.2.48: la categoria siempre en dos lineas en la computadora ("Significativamente" / "Infravalorada"), sin depender del ancho de la columna.
    En el celular las dos partes se leen seguidas, en una sola linea (ver .tv-ln1/.tv-ln2 en el CSS). Un nombre de una palabra queda en una linea."""
    partes = str(texto).split(" ", 1)
    if len(partes) < 2:
        return html.escape(texto)
    return f'<span class="tv-ln1">{html.escape(partes[0])}</span> <span class="tv-ln2">{html.escape(partes[1])}</span>'


def _texto_categoria(cat, color, con_aviso=True):
    """La categoria como texto de color y negrita, sin bloque de fondo: "Podría estar" chico arriba (si `con_aviso`) y la
    categoria abajo. El color es el de la categoria, un poco mas oscuro cuando es claro (para que se lea sobre blanco)."""
    from scoring.engine import nombre_visible
    aviso, nombre = _partes_nombre(nombre_visible(cat))
    hd = f'<span class="tv-vh">{html.escape(aviso)}</span>' if aviso and con_aviso else ""
    return f'<div class="tv-vl" style="color:{texto_categoria(color)}">{hd}<span class="tv-vn">{_dos_lineas(_mayusculas(nombre))}</span></div>'


def _celda_valoracion(row, con_categoria=True):
    cat = _txt(row.get("categoria"), "—")
    color = _txt(row.get("color_hex"), "#6e7781")
    precio, fv = _n(row.get("precio_actual")), _n(row.get("fair_value"))
    cabeza = f'<div class="tv-cat">{_texto_categoria(cat, color)}</div>' if con_categoria else ""
    if not precio or not fv or precio <= 0 or fv <= 0:
        return cabeza + f'<div class="tv-sub">Sin Fair Value · precio {_money(precio)}</div>'
    up = (fv - precio) / precio
    v = int(round(up * 100))
    up_txt = f'<span class="tv-up" title="Distancia entre el precio y el Fair Value promedio">{f"{v:+d}%" if v else "0%"}</span>'
    pp = _pos_barra(precio, fv)
    # La franja es simetrica alrededor del centro (en la escala logaritmica +15 % y -15 % no quedarian a la misma distancia)
    medio = 50.0 * math.log(1 + RANGO_FV_MARGEN) / math.log(ESCALA_BARRA_VECES)
    b0, b1 = 50.0 - medio, 50.0 + medio
    pct = int(round(RANGO_FV_MARGEN * 100))
    return (cabeza + '<div class="tv-v2">'
            + f'<div class="tv-pl" style="left:{_clamp(pp, 9, 91):.1f}%" title="Precio actual">{_money(precio)}</div>'
            + '<div class="tv-line">'
            + f'<div class="tv-band" style="left:{b0:.1f}%;width:{b1 - b0:.1f}%" title="Zona de referencia: Fair Value ±{pct}%. Es solo una guía visual."></div>'
            + '<div class="tv-fv"></div>'
            + f'<div class="tv-dot" style="left:{pp:.1f}%;background:{color}"></div></div>'
            + f'<div class="tv-fl" title="Fair Value promedio">{_money(fv)} {up_txt}</div></div>')


def celda_valoracion(row):
    """Barra de valoracion para la tabla clasica (sin el nombre de la categoria)."""
    return _celda_valoracion(row, con_categoria=False)


def var_html(v, grande=False):
    """Variacion del dia al lado del precio: '+1,2%' en verde, '-0,8%' en rojo, '0,0%' en gris. Sin dato no se muestra nada (nunca se inventa).
    Estilo en linea para que sirva igual en la tabla, la ficha y los ETFs."""
    v = _n(v)
    if v is None or v != v:
        return ""
    if abs(v) < 0.05:
        col, txt = "#64748b", "0,0%"
    else:
        col = "#0a7a3a" if v > 0 else "#c62828"
        txt = f"{v:+.1f}%".replace(".", ",")
    tam = "15px" if grande else "11.5px"
    return (f'<span class="vd" title="Variación de hoy respecto del cierre anterior" '
            f'style="color:{col};font-size:{tam};font-weight:600;margin-left:6px;white-space:nowrap">{txt}</span>')


def _celda_precio(row):
    p = _n(row.get("precio_actual"))
    if not (p and p > 0):
        return '<span class="tv2-pr">—</span>'
    return f'<span class="tv2-pr" title="Precio actual">{_money(p)}</span>{var_html(row.get("var_dia"), grande=False)}'


def _celda_fv(row):
    """Fair Value y, entre parentesis, cuanto mas (+) o menos (-) que el precio de hoy. Sin negrita y sin barra."""
    precio, fv = _n(row.get("precio_actual")), _n(row.get("fair_value"))
    if not precio or not fv or precio <= 0 or fv <= 0:
        return '<span class="tv2-fvc" title="No hubo datos para calcular un Fair Value">—</span>'
    v = int(round((fv - precio) / precio * 100))
    d = f"{v:+d}%" if v else "0%"
    return (f'<span class="tv2-fvc" title="Fair Value promedio. Entre paréntesis: cuánto más o menos que el precio de hoy">'
            f'{_money(fv)} <span>({d})</span></span>')


TEXTO_PIERDE = "No Se Puede Valorar: Pierde Dinero"      # Guille 22/12/2026: no es falta de datos


def pierde_sin_valor(row):
    """True si la empresa no tiene puntaje de valoración porque pierde dinero (marca `pierde_dinero` de data/limpieza.py)."""
    p = row.get("pierde_dinero")
    return _n(row.get("score_total")) is None and p is not None and p == p and bool(p)


def _celda_categoria(row, con_aviso=True):
    try:
        esc = int(float(row.get("escision_etapa"))) == 1
    except (TypeError, ValueError):
        esc = False
    if esc:          # v1.5.127 (Guille 19/12/2026): «Datos insuficientes por escisión reciente»
        from data.escisiones import TEXTO_TABLA
        return (f'<div class="tv-vl" style="color:{texto_categoria(_txt(row.get("color_hex"), "#6e7781"))}">'
                f'<span class="tv-vn">{_dos_lineas(_mayusculas(TEXTO_TABLA))}</span></div>')
    if pierde_sin_valor(row):
        return (f'<div class="tv-vl" style="color:{texto_categoria(_txt(row.get("color_hex"), "#6e7781"))}">'
                f'<span class="tv-vn">{_dos_lineas(TEXTO_PIERDE)}</span></div>')
    return _texto_categoria(_txt(row.get("categoria"), "—"), _txt(row.get("color_hex"), "#6e7781"), con_aviso)


def _fv_chico(row):
    """Fair Value para la tabla (v1.2.45): texto gris y chico, debajo de la categoria: "Fair Value $194 (-40%)"."""
    precio, fv = _n(row.get("precio_actual")), _n(row.get("fair_value"))
    if not precio or not fv or precio <= 0 or fv <= 0:
        return '<span class="tv2-fvs" title="No hubo datos para calcular un Fair Value">Fair Value —</span>'
    v = int(round((fv - precio) / precio * 100))
    d = f"{v:+d}%" if v else "0%"
    return (f'<span class="tv2-fvs" title="Fair Value promedio. Entre paréntesis: cuánto más o menos que el precio de hoy">'
            f'Fair Value {_money(fv)} <span>({d})</span></span>')


def _celda_valoracion_tabla(row):
    """Celda "Valoración" de la tabla (v1.2.47): solo la categoria, en letras de color y negrita. El Fair Value ya no va aca: esta en la
    pagina de la empresa o se suma a la tabla desde "Variables a ver en la tabla". El "Podría estar" chico se agrega solo si AVISO_PODRIA_EN_TABLA es True."""
    return f'<div class="tv2-vc">{_celda_categoria(row, con_aviso=bool(AVISO_PODRIA_EN_TABLA))}</div>'


def resumen_empresa_html(row):
    """Bloques de arriba de la pagina de una empresa: precio, Fair Value, valoracion, puntaje y Dividend Yield (los mismos de la tabla, un poco mas grandes)."""
    bloques = [('Precio<small>(Cotización origen)</small>', _celda_precio(row)), ("Fair Value", _celda_fv(row)), ("Valoración", _celda_categoria(row)),
               ("Puntaje", _celda_puntaje(row)), ("Dividend Yield", _celda_dy(row, grande=True))]
    return '<div class="emp-k">' + "".join(f'<div class="emp-b"><div class="emp-bt">{t}</div>{h}</div>' for t, h in bloques) + "</div>"


def barra_empresa_html(row):
    """La barra de la v1.2.34 (Fair Value al centro, franja de referencia y punto del precio) con su explicacion, para la pagina de la empresa."""
    pct = int(round(RANGO_FV_MARGEN * 100))
    return ('<div class="emp-barra"><small><b>Precio de hoy contra el Fair Value.</b> La rayita azul del centro es el Fair Value y la franja celeste una '
            f'zona de referencia de ±{pct}% (no es un intervalo de confianza). El punto es el precio: a la izquierda cotiza por debajo del Fair Value, '
            'a la derecha por encima. Es solo una guía visual.</small>' + _celda_valoracion(row, con_categoria=False) + '</div>')


def _celda_puntaje(row):
    color = _txt(row.get("color_hex"), "#6e7781")
    from scoring.engine import puntaje_entero
    num = puntaje_entero(_n(row.get("score_total")))
    u, t = _n(row.get("metricas_usadas")), _n(row.get("metricas_total"))
    met = f"{int(u)}/{int(t)} métr." if u is not None and t else "—"
    return (f'<div class="tv-score" title="Puntaje total (0 = caro, 100 = barato) y métricas usadas">'
            f'<div class="tv-num">{num}</div><div class="tv-met" style="background:#64748b">{met}</div></div>')


def celda_seguridad(row):
    """v1.5.119: Score de Seguridad del Dividendo en la tabla: la caja de la maqueta en chico (número arriba, categoría abajo, en su color).
    Sin puntaje (no paga dividendo o no se puede clasificar): un guion (Guille, 08/12/2026)."""
    from data import score_dividendo as SDV
    s = _n(row.get("seg_div"))
    cat = SDV.categoria(s) if s is not None else None
    if not cat:
        return '<div class="sdv-no">—</div>'
    nombre, _frase, color, txt, _fc = cat
    return (f'<div class="sdv-box" style="border-color:{color}"><div class="sdv-n">{s:.0f}</div>'
            f'<div class="sdv-c" style="background:{color};color:{txt}">{html.escape(nombre)}</div></div>')


def barra_52s_html(row, grande=False):
    """v1.2.52: rango de 52 semanas en una barrita gris. Arriba, el precio de hoy (sobre su marca); abajo, el minimo, el precio medio del rango
    (la raya del centro) y el maximo. `grande`: version de la pagina de la empresa (con los rotulos Minimo / Medio / Maximo). '' si no hay rango."""
    lo, hi, p = _n(row.get("precio_min_52s")), _n(row.get("precio_max_52s")), _n(row.get("precio_actual"))
    pos = _n(row.get("posicion_52s"))
    if lo is None or hi is None or hi <= lo:
        return ""
    if p and p > 0:
        pct = _clamp((p - lo) / (hi - lo) * 100)
    elif pos is not None:
        pct = _clamp(pos * 100)
    else:
        return ""
    hoy = _money(p) if p and p > 0 else ""
    arriba = f'<div class="b52-hoy" style="left:{_clamp(pct, 16, 84):.1f}%">{hoy}</div>' if hoy else ""
    rot = (lambda t: f"<small>{t}</small>") if grande else (lambda t: "")
    tip = (f"Rango de los últimos 12 meses: del precio más bajo al más alto; la raya del centro es el precio medio del rango. "
           f"El precio de hoy está al {pct:.0f}% del rango (0% = mínimo, 100% = máximo).")
    return (f'<div class="b52{" grande" if grande else ""}" title="{html.escape(tip, quote=True)}"><div class="b52-top">{arriba}</div>'
            f'<div class="b52-bar"><i class="b52-mid"></i><i class="b52-dot" style="left:{pct:.1f}%"></i></div>'
            f'<div class="b52-x"><span>{_money(lo)}{rot("Mínimo")}</span><span>{_money((lo + hi) / 2)}{rot("Medio")}</span>'
            f'<span>{_money(hi)}{rot("Máximo")}</span></div></div>')


def _celda_52s(row):
    return barra_52s_html(row) or '<div class="tv-sub">—</div>'


def _color_dy(row, ratio):
    """Color del punto del Dividend Yield segun donde esta respecto de su mediana. Usa el puntaje de esa metrica en el score
    (mismos cortes que las categorias: 70/58/42/30); si no esta, usa la relacion hoy / mediana."""
    from scoring.engine import get_categoria_label
    det = row.get("detalle")
    sc = _n(det.get("dividend_yield", {}).get("score")) if isinstance(det, dict) and isinstance(det.get("dividend_yield"), dict) else None
    if sc is None:
        # relacion hoy / mediana: mas rendimiento que lo habitual = mas barata
        sc = 85 if ratio >= 1.25 else 64 if ratio >= 1.08 else 50 if ratio >= 0.92 else 36 if ratio >= 0.75 else 15
    return get_categoria_label(sc)[1]


def _svg_dy(ratio, color, W=150, H=24):
    """Escala corta del Dividend Yield como imagen (data URI): la marca del centro es la mediana historica y el punto es hoy.
    A la derecha = rinde mas que lo habitual. El punto lleva el color segun su posicion. 150x24 (pagina de la empresa) o chica (tabla)."""
    k = H / 24.0
    x_med = W / 2
    lo, hi = 1 / 1.8, 1.8
    x = x_med + (W / 2 - 10) * math.log(_clamp(ratio, lo, hi)) / math.log(hi)
    cy = H / 2
    partes = [
        f'<line x1="6" y1="{cy:.1f}" x2="{W - 6}" y2="{cy:.1f}" stroke="#d1d5db" stroke-width="{3 * k:.1f}" stroke-linecap="round"/>',
        f'<line x1="{x_med}" y1="{cy - 8 * k:.1f}" x2="{x_med}" y2="{cy + 8 * k:.1f}" stroke="#4b5563" stroke-width="{2 * k:.1f}" stroke-linecap="round"/>',
        f'<circle cx="{x:.1f}" cy="{cy:.1f}" r="{7.5 * k:.1f}" fill="none" stroke="#9ca3af" stroke-width="1" opacity=".7"/>',
        f'<circle cx="{x:.1f}" cy="{cy:.1f}" r="{6 * k:.1f}" fill="{color}" stroke="#fff" stroke-width="{2 * k:.1f}"/>',
    ]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(partes)}</svg>'
    return f'<img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}" width="{W}" height="{H}" alt="">'


def _svg_serie(serie, actual, mediana, color, W=156, H=46):
    """Recorrido del Dividend Yield como imagen (data URI): linea gris con un puntito por año fiscal, linea horizontal en la
    mediana y, al final, un punto grande con el color segun su posicion respecto de esa mediana (hoy). Valores en %.
    156x46 (pagina de la empresa) o chico (tabla)."""
    k = H / 46.0
    r_hoy, r_aro = max(4.0, 6 * k + 0.6), max(5.2, 8 * k + 0.6)
    vals = list(serie) + [actual]
    n = len(vals)
    todos = vals + [mediana]
    lo, hi = min(todos), max(todos)
    pad = (hi - lo) * 0.14 or hi * 0.1
    lo, hi = lo - pad, hi + pad
    x0, x1 = 6.0, W - 10.0
    xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
    y = lambda v: (H - 7) - (v - lo) / (hi - lo) * (H - 14)
    linea = " ".join(f"{px:.1f},{y(v):.1f}" for px, v in zip(xs, vals))
    partes = [
        f'<line x1="2" y1="{y(mediana):.1f}" x2="{W - 2}" y2="{y(mediana):.1f}" stroke="#64748b" stroke-width="1" stroke-dasharray="4 3"/>',
        f'<polyline points="{linea}" fill="none" stroke="#94a3b8" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>',
    ]
    partes += [f'<circle cx="{px:.1f}" cy="{y(v):.1f}" r="2" fill="#94a3b8"/>' for px, v in zip(xs[:-1], vals[:-1])]
    partes += [
        f'<circle cx="{xs[-1]:.1f}" cy="{y(vals[-1]):.1f}" r="{r_aro:.1f}" fill="none" stroke="#9ca3af" stroke-width="1" opacity=".7"/>',
        f'<circle cx="{xs[-1]:.1f}" cy="{y(vals[-1]):.1f}" r="{r_hoy:.1f}" fill="{color}" stroke="#fff" stroke-width="{2 if k > .8 else 1.5}"/>',
    ]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(partes)}</svg>'
    return f'<img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}" width="{W}" height="{H}" alt="">'


def _dy_serie(row, m):
    """Serie de rendimientos de los ultimos años fiscales (en %, de la mas vieja a la mas nueva) o None si no sirve:
    hace falta tener 3 o mas años y que su mediana coincida con la mediana que uso el puntaje."""
    s = row.get("dividend_yield_serie")
    if not isinstance(s, (list, tuple)) or len(s) < 3 or not m:
        return None
    vals = [_n(v) for v in s]
    if any(v is None or v <= 0 for v in vals):
        return None
    if max(vals) < 1:                      # el cache guarda fracciones (0.0239 = 2,39 %)
        vals = [v * 100 for v in vals]
    med = statistics.median(vals)
    return vals if abs(med - m) / m < 0.03 else None


def _dy_datos(row):
    """(rendimiento de hoy en %, mediana en % o None, texto de la mediana, serie de años en % o None) o None si no paga dividendo."""
    dy, med = _n(row.get("dividend_yield_actual")), _n(row.get("dividend_yield_mediana"))
    if not dy or dy <= 0:
        return None
    pct = dy if dy > 1 else dy * 100
    m = (med if med > 1 else med * 100) if med and med > 0 else None
    serie = _dy_serie(row, m)
    etiqueta = "Mediana histórica"      # sin la cantidad de años: cada empresa tiene una historia distinta
    # Si el puntaje comparo contra la mediana de su sector (poca historia propia), el dibujito muestra esa misma mediana
    det = row.get("detalle")
    det = det.get("dividend_yield") if isinstance(det, dict) else None
    if isinstance(det, dict) and det.get("referencia") == "sector" and _n(det.get("mediana")) and _n(det.get("mediana")) > 0:
        dm = _n(det.get("mediana"))
        m = dm if dm > 1 else dm * 100
        etiqueta = "Mediana del sector"
        serie = None
    return pct, m, etiqueta, serie


def _celda_dy(row, grande=False):
    """Rendimiento por dividendo. Tabla (por defecto, desde la v1.2.46): solo el numero de hoy; el recorrido de los años fiscales contra la
    mediana pasó a la pagina de la empresa. Pagina de la empresa (`grande`): el numero grande arriba y el dibujo abajo, con la mediana.
    Sin serie de años, una escala corta."""
    if not grande:
        d = _dy_datos(row)
        if not d:
            return '<div class="tv2-dy"><div class="tv2-dyn" style="color:#9ca3af">—</div></div>'
        return f'<div class="tv2-dy" title="Rendimiento por dividendo de hoy. La comparación con su mediana histórica está en la página de la empresa."><div class="tv2-dyn">{ar(f"{d[0]:.2f}")}%</div></div>'
    datos = _dy_datos(row)
    cls = "tv2-dy" if grande else "tv2-dy tv2-dyc"
    if not datos:
        return f'<div class="{cls}"><div class="tv2-dyn" style="color:#9ca3af">—</div></div>'
    pct, m, etiqueta, serie = datos
    mtxt = ar(f"{m:.1f}%" if m and m >= 1 else (f"{m:.2f}%" if m else ""))
    ptxt = ar(f"{pct:.2f}%")
    if not m:
        return f'<div class="{cls}" title="Rendimiento por dividendo de hoy."><div class="tv2-dyn">{ptxt}</div></div>'
    ratio = pct / m
    if ratio >= 1.02:
        lectura = f"Hoy rinde más que lo habitual ({ptxt} contra una mediana de {mtxt})."
    elif ratio <= 0.98:
        lectura = f"Hoy rinde menos que lo habitual ({ptxt} contra una mediana de {mtxt})."
    else:
        lectura = f"Hoy rinde lo mismo que lo habitual (mediana de {mtxt})."
    color = _color_dy(row, ratio)
    if serie:
        tip = lectura + " Línea gris: rendimiento de cada año fiscal. Línea punteada: su mediana histórica. Punto de color: hoy."
        dibujo = _svg_serie(serie, pct, m, color) if grande else _svg_serie(serie, pct, m, color, W=112, H=30)
    else:
        tip = lectura + " La marca del centro es su mediana histórica; el punto es hoy."
        dibujo = _svg_dy(ratio, color) if grande else _svg_dy(ratio, color, W=96, H=18)
    pie = f'<div class="tv2-dym">{html.escape(etiqueta)}: <b>{mtxt}</b></div>'
    if grande:
        return f'<div class="{cls}" title="{html.escape(tip)}"><div class="tv2-dyn">{ptxt}</div>{dibujo}{pie}</div>'
    return f'<div class="{cls}" title="{html.escape(tip)}"><div class="tv2-dyr"><span class="tv2-dyn">{ptxt}</span>{dibujo}</div>{pie}</div>'


# --- celdas de la tabla de empresas (estética nueva, Guille 21/12/2026; el estilo está en ui/estilo.py) ---------------------------------------------------
_PAIS_CORTO = {"Estados Unidos": "EE. UU."}


def _es(v, dec):
    """1234.5 -> '1.234,5' (formato argentino)."""
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _t_empresa(row, estado=None):
    t = _txt(row.get("ticker"), "—")
    nombre = html.escape(_nombre_limpio(row.get("nombre"), t))
    href = html.escape(_href_empresa(t, estado), quote=True)
    ttl = f"Ver la página de {nombre}"
    pais = _txt(row.get("pais"), "")
    chico = html.escape(t) + (f" · {html.escape(_PAIS_CORTO.get(pais, pais))}" if pais else "")       # solo en el celular (ahí no hay columnas de Ticker ni de País)
    return (f'<div class="tv2-emp"><a class="tv2-lg" href="{href}" target="_self" title="{ttl}">{logo_html(t, 34)}</a><div class="tv2-ec">'
            f'<a class="tv2-l1" href="{href}" target="_self" title="{ttl}"><span class="tv2-nm">{nombre}</span></a><div class="tn-sub">{chico}</div></div></div>')


def _t_sector(row):
    sector, industria = sector_industria(row)
    if not sector:
        return "—"
    ind = f'<div class="tn-in" title="{html.escape(industria, quote=True)}">{html.escape(industria)}</div>' if industria else ""
    return f'<div><div class="tn-se">{html.escape(sector)}</div>{ind}</div>'


def _t_pais(row):
    p = _txt(row.get("pais"), "")
    return f'<span class="tn-pa">{html.escape(_PAIS_CORTO.get(p, p)) or "—"}</span>'


def _t_mcap(row):
    return t_monto(row.get("market_cap"))


def t_monto(v):
    """Sin signo y con coma: «5,0T», «913,4B», «750,2M» (la aclaración de T, B y M está en la ayuda del título). También el AUM de los ETFs."""
    v = _n(v)
    if not v or v <= 0:
        return '<span class="tn-mc">—</span>'
    for lim, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if v >= lim:
            return f'<span class="tn-mc">{_es(v / lim, 1)}{suf}</span>'
    return f'<span class="tn-mc">{_es(v, 0)}</span>'


def _t_precio(row):
    """Precio sin signo y la variación del día al lado. Sin dato de variación no se muestra nada (nunca se inventa)."""
    p = _n(row.get("precio_actual"))
    if not (p and p > 0):
        return '<div class="tn-pr"><b>—</b><span></span></div>'
    v = _n(row.get("var_dia"))
    if v is None:
        var = "<span></span>"
    elif abs(v) < 0.05:
        var = "<span>0,0%</span>"
    else:
        var = f'<span class="{"up" if v > 0 else "dn"}" title="Variación de hoy respecto del cierre anterior">{"+" if v > 0 else "-"}{_es(abs(v), 1)}%</span>'
    return f'<div class="tn-pr"><b>{_es(p, 2)}</b>{var}</div>'


def _nivel(row):
    """(1 a 5, nombre de la categoría) de la más barata a la más cara, o (None, texto) si no tiene categoría."""
    from scoring.engine import CATEGORIAS, nombre_visible
    try:
        esc = int(float(row.get("escision_etapa"))) == 1
    except (TypeError, ValueError):
        esc = False
    if esc:
        from data.escisiones import TEXTO_TABLA
        return None, _mayusculas(TEXTO_TABLA)
    if pierde_sin_valor(row):
        return None, TEXTO_PIERDE
    cat = _txt(row.get("categoria"), "—")
    nombre = _mayusculas(_partes_nombre(nombre_visible(cat))[1])
    for k, c in enumerate(CATEGORIAS, 1):
        if c[1] == cat:
            return k, nombre
    return None, nombre


def _t_valoracion(row):
    """Opción 2 de Guille (21/12/2026): línea fina gris y un puntito del color de la categoría, a la izquierda barata y a la derecha cara. Sin letras en la compu
    (el nombre se ve al pasar el mouse); en el celular va escrito, porque ahí no hay mouse."""
    k, nombre = _nivel(row)
    s = _n(row.get("score_total"))
    if k is None or s is None:
        return f'<span class="tn-sin">{html.escape(nombre)}</span>'
    n = html.escape(nombre, quote=True)
    return (f'<div class="tn-va" title="{n}"><div class="tn-ex"><span>Barata</span><span>Cara</span></div>'
            f'<div class="tn-li" role="img" aria-label="{n}"><i class="k{k}" style="left:{_clamp(100 - s, 3, 97):.1f}%"></i></div><div class="tn-no">{n}</div></div>')


def _t_puntaje(v, valoracion=False):
    """Número y barrita celeste; sin dato, un guion. `valoracion`: el puntaje de precio (puntaje_entero); si no, el de Seguridad del Dividendo, que ya es entero."""
    from scoring.engine import puntaje_entero
    v = _n(v)
    if v is None:
        return '<span class="tn-sin">—</span>'
    return f'<div class="tn-sc"><b>{puntaje_entero(v) if valoracion else f"{v:.0f}"}</b><span><i style="width:{_clamp(v):.0f}%"></i></span></div>'


def html_tabla_visual(df: pd.DataFrame, estado=None, extras=(), visibles=None) -> str:
    """HTML de las filas de `df`, en el orden recibido (los encabezados ordenables los dibuja la app). `estado` es el texto con los filtros que
    viajan en el link de cada empresa para poder volver a la tabla tal cual estaba. `extras`: criterios agregados (ui/criterios.py), una columna cada uno.
    `visibles` (v1.2.48): claves de las columnas de siempre que se ven (None = todas; Empresa se ve siempre)."""
    from ui import criterios as K
    ver = {c[0] for c in columnas_base(visibles)}
    # clave -> (clase de la celda, rótulo en el celular, función)
    piezas = {
        "nombre": ("c-emp", "", lambda r: _t_empresa(r, estado)),
        "ticker": ("tv2-c c-tk", "", lambda r: f'<span class="tn-tk">{html.escape(_txt(r.get("ticker"), "—"))}</span>'),
        "sector_txt": ("c-sec", "", _t_sector),
        "pais": ("c-pai", "", _t_pais),
        "market_cap": ("tv2-c c-cap", "Cap. Bursátil", _t_mcap),
        "precio_actual": ("tv2-c c-pre", "Precio", _t_precio),
        "fv_upside": ("tv2-c tv2-v c-val", "Valoración", _t_valoracion),
        "score_total": ("tv2-c c-pts", "Calidad", lambda r: _t_puntaje(r.get("score_total"), True)),
        "seg_div": ("tv2-c c-sdv", "Seg. Dividendo", lambda r: _t_puntaje(r.get("seg_div"))),
    }
    filas = []
    for n, (_, row) in enumerate(df.iterrows(), 1):
        r = row.to_dict()
        celdas = [f'<div class="c-nro">{n}</div>']
        for clave, _t, _w in COLUMNAS_BASE:
            if clave not in ver:
                continue
            cls, rot, fn = piezas[clave]
            celdas.append(f'<div class="{cls}">' + (f'<span class="tv2-lbl">{rot}</span>' if rot else "") + fn(r) + "</div>")
        for c in extras:
            celdas.append(f'<div class="tv2-c c-x"><span class="tv2-lbl">{html.escape(c["nombre"])}</span>{K.celda(c, r)}</div>')
        filas.append('<div class="tv2-r">' + "".join(celdas) + '</div>')
    return f'<div class="tv2 tn">{"".join(filas)}</div>'
