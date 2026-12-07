# Nickel : type « Streaming » (maquette v3 20). Même écran que Films, Séries et Tout (fenêtre Vidéos, en-tête, vues,
# menus déroulés) ; les listes viennent de TMDb Helper (catalogue TMDb en français), filtrées ici.
#
#   plugin://script.nickel.helper/?nickel=stream[&genre=NOM][&sort=rating|date][&seen=unwatched|progress|watched]
#       liste principale : films (tendances de la semaine, ou « découvrir » si un genre ou un tri est choisi)
#   ...&row=tv|now|top|tvpop   rangées : séries (tendances / découvrir), au cinéma, les mieux notés, séries populaires
#   plugin://script.nickel.helper/?nickel=stream&dir=URL&show=CLE   saisons / épisodes d'une série (TMDb Helper),
#       repris ici pour que l'épisode lancé soit retenu (la série passe « en cours »)
#   plugin://script.nickel.helper/?nickel=stream_play&src=URL&key=CLE   ouvre un titre (et le retient : vu, en cours)
#   plugin://script.nickel.helper/?nickel=stream_forget&key=CLE   retire un titre du suivi (menu contextuel)
#
# Suivi : addon_data/script.nickel.helper/streaming.json (clé tmdb:movie:ID, tmdb:tv:ID ou titre), mis à jour par le
# service (resources/lib/service/player.py) pendant la lecture : position, durée, vu (90 % lus).

import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from contextlib import contextmanager
from difflib import SequenceMatcher

import xbmc
import xbmcgui
import xbmcplugin
import xbmcvfs

from resources.lib import sources
from resources.lib.plugin import widget

TMDB = 'plugin://plugin.video.themoviedb.helper/'
STATE_FILE = 'special://profile/addon_data/script.nickel.helper/streaming.json'
GENRES_FILE = 'special://profile/addon_data/script.nickel.helper/streaming_genres.json'
SORTS = {'': 'popularity.desc', 'rating': 'vote_average.desc', 'date': 'primary_release_date.desc'}
SORT_LABELS = {'': 'Popularité', 'rating': 'Note', 'date': 'Date de sortie'}
# Identifiants TMDb stables : les genres cinéma Action/Aventure, Fantastique/Science-fiction
# et Guerre ont chacun un équivalent combiné côté séries, quelle que soit la langue du catalogue.
TV_GENRE_IDS = {'28': '10759', '12': '10759', '14': '10765', '878': '10765', '10752': '10768'}
PROPS = ['title', 'originaltitle', 'year', 'rating', 'genre', 'art', 'plot', 'uniqueid', 'runtime', 'showtitle', 'premiered']
EP_PROPS = PROPS + ['season', 'episode']
HOME = xbmcgui.Window(10000)


def _path(p):
    return xbmcvfs.translatePath(p)


def load_state():
    try:
        with open(_path(STATE_FILE), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    from tempfile import NamedTemporaryFile
    path = _path(STATE_FILE)
    tmp = NamedTemporaryFile(mode='w', encoding='utf-8', dir=os.path.dirname(path), delete=False)
    try:
        with tmp:
            json.dump(state, tmp, ensure_ascii=False)
        os.replace(tmp.name, path)
    finally:
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    HOME.setProperty('nickel_watched_revision', str(time.time_ns()))


@contextmanager
def edit_state():
    """Un clic et un événement du lecteur peuvent arriver dans deux instances Python de Kodi."""
    path = _path(STATE_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.lock', 'a+b') as lock:
        if os.name == 'posix':
            from fcntl import flock, LOCK_EX
            flock(lock, LOCK_EX)
        state = load_state()
        yield state
        save_state(state)


def _rpc(method, **params):
    raw = xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}))
    out = json.loads(raw)
    if 'error' in out:
        xbmc.log(f'[script.nickel.helper] streaming : {method} {params.get("directory", "")} -> {raw[:300]}',
                 xbmc.LOGWARNING)
    return out.get('result') or {}


def _dir(path, limit=40, props=None, retry_empty=True):
    """Liste de TMDb Helper ; une seconde tentative si elle revient vide (plusieurs rangées chargées en même temps
    au premier affichage)."""
    if path.startswith(TMDB) and not xbmc.getCondVisibility('System.AddonIsEnabled(plugin.video.themoviedb.helper)'):
        return []
    for attempt in range(2):
        bounds = {'limits': {'start': 0, 'end': limit}} if limit else {}
        files = _rpc('Files.GetDirectory', directory=path, media='video', properties=props or PROPS,
                     **bounds).get('files') or []
        if files or attempt or not retry_empty:
            return files
        xbmc.sleep(700)
    return []


