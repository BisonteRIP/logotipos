#!/usr/bin/env python3
"""Comparativa de la Propuesta A: imagen original de Nano Banana 3 vs SVG vectorial."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
MORADO = BASE / "marca" / "nano-banana" / "morado"
EXP = BASE / "exports" / "morado"
OUT = MORADO / "comparativa-a-ia-vs-svg.png"
INTER = "/usr/share/fonts/inter/InterVariable.ttf"

CREAM = "#FAF7F2"
NAVY = "#1E1B4B"
SLATE = "#51606F"
PURPLE = "#7B3AF0"
BORDER = "#E7E0D6"

ITEMS = [
    ("Nano Banana 3 (referencia IA)", MORADO / "propuesta-a-circuito-v.jpg"),
    ("SVG vectorial (limpio, editable en Inkscape)", EXP / "preview-propuesta-a-circuito-v.png"),
]

M = 48
CARD_W, CARD_H = 720, 540
GAP = 32
TOP = 118
CAP_H = 56
W = M * 2 + CARD_W * len(ITEMS) + GAP
H = TOP + CARD_H + CAP_H + M


def font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(INTER, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def fit(canvas: Image.Image, src: Image.Image, x: int, y: int, w: int, h: int) -> None:
    src = src.convert("RGB")
    scale = min(w / src.width, h / src.height)
    nw, nh = max(1, round(src.width * scale)), max(1, round(src.height * scale))
    resized = src.resize((nw, nh), Image.LANCZOS)
    canvas.paste(resized, (x + (w - nw) // 2, y + (h - nh) // 2))


canvas = Image.new("RGB", (W, H), CREAM)
d = ImageDraw.Draw(canvas)

d.text((M, 34), "INVENTA", font=font(34, "ExtraBold"), fill=NAVY)
d.text((M + 178, 42), "Propuesta A · Circuito V — IA vs SVG", font=font(22, "Medium"), fill=SLATE)
d.text((W - M, 40), "Si no existe, se inventa.", font=font(20, "SemiBold"), fill=PURPLE, anchor="ra")

for i, (cap, path) in enumerate(ITEMS):
    x = M + i * (CARD_W + GAP)
    y = TOP
    d.text((x, y - 24), cap, font=font(16, "SemiBold"), fill=SLATE)
    d.rectangle([x, y, x + CARD_W - 1, y + CARD_H - 1], fill="#FFFFFF", outline=BORDER, width=1)
    fit(canvas, Image.open(path), x + 8, y + 8, CARD_W - 16, CARD_H - 16)

canvas.save(OUT, optimize=True)
print("Comparativa creada:", OUT, canvas.size)
