"""Pantalla de inicio.

v1.5.7: una frase fuerte, un solo botón («Comenzar») y una vista previa de la app. «Comenzar» lleva a la tabla de empresas (?inicio=0).
v1.5.121 (Guille, 12/12/2026, «foto B»): la vista previa es una FOTO FIJA (FOTO, abajo): datos del caché del 09/11/2026 y Score de Seguridad del
Dividendo del 08/12/2026. No lee el caché al entrar; se cambia a mano.

Estética nueva (Guille, 20/12/2026, maqueta aprobada «TodoCedears · Maqueta pantalla de inicio»):
- Versión clara y versión oscura (desde el 21/12/2026 arranca según el dispositivo; ver abajo), con el botón luna / sol (el mismo interruptor de la app: html.mc-oscuro). En esta pantalla el modo
  oscuro NO invierte colores: tiene su propia paleta (se anula el filtro de ui/tema.py mientras se ve el inicio).
- Franja de arriba propia: logo (Source Sans 800, como el de la app; «Cedears» con el verde iluminado del botón; sin brillo en la clara),
  interruptor de tema y el toro (Quiénes somos). Sin links, sin buscador, sin menú y sin «Comenzar» arriba.
- Barra de mercados con los datos de siempre (ui/mercados.py); en la oscura con minigráficos del último mes, en la clara con la variación en pastilla.
- Texto con el título cortado en 4 renglones, párrafo justificado y un solo botón. Sin línea de datos debajo y sin pie (aviso legal) en esta pantalla.
- Vista previa nítida (sin desenfocar): «Evaluá tu Portfolio» atrás, la tabla en el medio y el celular adelante; «Powered by Claude AI» arriba a la derecha.
- El gráfico del celular es parte de la foto fija: precio semanal de Microsoft del 15/12/2025 al 14/12/2026 (Yahoo Finance), tomado el 20/12/2026.

Colores de Argentina (Guille, 21/12/2026, maquetas «Argentina · oscura · «Todo» blanco, «Cedears» celeste» y «Argentina · clara · con más vida»):
- «Todo» en el color del texto (blanco en la oscura); «Cedears» celeste (oscura #74ACDF con brillo; clara celeste vivo, sin brillo).
- «Comenzar» dorado (sol de mayo) con letra oscura; el renglón «Conocelos antes de invertir.» en celeste (en la clara, con degradé suave).
- Fondo con resplandor celeste arriba a la derecha y dorado abajo a la izquierda; franja finita celeste-blanca-celeste arriba de todo.
- El tema arranca según el celular o la compu (oscuro si el dispositivo está en oscuro; si no, claro) y la persona lo cambia con luna / sol (ui/tema.py).
"""
from data import score_dividendo as _SDV
import html

TITULO_1 = "No compres CEDEARs a ciegas."
TITULO_2 = "Conocelos antes de invertir."
TEXTO = "Todos los CEDEARs de Acciones y ETFs en un solo lugar. Análisis de empresas y filtros para estimar cuáles podrían estar baratas."
TEXTO_NEGRITA = "Todo Gratuito!"
BOTON = "Comenzar"
ETIQUETA = "Analizá, filtrá e invertí mejor"

# Foto fija (v1.5.121): valoración, score y dividendo del caché del 09/11/2026; «sd» = Score de Seguridad del Dividendo del 08/12/2026.
# «est»: color de estado de la maqueta (pos verde, neu ámbar, neg rojo). «col» queda por compatibilidad (color de la tabla de la app sobre blanco).
FOTO = [
    {"nombre": "Microsoft Corporation", "sub": "MSFT · Software y nube", "tk": "MSFT", "pos": 32.3, "col": "#4d7a12",
     "txt": "Podría estar moderadamente infravalorada", "est": "pos", "sc": 68, "dy": "0,7%", "sd": 99},
    {"nombre": "Alphabet Inc.", "sub": "GOOGL · Comunicación", "tk": "GOOGL", "pos": 44.9, "col": "#a16207",
     "txt": "Podría estar razonablemente valuada", "est": "neu", "sc": 53, "dy": "0,3%", "sd": 90},
    {"nombre": "The Coca-Cola Company", "sub": "KO · Consumo Básico", "tk": "KO", "pos": 64.5, "col": "#c2410c",
     "txt": "Podría estar moderadamente sobrevalorada", "est": "neg", "sc": 36, "dy": "2,2%", "sd": 79},
]

