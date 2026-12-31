#!/usr/bin/env python3
"""Galería comparativa de las dos propuestas moradas de Inventa."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
DIR = BASE / "marca" / "nano-banana" / "morado"
OUT = DIR / "comparativa-morado.png"
INTER = "/usr/share/fonts/inter/InterVariable.ttf"

CREAM = "#FAF7F2"
NAVY = "#1E1B4B"
SLATE = "#51606F"
PURPLE = "#7C3AED"
BORDER = "#E7E0D6"

ITEMS = [
    ("A", "CIRCUITO V", "La v es una traza de circuito con nodos morados.", "propuesta-a-circuito-v.jpg"),
    ("B", "CHISPA VIOLETA", "Icono con degradado morado y la i-chispa blanca + wordmark.", "propuesta-b-chispa-violeta.jpg"),
]

M = 48
CARD_W, CARD_H = 640, 480
GAP = 32
TOP = 112
CAP_H = 88
W = M * 2 + CARD_W * len(ITEMS) + GAP * (len(ITEMS) - 1)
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
d.text((M + 178, 42), "Dos propuestas desde cero — paleta morada", font=font(22, "Medium"), fill=SLATE)
d.text((W - M, 40), "Si no existe, se inventa.", font=font(20, "SemiBold"), fill=PURPLE, anchor="ra")

for i, (num, title, sub, fname) in enumerate(ITEMS):
    x = M + i * (CARD_W + GAP)
    y = TOP
    d.rectangle([x, y, x + CARD_W - 1, y + CARD_H - 1], fill="#FFFFFF", outline=BORDER, width=1)
    fit(canvas, Image.open(DIR / fname), x + 8, y + 8, CARD_W - 16, CARD_H - 16)
    cy = y + CARD_H + 16
    d.text((x, cy), num, font=font(22, "ExtraBold"), fill=PURPLE)
    d.text((x + 36, cy - 2), title, font=font(22, "Bold"), fill=NAVY)
    d.text((x + 36, cy + 28), sub, font=font(16, "Regular"), fill=SLATE)

canvas.save(OUT, optimize=True)
print("Galería creada:", OUT, canvas.size)
