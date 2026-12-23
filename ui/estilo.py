"""Estética nueva de la app (Guille, 21/12/2026; maqueta «TodoCedears · Maqueta de la tabla», opción 2 de Valoración).

Todo lo aprobado está en GUIA_DE_ESTILO.md: no se cambia nada de acá sin su decisión. Este módulo es SOLO CSS y va último (pisa lo anterior):
  - franja de arriba (ui/marca.py) y barra de cotizaciones (ui/mercados.py): como la pantalla de Comenzar, en todas las páginas;
  - fila de herramientas (Empresas | ETFs, buscador, Filtro, Excel);
  - tabla de EMPRESAS (ui/tabla_visual.py: html_tabla_visual) y sus tarjetas del celular;
  - solapas con íconos de la página de cada empresa.

Modo oscuro: la pantalla de la tabla de empresas (marca .tp-emp, la pone app.py) tiene su paleta propia y ahí no se invierte nada, salvo lo que todavía no tiene diseño oscuro
propio (menú, Filtro, Noticias, Calendario, pie, avisos). En las demás páginas se invierte el «cuerpo» (ui/tema.py); la franja y las cotizaciones van siempre con su paleta."""
import re
from urllib.parse import quote

from ui.tema import _EN_TABLA, _PANELES
from ui.inicio import CELESTE_CLARA, CELESTE_OSCURA, CLARO, FRANJA, ORO_CLARA, ORO_OSCURA, OSCURO

_CLARA = {
    "bg": CLARO["bg"], "head": "#FFFFFF", "tick": "#FFFFFF", "bd": "#E5E7EB", "bd2": "#D1D5DB", "tx": "#111827", "tx2": "#6B7280", "acc": "#0F6FB8",
    "logo": CELESTE_CLARA, "glogo": "none", "oro": ORO_CLARA, "orosh": CLARO["btnsh"], "pill": "#FFFFFF", "luna": "transparent", "sol": "#F3F4F6",
    "on": "#E8F4FD", "onbd": "#A9D3F5", "ontx": "#0F6FB8", "card": "#FFFFFF", "cardbd": "#E5E7EB", "cardsh": "0 10px 30px rgba(0,0,0,.06)",
    "th": "#F8FAFC", "row": "#EEF1F5", "hov": "#F5FAFE", "track": "#E5E7EB", "barra": "linear-gradient(90deg,#4FAEF0,#2A97E6 50%,#1A86D6)", "barrash": "none",
    "up": "#1F8A63", "upbg": "#D3F1E5", "down": "#D2553D", "downbg": "#FDE4DE", "ppad": "2px 8px", "linea": "#C3CAD4",
    "bk": "#FEF3C7", "bktx": "#92400E", "f1": "#15803D", "f2": "#82B93F", "f3": "#EAB308", "f4": "#F97316", "f5": "#DC2626",      # los cinco colores de las categorías (scoring/engine.py)
}
_OSCURA = {
    "bg": OSCURO["bg"], "head": "#0B101B", "tick": "#0E1522", "bd": "rgba(255,255,255,.08)", "bd2": "rgba(255,255,255,.16)", "tx": "#F3F4F6", "tx2": "#9CA3AF",
    "acc": "#74ACDF", "logo": CELESTE_OSCURA, "glogo": OSCURO["logoglow"], "oro": ORO_OSCURA, "orosh": OSCURO["btnsh"], "pill": "#111827",
    "luna": "rgba(255,255,255,.10)", "sol": "transparent", "on": "rgba(116,172,223,.16)", "onbd": "rgba(116,172,223,.45)", "ontx": "#9CC6EC",
    "card": "linear-gradient(145deg,rgba(255,255,255,.11) 0%,rgba(255,255,255,.05) 55%,rgba(255,255,255,.07) 100%),rgba(28,40,54,.55)",
    "cardbd": "rgba(255,255,255,.15)", "cardsh": "0 20px 50px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.08)",
    "th": "rgba(255,255,255,.04)", "row": "rgba(255,255,255,.07)", "hov": "rgba(116,172,223,.07)", "track": "rgba(255,255,255,.10)",
    "barra": "linear-gradient(90deg,#5E9BD3,#74ACDF 45%,#9CC6EC)", "barrash": "0 0 8px rgba(116,172,223,.55)",
    "up": "#10B981", "upbg": "transparent", "down": "#F87171", "downbg": "transparent", "ppad": "0", "linea": "rgba(255,255,255,.28)",
    "bk": "rgba(234,179,8,.16)", "bktx": "#FACC15", "f1": "#22C55E", "f2": "#82B93F", "f3": "#EAB308", "f4": "#F97316", "f5": "#EF4444",
}


