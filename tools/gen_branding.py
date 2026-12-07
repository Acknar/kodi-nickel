#!/usr/bin/env python3
"""Icône (1080x1080) et fond (1920x1080) de l'extension skin.nickel : fond sombre, mot « Nickel » en Inter Bold,
barre oblique en métal nickel (calque docs/maquettes/calques/metal_slash.png teinté). Usage : python3 -I tools/gen_branding.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "skin.nickel/resources"
FONT = ROOT / "skin.nickel/fonts/Inter/Inter-Bold.ttf"
SLASH = ROOT / "skin.nickel/media/nickel/metal_slash.png"
BG = (12, 12, 11)
WHITE = (235, 237, 238)
ACCENT = (218, 212, 198)


def tinted_slash(h):
    s = Image.open(SLASH).convert("RGBA")
    s = s.resize((int(s.width * h / s.height), h), Image.LANCZOS)
    r, g, b, a = s.split()
    gray = Image.merge("RGB", (r, g, b)).convert("L")
    col = Image.merge("RGB", [gray.point(lambda v, c=c: min(255, v * c // 212)) for c in ACCENT])
    col.putalpha(a)
    return col


def vignette(w, h):
    base = Image.new("RGB", (w, h), BG)
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse([w * 0.15, h * 0.1, w * 0.85, h * 0.95], fill=40)
    glow = glow.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    return Image.composite(Image.new("RGB", (w, h), (34, 34, 32)), base, glow)


def mark(w, h, size, path):
    im = vignette(w, h)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONT), size)
    word = "Nickel"
    tw = d.textlength(word, font=f)
    sl = tinted_slash(int(size * 1.05))
    gap = int(size * 0.18)
    total = sl.width + gap + tw
    x = (w - total) / 2
    y = h / 2
    im.paste(sl, (int(x), int(y - sl.height / 2)), sl)
    d.text((x + sl.width + gap, y), word, font=f, fill=WHITE, anchor="lm")
    im.save(path, quality=92)


if __name__ == "__main__":
    mark(1080, 1080, 230, OUT / "icon.png")
    mark(1920, 1080, 190, OUT / "fanart.jpg")
    print("icône et fond écrits dans", OUT)
