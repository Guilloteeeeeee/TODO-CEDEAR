"""Informe descargable de "Tu Cartera" (v1.2.74): PDF con el membrete de Finanzas para Médicos Argentina (logo, nombre y línea de color), la cartera tal como la cargó
la persona, la devolución y el aviso legal. Se arma en el momento, en memoria, y se baja al dispositivo: no se guarda en ningún servidor.
Usa reportlab (requirements.txt); si no estuviera disponible, `html_informe` da el mismo informe en una página que se puede imprimir como PDF."""
import datetime
import html
import io
import os
import re

from ui.cartera import AVISO_CARTERA, AVISO_INICIO, CLASES, despedida, devolucion, pct_txt, resumen_para_pdf, saludo, tortas

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(_RAIZ, "assets", "marca", "finanzas-para-medicos-128.png")
NOMBRE = "Finanzas para Médicos Argentina"
AUTORES = "Guillermo Di Palma AP 2372 y María Laura García"
TITULO = "Evaluación de tu Portfolio"


def _saludo(nombre):
    n = (nombre or "").strip()
    return f"Hola {n}" if n else "Hola, colega inversor"


def _fecha(f=None):
    return (f or datetime.date.today()).strftime("%d/%m/%Y")


def _filas_cartera(res):
    """[(ticker, clase en castellano, % de la cartera)] ordenadas de mayor a menor peso."""
    return [(p["ticker"], CLASES.get(p["clase"], p["clase"]), p["pct"]) for p in res.get("posiciones", [])]


def _md(t):
    """**negrita** -> <b>, con el resto escapado (para los párrafos de reportlab)."""
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(t).replace(" %", "\u00a0%"), quote=False))
    t = re.sub(r"==(.+?)==", r"<b>\1</b>", t)
    return re.sub(r"__(.+?)__", r"<i>\1</i>", t)


def _hex(c):
    from reportlab.lib import colors
    return colors.HexColor(c)


ETIQUETA_MIN = 7.0     # v1.5.92: % mínimo de una porción para escribirle el número adentro de la dona del PDF


def _pie(items, tam, centro="", etiquetas=True):
    """Torta tipo dona con los grandes grupos. items: [(valor, color)]. v1.5.92: las porciones de 7% o más llevan su % adentro (lectura rápida en el PDF)."""
    import math
    from reportlab.graphics.charts.doughnut import Doughnut
    from reportlab.graphics.shapes import Drawing, String
    from ui.cartera import pct_txt
    d = Drawing(tam, tam)
    if not items or sum(v for v, _ in items) <= 0:
        items = [(1, "#e5e9f0")]          # nada invertido (por ejemplo, solo liquidez): anillo gris
    vacia = len(items) == 1 and items[0][1] == "#e5e9f0"
    g = Doughnut()
    g.x, g.y, g.width, g.height = 2, 2, tam - 4, tam - 4
    g.innerRadiusFraction = 0.5
    g.startAngle, g.direction = 90, "clockwise"
    tot_ = sum(v for v, _ in items) or 1
    g.data = [max(v, 0.03 * tot_) for v, _ in items]      # una porción chica (1%) se dibuja con un mínimo para que se vea
    for i, (_, c) in enumerate(items):
        g.slices[i].fillColor = _hex(c)
        g.slices[i].strokeColor = _hex("#ffffff")
        g.slices[i].strokeWidth = 1
    g.slices.strokeWidth = 1
    d.add(g)
    if etiquetas and not vacia:
        tot_d = sum(g.data) or 1
        r_med = (tam - 4) / 2 * 0.75            # mitad del anillo (radio interno = 0,5 del externo)
        cx = cy = tam / 2
        ang = 90.0
        for (v, _), dv in zip(items, g.data):
            paso = dv / tot_d * 360
            medio = math.radians(ang - paso / 2)
            ang -= paso
            pct = v / tot_ * 100
            if pct >= ETIQUETA_MIN:
                d.add(String(cx + r_med * math.cos(medio), cy + r_med * math.sin(medio) - 2.3, pct_txt(pct), fontName="Helvetica-Bold", fontSize=6.5,
                             fillColor=_hex("#ffffff"), textAnchor="middle"))
    if centro:
        d.add(String(tam / 2, tam / 2 - 3, centro, fontName="Helvetica-Bold", fontSize=7, fillColor=_hex("#111827"), textAnchor="middle"))
    return d


