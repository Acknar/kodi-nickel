# Nickel : listes « Favoris » et « Plus tard » des onglets Films, Séries et Docus (rangées de la vue Rangées, filtres
# de l'en-tête dans les autres vues).
#
#   plugin://script.nickel.helper/?nickel=list&kind=fav|later&type=movie|tvshow|docu
#   plugin://script.nickel.helper/?nickel=genre&type=movie|tvshow|docu|all&index=N   N-ième genre le plus fourni
#   plugin://script.nickel.helper/?nickel=all[&seen=progress][&genre=NOM|docu][&order=dateadded]
#       type « Tout » (maquette v3 20) : films et séries de la bibliothèque ensemble (étiquette SÉRIE sur les séries)
#
# « Plus tard » : liste du helper (plustard.json). « Favoris » : favoris de Kodi ; leur type et leur source viennent de
# favoris.json (rempli par les boutons de Nickel), sinon de la bibliothèque, sinon du titre. Les éléments du Replay et
# du Streaming portent la propriété nickel_badge (étiquette REPLAY / STREAMING sur l'affiche).

import json
import sys
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin
from resources.lib.plugin import widget
import xbmcvfs

LATER_FILE = 'special://profile/addon_data/script.nickel.helper/plustard.json'
FAV_META = 'special://profile/addon_data/script.nickel.helper/favoris.json'
BADGES = {'replay': 'REPLAY', 'streaming': 'STREAMING'}
SECTION_TYPES = {'films': 'movie', 'series': 'tvshow', 'streaming': 'streaming', 'tv': 'tv'}


