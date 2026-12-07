"""Fiche (DialogVideoInfo.xml), épisodes, disponibilité des sources et pages du carrousel Streaming.

Déplacé d'actions.py le 7 décembre 2026 ; actions.py réexporte les actions (RunScript action=…)."""
import xbmcgui
from resources.lib.script.nickel_dropdown import _nickel_dropdown
from resources.lib.script.nickel_mylist import _nickel_current_item, nickel_list_state
from resources.lib.utilities import ADDON, DIALOG, condition, infolabel, json_call, xbmc


def nickel_info_return(row='', **kwargs):
    """Retour depuis une fiche de l'accueil, même si sa liste a été rechargée sous le dialogue."""
    import time
    home = xbmcgui.Window(10000)
    revision = home.getProperty('nickel_info_seen_pending')
    if revision:
        home.clearProperty('nickel_info_seen_pending')
        home.setProperty('nickel_info_seen_revision', revision)
    from resources.lib.nickel_rows import CAROUSEL, GRID, LIBRARY_ROWS, QUICK_ROWS
    if row not in {str(n) for n in (*QUICK_ROWS, *LIBRARY_ROWS, GRID, CAROUSEL)}:
        return
    section = ''
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        xbmc.sleep(100)
        if not condition('Window.IsActive(home)'):
            return
        if condition('Window.IsVisible(movieinformation)'):
            continue
        current = infolabel('Container(3000).ListItem.Property(name)')
        if not current:
            continue
        if section and current != section:
            return
        section = current
        if condition('System.HasActiveModalDialog') or infolabel('System.CurrentControlID') not in ('', '0', '3000', '4010', row):
            return
        if condition(f'Container({row}).IsUpdating'):
            continue
        if int(infolabel(f'Container({row}).NumItems') or 0):
            if not condition(f'Control.HasFocus({row})'):
                xbmc.executebuiltin(f'SetFocus({row})', True)
        elif section in ('films', 'series', 'streaming') and row not in ('4599', '4600', '4601', '4602'):
            xbmc.executebuiltin('SetFocus(4499)', True)
            return


def _nickel_library_seen_changed(win, seen):
    win.setProperty('nickel_seen', str(int(seen)))
    if condition('Window.IsVisible(home) + Window.IsVisible(movieinformation)'):
        # Rafraîchir les fournisseurs de la bibliothèque sans recréer la fenêtre d'accueil.
        import time
        xbmcgui.Window(10000).setProperty('nickel_info_seen_pending', str(time.time_ns()))
    else:
        xbmc.executebuiltin('Container.Refresh')