# Precio semanal de MSFT del último año (foto fija), ya llevado a un recuadro de 150 x 54.
MSFT_PUNTOS = ("0.0,16.7 2.9,16.2 5.8,20.0 8.7,18.4 11.5,23.4 14.4,21.8 17.3,31.0 20.2,38.6 23.1,38.5 26.0,39.6 28.8,40.7 31.7,36.5 34.6,40.0 "
               "37.5,43.5 40.4,50.0 43.3,45.7 46.2,46.4 49.0,33.0 51.9,32.5 54.8,35.1 57.7,34.9 60.6,33.2 63.5,34.1 66.3,25.9 69.2,34.5 72.1,41.2 "
               "75.0,44.2 77.9,45.8 80.8,41.3 83.7,42.7 86.5,40.4 89.4,43.6 92.3,22.1 95.2,13.1 98.1,14.2 101.0,17.4 103.8,9.6 106.7,13.1 109.6,14.2 "
               "112.5,14.7 115.4,8.9 118.3,8.5 121.2,4.0 124.0,5.6 126.9,6.7 129.8,7.4 132.7,5.2 135.6,6.9 138.5,17.0 141.3,14.9 144.2,25.9 147.1,28.6 150.0,25.4")

# Tortas de «Evaluá tu Portfolio» (ilustrativas). Clara: colores planos de la maqueta; oscura: degradé luminoso.
TORTAS = [
    ("Estructura", [(50, "Renta Variable", "#5178F1", ("#3B82F6", "#7AB4FF")), (40, "Renta Fija", "#48C2E0", ("#06B6D4", "#67E8F9")),
                    (10, "Oro", "#FBB652", ("#8B5CF6", "#C4B5FD"))]),
    ("Geografía", [(75, "EE.UU.", "#5178F1", ("#3B82F6", "#7AB4FF")), (20, "Desarrollados", "#48C2E0", ("#06B6D4", "#67E8F9")),
                   (5, "Emergentes", "#EE76A4", ("#8B5CF6", "#C4B5FD"))]),
    ("Supersectores", [(50, "Defensivo", "#48C2E0", ("#10B981", "#6EE7B7")), (30, "Sensible", "#3DB988", ("#06B6D4", "#67E8F9")),
                       (20, "Cíclico", "#8574F5", ("#3B82F6", "#7AB4FF"))]),
]

VERDE = "linear-gradient(180deg,#31CE91 0%,#27C98A 30%,#1FC487 60%,#1AC184 85%,#16BD84 100%)"  # el verde anterior (20/12), ya no se usa en el inicio

# Colores de Argentina (21/12/2026)
ORO_OSCURA = "linear-gradient(180deg,#FFD45C 0%,#FCC63A 30%,#F6B40E 65%,#E5A50A 100%)"
ORO_CLARA = "linear-gradient(180deg,#FFCF4A 0%,#F8BC1E 35%,#F2AE0C 70%,#E09F0A 100%)"  # opción C (Guille 21/12/2026)
CELESTE_OSCURA = "linear-gradient(180deg,#9CC6EC 0%,#74ACDF 55%,#5E9BD3 100%)"
CELESTE_CLARA = "linear-gradient(180deg,#4FAEF0 0%,#2A97E6 50%,#1A86D6 100%)"
FRANJA = "linear-gradient(180deg,#74ACDF 0 33.3%,#FFFFFF 33.3% 66.6%,#74ACDF 66.6% 100%)"

_ICONOS = {
    "luna": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "flecha": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "rayo": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "chispa": ('<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.14-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.14a.5.5 0 0 1 .96 0l1.58 6.14a2 2 0 0 0 1.44 1.44'
               'l6.14 1.58a.5.5 0 0 1 0 .96l-6.14 1.58a2 2 0 0 0-1.44 1.44l-1.58 6.14a.5.5 0 0 1-.96 0z"/><path d="M20 3v4M22 5h-4M4 17v2M5 18H3"/>'),
    "subir": '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
    "bajar": '<path d="M3 7l6 6 4-4 8 8"/><path d="M14 17h7v-7"/>',
}


def _svg(k, tam, clase="", grosor=2):
    c = f' class="{clase}"' if clase else ""
    return (f'<svg{c} width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{grosor}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICONOS[k]}</svg>')


def _corto(txt):
    """«Podría estar moderadamente infravalorada» -> «Moderadamente infravalorada» (la forma corta que ya usa la app)."""
    t = txt.replace("Podría estar ", "")
    return t[:1].upper() + t[1:]


def _fuentes():
    """Inter de la app (assets/fuentes), incrustada. El logo usa «Source Sans», la letra de Streamlit, que ya está cargada."""
    try:
        from ui.fuentes import _face
        return "".join(c for c in (_face(p) for p in (400, 500, 600, 700)) if c)
    except Exception:  # noqa: BLE001
        return ""