def _vars(p):
    return ";".join(f"--t-{k}:{v}" for k, v in p.items())


def _svg(d, grosor=2):
    """Dibujo para usar como máscara de CSS (toma el color del texto)."""
    s = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='#000' stroke-width='{grosor}' "
         f"stroke-linecap='round' stroke-linejoin='round'>{d}</svg>")
    return 'url("data:image/svg+xml,' + quote(s, safe="") + '")'


def _mascara(u, ancho, alto):
    return (f"width:{ancho}px;height:{alto}px;background:currentColor;-webkit-mask:{u} center/contain no-repeat;mask:{u} center/contain no-repeat")


# íconos de las solapas de la empresa, en el orden de app.py (render_pagina_empresa)
ICONOS_SOLAPAS = (
    "<rect x='3' y='4' width='18' height='16' rx='2.5'/><path d='M3 9.5h18M9 9.5V20'/>",                                              # Resumen
    "<circle cx='10.5' cy='10.5' r='7.5'/><path d='M21.5 21.5l-5.6-5.6M7.5 13v-2M10.5 13V7.5M13.5 13v-3.5'/>",                       # Nuestro Análisis
    "<path d='M7 3v4M7 15v5M17 4v5M17 17v4'/><rect x='4.5' y='7' width='5' height='8' rx='1'/><rect x='14.5' y='9' width='5' height='8' rx='1'/>",   # Técnico
    "<path d='M12 4v16M8 20h8M5 7h14M5 7l-2.5 6a2.8 2.8 0 0 0 5 0zM19 7l-2.5 6a2.8 2.8 0 0 0 5 0z'/>",                              # Valuación
    "<path d='M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z'/><path d='M14 3v5h5M9 13h6M9 17h6'/>",                     # Estados Financieros
    "<circle cx='12' cy='12' r='9'/><path d='M15.5 8.5l-7 7'/><circle cx='9' cy='9' r='.8'/><circle cx='15' cy='15' r='.8'/>",        # Dividendos
    "<path d='M3 7h4c5 0 5 10 10 10h4M3 17h4c1.7 0 2.8-1.1 3.7-2.6M13.3 9.6C14.2 8.1 15.3 7 17 7h4M18.5 4.5L21 7l-2.5 2.5M18.5 14.5L21 17l-2.5 2.5'/>",   # Competidores
    "<circle cx='12' cy='8' r='4'/><path d='M4.5 20.5c.8-4 3.8-6 7.5-6s6.7 2 7.5 6'/>",                                              # Directivos
    "<path d='M20.5 15.5A9 9 0 1 1 8.5 3.7'/><path d='M12.5 3a8.5 8.5 0 0 1 8.5 8.5h-8.5z'/>",                                     # Accionariado
    "<path d='M4 5h13v13a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2zM17 9h3.5v9a2 2 0 0 1-2 2M7.5 9h6M7.5 12.5h6M7.5 16h4'/>",                  # Noticias
)

_FLECHAS = _svg("<path d='M7 9l5-5 5 5M7 15l5 5 5-5'/>", 2.6)
_ABAJO = _svg("<path d='M12 4v16M6 14l6 6 6-6'/>", 3.2)
_ARRIBA = _svg("<path d='M12 20V4M6 10l6-6 6 6'/>", 3.2)

_TEMA = (
    ":root{" + _vars(_CLARA) + "}"
    "html.mc-oscuro :is(.mc-band,.mk-bar),html.mc-oscuro:has(.tp-emp) .stApp{" + _vars(_OSCURA) + "}"
    # en las piezas que todavía se invierten (ui/tema.py) van los colores claros: al invertirse quedan oscuros
    f"html.mc-oscuro :is({_PANELES}),html.mc-oscuro:has(.tp-emp) :is({_EN_TABLA}){{{_vars(_CLARA)}}}"
    "html.mc-oscuro:has(.tp-emp) :is([class*='st-key-fly_'],.fly,.st-key-menu_lateral){box-shadow:none!important}"
)

