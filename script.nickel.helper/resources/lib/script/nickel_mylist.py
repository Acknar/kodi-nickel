"""Listes personnelles : « Plus tard » (plustard.json) et Favoris (favoris de Kodi et favoris.json) ; élément au
focus et son classement (bibliothèque, Replay, Streaming).

Déplacé d'actions.py le 7 décembre 2026 ; actions.py réexporte les actions (RunScript action=…)."""
import os
import xbmcgui
import xbmcvfs
from resources.lib.utilities import DIALOG, condition, infolabel, json_call, urllib, xbmc


# --- Nickel : « Plus tard » (liste du helper) et « Favori » (favoris de Kodi) --------------------------------------------
# Boutons de la fiche (Films, Séries, Docus, Streaming) et de l'aperçu du Replay ; écran « Ma liste » de l'accueil
# (resources/lib/plugin/nickel_lists.py). La liste « Plus tard » est dans addon_data/script.nickel.helper/plustard.json.
NICKEL_LATER_FILE = 'special://profile/addon_data/script.nickel.helper/plustard.json'


def _nickel_later_load():
    import json as _json
    try:
        with open(xbmcvfs.translatePath(NICKEL_LATER_FILE), encoding='utf-8') as f:
            return _json.load(f)
    except (OSError, ValueError):
        return []


