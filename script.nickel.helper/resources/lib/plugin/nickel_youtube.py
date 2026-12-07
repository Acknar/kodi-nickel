# Nickel : accès rapide de YouTube dans l'accueil de Kodi. YouTube s'ouvre dans l'application « YouTube » de la session
# TV (interface TV de YouTube dans un Firefox dédié, youtube-tv.desktop de la configuration de la machine), dont l'historique ne garde
# pas les vidéos regardées : la rangée propose donc des raccourcis vers les rubriques de l'interface TV.
#
#   plugin://script.nickel.helper/?info=nickel_recent&section=youtube   rangée « Raccourcis »
#   plugin://script.nickel.helper/?nickel=youtube_open&url=...          ouvre YouTube à cette rubrique
#
# Firefox est lancé avec --no-remote : une adresse ne peut pas être passée à la fenêtre déjà ouverte. S'il tourne, il
# est fermé puis relancé sur la rubrique choisie.

import os
import shlex
import subprocess
import time
import urllib.parse

import xbmc
import xbmcgui
import xbmcvfs

TV = 'https://www.youtube.com/tv'
SHORTCUTS = [('Accueil', TV + '#/', 'home'),
             ('Abonnements', TV + '#/browse?c=FEsubscriptions', 'subs'),
             ('À regarder plus tard', TV + '#/browse?c=VLWL', 'later'),
             ('Historique', TV + '#/browse?c=FEhistory', 'history'),
             ('Rechercher', TV + '#/search', 'search')]
DESKTOP = os.path.expanduser('~/.local/share/applications/youtube-tv.desktop')
PROFILE_MARK = 'youtube-tv/profile'
CACHE = xbmcvfs.translatePath('special://profile/addon_data/script.nickel.helper/youtube/')
OPEN = 'plugin://script.nickel.helper/?nickel=youtube_open&url='


def _glyph(draw, slug, cx, cy, u, ink):
    """Pictogramme de la rubrique, centré sur (cx, cy), u = unité de dessin."""
    if slug == 'home':
        draw.polygon([(cx - 9 * u, cy - u), (cx, cy - 9 * u), (cx + 9 * u, cy - u)], fill=ink)
        draw.rectangle((cx - 6 * u, cy - 2 * u, cx + 6 * u, cy + 8 * u), fill=ink)
        draw.rectangle((cx - 1.6 * u, cy + 2.5 * u, cx + 1.6 * u, cy + 8 * u), fill=RED)
    elif slug == 'subs':
        draw.rounded_rectangle((cx - 6 * u, cy - 9 * u, cx + 6 * u, cy - 7.4 * u), radius=u, fill=ink)
        draw.rounded_rectangle((cx - 8 * u, cy - 6.4 * u, cx + 8 * u, cy - 4.8 * u), radius=u, fill=ink)
        draw.rounded_rectangle((cx - 10 * u, cy - 3.6 * u, cx + 10 * u, cy + 9 * u), radius=2 * u, fill=ink)
        draw.polygon([(cx - 2.5 * u, cy - 0.6 * u), (cx - 2.5 * u, cy + 6 * u), (cx + 3.5 * u, cy + 2.7 * u)], fill=RED)
    elif slug in ('later', 'history'):
        r = 8.5 * u
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ink, width=int(1.8 * u))
        draw.line((cx, cy - 5 * u, cx, cy), fill=ink, width=int(1.8 * u))
        draw.line((cx, cy, cx + 3.8 * u, cy + 3 * u), fill=ink, width=int(1.8 * u))
        if slug == 'history':                         # flèche de retour sur le cadran
            draw.arc((cx - r, cy - r, cx + r, cy + r), 150, 215, fill=RED, width=int(2.4 * u))
            ax, ay = cx - r * 0.87, cy + r * 0.5
            draw.polygon([(ax - 3.2 * u, ay - 1.2 * u), (ax + 2.6 * u, ay - 1.4 * u), (ax - 0.4 * u, ay + 3.4 * u)],
                         fill=ink)
    elif slug == 'search':
        r = 6 * u
        ox, oy = cx - 2 * u, cy - 2 * u
        draw.ellipse((ox - r, oy - r, ox + r, oy + r), outline=ink, width=int(2 * u))
        draw.line((ox + r * 0.7, oy + r * 0.7, cx + 8 * u, cy + 8 * u), fill=ink, width=int(2.6 * u))