def genres():
    """{'movie': {nom: id}, 'tv': {nom: id}} d'après les listes de genres de TMDb Helper (gardé une semaine)."""
    try:
        with open(_path(GENRES_FILE), encoding='utf-8') as f:
            data = json.load(f)
        if time.time() - data.get('time', 0) < 7 * 86400 and data.get('movie') and data.get('tv'):
            return data
    except (OSError, ValueError):
        pass
    data = {'time': time.time()}
    for kind in ('movie', 'tv'):
        data[kind] = {}
        for item in _dir(f'{TMDB}?info=genres&tmdb_type={kind}', 60):
            query = urllib.parse.parse_qs(item['file'].partition('?')[2])
            if query.get('with_genres'):
                data[kind][item['label']] = query['with_genres'][0]
    try:
        with open(_path(GENRES_FILE), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass
    return data


def _tv_genre_name(name, catalog):
    if name in catalog['tv']:
        return name
    tv_id = TV_GENRE_IDS.get(str(catalog['movie'].get(name, '')))
    return next((label for label, gid in catalog['tv'].items() if str(gid) == tv_id), None)


def genre_names():
    """Genres proposés dans le menu : ceux des films, plus ceux des séries qui n'ont pas d'équivalent."""
    g = genres()
    names = set(g['movie'])
    equivalents = {_tv_genre_name(n, g) for n in names}
    names.update(n for n in g['tv'] if n not in equivalents)
    return sorted(names, key=str.lower)


def _key(kind, item):
    tmdb = (item.get('uniqueid') or {}).get('tmdb')
    return f'tmdb:{kind}:{tmdb}' if tmdb else f"titre:{item.get('showtitle') or item.get('title') or item.get('label')}"


def _source(params, row):
    """Chemin TMDb Helper de la liste demandée (avec genre et tri)."""
    genre, sort = params.get('genre', ''), params.get('sort', '')
    g = genres()
    kind = 'tv' if row in ('tv', 'tvpop') else 'movie'
    gid = g[kind].get(_tv_genre_name(genre, g) if kind == 'tv' else genre)
    if genre and not params.get('scope') and not row and genre not in g['movie'] and genre in g['tv']:
        return _source(params, 'tv')
    if genre and not gid:
        return kind, None                                  # genre absent pour ce type : liste vide
    if row == 'upcoming':
        if genre:
            return kind, None
        from datetime import date, timedelta
        tomorrow = date.today() + timedelta(days=1)
        return kind, (f'{TMDB}?info=discover&tmdb_type=movie&with_id=True&sort_by=popularity.desc'
                      f'&primary_release_date.gte={tomorrow.isoformat()}')
    if row in ('now', 'top', 'tvpop'):
        if genre:
            return kind, None                              # ces rangées ne servent que pour la vue par défaut
        info = {'now': 'now_playing', 'top': 'top_rated', 'tvpop': 'popular'}[row]
        return kind, f'{TMDB}?info={info}&tmdb_type={kind}'
    if not genre:
        return kind, f'{TMDB}?info=trending_week&tmdb_type={kind}'
    path = f'{TMDB}?info=discover&tmdb_type={kind}&with_id=True&sort_by={SORTS.get(sort, SORTS[""])}'
    if sort == 'date' and kind == 'tv':
        path = path.replace('primary_release_date', 'first_air_date')
    return kind, path + (f'&with_genres={gid}' if gid else '')


def _source_art(art):
    """Même ordre que la fiche (Nickel_Info_Fanart), y compris le fond générique d'une extension."""
    fanart = art.get('fanart', '')
    if '/addons/plugin.' in fanart and art.get('thumb'):
        return art['thumb']
    return fanart or art.get('tvshow.fanart') or art.get('thumb') or ''


def apply_progress(li, state, episode_key=''):
    """Expose le même état Kodi dans les catalogues, le carrousel et les listes enregistrées."""
    progress = state
    if episode_key:
        progress = (state.get('episodes') or {}).get(episode_key, {})
        li.setProperty('nickel_episode_key', episode_key)
        watched = progress.get('watched', state.get('episodes_read', state.get('watched')))
    else:
        watched = state.get('watched')
        if state.get('position') or state.get('episodes'):
            li.setProperty('nickel_started', '1')
    tag = li.getVideoInfoTag()
    tag.setPlaycount(int(bool(watched)))
    if progress.get('position') and not watched:
        tag.setResumePoint(float(progress['position']), float(progress.get('total') or 0))


def _listitem(kind, item, state, upcoming_row=False):
    key = _key(kind, item)
    # TMDb Helper met en rouge italique les titres pas encore sortis ([COLOR][I]…) : titre sans mise en forme
    label = re.sub(r'\[/?(?:COLOR[^\]]*|I|B)\]', '', item.get('label') or item.get('title', ''))
    li = xbmcgui.ListItem(label, offscreen=True)
    li.setArt({k: v for k, v in (item.get('art') or {}).items() if v})
    tag = li.getVideoInfoTag()
    tag.setTitle(item.get('title') or item.get('label') or '')
    if item.get('originaltitle'):
        tag.setOriginalTitle(item['originaltitle'])
    tag.setPlot(item.get('plot') or '')
    if item.get('year'):
        tag.setYear(int(item['year']))
    tag.setGenres(item.get('genre') or [])
    tag.setRating(float(item.get('rating') or 0))
    if item.get('runtime'):
        tag.setDuration(int(item['runtime']))
    tag.setUniqueIDs({k: str(v) for k, v in (item.get('uniqueid') or {}).items()}, 'tmdb')
    tag.setMediaType('tvshow' if kind == 'tv' else 'movie')
    st = state.get(key) or {}
    apply_progress(li, st)
    if item.get('premiered'):
        tag.setPremiered(item['premiered'])
    li.setProperty('nickel_stream_date', item.get('premiered') or '')
    li.setProperty('nickel_stream_rating', str(item.get('rating') or 0))
    li.setProperty('nickel_stream_key', key)
    li.setProperty('nickel_source', 'streaming')
    li.setProperty('nickel_kind', 'SÉRIE' if kind == 'tv' else 'FILM')
    if kind == 'movie' and not upcoming_row and (item.get('premiered') or '') > time.strftime('%Y-%m-%d'):
        li.setProperty('nickel_badge', 'À VENIR')
    if kind == 'tv':
        return _dir_url(item['file'], key, tag.getTitle(), (item.get('art') or {}).get('poster', '')), li, True
    query = urllib.parse.urlencode({'nickel': 'stream_play', 'src': item['file'], 'key': key,
                                    'title': tag.getTitle(), 'type': kind,
                                    'poster': (item.get('art') or {}).get('poster', '')})
    return f'plugin://script.nickel.helper/?{query}', li, False


def _dir_url(src, key, title, poster, showsrc=None):
    return 'plugin://script.nickel.helper/?' + urllib.parse.urlencode(
        {'nickel': 'stream', 'dir': src, 'show': key, 'title': title, 'poster': poster, 'showsrc': showsrc or src})


def dir_items(handle, params):
    """Saisons puis épisodes d'une série : les dossiers restent ici, les épisodes passent par stream_play avec la clé
    de la série (le suivi porte sur la série : en cours, dernier épisode lu)."""
    show, title, poster = params.get('show', ''), params.get('title', ''), params.get('poster', '')
    items = []
    history = load_state().get(show, {})
    entries = _dir(params['dir'], 200, EP_PROPS)
    for item in entries:
        li = xbmcgui.ListItem(item.get('label') or '', offscreen=True)
        li.setArt({k: v for k, v in (item.get('art') or {}).items() if v})
        tag = li.getVideoInfoTag()
        tag.setTitle(item.get('title') or item.get('label') or '')
        tag.setPlot(item.get('plot') or '')
        tag.setTvShowTitle(title)
        if item.get('season') is not None and item['season'] >= 0:
            tag.setSeason(int(item['season']))
        if item.get('premiered'):
            tag.setPremiered(item['premiered'])
        if item.get('filetype') == 'directory':
            tag.setMediaType('season')
            li.setProperty('nickel_season', '1')
            li.setArt({'poster': (item.get('art') or {}).get('poster') or poster})
            directory = _dir_url(item['file'], show, title, poster, params.get('showsrc'))
            li.setProperty('nickel_season_url', directory)
            items.append((directory + '&season_info=1', li, False))
        else:
            tag.setMediaType('episode')
            season_no, episode_no = item.get('season'), item.get('episode')
            number = f"{season_no}:{episode_no}" if isinstance(season_no, int) and isinstance(episode_no, int) else ''
            li.setProperty('nickel_stream_key', show)
            apply_progress(li, history, number)
            if item.get('episode') is not None and item['episode'] >= 0:
                tag.setEpisode(int(item['episode']))
            if item.get('runtime'):
                tag.setDuration(int(item['runtime']))
            query = urllib.parse.urlencode({'nickel': 'stream_play', 'src': item['file'], 'key': show,
                                            'title': title, 'type': 'tv', 'poster': poster,
                                            'episode': item.get('label', ''), 'showsrc': params.get('showsrc', ''),
                                            'season_no': item.get('season', ''), 'episode_no': item.get('episode', '')})
            items.append((f'plugin://script.nickel.helper/?{query}', li, False))
    xbmcplugin.setContent(handle, 'seasons' if any(i.get('filetype') == 'directory' for i in entries) else 'episodes')
    xbmcplugin.addDirectoryItems(handle, items)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def _state_items(params, state, limit=None):
    """En cours / déjà vus : titres retenus pendant la lecture (le plus récent d'abord), limit titres au plus (les
    détails manquants sont demandés à TMDb : seulement pour les titres gardés)."""
    seen = params.get('seen')
    genre = params.get('genre', '')
    tv_genre = _tv_genre_name(genre, genres()) if genre else None
    out = []
    for key, st in sorted(state.items(), key=lambda kv: kv[1].get('lastplayed', ''), reverse=True):
        if limit is not None and len(out) >= limit:
            break
        if seen == 'progress' and (st.get('watched') or not st.get('position')):
            continue
        if seen == 'watched' and not st.get('watched'):
            continue
        if genre and genre not in (st.get('genres') or []) and tv_genre not in (st.get('genres') or []):
            continue
        item = {'label': st.get('title', ''), 'title': st.get('title', ''), 'art': st.get('art') or {},
                'plot': st.get('plot', ''), 'year': st.get('year'), 'premiered': st.get('premiered'),
                'rating': st.get('rating'), 'genre': st.get('genres') or [],
                'uniqueid': {'tmdb': st['tmdb']} if st.get('tmdb') else {}, 'file': st.get('src', '')}
        kind = 'tv' if st.get('type') == 'tv' else 'movie'
        tmdb = str(st.get('tmdb') or '')
        if tmdb.isdecimal() and not (item['plot'] and item['art'].get('fanart')):
            cache_key = f'nickel_resume_details_{kind}_{tmdb}'
            cached = HOME.getProperty(cache_key)
            if cached:
                details = json.loads(cached)
            else:
                found = _rpc('Files.GetDirectory', directory=f'{TMDB}?info=details&tmdb_type={kind}&tmdb_id={tmdb}',
                             media='video', properties=PROPS, limits={'start': 0, 'end': 1}).get('files') or []
                details = found[0] if found and str((found[0].get('uniqueid') or {}).get('tmdb')) == tmdb else {}
                # résultat vide aussi retenu : TMDb n'est pas redemandé à chaque affichage de la rangée
                HOME.setProperty(cache_key, json.dumps(details))
            for field in ('plot', 'runtime', 'year', 'genre', 'rating', 'premiered', 'uniqueid'):
                item[field] = details.get(field) or item.get(field)
            item['art'] = {**item['art'], **(details.get('art') or {})}
        if item['file']:
            entry = _listitem(kind, item, state)
            entry[1].addContextMenuItems([('Retirer de En cours' if seen == 'progress' else 'Retirer des titres vus',
                                           'RunPlugin(plugin://script.nickel.helper/?nickel=stream_forget&key='
                                           f'{urllib.parse.quote(key, safe="")})')])
            if st.get('lastplayed'):
                entry[1].getVideoInfoTag().setLastPlayed(st['lastplayed'])
            out.append(entry)
    return out


def stream_items(handle, params):
    if params.get('dir'):
        dir_items(handle, params)
        return
    if params.get('home_seen') == '1' and HOME.getProperty('nickel_b_seen') == 'unwatched':
        params = dict(params, seen='unwatched')
    items = stream_list(params)
    xbmcplugin.setContent(handle, 'movies')
    xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_NONE)
    widget.add_items(handle, items, params.get("widget"), query=params)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def _catalog_page(item):
    path = item.get('file', '')
    if item.get('filetype') != 'directory' or not path.startswith(TMDB) or (item.get('uniqueid') or {}).get('tmdb'):
        return ''
    page = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get('page', [''])[0]
    return page if page.isascii() and page.isdecimal() else ''


