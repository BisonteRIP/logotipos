#!/usr/bin/env python3
"""Genera la identidad visual de Inventa (logos, iconos, gráfica y manual)."""
import base64
import json
import shutil
import subprocess
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

RAIZ = Path(__file__).parent
VAR = "/usr/share/fonts/inter/InterVariable.ttf"
ESLOGAN = "Si no existe, lo inventamos."

TINTA, MORADO, VIOLETA, LILA, NUBE, GRIS = "#1F1B4B", "#7C3AED", "#A78BFA", "#C4B5FD", "#F5F3FF", "#5B5675"
NEGRO, BLANCO = "#000000", "#FFFFFF"

# versión: (módulos y nombre, pieza nueva, eslogan, fondo de referencia)
VERSIONES = {
    "color": (TINTA, MORADO, GRIS, None),
    "negativo": (BLANCO, VIOLETA, LILA, TINTA),
    "negro": (NEGRO, NEGRO, NEGRO, None),
    "blanco": (BLANCO, BLANCO, BLANCO, NEGRO),
    "morado": (MORADO, MORADO, MORADO, None),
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


def nombre(cuerpo, x, base, color, punto):
    """«inventa» con el punto de la i redibujado como la pieza circular. x = borde visible."""
    (x0, _, x1, _), upm = limites("ı", 700)
    (_, _, _, alto_x), _ = limites("x", 700)
    k = cuerpo / upm
    origen = x - x0 * k
    letras, fin = texto("ınventa", cuerpo, origen, base, 700, color, -0.025)
    r = (x1 - x0) * k * 0.62
    cy = base - alto_x * k - r - cuerpo * 0.065
    circulo = f'<circle cx="{x + (x1 - x0) * k / 2:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{punto}"/>'
    (ax0, _, ax1, _), _ = limites("a", 700)
    fin_visible = fin - (fuente(700)["hmtx"][fuente(700).getBestCmap()[ord("a")]][0] - ax1) * k
    return letras + circulo, fin_visible, cy - r


def simbolo(color, pieza, x=0, y=0, s=1.0):
    """Símbolo sobre una caja de 192 × 192."""
    cuadros = "".join(f'<rect x="{a}" y="{b}" width="88" height="88" rx="20"/>' for a, b in ((0, 0), (0, 104), (104, 104)))
    return (f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.5f})"><g fill="{color}">{cuadros}</g>'
            f'<circle cx="148" cy="44" r="46" fill="{pieza}"/></g>')


def simbolo_peq(color, pieza, x=0, y=0, s=1.0):
    """Corte para tamaños pequeños: rejilla de 32 (nítida a 16 y 32 px)."""
    cuadros = "".join(f'<rect x="{a}" y="{b}" width="14" height="14" rx="3"/>' for a, b in ((0, 0), (0, 18), (18, 18)))
    return (f'<g transform="translate({x} {y}) scale({s})"><g fill="{color}">{cuadros}</g>'
            f'<circle cx="25" cy="7" r="7.25" fill="{pieza}"/></g>')


def ancho_eslogan(cuerpo):
    return texto(ESLOGAN, cuerpo, 0, 0, 500, TINTA)[1]


def composicion(tipo, version):
    """Devuelve (cuerpo, ancho, alto) sin margen."""
    c, p, e, _ = VERSIONES[version]
    if tipo == "simbolo":
        return simbolo(c, p), 192, 192
    if tipo == "palabra":
        _, fin, arriba = nombre(200, 0, 0, c, p)
        (_, abajo, _, _), upm = limites("e", 700)
        cuerpo, fin, _ = nombre(200, 0, -arriba, c, p)
        return cuerpo, fin, -arriba - abajo * 200 / upm
    if tipo == "horizontal":
        cuerpo, fin, _ = nombre(200, 248, 192, c, p)
        return simbolo(c, p) + cuerpo, fin, 194
    if tipo == "horizontal-eslogan":
        _, _, arriba = nombre(172, 0, 0, c, p)
        cuerpo, fin, _ = nombre(172, 248, -arriba, c, p)
        cuerpo_e = 100 * (fin - 248) / ancho_eslogan(100)
        return simbolo(c, p) + cuerpo + texto(ESLOGAN, cuerpo_e, 248, 190, 500, e)[0], fin, 202
    _, fin, arriba = nombre(150, 0, 0, c, p)
    ancho = fin
    base = 192 + 52 - arriba
    cuerpo = simbolo(c, p, (ancho - 192) / 2) + nombre(150, 0, base, c, p)[0]
    if tipo == "apilado":
        return cuerpo, ancho, base + 3
    cuerpo_e = 100 * ancho / ancho_eslogan(100)
    cuerpo += texto(ESLOGAN, cuerpo_e, 0, base + 62, 500, e)[0]
    return cuerpo, ancho, base + 62 + cuerpo_e * 0.25