# ---------------------------------------------------------------- estilos
CLARO = {
    "bg": "#F5F9FD", "glow": ("radial-gradient(620px 460px at 100% 150px,rgba(42,151,230,.26),transparent 70%),radial-gradient(640px 480px at 0% 100%,rgba(246,180,14,.16),transparent 70%),"
             "radial-gradient(420px 320px at 70% 62%,rgba(79,174,240,.10),transparent 70%)"),
    "head": "#FFFFFF", "tick": "#FFFFFF", "bd": "#E5E7EB", "bd2": "#D1D5DB", "tx": "#111827", "tx2": "#6B7280", "acc": "#1A8FE0", "accfill": "linear-gradient(90deg,#167FCC 0%,#2A97E6 100%)", "badgetx": "#0F6FB8",
    "btn": ORO_CLARA, "btntx": "#1A1206", "btnsh": "0 6px 18px rgba(224,159,10,.30),inset 0 1px 0 rgba(255,255,255,.35)",
    "pill": "#FFFFFF", "luna": "transparent", "sol": "#F3F4F6", "badgebg": "#E8F4FD", "badgebd": "#A9D3F5",
    "card": "#FFFFFF", "card2": "#FFFFFF", "cardbd": "#E5E7EB", "cardsh": "0 10px 30px rgba(0,0,0,.06)", "mini": "#FFFFFF", "minibd": "#E5E7EB",
    "row": "#F3F4F6", "track": "#F3F4F6", "logobd": "#E5E7EB", "phonebd": "#111827", "phone": "#FFFFFF", "phonesh": "0 10px 30px rgba(0,0,0,.08)",
    "pos": "#1F8A63", "posbg": "#D3F1E5", "neu": "#B7791F", "neubg": "#FCEBBC", "neg": "#D2553D", "negbg": "#FDE4DE", "dy": "#1F8A63",
    "up": "#1F8A63", "upbg": "#D3F1E5", "down": "#D2553D", "downbg": "#FDE4DE", "logo": CELESTE_CLARA, "logoglow": "none",
    "graf": "#1A8FE0", "graffill": "#4FAEF0",
}
OSCURO = {
    "bg": "#0B101B", "glow": ("radial-gradient(640px 460px at 100% 150px,rgba(116,172,223,.20),transparent 70%),radial-gradient(560px 420px at 0% 100%,rgba(246,180,14,.10),transparent 70%),"
                              "radial-gradient(520px 380px at 72% 60%,rgba(116,172,223,.06),transparent 70%),linear-gradient(135deg,#0B101B 0%,#0B101B 45%,#0E1A2B 100%)"),
    "head": "rgba(11,16,27,.85)", "tick": "rgba(17,24,39,.55)", "bd": "rgba(255,255,255,.08)", "bd2": "rgba(255,255,255,.16)", "tx": "#F3F4F6", "tx2": "#9CA3AF",
    "acc": "#74ACDF", "accfill": "linear-gradient(90deg,#74ACDF,#74ACDF)", "badgetx": "#74ACDF",
    "btn": ORO_OSCURA, "btntx": "#1A1206", "btnsh": "0 8px 26px rgba(246,180,14,.35),inset 0 1px 0 rgba(255,255,255,.35)",
    "pill": "rgba(17,24,39,.8)", "luna": "rgba(255,255,255,.10)", "sol": "transparent", "badgebg": "rgba(116,172,223,.08)", "badgebd": "rgba(116,172,223,.45)",
    "card": "linear-gradient(145deg,rgba(255,255,255,.11) 0%,rgba(255,255,255,.05) 55%,rgba(255,255,255,.07) 100%),rgba(28,40,54,.55)",
    "card2": "linear-gradient(145deg,rgba(255,255,255,.10) 0%,rgba(255,255,255,.05) 60%,rgba(255,255,255,.07) 100%),rgba(24,36,50,.92)",
    "cardbd": "rgba(255,255,255,.15)", "cardsh": "0 20px 50px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.08)", "mini": "rgba(255,255,255,.06)",
    "minibd": "rgba(255,255,255,.14)", "row": "rgba(255,255,255,.07)", "track": "rgba(255,255,255,.08)", "logobd": "rgba(255,255,255,.08)",
    "phonebd": "#05070B", "phone": "#0D1420", "phonesh": "0 0 0 1.5px rgba(255,255,255,.22),0 24px 50px rgba(0,0,0,.55)",
    "pos": "#10B981", "posbg": "rgba(16,185,129,.12)", "neu": "#F59E0B", "neubg": "rgba(245,158,11,.12)", "neg": "#EF4444", "negbg": "rgba(239,68,68,.12)",
    "dy": "#F3F4F6", "up": "#10B981", "upbg": "transparent", "down": "#F87171", "downbg": "transparent",
    "logo": CELESTE_OSCURA, "logoglow": "drop-shadow(0 0 2px rgba(116,172,223,.55)) drop-shadow(0 0 6px rgba(116,172,223,.30)) drop-shadow(0 0 12px rgba(116,172,223,.12))",
    "graf": "#74ACDF", "graffill": "#74ACDF",
}


def _vars(p):
    return ";".join(f"--{k}:{v}" for k, v in p.items())


_EXCEPCIONES_OSCURO = ("img,picture,video,svg image,[data-testid='stImage'],.mc-band,.mc-fv,.mc-lg,.mc-flag,[class*='bandera'],[style*='background-image']")