def _page_edges(items, current, following):
    if items:
        items[0][1].setProperty('nickel_stream_page', str(current))
    if items and current > 1:
        items[0][1].setProperty('nickel_page_left', str(current - 1))
    if items and following and int(following) > current:
        items[-1][1].setProperty('nickel_page_right', str(following))


def _carousel_page_dir(path, row, kind, page):
    """Trois pages de données brutes par rangée et type. Les ListItem restent propres à chaque requête Kodi."""
    slot = row % 7 if isinstance(row, int) else row
    key = f'nickel_page_data_{slot}_{kind}_{page % 3}'
    cached = json.loads(HOME.getProperty(key) or '{}')
    if cached.get('path') == path and time.time() - cached['time'] < 600:
        return cached['entries']
    entries = _dir(path, limit=None)
    if entries:
        HOME.setProperty(key, json.dumps(dict(path=path, time=time.time(), entries=entries)))
    return entries


def carousel_window(params, center):
    """Garder la sélection dans la zone commune et charger une page de chaque côté."""
    items = []
    first = max(1, center - 1)
    # TMDb peut renvoyer le même titre sur plusieurs pages. Conserver la page
    # déjà affichée, même quand une page antérieure vient se placer devant elle.
    slot = 'nickel_carousel_owners_' + params.get('row', '') + '_' + params.get('scope', '')
    cache = json.loads(HOME.getProperty(slot) or '{}')
    filters = [params.get(field, '') for field in ('scope', 'genre', 'sort', 'hidden')]
    previous = cache.get('owners', {}) if (cache.get('filters') == filters
            and abs(center - cache.get('center', 0)) <= 1) else {}
    owners = {}
    batches = []
    for page in range(first, center + 2):
        batch = stream_list(dict(params, row_paging='batch', page=str(page)))
        if not batch:
            break
        following = batch[-1][1].getProperty('nickel_page_right')
        batches.append((page, batch, following))
        for _, li, _ in batch:
            key = li.getProperty('nickel_stream_key')
            # Un doublon dont la première occurrence sort de la fenêtre
            # ne doit pas se réinsérer entre deux affiches encore à l'écran.
            owners.setdefault(key, previous.get(key, page))
        if not following:
            break
    HOME.setProperty(slot, json.dumps(dict(center=center, filters=filters, owners=owners)))
    for page, batch, following in batches:
        for entry in batch:
            li = entry[1]
            key = li.getProperty('nickel_stream_key')
            if owners.get(key) != page:
                continue
            del owners[key]
            items.append(entry)
            li.setProperty('nickel_window_center', str(center))
            if page < center and page > 1 or page > center and following:
                li.setProperty('nickel_window_target', str(page))
    return items