def documento(cuerpo, ancho, alto, titulo="Inventa", margen=0, fondo=None):
    w, h = ancho + 2 * margen, alto + 2 * margen
    bg = f'<rect x="{-margen}" y="{-margen}" width="{w:.2f}" height="{h:.2f}" fill="{fondo}"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-margen} {-margen} {w:.2f} {h:.2f}" '
            f'width="{w:.0f}" height="{h:.0f}"><title>{titulo}</title>{bg}{cuerpo}</svg>\n')


def escribe(ruta, contenido):
    ruta = RAIZ / ruta
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def rsvg(origen, destino, *args):
    destino = RAIZ / destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", *args, "-o", str(destino), str(origen)], check=True)


# ---------- Logotipos ----------
TIPOS = ["horizontal", "horizontal-eslogan", "apilado", "apilado-eslogan", "simbolo", "palabra"]
for tipo in TIPOS:
    for v in VERSIONES:
        # El margen incluido en cada archivo es el área de respeto: media pieza (44 u).
        svg = escribe(f"logos/svg/inventa-{tipo}-{v}.svg", documento(*composicion(tipo, v), margen=44))
        rsvg(svg, f"logos/png/inventa-{tipo}-{v}.png", "-w", "1024" if tipo == "simbolo" else "2400", "-a")
        rsvg(svg, f"logos/pdf/inventa-{tipo}-{v}.pdf", "-f", "pdf")

# ---------- Iconos ----------
fav = escribe("iconos/favicon.svg", documento(simbolo_peq(TINTA, MORADO), 32, 32))
# El favicon se invierte solo en navegadores con tema oscuro.
escribe("iconos/favicon.svg", fav.read_text().replace(
    "</title>", f"</title><style>@media(prefers-color-scheme:dark){{g g{{fill:{BLANCO}}}circle{{fill:{VIOLETA}}}}}</style>"))
for n in (16, 32, 48):
    rsvg(fav, f"iconos/favicon-{n}.png", "-w", str(n), "-h", str(n))


def icono(lado, escala, radio):
    s = lado * escala / 192
    o = (lado - 192 * s) / 2
    fondo = f'<rect width="{lado}" height="{lado}" rx="{radio}" fill="{TINTA}"/>'
    return documento(fondo + simbolo(BLANCO, VIOLETA, o, o, s), lado, lado)


app = escribe("iconos/app-icon.svg", icono(1024, 0.60, 224))
cuadrado = escribe("iconos/app-icon-cuadrado.svg", icono(1024, 0.60, 0))
mascara = escribe("iconos/app-icon-maskable.svg", icono(1024, 0.52, 0))
for origen, destino, n in ((app, "app-icon-1024", 1024), (cuadrado, "apple-touch-icon", 180),
                           (app, "icon-192", 192), (app, "icon-512", 512), (mascara, "icon-maskable-512", 512)):
    rsvg(origen, f"iconos/{destino}.png", "-w", str(n), "-h", str(n))
subprocess.run(["magick" if shutil.which("magick") else "convert",
                *[str(RAIZ / f"iconos/favicon-{n}.png") for n in (16, 32, 48)],
                str(RAIZ / "iconos/favicon.ico")], check=True)
