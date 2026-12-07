#!/usr/bin/env python3
"""Maquette 22 (animée) : l'accès rapide de l'accueil devient le début de la présentation en rangées.

Construite sur de vraies captures de la TV (docs/maquettes/v3/22-captures, 1280 x 720) : accès rapide actuel (photo
plein écran, présentation du titre, vignettes) pour Reprendre et Plus tard, présentation en rangées actuelle pour les
rangées de la bibliothèque ; ajoutés : loupe, paramètres, arrêt dans l'en-tête de l'accès rapide.

Haut / Bas ne servent qu'aux rangées. Retour (ou Menu) depuis une rangée : l'en-tête (catégories dans l'accès
rapide, options Tous / Genres / Trier / loupe / affichage dans la bibliothèque) ; Retour depuis l'en-tête : le menu
principal ; Haut depuis l'en-tête des catégories : loupe, paramètres, arrêt.

Usage : python3 -I tools/animation_fusion.py  ->  docs/maquettes/v3/22-fusion.mp4, 22-fusion.gif, 22-fusion.jpg
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "docs/maquettes/v3"
SRC = V3 / "22-captures"
FONTS = ROOT / "skin.nickel/fonts/Inter"
MEDIA = ROOT / "skin.nickel/media/nickel"
W, H, CAP = 1280, 720, 64                      # image, bande de légende
FPS = 30
LIGHT = (235, 237, 238)
GREY = (150, 151, 151)
ACCENT = (218, 212, 198)
BG = (12, 12, 11)
CATS = ["Films", "Séries", "TV", "Streaming", "YouTube", "Web", "Apps"]
HEAD_CY = 55                                    # centre vertical de l'en-tête (y = 82 en 1920 x 1080)
ROWS_Y = 313                                    # haut des rangées (y = 470 en 1920 x 1080)
STEP = 243                                      # pas d'une rangée (364)


def font(weight, size):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.ttf"), size)


def ease(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def load(name):
    return Image.open(SRC / f"{name}.jpg").convert("RGB").resize((W, H))


def size_for(weight, word, width):
    """Taille de police donnant cette largeur (mesurée sur une capture)."""
    for s in range(10, 80):
        if font(weight, s).getlength(word) >= width:
            return s
    return 80


# en-tête : mêmes tailles et espacements que l'en-tête des rangées (mesurés sur la capture C2 : « Films » en gras
# 81 px, « Tous » 75 px, 34 px entre un mot et le point, 35 px après)
BOLD = size_for("Bold", "Films", 81)
SEMI = size_for("SemiBold", "Tous", 75)
GAP_A, GAP_B, DOT = 19, 20, 9           # resserré : les 7 catégories tiennent avant la loupe (filtres : 34, 35)
HOME_MENU_W = 864                               # largeur du menu centré de l'accueil (capture A_films)


def dot(size=9):
    im = Image.open(MEDIA / "sep/flat_dot_normal_l.png").convert("RGBA").resize((size, size), Image.LANCZOS)
    col = Image.new("RGBA", im.size, ACCENT + (255,))
    col.putalpha(im.getchannel("A"))
    return col


def icon(name, h, bold=False):
    im = Image.open(MEDIA / f"icons/osd_{name}{'_bold' if bold else ''}.png").convert("RGBA")
    im = im.resize((h, h), Image.LANCZOS)
    col = Image.new("RGBA", im.size, LIGHT + (255,))
    col.putalpha(im.getchannel("A"))
    return col


def clean_band(im, x0, x1, y0, y1):
    """Efface le texte d'une bande (en-tête) : chaque colonne est remplie en fondu entre ses pixels juste au-dessus
    et juste au-dessous de la bande (fonds sombres et flous : invisible à l'œil)."""
    out = im.copy()
    px, po = im.load(), out.load()
    for x in range(x0, x1):
        a, b = px[x, max(0, y0 - 2)], px[x, min(H - 1, y1 + 2)]
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0)
            po[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return out


def text_layer(im, box, lo=45, hi=150):
    """Calque du texte clair d'une zone sombre (alpha d'après la luminance)."""
    crop = im.crop(box)
    lum = crop.convert("L").point(lambda v: 0 if v < lo else 255 if v > hi else int((v - lo) * 255 / (hi - lo)))
    layer = Image.new("RGBA", crop.size, LIGHT + (0,))
    layer.putalpha(lum)
    return layer


CAT_SCALE = 0.93                                # 7 catégories + loupe, paramètres, arrêt, horloge sur une ligne


def categories(im, active, x=53, cy=HEAD_CY, scale=CAT_SCALE, alpha=1.0, focus=False):
    """Menu des catégories (en-tête de l'accès rapide) : catégorie active en gras, les autres en gris, points."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    sep = dot(max(4, round(DOT * scale)))
    for n, c in enumerate(CATS):
        on = c == active
        f = font("Bold" if on else "SemiBold", max(8, round((BOLD if on else SEMI) * scale * (1.1 if on and focus else 1))))
        col = LIGHT if on else GREY
        top = cy - f.getbbox("Ag")[3] / 2 - 1
        d.text((x, top), c, font=f, fill=col + (round(255 * alpha),))
        x += f.getlength(c)
        if n < len(CATS) - 1:
            x += GAP_A * scale
            s = sep.copy()
            s.putalpha(s.getchannel("A").point(lambda v: round(v * alpha)))
            lay.alpha_composite(s, (round(x), round(cy - sep.height / 2 + 1)))
            x += sep.width + GAP_B * scale
    out = im.convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")


def menu_width(scale=1.0):
    w = 0
    for n, c in enumerate(CATS):
        on = c == "Films"
        w += font("Bold" if on else "SemiBold", round((BOLD if on else SEMI) * scale)).getlength(c)
        if n < len(CATS) - 1:
            w += (GAP_A + DOT + GAP_B) * scale
    return w


def clock(im, text):
    d = ImageDraw.Draw(im)
    f = font("SemiBold", size_for("SemiBold", text, 76))
    d.text((1223, HEAD_CY + 1), text, font=f, fill=LIGHT, anchor="rm")
    return im


def home_icons(im, focus=None, clock_text="14:51"):
    out = im.convert("RGBA")
    for name, x in (("search", 976), ("settings", 1033), ("power", 1091)):
        f = name == focus
        ic = icon(name, 40 if f else 31, bold=f)
        out.alpha_composite(ic, (x + 15 - ic.width // 2, 53 - ic.height // 2))
    return clock(out.convert("RGB"), clock_text)


def quick(name, active, focus_cat=False, focus_icon=None):
    """Rangées du haut : capture des rangées, en-tête recomposé (catégories, icônes de l'accueil, horloge)."""
    im = clean_band(load(name), 0, 1250, 24, 86)
    im = categories(im, active, focus=focus_cat)
    return home_icons(im, focus_icon, "14:52" if name.startswith("S") else "14:51")


def with_header(im, header_src):
    """Capture dont l'en-tête est remplacé par celui d'une autre capture (même fond sombre)."""
    layer = text_layer(header_src, (0, 24, W, 86))
    out = clean_band(im, 0, 1250, 24, 86).convert("RGBA")
    out.alpha_composite(layer, (0, 24))
    return out.convert("RGB")


def clean_home(im):
    """Accueil sans son menu ni son chevron (ils sont redessinés pendant le glissement)."""
    im = clean_band(im, 0, W, 336, 392)
    return clean_band(im, 590, 690, 650, 712)


# ------------------------------------------------------------------ accès rapide (captures réelles)
# en-tête de l'accès rapide (menu de l'accueil réduit) mesuré sur Q_films0 : « Films » gras 78 px, « Séries » 70 px,
# 14 px avant le point, 15 px après ; centre vertical y = 54
Q_BOLD = size_for("Bold", "Films", 78)
Q_SEMI = size_for("SemiBold", "Séries", 70)
Q_GAP_A, Q_GAP_B, Q_X = 14, 15, 57


def q_menu(im, active, x=Q_X, cy=54, scale=1.0, alpha=1.0):
    """Menu des catégories dessiné aux tailles de l'accès rapide (pour le glissement depuis l'accueil)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    sep = dot(max(4, round(DOT * scale)))
    a8 = round(255 * alpha)
    for n, c in enumerate(CATS):
        on = c == active
        f = font("Bold" if on else "SemiBold", max(8, round((Q_BOLD if on else Q_SEMI) * scale)))
        d.text((x, cy), c, font=f, fill=(LIGHT if on else GREY) + (a8,), anchor="lm")
        x += f.getlength(c)
        if n < len(CATS) - 1:
            x += Q_GAP_A * scale
            s2 = sep.copy()
            s2.putalpha(s2.getchannel("A").point(lambda v: round(v * alpha)))
            lay.alpha_composite(s2, (round(x), round(cy - sep.height / 2 + 1)))
            x += sep.width + Q_GAP_B * scale
    out = im.convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")


def q_width(scale=1.0):
    w = 0
    for n, c in enumerate(CATS):
        w += font("Bold" if c == "Films" else "SemiBold", round((Q_BOLD if c == "Films" else Q_SEMI) * scale)).getlength(c)
        if n < len(CATS) - 1:
            w += (Q_GAP_A + DOT + Q_GAP_B) * scale
    return w


def q_icons(im, focus=None):
    """Loupe, paramètres, arrêt à gauche de l'horloge (comme sur l'accueil)."""
    out = im.convert("RGBA")
    for name, x in (("search", 976), ("settings", 1033), ("power", 1091)):
        f = name == focus
        ic = icon(name, 40 if f else 31, bold=f)
        out.alpha_composite(ic, (x + 15 - ic.width // 2, 54 - ic.height // 2))
    return out.convert("RGB")


def q_focus(im, word, x0, x1):
    """Catégorie au focus : un peu plus grande (zoom de l'en-tête)."""
    f = font("Bold", round(Q_BOLD * 1.12))
    out = im.copy()
    d = ImageDraw.Draw(out)
    d.text(((x0 + x1) / 2, 54), word, font=f, fill=LIGHT, anchor="mm")
    return out


def clean_home(im):
    """Accueil sans son menu ni son chevron (ils sont redessinés pendant le glissement)."""
    im = clean_band(im, 0, W, 336, 392)
    return clean_band(im, 590, 690, 650, 712)


def frames():
    A = load("A_films")
    A_clean = clean_home(A)
    QF0, QF1, QS0 = (q_icons(load(n)) for n in ("Q_films0", "Q_films1", "Q_series0"))
    QF0f = q_focus(QF0, "Films", 57, 135)
    QS0f = q_focus(QS0, "Séries", 153, 247)
    QS0i = q_icons(load("Q_series0"), focus="search")
    C2, C3 = load("C2"), load("C3")
    A_ser = load("A_series")
    # Retour (ou Menu) depuis un genre : l'en-tête des options au focus (vraies captures : Tous, Genres, Trier, loupe,
    # affichage), les rangées restent où elles étaient
    HDR = {k: with_header(C3, load(f"H_{k}")) for k in (4501, 4502, 4503, 4512, 4511)}

    out = []                                                # (image, légende)

    def hold(im, sec, cap):
        out.extend([(im, cap)] * round(sec * FPS))

    def lower(a_low, b_low, t, slide):
        """Zone des rangées : a part (glisse de -slide, s'efface), b arrive (glisse depuis +slide, apparaît)."""
        canvas = Image.new("RGB", a_low.size, BG)
        canvas.paste(a_low, (0, round(-slide * t)), Image.new("L", a_low.size, round(255 * (1 - t))))
        canvas.paste(b_low, (0, round(slide * (1 - t))), Image.new("L", b_low.size, round(255 * t)))
        return canvas

    def blend(a, b, sec, cap, slide=0, rows_y=ROWS_Y):
        n = round(sec * FPS)
        for i in range(1, n + 1):
            t = ease(i / n)
            im = Image.blend(a, b, t)
            if slide:
                im.paste(lower(a.crop((0, rows_y, W, H)), b.crop((0, rows_y, W, H)), t, slide), (0, rows_y))
            out.append((im, cap))

    # masque des parties de la photo cachées dans la présentation en rangées : tout sauf le panneau du haut à droite
    # (image à partir de x = 620, fondu vers la gauche sur 800 px ; fondu du bas de y = 300 à 470, en 1920 x 1080)
    from PIL import ImageChops
    px0, px1 = 413, 413 + 533
    py0, py1 = 200, ROWS_Y
    hor = Image.new("L", (W, H))
    hor.putdata([255 if x < px0 else 0 if x > px1 else round(255 * (px1 - x) / (px1 - px0))
                 for y in range(H) for x in range(W)])
    ver = Image.new("L", (W, H))
    ver.putdata([0 if y < py0 else 255 if y > py1 else round(255 * (y - py0) / (py1 - py0))
                 for y in range(H) for x in range(W)])
    HIDDEN = ImageChops.lighter(hor, ver)                  # 255 = caché, 0 = reste visible (panneau)

    def darken_into_rows(a, b, sec, cap):
        """Accès rapide -> bibliothèque : seules les parties de la photo qui seront cachées (gauche, bas)
        s'assombrissent, le haut à droite reste et devient le panneau ; l'en-tête reste ; puis la présentation en
        rangées apparaît et ses rangées montent."""
        n = round(sec * FPS)
        dark = Image.new("RGB", a.size, BG)

        def smooth(x):
            x = min(1.0, max(0.0, x))
            return x * x * (3 - 2 * x)

        for i in range(1, n + 1):
            t = i / n
            u = smooth(t / 0.6)
            canvas = Image.composite(dark, a, HIDDEN.point(lambda m: round(m * 0.95 * u)))
            canvas.paste(a.crop((0, 0, W, 86)), (0, 0))   # l'en-tête reste
            v = smooth((t - 0.5) / 0.5)
            b_shift = Image.new("RGB", (W, H), BG)
            b_shift.paste(b.crop((0, 0, W, ROWS_Y)), (0, 0))
            b_shift.paste(b.crop((0, ROWS_Y, W, H)), (0, ROWS_Y + round(STEP * (1 - v))))
            out.append((Image.blend(canvas, b_shift, v), cap))

    def glide(sec, cap):
        """Accueil -> accès rapide : le menu glisse du centre vers l'en-tête, la photo et Reprendre apparaissent."""
        n = round(sec * FPS)
        s0 = HOME_MENU_W / q_width(1.0)
        x0 = (W - q_width(s0)) / 2
        for i in range(1, n + 1):
            t = ease(i / n)
            im = Image.blend(A_clean, QF0, t)
            im.paste(lower(A_clean.crop((0, 400, W, H)), QF0.crop((0, 400, W, H)), t, 160), (0, 400))
            s = s0 + (1 - s0) * t
            alpha = 1.0 if t < 0.7 else max(0.0, (1 - t) / 0.3)      # la vraie ligne de l'en-tête prend le relais
            im = q_menu(im, "Films", x=x0 + (Q_X - x0) * t, cy=364 + (54 - 364) * t, scale=s, alpha=alpha)
            out.append((im, cap))

    c1 = "Accueil : le menu des catégories"
    c2 = "Bas ou OK : l'accès rapide s'ouvre sur place (photo plein écran, présentation du titre, Reprendre)"
    c3 = "Bas : Plus tard (puis Favoris)"
    c4 = "Bas : ce qui sera caché de la photo s'assombrit, le haut à droite devient le panneau ; l'en-tête passe aux options"
    c5 = "Bas : les genres. Haut / Bas ne servent qu'aux rangées"
    c6 = "Retour (ou Menu) : l'en-tête ; Gauche / Droite : vus, genres, tri, recherche, affichage"
    c7 = "Retour depuis l'en-tête : le menu principal"
    c8 = "Bas ou OK (Films, Séries, Streaming) : l'accès rapide"
    c9 = "Menu (ou Retour) : l'en-tête des catégories ; Gauche / Droite change de catégorie sur place"
    c10 = "Droite : Séries"
    c11 = "Haut depuis l'en-tête : loupe, paramètres, arrêt"
    c12 = "Retour : le menu principal"
    hold(A, 1.5, c1)
    glide(0.7, c2)
    hold(QF0, 1.8, c2)
    blend(QF0, QF1, 0.4, c3, slide=STEP, rows_y=420)
    hold(QF1, 1.4, c3)
    darken_into_rows(QF1, C2, 1.0, c4)
    hold(C2, 2.0, c4)
    blend(C2, C3, 0.4, c5, slide=STEP)
    hold(C3, 1.8, c5)
    prev = C3
    for k in (4501, 4502, 4503, 4512, 4511):
        blend(prev, HDR[k], 0.15, c6)
        hold(HDR[k], 1.1 if k == 4501 else 0.7, c6)
        prev = HDR[k]
    blend(prev, A, 0.6, c7)
    hold(A, 1.3, c7)
    glide(0.7, c8)
    hold(QF0, 1.2, c8)
    blend(QF0, QF0f, 0.2, c9)
    hold(QF0f, 1.8, c9)
    blend(QF0f, QS0f, 0.5, c10)
    hold(QS0f, 1.6, c10)
    blend(QS0f, QS0i, 0.2, c11)
    hold(QS0i, 1.6, c11)
    blend(QS0i, A_ser, 0.6, c12)
    hold(A_ser, 1.4, c12)
    return out


def caption(im, text):
    out = Image.new("RGB", (W, H + CAP), (24, 24, 23))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((24, H + CAP // 2), text, font=font("SemiBold", 22), fill=LIGHT, anchor="lm")
    return out


def main():
    fr = frames()
    with tempfile.TemporaryDirectory() as tmp:
        last = None
        for i, (im, cap) in enumerate(fr):
            caption(im, cap).save(f"{tmp}/f{i:05d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(V3 / "22-fusion.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(V3 / "22-fusion.mp4"), "-vf",
                        "fps=15,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                        str(V3 / "22-fusion.gif")], check=True)
    # planche des étapes (une image par légende)
    seen, keys = set(), []
    for im, cap in fr:
        if cap not in seen:
            seen.add(cap)
            keys.append(None)
        keys[-1] = (im, cap)
    board = Image.new("RGB", (2 * 640 + 60, ((len(keys) + 1) // 2) * (360 + 80) + 20), (24, 24, 23))
    d = ImageDraw.Draw(board)
    for n, (im, cap) in enumerate(keys):
        x, y = 20 + (n % 2) * 660, 20 + (n // 2) * 440
        board.paste(im.resize((640, 360), Image.LANCZOS), (x, y + 50))
        d.text((x, y + 8), f"{n + 1}. {cap}"[:84], font=font("SemiBold", 15), fill=LIGHT)
    board.save(V3 / "22-fusion.jpg", quality=88)
    print(V3 / "22-fusion.mp4", len(fr), "images")


if __name__ == "__main__":
    sys.exit(main())