# v1.5.132 (Guille 21/12/2026): el fondo del inicio (celeste arriba a la derecha, dorado abajo a la izquierda) en toda la app, en los dos modos.
# Va en un ::before fijo detrás de todo. En el oscuro el resto de la app todavía usa el filtro que invierte (ui/tema.py); el ::before
# se vuelve a invertir, como las imágenes, para que se vea el fondo oscuro del inicio. En el inicio no se dibuja (tiene el suyo).
def css_fondo_app():
    return (".stApp{isolation:isolate}"
            ".stApp,[data-testid=\"stAppViewContainer\"],[data-testid=\"stMain\"]{background:transparent!important}"
            ".stApp::before{content:\"\";position:fixed;inset:0;z-index:-1;pointer-events:none;"
            f"background-color:{CLARO['bg']};background-image:{CLARO['glow']}}}"
            f"html.mc-oscuro .stApp::before{{background-color:{OSCURO['bg']};background-image:{OSCURO['glow']}}}"
            "html:has(.ti) .stApp::before{display:none}")


CSS = ("""
.ti{__CLARO__;width:100vw;margin-left:calc(50% - 50vw);min-height:100vh;box-sizing:border-box;display:flex;flex-direction:column;background-color:var(--bg);background-image:var(--glow);
 font-family:'Inter','Source Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums;color:var(--tx);padding-bottom:56px}
@media (min-width:981px){.ti{padding-bottom:0}}
html.mc-oscuro .ti{__OSCURO__}
html.mc-oscuro:has(.ti){filter:none!important;background:#0B101B}
html.mc-oscuro:has(.ti) :is(__EXC__){filter:none!important}
html:has(.ti) .stApp,html:has(.ti) [data-testid="stAppViewContainer"],html:has(.ti) [data-testid="stMain"]{background:#F5F9FD!important}
html:has(.ti) [data-testid="stMainBlockContainer"]{padding-bottom:0!important}
html.mc-oscuro:has(.ti) .stApp,html.mc-oscuro:has(.ti) [data-testid="stAppViewContainer"],html.mc-oscuro:has(.ti) [data-testid="stMain"]{background:#0B101B!important}
.ti a{text-decoration:none!important}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .ti){gap:0!important}
.ti-franja{height:4px;background:__FRANJA__}
.ti-hd{background:var(--head);border-bottom:1px solid var(--bd);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px)}
.ti-hd-in{max-width:var(--ti-ancho,1296px);margin:0 auto;padding:0 24px;height:66px;display:flex;align-items:center;justify-content:space-between;gap:16px}
.ti-logo{font-family:'Source Sans',sans-serif!important;font-weight:800;font-size:40px;letter-spacing:-1px;line-height:1;color:var(--tx)!important}
.ti-logo span,.ti-cel-logo span{background:var(--logo);-webkit-background-clip:text;background-clip:text;color:transparent;filter:var(--logoglow)}
.ti-der-hd{display:flex;align-items:center;gap:10px}.ti-der-hd .ti-tema{order:0}.ti-der-hd .ti-toro{order:1}
button.mc-tema.ti-tema{display:inline-flex;gap:2px;padding:3px;border-radius:999px;border:1px solid var(--bd);background:var(--pill);cursor:pointer;color:var(--tx2)}
.ti-tema i{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center}
.ti-tema .ti-l{background:var(--luna)}.ti-tema .ti-s{background:var(--sol)}
.ti-toro{width:36px;height:36px;border-radius:50%;background:#fff;border:1px solid var(--bd);display:flex;align-items:center;justify-content:center;flex:none}
.ti-toro img{width:28px;height:auto;display:block}
.ti-tk{display:flex;overflow-x:auto;background:var(--tick);border-bottom:1px solid var(--bd);scrollbar-width:none}
.ti-tk::-webkit-scrollbar{height:0}
.ti-it{flex:none;display:flex;flex-direction:column;gap:4px;padding:11px 20px;border-right:1px solid var(--bd);white-space:nowrap}
.ti-it>span{font-size:12px;color:var(--tx2)}
.ti-it>div{display:flex;align-items:center;gap:9px}
.ti-it b{font-size:15px;font-weight:700;color:var(--tx)}
.ti-sp{display:none}html.mc-oscuro .ti-sp{display:block}
.ti-p{font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px}
html.mc-oscuro .ti-p{padding:0;font-size:12.5px}
.ti-up{color:var(--up);background:var(--upbg)}.ti-down{color:var(--down);background:var(--downbg)}
.ti-hero{flex:0 0 auto;width:100%;max-width:1290px;margin:0 auto;display:flex;align-items:center;gap:84px;padding:32px 24px 44px;box-sizing:border-box}
@media (min-width:981px) and (max-height:820px){.ti-hero{zoom:0.92;max-width:1402px;padding-left:26px;padding-right:26px}}
@media (min-width:981px) and (max-height:760px){.ti-hero{zoom:0.84;max-width:1536px;padding-left:29px;padding-right:29px}}
@media (min-width:981px) and (max-height:700px){.ti-hero{zoom:0.76;max-width:1697px;padding-left:32px;padding-right:32px}}
@media (min-width:981px) and (max-height:640px){.ti-hero{zoom:0.68;max-width:1897px;padding-left:35px;padding-right:35px}}
@media (min-width:981px) and (max-height:580px){.ti-hero{zoom:0.6;max-width:2150px;padding-left:40px;padding-right:40px}}
.hr-izq{flex:0 1 auto;min-width:0;display:flex;flex-direction:column;gap:20px}
.ti-badge{align-self:flex-start;display:inline-flex;align-items:center;gap:8px;padding:6px 14px;border-radius:999px;font-size:11.5px;font-weight:600;
 letter-spacing:.7px;text-transform:uppercase;background:var(--badgebg);border:1px solid var(--badgebd);color:var(--badgetx)}
.ti-badge .ti-rayo{display:none}html.mc-oscuro .ti-badge .ti-rayo{display:block}html.mc-oscuro .ti-badge .ti-chispa{display:none}
.ti-h1{margin:0;padding:0;font-size:clamp(34px,3.4vw,46px);line-height:1.1;font-weight:700;letter-spacing:-1.2px;color:var(--tx)!important;white-space:nowrap}
.ti-h1 span{color:var(--acc);background:var(--accfill);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.hr-izq p{margin:0;max-width:480px;font-size:15.5px;line-height:1.6;text-align:justify;color:var(--tx2)}
.hr-izq p b{color:var(--tx)}
a.ti-btn{align-self:flex-start;display:inline-flex;align-items:center;gap:10px;min-height:46px;padding:0 22px;border-radius:10px;background:var(--btn);
 color:var(--btntx)!important;font-size:15px;font-weight:600;box-shadow:var(--btnsh);margin-top:6px}
a.ti-btn:hover{filter:brightness(1.06)}
.hr-der{flex:1 1 600px;min-width:0;position:relative;margin-bottom:34px;container-type:inline-size}
.ti-pw{text-align:right;margin:0 0 14px;font-size:17px;color:var(--tx2)}.ti-pw b{color:var(--tx)}
.ti-card{border-radius:16px;background:var(--card);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border:1px solid var(--cardbd);box-shadow:var(--cardsh)}
.ti-port{position:relative;margin-right:28px;padding:18px 18px 96px}
.ti-port>b,.ti-tab>b{display:block;font-size:15px;font-weight:600;color:var(--tx);margin-bottom:12px}
.ti-tres{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.hr-tj{padding:11px 12px;border-radius:12px;background:var(--mini);border:1px solid var(--minibd);display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px;min-width:0}
.hr-tj>div{display:flex;flex-direction:column;gap:4px;min-width:0}
.hr-tj strong{font-size:12.5px;font-weight:600;color:var(--tx);margin-bottom:2px}
.hr-ley{display:flex;align-items:center;gap:6px;font-size:10.5px;line-height:1.3;color:var(--tx2)}
.hr-ley i{width:7px;height:7px;border-radius:50%;display:block;flex:none}
.hr-tt{display:block;width:58px;height:58px;border-radius:50%;flex:none}
.ti .ti-dn-o{display:none}html.mc-oscuro .ti .ti-dn-c{display:none}html.mc-oscuro .ti .ti-dn-o{display:block;filter:drop-shadow(0 0 6px rgba(59,130,246,.45)) drop-shadow(0 0 2px rgba(103,232,249,.35))}
html.mc-oscuro .hr-ley i{box-shadow:0 0 6px currentColor}
.ti-tab{position:relative;z-index:1;margin:-78px 0 0 84px;padding:14px 16px 6px 22px;background:var(--card2)!important}
.hr-fila{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1.3fr) 36px 62px 56px;gap:9px;align-items:center;padding:12px 4px;border-top:1px solid var(--row)}
.ti-th{white-space:nowrap;font-size:10.5px;font-weight:500;letter-spacing:.2px;color:var(--tx2);padding:8px 4px;border-top:0}
.ti-emp{display:flex;align-items:center;gap:10px;min-width:0}
.ti-lg{width:28px;height:28px;border-radius:8px;background:#fff;display:flex;align-items:center;justify-content:center;flex:none;box-shadow:0 0 0 1px var(--logobd)}
.ti-lg img{width:18px;height:18px;object-fit:contain}
.ti-emp em{font-style:normal;display:flex;flex-direction:column;min-width:0}
.ti-emp b{font-size:12px;font-weight:600;line-height:1.25;color:var(--tx);overflow-wrap:anywhere}
.ti-emp u{text-decoration:none;font-size:10.5px;line-height:1.3;color:var(--tx2);overflow-wrap:anywhere}
.ti-val{display:flex;flex-direction:column;gap:6px;min-width:0;font-size:10.5px;font-weight:600;line-height:1.25}
.hr-bar{display:block;height:4px;border-radius:2px;background:var(--track);width:100%;max-width:110px;overflow:hidden}
.hr-bar i{display:block;height:4px;border-radius:2px;background:linear-gradient(90deg,#10B981,#F59E0B)}
.ti-sc{justify-self:start;min-width:32px;text-align:center;padding:3px 0;border-radius:7px;font-size:12.5px;font-weight:700}
.ti-dy{font-size:12.5px;font-weight:600;text-align:center;color:var(--dy)}
.ti .ti-sd2{justify-self:center;color:var(--cf);background:color-mix(in srgb,var(--c) 16%,transparent)}
html.mc-oscuro .ti .ti-sd2{color:color-mix(in srgb,var(--c) 40%,#fff);background:color-mix(in srgb,var(--c) 38%,transparent)}
.ti-pos{color:var(--pos)}.ti-neu{color:var(--neu)}.ti-neg{color:var(--neg)}
.ti-sc.ti-pos{background:var(--posbg)}.ti-sc.ti-neu{background:var(--neubg)}.ti-sc.ti-neg{background:var(--negbg)}
.hr-cel{position:absolute;left:-30px;bottom:-34px;z-index:2;width:124px;box-sizing:border-box;padding:7px 8px 12px;border-radius:26px;border:4px solid var(--phonebd);
 background:var(--phone);box-shadow:var(--phonesh);display:flex;flex-direction:column;gap:6px}
.ti-bar-est{display:flex;align-items:center;justify-content:space-between;padding:0 3px;margin-bottom:2px;color:var(--tx);font-size:7.5px;font-weight:600}
.ti-bar-est i{width:34px;height:10px;border-radius:6px;background:#000;display:block}
.ti-bar-est span{display:flex;align-items:center;gap:2px}
.ti-cel-logo{font-family:'Source Sans',sans-serif!important;font-weight:800;font-size:11px;letter-spacing:-.3px;color:var(--tx)}
.ti-mini{padding:7px;border-radius:10px;background:var(--mini);border:1px solid var(--bd);display:flex;flex-direction:column;gap:5px;color:var(--tx)}
.ti-mini small{font-size:6.5px;color:var(--tx2)}
.ti-dos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}
@container (max-width:620px){.hr-tj{flex-direction:column!important;align-items:flex-start!important}}
@media (max-width:980px){
 .ti-hero{flex-direction:column;align-items:stretch;gap:40px;padding:48px 16px 24px}
 .ti-h1{white-space:normal}
 .hr-der{flex:none;width:100%}
 .ti-logo{font-size:32px}
}
@media (max-width:640px){
 .hr-cel{display:none}
 .ti-tab{margin:-78px 0 0 16px}.ti-port{margin-right:0}
 .hr-fila{grid-template-columns:minmax(0,1.4fr) minmax(0,1.2fr) 34px 0 0;gap:6px}
 .hr-fila>:nth-child(4),.hr-fila>:nth-child(5){display:none}
}
""".replace("__CLARO__", _vars(CLARO)).replace("__OSCURO__", _vars(OSCURO)).replace("__EXC__", _EXCEPCIONES_OSCURO).replace("__FRANJA__", FRANJA))


