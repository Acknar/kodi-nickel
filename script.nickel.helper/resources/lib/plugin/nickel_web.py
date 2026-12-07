# Nickel : accès rapide de Web dans l'accueil de Kodi. Pages récentes (historique) et favoris (marque-pages) du Chromium
# de la session TV, lus dans son profil (~/.config/chromium/Default) ; chaque page s'ouvre dans ce Chromium (mêmes
# options que son entrée de bureau : navigation aux flèches, extension Nickel TV).
#
#   plugin://script.nickel.helper/?info=nickel_recent&section=web       pages récentes (rangée « Récent »)
#   plugin://script.nickel.helper/?nickel=list&kind=fav&section=web     favoris (rangée « Favoris »)
#   plugin://script.nickel.helper/?nickel=web_open&url=...              ouvre la page dans Chromium
#
# Les bases de Chromium sont verrouillées pendant qu'il tourne : elles sont copiées avant lecture. Vignettes : carte
# sombre au format des rangées, avec l'icône du site (base Favicons de Chromium), mises en cache par site.

import glob
import hashlib
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import tempfile
import time
import urllib.parse

import xbmc
import xbmcgui
import xbmcvfs

PROFILE = os.path.expanduser('~/.config/chromium/Default')
DESKTOP = [os.path.expanduser('~/.local/share/applications/chromium-tv.desktop'),
           '/usr/share/applications/chromium-browser.desktop']
CACHE = xbmcvfs.translatePath('special://profile/addon_data/script.nickel.helper/web/')
OPEN = 'plugin://script.nickel.helper/?nickel=web_open&url='
SHOTS = os.path.join(CACHE, 'captures')
SHOTS_MAX_AGE = 3 * 86400        # capture refaite après 3 jours


def _query(db, sql, args=()):
    """Lignes d'une base SQLite de Chromium (copiée : l'original est verrouillé tant que Chromium tourne)."""
    src = os.path.join(PROFILE, db)
    if not os.path.exists(src):
        return []
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, 'db')
        shutil.copyfile(src, copy)
        con = sqlite3.connect(copy)
        try:
            return con.execute(sql, args).fetchall()
        except sqlite3.Error as exc:
            xbmc.log(f'[nickel] web : lecture de {db} impossible : {exc}', xbmc.LOGWARNING)
            return []
        finally:
            con.close()


def recent(limit=12):
    """Pages récemment visitées (les plus récentes d'abord, une par adresse)."""
    out, seen = [], set()
    for url, title in _query('History', 'SELECT url, title FROM urls WHERE hidden = 0 '
                                        'ORDER BY last_visit_time DESC LIMIT 300'):
        if not url.startswith(('http://', 'https://')) or url in seen:
            continue
        seen.add(url)
        out.append((url, title))
        if len(out) >= limit:
            break
    return out


def bookmarks():
    """Marque-pages (barre, autres, appareil mobile), dans l'ordre de Chromium."""
    try:
        with open(os.path.join(PROFILE, 'Bookmarks'), encoding='utf-8') as f:
            roots = json.load(f).get('roots', {})
    except (OSError, ValueError):
        return []
    out = []

    def walk(node):
        if node.get('type') == 'url' and node.get('url', '').startswith(('http://', 'https://')):
            out.append((node['url'], node.get('name', '')))
        for child in node.get('children', []):
            walk(child)
    for key in ('bookmark_bar', 'other', 'synced'):
        if key in roots:
            walk(roots[key])
    return out