def nickel_toggle_watched(dbid='', dbtype='', **kwargs):
    """Fiche Nickel : marque un film ou un épisode comme vu (playcount 1, reprise effacée) ou non vu."""
    win = xbmcgui.Window(12003)
    stream_key = infolabel('ListItem.Property(nickel_stream_key)')
    if stream_key:
        from urllib.parse import parse_qs, urlsplit
        from resources.lib.plugin.nickel_stream import toggle_read
        item = _nickel_current_item()
        query = parse_qs(urlsplit(item['path']).query)
        src = (query.get('showsrc') or query.get('src') or query.get('dir') or [''])[0]
        if not src:
            return
        number = infolabel('ListItem.Property(nickel_episode_key)')
        seen = toggle_read(stream_key, dbtype, item, src, number, infolabel('ListItem.TVShowTitle'))
        win.setProperty('nickel_seen', str(int(seen)))
        if not number and condition('Window.IsVisible(home) + Window.IsVisible(movieinformation)'):
            home = xbmcgui.Window(10000)
            home.setProperty('nickel_info_seen_pending', home.getProperty('nickel_watched_revision'))
        elif number and condition('Window.IsVisible(videos) + Window.IsVisible(movieinformation)'):
            xbmcgui.Window(10025).setProperty('nickel_episode_refresh', number)
        elif kwargs.get('refresh') == '1':
            xbmc.executebuiltin('Container.Refresh')
        return
    if dbtype == 'tvshow' and str(dbid).isdigit():
        episodes = json_call('VideoLibrary.GetEpisodes', params={'tvshowid': int(dbid)}, properties=['playcount'],
                             parent='nickel_toggle_watched').get('result', {}).get('episodes', [])
        if not episodes:
            return
        seen = not all(e.get('playcount') for e in episodes)
        for episode in episodes:
            if bool(episode.get('playcount')) == seen:
                continue
            result = json_call('VideoLibrary.SetEpisodeDetails',
                               params={'episodeid': episode['episodeid'], 'playcount': int(seen)},
                               parent='nickel_toggle_watched')
            if 'error' in result:
                DIALOG.notification('Nickel', 'Impossible de modifier tous les épisodes.')
                return
        _nickel_library_seen_changed(win, seen)
        return
    methods = {'movie': ('VideoLibrary.GetMovieDetails', 'VideoLibrary.SetMovieDetails', 'movieid', 'moviedetails'),
               'episode': ('VideoLibrary.GetEpisodeDetails', 'VideoLibrary.SetEpisodeDetails', 'episodeid',
                           'episodedetails')}
    if dbtype not in methods or not str(dbid).isdigit():
        return
    get, set_, key, res = methods[dbtype]
    details = json_call(get, params={key: int(dbid)}, properties=['playcount'],
                        parent='nickel_toggle_watched').get('result', {}).get(res, {})
    seen = int(details.get('playcount') or 0) > 0
    params = {key: int(dbid), 'playcount': 0 if seen else 1}
    if not seen:
        params['resume'] = {'position': 0, 'total': 0}
    if 'error' in json_call(set_, params=params, parent='nickel_toggle_watched'):
        return
    _nickel_library_seen_changed(win, not seen)


def _movie_imdb(path):
    import re
    from urllib.parse import parse_qs, urlsplit
    from resources.lib.plugin.nickel_stream import tmdb_imdb

    imdb = infolabel('ListItem.UniqueID(imdb)')
    if re.fullmatch(r'tt[0-9]+', imdb):
        return imdb
    key = parse_qs(urlsplit(path).query).get('key', [''])[0]
    return tmdb_imdb('movie', key.removeprefix('tmdb:movie:'))


def nickel_info_open(resume='', show='', details='', availability='', **kwargs):
    """Ouverture de la fiche (DialogVideoInfo.xml) : un seul script lance en parallèle les compléments demandés par le
    skin (chaque RunScript crée un interpréteur Python, qui laisse environ 0,5 Mo dans Kodi : cinq par fiche avant)."""
    import threading
    jobs = [nickel_list_state]
    jobs += [job for flag, job in ((resume, nickel_resume_position), (show, nickel_show_resume),
                                   (details, nickel_info_details), (availability, nickel_movie_availability)) if flag]

    def run(job):
        try:
            job()
        except Exception as error:
            xbmc.log(f'[script.nickel.helper] fiche, {job.__name__} : {error!r}', xbmc.LOGWARNING)
    threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


def nickel_info_details(**kwargs):
    """Compléter uniquement la fiche ouverte, sans charger la distribution de tout le carrousel."""
    from urllib.parse import parse_qs, urlsplit
    from resources.lib.plugin.nickel_stream import TMDB, _rpc
    item = _nickel_current_item()
    need_date = item['dbtype'] == 'movie' and not infolabel('ListItem.Premiered')
    if infolabel('ListItem.Cast') and not need_date:
        return
    query = parse_qs(urlsplit(item['path']).query)
    key = (query.get('key') or query.get('show') or [''])[0].split(':')
    if len(key) == 3 and key[0] == 'tmdb' and key[1] in ('movie', 'tv') and key[2].isdecimal():
        result = _rpc('Files.GetDirectory', directory=f'{TMDB}?info=details&tmdb_type={key[1]}&tmdb_id={key[2]}',
                      media='video', properties=['cast', 'uniqueid', 'premiered'], limits={'start': 0, 'end': 1})
        details = next((entry for entry in result.get('files', []) if
                        str((entry.get('uniqueid') or {}).get('tmdb')) == key[2]), {})
    elif item['dbid'] and item['dbtype'] in ('movie', 'tvshow'):
        kind = item['dbtype']
        method = 'GetMovieDetails' if kind == 'movie' else 'GetTVShowDetails'
        details = _rpc('VideoLibrary.' + method, **{kind + 'id': int(item['dbid'])},
                       properties=['cast', 'premiered']).get(kind + 'details', {})
    else:
        return
    if not condition('Window.IsVisible(movieinformation)') or _nickel_current_item()['key'] != item['key']:
        return
    window = xbmcgui.Window(12003)
    window.setProperty('nickel_cast', ' / '.join(actor['name'] for actor in details.get('cast', []) if actor.get('name')))
    if need_date and details.get('premiered'):
        window.setProperty('nickel_premiere', details['premiered'])