_FRANJA = """
.stApp .mc-band{background:var(--t-head);box-shadow:none;border-bottom:1px solid var(--t-bd)}
.stApp .mc-band::before{content:"";display:block;height:4px;background:__FRANJA__}
.stApp [data-testid="stMarkdownContainer"]:has(>.mc-band){margin-bottom:-16px}
.stApp .mc-in{height:66px;gap:18px;padding:0 28px}
.stApp.stApp .mc-band .mc-t,.stApp.stApp .mc-band .mc-t span{font-family:'Source Sans',sans-serif!important}
.stApp .mc-in .mc-t{font-size:40px!important;font-weight:800!important;letter-spacing:-1px!important;line-height:1;color:var(--t-tx)}
.stApp .mc-in .mc-t span{background:var(--t-logo);-webkit-background-clip:text;background-clip:text;color:transparent;filter:var(--t-glogo)}
.stApp .mc-links{gap:26px}
.stApp .mc-links .mc-lk{color:var(--t-tx)!important;font-size:14px;font-weight:500;border-radius:8px}
.stApp .mc-links .mc-lk:hover{color:var(--t-acc)!important}
.stApp .mc-links .mc-lk.mc-eval,.stApp .mc-links .mc-lk.mc-eval:hover{background:var(--t-oro);color:#1A1206!important;font-weight:600;font-size:14px;line-height:1.25;border-radius:9px;padding:7px 12px;box-shadow:var(--t-orosh)}
.stApp .mc-links .mc-lk.mc-eval:hover{filter:brightness(1.06)}
.stApp .mc-links .mc-lk.mc-eval.mc-on{box-shadow:var(--t-orosh)}
.stApp .mc-band .mc-tema{gap:2px;padding:3px;border-radius:999px;border:1px solid var(--t-bd);background:var(--t-pill);color:var(--t-tx2)}
.stApp .mc-band .mc-tema svg{display:block!important;width:30px;height:30px;padding:7.5px;box-sizing:border-box;border-radius:50%}
.stApp .mc-band .mc-tema .luna{background:var(--t-luna)}.stApp .mc-band .mc-tema .sol{background:var(--t-sol)}
.stApp .mc-toro{width:36px;height:36px;border:1px solid var(--t-bd);box-sizing:border-box}.stApp .mc-toro img{width:28px}
.stApp .mc-hb{width:24px}.stApp .mc-hb i{height:2px;background:var(--t-tx)}
.stApp .mc-hl{color:var(--t-acc)}.stApp .mc-ham:hover .mc-hb i,body:has(#mc-menu:checked) .stApp .mc-hb i{background:var(--t-acc)}
@media (max-width:1250px){.stApp .mc-links{gap:14px}.stApp .mc-links .mc-lk{font-size:13px}.stApp .mc-links .mc-lk.mc-eval,.stApp .mc-links .mc-lk.mc-eval:hover{font-size:13px;padding:7px 11px}.stApp .mc-in .mc-t{font-size:32px!important}}
@media (min-width:901px) and (max-width:1050px){.stApp .mc-in{gap:9px!important;padding:0 16px}.stApp .mc-links{gap:9px!important}.stApp .mc-links .mc-lk{font-size:11.5px}.stApp .mc-links .mc-lk.mc-eval,.stApp .mc-links .mc-lk.mc-eval:hover{font-size:11.5px;padding:6px 9px}.stApp .mc-in .mc-t{font-size:27px!important}}
@media (max-width:900px){
.stApp .mc-in{height:auto;flex-wrap:wrap;gap:4px 8px;padding:9px 14px 4px}
.stApp .mc-links .mc-lk{border:1px solid var(--t-bd2);padding:8px 12px;font-size:13px;border-radius:10px}
.stApp .mc-links .mc-lk.mc-eval,.stApp .mc-links .mc-lk.mc-eval:hover{border-color:transparent;padding:8px 13px;box-shadow:none}
.stApp .mc-links{gap:8px;padding:4px 0 8px}
}
""".replace("__FRANJA__", FRANJA)