def _card(url):
    """Vignette 16:9 : fond sombre et icône du site au centre (sinon l'initiale du site)."""
    host = urllib.parse.urlparse(url).hostname or ''
    path = os.path.join(CACHE, hashlib.sha1(host.encode()).hexdigest()[:16] + '.png')
    if os.path.exists(path):
        return path
    os.makedirs(CACHE, exist_ok=True)
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont
    card = Image.new('RGB', (640, 360), (27, 27, 26))
    rows = _query('Favicons', 'SELECT b.image_data, b.width FROM icon_mapping m '
                              'JOIN favicon_bitmaps b ON b.icon_id = m.icon_id '
                              'WHERE m.page_url LIKE ? ORDER BY b.width DESC LIMIT 1', (f'%://{host}%',))
    icon = None
    if rows and rows[0][0]:
        try:
            icon = Image.open(BytesIO(rows[0][0])).convert('RGBA')
        except OSError:
            icon = None
    if icon is not None:
        size = 128 if icon.width >= 64 else 96
        icon = icon.resize((size, size), Image.LANCZOS)
        card.paste(icon, ((640 - size) // 2, (360 - size) // 2), icon)
    else:
        letter = (host.replace('www.', '')[:1] or '?').upper()
        draw = ImageDraw.Draw(card)
        try:
            font = ImageFont.truetype(xbmcvfs.translatePath('special://skin/fonts/Inter/Inter-Bold.ttf'), 150)
        except OSError:
            font = ImageFont.load_default()
        box = draw.textbbox((0, 0), letter, font=font)
        draw.text(((640 - (box[2] - box[0])) // 2 - box[0], (360 - (box[3] - box[1])) // 2 - box[1]), letter,
                  font=font, fill=(235, 237, 238))
    card.save(path)
    return path


def _shot(url):
    """Dernière capture de la page (web_shots.py) et son âge en secondes, ou (None, None)."""
    found = sorted(glob.glob(os.path.join(SHOTS, hashlib.sha1(url.encode()).hexdigest()[:16] + '-*.png')))
    if not found:
        return None, None
    try:
        stamp = int(found[-1].rsplit('-', 1)[1][:-4])
    except ValueError:
        stamp = 0
    return found[-1], time.time() - stamp


def _capture(urls):
    """Captures manquantes ou anciennes faites en arrière-plan ; elles s'affichent au prochain chargement des rangées."""
    if not urls:
        return
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web_shots.py')
    try:
        subprocess.run(['setsid', '-f', 'python3', '-I', script, SHOTS, PROFILE] + urls,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        xbmc.log(f'[nickel] web : captures impossibles : {exc}', xbmc.LOGWARNING)


def items(pages):
    """[(chemin, ListItem, dossier)] pour les rangées de l'accueil : capture de la page, sinon carte avec l'icône du
    site ; ni adresse ni légende (le titre de la page s'affiche au-dessus des rangées)."""
    out, todo = [], []
    for url, title in pages:
        host = (urllib.parse.urlparse(url).hostname or '').replace('www.', '')
        li = xbmcgui.ListItem(title or host, offscreen=True)
        li.setLabel2(host)
        tag = li.getVideoInfoTag()
        tag.setTitle(title or host)
        li.setProperty('nickel_nolabel', '1')
        art, age = _shot(url)
        if art is None or age > SHOTS_MAX_AGE:
            todo.append(url)
        if art is None:
            try:
                art = _card(url)
            except Exception as exc:                      # vignette facultative
                xbmc.log(f'[nickel] web : vignette de {host} impossible : {exc}', xbmc.LOGWARNING)
                art = ''
        li.setArt({'thumb': art, 'icon': art})
        out.append((OPEN + urllib.parse.quote(url, safe=''), li, False))
    _capture(todo)
    return out


def open_url(url):
    """Ouvre la page dans le Chromium de la session TV (dans un nouvel onglet s'il est déjà ouvert)."""
    cmd = None
    for desktop in DESKTOP:
        try:
            with open(desktop, encoding='utf-8') as f:
                for line in f:
                    if line.startswith('Exec='):
                        cmd = [a for a in shlex.split(line[5:].strip()) if not a.startswith('%')]
                        break
        except OSError:
            continue
        if cmd:
            break
    cmd = (cmd or ['chromium-browser']) + [url]
    xbmc.log(f'[nickel] web : ouverture de {url}', xbmc.LOGINFO)
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