def _read(path, default):
    try:
        with open(xbmcvfs.translatePath(path), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _rpc(method, **params):
    out = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    return out.get('result') or {}


def _library():
    """Films et séries de la bibliothèque, par chemin (fichier du film, dossier de la série)."""
    lib = {}
    movies = _rpc('VideoLibrary.GetMovies', properties=['file', 'tag', 'title', 'art', 'plot', 'year', 'runtime',
                                                         'genre', 'rating', 'playcount', 'dateadded', 'lastplayed'])
    for m in movies.get('movies') or []:
        m['_type'] = 'docu' if 'Documentaires' in m.get('tag', []) else 'movie'
        m['_dbtype'], m['_dbid'] = 'movie', m['movieid']
        lib[m.get('file')] = m
    shows = _rpc('VideoLibrary.GetTVShows', properties=['title', 'art', 'plot', 'year', 'genre', 'rating', 'playcount',
                                                        'dateadded', 'lastplayed', 'watchedepisodes'])
    for t in shows.get('tvshows') or []:
        t['_type'], t['_dbtype'], t['_dbid'] = 'tvshow', 'tvshow', t['tvshowid']
        lib['videodb://tvshows/titles/{}/'.format(t['tvshowid'])] = t
    return lib


def _classify(entry):
    """Type d'un élément enregistré sans type (anciennes entrées, favoris ajoutés hors de Nickel)."""
    from resources.lib.script.nickel_mylist import _nickel_classify
    return _nickel_classify(entry)


def _entries(kind):
    """[(chemin, données)] de la liste demandée, dans l'ordre (plus récent d'abord pour « Plus tard »)."""
    if kind == 'later':
        return [(e.get('path', ''), e) for e in _read(LATER_FILE, [])]
    meta = _read(FAV_META, {})
    out = []
    for fav in _rpc('Favourites.GetFavourites', properties=['path', 'windowparameter', 'thumbnail']).get('favourites') or []:
        path = fav.get('path') or fav.get('windowparameter') or ''
        entry = dict(meta.get(path) or {})
        entry.setdefault('path', path)
        entry.setdefault('label', fav.get('title', ''))
        entry.setdefault('thumb', fav.get('thumbnail', ''))
        entry.setdefault('folder', fav.get('type') == 'window')
        out.append((path, entry))
    return out


def _item(path, entry, lib, stream_state=None):
    """ListItem d'un élément : fiche de la bibliothèque si on la trouve, sinon les données enregistrées."""
    found = lib.get(path)
    if found:
        li = xbmcgui.ListItem(found.get('title') or '', offscreen=True)
        li.setArt({k: v for k, v in (found.get('art') or {}).items() if v})
        tag = li.getVideoInfoTag()
        tag.setTitle(found.get('title') or '')
        tag.setPlot(found.get('plot') or '')
        tag.setYear(int(found.get('year') or 0))
        tag.setGenres(found.get('genre') or [])
        tag.setRating(float(found.get('rating') or 0))
        if found.get('runtime'):
            tag.setDuration(int(found['runtime']))
        tag.setDbId(int(found['_dbid']))
        tag.setMediaType(found['_dbtype'])
        tag.setPlaycount(int(found.get('playcount') or 0))
        folder = found['_dbtype'] == 'tvshow'
        if folder and (found.get('watchedepisodes') or found.get('lastplayed')):
            li.setProperty('nickel_started', '1')
        return found['_type'], li, folder
    if 'type' not in entry or 'source' not in entry:
        entry['source'], entry['type'] = _classify(entry)
    li = xbmcgui.ListItem(entry.get('label') or '', offscreen=True)
    art = {'thumb': entry.get('thumb', ''), 'poster': entry.get('thumb', ''), 'fanart': entry.get('fanart', '')}
    li.setArt({k: v for k, v in art.items() if v})
    tag = li.getVideoInfoTag()
    tag.setTitle(entry.get('label') or '')
    tag.setPlot(entry.get('plot') or '')
    if str(entry.get('year', '')).isdigit():
        tag.setYear(int(entry['year']))
    if str(entry.get('duration', '')).isdigit():
        tag.setDuration(int(entry['duration']))
    if entry.get('genre'):
        tag.setGenres([g.strip() for g in entry['genre'].split('/')])
    tag.setMediaType('tvshow' if entry['type'] == 'tvshow' and entry.get('folder') else 'movie')
    if entry.get('source') == 'streaming':
        from datetime import date
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(entry.get('path') or path).query)
        key = (query.get('key') or query.get('show') or [''])[0]
        li.setProperty('nickel_stream_key', key)
        from resources.lib.plugin.nickel_stream import apply_progress
        number = ''
        if query.get('season_no') and query.get('episode_no'):
            season, episode = query['season_no'][0], query['episode_no'][0]
            if season.isdecimal() and episode.isdecimal():
                number = f'{int(season)}:{int(episode)}'
                tag.setMediaType('episode')
                tag.setSeason(int(season))
                tag.setEpisode(int(episode))
        apply_progress(li, (stream_state or {}).get(key, {}), number)
        li.setProperty('nickel_kind', 'SÉRIE' if entry.get('folder') or number else 'FILM')
        if entry.get('premiered'):
            tag.setPremiered(entry['premiered'])
            if not entry.get('folder') and entry['premiered'] > date.today().isoformat():
                li.setProperty('nickel_badge', 'À VENIR')
        li.setProperty('nickel_stream_date', entry.get('premiered') or '')
        try:
            rating = float(entry.get('rating') or 0)
        except (ValueError, TypeError):
            rating = 0
        if 0 < rating <= 10:
            tag.setRating(rating)
            li.setProperty('nickel_stream_rating', str(rating))
    if entry.get('source') == 'replay':
        li.setProperty('nickel_badge', BADGES[entry['source']])
    folder = bool(entry.get('folder'))
    # les titres de Streaming se lancent par le helper (nickel=stream_play), qui ouvre lui-même le choix de la source :
    # pas lisibles directement, sinon Kodi attendrait une adresse qui ne vient pas (comme dans nickel_stream._listitem)
    if not folder and not (entry.get('path') or path).startswith('plugin://script.nickel.helper/?nickel=stream_play'):
        li.setProperty('IsPlayable', 'true')
    return entry['type'], li, folder