def _nickel_later_save(items):
    import json as _json
    path = xbmcvfs.translatePath(NICKEL_LATER_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        _json.dump(items, f, ensure_ascii=False)
    xbmcgui.Window(10000).setProperty('nickel_later_revision', str(os.stat(path).st_mtime_ns))


def _nickel_current_item(container=''):
    """Élément au focus (fiche, ou Container(N) de l'aperçu du Replay) : chemin, titre, images, résumé, type."""
    prefix = f'Container({container}).ListItem' if container else 'ListItem'
    info = lambda name: xbmc.getInfoLabel(f'{prefix}.{name}')
    folder = xbmc.getCondVisibility(f'{prefix}.IsFolder')
    path = (info('FolderPath') if folder else info('FileNameAndPath')) or info('FileNameAndPath')
    dbtype, dbid = info('DBType'), info('DBID')
    item = {'path': path, 'label': info('Title') or info('Label'), 'plot': info('Plot'), 'folder': bool(folder),
            'thumb': info('Art(poster)') or info('Art(thumb)') or info('Icon'), 'fanart': info('Art(fanart)'),
            'dbtype': dbtype, 'dbid': dbid if dbid.isdigit() and int(dbid) > 0 else '', 'year': info('Year'),
            'duration': info('Duration(secs)')}
    item['key'] = f"{dbtype}:{item['dbid']}" if item['dbid'] and dbtype else path
    item['genre'] = info('Genre')
    item['source'], item['type'] = _nickel_classify(item, info('Season'), info('Episode'))
    if item['source'] == 'streaming':
        item['premiered'] = info('Property(nickel_stream_date)')
        try:
            item['rating'] = float(info('Property(nickel_stream_rating)') or 0)
        except ValueError:
            item['rating'] = 0
    return item


NICKEL_FAV_META = 'special://profile/addon_data/script.nickel.helper/favoris.json'


def _nickel_classify(item, season='', episode=''):
    """(source, type) d'un élément : source library / replay / streaming ; type movie / tvshow / docu (onglets Films,
    Séries, Docus). Replay : épisode (S4 E18…) ou dossier d'émission -> séries ; genre documentaire -> docus ;
    sinon films."""
    import re
    path, dbtype, genre = item.get('path', ''), item.get('dbtype', ''), (item.get('genre') or '').lower()
    if path.startswith('plugin://plugin.video.catchuptvandmore'):
        source = 'replay'
    elif path.startswith(('plugin://plugin.video.themoviedb.helper', 'plugin://script.nickel.helper/?nickel=stream')):
        source = 'streaming'
    else:
        source = 'library'
    if 'docu' in genre:
        return source, 'docu'
    if dbtype in ('tvshow', 'season', 'episode'):
        return source, 'tvshow'
    if source == 'library' and dbtype == 'movie' and item.get('dbid'):
        details = json_call('VideoLibrary.GetMovieDetails', params={'movieid': int(item['dbid'])}, properties=['tag'],
                            parent='nickel_classify').get('result', {}).get('moviedetails', {})
        return source, 'docu' if 'Documentaires' in details.get('tag', []) else 'movie'
    if source == 'replay' and (item.get('folder') or (season and episode) or
                               re.search(r'\bS\d+\s*E\d+\b|\b[EÉ]pisode\s*\d+', item.get('label', ''), re.I)):
        return source, 'tvshow'
    return source, 'movie'


def _nickel_fav_meta(update=None, remove=None):
    """Fiches des favoris ajoutés depuis Nickel (type, source, résumé…), par chemin ; Kodi ne garde que titre et image."""
    import json as _json
    path = xbmcvfs.translatePath(NICKEL_FAV_META)
    try:
        with open(path, encoding='utf-8') as f:
            meta = _json.load(f)
    except (OSError, ValueError):
        meta = {}
    if update or remove:
        if update:
            meta[update['path']] = update
        if remove:
            meta.pop(remove, None)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            _json.dump(meta, f, ensure_ascii=False)
    return meta


def _nickel_is_favourite(path):
    result = json_call('Favourites.GetFavourites', properties=['path', 'windowparameter'],
                       parent='nickel_favourite').get('result', {})
    return any(path and path in (f.get('path'), f.get('windowparameter')) for f in (result.get('favourites') or []))


def nickel_list_state(container='', **kwargs):
    """Propriétés lues par les boutons : nickel_later et nickel_fav (1 si l'élément y est déjà)."""
    item = _nickel_current_item(container)
    home = xbmcgui.Window(10000)
    if not container and condition('Window.IsVisible(movieinformation)'):
        key = infolabel('ListItem.Property(nickel_stream_key)')
        if key:
            from resources.lib.plugin.nickel_stream import load_state
            state = load_state().get(key, {})
            number = infolabel('ListItem.Property(nickel_episode_key)')
            watched = state.get('watched')
            if number:
                watched = state.get('episodes', {}).get(number, {}).get('watched', state.get('episodes_read', watched))
            xbmcgui.Window(12003).setProperty('nickel_seen', str(int(bool(watched))))
    home.setProperty('nickel_later', '1' if any(i['key'] == item['key'] for i in _nickel_later_load()) else '')
    home.setProperty('nickel_fav', '1' if _nickel_is_favourite(item['path']) else '')


def nickel_toggle_later(container='', key='', **kwargs):
    items = _nickel_later_load()
    key = urllib.unquote(key) if key else ''
    if key:                                                # depuis « Ma liste » : retrait par clé
        items = [i for i in items if i['key'] != key]
        _nickel_later_save(items)
        xbmc.executebuiltin('Container.Refresh')
        return
    item = _nickel_current_item(container)
    if not item['path']:
        return
    if any(i['key'] == item['key'] for i in items):
        items = [i for i in items if i['key'] != item['key']]
        DIALOG.notification('Plus tard', f"{item['label']} : retiré", time=2500)
    else:
        items.insert(0, item)
        DIALOG.notification('Plus tard', f"{item['label']} : ajouté", time=2500)
    _nickel_later_save(items)
    nickel_list_state(container)


def nickel_toggle_favourite(container='', **kwargs):
    """Ajoute l'élément aux favoris de Kodi, ou l'en retire (Favourites.AddFavourite ajoute ou retire)."""
    item = _nickel_current_item(container)
    if not item['path']:
        return
    was = _nickel_is_favourite(item['path'])
    if item['folder']:
        params = {'title': item['label'], 'type': 'window', 'window': 'videos', 'windowparameter': item['path']}
    else:
        params = {'title': item['label'], 'type': 'media', 'path': item['path']}
    if item['thumb']:
        params['thumbnail'] = item['thumb']
    json_call('Favourites.AddFavourite', params=params, parent='nickel_favourite')
    now = _nickel_is_favourite(item['path'])
    _nickel_fav_meta(update=item if now else None, remove=None if now else item['path'])
    if now != was:
        import time
        xbmcgui.Window(10000).setProperty('nickel_fav_revision', str(time.time_ns()))
        DIALOG.notification('Favoris', f"{item['label']} : {'ajouté' if now else 'retiré'}", time=2500)
    nickel_list_state(container)