# ---------------------------------------------------------------- piezas
def _sparkline(serie):
    if not serie or len(serie) < 5:
        return ""
    mn, mx = min(serie), max(serie)
    rango = (mx - mn) or 1.0
    pts = " ".join(f"{i * 56 / (len(serie) - 1):.1f},{18 - (v - mn) / rango * 16:.1f}" for i, v in enumerate(serie))
    return (f'<svg class="ti-sp" width="56" height="20" viewBox="0 0 56 20" aria-hidden="true"><polyline points="{pts}" fill="none" '
            f'stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>')


def cabecera_html(items=None, series=None, toro_uri=None):
    """Franja de arriba de la pantalla de inicio (logo, interruptor de tema y toro) y la barra de mercados con los datos de ui/mercados.py.
    items: casilleros de mercados.obtener(); series: {nombre: [cierres del último mes]} para los minigráficos (solo se ven en la oscura)."""
    series = series or {}
    toro = (f'<a class="ti-toro" href="?pagina=quienes" target="_self" title="Quiénes somos"><img src="{toro_uri}" alt="Finanzas para Médicos Argentina"></a>'
            if toro_uri else "")
    tema = (f'<button type="button" class="mc-tema ti-tema" title="Modo claro / oscuro" aria-label="Cambiar entre modo claro y modo oscuro">'
            f'<i class="ti-l">{_svg("luna", 15)}</i><i class="ti-s">{_svg("sol", 15)}</i></button>')
    cab = (f'<div class="ti-franja"></div><div class="ti-hd"><div class="ti-hd-in"><a class="ti-logo" href="?" target="_self">Todo<span>Cedears</span></a>'
           f'<div class="ti-der-hd">{tema}{toro}</div></div></div>')
    celdas = []
    for it in items or []:
        pct = it.get("pct") or ""
        cls = {1: "ti-up", -1: "ti-down"}.get(it.get("signo"), "")
        sp = _sparkline(series.get(it.get("nombre"))) if pct else ""
        p = f'<span class="ti-p {cls}">{html.escape(pct)}</span>' if pct else ""
        color = ' style="color:var(--up)"' if it.get("signo") == 1 else (' style="color:var(--down)"' if it.get("signo") == -1 else "")
        sp = sp.replace('<svg class="ti-sp"', f'<svg class="ti-sp"{color}') if sp else ""
        celdas.append(f'<div class="ti-it"><span>{html.escape(it["nombre"])}</span><div><b>{html.escape(it["valor"])}</b>{sp}{p}</div></div>')
    barra = f'<div class="ti-tk">{"".join(celdas)}</div>' if celdas else ""
    return cab + barra