def _matches(item_type, kind_type):
    """Films comprend les documentaires (un genre) ; Tout comprend tout."""
    if kind_type == 'all':
        return True
    if kind_type == 'movie':
        return item_type in ('movie', 'docu')
    return item_type == kind_type


def list_entries(kind, kind_type, sort=None, genre=None):
    """[(chemin, ListItem, dossier)] de « Plus tard » ou « Favoris » pour un type (aussi l'interface des catégories)."""
    entries = _entries(kind)
    if not entries:
        return []
    lib = _library()
    if sort in GENRE_SORTS:
        key, reverse = GENRE_SORTS[sort]

        def sort_key(pair):
            path, entry = pair
            if path in lib:
                return key(lib[path])
            # Les entrées hors bibliothèque conservent le libellé et la durée sous forme de texte.
            def number(field):
                value = str(entry.get(field) or '')
                return int(value) if value.isdecimal() else 0
            return key(dict(entry, title=entry.get('label') or '', year=number('year'), runtime=number('duration')))

        entries.sort(key=sort_key, reverse=reverse)
    items = []
    from resources.lib.plugin.nickel_stream import load_state
    stream_state = load_state()
    for path, entry in entries:
        if not path:
            continue
        item_type, li, folder = _item(path, entry, lib, stream_state)
        if kind_type == 'streaming':                       # Streaming : ce qui vient de TMDb, films et séries
            if entry.get('source') != 'streaming':
                continue
        elif kind_type == 'tv':                            # TV (accueil) : replay et chaînes
            if entry.get('source') != 'replay' and not path.startswith('pvr://'):
                continue
        elif not _matches(item_type, kind_type):
            continue
        if genre == 'Documentaires':
            if item_type != 'docu' and not _is_docu({'genre': li.getVideoInfoTag().getGenres()}):
                continue
        elif genre and genre not in (li.getVideoInfoTag().getGenres() or []):
            continue
        if kind == 'later':
            li.addContextMenuItems([('Retirer de Plus tard',
                                     'RunScript(script.nickel.helper,action=nickel_toggle_later,key={})'.format(
                                         urllib.parse.quote(entry.get('key', ''), safe='')))])
        items.append((path, li, folder))
    return items


def list_items(handle, kind, kind_type, section=None):
    xbmcplugin.setContent(handle, 'tvshows' if kind_type == 'tvshow' else 'movies')
    widget.add_items(handle, list_entries(kind, kind_type), section)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


# tris de l'interface des catégories (mêmes clés que content.BROWSE_SORTS) : (clé, plus grand d'abord)
GENRE_SORTS = {'title': (lambda e: e.get('title', '').lower(), False),
               'dateadded': (lambda e: e.get('dateadded') or '', True),
               'lastplayed': (lambda e: e.get('lastplayed') or '', True),
               'year': (lambda e: e.get('year') or 0, True),
               'rating': (lambda e: e.get('rating') or 0, True),
               'runtime': (lambda e: e.get('runtime') or 0, True)}


