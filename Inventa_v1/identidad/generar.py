#!/usr/bin/env python3
"""Identidad visual de Inventa, propuesta A «Circuito V»: logos, iconos, gráfica, papelería y manual."""
import base64
import io
import json
import math
import subprocess
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

RAIZ = Path(__file__).parent
VAR = "/usr/share/fonts/inter/InterVariable.ttf"
ESLOGAN = "SI NO EXISTE, SE INVENTA."

TINTA, MORADO, VIOLETA, LILA, NUBE, GRIS = "#1E1B4B", "#7B3AF0", "#A78BFA", "#C4B5FD", "#F6F4FE", "#6B7280"
NEGRO, BLANCO = "#000000", "#FFFFFF"

# versión: (letras, circuito y punto, eslogan)
VERSIONES = {
    "color": (TINTA, MORADO, GRIS),
    "negativo": (BLANCO, VIOLETA, LILA),
    "morado": (MORADO, MORADO, MORADO),
    "negro": (NEGRO, NEGRO, NEGRO),
    "blanco": (BLANCO, BLANCO, BLANCO),
}

_fuentes = {}


def fuente(peso):
    if peso not in _fuentes:
        _fuentes[peso] = instantiateVariableFont(TTFont(VAR), {"wght": peso, "opsz": 32})
    return _fuentes[peso]


def texto(s, cuerpo, x, base, peso, color, track=0.0):
    """Convierte texto en trazados. Devuelve (svg, x final)."""
    f = fuente(peso)
    gs, cmap = f.getGlyphSet(), f.getBestCmap()
    k = cuerpo / f["head"].unitsPerEm
    d = []
    for c in s:
        g = gs[cmap[ord(c)]]
        p = SVGPathPen(gs)
        g.draw(TransformPen(p, (k, 0, 0, -k, x, base)))
        d.append(p.getCommands())
        x += g.width * k + track * cuerpo
    return f'<path fill="{color}" d="{"".join(d)}"/>', x - track * cuerpo


def limites(c, peso):
    f = fuente(peso)
    gs = f.getGlyphSet()
    p = BoundsPen(gs)
    gs[f.getBestCmap()[ord(c)]].draw(p)
    return p.bounds, f["head"].unitsPerEm


# ---------- Logotipo (coordenadas del SVG maestro de la propuesta A) ----------
NODOS = ((437.22, 235.0), (517.22, 235.0), (477.22, 318.0))
TRAZAS = (((444.34, 249.77), (470.10, 303.23)), ((510.10, 249.77), (484.34, 303.23)))
R_EXT, R_INT, GROSOR = 16.4, 5.6, 15.4


def aro(cx, cy, r, hueco):
    def circ(q, sentido):
        return f"M{cx - q:.2f} {cy}a{q} {q} 0 1 {sentido} {2 * q} 0a{q} {q} 0 1 {sentido} {-2 * q} 0z"
    return circ(r, 1) + (circ(hueco, 0) if hueco else "")


def traza(a, b, grosor):
    (x1, y1), (x2, y2) = a, b
    largo, h = math.hypot(x2 - x1, y2 - y1), grosor / 2
    nx, ny = -(y2 - y1) / largo * h, (x2 - x1) / largo * h
    return (f"M{x1 + nx:.2f} {y1 + ny:.2f}L{x2 + nx:.2f} {y2 + ny:.2f}A{h} {h} 0 0 0 {x2 - nx:.2f} {y2 - ny:.2f}"
            f"L{x1 - nx:.2f} {y1 - ny:.2f}A{h} {h} 0 0 0 {x1 + nx:.2f} {y1 + ny:.2f}z")


def circuito(color):
    formas = [traza(a, b, GROSOR) for a, b in TRAZAS] + [aro(x, y, R_EXT, R_INT) for x, y in NODOS]
    return "".join(f'<path fill="{color}" d="{d}"/>' for d in formas)


def palabra(letras, pieza):
    return (texto("ın", 190, 244.26, 330, 800, letras)[0] + circuito(pieza)
            + texto("enta", 190, 535.66, 330, 800, letras)[0]
            + f'<circle cx="270.26" cy="198" r="16.5" fill="{pieza}"/>')