_COTIZACIONES = """
.stApp .mk-bar{background:var(--t-tick);border-bottom:1px solid var(--t-bd);position:relative}
/* se difumina antes de cada flecha, solo del lado en que hay más cotizaciones (Guille 22/12/2026; clases mk-izq / mk-der / mk-todo de mercados.SCRIPT_FLECHA) */
.stApp .mk-bar::after,.stApp .mk-bar.mk-izq::before{content:"";position:absolute;z-index:1;top:0;bottom:0;right:40px;width:70px;pointer-events:none;background:linear-gradient(90deg,transparent,var(--t-tick))}
.stApp .mk-bar.mk-izq::before{right:auto;left:40px;transform:scaleX(-1)}.stApp .mk-bar.mk-js:not(.mk-der)::after{display:none}
.stApp .mk-in{padding:0 40px 0 10px;scrollbar-width:none}.stApp .mk-in::-webkit-scrollbar{height:0}
.stApp .mk-it{align-items:flex-start;text-align:left;gap:4px;padding:10px var(--mk-p,18px);border-right:1px solid var(--t-bd)}
.stApp .mk-it:nth-last-child(2){border-right:0}
.stApp .mk-n{font-size:12px;font-weight:400;color:var(--t-tx2)}
.stApp .mk-l{display:flex;align-items:center;gap:8px}
.stApp .mk-v{font-size:14.5px;font-weight:700;color:var(--t-tx)}
.stApp .mk-c{font-size:12px;font-weight:600;min-height:0;padding:var(--t-ppad);border-radius:999px}
.stApp .mk-c.mk-sube{color:var(--t-up);background:var(--t-upbg)}.stApp .mk-c.mk-baja{color:var(--t-down);background:var(--t-downbg)}.stApp .mk-c.mk-igual{color:var(--t-tx2)}
.stApp .mk-fl{position:absolute;top:0;bottom:0;right:0;margin:0;width:40px;justify-content:center;padding:0;background:var(--t-tick);border:0;border-left:1px solid var(--t-bd);color:var(--t-acc);font-size:0;pointer-events:auto;cursor:pointer;animation:none}
.stApp .mk-fl:hover{color:var(--t-tx)}
/* compacto en la compu, opción C (Guille 22/12/2026): más empresas a la vista; el celular no cambia */
@media (min-width:901px){.stApp .mk-it{gap:1px;padding-top:5px;padding-bottom:5px}.stApp .mk-n{font-size:11px;line-height:1.2}.stApp .mk-v{font-size:13px;line-height:1.2}.stApp .mk-c{font-size:11px;line-height:1.2}}
.stApp .mk-fl.mk-fi{display:none;right:auto;left:0;border-left:0;border-right:1px solid var(--t-bd)}.stApp .mk-izq .mk-fl.mk-fi{display:flex}.stApp .mk-fl.mk-fi::before{transform:scaleX(-1)}
.stApp .mk-todo .mk-in{padding-right:10px}.stApp .mk-todo .mk-fl{display:none}
.stApp .mk-fl::before{content:"";__MAS__}
""".replace("__MAS__", _mascara(_svg("<path d='M9 6l6 6-6 6'/>", 2.6), 17, 17))

_HERRAMIENTAS = """
@media (min-width:901px){
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-fila_excel){margin-bottom:0!important}
.stApp .st-key-fila_excel{height:auto!important;display:flex!important;flex-direction:row!important;flex-wrap:nowrap;align-items:center!important;gap:10px!important;margin:-27px 0 -8px!important}
.stApp .st-key-fila_excel>*{width:auto!important;flex:0 0 auto!important;margin:0!important}
.stApp .st-key-fila_excel>[data-testid="stLayoutWrapper"]:has(.st-key-buscador){flex:0 0 270px!important;width:270px!important}
.stApp .st-key-fila_excel :is(.st-key-sw_tablas,.st-key-buscador,.st-key-btn_filtro,.st-key-descarga_excel){position:static!important}
.stApp .st-key-fila_excel .st-key-buscador{width:100%!important}
.stApp .st-key-fila_excel>[data-testid="stElementContainer"]:has(.st-key-descarga_excel),.stApp .st-key-fila_excel>.st-key-descarga_excel{margin-left:auto!important}
.stApp .st-key-fila_excel .st-key-buscador input{height:32px;min-height:32px;font-size:13px}
.stApp .st-key-fila_excel .st-key-buscador :has(input){height:32px;min-height:32px}
.stApp .fl-btn{height:32px;font-size:13px;padding:0 11px}
.stApp .st-key-fila_excel .st-key-descarga_excel button{width:48px;min-height:32px;height:32px;background-size:30px auto}
.stApp.stApp .st-key-sw_tablas{height:32px;padding:2px}.stApp .st-key-sw_tablas button{min-height:26px;height:26px;padding:0 12px}.stApp.stApp .st-key-sw_tablas button p{font-size:13px}
}
@media (max-width:900px){
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-fila_excel){margin-top:-18px}
.stApp .st-key-fila_excel{gap:10px!important}
.stApp .st-key-buscador :has(input),.stApp .st-key-buscador input{height:44px;min-height:44px}
.stApp .fl-btn{font-size:14px;padding:0 12px;gap:7px}
.stApp .st-key-fila_excel .st-key-buscador input::placeholder{font-size:14px}
}
.stApp .st-key-sw_tablas{height:42px;padding:3px;gap:2px!important;border:1px solid var(--t-bd2);border-radius:11px;background:var(--t-pill);overflow:visible}
.stApp .st-key-sw_tablas button,.stApp .st-key-sw_tablas button:hover{background:transparent!important;color:var(--t-tx2)!important;border:1px solid transparent!important;border-radius:8px!important}
.stApp .st-key-sw_tablas button p{font-size:14px;font-weight:600}
.stApp .st-key-sw_tablas :is(button[kind="primary"],[data-testid="stBaseButton-primary"]),.stApp .st-key-sw_tablas :is(button[kind="primary"],[data-testid="stBaseButton-primary"]):hover{background:var(--t-on)!important;color:var(--t-ontx)!important;border-color:var(--t-onbd)!important}
.stApp .st-key-fila_excel .st-key-buscador input{background-color:var(--t-pill)!important;color:var(--t-tx)!important;border:1px solid var(--t-bd2)!important;border-radius:11px}
.stApp .st-key-fila_excel .st-key-buscador input::placeholder{color:var(--t-tx2)}
.stApp .fl-btn{border:1px solid var(--t-bd2);border-radius:11px;background:var(--t-pill);color:var(--t-tx);font-weight:600}
.stApp .fl-btn svg{stroke:currentColor}
.stApp .fl-btn:hover,body:has(#bn-filtro:checked) .stApp .fl-btn{background:var(--t-pill);border-color:var(--t-onbd);color:var(--t-acc)}
.stApp .st-key-fila_excel .st-key-descarga_excel button,.stApp .st-key-fila_excel .st-key-descarga_excel button:hover{background-color:var(--t-pill);border:1px solid var(--t-bd2);border-radius:11px;box-shadow:none}
html.mc-oscuro:has(.tp-emp) .st-key-fila_excel .st-key-descarga_excel button{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 46 32'%3E%3Cpath d='M11 6v14M5.5 14.5 11 20l5.5-5.5' fill='none' stroke='%23F3F4F6' stroke-width='2.8' stroke-linecap='round' stroke-linejoin='round'/%3E%3Crect x='22' y='3' width='21' height='26' rx='3' fill='%231D6F42'/%3E%3Cpath d='M28 10.5l9 11M37 10.5l-9 11' stroke='%23fff' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E")}
"""