RED = (230, 33, 41)


def _card(label, slug):
    """Vignette 16:9 : tuile rouge de YouTube avec le pictogramme de la rubrique, nom de la rubrique dessous."""
    path = os.path.join(CACHE, slug + '-v2.png')
    if os.path.exists(path):
        return path
    os.makedirs(CACHE, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont
    S = 3                                                 # dessin agrandi puis réduit (bords lissés)
    W, H = 640 * S, 360 * S
    card = Image.new('RGB', (W, H), (27, 27, 26))
    draw = ImageDraw.Draw(card)
    tile = (W // 2 - 66 * S, 52 * S, W // 2 + 66 * S, 184 * S)
    draw.rounded_rectangle(tile, radius=30 * S, fill=RED)
    _glyph(draw, slug, W // 2, 118 * S, 4.2 * S, (255, 255, 255))
    try:
        font = ImageFont.truetype(xbmcvfs.translatePath('special://skin/fonts/Inter/Inter-Bold.ttf'), 40 * S)
    except OSError:
        font = ImageFont.load_default()
    box = draw.textbbox((0, 0), label, font=font)
    draw.text(((W - (box[2] - box[0])) // 2 - box[0], 230 * S), label, font=font, fill=(235, 237, 238))
    card.resize((640, 360), Image.LANCZOS).save(path)
    return path


def shortcut_items():
    # Les rubriques ci-dessous sont propres au lanceur Firefox de la session KDE.
    if xbmc.getCondVisibility('System.Platform.Android'):
        return []
    out = []
    for label, url, slug in SHORTCUTS:
        li = xbmcgui.ListItem(label, offscreen=True)
        li.setLabel2('YouTube')
        li.setProperty('nickel_nolabel', '1')     # nom déjà dans la vignette : pas de légende
        tag = li.getVideoInfoTag()
        tag.setTitle(label)
        try:
            art = _card(label, slug)
        except Exception as exc:                          # vignette facultative
            xbmc.log(f'[nickel] youtube : vignette impossible : {exc}', xbmc.LOGWARNING)
            art = ''
        li.setArt({'thumb': art, 'icon': art})
        out.append((OPEN + urllib.parse.quote(url, safe=''), li, False))
    return out


def _running():
    r = subprocess.run(['pgrep', '-f', PROFILE_MARK], capture_output=True, text=True)
    return [p for p in r.stdout.split() if p.isdigit() and int(p) != os.getpid()]


def open_url(url):
    """Ouvre l'application YouTube de la session TV à la rubrique demandée (relancée si elle est déjà ouverte)."""
    cmd = None
    try:
        with open(DESKTOP, encoding='utf-8') as f:
            for line in f:
                if line.startswith('Exec='):
                    cmd = shlex.split(line[5:].strip())
                    break
    except OSError:
        pass
    if not cmd:
        xbmcgui.Dialog().notification('YouTube', "Application YouTube absente de la session TV", time=6000)
        return
    # dernière adresse de la ligne de commande (la page d'accueil de l'interface TV) remplacée par la rubrique
    for k in range(len(cmd) - 1, -1, -1):
        if cmd[k].startswith(TV):
            cmd[k] = url
            break
    else:
        cmd.append(url)
    if _running():
        subprocess.run(['pkill', '-f', PROFILE_MARK])
        for _ in range(50):                              # fermeture de Firefox (5 s au plus)
            if not _running():
                break
            time.sleep(0.1)
        time.sleep(1)                                     # verrou du profil libéré
    os.makedirs(CACHE, exist_ok=True)
    for attempt in (1, 2):
        xbmc.log(f'[nickel] youtube : ouverture de {url} ({attempt})', xbmc.LOGINFO)
        with open(os.path.join(CACHE, 'lancement.log'), 'w') as log:   # sortie de Firefox (diagnostic)
            # setsid -f : Firefox détaché de Kodi (pas de processus zombie à sa fermeture)
            subprocess.run(['setsid', '-f'] + cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        time.sleep(4)
        if _running():
            return
        time.sleep(1)                                     # Firefox refermé aussitôt (profil encore verrouillé) : relance