def _leyenda(partes, ancho):
    """Leyenda con cuadradito de color; se acomoda en renglones. partes: [(texto, color)]."""
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.pdfbase.pdfmetrics import stringWidth
    x, y, filas = 0, 0, []
    for t, c in partes:
        w = 12 + stringWidth(t, "Helvetica", 8) + 12
        if x and x + w > ancho:
            x, y = 0, y - 13
        filas.append((x, y, t, c))
        x += w
    alto = -y + 13
    d = Drawing(ancho, alto)
    for x, y, t, c in filas:
        d.add(Rect(x, alto - 11 + y, 7, 7, fillColor=_hex(c), strokeColor=None))
        d.add(String(x + 11, alto - 11 + y, t, fontName="Helvetica", fontSize=8, fillColor=_hex("#334155")))
    return d


def _barra_apilada_pdf(partes, ancho):
    """partes: [(nombre, %, color)] -> barra apilada + leyenda."""
    from reportlab.graphics.shapes import Drawing, Rect, String
    partes = [(n, v, c) for n, v, c in partes if v >= 0.5]
    tot = sum(v for _, v, _ in partes) or 1
    d = Drawing(ancho, 14)
    x = 0
    for n, v, c in partes:
        w = ancho * v / tot
        d.add(Rect(x, 0, w, 14, fillColor=_hex(c), strokeColor=_hex("#ffffff"), strokeWidth=0.8))
        if v >= 8:
            d.add(String(x + w / 2, 4, f"{v:.0f}%", fontName="Helvetica-Bold", fontSize=8, fillColor=_hex("#ffffff"), textAnchor="middle"))
        x += w
    return [d, _leyenda([(f"{n} {v:.0f}%", c) for n, v, c in partes], ancho)]


def _barra_peso(valor, color, ancho):
    from reportlab.graphics.shapes import Drawing, Rect
    d = Drawing(ancho, 8)
    d.add(Rect(0, 0, ancho, 8, fillColor=_hex("#e5e9f0"), strokeColor=None))
    d.add(Rect(0, 0, ancho * min(max(valor, 0), 100) / 100, 8, fillColor=_hex(color), strokeColor=None))
    return d


def _chip_txt(d, umbral=5.0):
    if d > umbral:
        return f"te pasás {abs(d):.0f} pts"
    if d < -umbral:
        return f"te faltan {abs(d):.0f} pts"
    return "en línea"


# --- v1.5.95: diseño nuevo del PDF (maqueta de Guille del 01/12/2026, estilo de la app) ------------------------------------------------------------
OSCURO, VERDE, VERDE_OSC, VERDE_FONDO = "#1F2426", "#22C55E", "#15803D", "#F0FDF4"
ROSA = "#E8668F"                     # el rosa de «Evalúa tu Portfolio» en la app
TEXTO, TEXTO_SUAVE, BORDE, FONDO_SUAVE = "#1E293B", "#334155", "#E2E8F0", "#F8FAFC"     # Guille: cuerpo más oscuro, sin llegar a negro
TITULO_IMG = os.path.join(_RAIZ, "assets", "marca", "titulo-todocedears.png")
ESPACIO_MAX_EXTRA = 24              # v1.5.97: tope de aire agregado a cada espacio (puntos)
PIE_TXT = NOMBRE                     # Guille: en el pie va solo «Finanzas para Médicos Argentina»


def _caja(contenido, ancho, fondo="#FFFFFF", borde=BORDE, pad=8, radio=6, extra=0):
    """Tarjeta con borde y esquinas redondeadas. contenido: flowable o lista de flowables (una fila por pieza, así una tarjeta larga se puede partir entre
    páginas y no deja huecos en blanco). extra: alto que se agrega abajo para que varias tarjetas queden del mismo tamaño (v1.5.96)."""
    from reportlab.platypus import Spacer, Table, TableStyle
    filas = list(contenido) if isinstance(contenido, (list, tuple)) else [contenido]
    if extra > 0.5:
        filas.append(Spacer(1, extra))
    t = Table([[x] for x in filas], colWidths=[ancho])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hex(fondo)), ("BOX", (0, 0), (-1, -1), 0.7, _hex(borde)),
                           ("ROUNDEDCORNERS", [radio] * 4), ("LEFTPADDING", (0, 0), (-1, -1), pad), ("RIGHTPADDING", (0, 0), (-1, -1), pad),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, 0), pad * 0.8), ("BOTTOMPADDING", (0, -1), (-1, -1), pad * 0.8), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def _iguales(fabrica, datos, ancho):
    """Arma varias tarjetas del mismo alto (Guille: «que las tarjetas tengan el mismo tamaño aunque no tengan la misma cantidad de texto»).
    fabrica(dato, extra) -> tarjeta."""
    hs = [fabrica(d, 0).wrap(ancho, 10 ** 5)[1] for d in datos]
    alto = max(hs or [0])
    return [fabrica(d, alto - h) for d, h in zip(datos, hs)]