def _sort_catalog_items(items, sort):
    if sort == 'rating':
        items.sort(key=lambda e: e[1].getVideoInfoTag().getRating(), reverse=True)
    elif sort == 'date':
        items.sort(key=lambda e: e[1].getProperty('nickel_stream_date') or str(e[1].getVideoInfoTag().getYear() or ''), reverse=True)


def _genre_sources(index, page, scope, hidden, sort):
    catalog = genres()
    excluded = set(hidden.split('|'))
    names = [name for name in genre_names() if name not in excluded
             and (not scope or (name if scope == 'movie' else _tv_genre_name(name, catalog)) in catalog[scope])]
    if index >= len(names):
        return
    name = names[index]
    for kind, label in [('movie', name), ('tv', _tv_genre_name(name, catalog))]:
        gid = catalog[kind].get(label)
        if not gid or (scope and scope != kind):
            continue
        order = SORTS.get(sort, SORTS[''])
        if kind == 'tv':
            order = order.replace('primary_release_date', 'first_air_date')
        url = (f'{TMDB}?info=discover&tmdb_type={kind}&with_id=True&with_genres={gid}'
               f'&sort_by={order}&page={page}')
        yield name, kind, url


def prefetch_carousel(params, target, previous):
    """Charger uniquement les données de la page entrante, sans construire de ListItem hors écran."""
    page = target + 1 if target > previous else max(1, target - 1)
    row = params['row']
    if row.startswith('genre'):
        index = int(row[5:])
        for _, kind, url in _genre_sources(index, page, params['scope'], params['hidden'], params['sort']):
            _carousel_page_dir(url, index, kind, page)
    else:
        source_row = 'tv' if not row and params['scope'] == 'tv' else row
        kind, url = _source(params, source_row)
        if url:
            _carousel_page_dir(url + (f'&page={page}' if page > 1 else ''), row, kind, page)


