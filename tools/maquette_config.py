#!/usr/bin/env python3
"""Maquette 21 : configuration des entrées du menu principal (version publique, Android compris).

1. Films / Séries pas encore configurés : au premier clic, « Où sont vos films ? » (mémoire interne, disque ou clé,
   réseau local, serveur multimédia), puis le navigateur de dossiers de Kodi.
2. TV : choix du fournisseur de chaînes (extensions TV de Kodi disponibles sur l'appareil), puis du service de replay.
3. Streaming / YouTube / Web : choix d'une application installée (ou, pour Streaming, le catalogue Nickel), ou
   retirer l'entrée du menu.
4. Paramètres → Menu principal : afficher / masquer, renommer, changer l'application ou la bibliothèque de chaque entrée.

Usage : python3 -I tools/maquette_config.py  ->  docs/maquettes/v3/21-configuration.jpg
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))   # lancé avec python3 -I : dossier des outils
from maquette_affichages import posters
from maquette_menus import BG, GREY, LIGHT, fade, font, icon

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "docs/maquettes/v3"
ACCENT = (214, 208, 192)
DOT = "sep/metal_dot_normal_l.png"


def ico(rel, h=46, color=ACCENT):
    return icon(rel, h if not rel.startswith("sep") else 16, color)


def home_bg():
    P = posters()
    im = Image.new("RGB", (1920, 1080), BG)
    bg = P[1].resize((1920, 2880)).crop((0, 700, 1920, 1780)).filter(ImageFilter.GaussianBlur(30))
    im.paste(Image.blend(bg, Image.new("RGB", bg.size, BG), 0.62), (0, 0))
    d = ImageDraw.Draw(im)
    items = ["Films", "Séries", "TV", "Streaming", "YouTube", "Web", "Apps"]
    f, fb = font("SemiBold", 36), font("Bold", 46)
    ws = [d.textlength(t, font=fb if t == "Films" else f) for t in items]
    x = 960 - (sum(ws) + 72 * (len(items) - 1)) / 2
    for t, w in zip(items, ws):
        d.text((x, 540), t, font=fb if t == "Films" else f, fill=fade(LIGHT if t == "Films" else GREY, 0.5), anchor="lm")
        x += w + 72
    return im


def dialog(base, title, subtitle, entries, focus=0, note=""):
    """Choix au centre de l'écran flouté (même style que les menus Nickel : titre, puis choix avec icône)."""
    im = base.filter(ImageFilter.GaussianBlur(18))
    im = Image.blend(im, Image.new("RGB", im.size, BG), 0.55)
    d = ImageDraw.Draw(im)
    x0, y = 560, 250
    d.text((x0, y), title, font=font("Bold", 48), fill=LIGHT, anchor="lm")
    y += 56
    if subtitle:
        d.text((x0, y), subtitle, font=font("Regular", 28), fill=(170, 171, 171), anchor="lm")
        y += 60
    step = 84 if len(entries) <= 6 else 64
    for n, (rel, label, detail) in enumerate(entries):
        y += step
        foc = n == focus
        ic = ico(rel)
        im.paste(ic, (x0 - 56 - ic.width // 2, y - ic.height // 2), ic)
        d.text((x0, y), label, font=font("SemiBold", 40 if foc else 36), fill=LIGHT if foc else GREY, anchor="lm")
        if detail:
            d.text((x0 + 620, y), detail, font=font("Regular", 26), fill=(130, 131, 131), anchor="lm")
    if note:
        d.text((x0, y + 90), note, font=font("Regular", 26), fill=(130, 131, 131), anchor="lm")
    return im


def settings_page():
    im = Image.new("RGB", (1920, 1080), BG)
    d = ImageDraw.Draw(im)
    d.text((80, 80), "Paramètres", font=font("Bold", 48), fill=LIGHT, anchor="lm")
    ic = icon("icons/osd_settings_bold.png", 46, LIGHT)
    d.text((1840, 80), "21:14", font=font("SemiBold", 48), fill=LIGHT, anchor="rm")
    d.text((80, 190), "Menu principal", font=font("Bold", 40), fill=LIGHT, anchor="lm")
    rows = [("Films", "Affiché", "Bibliothèque : Disque USB / Films"),
            ("Séries", "Affiché", "Bibliothèque : Réseau / NAS / Séries"),
            ("TV", "Affiché", "Free (IPTV Simple) · Replay : Catch-up TV & More"),
            ("Streaming", "Affiché", "Catalogue Nickel (TMDb)"),
            ("YouTube", "Affiché", "Application : SmartTube"),
            ("Web", "Masqué", "Application : Firefox"),
            ("Apps", "Affiché", "Extensions et applications")]
    y = 270
    for n, (name, state, detail) in enumerate(rows):
        foc = n == 4
        if foc:
            d.rounded_rectangle((60, y - 40, 1860, y + 40), radius=14, fill=(28, 28, 27))
        d.text((100, y), name, font=font("SemiBold", 36), fill=LIGHT if foc else GREY, anchor="lm")
        # interrupteur affiché / masqué
        on = state == "Affiché"
        d.rounded_rectangle((420, y - 18, 486, y + 18), radius=18, fill=ACCENT if on else (60, 60, 58))
        d.ellipse((452 if on else 424, y - 14, 480 if on else 452, y + 14), fill=BG if on else GREY)
        d.text((510, y), state, font=font("Regular", 28), fill=(170, 171, 171), anchor="lm")
        d.text((700, y), detail, font=font("Regular", 30), fill=(190, 192, 193), anchor="lm")
        y += 96
    d.text((100, y + 20), "OK : changer l'application ou la bibliothèque   ·   Options : renommer l'entrée   ·   "
           "Interrupteur : afficher / masquer", font=font("Regular", 26), fill=(130, 131, 131), anchor="lm")
    return im


def main():
    home = home_bg()
    films = dialog(home, "Où sont vos films ?", "Films n'est pas encore relié à une bibliothèque.", [
        ("icons/osd_settings_bold.png", "Mémoire de l'appareil", "dossier local"),
        ("genres/channels_bold.png", "Disque dur ou clé USB", "stockage branché"),
        ("genres/categories_bold.png", "Réseau local", "partage Windows (SMB), NFS, UPnP"),
        ("genres/live_bold.png", "Serveur multimédia", "Jellyfin, Plex, Emby (extension)"),
        ("icons/osd_exit_bold.png", "Masquer Films du menu", "réaffichable dans Paramètres"),
        (DOT, "Plus tard", ""),
    ], focus=2, note="Puis : choix du dossier (navigateur de Kodi) et analyse des films.")
    tv = dialog(home, "Fournisseur de chaînes", "Extensions TV de Kodi disponibles sur cet appareil.", [
        ("genres/channels_bold.png", "Free (Freebox TV)", "opérateur · Freebox TV"),
        ("genres/channels_bold.png", "Orange, SFR, Bouygues…", "liste de chaînes M3U · IPTV Simple"),
        ("genres/live_bold.png", "Tuner TNT réseau", "HDHomeRun, VBox, DVBLink"),
        ("genres/live_bold.png", "Serveur TV", "Tvheadend, NextPVR, MythTV, DVBViewer…"),
        ("genres/channels_bold.png", "Décodeur Enigma2", "Vu+, Dreambox…"),
        ("genres/entertainment_bold.png", "Chaînes en ligne", "Pluto TV, Zattoo, Filmon, waipu.tv"),
        ("genres/categories_bold.png", "Serveur multimédia", "Jellyfin (Kofin), MediaPortal"),
        ("icons/osd_more_bold.png", "Toutes les extensions TV…", "liste complète de l'appareil"),
        ("icons/osd_exit_bold.png", "Masquer TV du menu", ""),
    ], focus=0, note="Puis : « Service de replay ».")
    replay = dialog(home, "Service de replay", "Pour l'entrée « Replay » de la TV.", [
        ("genres/replay_bold.png", "Catch-up TV & More", "presque toutes les chaînes françaises"),
        ("genres/replay_bold.png", "France.tv", "extension officielle de France Télévisions"),
        ("genres/replay_bold.png", "Arte", "Arte (replay et direct)"),
        ("icons/osd_more_bold.png", "Application installée…", "TF1+, M6+, france.tv, Arte…"),
        (DOT, "Aucun", "l'entrée Replay est masquée"),
    ], focus=0)
    app = dialog(home, "YouTube : quelle application ?", "Applications installées sur cet appareil.", [
        ("genres/arts_bold.png", "SmartTube", "com.teamsmart.videomanager.tv"),
        ("genres/arts_bold.png", "YouTube", "com.google.android.youtube.tv"),
        ("genres/categories_bold.png", "Navigateur web", "youtube.com/tv"),
        ("icons/osd_more_bold.png", "Parcourir les applications…", "toutes celles de l'appareil"),
        ("icons/osd_exit_bold.png", "Retirer YouTube du menu", "réaffichable dans Paramètres"),
    ], focus=0, note="Streaming propose aussi « Catalogue Nickel (TMDb) » ; Web, le navigateur.")
    screens = [
        ("1. Films (ou Séries) pas configurés : où est la bibliothèque ?", films),
        ("2. TV : fournisseur de chaînes", tv),
        ("3. TV : service de replay", replay),
        ("4. Streaming / YouTube / Web : application à ouvrir, ou retirer l'entrée", app),
        ("5. Paramètres → Menu principal : afficher, renommer, changer", settings_page()),
    ]
    board = Image.new("RGB", (3 * 640 + 80, 2 * (360 + 50) + 40), (24, 24, 23))
    d = ImageDraw.Draw(board)
    for n, (caption, sc) in enumerate(screens):
        x, y = 20 + (n % 3) * 660, 20 + (n // 3) * 420
        board.paste(sc.resize((640, 360), Image.LANCZOS), (x, y + 40))
        d.text((x, y + 6), caption, font=font("SemiBold", 17), fill=LIGHT)
    out = V3 / "21-configuration.jpg"
    board.save(out, quality=90)
    for n, (_, sc) in enumerate(screens):
        sc.resize((1280, 720), Image.LANCZOS).save(V3 / f"21-configuration-{n + 1}.jpg", quality=88)
    print(out)


if __name__ == "__main__":
    main()