escribe("iconos/site.webmanifest", json.dumps({
    "name": "Inventa", "short_name": "Inventa", "theme_color": TINTA, "background_color": TINTA,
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


# ---------- Sistema gráfico ----------
def modulos(x0, y0, cols, filas, lado, base, acento, cada=7):
    """Trama de módulos: cuadrados y, de vez en cuando, la pieza nueva."""
    hueco = lado * 16 / 88
    out = []
    for f in range(filas):
        for c in range(cols):
            x, y = x0 + c * (lado + hueco), y0 + f * (lado + hueco)
            if (c * 3 + f * 5) % cada == 0:
                out.append(f'<circle cx="{x + lado / 2:.1f}" cy="{y + lado / 2:.1f}" r="{lado * 0.52:.1f}" fill="{acento}"/>')
            else:
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{lado}" height="{lado}" rx="{lado * 20 / 88:.1f}" fill="{base}"/>')
    return "".join(out)


for n, base, acento, fondo in (("claro", "#E9E3FD", MORADO, NUBE), ("oscuro", "#2D2766", VIOLETA, TINTA),
                               ("morado", "#8B4CF0", LILA, MORADO)):
    lado, paso = 88, 104
    svg = escribe(f"grafica/trama-{n}.svg",
                  documento(f'<rect width="{paso * 7}" height="{paso * 7}" fill="{fondo}"/>' + modulos(8, 8, 7, 7, lado, base, acento),
                            paso * 7, paso * 7))
    rsvg(svg, f"grafica/trama-{n}.png")


def pieza(tipo, version, x, y, ancho=None, alto=None):
    """Coloca un logo dentro de otra lámina."""
    cuerpo, w, h = composicion(tipo, version)
    s = ancho / w if ancho else alto / h
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.5f})">{cuerpo}</g>', w * s, h * s


def centrada(tipo, version, cx, cy, ancho=None, alto=None):
    _, w, h = pieza(tipo, version, 0, 0, ancho, alto)
    return pieza(tipo, version, cx - w / 2, cy - h / 2, ancho, alto)[0]


avatar = escribe("redes/avatar.svg", icono(1080, 0.52, 0))
rsvg(avatar, "redes/avatar-1080.png")
for n, w, h in (("portada-linkedin", 1584, 396), ("portada-x", 1500, 500), ("imagen-compartir", 1200, 630)):
    cuerpo = f'<rect width="{w}" height="{h}" fill="{TINTA}"/>'
    if n == "imagen-compartir":
        cuerpo += centrada("horizontal-eslogan", "negativo", w / 2, h / 2, ancho=840)
    else:
        cuerpo += modulos(w - 400, -30, 4, 6, 88, "#2D2766", VIOLETA)
        cuerpo += centrada("horizontal-eslogan", "negativo", (w - 400) / 2 + 60, h / 2, ancho=620)
    svg = escribe(f"redes/{n}.svg", documento(cuerpo, w, h))
    rsvg(svg, f"redes/{n}.png")

escribe("tokens/colores.css", f""":root {{
  --inventa-morado: {MORADO};
  --inventa-tinta: {TINTA};
  --inventa-violeta: {VIOLETA};
  --inventa-lila: {LILA};
  --inventa-nube: {NUBE};
  --inventa-gris: {GRIS};
}}
""")

# ---------- Papelería y plantillas ----------
def tx(x, y, s, cuerpo, color, peso=400, extra=""):
    return f'<text x="{x}" y="{y}" font-family="Inter" font-size="{cuerpo}" font-weight="{peso}" fill="{color}" {extra}>{s}</text>'


def lamina(ruta, cuerpo, w, h, unidad="", fondo=BLANCO):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}{unidad}" height="{h}{unidad}">'
           f'<rect width="{w}" height="{h}" fill="{fondo}"/>{cuerpo}</svg>\n')
    f = escribe(ruta + ".svg", svg)
    rsvg(f, ruta + ".pdf", "-f", "pdf")
    rsvg(f, ruta + ".png", *(["-d", "300", "-p", "300"] if unidad else []))