def _genre_carousel(index, state, page, buffered=False, scope='', hidden='', sort=''):
    from itertools import zip_longest

    groups = []
    following = None
    for name, kind, url in _genre_sources(index, page, scope, hidden, sort):
        batch = _carousel_page_dir(url, index, kind, page) if buffered else _dir(url, limit=None)
        following = next((_catalog_page(i) for i in batch if _catalog_page(i)), following)
        groups.append((kind, [item for item in batch if not _catalog_page(item)]))
    rows = [[_listitem(kind, item, state) for item in entries] for kind, entries in groups]
    items = [entry for group in zip_longest(*rows) for entry in group if entry is not None]
    _sort_catalog_items(items, sort)
    for _, li, _ in items:
        li.setProperty('nickel_genre', name)
    _page_edges(items, page, following)
    return items


def _title_words(title):
    folded = unicodedata.normalize('NFKD', title.casefold())
    return ' '.join(re.findall(r'[^\W_]+', ''.join(c for c in folded if not unicodedata.combining(c))))


def _search_order(query, found):
    """Priorité au titre exact (traduit ou original), puis au rang fourni pour chaque type."""
    needle = _title_words(query)
    ranks = {}
    ranked = []
    for kind, item in found:
        rank = ranks.get(kind, 0)
        ranks[kind] = rank + 1
        exact = any(_title_words(item.get(key) or '') == needle for key in ('title', 'originaltitle', 'label'))
        ranked.append(((not exact, rank), (kind, item)))
    return [entry for _, entry in sorted(ranked, key=lambda pair: pair[0])]


def _title_similarity(words, item):
    """Comparer aussi un mot isolé dans un titre long et sa version originale."""
    best = 0.0
    for field in ('title', 'originaltitle'):
        title = _title_words(item.get(field) or '').split()
        for start in range(len(title) - len(words) + 1):
            segment = title[start:start + len(words)]
            ratios = [SequenceMatcher(None, a, b, autojunk=False).ratio() for a, b in zip(words, segment)]
            if min(ratios) >= 0.66:
                best = max(best, sum(ratios) / len(ratios))
    return best


