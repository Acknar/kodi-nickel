#!/usr/bin/env python3
"""Icônes du lecteur Nickel : blanc sur transparent, 128x128.

Kodi les teinte avec la couleur d'accent (colordiffuse) ; au focus, l'icône sert de
masque (diffuse) au calque métal. Dessin vectoriel en 512 px puis réduction.

Usage : python3 -I tools/gen_icons.py <dossier_sortie>
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = 512          # taille de travail
OUT = 128        # taille finale
SW = 38          # épaisseur de trait (en px de travail)
FONT = Path(__file__).resolve().parent.parent / "skin.nickel/fonts/Inter/Inter-Black.ttf"


def canvas():
    im = Image.new("L", (S, S), 0)
    return im, ImageDraw.Draw(im)


def arc_pts(cx, cy, r, a0, a1, step=3):
    """Points d'un arc (degrés, sens de l'écran : y vers le bas), de a0 à a1."""
    n = max(2, int(abs(a1 - a0) / step))
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def path(d, pts, closed=False, width=None):
    """Trait continu : un seul tracé, jonctions arrondies, bouts arrondis (pas de raccord visible)."""
    w = width or SW
    if closed:
        pts = list(pts) + [pts[0], pts[1]]
    d.line(pts, fill=255, width=w, joint="curve")
    if not closed:
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)


def arc_arrow(d, clockwise, label):
    c, r = S / 2, S * 0.36
    cy = c + 26  # centrer aussi la pointe qui dépasse du cercle vers le haut
    # arc ouvert en haut, flèche au bout
    if clockwise:
        start, end = -60, 250       # degrés, sens Pillow (horaire)
    else:
        start, end = -70, 240
    d.arc([c - r, cy - r, c + r, cy + r], start, end, fill=255, width=SW)
    tip_ang = math.radians(end if clockwise else start)
    tx, ty = c + r * math.cos(tip_ang), cy + r * math.sin(tip_ang)
    # tangente au bout de l'arc
    tang = tip_ang + (math.pi / 2 if clockwise else -math.pi / 2)
    L, Wd = 92, 70
    p1 = (tx + L * math.cos(tang), ty + L * math.sin(tang))
    n = tang + math.pi / 2
    p2 = (tx + Wd * math.cos(n) - 10 * math.cos(tang), ty + Wd * math.sin(n) - 10 * math.sin(tang))
    p3 = (tx - Wd * math.cos(n) - 10 * math.cos(tang), ty - Wd * math.sin(n) - 10 * math.sin(tang))
    d.polygon([p1, p2, p3], fill=255)
    d.text((c, cy + 6), label, font=ImageFont.truetype(str(FONT), 150), fill=255, anchor="mm")


def icons():
    out = {}

    im, d = canvas()
    d.rounded_rectangle([140, 110, 220, 402], radius=24, fill=255)
    d.rounded_rectangle([292, 110, 372, 402], radius=24, fill=255)
    out["pause"] = im

    im, d = canvas()
    d.polygon([(160, 100), (160, 412), (420, 256)], fill=255)
    out["play"] = im

    im, d = canvas()
    d.polygon([(90, 110), (90, 402), (324, 256)], fill=255)
    d.rounded_rectangle([350, 110, 402, 402], radius=14, fill=255)
    out["next_episode"] = im
    out["previous_episode"] = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # Direct : point de diffusion entre deux paires d'ondes.
    im, d = canvas()
    d.ellipse((216, 216, 296, 296), fill=255)
    for radius in (115, 207):
        for start in (-40, 140):
            path(d, arc_pts(256, 256, radius, start, start + 80), width=32)
    out["live"] = im

    im, d = canvas()
    arc_arrow(d, clockwise=False, label="10")
    out["rewind10"] = im

    im, d = canvas()
    arc_arrow(d, clockwise=True, label="30")
    out["forward30"] = im

    im, d = canvas()                                   # sous-titres : écran + deux lignes
    d.rounded_rectangle([60, 110, 452, 402], radius=48, outline=255, width=SW)
    # espaces larges entre les lignes : la version grasse (dilatée) ne doit pas les souder
    d.rounded_rectangle([132, 222, 244, 254], radius=16, fill=255)
    d.rounded_rectangle([292, 222, 380, 254], radius=16, fill=255)
    d.rounded_rectangle([132, 302, 380, 334], radius=16, fill=255)
    out["subtitles"] = im

    im, d = canvas()                                   # chapitres : liste à puces
    for i, y in enumerate((130, 256, 382)):
        d.rounded_rectangle([80, y - 30, 140, y + 30], radius=12, fill=255)
        d.rounded_rectangle([190, y - 20, 440, y + 20], radius=20, fill=255)
    out["chapters"] = im

    im, d = canvas()                                   # vitesse : cadran + aiguille
    c, r = (256, 320), 190
    d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 180, 360, fill=255, width=SW)
    for a in (200, 235, 270, 305, 340):
        ang = math.radians(a)
        d.line([(c[0] + (r - 70) * math.cos(ang), c[1] + (r - 70) * math.sin(ang)),
                (c[0] + (r - 40) * math.cos(ang), c[1] + (r - 40) * math.sin(ang))], fill=255, width=22)
    ang = math.radians(305)
    d.line([c, (c[0] + (r - 60) * math.cos(ang), c[1] + (r - 60) * math.sin(ang))], fill=255, width=SW)
    d.ellipse([c[0] - 36, c[1] - 36, c[0] + 36, c[1] + 36], fill=255)
    out["speed"] = im

    im, d = canvas()                                   # plus : trois points
    for x in (116, 256, 396):
        d.ellipse([x - 44, 212, x + 44, 300], fill=255)
    out["more"] = im

    # --- Menu de sortie : même trait (SW), même encombrement (~72..440 px), contour seul ---
    im, d = canvas()                                   # quitter vers Bigscreen : porte + flèche sortante
    d.line([(290, 80), (96, 80), (96, 432), (290, 432)], fill=255, width=SW, joint="curve")
    d.line([(190, 256), (390, 256)], fill=255, width=SW)
    d.line([(330, 186), (406, 256), (330, 326)], fill=255, width=SW, joint="curve")
    out["exit"] = im

    im, d = canvas()                                   # redémarrer Kodi : cercle ouvert + pointe à deux barbes, dégagée de l'arc
    c, r = 256, 172
    ang = math.radians(-40)
    tx, ty = c + r * math.cos(ang), c + r * math.sin(ang)
    tdx, tdy = math.sin(ang), -math.cos(ang)           # tangente vers l'arrière de l'arc
    nx, ny = -tdy, tdx
    arm, spread = 84, 1.0                              # barbes plus ouvertes (45°)
    tip = (tx + tdx * 40, ty + tdy * 40)               # pointe nettement en avant du bout de l'arc
    path(d, arc_pts(c, c, r, 250, -40) + [tip])        # l'arc se prolonge en ligne droite jusqu'à la pointe
    path(d, [(tip[0] - tdx * arm + nx * arm * spread, tip[1] - tdy * arm + ny * arm * spread), tip,
             (tip[0] - tdx * arm - nx * arm * spread, tip[1] - tdy * arm - ny * arm * spread)])
    out["restart"] = im

    im, d = canvas()                                   # écran en veille : croissant, contour d'un seul tracé fermé
    A, rA = (256.0, 262.0), 172.0                      # disque de la lune
    B, rB = (346.0, 190.0), 142.0                      # disque qui la « croque »
    dx, dy = B[0] - A[0], B[1] - A[1]
    dd = math.hypot(dx, dy)
    aa = (rA ** 2 - rB ** 2 + dd ** 2) / (2 * dd)
    hh = math.sqrt(rA ** 2 - aa ** 2)
    mx, my = A[0] + aa * dx / dd, A[1] + aa * dy / dd
    P = [(mx + hh * dy / dd, my - hh * dx / dd), (mx - hh * dy / dd, my + hh * dx / dd)]

    def ang_of(C, q):
        return math.degrees(math.atan2(q[1] - C[1], q[0] - C[0]))

    def arc_between(C, r, q0, q1, inside_of, want_inside):
        a0, a1 = ang_of(C, q0), ang_of(C, q1)
        for end in (a1, a1 + 360, a1 - 360):
            if abs(end - a0) >= 360:
                continue
            mid = math.radians((a0 + end) / 2)
            px, py = C[0] + r * math.cos(mid), C[1] + r * math.sin(mid)
            if (math.hypot(px - inside_of[0][0], py - inside_of[0][1]) < inside_of[1]) == want_inside:
                return arc_pts(C[0], C[1], r, a0, end)
    outer = arc_between(A, rA, P[0], P[1], (B, rB), False)   # bord extérieur, de P0 à P1
    inner = arc_between(B, rB, P[1], P[0], (A, rA), True)    # bord intérieur, de P1 à P0
    path(d, outer + inner[1:-1], closed=True)
    out["sleep"] = im

    im, d = canvas()                                   # annuler : flèche retour (demi-tour vers la gauche), un seul tracé
    cx, cy, r = 296, 256, 150
    path(d, [(96, cy - r), (cx, cy - r)] + arc_pts(cx, cy, r, -90, 90)[1:] + [(110, cy + r)])
    path(d, [(164, cy - r - 68), (92, cy - r), (164, cy - r + 68)])
    out["back"] = im

    im, d = canvas()                                   # affichage carrousel : grande carte + deux petites
    d.rounded_rectangle([150, 120, 362, 392], radius=22, outline=255, width=SW)
    d.rounded_rectangle([48, 170, 112, 342], radius=16, fill=255)
    d.rounded_rectangle([400, 170, 464, 342], radius=16, fill=255)
    out["view_carousel"] = im

    im, d = canvas()                                   # affichage grille : 3 x 2 cartes
    for cx in (72, 210, 348):
        for cy in (100, 280):
            d.rounded_rectangle([cx, cy, cx + 92, cy + 132], radius=14, fill=255)
    out["view_grid"] = im

    im, d = canvas()                                   # affichage en rangées (Streaming) : élément mis en avant + rangée
    d.rounded_rectangle([40, 48, 472, 236], radius=26, outline=255, width=SW)
    for cx in (40, 212, 384):
        d.rounded_rectangle([cx, 300, cx + 128 if cx < 384 else 472, 464], radius=16, fill=255)
    out["view_rows"] = im

    im, d = canvas()                                   # non vus : œil fermé (paupière + cils)
    lid = arc_pts(256, 70, 200, 30, 150)               # arc vers le bas
    path(d, lid)
    for a in (40, 64, 90, 116, 140):
        ang = math.radians(a)
        x0, y0 = 256 + 200 * math.cos(ang), 70 + 200 * math.sin(ang)
        # cils longs, bouts arrondis
        path(d, [(x0, y0), (x0 + 104 * math.cos(ang), y0 + 104 * math.sin(ang))])
    out["unwatched"] = im

    im, d = canvas()                                   # tri : trois traits de longueur décroissante
    for i, w in enumerate((372, 268, 164)):
        y = 136 + i * 120
        d.rounded_rectangle([70, y - 20, 70 + w, y + 20], radius=20, fill=255)
    out["sort"] = im

    im, d = canvas()                                   # date : calendrier
    d.rounded_rectangle([70, 100, 442, 432], radius=40, outline=255, width=SW)
    d.rounded_rectangle([70, 100, 442, 200], radius=40, fill=255)
    for x in (160, 352):
        d.rounded_rectangle([x - 20, 56, x + 20, 140], radius=20, fill=255)
    for x in (160, 256, 352):
        for y in (270, 360):
            d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=255)
    out["calendar"] = im

    im, d = canvas()                                   # durée : horloge
    path(d, arc_pts(256, 256, 186, 0, 359.9))
    path(d, [(256, 256), (256, 146)])
    path(d, [(256, 256), (336, 316)])
    out["clock"] = im

    im, d = canvas()                                   # titre : « Az »
    d.text((256, 262), "Az", font=ImageFont.truetype(str(FONT), 250), fill=255, anchor="mm")
    out["alpha"] = im

    im, d = canvas()                                   # aléatoire : deux flèches croisées
    path(d, [(70, 150), (190, 150), (322, 362), (410, 362)])
    path(d, [(70, 362), (190, 362), (322, 150), (410, 150)])
    for y in (150, 362):
        d.polygon([(400, y - 56), (460, y), (400, y + 56)], fill=255)
    out["shuffle"] = im

    # --- Bouton « vus » : œil ouvert (tout), œil barré (masquer les vus), œil + coche (seulement les vus)
    def eye(d, cx=256, cy=256, w=200, h=118):
        top = [(cx + x, cy - h * (1 - (x / w) ** 2)) for x in range(-w, w + 1, 8)]
        bot = [(cx + x, cy + h * (1 - (x / w) ** 2)) for x in range(w, -w - 1, -8)]
        d.line(top + bot + [top[0]], fill=255, width=SW, joint="curve")
        d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], fill=255)

    im, d = canvas()
    eye(d)
    out["watched_all"] = im

    # anneau de progression : vide = pas vu, partiel = en cours, plein + coche = déjà vu
    R = 176

    def ring(d):
        d.ellipse([256 - R, 256 - R, 256 + R, 256 + R], outline=255, width=SW)

    im, d = canvas()                                   # non vus : anneau vide
    ring(d)
    out["watched_none"] = im

    im, d = canvas()                                   # en cours : anneau + secteur rempli (60 %)
    ring(d)
    r2 = R - SW - 26
    d.pieslice([256 - r2, 256 - r2, 256 + r2, 256 + r2], -90, -90 + 216, fill=255)
    out["watched_progress"] = im

    im, d = canvas()                                   # déjà vus : anneau + coche, même trait
    ring(d)
    d.line([(168, 262), (230, 324), (350, 198)], fill=255, width=SW, joint="curve")
    out["watched_done"] = im

    im, d = canvas()                                   # paramètres : roue dentée (8 dents) en contour + moyeu
    c, r_out, r_in = 256, 196, 146
    pts = []
    for i in range(8 * 4):
        ang = math.radians(i * 360 / 32 - 90 + 360 / 64)
        rr = r_out if (i % 4) in (1, 2) else r_in
        pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
    d.line(pts + [pts[0]], fill=255, width=SW, joint="curve")
    d.ellipse([c - 64, c - 64, c + 64, c + 64], outline=255, width=SW)
    out["settings"] = im

    im, d = canvas()                                   # marche/arrêt : cercle ouvert en haut + trait
    r = 168
    path(d, arc_pts(256, 276, r, -60, 240))
    path(d, [(256, 76), (256, 246)])
    out["power"] = im

    im, d = canvas()                                   # recherche : loupe (cercle + manche), même trait
    c, r = (220, 220), 140
    path(d, arc_pts(c[0], c[1], r, 0, 359.9))
    k = r / math.sqrt(2)
    path(d, [(c[0] + k + 8, c[1] + k + 8), (430, 430)], width=SW + 8)
    out["search"] = im

    im, d = canvas()                                   # stop
    d.rounded_rectangle([130, 130, 382, 382], radius=36, fill=255)
    out["stop"] = im

    im, d = canvas()                                   # muet : haut-parleur plein + croix, même trait
    d.polygon([(70, 196), (150, 196), (250, 104), (250, 408), (150, 316), (70, 316)], fill=255)
    path(d, [(312, 196), (436, 320)])
    path(d, [(436, 196), (312, 320)])
    out["mute"] = im

    im, d = canvas()                                   # « Plus tard » : signet (marque-page), contour
    path(d, [(150, 70), (362, 70), (362, 442), (256, 350), (150, 442)], closed=True)
    out["bookmark"] = im

    im, d = canvas()                                   # favori : étoile à cinq branches, contour
    pts = []
    for i in range(10):
        r = 200 if i % 2 == 0 else 84
        a = math.radians(-90 + i * 36)
        pts.append((256 + r * math.cos(a), 270 + r * math.sin(a)))
    path(d, pts, closed=True)
    out["star"] = im

    im, d = canvas()                                   # ajouter (extensions) : plus, même trait
    path(d, [(256, 96), (256, 416)])
    path(d, [(96, 256), (416, 256)])
    out["add"] = im

    im, d = canvas()                                   # poubelle (désinstaller) : couvercle, poignée, cuve
    path(d, [(86, 136), (426, 136)])
    path(d, [(200, 136), (212, 84), (300, 84), (312, 136)])
    path(d, [(136, 192), (162, 430), (350, 430), (376, 192)])
    path(d, [(220, 230), (226, 382)])
    path(d, [(292, 230), (286, 382)])
    out["delete"] = im

    im, d = canvas()                                   # chevrons : la liste continue en bas / en haut
    path(d, [(96, 176), (256, 336), (416, 176)])
    out["chevron_down"] = im
    out["chevron_up"] = im.transpose(Image.FLIP_TOP_BOTTOM)
    return out


def genre_icons():
    """Icônes des rubriques du Replay (genres, chaînes, recherche…), même trait que le lecteur."""
    base = icons()
    out = {"search": base["search"], "categories": base["view_grid"], "list": base["chapters"]}

    def screen(d, box=(60, 96, 452, 372)):
        d.rounded_rectangle(box, radius=40, outline=255, width=SW)

    im, d = canvas()                                   # chaînes : téléviseur (écran + pied)
    screen(d)
    path(d, [(176, 440), (336, 440)])
    path(d, [(256, 372), (256, 440)])
    out["channels"] = im

    im, d = canvas()                                   # replay : écran + lecture
    screen(d, (60, 118, 452, 394))
    d.polygon([(214, 190), (214, 322), (322, 256)], fill=255)
    out["replay"] = im

    im, d = canvas()                                   # séries : deux écrans empilés
    path(d, [(140, 90), (412, 90)] + arc_pts(412, 130, 40, -90, 0)[1:] + [(452, 330)])
    d.rounded_rectangle([60, 170, 380, 430], radius=40, outline=255, width=SW)
    d.polygon([(184, 238), (184, 362), (284, 300)], fill=255)
    out["series"] = im

    im, d = canvas()                                   # cinéma : clap
    d.rounded_rectangle([70, 214, 442, 434], radius=30, outline=255, width=SW)
    board = Image.new("L", (S, S), 0)
    bd = ImageDraw.Draw(board)
    bd.polygon([(64, 150), (414, 74), (432, 150), (82, 226)], fill=255)
    for i in range(4):                                 # rayures du clap
        x = 112 + i * 88
        bd.polygon([(x, 220), (x + 40, 212), (x + 96, 98), (x + 56, 106)], fill=0)
    im = ImageChops.lighter(im, board)
    d = ImageDraw.Draw(im)
    out["cinema"] = im

    im, d = canvas()                                   # divertissement / émissions : micro
    d.rounded_rectangle([190, 52, 322, 300], radius=66, outline=255, width=SW)
    path(d, arc_pts(256, 236, 136, 0, 180))
    path(d, [(256, 372), (256, 446)])
    path(d, [(176, 446), (336, 446)])
    out["entertainment"] = im

    im, d = canvas()                                   # info : journal
    d.rounded_rectangle([64, 86, 448, 426], radius=34, outline=255, width=SW)
    d.rounded_rectangle([128, 150, 238, 256], radius=12, fill=255)
    for y in (164, 236):
        d.rounded_rectangle([280, y - 16, 386, y + 16], radius=16, fill=255)
    for y in (310, 366):
        d.rounded_rectangle([128, y - 16, 386, y + 16], radius=16, fill=255)
    out["news"] = im

    im, d = canvas()                                   # sport : ballon (coutures)
    c, r = 256, 186
    path(d, arc_pts(c, c, r, 0, 359.9))
    path(d, arc_pts(c - 250, c, 210, -38, 38))
    path(d, arc_pts(c + 250, c, 210, 142, 218))
    out["sport"] = im

    im, d = canvas()                                   # jeunesse : ballon de baudruche
    d.ellipse([136, 46, 376, 316], outline=255, width=SW)
    d.polygon([(256, 300), (226, 352), (286, 352)], fill=255)
    path(d, [(256 + 18 * math.sin((y - 352) / 114 * 2 * math.pi), y) for y in range(352, 467, 6)], width=SW - 8)
    out["kids"] = im

    im, d = canvas()                                   # documentaires : globe
    c, r = 256, 186
    path(d, arc_pts(c, c, r, 0, 359.9))
    d.ellipse([c - 82, c - r, c + 82, c + r], outline=255, width=SW - 6)
    path(d, [(c - r, c), (c + r, c)], width=SW - 6)
    out["documentary"] = im

    im, d = canvas()                                   # arts et culture : notes de musique
    d.ellipse([88, 336, 208, 428], fill=255)
    d.ellipse([304, 300, 424, 392], fill=255)
    path(d, [(190, 380), (190, 120)])
    path(d, [(406, 344), (406, 84)])
    d.polygon([(171, 96), (425, 46), (425, 116), (171, 166)], fill=255)
    out["arts"] = im

    im, d = canvas()                                   # direct : point + ondes
    d.ellipse([214, 214, 298, 298], fill=255)
    for r in (110, 190):
        path(d, arc_pts(256, 256, r, 140, 220))
        path(d, arc_pts(256, 256, r, -40, 40))
    out["live"] = im

    # --- genres des films et séries (en-tête « Genres », rangées par genre) ---
    im, d = canvas()                                   # action : éclair
    d.polygon([(290, 50), (120, 290), (240, 290), (200, 462), (392, 210), (270, 210), (330, 50)], fill=255)
    out["action"] = im

    def xf(pts, angle, cx=256, cy=256):
        """Pivote des points (repère centré) de angle degrés et les place au centre de l'icône."""
        c, s_ = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return [(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in pts]

    def bez(p0, p1, p2, n=24):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]) for t in (i / n for i in range(n + 1))]

    def mask(happy):
        """Masque de théâtre plein, penché, yeux et bouche découpés (comédie : sourire ; drame : bouche tombante)."""
        im, d = canvas()
        tilt = -14 if happy else 14
        outline = (bez((-178, -178), (0, -118), (178, -178)) + bez((178, -178), (196, 120), (0, 214))[1:]
                   + bez((0, 214), (-196, 120), (-178, -178))[1:])
        d.polygon(xf(outline, tilt), fill=255)

        def crescent(top, bottom):
            """Découpe en croissant plein (bords nets, pointes fines) : courbe du haut puis courbe du bas à rebours."""
            d.polygon(xf(bez(*top) + bez(*bottom)[::-1][1:-1], tilt), fill=0)
        # comédie : yeux plissés (arcs vers le haut) et sourire ; drame : les mêmes, retournés (haut / bas)
        eyes = [(((-128, -16), (-82, -92), (-36, -16)), ((-128, -16), (-82, -48), (-36, -16))),
                (((36, -16), (82, -92), (128, -16)), ((36, -16), (82, -48), (128, -16)))]
        mouth = bez((-118, 40), (0, 100), (118, 40)) + bez((118, 40), (0, 230), (-118, 40))[1:]
        if not happy:
            def flip(pts, c):
                return tuple((x, c - y) for x, y in pts)
            eyes = [(flip(t, -70), flip(b_, -70)) for t, b_ in eyes]
            # bouche plus petite et moins creusée que le sourire : elle tient dans le bas, plus étroit, du masque
            mouth = list(flip(bez((-90, 40), (0, 82), (90, 40)) + bez((90, 40), (0, 172), (-90, 40))[1:], 176))
        for top, bottom in eyes:
            crescent(top, bottom)
        d.polygon(xf(mouth, tilt), fill=0)
        return im

    im, d = canvas()                                   # aventure : boussole
    path(d, arc_pts(256, 256, 190, 0, 359.9))
    needle = xf([(0, -138), (46, 0), (0, 138), (-46, 0)], 45)
    d.polygon(needle, fill=255)
    d.ellipse([256 - 20, 256 - 20, 256 + 20, 256 + 20], fill=0)
    out["adventure"] = im

    out["comedy"] = mask(True)                          # comédie : masque souriant
    out["drama"] = mask(False)                          # drame : masque triste

    im, d = canvas()                                   # policier : menottes (deux anneaux reliés)
    path(d, arc_pts(152, 300, 112, 0, 359.9))
    path(d, arc_pts(360, 300, 112, 0, 359.9))
    path(d, [(184, 190), (256, 110), (328, 190)])
    out["crime"] = im

    im, d = canvas()                                   # fantastique : baguette et étoile
    path(d, [(96, 416), (300, 212)])
    pts = []
    for i in range(10):
        r = 110 if i % 2 == 0 else 46
        a = math.radians(-90 + i * 36)
        pts.append((360 + r * math.cos(a), 152 + r * math.sin(a)))
    d.polygon(pts, fill=255)
    out["fantasy"] = im

    im, d = canvas()                                   # guerre : bouclier
    path(d, [(256, 56), (420, 116), (420, 250)] + arc_pts(256, 250, 164, 0, 90)[1:]
         + arc_pts(256, 250, 164, 90, 180)[1:] + [(92, 116), (256, 56)])
    out["war"] = im

    im, d = canvas()                                   # histoire : sablier
    path(d, [(120, 70), (392, 70)])
    path(d, [(120, 442), (392, 442)])
    path(d, [(150, 70), (362, 442)])
    path(d, [(362, 70), (150, 442)])
    out["history"] = im

    im, d = canvas()                                   # horreur : fantôme
    top = arc_pts(256, 220, 150, 180, 360)
    path(d, top + [(406, 440), (356, 400), (306, 440), (256, 400), (206, 440), (156, 400), (106, 440), (106, 220)])
    d.ellipse([186, 180, 230, 236], fill=255)
    d.ellipse([282, 180, 326, 236], fill=255)
    out["horror"] = im

    im, d = canvas()                                   # mystère : point d'interrogation
    d.text((256, 256), "?", font=ImageFont.truetype(str(FONT), 520), fill=255, anchor="mm")
    out["mystery"] = im

    im, d = canvas()                                   # romance : cœur
    pts = []
    for i in range(0, 361, 4):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((256 + x * 12.5, 236 - y * 12.5))
    d.line(pts + pts[:2], fill=255, width=SW, joint="curve")
    out["romance"] = im

    im, d = canvas()                                   # science-fiction : planète à anneau
    d.ellipse([40, 206, 472, 306], outline=255, width=SW - 8)          # anneau (arrière)
    d.ellipse([116, 116, 396, 396], fill=0)                             # la planète cache l'arrière de l'anneau
    path(d, arc_pts(256, 256, 122, 0, 359.9))                           # planète
    d.arc([40, 206, 472, 306], 15, 165, fill=255, width=SW - 8)         # anneau (avant)
    out["scifi"] = im

    im, d = canvas()                                   # thriller : couteau, pointe en bas à gauche
    knife_blade = [(-40, -62), (40, -62), (40, 110)] + bez((40, 110), (34, 200), (-40, 236))[1:]
    d.polygon(xf(knife_blade, 45, 262, 250), fill=255)
    handle = [(-30, -224), (30, -224), (30, -96), (-30, -96)]
    d.polygon(xf(handle, 45, 262, 250), fill=255)
    for x, y in xf([(0, -224)], 45, 262, 250):          # bout du manche arrondi
        d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=255)
    d.polygon(xf([(-66, -96), (66, -96), (66, -74), (-66, -74)], 45, 262, 250), fill=255)   # garde
    out["thriller"] = im

    im, d = canvas()                                   # western : cactus
    path(d, [(256, 440), (256, 80)])
    path(d, [(256, 300), (150, 300), (150, 190)])
    path(d, [(256, 250), (362, 250), (362, 150)])
    out["western"] = im

    im, d = canvas()                                   # familial : maison
    path(d, [(70, 256), (256, 86), (442, 256)])
    path(d, [(120, 220), (120, 430), (392, 430), (392, 220)])
    d.rounded_rectangle([220, 310, 292, 430], radius=10, fill=255)
    out["family"] = im
    return out


# icônes pleines à découpes (masques de théâtre) : la dilatation abîmerait les yeux, la version grasse reste
# identique
BOLD_DILATE = {"comedy": 1, "drama": 1}


def write(masks, out, prefix, size):
    for name, mask in masks.items():
        dilate = BOLD_DILATE.get(name, 15)
        bold = mask.filter(ImageFilter.MaxFilter(dilate)) if dilate > 1 else mask   # MaxFilter(1) plante Pillow
        for suffix, m_ in (("", mask), ("_bold", bold)):
            a = m_.resize((size, size), Image.LANCZOS)
            im = Image.new("RGBA", (size, size), (255, 255, 255, 0))
            im.putalpha(a)
            im.save(out / f"{prefix}{name}{suffix}.png", optimize=True)


def main(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # deux graisses : normale (repos) et grasse (focus), trait ~38 -> ~52 px par dilatation
    write(icons(), out, "osd_", OUT)
    genres = out.parent / "genres"
    genres.mkdir(exist_ok=True)
    write(genre_icons(), genres, "", 256)
    print("icônes écrites dans", out, "et", genres)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/icons")