def _ajustable(fabrica, escalas=(1, .94, .88, .82, .76, .7)):
    """Bloque que no se parte (título + torta): si no entra en lo que queda de la página, se achica de a poco antes de pasar a la siguiente.
    Así no queda el hueco en blanco que dejaba un gráfico entero mudándose de página (v1.5.96, pedido de Guille)."""
    from reportlab.platypus import Flowable

    class Ajustable(Flowable):
        def __init__(self):
            super().__init__()
            self._t = None

        def wrap(self, aw, ah):
            for e in escalas:
                t = fabrica(e)
                w, h = t.wrap(aw, ah)
                if h <= ah + 0.5:
                    self._t, self.width, self.height = t, w, h
                    return w, h
            self._t = fabrica(1)
            self.width, self.height = self._t.wrap(aw, ah)
            return self.width, self.height

        def split(self, aw, ah):
            return []

        def draw(self):
            self._t.drawOn(self.canv, 0, 0)

    return Ajustable()


def _barrita(color=VERDE_OSC, alto=13, ancho=4.5):
    from reportlab.graphics.shapes import Drawing, Rect
    d = Drawing(ancho + 5, alto)
    d.add(Rect(0, 0, ancho, alto, rx=ancho / 2, ry=ancho / 2, fillColor=_hex(color), strokeColor=None))
    return d


def _circulo(n, fondo=OSCURO, tam=13):
    from reportlab.graphics.shapes import Circle, Drawing, String
    d = Drawing(tam, tam)
    d.add(Circle(tam / 2, tam / 2, tam / 2, fillColor=_hex(fondo), strokeColor=None))
    d.add(String(tam / 2, tam / 2 - 2.6, str(n), fontName="Helvetica-Bold", fontSize=7.5, fillColor=_hex("#FFFFFF"), textAnchor="middle"))
    return d


def _icono_ok(tam=20):
    from reportlab.graphics.shapes import Drawing, PolyLine, Rect
    d = Drawing(tam, tam)
    d.add(Rect(0, 0, tam, tam, rx=4, ry=4, fillColor=_hex("#16A34A"), strokeColor=None))
    d.add(PolyLine([tam * .28, tam * .52, tam * .44, tam * .36, tam * .74, tam * .66], strokeColor=_hex("#FFFFFF"), strokeWidth=1.8, fillColor=None))
    return d


