# Nickel : suivi des replays (Catch-up TV & More) et des vidéos YouTube (extension YouTube), pour les rangées
# « Reprendre » (TV, YouTube) et « Récent » (YouTube) de l'accueil. Chaque élément retient sa source (replay, youtube).
#
# Au début d'une lecture lancée depuis une liste du replay (onglet TV, accueil), le service (service/player.py)
# retient l'élément (chemin plugin://, titre, images, résumé) puis sa position ; ce fichier tient le tout :
# addon_data/script.nickel.helper/replay.json, clé = chemin plugin:// de l'élément.

import json
import time
import urllib.parse

import xbmc
import xbmcgui
import xbmcvfs

STATE_FILE = 'special://profile/addon_data/script.nickel.helper/replay.json'
SOURCES = {'plugin://plugin.video.catchuptvandmore': 'replay', 'plugin://plugin.video.youtube': 'youtube'}
BADGES = {'replay': 'REPLAY', 'youtube': ''}
KEEP = 60                                   # éléments gardés au plus


def load_state():
    try:
        with open(xbmcvfs.translatePath(STATE_FILE), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    path = xbmcvfs.translatePath(STATE_FILE)
    xbmcvfs.mkdirs(path.rsplit('/', 1)[0])
    items = sorted(state.items(), key=lambda kv: kv[1].get('lastplayed', ''), reverse=True)[:KEEP]
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(dict(items), f, ensure_ascii=False, indent=1)


def current_item():
    """Replay en cours de lecture : chemin plugin:// d'origine (lecteur, sinon élément au focus de la liste), titre,
    images et résumé tels que le lecteur les a reçus."""
    path = next((p for p in (xbmc.getInfoLabel('Player.Filenameandpath'), xbmc.getInfoLabel('ListItem.FileNameAndPath'))
                 if p.startswith(tuple(SOURCES))), '')
    if not path:
        return None
    source = next(v for k, v in SOURCES.items() if path.startswith(k))
    lab = xbmc.getInfoLabel
    art = {k: lab(f'Player.Art({k})') for k in ('thumb', 'fanart', 'poster', 'landscape')}
    return {'kind': 'replay', 'source': source, 'key': path, 'path': path,
            'title': lab('VideoPlayer.Title') or lab('Player.Title') or lab('ListItem.Label'),
            'show': lab('VideoPlayer.TVShowTitle'), 'plot': lab('VideoPlayer.Plot'),
            'art': {k: v for k, v in art.items() if v}, 'time': time.time()}


def record(current, position, total):
    """Appelé par le service à l'arrêt : position (s) et durée ; vu au-delà de 90 %."""
    if not current.get('key') or not current.get('title') or not total or total < 120:   # direct, extrait : pas suivi
        return
    state = load_state()
    st = state.get(current['key']) or {}
    st.update({k: current.get(k) for k in ('path', 'title', 'show', 'plot', 'art')})
    st['source'] = current.get('source', 'replay')
    st.update({'position': position, 'total': total, 'lastplayed': time.strftime('%Y-%m-%d %H:%M:%S'),
               'watched': position >= 0.9 * total})
    state[current['key']] = st
    save_state(state)


def _item(key, st):
    li = xbmcgui.ListItem(st.get('title') or '', offscreen=True)
    art = st.get('art') or {}
    li.setArt({**{k: v for k, v in art.items() if v},
               'fanart': art.get('fanart') or art.get('landscape') or art.get('thumb') or ''})
    tag = li.getVideoInfoTag()
    tag.setTitle(st.get('title') or '')
    tag.setPlot(st.get('plot') or '')
    if st.get('show'):
        tag.setTvShowTitle(st['show'])
    if not st.get('watched'):
        tag.setResumePoint(float(st.get('position') or 0), float(st.get('total') or 0))
    li.setProperty('IsPlayable', 'true')
    badge = BADGES.get(st.get('source', 'replay'), '')
    if badge:
        li.setProperty('nickel_badge', badge)
    li.addContextMenuItems([('Retirer de Reprendre', 'RunScript(script.nickel.helper,action=nickel_replay_forget,'
                             f'key={urllib.parse.quote(key, safe="")})')])
    return st.get('path') or key, li, False


def _sorted(source):
    return [(k, st) for k, st in sorted(load_state().items(), key=lambda kv: kv[1].get('lastplayed', ''), reverse=True)
            if st.get('source', 'replay') == source]


def resume_items(limit=25, source='replay'):
    """Éléments commencés et pas finis (replays, ou vidéos YouTube), le plus récent d'abord : [(chemin, ListItem, False)]."""
    return [_item(k, st) for k, st in _sorted(source)
            if not st.get('watched') and (st.get('position') or 0) >= 30][:limit]


def forget(key):
    state = load_state()
    if state.pop(key, None) is not None:
        save_state(state)
