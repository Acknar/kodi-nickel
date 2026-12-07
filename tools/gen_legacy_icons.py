#!/usr/bin/env python3
"""Remplace les icônes fines héritées de Copacetic encore utilisées par le skin (réglages, listes, lecteur audio,
attente) par des icônes au trait épais de Nickel, sous les mêmes noms et aux mêmes dimensions : les écrans qui les
appellent n'ont pas à changer.

Version « focused » : grande et grasse ; « unfocused » : plus petite, trait normal (comme les originaux).
Usage : python3 -I tools/gen_legacy_icons.py
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))   # lancé avec python3 -I : dossier des outils
from gen_icons import FONT, S, SW, arc_pts, canvas, genre_icons, icons, path

MEDIA = Path(__file__).resolve().parent.parent / "skin.nickel/media"


def check():
    im, d = canvas()
    path(d, [(96, 270), (210, 384), (420, 150)], width=SW + 10)
    return im


def cross():
    im, d = canvas()
    path(d, [(130, 130), (382, 382)], width=SW + 10)
    path(d, [(382, 130), (130, 382)], width=SW + 10)
    return im


def chevron_up():
    im, d = canvas()
    path(d, [(100, 340), (256, 184), (412, 340)], width=SW + 10)
    return im


def heart(filled):
    im, d = canvas()
    pts = []
    for i in range(0, 361, 4):                          # cardioïde classique (courbe du cœur)
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((256 + x * 12.5, 236 - y * 12.5))
    if filled:
        d.polygon(pts, fill=255)
    else:
        d.line(pts + pts[:2], fill=255, width=SW, joint="curve")
    return im


def repeat(one=False):
    im, d = canvas()
    # boucle : rectangle arrondi ouvert à deux endroits, une pointe de flèche à chaque ouverture (trait plus fin :
    # la version grasse ne doit pas boucher l'intérieur)
    d.rounded_rectangle([70, 140, 442, 372], radius=100, outline=255, width=SW - 8)
    d.rectangle([178, 110, 262, 172], fill=0)                 # ouverture en haut
    d.rectangle([250, 340, 334, 402], fill=0)                 # ouverture en bas
    d.polygon([(166, 92), (236, 140), (166, 188)], fill=255)  # en haut : la pointe termine le trait venu de gauche
    d.polygon([(346, 324), (276, 372), (346, 420)], fill=255)  # en bas : la pointe termine le trait venu de droite
    if one:
        d.text((256, 258), "1", font=ImageFont.truetype(str(FONT), 108), fill=255, anchor="mm")
    return im


def arrows_horizontal():
    im, d = canvas()
    path(d, [(96, 256), (416, 256)])
    path(d, [(170, 182), (96, 256), (170, 330)])
    path(d, [(342, 182), (416, 256), (342, 330)])
    return im


def busy():
    im, d = canvas()
    path(d, arc_pts(256, 256, 186, -90, 210))         # anneau ouvert (la roue tourne dans Kodi)
    return im


def render(mask, size, box, bold, alpha=255, out=None):
    """mask 512 -> image RGBA blanche de taille size, contenu ramené dans la boîte box (l, t, r, b)."""
    m = mask.filter(ImageFilter.MaxFilter(15)) if bold else mask
    bb = m.getbbox() or (0, 0, S, S)
    m = m.crop(bb)
    l, t, r, b = box
    scale = min((r - l) / m.width, (b - t) / m.height)
    m = m.resize((max(1, round(m.width * scale)), max(1, round(m.height * scale))), Image.LANCZOS)
    a = Image.new("L", size, 0)
    a.paste(m, (l + ((r - l) - m.width) // 2, t + ((b - t) - m.height) // 2))
    if alpha != 255:
        a = a.point(lambda v: v * alpha // 255)
    img = Image.new("RGBA", size, (255, 255, 255, 0))
    img.putalpha(a)
    img.save(out, optimize=True)




# ------------------------------------------------------------------ icônes Copacetic restantes (trait fin)
# Redessinées au trait Nickel, mêmes noms, même canevas, même zone dessinée et même opacité que l'original
# (relevés sur les fichiers de Copacetic 2.7.0) : les écrans qui les appellent, parfois par un nom construit
# (icon_$PARAM[icon]_focused_$PARAM[width].png), n'ont pas à changer.
REST = [  # (fichier, canevas, zone, opacité max)
    ("icon_Player.Forwarding_16x_large.png", (240, 240), (49, 80, 190, 160), 255),
    ("icon_Player.Forwarding_16x_small.png", (240, 240), (76, 94, 166, 146), 255),
    ("icon_Player.Forwarding_2x_large.png", (240, 240), (71, 80, 168, 160), 255),
    ("icon_Player.Forwarding_2x_small.png", (240, 240), (90, 94, 152, 145), 255),
    ("icon_Player.Forwarding_32x_large.png", (240, 240), (27, 80, 212, 160), 255),
    ("icon_Player.Forwarding_32x_small.png", (240, 240), (62, 94, 180, 146), 255),
    ("icon_Player.Forwarding_4x_large.png", (240, 240), (49, 80, 190, 160), 255),
    ("icon_Player.Forwarding_4x_small.png", (240, 240), (76, 94, 164, 145), 255),
    ("icon_Player.Forwarding_8x_large.png", (240, 240), (72, 80, 168, 159), 255),
    ("icon_Player.Forwarding_8x_small.png", (240, 240), (90, 94, 152, 145), 255),
    ("icon_artist_focused_60.png", (120, 120), (24, 20, 95, 100), 255),
    ("icon_artist_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_audio_focused_60.png", (120, 120), (10, 20, 110, 100), 255),
    ("icon_audio_unfocused_60.png", (120, 120), (24, 34, 96, 86), 255),
    ("icon_bookmark_focused_120.png", (240, 240), (89, 79, 151, 159), 255),
    ("icon_bookmark_focused_60.png", (120, 120), (29, 19, 91, 99), 255),
    ("icon_bookmark_unfocused_120.png", (240, 240), (100, 93, 140, 145), 255),
    ("icon_bookmark_unfocused_60.png", (120, 120), (40, 33, 80, 85), 255),
    ("icon_browse_focused_120.png", (240, 240), (81, 81, 161, 158), 255),
    ("icon_browse_focused_60.png", (120, 120), (21, 21, 101, 98), 255),
    ("icon_browse_focused_90.png", (180, 180), (51, 51, 131, 128), 255),
    ("icon_browse_unfocused_120.png", (240, 240), (92, 91, 144, 144), 255),
    ("icon_browse_unfocused_60.png", (120, 120), (32, 31, 84, 84), 255),
    ("icon_browse_unfocused_90.png", (180, 180), (62, 61, 114, 114), 255),
    ("icon_chevron_horizontal_focused_60.png", (120, 120), (36, 21, 86, 100), 255),
    ("icon_chevron_horizontal_unfocused_60.png", (120, 120), (46, 34, 76, 88), 255),
    ("icon_chevron_vertical_focused_60.png", (120, 120), (20, 36, 99, 86), 255),
    ("icon_chevron_vertical_unfocused_60.png", (120, 120), (34, 46, 88, 76), 255),
    ("icon_discs_focused_60.png", (120, 120), (10, 20, 110, 100), 255),
    ("icon_discs_unfocused_60.png", (120, 120), (24, 34, 96, 86), 255),
    ("icon_eye_closed_focused_120.png", (240, 240), (69, 98, 171, 143), 255),
    ("icon_eye_closed_focused_90.png", (180, 180), (39, 68, 141, 113), 255),
    ("icon_eye_closed_unfocused_120.png", (240, 240), (81, 104, 159, 138), 255),
    ("icon_eye_closed_unfocused_90.png", (180, 180), (51, 74, 129, 108), 255),
    ("icon_eye_open_focused_120.png", (240, 240), (70, 88, 170, 153), 255),
    ("icon_eye_open_focused_90.png", (180, 180), (40, 58, 140, 123), 255),
    ("icon_eye_open_unfocused_120.png", (240, 240), (80, 94, 160, 146), 255),
    ("icon_eye_open_unfocused_90.png", (180, 180), (50, 64, 130, 116), 255),
    ("icon_fullscreen_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_fullscreen_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_headphones_focused_120.png", (240, 240), (80, 80, 160, 159), 255),
    ("icon_headphones_unfocused_120.png", (240, 240), (94, 94, 146, 146), 255),
    ("icon_image_focused_120.png", (240, 240), (80, 88, 160, 152), 255),
    ("icon_image_unfocused_120.png", (240, 240), (92, 98, 148, 142), 255),
    ("icon_ip_focused_120.png", (240, 240), (92, 80, 148, 160), 255),
    ("icon_ip_unfocused_120.png", (240, 240), (100, 92, 140, 148), 255),
    ("icon_library_focused_30.png", (60, 60), (10, 14, 52, 46), 255),
    ("icon_library_focused_60.png", (120, 120), (8, 20, 112, 100), 255),
    ("icon_library_unfocused_60.png", (120, 120), (32, 34, 87, 86), 255),
    ("icon_like_focused_120.png", (240, 240), (88, 92, 151, 148), 255),
    ("icon_like_unfocused_120.png", (240, 240), (88, 92, 151, 148), 255),
    ("icon_list_focused_120.png", (240, 240), (80, 88, 160, 152), 255),
    ("icon_list_focused_60.png", (120, 120), (20, 28, 100, 92), 255),
    ("icon_list_unfocused_120.png", (240, 240), (92, 98, 148, 142), 255),
    ("icon_list_unfocused_60.png", (120, 120), (32, 38, 88, 82), 255),
    ("icon_mirrored_focused_120.png", (240, 240), (75, 80, 167, 160), 255),
    ("icon_mirrored_unfocused_120.png", (240, 240), (88, 92, 152, 148), 255),
    ("icon_play_focused_120.png", (240, 240), (88, 80, 152, 160), 255),
    ("icon_play_unfocused_120.png", (240, 240), (100, 94, 142, 146), 255),
    ("icon_power_focused_120.png", (240, 240), (84, 80, 156, 160), 255),
    ("icon_power_unfocused_120.png", (240, 240), (94, 92, 146, 148), 255),
    ("icon_record_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_record_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_refresh_focused_120.png", (240, 240), (80, 76, 160, 164), 255),
    ("icon_refresh_unfocused_120.png", (240, 240), (94, 89, 146, 148), 255),
    ("icon_refresh_unfocused_90.png", (180, 180), (64, 59, 116, 118), 255),
    ("icon_reset_focused_120.png", (240, 240), (80, 76, 160, 164), 255),
    ("icon_reset_unfocused_120.png", (240, 240), (94, 89, 146, 148), 255),
    ("icon_screen_focused_120.png", (240, 240), (66, 88, 176, 168), 255),
    ("icon_screen_unfocused_120.png", (240, 240), (82, 96, 158, 148), 255),
    ("icon_settings_cog_focused_120.png", (240, 240), (80, 80, 160, 160), 255),
    ("icon_settings_cog_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_settings_cog_unfocused_120.png", (240, 240), (94, 94, 146, 146), 255),
    ("icon_settings_cog_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_settings_cpu_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_settings_cpu_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_settings_timer_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_settings_timer_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_star_focused_120.png", (240, 240), (80, 80, 160, 160), 255),
    ("icon_star_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_star_unfocused_120.png", (240, 240), (88, 88, 152, 152), 255),
    ("icon_star_unfocused_60.png", (120, 120), (28, 28, 92, 92), 255),
    ("icon_subtitles_focused_60.png", (120, 120), (16, 20, 103, 100), 255),
    ("icon_subtitles_unfocused_60.png", (120, 120), (32, 34, 88, 86), 255),
    ("icon_symbols_focused_120.png", (240, 240), (90, 80, 152, 160), 255),
    ("icon_symbols_unfocused_120.png", (240, 240), (104, 92, 137, 148), 255),
    ("icon_timer_50%_focused_60.png", (120, 120), (20, 20, 100, 100), 128),
    ("icon_timer_50%_unfocused_60.png", (120, 120), (34, 34, 86, 86), 128),
    ("icon_timer_focused_60.png", (120, 120), (20, 20, 100, 100), 255),
    ("icon_timer_unfocused_60.png", (120, 120), (34, 34, 86, 86), 255),
    ("icon_video_focused_60.png", (120, 120), (12, 20, 108, 100), 255),
    ("icon_video_unfocused_60.png", (120, 120), (28, 34, 92, 86), 255),
    ("icon_write_focused_120.png", (240, 240), (64, 81, 174, 160), 255),
    ("icon_write_focused_90.png", (180, 180), (34, 51, 144, 130), 255),
    ("icon_write_unfocused_120.png", (240, 240), (82, 95, 154, 146), 255),
    ("icon_write_unfocused_90.png", (180, 180), (52, 65, 124, 116), 255),
]


def _xf(pts, angle, cx=256, cy=256):
    c, s_ = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in pts]


def chevrons(n, arrow=False):
    """Avance rapide : n chevrons, précédés d'une flèche (8x, 16x, 32x)."""
    from PIL import ImageDraw
    im = Image.new("L", (900, S), 0)                   # plus large que le canevas carré : 32x tient en entier
    d = ImageDraw.Draw(im)
    x = 40
    if arrow:
        path(d, [(x, 256), (x + 210, 256)])
        path(d, [(x + 120, 160), (x + 214, 256), (x + 120, 352)])
        x += 250
    for _ in range(n):
        path(d, [(x, 160), (x + 96, 256), (x, 352)])
        x += 110
    return im