def nickel_movie_availability(**kwargs):
    """Une réponse vide confirmée désactive Lire sur la fiche d'un film à venir."""
    from datetime import date
    from resources.lib import sources

    path = infolabel('ListItem.FileNameAndPath')
    premiered = infolabel('ListItem.Property(nickel_stream_date)')
    try:
        if date.fromisoformat(premiered) <= date.today():
            return
    except ValueError:
        return
    imdb = _movie_imdb(path)
    if imdb and sources.availability('movie', imdb, timeout=8) == 'empty':
        if condition('Window.IsVisible(movieinformation)') and infolabel('ListItem.FileNameAndPath') == path:
            xbmcgui.Window(12003).setProperty('nickel_unavailable', path)


def nickel_movie_sources(**kwargs):
    """Ouvre le sélecteur par-dessus la fiche ; seule la source choisie démarre une lecture."""
    from urllib.parse import parse_qsl, urlsplit
    from resources.lib.plugin.nickel_stream import remember_stream, _source_art

    path = infolabel('ListItem.FileNameAndPath')
    params = dict(parse_qsl(urlsplit(path).query))
    if params.get('nickel') != 'stream_play':
        return
    art = {key: infolabel(f'ListItem.Art({key})') for key in ('fanart', 'tvshow.fanart', 'thumb')}
    remember_stream(params, _source_art(art) or params.get('poster', ''))
    from resources.lib import sources
    if not sources.open_streams('movie', _movie_imdb(path)):
        # TMDb Helper complète les identifiants absents et utilise son lecteur configuré.
        src = params.get('src', '')
        if src.startswith('plugin://plugin.video.themoviedb.helper/'):
            xbmc.executebuiltin(f'RunPlugin({src})')


def _resume_time(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes}:{seconds:02d}'


def nickel_resume_position(**kwargs):
    kind, dbid = infolabel('ListItem.DBType'), infolabel('ListItem.DBID')
    if kind not in ('movie', 'episode') or not dbid.isdecimal():
        return
    result = json_call(f'VideoLibrary.Get{kind.title()}Details', params={kind + 'id': int(dbid)},
                       properties=['resume'], parent='nickel_resume_position').get('result', {})
    position = (result.get(kind + 'details', {}).get('resume') or {}).get('position', 0)
    if position > 0 and kind == infolabel('ListItem.DBType') and dbid == infolabel('ListItem.DBID'):
        xbmcgui.Window(12003).setProperty('nickel_resume_time', _resume_time(position))


def _library_episodes(show):
    found = json_call('VideoLibrary.GetEpisodes', params={'tvshowid': int(show)},
                      properties=['season', 'episode', 'lastplayed', 'resume', 'playcount'],
                      parent='nickel_series')
    return found.get('result', {}).get('episodes', [])


def _last_library_episode(episodes):
    played = [e for e in episodes if e.get('lastplayed') or e.get('playcount') or (e.get('resume') or {}).get('position')]
    return max(played, key=lambda e: (e.get('lastplayed', ''), e['season'], e['episode']), default=None)


