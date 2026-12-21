"""Modo oscuro (v1.4.2). Se prende desde el menú (las 3 rayitas) con el interruptor "Modo oscuro" y vale mientras dure la sesión; con ?tema=oscuro en el link arranca prendido.
Cómo funciona: en vez de reescribir los cientos de colores de la app, se invierte la luminosidad del contenido (fondo claro -> oscuro, texto oscuro -> claro) manteniendo
los tonos (el verde sigue verde y el rojo, rojo), y se les devuelve su aspecto original a lo que no debe invertirse: imágenes y logos, banderas, íconos y la franja de arriba.
Se apaga igual que se prende: sin el interruptor, la página queda exactamente como estaba."""

# Guille 21/12/2026: se invierte por piezas y no la página entera: la franja de arriba y las cotizaciones tienen su paleta oscura propia (ui/estilo.py) y el dorado del botón
# no sobrevive a dos inversiones (queda durazno). «cuerpo» es todo lo que va debajo de la franja (app.py); la tabla de empresas (.tp-emp) tiene paleta propia y no se invierte.
_INV = "invert(1) hue-rotate(180deg)"
_PANELES = (".st-key-menu_lateral,.st-key-fly_filtro,.st-key-fly_noticias,.st-key-fly_cal,.fly,[data-baseweb='popover'],[data-testid='stSelectboxVirtualDropdown'],[data-testid='stMultiSelectDropdown'],[data-testid='stTooltipContent'],body>div>[data-trigger],[data-testid='stDialog']")      # fuera de «cuerpo»
_EN_TABLA = ".mc-pie,.fch-carga,[data-testid='stAlert'],.st-key-orden_movil_caja,[data-testid='stExpander']"      # lo que en la pantalla de la tabla todavía no tiene diseño oscuro propio
# lo que NO se invierte: imágenes, logos, banderas, íconos con fondo propio y videos
_IMAGENES = ":is(img,picture,video,svg image,[data-testid='stImage'],.mc-fv,.mc-lg,.mc-flag,[class*='bandera'],[style*='background-image'])"
CSS_OSCURO = (
    "html.mc-oscuro{background:#0B101B}"
    f"html.mc-oscuro:not(:has(.tp-emp)) .st-key-cuerpo,html.mc-oscuro :is({_PANELES}),html.mc-oscuro:has(.tp-emp) .st-key-cuerpo :is({_EN_TABLA}){{filter:{_INV}}}"
    f"html.mc-oscuro:not(:has(.tp-emp)) .st-key-cuerpo {_IMAGENES},html.mc-oscuro :is({_PANELES}) {_IMAGENES}{{filter:{_INV}}}"
    # una imagen dentro de otra cosa ya revertida no se vuelve a revertir
    "html.mc-oscuro [data-testid='stImage'] img{filter:none!important}"
    # gráfico a pantalla completa: se invierte el gráfico y no el «cuerpo» (un filtro ahí lo dejaría encerrado)
    f"html.mc-oscuro:has(body[style*='overflow: hidden']) .st-key-cuerpo{{filter:none!important}}html.mc-oscuro:not(:has(.tp-emp)) body[style*='overflow: hidden'] [data-testid='stFullScreenFrame']{{filter:{_INV}}}"
    "::selection{background:#93c5fd}"
)


# Botón sol / luna de la franja negra (a la izquierda del toro): la luna se ve en modo claro; el sol, en modo oscuro.
CSS_BOTON = (".mc-tema{background:none;border:0;cursor:pointer;color:#e5e7eb;padding:8px;display:flex;align-items:center;flex:none;border-radius:10px}"
             ".mc-tema:hover{background:rgba(255,255,255,.12)}.mc-tema svg{width:22px;height:22px}.mc-tema .sol{display:none}"
             "html.mc-oscuro .mc-tema .sol{display:block}html.mc-oscuro .mc-tema .luna{display:none}")

BOTON_HTML = ('<button type="button" class="mc-tema" title="Modo claro / oscuro" aria-label="Cambiar entre modo claro y modo oscuro">'
              '<svg class="luna" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
              '<svg class="sol" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/>'
              '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>')

# Se guarda la elección en el navegador (localStorage); con ?tema=oscuro en el link arranca en oscuro.
# v1.5.127 (Guille, 21/12/2026): si la persona todavía no eligió, arranca según el celular o la compu (oscuro si el dispositivo está en oscuro;
# si no, o si no se puede saber, claro). Lo que elija con luna / sol queda guardado y manda sobre el dispositivo. El clic se escucha en todo el documento, así sobrevive a que Streamlit redibuje la franja.
SCRIPT_TEMA = ("(function(){if(window.__mcTema)return;window.__mcTema=1;var d=document.documentElement,v=null;try{v=localStorage.getItem('mc-tema')}catch(e){}"
               "if(v===null){v='1';try{if(window.matchMedia){if(window.matchMedia('(prefers-color-scheme: dark)').matches)v='1';else if(window.matchMedia('(prefers-color-scheme: light)').matches)v='0'}}catch(e){v='1'}}if(/[?&]tema=(oscuro|dark)/.test(location.search))v='1';if(v==='1')d.classList.add('mc-oscuro');"
               "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.mc-tema');if(!b)return;var o=!d.classList.contains('mc-oscuro');"
               "d.classList.toggle('mc-oscuro',o);try{localStorage.setItem('mc-tema',o?'1':'0')}catch(x){}});})();")


def css_oscuro(activo=True):
    try:
        from ui.inicio import css_fondo_app
        fondo = css_fondo_app()
    except Exception:  # noqa: BLE001
        fondo = ""
    return f"<style>{CSS_OSCURO}{CSS_BOTON}{fondo}</style>"