_H = '.st-key-tabla_emp div[data-testid="stHorizontalBlock"]:has(:is(.st-key-tvh_nombre,.st-key-tvh_e_nombre))'
_MD = '.st-key-tabla_emp [class*="st-key-tvh_"] button [data-testid="stMarkdownContainer"]'
_TABLA = f"""
.stApp .st-key-tabla_emp{{gap:0!important;border-radius:16px;background:var(--t-card);border:1px solid var(--t-cardbd);box-shadow:var(--t-cardsh)}}
.stApp {_H}{{background:var(--t-th);border:0;border-bottom:1px solid var(--t-bd2);border-radius:16px 16px 0 0;align-items:stretch!important}}
.stApp .st-key-tabla_emp [class*="st-key-tvh_"] button,.stApp .st-key-tabla_emp [class*="st-key-tvh_"] button:is(:hover,:focus,:active){{position:relative;min-height:54px;color:var(--t-tx2);background:transparent}}
.stApp .st-key-tabla_emp [class*="st-key-tvh_"] button:hover{{color:var(--t-tx)}}
.stApp .st-key-tabla_emp [class*="st-key-tvh_"] button p{{font-size:12.5px;font-weight:600;line-height:1.3;color:inherit}}
.stApp {_MD}::after{{content:"";flex:none;opacity:.6;{_mascara(_FLECHAS, 11, 13)}}}
/* títulos centrados en su columna (Guille 21/12/2026): la flechita va por fuera del texto para que no lo corra */
.stApp {_MD}{{position:relative;display:inline-flex;gap:0}}
.stApp .st-key-tabla_emp :is(.st-key-tvh_score_total,.st-key-tvh_seg_div) button [data-testid="stMarkdownContainer"]{{max-width:90px}}
@media (max-width:1400px){{.stApp .st-key-tabla_emp :is(.st-key-tvh_score_total,.st-key-tvh_seg_div) button [data-testid="stMarkdownContainer"]{{max-width:80px}}.stApp .st-key-tabla_emp :is(.st-key-tvh_score_total,.st-key-tvh_seg_div) button p{{font-size:11.5px}}}}
.stApp {_MD}::after{{position:absolute;left:calc(100% + 3px);top:50%;margin-top:-6px}}
.stApp .tn .c-pai{{align-items:center;text-align:center}}
.stApp .st-key-tabla_emp :is(.st-key-tvh_nombre,.st-key-tvh_e_nombre) button p::after{{display:none}}
.stApp .tvh-nro{{display:flex;align-items:center;justify-content:center;min-height:54px;font-size:12.5px;font-weight:600;color:var(--t-tx2)}}
.stApp .st-key-tvh_fv_upside button [data-testid="stMarkdownContainer"]{{transform:translateY(-8px)}}
.stApp .st-key-tvh_fv_upside button::before,.stApp .st-key-tvh_fv_upside button::after{{position:absolute;bottom:7px;font-size:11px;font-weight:500;line-height:1.2;color:var(--t-tx2);opacity:1}}
.stApp .st-key-tvh_fv_upside button::before{{content:"Barata";left:calc(50% - 85px)}}
.stApp .st-key-tvh_fv_upside button::after{{content:"Cara";right:calc(50% - 85px)}}
.stApp .st-key-tabla_emp div[data-testid="stElementContainer"]:has(.tv2){{margin-top:0}}
/* Streamlit le resta 16 px abajo a cada bloque de texto: la tarjeta terminaba antes que el último renglón (Guille 22/12/2026, Bioceres cortada) */
.stApp .st-key-tabla_emp [data-testid="stMarkdownContainer"]:has(>.tn){{margin-bottom:0!important}}
.stApp .tn{{background:transparent;box-shadow:none;border-radius:0 0 16px 16px;color:var(--t-tx)}}
.stApp .tn .tv2-r{{border-top:0;border-bottom:1px solid var(--t-row);min-height:48px}}
.stApp .tn .tv2-r:last-child{{border-bottom:0}}
.stApp .tn .tv2-r:nth-child(even){{background:transparent}}
.stApp .tn .tv2-r>div{{padding:2px 8px}}
.stApp .tn .tv2-r:hover>div,.stApp .tn .tv2-r:hover>.tv2-v{{background:var(--t-hov)}}
.stApp .tn .tv2-r>.c-pai{{padding-right:0}}
.tn .c-nro{{align-items:center;font-size:14px;color:var(--t-tx2)}}
.tn .tv2-emp{{gap:11px}}
.tn .tv2-lg>*{{border-radius:9px!important;box-shadow:0 0 0 1px var(--t-bd2)}}
.stApp .tn .tv2-nm{{font-size:13.5px;font-weight:600;line-height:1.8;color:var(--t-tx);text-decoration-color:var(--t-bd2);text-underline-offset:4px}}
.stApp .tn a.tv2-l1:hover .tv2-nm{{color:var(--t-acc);text-decoration-color:var(--t-acc)}}
.tn .tn-sub{{display:none}}
.tn .tn-tk{{font-size:13.5px;font-weight:600}}
.tn .tn-se{{font-size:13.5px;font-weight:500;line-height:1.35}}
.tn .tn-in{{font-size:12px;line-height:1.35;color:var(--t-tx2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tn .tn-pa{{font-size:13.5px;line-height:1.3}}
.tn .tn-mc{{font-size:14px;font-weight:500;white-space:nowrap}}
.tn .tn-pr{{display:grid;grid-template-columns:66px 46px;gap:8px;align-items:center;white-space:nowrap}}
.tn .tn-pr b{{text-align:right;font-size:14px;font-weight:700}}
.tn .tn-pr span{{text-align:left;font-size:12.5px;font-weight:600;color:var(--t-tx2)}}
.tn .tn-pr .up{{color:var(--t-up)}}.tn .tn-pr .dn{{color:var(--t-down)}}
.tn .tn-va{{width:170px;max-width:100%}}
.tn .tn-li{{position:relative;height:2px;border-radius:1px;background:var(--t-linea)}}
.tn .tn-li i{{position:absolute;top:-6px;width:14px;height:14px;margin-left:-7px;border-radius:50%}}
.tn .k1{{background:var(--t-f1)}}.tn .k2{{background:var(--t-f2)}}.tn .k3{{background:var(--t-f3)}}.tn .k4{{background:var(--t-f4)}}.tn .k5{{background:var(--t-f5)}}
.tn .tn-ex,.tn .tn-no{{display:none}}
.tn .tn-sin{{font-size:12px;line-height:1.3;color:var(--t-tx2);text-align:center}}
.tn .tn-sc{{display:flex;flex-direction:column;align-items:center;gap:5px}}
.tn .tn-sc b{{font-size:16px;font-weight:700;line-height:1}}
.tn .tn-sc span{{display:block;width:46px;height:6px;border-radius:3px;background:var(--t-track)}}
.tn .tn-sc i{{display:block;height:6px;border-radius:3px;background:var(--t-barra);box-shadow:var(--t-barrash)}}
.stApp .tn .c-x :is(.tv2-pr,.tv2-dyn,.tv2-fvc,.b52-hoy){{color:var(--t-tx)}}
.stApp .tn .c-x :is(.tv2-fvs,.b52-x){{color:var(--t-tx2)}}
/* tabla de ETFs (.te): mismas piezas, con sus columnas (Guille 22/12/2026) */
.te .etf-lg{{border:0}}
.te .te-tg{{display:flex;flex-wrap:wrap;gap:4px;margin-top:3px}}.te .etf-tg{{margin:0;font-size:11px;border-radius:7px}}
.te .etf-et{{background:var(--t-on);color:var(--t-ontx)}}.te .etf-bk{{background:var(--t-bk);color:var(--t-bktx)}}
.te .c-des{{font-size:13px;line-height:1.35}}
.te .c-cat,.te .c-ges{{font-size:13px;line-height:1.3}}
.te .etf-nd,.te .etf-vacio{{color:var(--t-tx2)}}
.stApp .te .tv2-r>div{{padding-top:5px;padding-bottom:5px}}
@media (min-width:901px){{.stApp:has(.te) .st-key-fila_excel{{margin:-30px 0 2px!important}}}}
@media (min-width:901px) and (max-width:1279px){{
.stApp .st-key-tabla_emp{{overflow-x:auto}}
.stApp {_H},.stApp .st-key-tabla_emp [data-testid="stElementContainer"]:has(>[data-testid="stMarkdown"] .tn){{min-width:1220px;flex:none}}
}}
@media (max-width:900px){{
.stApp .st-key-tabla_emp{{background:transparent;border:0;box-shadow:none}}
.stApp .tn .tv2-r,.stApp .tn .tv2-r:first-child,.stApp .tn .tv2-r:nth-child(even){{grid-template-columns:repeat(3,minmax(0,1fr))!important;grid-template-areas:"emp emp pre" "sec sec sec" "val val val" "cap pts sdv"!important;
 background:var(--t-card);border:1px solid var(--t-cardbd)!important;border-radius:16px;box-shadow:var(--t-cardsh);padding:10px 6px;margin:0 0 12px}}
.stApp .tn .tv2-r>div{{border-top:0;padding:5px 8px}}
.stApp .tn .tv2-r:hover>div,.stApp .tn .tv2-r:hover>.tv2-v{{background:transparent}}
.tn .c-nro,.tn .c-tk,.tn .c-pai{{display:none!important}}
.stApp .tn .tn-sub{{display:block;font-size:12.5px;font-weight:400;line-height:1.3;color:var(--t-tx2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.stApp .tn .tv2-nm{{display:block;font-size:15px;line-height:1.35;text-decoration:none}}
.stApp .tn a.tv2-l1{{display:block;overflow:hidden;text-overflow:ellipsis}}
.stApp .tn .c-pre{{align-items:flex-end!important;justify-content:center!important;padding-left:0}}
.tn .c-pre .tv2-lbl,.tn .c-val .tv2-lbl{{display:none!important}}
.tn .tn-pr{{display:block;text-align:right}}.tn .tn-pr b{{display:block;font-size:16px}}.tn .tn-pr span{{display:block;text-align:right;margin-top:2px}}
.stApp .tn .c-sec{{align-items:flex-start}}
.tn .tn-se,.tn .tn-in{{display:inline;font-size:12.5px;white-space:normal}}.tn .tn-in::before{{content:" · "}}
.stApp .tn .c-sec>div{{display:block}}
.stApp .tn .c-val{{align-items:stretch!important}}
.tn .tn-va{{width:100%}}
.tn .tn-li{{margin:9px 7px}}
.tn .tn-ex{{display:flex;justify-content:space-between;font-size:11px;font-weight:500;color:var(--t-tx2)}}
.tn .tn-no{{display:block;margin-top:10px;text-align:center;font-size:14px;font-weight:600}}
.stApp .tn :is(.c-cap,.c-pts,.c-sdv,.c-x){{align-items:center!important;justify-content:flex-start!important;text-align:center!important;border-top:1px solid var(--t-row)!important;margin-top:7px;padding-top:11px!important}}
.stApp .tn .c-pts{{grid-area:pts}}
.stApp .tn .tv2-lbl{{font-size:11.5px!important;color:var(--t-tx2)!important;margin-bottom:6px;text-align:center!important}}
.tn .tn-mc{{font-size:16px;font-weight:700;line-height:1}}
.stApp .tn.te .tv2-r,.stApp .tn.te .tv2-r:first-child,.stApp .tn.te .tv2-r:nth-child(even){{grid-template-areas:"emp emp pre" "des des des" "cat cat cat" "ges ges ges" "aum com dy"!important}}
.stApp .te .tv2-r>div{{padding:5px 8px}}
.te .c-des{{grid-area:des}}.te .c-cat{{grid-area:cat}}.te .c-ges{{grid-area:ges}}.te .c-aum{{grid-area:aum}}.te .c-com{{grid-area:com}}.te .c-dy{{grid-area:dy}}
.stApp .te :is(.c-cat,.c-ges){{align-items:flex-start;text-align:left;font-size:12.5px;color:var(--t-tx2);padding-top:1px;padding-bottom:1px}}
.stApp .te :is(.c-aum,.c-com,.c-dy){{border-top:1px solid var(--t-row)!important;margin-top:7px;padding-top:11px!important}}
}}
"""