def nickel_show_resume(**kwargs):
    show = infolabel('ListItem.DBID')
    if show.isdecimal() and int(show) > 0 and _last_library_episode(_library_episodes(show)):
        if condition('Window.IsVisible(movieinformation)') and infolabel('ListItem.DBID') == show:
            xbmcgui.Window(12003).setProperty('nickel_resume_show', show)


def nickel_series_episodes(choose='', browse='', **kwargs):
    """Ouvrir la saison directement et conserver l'identité de l'épisode malgré le dossier parent de Kodi."""
    from urllib.parse import parse_qs, urlsplit
    import time
    from resources.lib.plugin.nickel_stream import TMDB, EP_PROPS, _dir, _dir_url, load_state
    selector = choose == '1'
    prefix = 'Container(523).ListItem' if selector else 'ListItem'
    item = _nickel_current_item('523' if selector else '')
    path = infolabel(prefix + '.Property(nickel_season_url)') or item['path']
    args = parse_qs(urlsplit(path).query)
    src = (args.get('showsrc') or args.get('dir') or [path])[0]
    target_episode = None
    if src.startswith(TMDB):
        key = (args.get('show') or args.get('key') or ['tmdb:tv:' + parse_qs(urlsplit(src).query).get('tmdb_id', [''])[0]])[0]
        title = (args.get('title') or [item['label']])[0]
        poster = (args.get('poster') or [item['thumb']])[0]
        seasons = {e['season']: _dir_url(e['file'], key, title, poster, src)
                   for e in _dir(src, None, EP_PROPS) if e.get('filetype') == 'directory' and e.get('season', -1) >= 0}
        history = load_state().get(key, {})
        number = history.get('last_episode') or next(reversed(history.get('episodes') or {}), '')
        if ':' in number and all(n.isdecimal() for n in number.split(':')) and number.count(':') == 1:
            target_episode = tuple(map(int, number.split(':')))
    else:
        is_episode = item['dbtype'] == 'episode'
        dbid = infolabel(prefix + ('.TvShowDBID' if selector or is_episode else '.DBID'))
        if is_episode and item['dbid'] and not (dbid.isdecimal() and int(dbid) > 0):
            details = json_call('VideoLibrary.GetEpisodeDetails', params={'episodeid': int(item['dbid'])},
                                properties=['tvshowid'], parent='nickel_series').get('result', {})
            dbid = str(details.get('episodedetails', {}).get('tvshowid', ''))
        if not dbid.isdecimal() or int(dbid) < 1:
            return
        key = f'library_{dbid}'
        episodes = _library_episodes(dbid)
        seasons = {e['season']: f"videodb://tvshows/titles/{dbid}/{e['season']}/" for e in episodes if e['season'] >= 0}
        last = _last_library_episode(episodes)
        if last:
            target_episode = (last['season'], last['episode'])
    from_home = not selector and condition('Window.IsVisible(home) + Window.IsVisible(movieinformation)')
    if browse == '1' or selector:
        prop = 'nickel_pick_' + key
        saved = xbmcgui.Window(10000).getProperty(prop) or infolabel(f'Skin.String({prop})')
        numbers = saved.split(':')
        target_episode = tuple(map(int, numbers)) if len(numbers) == 2 and all(n.isdecimal() for n in numbers) else None
    if not seasons:
        DIALOG.notification('Nickel', 'Aucune saison disponible.')
        return
    order = sorted(seasons, key=lambda n: (n == 0, n))
    season = target_episode[0] if target_episode and target_episode[0] in seasons else order[0]
    if selector:
        current = infolabel(prefix + '.Season')
        entries = [(f'Saison {n}' if n else 'Hors-saison', '') for n in order]
        initial = order.index(int(current)) if current.isdecimal() and int(current) in order else 0
        index = _nickel_dropdown(4520, entries, initial, style='section', anchor=(720, 210))
        if index < 0:
            return
        season = order[index]
        xbmc.executebuiltin(f'Container.Update("{seasons[season]}",replace)')
    else:
        if not condition('Window.IsVisible(movieinformation)') or _nickel_current_item()['path'] != item['path']:
            return
        xbmc.executebuiltin('Dialog.Close(movieinformation)')
        xbmc.executebuiltin(f'ActivateWindow(Videos,"{seasons[season]}",return)')
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if condition('Window.IsActive(videos) + Control.IsVisible(523)'):
            count = infolabel('Container(523).NumItems')
            first = None
            for pos in range(int(count or 0) + 1):
                entry = f'Container(523).ListItemAbsolute({pos})'
                if infolabel(entry + '.DBType') != 'episode' or infolabel(entry + '.Season') != str(season):
                    continue
                if first is None:
                    first = pos
                if target_episode and target_episode[0] == season and infolabel(entry + '.Episode') == str(target_episode[1]):
                    first = pos
                    break
            if first is not None:
                if from_home:
                    xbmcgui.Window(10025).setProperty('nickel_episode_from_home', '1')
                xbmc.executebuiltin(f'SetFocus(523,{first},absolute)', True)
                return
        xbmc.sleep(100)