def _dona(partes, oscura):
    a, tramos = 0, []
    for x, _l, plano, (c1, c2) in partes:
        tramos.append(f"{c1} {a}%,{c2} {a + x}%" if oscura else f"{plano} {a}% {a + x}%")
        a += x
    hueco = 47 if oscura else 40
    m = f"radial-gradient(circle,transparent {hueco}%,#000 {hueco + 1}%)"
    clase = "ti-dn-o" if oscura else "ti-dn-c"
    return (f'<span class="{clase}"><span class="hr-tt" style="background:conic-gradient({",".join(tramos)});-webkit-mask:{m};mask:{m}"></span></span>')


def _tarjeta(titulo, partes):
    ley = "".join(f'<span class="hr-ley"><i class="ti-dn-c" style="background:{plano}"></i>'
                  f'<i class="ti-dn-o" style="background:linear-gradient(135deg,{c1},{c2});color:{c2}"></i>{html.escape(l)}</span>'
                  for _x, l, plano, (c1, c2) in partes)
    return (f'<div class="hr-tj">{_dona(partes, False)}{_dona(partes, True)}<div><strong>{html.escape(titulo)}</strong>{ley}</div></div>')


def _fila(f):
    _nom, _frase, color, _txt, color_frase = _SDV.categoria(f["sd"])
    est = f"ti-{f['est']}"
    return (f'<div class="hr-fila"><span class="ti-emp"><span class="ti-lg"><img src="app/static/logos/{f["tk"]}.png" alt=""></span>'
            f'<em><b>{html.escape(f["nombre"])}</b></em></span>'
            f'<span class="ti-val {est}">{html.escape(_corto(f["txt"]))}<span class="hr-bar"><i style="width:{f["sc"]}%"></i></span></span>'
            f'<span class="ti-sc {est}">{f["sc"]}</span><span class="ti-dy">{f["dy"]}</span>'
            f'<span class="ti-sc ti-sd2" style="--c:{color};--cf:{color_frase}">{f["sd"]}</span></div>')