_SOL = ':is(.st-key-sol_emp,.st-key-sol_etf)'
_T1 = _SOL + ' [role="tablist"]:not([role="tabpanel"] [role="tablist"])'


def _iconos(key, dibujos):
    t = f'.st-key-{key} [role="tablist"]:not([role="tabpanel"] [role="tablist"])'
    return "".join(f'{t}>[role="tab"]:nth-child({i}) p::before{{-webkit-mask:{_svg(d, 1.9)} center/contain no-repeat;mask:{_svg(d, 1.9)} center/contain no-repeat}}'
                   for i, d in enumerate(dibujos, 1))


def css_iconos_etf(claves):
    """Íconos de las solapas del ETF (los mismos dibujos que en las empresas); «Nuestro Análisis» está solo en los ETFs con informe, por eso va según las claves."""
    d = dict(zip(("resumen", "analisis", "grafico", "", "", "", "", "", "composicion", "noticias"), ICONOS_SOLAPAS))
    return _iconos("sol_etf", [d[c] for c in claves])


# Solapa elegida en el mismo celeste que el título de la columna elegida de la tabla (Guille 22/12/2026): letra, ícono y subrayado. En el oscuro el «cuerpo» se invierte
# (ui/tema.py): #2B6396 invertido da el #74ACDF de la tabla. Vale también para las solapas de adentro (las de Estados Financieros).
_SOLAPAS = (
    ":root{--sol:#0F6FB8}html.mc-oscuro{--sol:#2B6396}"
    f'{_T1}{{border-bottom:1px solid #D1D5DB}}'
    f'{_T1} [role="tab"] p{{display:inline-flex;align-items:center;gap:7px;font-size:14px!important;font-weight:500!important;color:#6B7280!important}}'
    f'{_SOL} [role="tablist"] [role="tab"][aria-selected="true"] p,{_T1} [role="tab"][aria-selected="true"] p{{font-weight:600!important;color:var(--sol)!important}}'
    f'{_T1} [role="tab"] p::before{{content:"";flex:none;width:16px;height:16px;background:currentColor}}'
    + _iconos("sol_emp", ICONOS_SOLAPAS)
    + f'{_SOL} [role="tab"] .react-aria-SelectionIndicator,{_SOL} [data-testid="stTabsHighlight"],{_SOL} [data-baseweb="tab-highlight"]{{background:var(--sol)!important}}'
    + f'{_T1}>[role="tab"] .react-aria-SelectionIndicator{{height:3px!important;border-radius:3px}}'
    + '@media (min-width:1200px){' + _T1.replace(_SOL, ".st-key-sol_emp") + '{justify-content:space-between}}'
    + f'@media (min-width:901px) and (max-width:1199px){{{_T1} [role="tab"] p{{font-size:12px!important;gap:5px}}{_T1} [role="tab"] p::before{{width:14px;height:14px}}}}'
)


