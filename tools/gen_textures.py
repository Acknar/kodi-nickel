#!/usr/bin/env python3
"""Génère les textures d'accent du skin Nickel (blanc uni, teinté par la couleur d'accent : colordiffuse).

Barre oblique et séparateurs « / », barre de progression, chevron, anneau du transfert. Relancer le script redonne
exactement les mêmes images. (L'aspect « nickel patiné » d'origine, calques metal_*, a été retiré le 7 décembre 2026 :
l'historique git le conserve.)

Usage : python3 -I tools/gen_textures.py <dossier_sortie>
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def save_rgba(rgb, alpha, path):
    a = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(np.dstack([rgb, a]), "RGBA").save(path, optimize=True)


def rounded_mask(w, h, r, inset=0):
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        [inset * 4, inset * 4, w * 4 - 1 - inset * 4, h * 4 - 1 - inset * 4],
        radius=r * 4, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255.0


def white(h, w):
    return np.full((h, w, 3), 255, np.uint8)


# Séparateurs personnalisables (Apparence) : forme x épaisseur x taille.
# Même toile que la barre oblique d'origine (80x128) : « grande » = taille d'origine, rien ne bouge à l'écran.
SEP_SHAPES = ("slash", "dash", "star", "dot", "square")
SEP_WEIGHTS = {"fine": 0.55, "normal": 1.0, "bold": 1.5}
SEP_SIZES = {"s": 0.6, "m": 0.8, "l": 1.0}


def sep_mask(shape, weight, size, w=80, h=128):
    """Formes à bords droits (pas d'extrémités arrondies), sauf le point."""
    k = 4
    m = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(m)
    cx, cy = w * k / 2, h * k / 2
    st = 22 * k * SEP_WEIGHTS[weight] * SEP_SIZES[size]   # trait (la barre d'origine fait ~22 px sur 128)
    sz = SEP_SIZES[size]

    def bar(angle_deg, half_len, width):
        """Rectangle plein (bouts coupés droits) centré, orienté selon angle_deg."""
        t = math.radians(angle_deg)
        ux, uy = math.cos(t), -math.sin(t)          # axe du trait
        px, py = -uy, ux                            # perpendiculaire
        hw = width / 2
        pts = [(cx + ux * half_len + px * hw, cy + uy * half_len + py * hw),
               (cx + ux * half_len - px * hw, cy + uy * half_len - py * hw),
               (cx - ux * half_len - px * hw, cy - uy * half_len - py * hw),
               (cx - ux * half_len + px * hw, cy - uy * half_len + py * hw)]
        d.polygon(pts, fill=255)

    if shape == "slash":
        # parallélogramme coupé à l'horizontale, comme la barre oblique d'origine (pente ~71°)
        ang = math.radians(71.0)
        hh = (h * k / 2 - 2 * k) * sz
        tw = st / math.sin(ang)
        dx = hh / math.tan(ang)
        tw = min(tw, 2 * (w * k / 2 - 5 * k - dx))     # reste dans la toile (épaisse, grande)
        d.polygon([(cx - dx - tw / 2, cy + hh), (cx - dx + tw / 2, cy + hh),
                   (cx + dx + tw / 2, cy - hh), (cx + dx - tw / 2, cy - hh)], fill=255)
    elif shape == "dash":
        bar(0, 30 * k * sz, st)
    elif shape == "star":
        sw = 13 * k * sz * SEP_WEIGHTS[weight]
        rr = min(34 * k * sz, (w * k / 2 - 6 * k) / 0.866 - sw * 0.5)
        for a in (90, 30, 150):
            bar(a, rr, sw)
    elif shape in ("dot", "square"):
        rr = 17 * k * sz * {"fine": 1.0, "normal": 1.0, "bold": 1.3}[weight]
        box = [cx - rr, cy - rr, cx + rr, cy + rr]
        (d.ellipse if shape == "dot" else d.rectangle)(box, fill=255)
        if weight == "fine":   # contour seul
            ri = rr - 6 * k * sz
            (d.ellipse if shape == "dot" else d.rectangle)([cx - ri, cy - ri, cx + ri, cy + ri], fill=0)
    return np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255.0


def separators(out):
    out = Path(out) / "sep"
    out.mkdir(parents=True, exist_ok=True)
    w, h = 80, 128
    n = 0
    for shape in SEP_SHAPES:
        for weight in SEP_WEIGHTS:
            for size in SEP_SIZES:
                mask = sep_mask(shape, weight, size)
                name = f"{shape}_{weight}_{size}.png"
                save_rgba(white(h, w), mask, out / f"flat_{name}")
                n += 1
    print(n, "séparateurs écrits dans", out)


def transfer_disks(out):
    """Anneau du transfert avant lecture (téléchargement en cours), de 0 à 100 % par pas de 5 %."""
    out = Path(out) / "transfer"
    out.mkdir(parents=True, exist_ok=True)
    for step in range(21):
        image = Image.new("RGBA", (256, 256))
        draw = ImageDraw.Draw(image)
        draw.ellipse((4, 4, 251, 251), fill=(18, 19, 20, 200))
        draw.ellipse((32, 32, 223, 223), outline=(110, 115, 118, 230), width=18)
        if step:
            draw.arc((32, 32, 223, 223), -90, -90 + step * 18, fill=(235, 237, 238, 255), width=18)
        image.resize((64, 64), Image.Resampling.LANCZOS).save(out / f"disk-{step:02d}.png")


def main(out):
    """Éléments d'accent en blanc uni (flat_*.png), teintés par l'accent dans le skin."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    transfer_disks(out)
    from PIL import ImageFont
    font_path = Path(__file__).resolve().parent.parent / "skin.nickel/fonts/Inter/Inter-Black.ttf"

    # 1. Barre oblique séparatrice « / » (entre les boutons texte), en gras
    w, h = 80, 128
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).text((w * 2, h * 2), "/", font=ImageFont.truetype(str(font_path), 150 * 4),
                           fill=255, anchor="mm")
    mask = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255.0
    save_rgba(white(h, w), mask, out / "flat_slash.png")

    # 2. Barre de progression / curseur de position : 1024x16, bouts arrondis (9-slice 8 px)
    w, h = 1024, 16
    save_rgba(white(h, w), rounded_mask(w, h, 7), out / "flat_bar.png")

    # 3. Pastille ronde (vu, classification) : 128x128
    w = h = 128
    dm = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(dm).ellipse([0, 0, w * 4 - 1, h * 4 - 1], fill=255)
    disc = np.asarray(dm.resize((w, h), Image.LANCZOS), np.float32) / 255.0
    save_rgba(white(h, w), disc, out / "flat_disc.png")

    Image.open(out / "flat_disc.png").resize((28, 28), Image.Resampling.LANCZOS).save(out / "slider_nib.png")

    # 4. Chevron bas « ∨ » : même échelle et même trait (24 px pour 128 px) que la barre oblique
    w, h = 168, 96
    m = Image.new("L", (w * 4, h * 4), 0)
    st = 24 * 4
    ImageDraw.Draw(m).line([(st, st * 0.8), (w * 2, h * 4 - st * 0.9), (w * 4 - st, st * 0.8)],
                           fill=255, width=st, joint="curve")
    mask = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255.0
    save_rgba(white(h, w), mask, out / "flat_chevron.png")

    print("textures écrites dans", out)


if __name__ == "__main__":
    dest = sys.argv[1] if len(sys.argv) > 1 else "build/textures"
    main(dest)
    separators(dest)