def rest_masks():
    base, genres = icons(), genre_icons()
    m = {k: base[k] for k in ("bookmark", "star", "play", "power", "settings", "subtitles", "search")}
    m["eye_open"], m["eye_closed"] = base["watched_all"], base["unwatched"]
    m["refresh"] = base["restart"]
    m["reset"] = base["restart"].transpose(Image.FLIP_LEFT_RIGHT)       # même flèche, sens inverse
    m["settings_timer"] = base["clock"]
    m["list"], m["video"] = genres["list"], genres["cinema"]
    m["browse"], m["cog"] = base["search"], base["settings"]
    m["like"] = heart(True)

    im, d = canvas()                                   # chevrons
    path(d, [(330, 90), (164, 256), (330, 422)])
    m["chevron_horizontal"] = im
    m["chevron_vertical"] = chevron_up()

    im, d = canvas()                                   # artiste : tête et épaules
    path(d, arc_pts(256, 170, 92, 0, 359.9))
    path(d, arc_pts(256, 470, 180, 200, 340))
    m["artist"] = im

    im, d = canvas()                                   # audio : point et ondes de part et d'autre
    d.ellipse([256 - 40, 256 - 40, 256 + 40, 256 + 40], fill=255)
    for r in (120, 200):
        path(d, arc_pts(256, 256, r, -48, 48))
        path(d, arc_pts(256, 256, r, 132, 228))
    m["audio"] = im

    im, d = canvas()                                   # casque
    path(d, arc_pts(256, 290, 180, 180, 360))
    d.rounded_rectangle([60, 270, 160, 440], radius=36, fill=255)
    d.rounded_rectangle([352, 270, 452, 440], radius=36, fill=255)
    m["headphones"] = im

    im, d = canvas()                                   # disques : un disque plein (trou) et le bord d'un second
    d.ellipse([60, 76, 420, 436], fill=255)
    d.ellipse([240 - 52, 256 - 52, 240 + 52, 256 + 52], fill=0)
    path(d, arc_pts(270, 256, 200, -62, 62))
    m["discs"] = im

    im, d = canvas()                                   # plein écran : quatre coins
    for pts in ([(90, 200), (90, 90), (200, 90)], [(312, 90), (422, 90), (422, 200)],
                [(422, 312), (422, 422), (312, 422)], [(200, 422), (90, 422), (90, 312)]):
        path(d, pts)
    m["fullscreen"] = im

    im, d = canvas()                                   # image : cadre, soleil, montagnes
    d.rounded_rectangle([60, 100, 452, 412], radius=44, outline=255, width=SW)
    d.ellipse([320 - 36, 190 - 36, 320 + 36, 190 + 36], fill=255)
    path(d, [(96, 372), (210, 250), (290, 330), (340, 286), (420, 366)])
    m["image"] = im

    im, d = canvas()                                   # IP : repère de carte
    pin = arc_pts(256, 200, 130, 150, 390) + [(256, 452)]
    path(d, pin, closed=True)
    d.ellipse([256 - 42, 200 - 42, 256 + 42, 200 + 42], fill=255)
    m["ip"] = im

    im, d = canvas()                                   # bibliothèque : deux livres droits, un penché
    path(d, [(130, 100), (130, 412)])
    path(d, [(220, 100), (220, 412)])
    path(d, [(300, 116), (400, 396)])
    m["library"] = im

    im, d = canvas()                                   # miroir : axe, moitié pleine, moitié en pointillé
    path(d, [(256, 70), (256, 442)])
    path(d, arc_pts(256, 256, 170, 105, 255))
    for a0 in (-75, -35, 5, 45):
        path(d, arc_pts(256, 256, 170, a0, a0 + 22))
    m["mirrored"] = im

    im, d = canvas()                                   # enregistrement : anneau et point
    path(d, arc_pts(256, 256, 190, 0, 359.9))
    d.ellipse([256 - 120, 256 - 120, 256 + 120, 256 + 120], fill=255)
    m["record"] = im

    im, d = canvas()                                   # écran
    d.rounded_rectangle([56, 96, 456, 352], radius=36, outline=255, width=SW)
    path(d, [(256, 352), (256, 420)])
    path(d, [(176, 420), (336, 420)])
    m["screen"] = im

    im, d = canvas()                                   # processeur : puce, cœur, broches
    d.rounded_rectangle([140, 140, 372, 372], radius=30, outline=255, width=SW)
    d.rounded_rectangle([212, 212, 300, 300], radius=10, fill=255)
    for t in (196, 256, 316):
        path(d, [(t, 70), (t, 128)])
        path(d, [(t, 384), (t, 442)])
        path(d, [(70, t), (128, t)])
        path(d, [(384, t), (442, t)])
    m["settings_cpu"] = im

    im, d = canvas()                                   # symboles : Ω
    from PIL import ImageFont
    d.text((256, 268), "Ω", font=ImageFont.truetype(str(FONT), 360), fill=255, anchor="mm")
    m["symbols"] = im

    im, d = canvas()                                   # sablier
    path(d, [(140, 84), (372, 84), (256, 256)], closed=True)
    path(d, [(256, 256), (372, 428), (140, 428)], closed=True)
    d.polygon([(256, 330), (330, 410), (182, 410)], fill=255)
    m["timer"] = im

    im, d = canvas()                                   # écrire : crayon penché
    body = [(-42, -190), (42, -190), (42, 130), (0, 210), (-42, 130)]
    path(d, _xf(body, 45, 250, 262), closed=True)
    path(d, _xf([(-42, -110), (42, -110)], 45, 250, 262))
    m["write"] = im

    for n, (count, arrow) in {"2x": (2, False), "4x": (3, False), "8x": (0, True), "16x": (2, True),
                              "32x": (3, True)}.items():
        m[f"Player.Forwarding_{n}"] = chevrons(count, arrow)
    return m