(ix0, _, _, _), upm = limites("ı", 800)
IZQ = 244.26 + ix0 * 190 / upm
_, fin_enta = texto("enta", 190, 535.66, 330, 800, TINTA)
f800 = fuente(800)
DER = fin_enta - (f800["hmtx"][f800.getBestCmap()[ord("a")]][0] - limites("a", 800)[0][2]) * 190 / upm
ARRIBA, ABAJO = 181.5, 318 + R_EXT
CENTRO = (IZQ + DER) / 2


def composicion(tipo, version):
    """Devuelve (cuerpo con origen en 0,0, ancho, alto)."""
    letras, pieza, eslogan = VERSIONES[version]
    if tipo == "simbolo":
        x, y = NODOS[0][0] - R_EXT, NODOS[0][1] - R_EXT
        cuerpo, w, h = circuito(pieza), NODOS[1][0] + R_EXT - x, ABAJO - y
    else:
        x, y, w, h = IZQ, ARRIBA, DER - IZQ, ABAJO - ARRIBA
        cuerpo = palabra(letras, pieza)
        if tipo == "eslogan":
            _, fin = texto(ESLOGAN, 25, 0, 0, 600, eslogan, 0.24)
            x0 = CENTRO - fin / 2
            sin_punto, fin_s = texto(ESLOGAN[:-1], 25, x0, 408, 600, eslogan, 0.24)
            cuerpo += sin_punto + texto(".", 25, fin_s + 0.24 * 25, 408, 600, pieza)[0]
            h = 408 - ARRIBA
    return f'<g transform="translate({-x:.2f} {-y:.2f})">{cuerpo}</g>', w, h


def documento(cuerpo, ancho, alto, titulo="Inventa", margen=0, fondo=None, unidad=None):
    w, h = ancho + 2 * margen, alto + 2 * margen
    bg = f'<rect x="{-margen}" y="{-margen}" width="{w:.2f}" height="{h:.2f}" fill="{fondo}"/>' if fondo else ""
    tam = f'width="{unidad[0]}mm" height="{unidad[1]}mm"' if unidad else f'width="{w:.0f}" height="{h:.0f}"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-margen} {-margen} {w:.2f} {h:.2f}" '
            f'{tam}><title>{titulo}</title>{bg}{cuerpo}</svg>\n')


def escribe(ruta, contenido):
    ruta = RAIZ / ruta
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def rsvg(origen, destino, *args):
    destino = RAIZ / destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", *args, "-o", str(destino), str(origen)], check=True)


def pieza_logo(tipo, version, x, y, ancho):
    cuerpo, w, h = composicion(tipo, version)
    s = ancho / w
    return f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.5f})">{cuerpo}</g>', h * s


def centrada(tipo, version, cx, cy, ancho):
    _, h = pieza_logo(tipo, version, 0, 0, ancho)
    return pieza_logo(tipo, version, cx - ancho / 2, cy - h / 2, ancho)[0]


# Área de respeto: un nodo (33 u) en cada lado, ya incluida en los archivos.
TIPOS = {"palabra": 2400, "eslogan": 2400, "simbolo": 1024}
for tipo, px in TIPOS.items():
    for v in VERSIONES:
        svg = escribe(f"logos/svg/inventa-{tipo}-{v}.svg", documento(*composicion(tipo, v), margen=33))
        rsvg(svg, f"logos/png/inventa-{tipo}-{v}.png", "-w", str(px), "-a")
        rsvg(svg, f"logos/pdf/inventa-{tipo}-{v}.pdf", "-f", "pdf")