def genre_items(handle, kind_type, index, seen='', sort='', section=None, carousel=''):
    """Rangée « genre » de la vue Rangées : les titres du N-ième genre le plus fourni de l'onglet (propriété
    nickel_genre = nom du genre, pour le titre de la rangée). seen (unwatched, watched, later, fav) et sort : le filtre
    et le tri de l'en-tête de l'interface des catégories, appliqués à chaque rangée ; le rang des genres ne dépend pas du
    filtre (une rangée vidée par le filtre est sautée par le skin). carousel (rangée de l'accueil, sans filtre) : fenêtre
    de pages (paging.py), les éléments de Kodi ne sont créés que pour les titres de la fenêtre."""
    lib = _library()
    entries = [e for e in lib.values() if _matches(e['_type'], kind_type)]
    keep = None
    if seen in ('later', 'fav'):
        keep = {path for path, _ in _entries(seen)}
    counts = {}
    for e in entries:
        for g in e.get('genre') or []:
            counts[g] = counts.get(g, 0) + 1
    genres = sorted(counts, key=lambda g: (-counts[g], g))
    items = []
    if 0 <= index < len(genres):
        genre = genres[index]
        if sort in GENRE_SORTS:
            key, rev = GENRE_SORTS[sort]
            ordered = sorted(entries, key=key, reverse=rev)
        elif kind_type in ('movie', 'tvshow'):          # interface des catégories : tri par défaut = titre (« Trier : Titre »)
            ordered = sorted(entries, key=GENRE_SORTS['title'][0])
        else:                                           # autres vues : les mieux notés d'abord
            ordered = sorted(entries, key=lambda e: (-(e.get('rating') or 0), e.get('title', '')))
        selected = []
        for e in ordered:
            if genre not in (e.get('genre') or []):
                continue
            path = e.get('file') if e['_dbtype'] == 'movie' else 'videodb://tvshows/titles/{}/'.format(e['_dbid'])
            if seen == 'unwatched' and e.get('playcount'):
                continue
            if seen == 'watched' and not e.get('playcount'):
                continue
            if keep is not None and path not in keep:
                continue
            selected.append((path, e))
        start, center = 0, 1
        if carousel and not seen:
            from resources.lib.plugin.paging import window
            start, end, center = window(carousel)
            total, selected = len(selected), selected[start:end]
        for path, e in selected:
            _, li, folder = _item(path, {}, {path: e})
            li.setProperty('nickel_genre', genre)
            items.append((path, li, folder))
        if carousel and not seen:
            from resources.lib.plugin.paging import mark
            mark(items, start, center, total)
    xbmcplugin.setContent(handle, 'tvshows' if kind_type == 'tvshow' else 'movies')
    widget.add_items(handle, items, section)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


DOC_GENRES = ('Documentaire', 'Documentary')


def _is_docu(e):
    return 'Documentaires' in (e.get('tag') or []) or any(g.startswith(DOC_GENRES) for g in e.get('genre') or [])