def css_orden(col, asc):
    """La columna por la que está ordenada la tabla: título en celeste y una sola flecha (abajo = de mayor a menor)."""
    if not re.fullmatch(r"[A-Za-z0-9_]+", str(col or "")):
        return ""
    b = f".stApp .st-key-tabla_emp .st-key-tvh_{col} button"
    return f'{b},{b}:is(:hover,:focus,:active){{color:var(--t-acc)}}{b} [data-testid="stMarkdownContainer"]::after{{content:"";opacity:1;{_mascara(_ARRIBA if asc else _ABAJO, 11, 12)}}}'


# Inter es más ancha que la letra condensada de antes: las listas de Ideas de Inversión se ajustan para que entren todas las columnas
_LISTAS = (".stApp .id-tab td{font-size:13.5px;padding:9px 8px}.stApp .id-tab thead th a{font-size:13px;padding:4px 6px}"
           ".stApp .id-tab .tv2-vc *{white-space:normal}.stApp .id-tab .id-c-nombre .tv2-l1{max-width:290px}.stApp .id-tab .tv2-vc .tv-vn{font-size:13.5px}")


def css():
    """El CSS completo, para ir DESPUÉS de todo lo demás."""
    return _TEMA + _FRANJA + _COTIZACIONES + _HERRAMIENTAS + _TABLA + _SOLAPAS + _LISTAS


MARCA_TABLA = '<span class="tp-emp" style="display:none"></span>'      # la pone app.py en la pantalla de la tabla de empresas: enciende la paleta oscura propia