def rest_key(name):
    stem = name[:-4].replace("icon_", "", 1)
    if stem.startswith("Player.Forwarding_"):
        return stem.rsplit("_", 1)[0]
    stem = stem.replace("settings_cog", "cog")
    return stem.split("_focused")[0].split("_unfocused")[0].replace("_50%", "")


def redraw_rest():
    masks = rest_masks()
    missing = set()
    for name, size, box, alpha in REST:
        key = rest_key(name)
        if key not in masks:
            missing.add(key)
            continue
        bold = ("_focused" in name and "_unfocused" not in name) or name.endswith("_large.png")
        render(masks[key], size, box, bold, alpha=alpha, out=MEDIA / "icons" / name)
    if missing:
        print("  ! sans dessin :", ", ".join(sorted(missing)))


def main():
    base = icons()
    # (fichier, masque, taille, boîte focused, boîte unfocused) ; focus/unfocus par paire
    pairs60 = (120, 120), (10, 10, 110, 110), (28, 28, 92, 92)
    jobs = [
        ("dialogs/Radio_On_{}.png", check(), (120, 180), (14, 44, 106, 136), (32, 66, 88, 114)),
        ("dialogs/Radio_Off_{}.png", cross(), (120, 180), (22, 50, 98, 130), (36, 66, 84, 114)),
        ("dialogs/spin_{}.png", chevron_up(), (120, 180), (16, 62, 104, 118), (34, 76, 86, 104)),
        ("icons/icon_play_{}_60.png", base["play"], *pairs60),
        ("icons/icon_pause_{}_60.png", base["pause"], *pairs60),
        ("icons/icon_stop_{}_60.png", base["stop"], *pairs60),
        ("icons/icon_shuffle_{}_60.png", None, *pairs60),
        ("icons/icon_repeat_{}_60.png", repeat(), *pairs60),
        ("icons/icon_repeat1_{}_60.png", repeat(True), *pairs60),
        ("icons/icon_heart_filled_{}_60.png", heart(True), *pairs60),
        ("icons/icon_heart_unfilled_{}_60.png", heart(False), *pairs60),
        ("icons/icon_arrow_horizontal_{}_60.png", arrows_horizontal(), *pairs60),
    ]
    shuffle = None
    for name, mask, size, fbox, ubox in jobs:
        if mask is None:                                   # aléatoire : dessin de gen_icons (osd_shuffle)
            if shuffle is None:
                shuffle = Image.open(MEDIA / "nickel/icons/osd_shuffle.png").getchannel("A").resize((S, S))
            mask = shuffle
        render(mask, size, fbox, True, out=MEDIA / name.format("Focused" if "Radio" in name else "focused"))
        render(mask, size, ubox, False, out=MEDIA / name.format("Unfocused" if "Radio" in name else "unfocused"))
    # variantes « 50 % » (mode partiel) : même dessin, à demi transparent
    for n in ("shuffle", "repeat"):
        for state in ("focused", "unfocused"):
            src = Image.open(MEDIA / f"icons/icon_{n}_{state}_60.png")
            a = src.getchannel("A").point(lambda v: v // 2)
            src.putalpha(a)
            src.save(MEDIA / f"icons/icon_{n}_50%_{state}_60.png", optimize=True)
    for n in ("arrow_horizontal",):
        for state in ("focused", "unfocused"):
            src = Image.open(MEDIA / f"icons/icon_{n}_{state}_60.png")
            src.putalpha(src.getchannel("A").point(lambda v: v // 2))
            src.save(MEDIA / f"icons/icon_{n}_50%_{state}_60.png", optimize=True)
    # flèche des listes déroulantes, roue d'attente, indicateurs lecture / pause
    render(chevron_up(), (120, 120), (28, 36, 94, 84), True, out=MEDIA / "dialogs/icon_arrow_focused.png")
    render(busy(), (180, 180), (8, 8, 172, 172), True, out=MEDIA / "dialogs/busy.png")
    for n, mask in (("Playing", base["play"]), ("Paused", base["pause"])):
        render(mask, (240, 240), (70, 60, 170, 180), True, out=MEDIA / f"icons/icon_Player.{n}_large.png")
        render(mask, (240, 240), (92, 84, 148, 156), False, out=MEDIA / f"icons/icon_Player.{n}_small.png")
    redraw_rest()
    # icône réseau de Kodi (cherchée par son nom) : fond sombre de Nickel, ondes couleur nickel au centre, à la place
    # du logo rose de Copacetic (même fond, même position du motif)
    mask = rest_masks()["audio"].filter(ImageFilter.MaxFilter(9))
    bb = mask.getbbox()
    mask = mask.crop(bb).resize((150, round(150 * (bb[3] - bb[1]) / (bb[2] - bb[0]))), Image.LANCZOS)
    tile = Image.new("RGB", (1080, 1080), (15, 20, 21))
    tile.paste(Image.new("RGB", mask.size, (214, 208, 192)), (540 - mask.width // 2, 540 - mask.height // 2), mask)
    tile.save(MEDIA / "DefaultNetwork.png", optimize=True)
    # interrupteur de la page Menu principal : piste arrondie et bouton rond (teintés par le skin)
    from PIL import ImageDraw
    track = Image.new("L", (288, 144), 0)
    ImageDraw.Draw(track).rounded_rectangle([0, 0, 287, 143], radius=72, fill=255)
    knob = Image.new("L", (112, 112), 0)
    ImageDraw.Draw(knob).ellipse([0, 0, 111, 111], fill=255)
    for name, m, size in (("toggle_track", track, (72, 36)), ("toggle_knob", knob, (28, 28))):
        img = Image.new("RGBA", size, (255, 255, 255, 0))
        img.putalpha(m.resize(size, Image.LANCZOS))
        img.save(MEDIA / f"nickel/{name}.png", optimize=True)
    print("icônes héritées redessinées dans", MEDIA)


if __name__ == "__main__":
    main()