def _fuzzy_results(query, kinds):
    words = _title_words(query).split()
    if not words or len(words) > 10 or len(query) > 160:
        return []
    tokens = sorted(dict.fromkeys(w for w in words if len(w) >= 4), key=len, reverse=True)
    if not tokens:
        return []
    # Un autre mot intact, un préfixe, puis les suppressions d'une lettre du préfixe
    # permettent de retrouver des candidats même après une inversion en début de mot.
    longest = tokens[0]
    prefix = longest[:5]
    probes = (tokens[:2] if len(words) > 1 else []) + [
        longest[:max(3, min(6, len(longest) - 2))], longest[-4:],
        *(prefix[:n] + prefix[n + 1:] for n in reversed(range(len(prefix))))
    ]
    for probe in list(dict.fromkeys(probes))[:5]:            # 5 sondes au plus (2 requêtes TMDb chacune)
        if probe == _title_words(query) or len(probe) < 3:
            continue
        matches = []
        for kind in kinds:
            url = f'{TMDB}?info=search&tmdb_type={kind}&query={urllib.parse.quote(probe)}'
            for item in _dir(url, limit=None, retry_empty=False):
                if _catalog_page(item):
                    continue
                score = _title_similarity(words, item)
                if score >= 0.78:
                    matches.append((score, (kind, item)))
        if matches:
            return [entry for _, entry in sorted(matches, key=lambda match: match[0], reverse=True)]
    return []


def stream_list(params):
    """Éléments d'une liste de Streaming (liste principale, ou rangée row=tv|now|top|tvpop|state), filtrés par genre,
    tri et vus ; q : recherche TMDb (films pour la liste principale, séries pour la rangée tv). Aussi utilisé par
    l'interface des catégories de l'accueil (content.nickel_browse)."""
    row = params.get('row', '')
    scope = params.get('scope', '')
    if scope == 'movie' and row in ('tv', 'tvpop') or scope == 'tv' and row in ('now', 'top', 'upcoming', 'tv'):
        return []
    state = load_state()
    raw_page = str(params.get('page') or '1')
    current = int(raw_page) if re.fullmatch(r'[1-9][0-9]{0,8}', raw_page) else 1
    seen = params.get('seen', '')
    query = params.get('q', '').strip()
    # un filtre (recherche, vus, genre, y compris « vus » appliqué par le skin : display_seen) montre une seule page
    # filtrée, comme la source de référence ; la fenêtre de pages ne sert qu'au catalogue sans filtre
    filtered = any((query, seen, params.get('genre'), params.get('display_seen')))
    if params.get('row_paging') == 'window' and not filtered:
        anchor = HOME.getProperty('nickel_stream_page_' + params.get('carousel', ''))
        return carousel_window(params, int(anchor) if anchor.isdecimal() else current)
    if params.get('row_paging') and filtered:
        params = dict(params, page='1')
        current = 1
    if re.fullmatch(r'genre[0-9]{1,2}', row):
        if query or seen or params.get('genre'):
            return []
        return _genre_carousel(int(row[5:]), state, current, params.get('row_paging') == 'batch', scope,
                              params.get('hidden', ''), params.get('sort', ''))
    items = []
    next_page = None
    if seen in ('later', 'fav'):
        # liste principale « À voir » / « Favoris » : listes du helper (titres de Streaming)
        if not row:
            from resources.lib.plugin.nickel_lists import list_entries
            items = list_entries(seen, 'streaming')
    elif seen in ('progress', 'watched'):
        # liste principale « en cours » / « déjà vus », ou rangée « En cours » (row=state) ; les autres rangées
        # restent vides (sinon elles répéteraient la liste)
        items = _state_items(params, state) if row in ('', 'state') else []
    elif row == 'state':
        items = []
    else:
        if query:
            kind = scope or ('tv' if row == 'tv' else 'movie')
            path = (f'{TMDB}?info=search&tmdb_type={kind}&query={urllib.parse.quote(query)}'
                    if row in ('', 'tv') else None)
        else:
            kind, path = _source(params, 'tv' if not row and scope == 'tv' else row)
        page = str(current) if not query and not seen and not params.get('sort') and not params.get('genre') else str(params.get('page') or '')
        if path and page not in ('0', '1') and page.isascii() and page.isdecimal():
            path += '&page=' + page
        sources = [(kind, path)] if path else []
        # grille de recherche de l'accueil : films puis séries dans UNE liste (une seule source <content> par liste
        # côté skin : plusieurs sources font planter Kodi 22, voir tools/gen_browse.py)
        if query and not row and not scope and params.get('with_tv') == '1':
            sources.append(('tv', f'{TMDB}?info=search&tmdb_type=tv&query={urllib.parse.quote(query)}'))
        now = time.time()
        found = []
        for k, src in sources:
            # une recherche vide est une réponse : pas de seconde tentative (0,7 s de plus par source)
            batch = (_carousel_page_dir(src, row, k, current) if params.get('row_paging') == 'batch'
                     else _dir(src, limit=None, retry_empty=not query))
            found.extend((k, item) for item in batch)
        if (query and not any(not _catalog_page(item) for _, item in found)
                and current == 1 and not row and not params.get('sort')
                and (params.get('with_tv') == '1' or not params.get('row_paging'))):
            found = _fuzzy_results(query, [kind for kind, _ in sources])
        elif query:
            found = _search_order(query, found)
        for n, (kind, item) in enumerate(found):
            # TMDb ajoute un dossier de navigation aux résultats, y compris dans les listes de films.
            page = _catalog_page(item)
            if page:
                args = {k: params[k] for k in ('row', 'genre', 'sort', 'q', 'seen', 'scope') if params.get(k)}
                args.update(nickel='stream', page=page)
                if params.get('live_seen') == '1' and not seen:
                    args['home_seen'] = '1'
                if params.get('row_paging') in ('1', 'batch') and not any((query, seen, params.get('genre'))):
                    next_page = page
                else:
                    link = xbmcgui.ListItem(item.get('label') or 'Page suivante', offscreen=True)
                    link.setArt(item.get('art') or {})
                    next_page = ('plugin://script.nickel.helper/?' + urllib.parse.urlencode(args), link, True)
                continue
            if seen == 'unwatched' and (state.get(_key(kind, item)) or {}).get('watched'):
                continue
            entry = _listitem(kind, item, state, upcoming_row=row == 'upcoming')
            # ordre de TMDb gardé même si la rangée trie par date d'ajout (contenu des rangées de la vue Rangées)
            entry[1].getVideoInfoTag().setDateAdded(time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now - n * 60)))
            items.append(entry)
    if scope and seen in ('later', 'fav', 'progress', 'watched'):
        media = 'tvshow' if scope == 'tv' else 'movie'
        items = [entry for entry in items if entry[1].getVideoInfoTag().getMediaType() == media]
    # Les listes enregistrées sont locales : la recherche TMDb ne les filtre pas.
    if query and seen in ('later', 'fav', 'progress', 'watched'):
        items = [entry for entry in items if query.casefold() in entry[1].getLabel().casefold()]
    if params.get('genre') and (seen in ('later', 'fav') or (query and seen not in ('progress', 'watched'))):
        genre = params['genre']
        accepted = {genre, _tv_genre_name(genre, genres())} - {None}
        items = [entry for entry in items if accepted.intersection(entry[1].getVideoInfoTag().getGenres() or [])]
    if not query or seen in ('later', 'fav', 'progress', 'watched'):
        _sort_catalog_items(items, params.get('sort'))
    if not row and not (params.get("live_seen") == "1" and seen in ("watched", "later", "fav")):
        # en-tête et rangées : titre de la liste principale, genre, tri ; filtres repris par les rangées
        genre = params.get('genre', '')
        sort = params.get('sort', '')
        HOME.setProperty('nickel_all_genre', 'Documentaires' if genre == 'Documentaire' else genre)
        HOME.setProperty('nickel_stream_sort', SORT_LABELS.get(sort, SORT_LABELS['']))
        title = ('En cours' if seen == 'progress' else 'Déjà vus' if seen == 'watched' else
                 'Tendances de la semaine' if not genre else ('Séries' if scope == 'tv' else 'Films'))
        HOME.setProperty('nickel_stream_title', title)
        HOME.setProperty('nickel_stream_tv_title', 'Séries tendance' if not genre else 'Séries')
        query_s = ''.join(f'&{k}={urllib.parse.quote(params[k], safe="")}' for k in ('genre', 'sort', 'seen')
                          if params.get(k))
        HOME.setProperty('nickel_stream_query', query_s)
    if isinstance(next_page, tuple):
        items.append(next_page)
    else:
        _page_edges(items, current, next_page)
    return items