def nickel_episode_availability(**kwargs):
    """Ne tester que l'épisode sélectionné. Une erreur de réseau laisse la disponibilité inconnue."""
    from urllib.parse import parse_qs, urlsplit
    from resources.lib import sources
    from resources.lib.plugin.nickel_stream import episode_imdb
    win = xbmcgui.Window(10025)
    label = 'Container(523).ListItem.FileNameAndPath'
    path = infolabel(label)
    if not path.startswith('plugin://script.nickel.helper/?nickel=stream_play'):
        return
    query = parse_qs(urlsplit(path).query)
    tmdb = query.get('key', [''])[0].removeprefix('tmdb:tv:')
    season = query.get('season_no', [''])[0]
    episode = query.get('episode_no', [''])[0]
    if not all(v.isdecimal() for v in (tmdb, season, episode)):
        return
    imdb = episode_imdb(tmdb)
    state = sources.availability('series', f'{imdb}:{season}:{episode}', timeout=5) if imdb else 'unknown'
    if condition('Window.IsActive(videos)') and path == infolabel(label):
        win.setProperty('nickel_episode_status', state)
        win.setProperty('nickel_episode_checked', path)


def nickel_next_episode(direction='next', **kwargs):
    from resources.lib.service.episodes import launch
    if direction in ('previous', 'next'):
        launch(direction)


class _NickelStreamGenres(xbmcgui.WindowXMLDialog):
    def onInit(self):
        rows = self.getControl(9500)
        rows.reset()
        rows.addItems([xbmcgui.ListItem(name, 'Masqué' if name in self.hidden else 'Affiché', offscreen=True)
                       for name in self.names])
        self.setFocusId(9500)

    def onClick(self, control_id):
        if control_id == 9500:
            item = self.getControl(control_id).getSelectedItem()
            if item:
                name = item.getLabel()
                self.hidden.symmetric_difference_update([name])
                item.setLabel2('Masqué' if name in self.hidden else 'Affiché')

    def onAction(self, action):
        if action.getId() in (9, 10, 92):
            self.close()


def nickel_stream_genres(**kwargs):
    from urllib.parse import quote, unquote
    from resources.lib.plugin.nickel_stream import genre_names
    names = genre_names()
    if not names:
        DIALOG.notification('Nickel', 'Genres indisponibles pour le moment.')
        return
    setting = 'Nickel_Stream_Hidden_Genres'
    original = set(unquote(infolabel(f'Skin.String({setting})')).split('|')) - {''}
    hidden = original.copy()
    dialog = _NickelStreamGenres('Nickel_Stream_Genres.xml', ADDON.getAddonInfo('path'), 'Default', '1080i')
    dialog.names, dialog.hidden = names, hidden
    dialog.doModal()
    del dialog
    if hidden != original:
        from resources.lib.script.nickel_browse import _reset_pages
        _reset_pages()
        value = quote('|'.join(sorted(hidden)), safe='')
        xbmc.executebuiltin(f'Skin.SetString({setting},{value})' if value else f'Skin.Reset({setting})')