def _marco(filas):
    port = ('<div class="ti-card ti-port"><b>Evaluá tu Portfolio</b><div class="ti-tres">'
            + "".join(_tarjeta(t, p) for t, p in TORTAS) + "</div></div>")
    tabla = ('<div class="ti-card ti-tab"><b>Empresas con su valoración</b>'
             '<div class="hr-fila ti-th"><span>Empresa</span><span>Valoración</span><span>Score</span><span style="text-align:center">Rent. Div.</span><span style="text-align:center">Seg. Div.</span></div>'
             + "".join(_fila(f) for f in filas) + "</div>")
    return port + tabla


def _celular(f):
    estado = ('<div class="ti-bar-est"><b>9:41</b><i></i><span>'
              '<svg width="9" height="6" viewBox="0 0 18 12" aria-hidden="true"><rect x="0" y="8" width="3" height="4" rx="1" fill="currentColor"/>'
              '<rect x="5" y="5.5" width="3" height="6.5" rx="1" fill="currentColor"/><rect x="10" y="3" width="3" height="9" rx="1" fill="currentColor"/>'
              '<rect x="15" y="0" width="3" height="12" rx="1" fill="currentColor"/></svg>'
              '<svg width="8" height="6" viewBox="0 0 16 12" aria-hidden="true"><path d="M8 11.5l2.4-2.9a3.6 3.6 0 0 0-4.8 0z" fill="currentColor"/>'
              '<path d="M3.6 6.2a6.6 6.6 0 0 1 8.8 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'
              '<path d="M1 3.4a10.4 10.4 0 0 1 14 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
              '<svg width="13" height="6" viewBox="0 0 26 12" aria-hidden="true"><rect x=".75" y=".75" width="21.5" height="10.5" rx="3" fill="none" stroke="currentColor" stroke-width="1.5" opacity=".45"/>'
              '<rect x="2.5" y="2.5" width="18" height="7" rx="1.6" fill="currentColor"/><rect x="23.5" y="4" width="2" height="4" rx="1" fill="currentColor" opacity=".45"/></svg>'
              '</span></div>')
    area = "0,54 " + MSFT_PUNTOS + " 150,54"
    return ('<div class="hr-cel">' + estado + '<span class="ti-cel-logo">Todo<span>Cedears</span></span>'
            f'<div class="ti-mini"><span style="display:flex;align-items:center;gap:5px"><span class="ti-lg" style="width:14px;height:14px;border-radius:4px">'
            f'<img src="app/static/logos/{f["tk"]}.png" alt="" style="width:9px;height:9px"></span><b style="font-size:7.5px">{html.escape(f["nombre"])}</b></span>'
            f'<span style="display:flex;justify-content:space-between;align-items:center"><small>Score <b style="font-size:9.5px;color:var(--tx)">{f["sc"]}</b></small>'
            f'<small class="ti-sc ti-{f["est"]}" style="font-size:6.5px;padding:2px 5px;min-width:0;border-radius:5px">Mod. infravalorada</small></span></div>'
            f'<div class="ti-dos"><span class="ti-mini" style="padding:6px;gap:0;align-items:center;text-align:center"><small>Rent. Div.</small><b style="font-size:9px">{f["dy"]}</b></span>'
            f'<span class="ti-mini" style="padding:6px;gap:0;align-items:center;text-align:center"><small>Seg. Div.</small><b style="font-size:9px">{f["sd"]}</b></span></div>'
            '<div class="ti-mini" style="gap:4px"><b style="font-size:7.5px">Precio último año</b>'
            '<svg viewBox="0 0 150 54" width="100%" height="46" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="ti-ar" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" style="stop-color:var(--graffill)" stop-opacity=".35"/><stop offset="1" style="stop-color:var(--graffill)" stop-opacity="0"/></linearGradient></defs>'
            f'<polygon points="{area}" fill="url(#ti-ar)"/><polyline points="{MSFT_PUNTOS}" fill="none" stroke="var(--graf)" stroke-width="1.6" stroke-linejoin="round"/></svg>'
            '<span style="display:flex;justify-content:space-between"><small>dic 2025</small><small>dic 2026</small></span></div></div>')