def tmdb_imdb(kind, tmdb):
    """Identifiant IMDb (ttNNN) d'un film (kind movie) ou d'une série (tv) TMDb, ou ''."""
    tmdb = str(tmdb or '')
    if not tmdb.isascii() or not tmdb.isdecimal():
        return ''
    details = _rpc('Files.GetDirectory', directory=f'{TMDB}?info=details&tmdb_type={kind}&tmdb_id={tmdb}',
                   media='video', properties=['uniqueid'], limits={'start': 0, 'end': 1})
    for item in details.get('files', []):
        ids = item.get('uniqueid') or {}
        if str(ids.get('tmdb')) == tmdb and re.fullmatch(r'tt[0-9]+', ids.get('imdb') or ''):
            return ids['imdb']
    return ''


def episode_imdb(tmdb):
    return tmdb_imdb('tv', tmdb)


def stream_play(params):
    """Retient le titre lancé (le service suit ensuite la lecture), puis le lance avec TMDb Helper."""
    # Lire l'illustration avant que le lecteur ne prenne le focus ; les URL des favoris restent stables.
    source = _source_art({
        k: xbmc.getInfoLabel(f'ListItem.Art({k})') for k in ('fanart', 'tvshow.fanart', 'thumb')
    }) or params.get('poster', '')
    remember_stream(params, source)
    season, episode = params.get('season_no', ''), params.get('episode_no', '')
    if season.isdecimal() and episode.isdecimal() and sources.enabled():
        imdb = episode_imdb(params.get('key', '').removeprefix('tmdb:tv:'))
        if imdb and sources.open_streams('series', f'{imdb}:{season}:{episode}'):
            return
    if int(sys.argv[1]) < 0:
        if params['src'].startswith(TMDB):
            xbmc.executebuiltin("RunPlugin(" + params['src'] + ")")
        return
    target = xbmcgui.ListItem(path=params['src'], offscreen=True)
    xbmcplugin.setResolvedUrl(int(sys.argv[1]), True, target)