def nickel_stream_page(row='', **kwargs):
    """Rangée par fenêtre de pages (Streaming : nickel_stream.carousel_window ; Films, Séries : plugin/paging.py) :
    le focus a atteint une page voisine, la fenêtre se recentre sur elle et le titre courant reste sélectionné.
    Streaming : la page suivante est préchargée hors écran."""
    import time
    from resources.lib.plugin.nickel_stream import prefetch_carousel
    from resources.lib.nickel_rows import STREAM_ROW_NAMES
    if not row.isdecimal() or int(row) not in STREAM_ROW_NAMES:
        return
    container = f'Container({row})'
    item = container + '.ListItem'
    target = infolabel(item + '.Property(nickel_window_target)')
    if not target.isdecimal() or not condition(f'Control.HasFocus({row})'):
        return
    name = STREAM_ROW_NAMES[int(row)]
    section = infolabel('Container(3000).ListItem.Property(name)')
    if section not in ('films', 'series', 'streaming'):
        return

    def key(label):                                        # titre : clé Streaming, sinon chemin (bibliothèque)
        return infolabel(label + '.Property(nickel_stream_key)') or infolabel(label + '.Property(nickel_window_key)')
    home = xbmcgui.Window(10000)
    prop = f'nickel_stream_page_{row}'
    previous = home.getProperty(prop)
    if previous == target:
        return
    if section == 'streaming':
        from urllib.parse import unquote
        prefetch_carousel({'row': name, 'sort': home.getProperty('nickel_b_sort'),
                           'scope': home.getProperty('nickel_b_scope'),
                           'hidden': unquote(infolabel('Skin.String(Nickel_Stream_Hidden_Genres)'))},
                          int(target), int(previous or 1))
    if (not condition(f'Window.IsActive(home) + Control.HasFocus({row})')
            or infolabel(item + '.Property(nickel_window_target)') != target or home.getProperty(prop) != previous):
        return
    selected = key(item)
    if not selected:
        return
    # L'adresse du fournisseur reste fixe. Un changement de limite demande à Kodi
    # de rafraîchir en arrière-plan et de retrouver le titre courant par son chemin.
    if home.getProperty('nickel_paging_row'):
        return
    home.setProperty('nickel_paging_row', row)
    try:
        home.setProperty(prop, target)
        # la limite (256 ou 257, sans effet sur le nombre de titres) change à chaque page voisine : seul moyen de
        # faire recharger la liste par Kodi sans changer son adresse
        home.setProperty(f'nickel_carousel_limit_{row}', str(256 + int(target) % 2))
        # Kodi peut confier le focus au contrôle d'entrée pendant le remplacement des éléments.
        # Suivre la dernière affiche atteinte pendant le chargement, même si Droite reste enfoncé.
        deadline = time.monotonic() + 5
        settled = None
        while time.monotonic() < deadline and condition('Window.IsActive(home)'):
            focus = infolabel('System.CurrentControlID')
            if (focus not in (row, '', '0', '4010', '3000') or home.getProperty('nickel_b_last') != row
                    or infolabel('Container(3000).ListItem.Property(name)') != section
                    or condition('System.HasActiveModalDialog')):
                return
            center = infolabel(item + '.Property(nickel_window_center)')
            current = key(item)
            if focus == row and current and (current == selected or any(
                    key(f'{container}.ListItem({offset})') == selected
                    for offset in (-1, 1))):
                selected = current
                if center == target:
                    if settled is None:
                        settled = time.monotonic()
                    elif time.monotonic() - settled >= .2:
                        return
            elif center == target:
                for index in range(int(infolabel(container + '.NumItems') or '0')):
                    if key(f'{container}.ListItemAbsolute({index})') == selected:
                        xbmc.executebuiltin(f'SetFocus({row},{index},absolute)', True)
                        break
                else:
                    return
                settled = None
            xbmc.sleep(40)                                 # chaque lecture prend le verrou de l'interface
    finally:
        if home.getProperty('nickel_paging_row') == row:
            home.clearProperty('nickel_paging_row')