def all_items(handle, params):
    """Films et séries ensemble. seen=progress : en cours ; genre=NOM (ou docu : genre Documentaires) ;
    order=dateadded : ajoutés récemment (40 au plus, pour la rangée)."""
    common = ['title', 'art', 'plot', 'year', 'genre', 'rating', 'playcount', 'dateadded', 'lastplayed', 'tag']
    movies = _rpc('VideoLibrary.GetMovies', properties=common + ['file', 'runtime', 'resume']).get('movies') or []
    shows = _rpc('VideoLibrary.GetTVShows', properties=common + ['episode', 'watchedepisodes']).get('tvshows') or []
    genre = params.get('genre', '')
    entries = []
    for m in movies:
        m['_show'] = False
        m['_progress'] = bool((m.get('resume') or {}).get('position'))
        entries.append(m)
    for t in shows:
        t['_show'] = True
        watched, total = t.get('watchedepisodes') or 0, t.get('episode') or 0
        t['_progress'] = 0 < watched < total
        t['playcount'] = 1 if total and watched >= total else 0
        entries.append(t)
    seen = params.get('seen')
    if seen == 'progress':
        entries = [e for e in entries if e['_progress']]
    elif seen == 'unwatched':
        entries = [e for e in entries if not int(e.get('playcount') or 0)]
    elif seen == 'watched':
        entries = [e for e in entries if int(e.get('playcount') or 0)]
    # nom du genre pour l'en-tête (Container.FolderName reste le nom de l'extension) : propriété lue par le skin
    # quand le chemin a un genre (Nickel_Genre_Label, Nickel_Sep_Genre)
    if genre == 'docu':
        entries = [e for e in entries if _is_docu(e)]
        xbmcgui.Window(10000).setProperty('nickel_all_genre', 'Documentaires')
    elif genre:
        entries = [e for e in entries if genre in (e.get('genre') or [])]
        xbmcgui.Window(10000).setProperty('nickel_all_genre', genre)
    if params.get('order') == 'dateadded':
        entries = sorted(entries, key=lambda e: e.get('dateadded') or '', reverse=True)[:40]
    items = []
    for e in entries:
        li = xbmcgui.ListItem(e.get('title') or '', offscreen=True)
        li.setArt({k: v for k, v in (e.get('art') or {}).items() if v})
        tag = li.getVideoInfoTag()
        tag.setTitle(e.get('title') or '')
        tag.setPlot(e.get('plot') or '')
        tag.setYear(int(e.get('year') or 0))
        tag.setGenres(e.get('genre') or [])
        tag.setRating(float(e.get('rating') or 0))
        tag.setPlaycount(int(e.get('playcount') or 0))
        if e.get('dateadded'):
            tag.setDateAdded(e['dateadded'])
        if e.get('lastplayed'):
            tag.setLastPlayed(e['lastplayed'])
        if e['_show']:
            if e.get('watchedepisodes') or e.get('lastplayed'):
                li.setProperty('nickel_started', '1')
            tag.setDbId(int(e['tvshowid']))
            tag.setMediaType('tvshow')
            items.append((f"videodb://tvshows/titles/{e['tvshowid']}/", li, True))
        else:
            tag.setDbId(int(e['movieid']))
            tag.setMediaType('movie')
            if e.get('runtime'):
                tag.setDuration(int(e['runtime']))
            resume = e.get('resume') or {}
            if resume.get('position'):
                tag.setResumePoint(resume['position'], resume.get('total') or 0)
            li.setProperty('IsPlayable', 'true')
            items.append((e.get('file', ''), li, False))
    xbmcplugin.setContent(handle, 'movies')
    if params.get('order') == 'dateadded':
        xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_NONE)
    else:
        for method in (xbmcplugin.SORT_METHOD_VIDEO_SORT_TITLE, xbmcplugin.SORT_METHOD_DATEADDED,
                       xbmcplugin.SORT_METHOD_LASTPLAYED, xbmcplugin.SORT_METHOD_VIDEO_YEAR,
                       xbmcplugin.SORT_METHOD_VIDEO_RATING):
            xbmcplugin.addSortMethod(handle, method)
    widget.add_items(handle, items, params.get("widget"))
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def route(params):
    handle = int(sys.argv[1])
    if params.get('nickel') == 'list' and params.get('kind') in ('fav', 'later'):
        # accueil (rangées sous le menu) : l'entrée de menu donne le type
        if params.get('section') == 'web':             # Web : favoris = marque-pages de Chromium ; pas de « Plus tard »
            from resources.lib.plugin.nickel_web import bookmarks, items
            widget.add_items(handle, items(bookmarks()) if params['kind'] == 'fav' else [], params.get('widget'))
            xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
            return
        kind_type = (SECTION_TYPES.get(params['section'], 'none') if 'section' in params
                     else params.get('type', 'movie'))
        list_items(handle, params['kind'], kind_type, params.get('widget'))
    elif params.get('nickel') == 'youtube_open' and params.get('url', '').startswith('https://www.youtube.com/tv'):
        from resources.lib.plugin.nickel_youtube import open_url as youtube_open
        youtube_open(params['url'])
    elif params.get('nickel') == 'web_open' and params.get('url', '').startswith(('http://', 'https://')):
        from resources.lib.plugin.nickel_web import open_url
        open_url(params['url'])
    elif params.get('nickel') == 'play_channel' and str(params.get('id', '')).isdigit():
        _rpc('Player.Open', item={'channelid': int(params['id'])})
    elif params.get('nickel') == 'all':
        all_items(handle, params)
    elif params.get('nickel') == 'genre' and str(params.get('index', '')).isdigit():
        kind_type = SECTION_TYPES.get(params.get('type', ''), params.get('type', 'movie'))   # films / series acceptés
        genre_items(handle, kind_type, int(params['index']), params.get('seen', ''),
                    params.get('sort', ''), params.get('widget'),
                    params.get('carousel', '') if params.get('row_paging') == 'window' else '')
    else:
        xbmcplugin.endOfDirectory(handle, succeeded=False)