# ---------- Iconos ----------
def corte_pequeno(color):
    """Rejilla de 32 con nodos macizos: los huecos no se ven por debajo de 48 px."""
    d = traza((6, 8), (16, 25), 4.6) + traza((26, 8), (16, 25), 4.6)
    return (f'<path fill="{color}" d="{d}"/>'
            + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>' for x, y in ((6, 8), (26, 8), (16, 25))))


def icono(lado, escala, radio, fondo=MORADO):
    ancho = lado * escala
    base = f'<rect width="{lado}" height="{lado}" rx="{radio}" fill="{fondo}"/>'
    return documento(base + centrada("simbolo", "blanco", lado / 2, lado / 2, ancho), lado, lado)


fav = escribe("iconos/favicon.svg", documento(
    f'<rect width="32" height="32" rx="7" fill="{MORADO}"/>'
    f'<g transform="translate(4 4) scale(.75)">{corte_pequeno(BLANCO)}</g>', 32, 32))
for n in (16, 32, 48):
    rsvg(fav, f"iconos/favicon-{n}.png", "-w", str(n), "-h", str(n))
app = escribe("iconos/app-icon.svg", icono(1024, 0.56, 224))
cuadrado = escribe("iconos/app-icon-cuadrado.svg", icono(1024, 0.56, 0))
mascara = escribe("iconos/app-icon-maskable.svg", icono(1024, 0.48, 0))
for origen, destino, n in ((app, "app-icon-1024", 1024), (cuadrado, "apple-touch-icon", 180),
                           (app, "icon-192", 192), (app, "icon-512", 512), (mascara, "icon-maskable-512", 512)):
    rsvg(origen, f"iconos/{destino}.png", "-w", str(n), "-h", str(n))
Image.open(RAIZ / "iconos/favicon-48.png").save(RAIZ / "iconos/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
escribe("iconos/site.webmanifest", json.dumps({
    "name": "Inventa", "short_name": "Inventa", "theme_color": MORADO, "background_color": NUBE,
    "display": "standalone",
    "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
              {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
}, indent=2) + "\n")
escribe("iconos/head.html", """<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
""")


# ---------- Sistema gráfico: trama de circuito ----------
def trama(x0, y0, cols, filas, paso, linea, acento, fondo=TINTA):
    """Pistas a 90° y 45° que terminan en nodos, como la «v»."""
    g, r = paso * 0.075, paso * 0.11
    out = []
    for f in range(filas):
        for c in range(cols):
            tipo = (c * 7 + f * 11 + c * f) % 6
            x, y = x0 + c * paso, y0 + f * paso
            a, m, b = paso * 0.15, paso * 0.5, paso * 0.85
            puntos = (((a, a), (m, b), (b, a)), ((a, b), (b, b)), ((m, a), (m, m), (b, b)),
                      ((a, a), (m, m), (b, m)), ((a, m), (m, m), (m, b)), ((b, a), (a, b)))[tipo]
            color = acento if tipo == 0 else linea
            pts = " ".join(f"{x + px:.1f},{y + py:.1f}" for px, py in puntos)
            out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{g:.1f}" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
            extremos = puntos if tipo == 0 else (puntos[0], puntos[-1])
            for px, py in extremos:
                out.append(f'<circle cx="{x + px:.1f}" cy="{y + py:.1f}" r="{r:.1f}" fill="{fondo}" stroke="{color}" stroke-width="{g:.1f}"/>')
    return "".join(out)


TRAMAS = {"claro": ("#DDD3FC", MORADO, NUBE), "oscuro": ("#38327A", VIOLETA, TINTA), "morado": ("#9664F4", BLANCO, MORADO)}
for n, (linea, acento, fondo) in TRAMAS.items():
    svg = escribe(f"grafica/trama-{n}.svg",
                  documento(f'<rect width="1200" height="1200" fill="{fondo}"/>' + trama(0, 0, 8, 8, 150, linea, acento, fondo), 1200, 1200))
    rsvg(svg, f"grafica/trama-{n}.png")


def recorte(x, y, w, h, contenido):
    ident = f"c{int(x)}-{int(y)}-{int(w)}"
    return (f'<clipPath id="{ident}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
            f'<g clip-path="url(#{ident})">{contenido}</g>')


# ---------- Redes ----------
escribe("redes/avatar.svg", icono(1080, 0.52, 0))
rsvg(RAIZ / "redes/avatar.svg", "redes/avatar-1080.png")
for n, w, h in (("portada-linkedin", 1584, 396), ("portada-x", 1500, 500), ("imagen-compartir", 1200, 630)):
    cuerpo = f'<rect width="{w}" height="{h}" fill="{TINTA}"/>'
    if n == "imagen-compartir":
        cuerpo += centrada("eslogan", "negativo", w / 2, h / 2, 760)
    else:
        cuerpo += recorte(w - 440, 0, 440, h, trama(w - 440, -20, 4, 5, 120, "#38327A", VIOLETA))
        cuerpo += centrada("eslogan", "negativo", (w - 440) / 2 + 60, h / 2, 580)
    svg = escribe(f"redes/{n}.svg", documento(cuerpo, w, h))
    rsvg(svg, f"redes/{n}.png")


# ---------- Papelería ----------
def t(x, y, s, cuerpo=22, color=GRIS, peso=400, extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x}" y="{y}" font-family="Inter" font-size="{cuerpo}" font-weight="{peso}" fill="{color}" {extra}>{s}</text>'


def trazado(s, cuerpo, x, y, color=GRIS, peso=400):
    return texto(s, cuerpo, x, y, peso, color)[0]


# Tarjeta 85 × 55 mm con 3 mm de sangre (unidades = mm). Datos de ejemplo.
frente = (f'<rect x="-3" y="-3" width="91" height="61" fill="{TINTA}"/>' + centrada("eslogan", "negativo", 42.5, 27.5, 52))
dorso = (f'<rect x="-3" y="-3" width="91" height="61" fill="{NUBE}"/>' + centrada("simbolo", "color", 73, 13, 10)
         + trazado("Nombre Apellido", 4.6, 7, 14, TINTA, 700) + trazado("Cargo", 2.8, 7, 19, MORADO, 600)
         + "".join(trazado(s, 2.7, 7, 36 + i * 5, TINTA) for i, s in enumerate(("+00 000 000 000", "nombre@inventa.example", "inventa.example"))))
for nombre, cuerpo in (("tarjeta-frente", frente), ("tarjeta-dorso", dorso)):
    svg = escribe(f"papeleria/{nombre}.svg", documento(cuerpo, 85, 55, margen=3, unidad=(91, 61)))
    rsvg(svg, f"papeleria/{nombre}.pdf", "-f", "pdf")
    rsvg(svg, f"papeleria/{nombre}.png", "-w", "1075")

hoja = (f'<rect width="210" height="297" fill="{BLANCO}"/>' + pieza_logo("palabra", "color", 20, 18, 42)[0]
        + f'<rect x="0" y="283" width="210" height="14" fill="{TINTA}"/>'
        + trazado("inventa.example  ·  hola@inventa.example  ·  +00 000 000 000", 2.8, 20, 291, BLANCO)
        + centrada("simbolo", "negativo", 186, 290, 7))
svg = escribe("papeleria/hoja-a4.svg", documento(hoja, 210, 297, unidad=(210, 297)))
rsvg(svg, "papeleria/hoja-a4.pdf", "-f", "pdf")
rsvg(svg, "papeleria/hoja-a4.png", "-w", "1240")

rsvg(RAIZ / "logos/svg/inventa-palabra-color.svg", "papeleria/logo-firma.png", "-w", "320", "-a")
escribe("papeleria/firma-correo.html", f"""<!-- Sustituye los datos de ejemplo y sube logo-firma.png a una URL pública. -->
<table cellpadding="0" cellspacing="0" style="font-family:Inter,Arial,sans-serif;font-size:13px;color:{TINTA}">
  <tr>
    <td style="padding-right:16px;border-right:3px solid {MORADO}"><img src="logo-firma.png" width="130" alt="Inventa"></td>
    <td style="padding-left:16px"><b style="font-size:15px">Nombre Apellido</b><br>
      <span style="color:{MORADO}">Cargo</span><br>+00 000 000 000 · <a href="https://inventa.example" style="color:{TINTA}">inventa.example</a></td>
  </tr>
</table>
""")

escribe("tokens/colores.css", f""":root {{
  --inventa-morado: {MORADO};
  --inventa-tinta: {TINTA};
  --inventa-violeta: {VIOLETA};
  --inventa-lila: {LILA};
  --inventa-nube: {NUBE};
  --inventa-gris: {GRIS};
}}
""")

# ---------- Manual ----------
W, H = 1600, 1000


def parrafo(x, y, lineas, cuerpo=22, color=GRIS):
    return "".join(t(x, y + i * cuerpo * 1.6, l, cuerpo, color) for i, l in enumerate(lineas))


def caja(x, y, w, h, color, r=20):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def imagen(ruta, x, y, w, h, r=16):
    """Incrusta una imagen recortada para llenar el hueco."""
    img = Image.open(RAIZ / ruta).convert("RGB")
    k = max(w * 1.5 / img.width, h * 1.5 / img.height)
    img = img.resize((math.ceil(img.width * k), math.ceil(img.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    b64 = base64.b64encode(buf.getvalue()).decode()
    ident = f"i{int(x)}-{int(y)}"
    return (f'<clipPath id="{ident}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<image clip-path="url(#{ident})" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
            f'href="data:image/jpeg;base64,{b64}"/>')


paginas = []


def pagina(titulo, cuerpo, fondo=BLANCO):
    n = len(paginas) + 1
    cab = t(96, 130, titulo, 52, TINTA, 800) if titulo else ""
    pie = t(96, 960, "Inventa · Manual de identidad", 16) + t(1504, 960, str(n), 16, extra='text-anchor="end"') if titulo else ""
    paginas.append(escribe(f"manual/paginas/{n:02d}.svg",
                           documento(f'<rect width="{W}" height="{H}" fill="{fondo}"/>' + cab + cuerpo + pie, W, H)))


pagina("", recorte(1050, 0, 550, 1000, trama(1060, -20, 4, 7, 150, "#38327A", VIOLETA))
       + pieza_logo("eslogan", "negativo", 110, 360, 760)[0]
       + t(110, 910, "Manual de identidad visual · Versión 1.0", 22, LILA), TINTA)

c = parrafo(96, 200, ["Inventa construye lo que todavía no existe. La «v» es un circuito: dos puntos de partida",
                      "que se conectan en uno. Cada nodo es una idea; la conexión es lo que inventamos."], 26)
c += caja(96, 330, 560, 560, NUBE) + centrada("simbolo", "color", 376, 610, 300)
for i, (tit, des) in enumerate((("Conectar", "Unimos problemas reales con tecnología que los resuelve."),
                                ("Construir", "Pasamos de la idea al producto que funciona."),
                                ("Claridad", "Explicamos cada decisión sin jerga innecesaria."))):
    y = 420 + i * 170
    c += f'<g transform="translate(748 {y - 24}) scale(.8)">{corte_pequeno(MORADO)}</g>' + t(800, y, tit, 34, TINTA, 700) + t(800, y + 46, des, 22)
pagina("La idea", c)

c = parrafo(96, 190, ["Usa el logotipo con eslogan en presentaciones y portadas; sin él en el día a día; el símbolo en espacios pequeños."])
for i, (tipo, ancho, rot) in enumerate((("eslogan", 380, "Con eslogan"), ("palabra", 340, "Logotipo"), ("simbolo", 180, "Símbolo"))):
    x = 96 + i * 478
    c += caja(x, 260, 452, 420, NUBE) + centrada(tipo, "color", x + 226, 470, ancho) + t(x, 720, rot, 20, TINTA, 700)
c += parrafo(96, 800, ["Archivos en logos/svg, logos/png y logos/pdf, cada uno en cinco versiones de color."])
pagina("Versiones del logotipo", c)

c = parrafo(96, 190, ["Elige la versión según el fondo. En una sola tinta, usa negro, blanco o morado."])
for i, (v, fondo, rot) in enumerate((("color", BLANCO, "Principal · sobre claro"), ("negativo", TINTA, "Negativo · sobre Tinta"),
                                     ("blanco", MORADO, "Blanco · sobre Morado"), ("morado", NUBE, "Una tinta · morado"),
                                     ("negro", BLANCO, "Una tinta · negro"), ("blanco", NEGRO, "Una tinta · blanco"))):
    x, y = 96 + (i % 3) * 478, 240 + (i // 3) * 345
    c += f'<rect x="{x}" y="{y}" width="452" height="285" rx="20" fill="{fondo}" stroke="#E4E0F0"/>'
    c += centrada("palabra", v, x + 226, y + 142, 340) + t(x, y + 318, rot, 18, TINTA, 600)
pagina("El logotipo en color", c)

_, w, h = composicion("palabra", "color")
s = 820 / w
m, x, y = 33 * s, 390, 330
c = parrafo(96, 190, ["La unidad X es el diámetro de un nodo. Deja libre como mínimo 1 X alrededor del logotipo."])
c += f'<rect x="{x - m}" y="{y - m}" width="{820 + 2 * m}" height="{h * s + 2 * m}" fill="{NUBE}" stroke="{MORADO}" stroke-dasharray="8 6"/>'
c += f'<rect x="{x}" y="{y}" width="820" height="{h * s}" fill="{BLANCO}"/>' + pieza_logo("palabra", "color", x, y, 820)[0]
for px, py in ((x - m, y - m), (x + 820, y - m), (x - m, y + h * s), (x + 820, y + h * s)):
    c += f'<circle cx="{px + m / 2}" cy="{py + m / 2}" r="{m / 2}" fill="{VIOLETA}" opacity=".45"/>' + t(px + m / 2, py + m / 2 + 8, "X", 22, TINTA, 700, 'text-anchor="middle"')
c += t(96, 760, "Tamaños mínimos", 28, TINTA, 700)
c += parrafo(96, 810, ["Con eslogan: 280 px · 60 mm", "Logotipo: 90 px · 20 mm", "Símbolo: 48 px · 10 mm; por debajo, el corte pequeño"], 20)
xx = 900
for n in (16, 24, 32, 48, 64):
    c += f'<g transform="translate({xx} {870 - n}) scale({n / 32})">{corte_pequeno(MORADO)}</g>' + t(xx, 900, f"{n} px", 16)
    xx += n + 60
pagina("Respiro y tamaños", c)


def lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def cmyk(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    k = 1 - max(r, g, b)
    return " / ".join(str(round(100 * v)) for v in (*[(1 - x - k) / (1 - k) for x in (r, g, b)], k))


c = parrafo(96, 190, ["Morado identifica, Tinta estructura y los claros dan aire. El CMYK es orientativo: pide prueba de imprenta."])
x = 96
for (n, h, tc), w in zip((("Morado", MORADO, BLANCO), ("Tinta", TINTA, BLANCO), ("Violeta", VIOLETA, TINTA),
                          ("Lila", LILA, TINTA), ("Nube", NUBE, TINTA), ("Gris", GRIS, BLANCO)), (360, 360, 172, 172, 172, 172)):
    c += f'<rect x="{x}" y="240" width="{w}" height="360" fill="{h}"/>' + t(x + 20, 290, n, 26, tc, 700)
    c += t(x + 20, 520, h, 20, tc, 600) + t(x + 20, 550, "RGB " + " ".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5)), 14, tc)
    c += t(x + 20, 576, "CMYK " + cmyk(h), 14, tc)
    x += w
c += t(96, 690, "Combinaciones de texto (contraste WCAG)", 28, TINTA, 700)
for i, (a, b) in enumerate(((TINTA, BLANCO), (BLANCO, TINTA), (BLANCO, MORADO), (MORADO, BLANCO), (GRIS, BLANCO), (LILA, TINTA))):
    x, y = 96 + (i % 3) * 478, 720 + (i // 3) * 90
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    r = (la + 0.05) / (lb + 0.05)
    c += f'<rect x="{x}" y="{y}" width="452" height="74" rx="12" fill="{b}" stroke="#E4E0F0"/>'
    c += t(x + 24, y + 46, "Texto de ejemplo", 22, a, 600) + t(x + 428, y + 45, f"{r:.1f}:1 · {'AAA' if r >= 7 else 'AA' if r >= 4.5 else 'solo grande'}", 16, a, 500, 'text-anchor="end"')
pagina("Color", c)

c = parrafo(96, 190, ["Inter para todo. Es libre (SIL Open Font License) y sirve para web, apps e impresos."])
c += t(90, 440, "Aa", 230, MORADO, 800) + t(430, 320, "Inter", 72, TINTA, 800)
c += t(430, 380, "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ", 30, TINTA) + t(430, 430, "abcdefghijklmnñopqrstuvwxyz 0123456789 ¿?¡!", 30, TINTA)
for rot, ej, cuerpo, peso, y in (("Título · ExtraBold 800", "Ideas que se programan", 56, 800, 590),
                                 ("Subtítulo · SemiBold 600", "Software a medida para tu negocio", 34, 600, 675),
                                 ("Texto · Regular 400", "Diseñamos, construimos y mantenemos productos digitales.", 24, 400, 755),
                                 ("Eslogan · SemiBold 600, +240", ESLOGAN, 22, 600, 835)):
    c += t(96, y, rot, 18) + t(430, y, ej, cuerpo, TINTA, peso, 'letter-spacing="5.3"' if "+240" in rot else "")
pagina("Tipografía", c)

c = parrafo(96, 190, ["La trama prolonga el circuito de la «v»: pistas a 90° y 45° que terminan en nodos. Nunca detrás de texto pequeño."])
for i, (linea, acento, fondo) in enumerate(TRAMAS.values()):
    x = 96 + i * 478
    c += caja(x, 240, 452, 450, fondo) + recorte(x, 240, 452, 450, trama(x + 6, 244, 4, 4, 110, linea, acento, fondo))
c += t(96, 770, "Recursos", 28, TINTA, 700)
c += f'<g transform="translate(96 800) scale(2.4)">{corte_pequeno(MORADO)}</g>' + t(96, 900, "Viñeta: la «v» conectada", 18)
c += f'<circle cx="470" cy="838" r="28" fill="none" stroke="{MORADO}" stroke-width="18"/>' + t(420, 900, "Nodo: destacar un dato", 18)
c += caja(760, 808, 240, 62, MORADO, 31) + t(880, 848, "Empezar", 22, BLANCO, 600, 'text-anchor="middle"') + t(760, 900, "Botón: extremos redondos, como las pistas", 18)
pagina("Sistema gráfico", c)

c = parrafo(96, 190, ["Frases cortas, verbos concretos y tuteo. Se promete solo lo que se puede entregar."])
for i, (tit, lineas) in enumerate((("Decimos", ["«Cuéntanos qué te falta. Lo construimos.»", "«Probamos la idea antes de crecer.»", "«Si algo no conviene, te lo decimos.»"]),
                                   ("Evitamos", ["«Soluciones 360° disruptivas.»", "«Sinergias tecnológicas de vanguardia.»", "«Líderes absolutos del sector.»"]))):
    x = 96 + i * 720
    c += caja(x, 250, 688, 330, NUBE) + t(x + 40, 320, tit, 34, MORADO if i == 0 else GRIS, 800) + parrafo(x + 40, 390, lineas, 26, TINTA)
c += t(96, 700, "Eslogan", 28, TINTA, 700) + t(96, 790, "Si no existe, se inventa.", 56, MORADO, 800)
c += t(96, 850, "Siempre completo, con la coma y el punto final.", 22)
pagina("Voz", c)

c = parrafo(96, 190, ["Tarjeta 85 × 55 mm (3 mm de sangre), hoja A4 y firma de correo. Los datos son de ejemplo."])
c += imagen("papeleria/tarjeta-frente.png", 96, 250, 520, 349, 8) + imagen("papeleria/tarjeta-dorso.png", 96, 625, 520, 290, 8)
c += f'<rect x="690" y="250" width="470" height="665" fill="none" stroke="#E4E0F0"/>' + imagen("papeleria/hoja-a4.png", 690, 250, 470, 665, 0)
c += imagen("redes/avatar-1080.png", 1220, 250, 284, 284, 142) + imagen("iconos/app-icon-cuadrado.svg".replace("app-icon-cuadrado.svg", "app-icon-1024.png"), 1220, 580, 284, 284, 60)
pagina("Papelería y digital", c)

c = t(96, 190, "Portada de LinkedIn, portada de X e imagen para compartir.", 22)
c += imagen("redes/portada-linkedin.png", 96, 230, 1408, 352) + imagen("redes/portada-x.png", 96, 610, 696, 232) + imagen("redes/imagen-compartir.png", 808, 610, 696, 320)
pagina("Redes sociales", c)

c = parrafo(96, 190, ["Los nodos se muestran con su hueco, las pistas con extremos redondos. Usa siempre los archivos originales."])


def mal(i, rot, contenido, fondo=NUBE):
    x, y = 96 + (i % 3) * 478, 240 + (i // 3) * 345
    return (caja(x, y, 452, 285, fondo) + f'<g transform="translate({x + 226} {y + 142})">{contenido}</g>'
            + f'<path d="M{x + 404} {y + 22}l24 24m0-24l-24 24" stroke="#DC2626" stroke-width="5"/>' + t(x, y + 318, rot, 18, TINTA, 600))


logo = centrada("palabra", "color", 0, 0, 320)
c += mal(0, "No lo deformes", f'<g transform="scale(1 1.6)">{logo}</g>')
c += mal(1, "No lo gires", f'<g transform="rotate(-14)">{logo}</g>')
c += mal(2, "No cambies los colores", logo.replace(TINTA, "#0F766E").replace(MORADO, "#F59E0B"))
c += mal(3, "No uses la versión color sobre morado", logo, MORADO)
c += mal(4, "No añadas sombras ni efectos", f'<g opacity="0.3" transform="translate(9 11)">{logo}</g>{logo}')
c += mal(5, "No escribas la «v» como letra normal", trazado("inventa", 100, -180, 25, TINTA, 800))
pagina("Usos incorrectos", c)

mockups = sorted((RAIZ / "mockups").glob("*.jpg")) + sorted((RAIZ / "mockups").glob("*.png"))
for i in range(0, len(mockups), 4):
    c = t(96, 190, "Visualizaciones generadas con IA (Nano Banana 3): orientativas, no son artes finales.", 22)
    for j, ruta in enumerate(mockups[i:i + 4]):
        c += imagen(ruta, 96 + (j % 2) * 716, 225 + (j // 2) * 355, 692, 335)
    pagina("Aplicaciones", c)

subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(RAIZ / "manual/Inventa-manual-de-identidad.pdf"), *map(str, paginas)], check=True)
for p in paginas:
    rsvg(p, f"manual/paginas/{p.stem}.png", "-w", "1200")

escribe("LEEME.md", """# Inventa · Identidad visual (propuesta A, «Circuito V»)

**Eslogan:** Si no existe, se inventa.

| Carpeta | Contenido |
|---|---|
| `manual/` | Manual de identidad en PDF |
| `logos/` | 3 composiciones × 5 versiones de color, en SVG, PDF y PNG |
| `iconos/` | Favicon, icono de app, iconos web, `site.webmanifest` y `head.html` |
| `grafica/` | Trama de circuito |
| `redes/` | Avatar, portadas e imagen para compartir |
| `papeleria/` | Tarjeta, hoja A4 y firma de correo (datos de ejemplo) |
| `mockups/` | Aplicaciones generadas con Nano Banana 3 (orientativas) |
| `tokens/` | Colores en CSS |

Los SVG de `logos/` son los archivos maestros (texto convertido a trazados, editables en Inkscape).
Los PDF son RGB. `python3 generar.py` vuelve a generar todo y sobrescribe los cambios hechos a mano.

Pendiente: búsqueda de marcas registradas (nombre y símbolo), datos de contacto reales y prueba de imprenta.
""")
print("listo")