def hero_html():
    """Texto, botón y vista previa (sin la franja de arriba: esa la arma cabecera_html). Un solo link: «Comenzar»."""
    filas = FOTO
    izq = (f'<div class="hr-izq"><span class="ti-badge">{_svg("chispa", 14, "ti-chispa")}{_svg("rayo", 14, "ti-rayo")}{html.escape(ETIQUETA)}</span>'
           f'<div class="ti-h1" role="heading" aria-level="1">No compres CEDEARs<br>a ciegas.<br><span>Conocelos antes de<br>invertir.</span></div>'
           f"<p>{html.escape(TEXTO)} <b>{html.escape(TEXTO_NEGRITA)}</b></p>"
           f'<a class="ti-btn" href="?inicio=0" target="_self">{html.escape(BOTON)}{_svg("flecha", 17, grosor=2.2)}</a></div>')
    der = (f'<div class="hr-der" aria-hidden="true"><div class="ti-pw">Powered by <b>Claude AI</b></div>{_marco(filas)}{_celular(filas[0])}</div>')
    return f'<div class="ti-hero">{izq}{der}</div>'


def pagina_html(items=None, series=None, toro_uri=None):
    """La pantalla de inicio completa, lista para st.markdown."""
    return (f"<style>{_fuentes()}{CSS}</style>"
            f'<div class="ti">{cabecera_html(items, series, toro_uri)}{hero_html()}</div>')


# v1.5.130 (Guille 21/12/2026, «que quede más grande y ocupando también para abajo»): en la compu el bloque del inicio se agranda o se achica
# para llenar el alto libre debajo de la franja, sin pasarse del ancho. Calcula zoom = mín(alto libre ÷ alto del bloque, ancho ÷ 1290),
# entre 0,6 y 1,6. Sin JavaScript quedan los escalones de las @media (achican en pantallas bajas). En el celular (≤ 980 px) no toca nada.
SCRIPT_TAMANIO = ("(function(){if(window.__tiTam)return;window.__tiTam=1;var pend=0;"
    "function aj(){pend=0;var h=document.querySelector('.ti-hero'),ti=document.querySelector('.ti'),hd=document.querySelector('.ti-hd');if(!h||!ti||!hd)return;"
    "var W=window.innerWidth,H=window.innerHeight;"
    "if(980>=W){h.style.zoom='';h.style.maxWidth='';h.style.paddingLeft='';h.style.paddingRight='';ti.style.removeProperty('--ti-ancho');return}"
    "h.style.zoom='1';h.style.maxWidth='1290px';h.style.paddingLeft='24px';h.style.paddingRight='24px';"
    "var alto=h.getBoundingClientRect().height,libre=H-hd.getBoundingClientRect().bottom-4;if(50>alto)return;"
    "var z=Math.max(0.6,Math.min(1.6,libre/alto,(W-48)/1290));z=Math.floor(z*1000)/1000;"
    "h.style.zoom=String(z);ti.style.setProperty('--ti-ancho',(1242*z+48)+'px')}"
    "function pedir(){if(!pend){pend=1;requestAnimationFrame(aj)}}"
    "window.addEventListener('resize',pedir);new MutationObserver(function(){if(document.querySelector('.ti-hero:not([data-tam])')){var h=document.querySelector('.ti-hero');h.setAttribute('data-tam','1');pedir()}})"
    ".observe(document.body,{childList:true,subtree:true});pedir();setTimeout(pedir,600);setTimeout(pedir,2000)})();")