# Tarjeta 85 × 55 mm con 3 mm de sangrado.
frente = centrada("apilado", "negativo", 45.5, 30.5, alto=28)
dorso = (pieza("simbolo", "color", 10, 10, alto=9)[0]
         + tx(10, 32, "Nombre Apellido", 4.2, TINTA, 700) + tx(10, 37, "Cargo", 2.8, MORADO, 600)
         + tx(10, 45, "nombre@inventa.example", 2.6, GRIS) + tx(10, 49.2, "+00 000 000 000", 2.6, GRIS)
         + tx(10, 53.4, "inventa.example", 2.6, GRIS))
lamina("papeleria/tarjeta-frente", frente, 91, 61, "mm", TINTA)
lamina("papeleria/tarjeta-dorso", dorso, 91, 61, "mm")

carta = (pieza("horizontal", "color", 20, 18, ancho=48)[0]
         + tx(190, 25, "hola@inventa.example", 3, GRIS, extra='text-anchor="end"')
         + tx(190, 30, "inventa.example", 3, GRIS, extra='text-anchor="end"')
         + f'<circle cx="22" cy="277" r="2" fill="{MORADO}"/>' + tx(27, 278.2, ESLOGAN, 3.2, TINTA, 600))
lamina("papeleria/hoja-membretada", carta, 210, 297, "mm")

portada = (modulos(1400, -40, 5, 11, 92, "#2D2766", VIOLETA) + pieza("simbolo", "negativo", 120, 110, alto=110)[0]
           + tx(120, 580, "Título de la presentación", 84, BLANCO, 700) + tx(120, 660, "Subtítulo · Fecha", 36, LILA))
interior = (tx(120, 190, "Título de la diapositiva", 64, TINTA, 700)
            + "".join(f'<circle cx="134" cy="{y - 12}" r="10" fill="{MORADO}"/>' + tx(172, y, f"Punto clave {i}", 36, GRIS)
                      for i, y in enumerate((340, 430, 520), 1))
            + pieza("horizontal", "color", 1610, 970, ancho=190)[0])
cierre = centrada("horizontal-eslogan", "blanco", 960, 540, ancho=1000)
lamina("presentacion/1-portada", portada, 1920, 1080, fondo=TINTA)
lamina("presentacion/2-contenido", interior, 1920, 1080)
lamina("presentacion/3-cierre", cierre, 1920, 1080, fondo=MORADO)

rsvg(RAIZ / "logos/svg/inventa-horizontal-color.svg", "papeleria/firma-logo.png", "-w", "360", "-a")
escribe("papeleria/firma-correo.html", f"""<!-- Sustituye los datos de ejemplo y aloja firma-logo.png en una URL pública. -->
<table cellpadding="0" cellspacing="0" style="font-family:Inter,Arial,sans-serif;color:{GRIS};font-size:13px;line-height:1.5">
<tr><td style="padding-right:16px;border-right:2px solid {MORADO}"><img src="firma-logo.png" width="140" alt="Inventa"></td>
<td style="padding-left:16px"><strong style="color:{TINTA};font-size:15px">Nombre Apellido</strong><br>Cargo<br>
<a href="mailto:nombre@inventa.example" style="color:{MORADO};text-decoration:none">nombre@inventa.example</a><br>+00 000 000 000</td></tr>
</table>
""")

# ---------- Manual ----------
W, H = 1600, 1000


def t(x, y, s, cuerpo=22, color=GRIS, peso=400, extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x}" y="{y}" font-family="Inter" font-size="{cuerpo}" font-weight="{peso}" fill="{color}" {extra}>{s}</text>'


def parrafo(x, y, lineas, cuerpo=22, color=GRIS):
    return "".join(t(x, y + i * cuerpo * 1.6, l, cuerpo, color) for i, l in enumerate(lineas))


def caja(x, y, w, h, color, r=20):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


paginas = []


def pagina(titulo, cuerpo, fondo=BLANCO):
    n = len(paginas) + 1
    cab = t(96, 130, titulo, 52, TINTA, 700) if titulo else ""
    pie = t(96, 950, "Inventa · Manual de identidad", 16) + t(1504, 950, str(n), 16, extra='text-anchor="end"') if titulo else ""
    paginas.append(escribe(f"manual/paginas/{n:02d}.svg",
                           documento(f'<rect width="{W}" height="{H}" fill="{fondo}"/>' + cab + cuerpo + pie, W, H)))


