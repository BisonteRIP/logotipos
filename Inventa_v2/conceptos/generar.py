from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib.instancer import instantiateVariableFont

INK, MOR = "#1F1B4B", "#7C3AED"
VAR = "/usr/share/fonts/inter/InterVariable.ttf"

def texto(s, size, x, y, wght, track=0, fill=INK):
    f = instantiateVariableFont(TTFont(VAR), {"wght": wght, "opsz": 32})
    gs, cmap = f.getGlyphSet(), f.getBestCmap()
    k = size / f["head"].unitsPerEm
    d = []
    for c in s:
        g = gs[cmap[ord(c)]]
        p = SVGPathPen(gs)
        g.draw(TransformPen(p, (k, 0, 0, -k, x, y)))
        d.append(p.getCommands())
        x += g.width * k + track * size
    return f'<path fill="{fill}" d="{"".join(d)}"/>', x - track * size

def svg(name, body, w=256, h=256):
    open(name, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h}"><title>Inventa</title>{body}</svg>\n')

simbolos = {
 "a": f'<g fill="{INK}"><rect x="36" y="36" width="84" height="84" rx="16"/><rect x="36" y="136" width="84" height="84" rx="16"/><rect x="136" y="136" width="84" height="84" rx="16"/></g><circle cx="178" cy="78" r="42" fill="{MOR}"/>',
 "b": f'<rect x="24" y="24" width="208" height="208" rx="52" fill="{MOR}"/><path fill="#fff" d="M76 60H112Q122 60 128 68Q134 60 144 60H180V82H144Q139 82 139 88V168Q139 174 144 174H180V196H144Q134 196 128 188Q122 196 112 196H76V174H112Q117 174 117 168V88Q117 82 112 82H76Z"/>',
 "c": f'<path fill="{INK}" d="M94 126L162 92V224H94Z"/><path fill="{MOR}" d="M94 66L162 32V72L94 106Z"/>',
}
for k, s in simbolos.items():
    svg(f"{k}-simbolo.svg", s)
    if k == "b":
        word, end = texto("inventa", 132, 24, 150, 600)
        body = word + f'<rect x="{end+14:.0f}" y="50" width="14" height="112" fill="{MOR}"/>'
        w = end + 52
    else:
        word, end = texto("inventa", 132, 280, 150, 700, -0.03)
        body = s + word
        w = end + 32
    tag, tend = texto("Si no existe, lo inventamos.", 34, 24 if k == "b" else 284, 208, 500, 0, "#5B5675")
    svg(f"{k}-logo.svg", body + tag, max(w, tend + 24), 256)