def remember_stream(params, source):
    HOME.clearProperty('nickel_source_blur')
    HOME.setProperty('nickel_source_art', source)
    HOME.setProperty('nickel_stream_current', json.dumps({
        'key': params.get('key', ''), 'title': params.get('title', ''), 'type': params.get('type', 'movie'),
        'src': params.get('src', ''), 'poster': params.get('poster', ''), 'episode': params.get('episode', ''),
        'show_src': params.get('showsrc', ''), 'time': time.time(),
        'premiered': xbmc.getInfoLabel('ListItem.Property(nickel_stream_date)'),
        'rating': xbmc.getInfoLabel('ListItem.Property(nickel_stream_rating)')}))


def record(current, position, total, details=None):
    """Appelé par le service : position (s) et durée du titre suivi ; vu au-delà de 90 %."""
    if not current.get('key') or not total:
        return
    with edit_state() as state:
        st = state.setdefault(current['key'], {})
        credits = current.get('credits_at')
        completed = current.get('credits_reached') or position >= (credits if credits else total * .9)
        st.update({'title': current.get('title') or st.get('title', ''), 'type': current.get('type', 'movie'),
                   'position': position, 'total': total, 'lastplayed': time.strftime('%Y-%m-%d %H:%M:%S')})
        if current.get('type') == 'tv':
            st['episode'] = current.get('episode', '')
            number = current.get('episode_key')
            if number and position > 0:
                st['last_episode'] = number
                progress = st.setdefault('episodes', {}).setdefault(number, {})
                watched = progress.get('watched', st.get('episodes_read', st.get('watched'))) or completed
                progress.update(watched=bool(watched), position=0 if watched else position, total=total)
            if current.get('show_src'):
                st['src'] = current['show_src']
        else:
            st['src'] = current.get('src') or st.get('src', '')
        if current['key'].startswith('tmdb:'):
            st['tmdb'] = current['key'].split(':')[-1]
        for field in ('premiered', 'rating'):
            if current.get(field):
                st[field] = current[field]
        if current.get('poster'):
            st.setdefault('art', {})['poster'] = current['poster']
        if details:
            for k in ('plot', 'year', 'genres', 'art'):
                if details.get(k):
                    st[k] = details[k]
        if (completed or st.get('watched')) and current.get('type') != 'tv':
            st['watched'], st['position'] = True, 0            # une série reste « en cours » (épisode suivant)



def toggle_read(stream_key, dbtype, item, src, number='', show_title=''):
    with edit_state() as state:
        entry = state.setdefault(stream_key, {})
        if dbtype == 'episode' and number:
            progress = entry.setdefault('episodes', {}).setdefault(number, {})
            seen = not progress.get('watched', entry.get('episodes_read', entry.get('watched')))
            progress.update(watched=seen, position=0)
            if not seen:
                entry['watched'] = False
                if not entry.get('episodes_read'):
                    entry['episodes'].pop(number)
            entry.update(type='tv', title=show_title or entry.get('title', ''), src=src)
            return seen
        seen = not entry.get('watched')
        entry.update(watched=seen, type='tv' if dbtype == 'tvshow' else 'movie', title=item.get('label', ''),
                     src=src, plot=item.get('plot', ''), year=item.get('year', ''),
                     genres=[g for g in (item.get('genre') or '').split(' / ') if g],
                     art={'poster': item.get('thumb', ''), 'fanart': item.get('fanart', '')},
                     premiered=item.get('premiered', ''), rating=item.get('rating', 0))
        if dbtype == 'tvshow':
            entry['episodes_read'] = seen
            for progress in entry.get('episodes', {}).values():
                progress.update(watched=seen, position=0)
        if stream_key.startswith('tmdb:'):
            entry['tmdb'] = stream_key.split(':')[-1]
        if seen:
            entry['position'] = 0
        return seen


def forget(key):
    with edit_state() as state:
        removed = state.pop(key, None)
    if removed is not None:
        xbmc.executebuiltin('Container.Refresh')


def route(params):
    if params.get('season_info') == '1':
        xbmc.executebuiltin('Action(Info)')
        return
    if params.get('nickel') == 'stream_play':
        stream_play(params)
        return
    if params.get('nickel') == 'stream_forget':
        forget(params.get('key', ''))
        return
    stream_items(int(sys.argv[1]), params)