# 1 Portada
pagina("", modulos(1080, -40, 5, 10, 92, "#2D2766", VIOLETA)
       + pieza("horizontal-eslogan", "negativo", 110, 390, ancho=760)[0]
       + t(110, 900, "Manual de identidad visual · Versión 1.0", 22, LILA), TINTA)

# 2 Idea y personalidad
c = parrafo(96, 210, ["Inventa crea el software que todavía no existe.",
                      "Tres módulos representan lo conocido. El círculo es la pieza nueva:",
                      "ocupa su sitio y cambia el conjunto."], 26)
c += caja(96, 370, 560, 500, NUBE) + centrada("simbolo", "color", 376, 620, alto=300)
for i, (tit, des) in enumerate((("Ingeniosa", "Proponemos caminos que no estaban sobre la mesa."),
                                ("Clara", "Explicamos la tecnología sin jerga innecesaria."),
                                ("Fiable", "Lo que prometemos funciona y se puede mantener."))):
    y = 420 + i * 150
    c += f'<circle cx="760" cy="{y - 12}" r="14" fill="{MORADO}"/>' + t(800, y, tit, 34, TINTA, 700) + t(800, y + 44, des, 22)
pagina("La idea", c)

# 3 Versiones
c = parrafo(96, 190, ["La versión horizontal es la principal. Usa la apilada en formatos cuadrados o verticales."])
for i, (tipo, rot) in enumerate((("horizontal-eslogan", "Horizontal con eslogan"), ("horizontal", "Horizontal"),
                                 ("apilado-eslogan", "Apilado con eslogan"), ("apilado", "Apilado"),
                                 ("simbolo", "Símbolo"), ("palabra", "Nombre"))):
    x, y = 96 + (i % 3) * 478, 240 + (i // 3) * 345
    c += caja(x, y, 452, 285, NUBE)
    ancho_util = {"horizontal-eslogan": 380, "horizontal": 360, "apilado-eslogan": 250, "apilado": 240, "simbolo": 140, "palabra": 300}
    c += centrada(tipo, "color", x + 226, y + 142, ancho=ancho_util[tipo]) + t(x, y + 318, rot, 18, TINTA, 600)
pagina("Versiones del logotipo", c)

# 4 Color del logotipo
c = parrafo(96, 190, ["Elige la versión según el fondo. En una sola tinta, usa negro, blanco o morado."])
for i, (v, fondo, rot) in enumerate((("color", BLANCO, "Principal · sobre claro"), ("negativo", TINTA, "Negativo · sobre Tinta"),
                                     ("blanco", MORADO, "Blanco · sobre Morado"), ("morado", NUBE, "Una tinta · morado"),
                                     ("negro", BLANCO, "Una tinta · negro"), ("blanco", NEGRO, "Una tinta · blanco"))):
    x, y = 96 + (i % 3) * 478, 240 + (i // 3) * 345
    c += f'<rect x="{x}" y="{y}" width="452" height="285" rx="20" fill="{fondo}" stroke="#E4E0F0"/>'
    c += centrada("horizontal", v, x + 226, y + 142, ancho=340) + t(x, y + 318, rot, 18, TINTA, 600)
pagina("El logotipo en color", c)

# 5 Construcción y área de respeto
s = 2.2
ox, oy = 150, 300
c = parrafo(96, 190, ["Módulo M = 88 unidades. Separación entre módulos: 16. El círculo mide 92: un 4 % más, para que se vea del mismo tamaño."])
c += simbolo(TINTA, MORADO, ox, oy, s)
for v in (0, 88, 104, 192):
    c += f'<line x1="{ox + v * s}" y1="{oy - 30}" x2="{ox + v * s}" y2="{oy + 192 * s + 30}" stroke="{VIOLETA}" stroke-width="1" stroke-dasharray="5 5"/>'
for v in (0, 88, 104, 192):
    c += f'<line x1="{ox - 30}" y1="{oy + v * s}" x2="{ox + 192 * s + 30}" y2="{oy + v * s}" stroke="{VIOLETA}" stroke-width="1" stroke-dasharray="5 5"/>'
_, w, h = pieza("horizontal", "color", 0, 0, ancho=600)
m = 44 * w / composicion("horizontal", "color")[1]
x, y = 800, 420
c += f'<rect x="{x - m}" y="{y - m}" width="{w + 2 * m}" height="{h + 2 * m}" fill="{NUBE}" stroke="{MORADO}" stroke-dasharray="8 6"/>'
c += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{BLANCO}"/>' + pieza("horizontal", "color", x, y, ancho=600)[0]
c += t(x - m, y + h + m + 50, "Área de respeto", 24, TINTA, 700)
c += parrafo(x - m, y + h + m + 90, ["Deja libre, como mínimo, medio módulo (½ M) por cada lado.",
                                     "Los archivos de logos ya incluyen este margen."], 20)
pagina("Construcción y respiro", c)

# 6 Tamaños mínimos
c = parrafo(96, 190, ["Por debajo de estos tamaños se pierde legibilidad. Bajo 32 px usa el corte pequeño del símbolo."])
for i, (tipo, ancho, rot) in enumerate((("horizontal-eslogan", 240, "Con eslogan: 240 px · 50 mm"),
                                        ("horizontal", 110, "Horizontal: 110 px · 25 mm"),
                                        ("apilado", 72, "Apilado: 72 px · 18 mm"))):
    x = 96 + i * 478
    c += caja(x, 260, 452, 260, NUBE) + centrada(tipo, "color", x + 226, 390, ancho=ancho) + t(x, 556, rot, 18, TINTA, 600)
c += t(96, 660, "Símbolo para tamaños pequeños", 28, TINTA, 700)
x = 96
for n in (16, 24, 32, 48, 64, 128):
    c += simbolo_peq(TINTA, MORADO, x, 830 - n, n / 32) + t(x, 866, f"{n} px", 16)
    x += n + 70
c += parrafo(900, 750, ["Rejilla de 32 unidades: módulos de 14 y separación de 4,",
                        "para que los bordes caigan en píxeles enteros."], 20)
pagina("Tamaños mínimos", c)


def lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def cmyk(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    k = 1 - max(r, g, b)
    return " / ".join(str(round(100 * v)) for v in (*[(1 - x - k) / (1 - k) for x in (r, g, b)], k)) if k < 1 else "0 / 0 / 0 / 100"


# 7 Color
c = parrafo(96, 190, ["Morado identifica, Tinta estructura y los claros dan aire. El CMYK es orientativo: pide prueba de imprenta."])
colores = (("Morado", MORADO, BLANCO), ("Tinta", TINTA, BLANCO), ("Violeta", VIOLETA, TINTA),
           ("Lila", LILA, TINTA), ("Nube", NUBE, TINTA), ("Gris", GRIS, BLANCO))
x = 96
for (n, h, tc), w in zip(colores, (360, 360, 172, 172, 172, 172)):
    c += f'<rect x="{x}" y="240" width="{w}" height="360" fill="{h}"/>' + t(x + 20, 290, n, 26, tc, 700)
    c += t(x + 20, 520, h, 20, tc, 600) + t(x + 20, 550, "RGB " + " ".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5)), 14, tc)
    c += t(x + 20, 576, "CMYK " + cmyk(h), 14, tc)
    x += w
c += t(96, 690, "Combinaciones de texto (contraste WCAG)", 28, TINTA, 700)
for i, (a, b) in enumerate(((TINTA, BLANCO), (BLANCO, TINTA), (BLANCO, MORADO), (MORADO, BLANCO), (GRIS, NUBE), (LILA, TINTA))):
    x, y = 96 + (i % 3) * 478, 720 + (i // 3) * 90
    r = contraste(a, b)
    c += f'<rect x="{x}" y="{y}" width="452" height="74" rx="12" fill="{b}" stroke="#E4E0F0"/>'
    c += t(x + 24, y + 46, "Texto de ejemplo", 22, a, 600) + t(x + 428, y + 45, f"{r:.1f}:1 · {'AAA' if r >= 7 else 'AA' if r >= 4.5 else 'solo grande'}", 16, a, 500, 'text-anchor="end"')
pagina("Color", c)

# 8 Tipografía
c = parrafo(96, 190, ["Inter para todo. Es libre (SIL Open Font License) y se puede usar en web, apps e impresos."])
c += t(90, 440, "Aa", 230, MORADO, 700) + t(430, 320, "Inter", 72, TINTA, 700)
c += t(430, 380, "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ", 30, TINTA) + t(430, 430, "abcdefghijklmnñopqrstuvwxyz 0123456789 ¿?¡!", 30, TINTA)
for rot, ej, cuerpo, peso, y in (("Título · Bold 700", "Ideas que se programan", 56, 700, 590),
                                 ("Subtítulo · SemiBold 600", "Software a medida para tu negocio", 34, 600, 675),
                                 ("Texto · Regular 400", "Diseñamos, construimos y mantenemos productos digitales.", 24, 400, 755),
                                 ("Código · JetBrains Mono", "const idea = inventar();", 24, 400, 830)):
    c += t(96, y, rot, 18)
    c += t(430, y, ej, cuerpo, TINTA, peso, 'style="font-family:JetBrains Mono, monospace"' if "Mono" in rot else "")
pagina("Tipografía", c)

# 9 Sistema gráfico
c = parrafo(96, 190, ["La trama repite los módulos; cada círculo marca algo nuevo. Úsala en portadas y fondos, nunca detrás de texto pequeño."])
for i, n in enumerate(("claro", "oscuro", "morado")):
    base, acento, fondo = {"claro": ("#E9E3FD", MORADO, NUBE), "oscuro": ("#2D2766", VIOLETA, TINTA), "morado": ("#8B4CF0", LILA, MORADO)}[n]
    x = 96 + i * 478
    c += caja(x, 240, 452, 380, fondo) + modulos(x + 30, 256, 5, 4, 70, base, acento)
c += t(96, 700, "Recursos", 28, TINTA, 700)
c += caja(96, 730, 88, 88, TINTA) + t(96, 858, "Módulo: contenedor", 18)
c += f'<circle cx="382" cy="774" r="46" fill="{MORADO}"/>' + t(336, 858, "Pieza: destacar", 18)
c += caja(576, 744, 260, 60, MORADO, 14) + t(706, 782, "Empezar", 22, BLANCO, 600, 'text-anchor="middle"') + t(576, 858, "Botón: radio ≈ ¼ de la altura", 18)
c += f'<circle cx="970" cy="762" r="9" fill="{MORADO}"/>' + t(992, 770, "Novedad en tu producto", 22, TINTA, 600) + t(960, 858, "Viñeta: un círculo, no una raya", 18)
pagina("Sistema gráfico", c)

# 10 Voz
c = parrafo(96, 190, ["Frases cortas, verbos concretos y tuteo. Se promete solo lo que se puede entregar."])
for i, (tit, lineas) in enumerate((("Decimos", ["«Cuéntanos qué te falta. Lo construimos.»", "«Primera versión en tus manos cuanto antes.»", "«Si algo no conviene, te lo decimos.»"]),
                                   ("Evitamos", ["«Soluciones 360° disruptivas.»", "«Sinergias tecnológicas de vanguardia.»", "«Líderes absolutos del sector.»"]))):
    x = 96 + i * 720
    c += caja(x, 250, 688, 330, NUBE) + t(x + 40, 320, tit, 34, MORADO if i == 0 else GRIS, 700) + parrafo(x + 40, 390, lineas, 26, TINTA)
c += t(96, 700, "Eslogan", 28, TINTA, 700) + t(96, 790, ESLOGAN, 56, MORADO, 700)
c += t(96, 850, "Siempre completo, con la coma y el punto final. No lo traduzcas ni lo reescribas en cada pieza.", 22)
pagina("Voz", c)

# 11 Usos incorrectos
c = parrafo(96, 190, ["Usa los archivos originales. No redibujes ni recompongas el logotipo."])


def mal(i, rot, contenido, fondo=NUBE):
    x, y = 96 + (i % 3) * 478, 240 + (i // 3) * 345
    return (caja(x, y, 452, 285, fondo) + f'<g transform="translate({x + 226} {y + 142})">{contenido}</g>'
            + f'<path d="M{x + 404} {y + 22}l24 24m0-24l-24 24" stroke="#DC2626" stroke-width="5"/>' + t(x, y + 318, rot, 18, TINTA, 600))


logo = centrada("horizontal", "color", 0, 0, ancho=320)
c += mal(0, "No lo deformes", f'<g transform="scale(1 1.6)">{logo}</g>')
c += mal(1, "No lo gires", f'<g transform="rotate(-14)">{logo}</g>')
otros = logo.replace(TINTA, "#0F766E").replace(MORADO, "#F59E0B")
c += mal(2, "No cambies los colores", otros)
c += mal(3, "No uses la versión color sobre morado", logo, MORADO)
c += mal(4, "No añadas sombras ni efectos", f'<g opacity="0.3" transform="translate(9 11)">{logo}</g>{logo}')
_, w, h = pieza("simbolo", "color", 0, 0, alto=80)
c += mal(5, "No separes ni reordenes las piezas", simbolo(TINTA, TINTA, -200, -50, 0.5) + nombre(80, -40, 30, MORADO, TINTA)[0])
pagina("Usos incorrectos", c)

# 12 Papelería
def imagen(ruta, x, y, w, h, ajuste="meet"):
    datos = base64.b64encode((RAIZ / ruta).read_bytes()).decode()
    mime = "png" if ruta.endswith("png") else "jpeg"
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid {ajuste}" '
            f'href="data:image/{mime};base64,{datos}"/>')


c = parrafo(96, 190, ["Tarjetas de 85 × 55 mm, hoja A4 y plantilla de presentación. Los datos de contacto son de ejemplo."])
c += caja(96, 240, 1408, 650, NUBE)
c += imagen("papeleria/hoja-membretada.png", 130, 265, 420, 600)
c += imagen("papeleria/tarjeta-frente.png", 590, 275, 420, 282) + imagen("papeleria/tarjeta-dorso.png", 590, 575, 420, 282)
for i, n in enumerate(("1-portada", "2-contenido", "3-cierre")):
    c += imagen(f"presentacion/{n}.png", 1050, 275 + i * 200, 420, 190)
pagina("Papelería y presentación", c)

# 13+ Maquetas
fotos = sorted((RAIZ / "maquetas").glob("*.[jp][pn]g"))
for ini in range(0, len(fotos), 4):
    c = parrafo(96, 190, ["Simulaciones generadas con IA para visualizar la marca. No son artes finales."])
    for i, f in enumerate(fotos[ini:ini + 4]):
        alto = 330 if len(fotos[ini:ini + 4]) > 2 else 640
        c += imagen(f"maquetas/{f.name}", 96 + (i % 2) * 712, 240 + (i // 2) * 345, 696, alto)
    pagina("Aplicaciones", c)

subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(RAIZ / "manual/Inventa-manual-de-identidad.pdf"), *map(str, paginas)], check=True)
for p in paginas:
    rsvg(p, f"manual/paginas/{p.stem}.png", "-w", "800")

escribe("LEEME.md", f"""# Inventa · Identidad visual

**Eslogan:** {ESLOGAN}

| Carpeta | Contenido |
|---|---|
| `manual/` | Manual de identidad en PDF |
| `logos/` | 6 composiciones × 5 versiones de color, en SVG, PDF y PNG |
| `iconos/` | Favicon, icono de app, iconos web, `site.webmanifest` y `head.html` |
| `grafica/` | Tramas de módulos |
| `redes/` | Avatar, portadas e imagen para compartir |
| `tokens/` | Colores en CSS |
| `papeleria/` | Tarjetas, hoja membretada y firma de correo |
| `presentacion/` | Plantilla de 3 diapositivas |
| `maquetas/` | Simulaciones generadas con IA |

Colores principales: Morado `{MORADO}` · Tinta `{TINTA}`. Tipografía: Inter.

Los SVG son los archivos maestros (texto convertido a trazados, editables en Inkscape).
Los PDF son RGB. `python3 generar.py` vuelve a generar todo y sobrescribe los cambios hechos a mano.

Pendiente: búsqueda de marcas registradas (nombre y símbolo) y prueba de imprenta.
""")
print("listo")
