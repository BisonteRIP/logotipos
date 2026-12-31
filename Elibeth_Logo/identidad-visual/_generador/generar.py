#!/usr/bin/env python3
"""Genera la identidad visual completa. Requiere fontTools, uharfbuzz y rsvg-convert."""
import base64, io, json, pathlib, subprocess
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path

GEN = pathlib.Path(__file__).parent
OUT = GEN.parent

# ---------- datos de contacto (editar aquí) ----------
NOMBRE = "Elibeth Villalobos"
CARGO = "Odontóloga"
INSTAGRAM = "@od.elibethvillalobos"
TELEFONO = "+58 412 853 0414"
CORREO = "info@odelibethvillalobos.com"
WEB = "www.odelibethvillalobos.com"
# de referencia, para los sellos: reemplazar por los reales
CEDULA = "V-00.000.000"
COV = "00000"
MPPS = "00000"
CONTACTO = [("instagram", INSTAGRAM), ("telefono", TELEFONO), ("correo", CORREO), ("web", WEB)]

# ---------- color ----------
ROSA, PROFUNDO, PASTEL, NUBE, TINTA, BLANCO, NEGRO = "#D07887", "#853246", "#F5B3C2", "#FCEBEE", "#33262A", "#FFFFFF", "#000000"

def lum(c):
    v = [int(c[i:i+2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]

def contraste(a, b):
    x, y = sorted([lum(a), lum(b)], reverse=True)
    return (x + .05) / (y + .05)

# ---------- isotipo original, normalizado a alto 1000 ----------
_ds = (GEN / "isotipo-trazados.txt").read_text().strip().split("\n")
_bp = BoundsPen(None)
for d in _ds: parse_path(d, _bp)
_x0, _y0, _x1, _y1 = _bp.bounds
_k = 1000 / (_y1 - _y0)
_pen = SVGPathPen(None, lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
for d in _ds: parse_path(d, TransformPen(_pen, (_k, 0, 0, _k, -_x0 * _k, -_y0 * _k)))
SYM, SYM_W = _pen.getCommands(), (_x1 - _x0) * _k

def simbolo(x, y, h, color, grosor=0, opacidad=1):
    """grosor engorda el trazo (unidades sobre alto 1000) para tamaños pequeños."""
    s = f' stroke="{color}" stroke-width="{grosor}" stroke-linejoin="round" stroke-linecap="round"' if grosor else ""
    o = f' opacity="{opacidad}"' if opacidad != 1 else ""
    return f'<path transform="translate({x:.2f} {y:.2f}) scale({h/1000:.5f})" fill="{color}"{s}{o} d="{SYM}"/>'

def sym_w(h): return SYM_W * h / 1000

# ---------- QR e iconos originales (vectoriales) ----------
_EXTRA = json.loads((GEN / "qr-iconos.json").read_text())

def grafico(nombre, x, y, lado, color):
    g = _EXTRA[nombre]; x0, y0, x1, y1 = g["box"]
    k = lado / max(x1 - x0, y1 - y0)
    b = f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f}) translate({-x0} {-y0})">'
    for d, stroke, tr, eo in g["paths"]:
        t = f' transform="{tr}"' if tr else ""
        a = f'fill="none" stroke="{color}" stroke-width="1"' if stroke else f'fill="{color}" fill-rule="{"evenodd" if eo else "nonzero"}"'
        b += f'<path {a}{t} d="{d}"/>'
    return b + "</g>"

# ---------- texto convertido a trazados ----------
def _font(name):
    data = (GEN / f"fuentes/{name}.ttf").read_bytes()
    return TTFont(io.BytesIO(data)), hb.Font(hb.Face(data))

FONTS = {"r": _font("ABeeZee-Regular"), "i": _font("ABeeZee-Italic")}

def texto(s, size, color, x=0, y=0, track=0, anchor="start", face="r"):
    f, h = FONTS[face]
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    hb.shape(h, buf, {"liga": not track})
    sc = size / f["head"].unitsPerEm
    glyphs, order = f.getGlyphSet(), f.getGlyphOrder()
    w = sum(p.x_advance * sc + track * size for p in buf.glyph_positions) - track * size
    cx = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
    pen = SVGPathPen(glyphs, lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        assert info.codepoint, f"falta un carácter en: {s}"
        glyphs[order[info.codepoint]].draw(TransformPen(pen, (sc, 0, 0, -sc, cx + pos.x_offset * sc, y - pos.y_offset * sc)))
        cx += pos.x_advance * sc + track * size
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'

def ancho(s, size, track=0):
    f, h = FONTS["r"]
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(h, buf, {"liga": not track})
    return sum(p.x_advance for p in buf.glyph_positions) * size / f["head"].unitsPerEm + track * size * (len(buf.glyph_positions) - 1)

def parrafo(s, x, y, w, size, color, interlinea=1.38, sangria=0):
    """Párrafo justificado. Devuelve (svg, y siguiente)."""
    lineas, actual = [], []
    for p in s.split():
        disp = w - (sangria if lineas else 0)
        if actual and ancho(" ".join(actual + [p]), size) > disp:
            lineas.append(actual); actual = [p]
        else:
            actual.append(p)
    lineas.append(actual)
    b = ""
    for i, ln in enumerate(lineas):
        ind = sangria if i else 0
        if i == len(lineas) - 1:
            b += texto(" ".join(ln), size, color, x + ind, y)
        else:
            hueco = (w - ind - sum(ancho(p, size) for p in ln)) / max(len(ln) - 1, 1)
            cx = x + ind
            for p in ln:
                b += texto(p, size, color, cx, y); cx += ancho(p, size) + hueco
        y += size * interlinea
    return b, y

def rect(x, y, w, h, fill, r=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'

def linea(x1, y1, x2, color=TINTA, g=.7):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y1}" stroke="{color}" stroke-width="{g}"/>'

def svg(w, h, body, unidad="", titulo=f"Od. {NOMBRE}"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.2f} {h:.2f}" width="{w:.2f}{unidad}" height="{h:.2f}{unidad}">'
            f'<title>{titulo}</title>{body}</svg>\n')

def escribir(rel, contenido):
    p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(contenido); return p

def convertir(src, dst, *args):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", *args, "-o", str(dst), *[str(s) for s in (src if isinstance(src, list) else [src])]], check=True)

# ================= LOGOS =================
def logo_principal(c):
    """El logo original: símbolo arriba, 'Od. Elibeth Villalobos' debajo."""
    n = f"Od. {NOMBRE}"; w = ancho(n, 100); sh = 640
    return simbolo(w / 2 - sym_w(sh) * .5, 0, sh, c) + texto(n, 100, c, w / 2, 776, anchor="middle"), w, 800

def logo_horizontal(c, c2=None):
    c2 = c2 or c; h = 260; x = sym_w(h) + 52
    b = simbolo(0, 0, h, c) + texto(NOMBRE, 110, c, x, 138) + texto(CARGO, 66, c2, x + 2, 224)
    return b, x + ancho(NOMBRE, 110), h

def logo_simbolo(c, grosor=0):
    return simbolo(0, 0, 1000, c, grosor), SYM_W, 1000

def colocar(lock, cx, cy, w=None, h=None):
    body, lw, lh = lock
    k = min(w / lw if w else 9e9, h / lh if h else 9e9)
    return f'<g transform="translate({cx-lw*k/2:.3f} {cy-lh*k/2:.3f}) scale({k:.6f})">{body}</g>'

def logos():
    colores = {"rosa": ROSA, "profundo": PROFUNDO, "blanco": BLANCO, "negro": NEGRO}
    tipos = {"principal": logo_principal, "horizontal": logo_horizontal, "simbolo": logo_simbolo,
             "simbolo-pequeno": lambda c: logo_simbolo(c, 24)}
    for tn, fn in tipos.items():
        for cn, c in colores.items():
            body, w, h = fn(c); pad = h * .12
            p = escribir(f"01-logos/svg/{tn}-{cn}.svg", svg(w + 2 * pad, h + 2 * pad, f'<g transform="translate({pad:.2f} {pad:.2f})">{body}</g>'))
            convertir(p, OUT / f"01-logos/png/{tn}-{cn}.png", "-w", "1200" if tn.startswith("simbolo") else "2400")
            convertir(p, OUT / f"01-logos/pdf/{tn}-{cn}.pdf", "-f", "pdf")

# ================= PAPELERÍA =================
B = 8.504  # sangrado de 3 mm en puntos
RADIO = 11.34  # esquinas redondeadas de 4 mm
TARJETAS = [("tarjeta-presentacion-frente", "tarjeta_frente"), ("tarjeta-presentacion-dorso", "tarjeta_dorso"), ("tarjeta-de-cita", "cita")]

def redondeadas():
    """Vista con esquinas redondeadas (PNG) y línea de troquel para la imprenta."""
    for nombre, fn in TARJETAS:
        body, w, h = globals()[fn]()
        b = f'<clipPath id="r"><rect width="{w}" height="{h}" rx="{RADIO}"/></clipPath><g clip-path="url(#r)">{body}</g>'
        p = escribir(f"02-papeleria/svg/{nombre}-redondeada.svg", svg(w, h, b))
        convertir(p, OUT / f"02-papeleria/vista/{nombre}.png", "-w", "1800")
    w, h = 255.12, 141.73
    corte = f'<rect x="{B}" y="{B}" width="{w}" height="{h}" rx="{RADIO}" fill="none" stroke="#FF00FF" stroke-width=".25"/>'
    p = escribir("02-papeleria/svg/troquel-esquinas.svg", svg(w + 2 * B, h + 2 * B, corte, "pt"))
    convertir(p, OUT / "02-papeleria/troquel-esquinas.pdf", "-f", "pdf")

def tarjeta_frente():
    W, H = 255.12, 141.73
    b = rect(-B, -B, W + 2 * B, H + 2 * B, NUBE)
    b += simbolo(W - 72, 8, 128, ROSA, opacidad=.22)
    b += texto(NOMBRE, 17, PROFUNDO, 16, 32) + texto(CARGO, 10, PROFUNDO, 16.5, 46)
    b += grafico("qr", 18, 74, 48, TINTA)
    for i, (ic, t) in enumerate(CONTACTO):
        y = 84 + i * 13
        b += grafico(ic, 80, y - 7, 8, PROFUNDO) + texto(t, 7.6, TINTA, 93, y)
    return b, W, H

def tarjeta_dorso():
    W, H = 255.12, 141.73
    b = rect(-B, -B, W + 2 * B, H + 2 * B, PASTEL)
    b += colocar(logo_principal(PROFUNDO), W / 2, H / 2, w=170, h=106)
    return b, W, H

def cita():
    W, H = 255.12, 141.73
    b = rect(-B, -B, W + 2 * B, H + 2 * B, BLANCO) + rect(-B, -B, W + 2 * B, 46 + B, NUBE)
    b += colocar(logo_horizontal(PROFUNDO), W / 2, 23, w=160, h=32)
    b += texto("Tu próxima cita", 11, PROFUNDO, 18, 66)
    for i, campo in enumerate(["Paciente", "Fecha", "Hora"]):
        y = 85 + i * 16
        b += texto(campo, 8, TINTA, 18, y) + linea(58, y + 1, W - 18, TINTA, .5)
    b += texto(f"Si necesitas reprogramar, escríbenos: {TELEFONO}", 7, TINTA, W / 2, 133, anchor="middle")
    return b, W, H

def curva(w, h, alto=62):
    return f'<path fill="{PASTEL}" d="M {w*.38} {h} C {w*.66} {h-alto*.22} {w*.86} {h-alto*.55} {w} {h-alto} L {w} {h} Z"/>'

def cabecera(x, y, w):
    """QR y contactos a la izquierda, logo a la derecha (misma disposición original)."""
    b = grafico("qr", x, y, 52, TINTA)
    for i, (ic, t) in enumerate(CONTACTO):
        yy = y + 10 + i * 13.4
        b += grafico(ic, x + 61, yy - 7, 8, PROFUNDO) + texto(t, 7.8, TINTA, x + 73, yy)
    lw = w * .42
    return b + colocar(logo_horizontal(PROFUNDO), x + w - lw / 2, y + 26, w=lw, h=58)

def membrete(marca=True):
    W, H = 612, 792
    b = rect(0, 0, W, H, BLANCO) + curva(W, H, 90)
    if marca: b += simbolo(W / 2 - sym_w(330) / 2, 250, 330, ROSA, opacidad=.07)
    return b + cabecera(48, 34, 516) + linea(48, 100, 564, PASTEL, 1.2)

def recipe_media():
    """Media carta vertical: 396 x 612."""
    W, H = 396, 612
    b = rect(0, 0, W, H, BLANCO) + curva(W, H, 56)
    b += simbolo(W / 2 - sym_w(210) / 2, 230, 210, ROSA, opacidad=.08)
    b += colocar(logo_horizontal(PROFUNDO), W / 2, 50, w=260, h=52) + linea(30, 88, W - 30, PASTEL, 1.2)
    b += texto("Paciente:", 10, TINTA, 30, 114) + linea(80, 115, W - 30)
    b += texto("C.I.:", 10, TINTA, 30, 136) + linea(56, 137, 214) + texto("Fecha:", 10, TINTA, 232, 136) + linea(270, 137, W - 30)
    b += texto("Récipe", 16, PROFUNDO, 30, 172)
    b += linea(128, 508, 268) + texto("Firma y sello", 9, TINTA, W / 2, 521, anchor="middle")
    b += grafico("qr", 30, 538, 50, TINTA)
    for i, (ic, t) in enumerate(CONTACTO):
        y = 546 + i * 12.6
        b += grafico(ic, 89, y - 6.5, 7.5, PROFUNDO) + texto(t, 7.4, TINTA, 101, y)
    return b

def recipe_hoja():
    """Dos récipes por hoja carta, girados como en el original."""
    W, H = 612, 792
    b = "".join(f'<g transform="translate(612 {i*396}) rotate(90)">{recipe_media()}</g>' for i in range(2))
    return b + f'<line x1="0" y1="396" x2="612" y2="396" stroke="#999" stroke-width=".5" stroke-dasharray="4 4"/>', W, H

CLAUSULAS = [
    "He sido informado(a) y comprendo la necesidad de ser atendido(a) por el odontólogo tratante.",
    "He sido informado(a) y comprendo las opciones de tratamiento presentadas para mi condición particular, explicándoseme en forma detallada en qué consisten y cómo se llevarán a cabo dichos procedimientos.",
    "Acepto la realización de cualquier prueba diagnóstica necesaria para el tratamiento quirúrgico, incluyendo la realización de placas radiográficas y exámenes o interconsultas con cualquier otro servicio médico u odontológico en general; cualquier método que sea propuesto en orden a las exigencias de los trabajos presentados a las diversas sociedades científicas.",
    "He sido informado(a) y comprendo la necesidad de realizar, si es preciso, tratamiento de carácter médico-quirúrgico, incluyendo el uso de anestesia local, general o sedación, siempre y cuando sea necesario y bajo criterio del especialista.",
    "He sido informado(a) y comprendo las eventualidades que se pueden esperar, así como los riesgos y posibles complicaciones de los procedimientos a realizar en mi caso.",
    "Autorizo al tratante, si surgiere cualquier situación inesperada o sobrevenida del tratamiento, para realizar cualquier procedimiento o para la corrección de los proyectados que a su juicio sea oportuno para su resolución.",
    "Autorizo al tratante y a su equipo de trabajo para obtener fotografías, videos y/o registros gráficos, bajo los principios bioéticos, durante las diferentes fases del tratamiento, para difundir resultados o iconografías en revistas médicas u odontológicas y en ámbitos científicos.",
    "Declaro que he sido informado(a) de que para la realización del tratamiento es imprescindible mi colaboración con una buena higiene bucal, escrupulosa, y con visitas periódicas para mi control clínico y radiográfico, y de que su omisión puede provocar resultados distintos a los esperados.",
    "Entiendo que la información referida a mi persona queda bajo estricta confidencialidad.",
    "Acepto ser referido(a) a otro odontólogo o servicio odontológico en caso de ruptura de la relación odontólogo-paciente, por diversas razones. Doy mi consentimiento al tratante, al tutor especialista y al equipo de ayudantes para realizar el tratamiento odontológico, que es de mi propio interés, a partir del día ____________.",
]

def consentimiento():
    W, H = 612, 792
    b = membrete()
    b += texto("Consentimiento informado", 15, PROFUNDO, W / 2, 124, anchor="middle")
    s, y = parrafo("Por medio de la presente, yo, ______________________________, titular de la cédula de identidad N.º ______________, "
                   "declaro y manifiesto, en pleno uso de mis facultades mentales, libre y espontáneamente, lo siguiente:", 48, 146, 516, 9.2, TINTA)
    b += s; y += 5
    for i, c in enumerate(CLAUSULAS, 1):
        b += texto(f"{i}.", 9.2, PROFUNDO, 48, y)
        s, y = parrafo(c, 66, y, 498, 9.2, TINTA); b += s; y += 4.6
    assert y < 672, f"el consentimiento no cabe (y={y})"
    for fila, quien in enumerate(["Paciente", "Paciente"]):
        yy = 692 + fila * 46
        for i, campo in enumerate([quien, "C.I.", "Firma", "Pulgar derecho"]):
            x = 48 + i * 96
            b += linea(x, yy, x + 82) + texto(campo, 8.5, TINTA, x, yy + 12)
    return b, W, H

def guardar_pieza(nombre, pieza, sangrado=0):
    body, w, h = pieza
    W, H = w + 2 * sangrado, h + 2 * sangrado
    p = escribir(f"02-papeleria/svg/{nombre}.svg", svg(W, H, f'<g transform="translate({sangrado} {sangrado})">{body}</g>', "pt"))
    convertir(p, OUT / f"02-papeleria/{nombre}.pdf", "-f", "pdf")

def papeleria():
    guardar_pieza("tarjeta-presentacion-frente", tarjeta_frente(), B)
    guardar_pieza("tarjeta-presentacion-dorso", tarjeta_dorso(), B)
    guardar_pieza("tarjeta-de-cita", cita(), B)
    guardar_pieza("recipe-2-por-hoja", recipe_hoja())
    guardar_pieza("consentimiento-informado", consentimiento())
    guardar_pieza("hoja-membretada", (membrete(), 612, 792))

# ================= REDES =================
def avatar():
    b = rect(0, 0, 1080, 1080, PASTEL) + simbolo(540 - sym_w(640) / 2, 220, 640, PROFUNDO, 16)
    return b, 1080, 1080

def publicacion():
    W, H = 1080, 1350
    b = rect(0, 0, W, H, NUBE) + simbolo(W - 520, 90, 820, ROSA, opacidad=.16)
    b += texto("Tu sonrisa,", 108, PROFUNDO, 90, 640) + texto("en buenas manos.", 108, PROFUNDO, 90, 770)
    b += rect(90, 850, 440, 108, PROFUNDO, 54) + texto("Agenda tu cita", 44, BLANCO, 310, 919, anchor="middle")
    b += linea(90, 1160, W - 90, PASTEL, 3) + colocar(logo_horizontal(PROFUNDO), 340, 1240, w=500, h=100)
    b += texto(TELEFONO, 34, TINTA, W - 90, 1252, anchor="end")
    return b, W, H

def historia():
    W, H = 1080, 1920
    b = rect(0, 0, W, H, PASTEL) + colocar(logo_principal(PROFUNDO), W / 2, 650, w=780)
    b += rect(90, 1280, 900, 340, BLANCO, 36)
    for i, (ic, t) in enumerate(CONTACTO):
        y = 1360 + i * 72
        b += grafico(ic, 150, y - 34, 40, PROFUNDO) + texto(t, 38, TINTA, 220, y)
    return b, W, H

def redes():
    for n, pieza in [("avatar-perfil", avatar()), ("publicacion-4x5", publicacion()), ("historia-contacto", historia())]:
        body, w, h = pieza
        p = escribir(f"03-redes/svg/{n}.svg", svg(w, h, body))
        convertir(p, OUT / f"03-redes/{n}.png")
    body = rect(0, 0, 512, 512, PROFUNDO, 96) + simbolo(256 - sym_w(400) / 2, 56, 400, BLANCO, 34)
    p = escribir("03-redes/svg/favicon.svg", svg(512, 512, body))
    for s in (512, 180, 32):
        convertir(p, OUT / f"03-redes/favicon-{s}.png", "-w", str(s))

# ================= HISTORIAS DESTACADAS =================
# Iconos de línea sobre una cuadrícula de 100 x 100
def _diente(x, y, k):
    return (f'<path transform="translate({x} {y}) scale({k})" d="M50 24 C42 18 30 15 23 22 C15 30 17 44 22 53 C27 63 27 84 35 85 '
            f'C42 86 41 63 50 63 C59 63 58 86 65 85 C73 84 73 63 78 53 C83 44 85 30 77 22 C70 15 58 18 50 24 Z"/>')

DESTACADAS = [
    ("sobre-mi", "Sobre mí", '<circle cx="50" cy="33" r="17"/><path d="M18 85 C18 66 32 57 50 57 C68 57 82 66 82 85"/>'),
    ("servicios", "Servicios", _diente(0, 0, 1)),
    ("pacientes", "Pacientes", '<circle cx="50" cy="50" r="36"/><path d="M31 57 C38 75 62 75 69 57 Z"/><path d="M37 38 v5 M63 38 v5"/>'),
    ("antes-y-despues", "Antes y después", '<path d="M40 14 C43 37 52 46 74 50 C52 54 43 63 40 86 C37 63 28 54 8 50 C28 46 37 37 40 14 Z"/>'
                                           '<path d="M76 12 v22 M65 23 h22 M78 68 v16 M70 76 h16"/>'),
    ("citas", "Citas", '<rect x="16" y="22" width="68" height="62" rx="9"/><path d="M16 40 H84 M34 13 V29 M66 13 V29 M37 61 l9 9 l18 -18"/>'),
    ("ubicacion", "Ubicación", '<path d="M50 88 C36 72 22 58 22 41 C22 25 34 13 50 13 C66 13 78 25 78 41 C78 58 64 72 50 88 Z"/><circle cx="50" cy="41" r="11"/>'),
    ("consejos", "Consejos", '<path d="M50 12 C34 12 24 24 24 39 C24 49 30 54 35 60 C38 64 39 67 39 71 H61 C61 67 62 64 65 60 C70 54 76 49 76 39 C76 24 66 12 50 12 Z"/>'
                             '<path d="M40 80 H60 M44 89 H56"/>'),
    ("preguntas", "Preguntas", '<path d="M50 14 C29 14 14 29 14 48 C14 56 17 62 22 68 L17 85 L35 79 C40 81 45 82 50 82 C71 82 86 67 86 48 C86 29 71 14 50 14 Z"/>'
                               '<path d="M39 39 C39 25 62 25 62 39 C62 48 50 47 50 57 M50 68 v.5"/>'),
]

def icono(forma, cx, cy, lado, color, grosor=4.2):
    return (f'<g transform="translate({cx - lado/2:.2f} {cy - lado/2:.2f}) scale({lado/100:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{grosor}" stroke-linecap="round" stroke-linejoin="round">{forma}</g>')

def destacadas():
    for slug, _, forma in DESTACADAS:
        for estilo, fondo, color in [("pastel", PASTEL, PROFUNDO), ("oscuro", PROFUNDO, NUBE)]:
            b = rect(0, 0, 1080, 1920, fondo) + icono(forma, 540, 960, 500, color)
            p = escribir(f"04-destacadas/svg/{slug}-{estilo}.svg", svg(1080, 1920, b, titulo=slug))
            convertir(p, OUT / f"04-destacadas/{estilo}/{slug}.png")

# ================= SELLOS =================
# Negro puro y medidas reales (en puntos). El símbolo va reforzado para que la tinta no lo pierda.
MM = 72 / 25.4
REGISTRO = f"C.I. {CEDULA} · COV {COV} · MPPS {MPPS}"

def ajustado(s, size, maximo, color, x, y, anchor="middle"):
    return texto(s, min(size, size * maximo / ancho(s, size)), color, x, y, anchor=anchor)

def sim_sello(cx, cy, h, color=NEGRO):
    return simbolo(cx - sym_w(h) / 2, cy - h / 2, h, color, 24)

def texto_arco(s, size, cx, cy, r, arriba=True, track=.08, color=NEGRO):
    """Texto sobre una circunferencia; r es el radio de la línea base."""
    anchos = [ancho(ch, size) + track * size for ch in s]
    a = -(sum(anchos) - track * size) / r / 2
    b = ""
    for ch, w in zip(s, anchos):
        ang = (a + (w - track * size) / 2 / r) * 180 / 3.141592653589793
        if ch != " ":
            g = texto(ch, size, color, 0, -r if arriba else r, anchor="middle")
            b += f'<g transform="translate({cx} {cy}) rotate({ang if arriba else -ang:.3f})">{g}</g>'
        a += w / r
    return b

def circulo(cx, cy, r, g):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{NEGRO}" stroke-width="{g}"/>'

def sello_profesional():
    w, h = 58 * MM, 22 * MM
    b = sim_sello(10 * MM, h / 2, 17 * MM)
    x = 38 * MM; m = 36 * MM
    b += ajustado(f"Od. {NOMBRE}", 10, m, NEGRO, x, 7.5 * MM) + ajustado(CARGO, 8.5, m, NEGRO, x, 11.5 * MM)
    b += ajustado(f"C.I. {CEDULA}", 7, m, NEGRO, x, 15.5 * MM) + ajustado(f"COV {COV} · MPPS {MPPS}", 7, m, NEGRO, x, 19 * MM)
    return b, w, h

def sello_texto():
    w, h = 47 * MM, 18 * MM; x = w / 2; m = 44 * MM
    b = ajustado(f"Od. {NOMBRE}", 10.5, m, NEGRO, x, 5.5 * MM) + ajustado(CARGO, 8.5, m, NEGRO, x, 9.3 * MM)
    b += ajustado(f"C.I. {CEDULA}", 7, m, NEGRO, x, 13 * MM) + ajustado(f"COV {COV} · MPPS {MPPS}", 7, m, NEGRO, x, 16.4 * MM)
    return b, w, h

def sello_redondo():
    d = 40 * MM; c = d / 2
    b = circulo(c, c, c - 1, 1.3) + circulo(c, c, 13 * MM, .7)
    b += texto_arco(f"Od. {NOMBRE}", 8.4, c, c, 15 * MM, True)
    b += texto_arco(CARGO.upper(), 7.6, c, c, 17.2 * MM, False, .2)
    b += "".join(f'<circle cx="{c + s * 15.9 * MM}" cy="{c}" r="1.6" fill="{NEGRO}"/>' for s in (-1, 1))
    b += sim_sello(c, c - .4 * MM, 19 * MM)
    return b, d, d

def sello_logo():
    w, h = 40 * MM, 30 * MM
    b = sim_sello(w / 2, 11.5 * MM, 21 * MM) + ajustado(f"Od. {NOMBRE}", 11, 37 * MM, NEGRO, w / 2, 27.5 * MM)
    return b, w, h

def sello_simbolo():
    d = 25 * MM; c = d / 2
    return circulo(c, c, c - 1, 1.2) + sim_sello(c, c, 18 * MM), d, d

def sello_pagado():
    w, h = 47 * MM, 18 * MM
    b = f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="6" fill="none" stroke="{NEGRO}" stroke-width="1.4"/>'
    b += sim_sello(8.5 * MM, h / 2, 13 * MM) + texto("PAGADO", 17, NEGRO, 30 * MM, 8 * MM, track=.08, anchor="middle")
    b += texto("Fecha:", 7.5, NEGRO, 17 * MM, 14.5 * MM) + linea(28 * MM, 14.7 * MM, 43 * MM, NEGRO, .6)
    return b, w, h

def sello_control():
    w, h = 47 * MM, 18 * MM
    b = sim_sello(7 * MM, h / 2, 13 * MM) + texto("Próximo control", 9.5, NEGRO, 15 * MM, 5.5 * MM)
    for i, campo in enumerate(["Fecha:", "Hora:"]):
        y = (11 + i * 5) * MM
        b += texto(campo, 7.5, NEGRO, 15 * MM, y) + linea(26 * MM, y + .6, 45 * MM, NEGRO, .6)
    return b, w, h

SELLOS = [
    ("profesional-con-logo", "Profesional con logo", "58 × 22 mm", sello_profesional, "Récipes, informes y consentimientos"),
    ("profesional-solo-texto", "Profesional solo texto", "47 × 18 mm", sello_texto, "Firma en espacios pequeños"),
    ("redondo", "Redondo", "40 mm", sello_redondo, "Constancias y documentos"),
    ("logo", "Logo y nombre", "40 × 30 mm", sello_logo, "Bolsas, sobres y empaques"),
    ("simbolo", "Solo símbolo", "25 mm", sello_simbolo, "Sellar sobres y detalles"),
    ("pagado", "Pagado", "47 × 18 mm", sello_pagado, "Recibos y facturas"),
    ("proximo-control", "Próximo control", "47 × 18 mm", sello_control, "Carnet o récipe del paciente"),
]

def sellos():
    for slug, _, _, fn, _ in SELLOS:
        body, w, h = fn()
        p = escribir(f"05-sellos/svg/{slug}.svg", svg(w, h, body, "pt", slug))
        convertir(p, OUT / f"05-sellos/{slug}.pdf", "-f", "pdf")
        convertir(p, OUT / f"05-sellos/png/{slug}.png", "-w", str(round(w / 72 * 1200)))

# ================= MANUAL =================
MW, MH = 1600, 900
_clip = [0]

def pieza_en(pieza, x, y, w, sombra=True, radio=0):
    """Miniatura de una pieza, recortada a su formato final."""
    body, pw, ph = pieza
    k = w / pw; _clip[0] += 1; cid = f"m{_clip[0]}"
    s = rect(x + 5, y + 7, w, ph * k, "#000", radio * k, 'opacity=".09"') if sombra else ""
    return (s + f'<g transform="translate({x} {y}) scale({k:.5f})"><clipPath id="{cid}"><rect width="{pw}" height="{ph}" rx="{radio}"/></clipPath>'
            f'<g clip-path="url(#{cid})">{body}</g></g>')

def pagina(num, titulo, cuerpo, nota=""):
    b = rect(0, 0, MW, MH, BLANCO) + texto(titulo, 44, PROFUNDO, 80, 104) + linea(80, 132, 1520, PASTEL, 2)
    if nota: b += texto(nota, 19, TINTA, 80, 170)
    b += texto(f"Od. {NOMBRE} · Manual de identidad", 15, PROFUNDO, 80, 866) + texto(str(num), 15, PROFUNDO, 1520, 866, anchor="end")
    return b + cuerpo

def manual():
    pags = []
    pags.append(rect(0, 0, MW, MH, PASTEL) + colocar(logo_principal(PROFUNDO), 800, 400, h=540)
                + texto("Manual de identidad visual", 30, PROFUNDO, 800, 800, anchor="middle"))

    c = rect(80, 210, 700, 600, NUBE, 16) + colocar(logo_principal(ROSA), 430, 510, w=520)
    c += texto("Principal (el original)", 18, TINTA, 80, 834)
    c += rect(820, 210, 700, 290, NUBE, 16) + colocar(logo_horizontal(PROFUNDO), 1170, 355, w=560)
    c += texto("Horizontal: papelería y firmas", 18, TINTA, 820, 528)
    c += rect(820, 550, 330, 260, NUBE, 16) + colocar(logo_simbolo(ROSA), 985, 680, h=200)
    c += texto("Símbolo", 18, TINTA, 820, 834)
    c += rect(1190, 550, 330, 260, PROFUNDO, 16) + colocar(logo_simbolo(BLANCO, 24), 1355, 680, h=200)
    c += texto("Símbolo reforzado (pequeño)", 18, TINTA, 1190, 834)
    pags.append(pagina(2, "El logo y sus versiones", c, "El concepto y el dibujo originales no cambian."))

    c = ""
    body, w, h = logo_principal(ROSA)
    k = 440 / h; x = 420 - w * k / 2; y = 290; m = 100 * k
    c += rect(x - m, y - m, w * k + 2 * m, h * k + 2 * m, "none", 0, f'stroke="{PROFUNDO}" stroke-dasharray="7 7"')
    c += rect(x, y, w * k, h * k, "none", 0, f'stroke="{PASTEL}"') + colocar((body, w, h), 420, y + 220, h=440)
    c += texto("Área libre: dejar en cada lado un margen (x) igual al alto del texto del nombre.", 18, TINTA, 80, 828)
    c += texto("x", 24, PROFUNDO, x - m / 2, y + 220, anchor="middle")
    c += texto("Tamaños mínimos", 26, PROFUNDO, 920, 250)
    for i, (lock, et, hh) in enumerate([(logo_principal(PROFUNDO), "Principal · 25 mm de ancho (impreso) · 150 px", 110),
                                        (logo_horizontal(PROFUNDO), "Horizontal · 35 mm de ancho · 200 px", 52),
                                        (logo_simbolo(PROFUNDO, 24), "Símbolo reforzado · menos de 12 mm · 64 px o menos", 52)]):
        yy = 300 + i * 165
        c += colocar(lock, 1040, yy + 55, w=240, h=hh) + texto(et, 17, TINTA, 920, yy + 132)
    c += texto("Para bordar o grabar, usar siempre el símbolo reforzado y hacer una prueba.", 17, TINTA, 920, 828)
    pags.append(pagina(3, "Espacio y tamaño", c))

    c = ""
    for i, (hexa, nom, uso, cmyk) in enumerate([
            (ROSA, "Rosa Elibeth", "Logo y detalles grandes", "C0 M42 Y35 K18"),
            (PROFUNDO, "Rosa profundo", "Títulos y textos en color", "C0 M62 Y47 K48"),
            (PASTEL, "Rosa pastel", "Fondos y curva", "C0 M27 Y21 K4"),
            (NUBE, "Rosa nube", "Fondos suaves", "C0 M7 Y6 K1"),
            (TINTA, "Tinta", "Textos corridos y QR", "C0 M25 Y18 K80")]):
        x = 80 + i * 292
        c += rect(x, 200, 272, 250, hexa, 16, 'stroke="#EEDDE1"')
        c += texto(nom, 24, TINTA, x, 492) + texto(uso, 16, TINTA, x, 520) + texto(f"HEX {hexa}", 16, TINTA, x, 548) + texto(cmyk, 16, TINTA, x, 574)
    c += texto("Contraste: qué combinar y qué no", 26, PROFUNDO, 80, 644)
    for i, (fg, bg) in enumerate([(TINTA, BLANCO), (PROFUNDO, BLANCO), (PROFUNDO, NUBE), (PROFUNDO, PASTEL), (ROSA, PASTEL), (BLANCO, PASTEL)]):
        x = 80 + i * 243; r = contraste(fg, bg)
        v = "Apto para texto" if r >= 4.5 else "No usar"
        c += rect(x, 668, 225, 110, bg, 12, 'stroke="#EEDDE1"') + texto("Texto Aa", 32, fg, x + 112, 735, anchor="middle")
        c += texto(f"{r:.1f}:1 · {v}", 17, TINTA if r >= 4.5 else "#A3182B", x, 806)
    pags.append(pagina(4, "Color", c, "Los valores CMYK son una conversión de partida: pedir prueba de color a la imprenta."))

    c = texto("ABeeZee", 120, PROFUNDO, 80, 340) + texto("La letra del logo original, ahora también en toda la papelería.", 22, TINTA, 80, 396)
    c += texto("ABCDEFGHIJKLMNÑOPQRSTUVWXYZ", 44, TINTA, 80, 490) + texto("abcdefghijklmnñopqrstuvwxyz áéíóú", 44, TINTA, 80, 550)
    c += texto("0123456789 @ + . , : ¿? ¡!", 44, TINTA, 80, 610)
    for i, (t, s, col) in enumerate([("Título · 24 a 32 pt", 34, PROFUNDO), ("Subtítulo · 14 a 16 pt", 24, PROFUNDO),
                                      ("Texto · 9 a 11 pt en impresos", 19, TINTA), ("Datos · mínimo 7 pt", 15, TINTA)]):
        c += texto(t, s, col, 1020, 320 + i * 80)
    c += texto("Licencia libre (SIL OFL). Instalar desde _generador/fuentes.", 17, TINTA, 80, 700)
    pags.append(pagina(5, "Tipografía", c))

    c = ""
    base = colocar(logo_principal(ROSA), 0, 0, w=270)
    malos = [("No deformar", f'<g transform="scale(1.3 .7)">{base}</g>'), ("No inclinar ni girar", f'<g transform="rotate(-18)">{base}</g>'),
             ("No cambiar de color", colocar(logo_principal("#2A7AB8"), 0, 0, w=270)),
             ("No separar ni reordenar", colocar(logo_simbolo(ROSA), -80, 30, h=110) + texto(f"Od. {NOMBRE}", 21, ROSA, 30, -60, anchor="middle")),
             ("No usar sin contraste", rect(-190, -140, 380, 280, PASTEL, 12) + colocar(logo_principal(BLANCO), 0, 0, w=270)),
             ("No poner sobre fondos recargados", "".join(rect(-190 + i * 38, -140, 19, 280, PROFUNDO) for i in range(10)) + base)]
    for i, (t, g) in enumerate(malos):
        x = 300 + (i % 3) * 500; y = 330 + (i // 3) * 340
        c += f'<g transform="translate({x} {y})">{g}</g>' + texto("×  " + t, 19, "#A3182B", x, y + 168, anchor="middle")
    pags.append(pagina(6, "Usos incorrectos", c))

    c = pieza_en(tarjeta_frente(), 80, 190, 440, radio=RADIO) + pieza_en(tarjeta_dorso(), 80, 460, 440, radio=RADIO) + texto("Tarjeta de presentación · 9 × 5 cm · esquinas de 4 mm", 18, TINTA, 80, 760)
    c += pieza_en(cita(), 580, 190, 440, radio=RADIO) + texto("Tarjeta de cita · 9 × 5 cm", 18, TINTA, 580, 466)
    c += pieza_en((recipe_media(), 396, 612), 1100, 190, 390) + texto("Récipe · media carta", 18, TINTA, 1100, 826)
    pags.append(pagina(7, "Papelería", c))

    c = pieza_en(consentimiento(), 280, 170, 505) + pieza_en((membrete(), 612, 792), 850, 170, 505)
    pags.append(pagina(8, "Documentos · carta", c))

    a = avatar()
    c = f'<clipPath id="av"><circle cx="250" cy="420" r="170"/></clipPath><g clip-path="url(#av)">{pieza_en(a, 80, 250, 340, False)}</g>'
    c += texto("Foto de perfil", 18, TINTA, 250, 640, anchor="middle")
    c += pieza_en(publicacion(), 530, 190, 500) + texto("Publicación 4:5", 18, TINTA, 530, 836)
    c += pieza_en(historia(), 1120, 190, 355) + texto("Historia 9:16", 18, TINTA, 1120, 836)
    pags.append(pagina(9, "Redes sociales", c))

    c = ""
    for fila, (fondo, color, et) in enumerate([(PASTEL, PROFUNDO, "Versión pastel (recomendada)"), (PROFUNDO, NUBE, "Versión oscura")]):
        y = 310 + fila * 310
        c += texto(et, 24, PROFUNDO, 80, y - 108)
        for i, (_, nombre, forma) in enumerate(DESTACADAS):
            x = 160 + i * 183
            c += f'<circle cx="{x}" cy="{y}" r="78" fill="none" stroke="{PASTEL}" stroke-width="2.5"/><circle cx="{x}" cy="{y}" r="70" fill="{fondo}"/>'
            c += icono(forma, x, y, 78, color) + texto(nombre, 17, TINTA, x, y + 112, anchor="middle")
    pags.append(pagina(10, "Historias destacadas", c, "Usar una sola versión en el perfil. El nombre se escribe en Instagram, no en la portada."))

    c = ""
    pos = [(230, 330), (620, 330), (1010, 330), (1370, 330), (230, 640), (620, 640), (1010, 640)]
    for (_, nombre, medida, fn, uso), (x, y) in zip(SELLOS, pos):
        body, w, h = fn(); k = 1.75
        c += f'<g transform="translate({x - w*k/2:.2f} {y - h*k/2:.2f}) scale({k})">{body}</g>'
        c += texto(f"{nombre} · {medida}", 19, PROFUNDO, x, y + 128, anchor="middle") + texto(uso, 15, TINTA, x, y + 154, anchor="middle")
    pags.append(pagina(11, "Sellos", c, "A una sola tinta. Cédula y números de registro son de referencia."))

    fotos = [("tarjetas", "Tarjetas"), ("recipe", "Récipe"), ("uniforme", "Uniforme bordado"),
             ("recepcion", "Letrero de recepción"), ("empaque", "Kit para pacientes"), ("instagram", "Perfil de Instagram")]
    for n, grupo in enumerate([fotos[:3], fotos[3:]]):
        c = ""
        for i, (slug, et) in enumerate(grupo):
            rutas_foto = sorted((OUT / "06-maquetas").glob(f"{slug}.*"), key=lambda r: r.stat().st_mtime)
            if not rutas_foto: continue
            f = rutas_foto[-1]; tipo = "png" if f.suffix == ".png" else "jpeg"
            x = 80 + i * 490
            c += (f'<image x="{x}" y="200" width="460" height="580" preserveAspectRatio="xMidYMid meet" '
                  f'href="data:image/{tipo};base64,{base64.b64encode(f.read_bytes()).decode()}"/>')
            c += texto(et, 20, TINTA, x + 230, 815, anchor="middle")
        pags.append(pagina(12 + n, "Maquetas", c, "Imágenes ilustrativas generadas con IA. Para producir, usar siempre los archivos originales."))

    rutas = []
    for i, p in enumerate(pags, 1):
        r = GEN / f"tmp-pag-{i}.svg"; r.write_text(svg(MW, MH, p, "pt")); rutas.append(r)
    convertir(rutas, OUT / "manual-de-identidad.pdf", "-f", "pdf")
    for r in rutas: r.unlink()

if __name__ == "__main__":
    logos(); papeleria(); redondeadas(); redes(); destacadas(); sellos(); manual()