def pdf_informe(res, edad, perfil, aviso="", hoy=None, nombre="", previa=None):
    """Bytes del PDF de la evaluación. v1.5.95: diseño de la maqueta de Guille (encabezado oscuro con el toro, «Finanzas para Médicos Argentina» y los autores a la
    izquierda; TodoCedears + «Evaluación de tu Portfolio» en rosa + la fecha a la derecha; tortas en tarjetas; Renta Variable, Renta Fija, Oro y Criptomonedas en
    tarjetas; Liquidez y Beta lado a lado; conclusiones numeradas). Lanza ImportError si no está reportlab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, KeepTogether, NextPageTemplate, PageTemplate, Paragraph, Spacer, Table, TableStyle)
    from ui import cartera_visual as CV
    from ui.cartera import TIT_BETA, comparar, leyenda_estructura, tarjeta

    W, H = A4
    MX = 16 * mm
    ancho = W - 2 * MX
    st = {
        "hola": ParagraphStyle("hola", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=_hex("#111827")),
        "intro": ParagraphStyle("intro", fontName="Helvetica", fontSize=9.4, leading=13.6, textColor=_hex(TEXTO_SUAVE), alignment=4),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12.5, leading=15, textColor=_hex("#111827")),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.4, leading=12.5, textColor=_hex("#111827")),
        "p": ParagraphStyle("p", fontName="Helvetica", fontSize=9.6, leading=13.8, textColor=_hex(TEXTO), alignment=4),
        "pc": ParagraphStyle("pc", fontName="Helvetica", fontSize=9.1, leading=13, textColor=_hex(TEXTO), alignment=4),
        "leyenda": ParagraphStyle("leyenda", fontName="Helvetica-Oblique", fontSize=7.8, leading=10, textColor=_hex("#64748B")),
        "nota": ParagraphStyle("nota", fontName="Helvetica-Oblique", fontSize=8.6, leading=12, textColor=_hex(TEXTO_SUAVE), alignment=4),
        "ley": ParagraphStyle("ley", fontName="Helvetica", fontSize=8.8, leading=11, textColor=_hex(TEXTO_SUAVE)),
        "leyv": ParagraphStyle("leyv", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=_hex("#111827"), alignment=2),
        "sub": ParagraphStyle("sub", fontName="Helvetica-Bold", fontSize=9.6, leading=13, textColor=_hex("#111827"), alignment=4),
        "aviso": ParagraphStyle("aviso", fontName="Helvetica", fontSize=7.6, leading=10.2, textColor=_hex("#64748B"), alignment=4),
        "badge": ParagraphStyle("badge", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=_hex("#111827"), alignment=1),
        "badgeb": ParagraphStyle("badgeb", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=_hex(VERDE), alignment=1),
    }
    fecha = _fecha(hoy)
    nom = (nombre or "").strip()
    buf = io.BytesIO()

    # ---------------- encabezados y pie (dibujados en el lienzo)
    def _titulo_img(c, x, y, alto):
        """Dibuja el título TodoCedears empezando en x; devuelve el x donde termina."""
        if os.path.exists(TITULO_IMG):
            from reportlab.lib.utils import ImageReader
            ir = ImageReader(TITULO_IMG)
            iw, ih = ir.getSize()
            w = alto * iw / ih
            c.drawImage(ir, x, y, w, alto, mask="auto")
            return x + w
        c.setFont("Helvetica-Bold", alto * 2.2)
        c.setFillColor(_hex(VERDE))
        c.drawString(x, y, "TodoCedears")
        return x + c.stringWidth("TodoCedears", "Helvetica-Bold", alto * 2.2)

    def _badge(c, x, y, texto, alto=5.6 * mm, tam=8.2):
        w = c.stringWidth(texto, "Helvetica-Bold", tam) + 6 * mm
        c.setFillColor(_hex(ROSA))
        c.roundRect(x, y, w, alto, 1.6 * mm, stroke=0, fill=1)
        c.setFillColor(_hex("#FFFFFF"))
        c.setFont("Helvetica-Bold", tam)
        c.drawCentredString(x + w / 2, y + alto / 2 - tam * 0.35, texto)
        return x + w

    def _pie_pag(c, doc):
        c.setStrokeColor(_hex(BORDE))
        c.setLineWidth(0.6)
        c.line(MX, 13 * mm, W - MX, 13 * mm)
        c.setFont("Helvetica", 7.5)
        c.setFillColor(_hex("#94A3B8"))
        c.drawString(MX, 9 * mm, PIE_TXT)
        c.drawRightString(W - MX, 9 * mm, f"Página {doc.page}")      # v1.5.98 (Guille): mismo estilo que «Finanzas para Médicos Argentina»

    def primera(c, doc):
        c.saveState()
        alto = 25 * mm
        c.setFillColor(_hex(OSCURO))
        c.rect(0, H - alto, W, alto, stroke=0, fill=1)
        c.setFillColor(_hex(VERDE))
        c.rect(0, H - alto - 0.8 * mm, W, 0.8 * mm, stroke=0, fill=1)
        # v1.5.97 (Guille): a la derecha «Finanzas para Médicos Argentina», los autores y el toro
        HX = 12 * mm
        x = W - HX
        if os.path.exists(LOGO):
            c.drawImage(LOGO, x - 15 * mm, H - alto + 5 * mm, 15 * mm, 15 * mm, mask="auto")
            x -= 17.5 * mm
        c.setFillColor(_hex("#FFFFFF"))
        c.setFont("Helvetica-Bold", 10.5)
        c.drawRightString(x, H - alto + 13.4 * mm, NOMBRE)
        c.setFillColor(_hex("#D4D4D8"))
        c.setFont("Helvetica", 7.6)
        c.drawRightString(x, H - alto + 8.6 * mm, AUTORES)
        x_der_libre = x - max(c.stringWidth(NOMBRE, "Helvetica-Bold", 10.5), c.stringWidth(AUTORES, "Helvetica", 7.6)) - 5 * mm
        # a la izquierda: TodoCedears grande (ocupa el alto de las dos líneas) y a su derecha «Evaluación de tu Portfolio» en rosa con la fecha abajo
        ancho_badge = c.stringWidth(TITULO, "Helvetica-Bold", 8.2) + 6 * mm
        alto_tc = 10 * mm                  # TodoCedears ocupa el alto de «Evaluación de tu Portfolio» + la fecha
        if os.path.exists(TITULO_IMG):
            from reportlab.lib.utils import ImageReader
            iw, ih = ImageReader(TITULO_IMG).getSize()
            alto_tc = min(alto_tc, (x_der_libre - HX - 5 * mm - ancho_badge) * ih / iw)
        y_bloque = H - alto + 7.2 * mm     # bloque de 10,6 mm centrado en la franja: rosa arriba, fecha abajo
        xt = _titulo_img(c, HX, y_bloque + (10.6 * mm - alto_tc) / 2, alto_tc)
        _badge(c, xt + 5 * mm, y_bloque + 5 * mm, TITULO)
        c.setFillColor(_hex("#D4D4D8"))
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(xt + 5 * mm + ancho_badge / 2, y_bloque + 0.3 * mm, fecha)
        _pie_pag(c, doc)
        c.restoreState()

    def siguientes(c, doc):
        c.saveState()
        alto = 11 * mm
        c.setFillColor(_hex(OSCURO))
        c.rect(0, H - alto, W, alto, stroke=0, fill=1)
        c.setFillColor(_hex(VERDE))
        c.rect(0, H - alto - 0.6 * mm, W, 0.6 * mm, stroke=0, fill=1)
        # izquierda: TodoCedears, el portfolio y la fecha; derecha: Finanzas para Médicos Argentina con el toro
        xt = _titulo_img(c, MX, H - alto + 3.3 * mm, 3.9 * mm)
        c.setFont("Helvetica", 8.2)
        c.setFillColor(_hex("#D4D4D8"))
        c.drawString(xt + 3 * mm, H - alto + 4 * mm, fecha)      # v1.5.98 (Guille): solo la fecha
        x = W - MX
        if os.path.exists(LOGO):
            c.drawImage(LOGO, x - 7.4 * mm, H - alto + 1.8 * mm, 7.4 * mm, 7.4 * mm, mask="auto")
            x -= 9.5 * mm
        c.setFont("Helvetica-Bold", 8.8)
        c.setFillColor(_hex("#FFFFFF"))
        c.drawRightString(x, H - alto + 4 * mm, NOMBRE)
        _pie_pag(c, doc)
        c.restoreState()

    # v1.5.97 (Guille): «en vez de un hueco enorme porque una torta no entra, aumentar el espaciado en general». Se arma dos veces: la primera mide cuánto
    # sobra al pie de cada hoja; la segunda reparte ese sobrante entre los espacios de esa hoja (los gráficos no se achican y no queda un hueco solo).
    from reportlab.platypus import Flowable

    medida = {"vuelta": 1, "pag_de": {}, "sobra": {}, "extra": {}, "n": 0}

    class Elastico(Flowable):
        def __init__(self, alto, peso=1.0):
            super().__init__()
            medida["n"] += 1
            self.id, self.base, self.peso = medida["n"], alto, peso

        def wrap(self, aw, ah):
            self.width, self.height = aw, self.base + medida["extra"].get(self.id, 0.0)
            return self.width, self.height

        def split(self, aw, ah):
            return []

        def draw(self):
            if medida["vuelta"] == 1:
                medida["pag_de"][self.id] = (self.canv.getPageNumber(), self.peso)

    def E(alto, peso=1.0):
        return Elastico(alto, peso)

    class Documento(BaseDocTemplate):
        def handle_pageEnd(self):
            if medida["vuelta"] == 1 and getattr(self, "frame", None) is not None:
                medida["sobra"][self.page] = max(0.0, self.frame._y - self.frame._y1p)
            super().handle_pageEnd()

    # ---------------- piezas
    def titulo(t, estilo="h"):
        tb = Table([[_barrita(alto=13 if estilo == "h" else 11), Paragraph(html.escape(t), st[estilo])]], colWidths=[9, None])
        tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return tb

    def torta(items, e=1.0):
        """Tarjeta con la torta y su leyenda; e < 1 la achica (para que entre en lo que queda de la página)."""
        medida = 34 * mm * e
        items = [(n, v, c) for n, v, c in items if v > 0]      # llegan redondeados por tortas() (los mismos números que el texto)
        tot = sum(v for _, v, _ in items) or 1
        ley_s, leyv_s = st["ley"], st["leyv"]

        def punto(c):
            from reportlab.graphics.shapes import Circle, Drawing
            d = Drawing(9, 9)
            d.add(Circle(4, 4, 3.4, fillColor=_hex(c), strokeColor=None))
            return d

        filas = [[punto(c), Paragraph(html.escape(n), ley_s), Paragraph(pct_txt(v / tot * 100), leyv_s)] for n, v, c in items]
        if not filas:
            filas = [["", Paragraph("Sin inversiones cargadas en estos grupos.", ley_s), ""]]
        ley_w = ancho - 34 * mm - 26 * mm      # la leyenda queda siempre en el mismo lugar aunque la torta se achique
        ley = Table(filas, colWidths=[13, ley_w - 20 * mm - 13, 20 * mm])
        ley.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hex(FONDO_SUAVE)), ("LINEBELOW", (0, 0), (-1, -1), 2.2 * e, _hex("#FFFFFF")),
                                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                                 ("RIGHTPADDING", (0, 0), (0, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 2.6 * e), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8 * e)]))
        fila = Table([[_pie([(v, c) for _, v, c in items], medida), ley]], colWidths=[34 * mm + 8 * mm, None])
        fila.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (0, 0), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        return _caja(fila, ancho, pad=9 * max(e, .7))

    def apilar(piezas):
        tb = Table([[x] for x in piezas], colWidths=[ancho])
        tb.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return tb

    def nota(x, w):
        t = re.sub(r"^__(.*)__$", r"\1", x.strip())
        t = re.sub(r"^(Nota(?: \d+)?:)", r"<b>\1</b>", _md(t), count=1)
        return _caja(Paragraph(t, st["nota"]), w, fondo=FONDO_SUAVE, pad=7)

    def tarjetas(lst, w):
        celdas = []
        cw = (w - 4 * mm) / 2
        for x in lst:
            k, t = tarjeta(x)
            col = CV.COL_CLASE.get(k, "#111827")
            txt = _md(t).replace("<b>", f'<font color="{col}"><b>', 1).replace("</b>", "</b></font>", 1)
            celdas.append(txt)
        celdas = _iguales(lambda t_, ex: _caja(Paragraph(t_, st["pc"]), cw, fondo=FONDO_SUAVE, pad=7, extra=ex), celdas, cw)      # v1.5.96: todas del mismo tamaño
        filas = [celdas[i:i + 2] + ([""] if len(celdas[i:i + 2]) == 1 else []) for i in range(0, len(celdas), 2)]
        tb = Table(filas, colWidths=[cw + 2 * mm, cw + 2 * mm])
        tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, -1), 2 * mm),
                                ("RIGHTPADDING", (1, 0), (1, -1), 0), ("LEFTPADDING", (1, 0), (1, -1), 2 * mm), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 4 * mm)]))
        return tb

    def cuerpo(frases, w=ancho, estilo="p", elastico=True):
        esp = E if elastico else (lambda a, p=1.0: Spacer(1, a))      # dentro de las tarjetas, espacios fijos
        out, i = [], 0
        frases = list(frases)
        while i < len(frases):
            x = frases[i]
            if tarjeta(x):
                j = i
                while j < len(frases) and tarjeta(frases[j]):
                    j += 1
                out += [tarjetas(frases[i:j], w)]
                i = j
                continue
            if re.match(r"__Nota(?: \d+)?:", x.strip()):
                out += [nota(x, w), esp(10)]
            elif x.startswith("- "):
                out += [Paragraph(f"•&nbsp;&nbsp;{_md(x[2:])}", st[estilo]), esp(4, .5)]
            else:
                out += [Paragraph(_md(x), st[estilo]), esp(8)]
            i += 1
        return out

    def seccion(t, items_torta, resto, leyenda=""):
        """Título + torta juntos (no se separan ni se achican); el aire que sobra en la hoja se reparte entre los espacios (v1.5.97).
        leyenda: aclaración chica debajo del gráfico (v1.5.98: «Porcentajes sobre lo invertido…»)."""
        if items_torta:
            ley = [Spacer(1, 4), Paragraph(html.escape(leyenda), st["leyenda"])] if leyenda else []
            return [E(16), KeepTogether([titulo(t), E(10, .5), torta(items_torta)] + ley), E(12), *resto]
        return [E(16), KeepTogether([titulo(t), E(10, .5)] + resto[:1]), *resto[1:]]

    def armar():
        sec = dict(devolucion(res, edad, perfil, nombre))
        tor = tortas(res)
        el = [NextPageTemplate("resto")]
        # saludo, intro y objetivo
        s1, s2 = saludo(nombre, edad, perfil)
        el += [Paragraph(html.escape(s1), st["hola"]), E(9, .6), Paragraph(html.escape(s2 + " " + AVISO_INICIO), st["intro"]), E(14)]
        obj = sec.get("Objetivo como inversor", [])
        if obj:
            t_obj = _md(" ".join(obj)).replace("<b>Objetivo:</b>", f'<font color="{VERDE_OSC}"><b>Objetivo:</b></font>', 1)
            fila = Table([[_icono_ok(), Paragraph(t_obj, st["p"])]], colWidths=[10 * mm, None])
            fila.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0)]))
            el += [_caja(fila, ancho, fondo=VERDE_FONDO, borde="#A7E3BC", pad=9)]
        # estructura
        el += seccion("Estructura de tu Cartera", [(n, v, CV.COL_CLASE[k]) for k, n, v in tor["clases"]], cuerpo(sec["Estructura de tu cartera"]), leyenda_estructura(res))
        # geografía
        el += seccion("Diversificación Geográfica", [(n, v, CV.COL_GEO[k]) for k, n, v in tor["geo"]] if tor["geo"] else None, cuerpo(sec["Diversificación geográfica"]))
        # sectores
        c1 = [(n, v, CV.COL_SUP[k]) for k, n, v in tor["super"]] if tor["super"] else None
        resto = cuerpo(sec["Diversificación sectorial"])
        if tor["gics"]:
            _g = [(n, v, CV.COL_GICS[i % len(CV.COL_GICS)]) for i, (_, n, v) in enumerate(tor["gics"])]
            resto += [E(4), torta(_g), E(12)]
        resto += cuerpo(sec.get("Diversificación sectorial (detalle GICS)", []))
        el += seccion("Diversificación Sectorial", c1, resto)

        # liquidez y beta, lado a lado y del mismo alto (v1.5.96: el valor del beta con el mismo estilo que el de la liquidez)
        def tarjeta_sec(dato, extra=0):
            t, valor, frases, w = dato
            cab = Table([[titulo(t, "h2"), Paragraph(valor, st["badge"]) if valor else ""]], colWidths=[w - 2 * 8 - 14 * mm, 14 * mm])
            sty = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]
            if valor:
                sty += [("BACKGROUND", (1, 0), (1, 0), _hex("#F1F5F9")), ("ROUNDEDCORNERS", [3] * 4)]
            cab.setStyle(TableStyle(sty))
            return _caja([cab, Spacer(1, 8)] + cuerpo(frases, w - 16, "pc", elastico=False), w, pad=8, extra=extra)

        liq_v = pct_txt(res["peso"].get("efectivo", 0.0))
        b = res.get("beta")
        beta_v = f"{b['valor']:.2f}".replace(".", ",") if (b and TIT_BETA in sec) else ""
        if TIT_BETA in sec:
            w2 = (ancho - 5 * mm) / 2
            ca, cb = _iguales(tarjeta_sec, [("Liquidez", liq_v, sec["Liquidez"], w2), (TIT_BETA, beta_v, sec[TIT_BETA], w2)], w2)
            lado = Table([[ca, cb]], colWidths=[w2 + 2.5 * mm, w2 + 2.5 * mm])
            lado.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 2.5 * mm),
                                      ("LEFTPADDING", (1, 0), (1, 0), 2.5 * mm), ("RIGHTPADDING", (1, 0), (1, 0), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            el += [E(16), lado]
        else:
            el += [E(16), tarjeta_sec(("Liquidez", liq_v, sec["Liquidez"], ancho))]

        comp = comparar(previa, res) if previa else []
        if comp:
            el += seccion("Comparación con tu evaluación anterior", None, cuerpo(comp))

        # conclusiones
        fr = sec["Conclusiones finales"]
        items, intro = [], []
        for x in fr:
            m = re.match(r"^([0-9]+)[.] (.*)$", x)
            if m:
                txt = m.group(2)
                if " **Por qué:** " in txt:
                    a_, b_ = txt.split(" **Por qué:** ", 1)
                    txt_h = f'<b>{_md(a_)}</b> <font color="{VERDE_OSC}"><b>Por qué:</b></font> {_md(b_)}'
                else:
                    txt_h = _md(txt)
                fila = Table([[_circulo(m.group(1)), Paragraph(txt_h, st["pc"])]], colWidths=[7 * mm, None])
                fila.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                items += [_caja(fila, ancho, pad=7), E(6, .6)]
            elif x.startswith("##"):
                intro += [Paragraph(_md(x.lstrip("#")), st["p"]), E(9)]      # v1.5.96 (Guille): sin negrita
            else:
                intro += cuerpo([x])
        d1, d2 = despedida(nombre)          # v1.5.98 (Guille): «Abrazo grande.» como el texto de al lado, en negrita (no verde)
        cierre = Table([[Paragraph(html.escape(d1), st["pc"]), Paragraph(f'<b>{html.escape(d2)}</b>', ParagraphStyle("d2", parent=st["pc"], alignment=2))]],
                       colWidths=[ancho - 30 * mm, 30 * mm])
        cierre.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        el += [E(16), KeepTogether([titulo("Conclusiones Finales"), E(10, .5)] + intro + items[:2])] + items[2:]      # la frase que abre la lista no queda sola al pie
        el += [E(6), KeepTogether([HRFlowable(width="100%", thickness=0.6, color=_hex(BORDE), spaceAfter=7), cierre, Spacer(1, 9),
               _caja(Paragraph(f"<b>Aviso Legal:</b> {html.escape(AVISO_CARTERA[0])}", st["aviso"]), ancho, fondo="#F1F5F9", borde="#F1F5F9", pad=7)])]      # el aviso no queda solo en una página
        return el

    def construir(destino):
        doc = Documento(destino, pagesize=A4, leftMargin=MX, rightMargin=MX, topMargin=34 * mm, bottomMargin=19 * mm, title=f"{TITULO} - {NOMBRE}", author=NOMBRE,
                              subject=resumen_para_pdf(res, edad, perfil, (hoy or datetime.date.today()).isoformat()))
        f1 = Frame(MX, 19 * mm, ancho, H - 34 * mm - 19 * mm, id="f1", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        f2 = Frame(MX, 19 * mm, ancho, H - 18 * mm - 19 * mm, id="f2", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate(id="primera", frames=[f1], onPage=primera), PageTemplate(id="resto", frames=[f2], onPage=siguientes)])
        medida["n"] = 0
        doc.build(armar())

    construir(io.BytesIO())          # 1ª vuelta: medir el sobrante de cada hoja
    if medida["pag_de"]:
        ultima = max(pg for pg, _ in medida["pag_de"].values())
        pesos = {}
        for pg, peso in medida["pag_de"].values():
            pesos[pg] = pesos.get(pg, 0.0) + peso
        for k, (pg, peso) in medida["pag_de"].items():
            sobra = medida["sobra"].get(pg, 0.0) - 1.5          # un poquito de margen para que nada cambie de hoja
            if pg != ultima and sobra > 0 and pesos.get(pg):
                medida["extra"][k] = min(sobra * peso / pesos[pg], ESPACIO_MAX_EXTRA)
    medida["vuelta"] = 2
    construir(buf)                   # 2ª vuelta: con el aire repartido
    return buf.getvalue()


def html_informe(res, edad, perfil, aviso="", hoy=None, nombre="", previa=None):
    """Mismo informe, con la misma información que la app, como página HTML con el membrete (para imprimir como PDF si no hubiera reportlab)."""
    import base64
    from ui import cartera_visual as CV
    logo = ""
    if os.path.exists(LOGO):
        logo = '<img src="data:image/png;base64,' + base64.b64encode(open(LOGO, "rb").read()).decode() + '" width="56" height="56" alt="">'
    return ("<!doctype html><html lang='es'><head><meta charset='utf-8'><title>" + html.escape(TITULO) + "</title><style>"
            "body{font-family:Arial,Helvetica,sans-serif;color:#1f2937;max-width:820px;margin:24px auto;padding:0 16px;font-size:14px;line-height:1.5}"
            ".mb{display:flex;align-items:center;gap:14px;border-bottom:3px solid #15803d;padding-bottom:8px;margin-bottom:14px}.mb b{font-size:20px}.mb small{display:block;color:#64748b}"
            + CV.CSS + "</style></head><body>"
            f"<div class='mb'><div><span style='background:#e8668f;color:#fff;font-weight:700;border-radius:6px;padding:3px 10px'>{html.escape(TITULO)}</span><br><b style='color:#64748b'>{_fecha(hoy)}</b></div><div style='margin-left:auto;text-align:right'><b>{html.escape(NOMBRE)}</b><small>{html.escape(AUTORES)}</small></div>{logo}</div>"
            + CV.visual_html(res, edad, perfil, nombre, _fecha(hoy), previa)
            + "</body></html>").encode("utf-8")
