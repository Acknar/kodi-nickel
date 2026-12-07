# author: realcopacetic, sualfred

from resources.lib.plugin.json_map import JSON_MAP
from resources.lib.plugin.library import *
from resources.lib.utilities import ADDON, json_call, log, set_plugincontent


class PluginContent(object):
    def __init__(self, params, li):
        self.dbtitle = params.get('title')
        self.dbtype = params.get('type')
        self.section = params.get('section', '')  # Nickel : entrée du menu d'accueil
        self.params = params
        self.limit = params.get('limit')
        self.label = params.get('label')
        self.exclude_key = params.get('exclude_key')
        self.exclude_value = params.get('exclude_value')
        self.li = li

        if not self.exclude_key:
            self.exclude_key = 'title'

        if self.limit:
            self.limit = int(self.limit)

        if self.dbtype:
            if self.dbtype in ['movie', 'tvshow', 'season', 'episode', 'musicvideo']:
                library = 'Video'
            else:
                library = 'Audio'

            self.method_details = f'{library}Library.Get{self.dbtype}Details'
            self.method_item = f'{library}Library.Get{self.dbtype}s'
            self.param = f'{self.dbtype}id'
            self.key_details = f'{self.dbtype}details'
            self.key_items = f'{self.dbtype}s'
            self.properties = JSON_MAP.get(f'{self.dbtype}_properties')

        self.sort_lastplayed = {'order': 'descending', 'method': 'lastplayed'}
        self.sort_recent = {'order': 'descending', 'method': 'dateadded'}
        self.sort_year = {'order': 'descending', 'method': 'year'}
        self.sort_random = {'method': 'random'}

        self.filter_unwatched = {'field': 'playcount',
                                 'operator': 'lessthan', 'value': '1'}
        self.filter_watched = {'field': 'playcount',
                               'operator': 'greaterthan', 'value': '0'}
        self.filter_unwatched_episodes = {
            'field': 'numwatched', 'operator': 'lessthan', 'value': ['1']}
        self.filter_watched_episodes = {
            'field': 'numwatched', 'operator': 'greaterthan', 'value': ['0']}
        self.filter_no_specials = {'field': 'season',
                                   'operator': 'greaterthan', 'value': '0'}
        self.filter_inprogress = {
            'field': 'inprogress', 'operator': 'true', 'value': ''}
        self.filter_not_inprogress = {
            'field': 'inprogress', 'operator': 'false', 'value': ''}
        self.filter_title = {'field': 'title',
                             'operator': 'is', 'value': self.dbtitle}
        if self.exclude_value:
            self.filter_exclude = {'field': self.exclude_key,
                                   'operator': 'isnot', 'value': self.exclude_value}

    def in_progress(self):
        filters = [self.filter_inprogress]

        if self.dbtype != 'tvshow':
            json_query = json_call('VideoLibrary.GetMovies',
                                   properties=JSON_MAP['movie_properties'],
                                   sort=self.sort_lastplayed,
                                   query_filter={'and': filters},
                                   parent='in_progress'
                                   )
            try:
                json_query = json_query['result']['movies']
            except Exception:
                log('Widget in_progress: No movies found.')
            else:
                add_items(self.li, json_query, type='movie')

        if self.dbtype != 'movie':
            json_query = json_call('VideoLibrary.GetEpisodes',
                                   properties=JSON_MAP['episode_properties'],
                                   sort=self.sort_lastplayed,
                                   query_filter={'and': filters},
                                   parent='in_progress'
                                   )
            try:
                json_query = json_query['result']['episodes']
            except Exception:
                log('Widget in_progress: No episodes found.')
            else:
                for episode in json_query:
                    tvshowid = episode.get('tvshowid')
                    tvshow_json_query = json_call(
                        'VideoLibrary.GetTVShowDetails',
                        params={'tvshowid': tvshowid},
                        properties=['studio', 'mpaa'],
                        parent='in_progress'
                    )
                    try:
                        tvshow_json_query = tvshow_json_query['result']['tvshowdetails']
                    except Exception:
                        log(f'Widget in_progress: Parent tv show not found --> {tvshowid}')
                    else:
                        episode['studio'] = tvshow_json_query.get('studio')
                        episode['mpaa'] = tvshow_json_query.get('mpaa')
                add_items(self.li, json_query, type='episode')
        set_plugincontent(content='movies',
                          category=ADDON.getLocalizedString(32601))

    # Nickel : entrée du menu d'accueil (propriété « name » de Skin Shortcuts) -> contenu de « Reprendre ».
    # Films comprend les documentaires (« Documentaires » est un genre depuis la maquette v3 20).
    NICKEL_SECTIONS = {'films': ('movie',), 'series': ('episode',)}

    # --- Nickel : interface des catégories (docs/plan-interface-unique.md) -----------------------------------------
    # plugin://script.nickel.helper/?info=nickel_browse&section=films&seen=&genre=&sort=
    #   seen : '' (tous), unwatched, progress, watched, later (À voir), fav (Favoris) ; genre : nom, ou Documentaires ;
    #   sort : title (défaut), dateadded, lastplayed, year, rating, runtime (chacun dans son sens naturel)
    BROWSE_SORTS = {'title': ('title', 'ascending'), 'dateadded': ('dateadded', 'descending'),
                    'lastplayed': ('lastplayed', 'descending'), 'year': ('year', 'descending'),
                    'rating': ('rating', 'descending'), 'runtime': ('time', 'descending')}

    # catégories servies par l'interface des catégories : (type de la bibliothèque, méthode JSON-RPC, clé du résultat,
    # contenu Kodi, nom)
    BROWSE_SECTIONS = {'films': ('movie', 'VideoLibrary.GetMovies', 'movies', 'movies', 'Films'),
                       'series': ('tvshow', 'VideoLibrary.GetTVShows', 'tvshows', 'tvshows', 'Séries')}
    SHOW_PROPERTIES = ['title', 'plot', 'year', 'genre', 'rating', 'art', 'studio', 'mpaa', 'season', 'episode',
                       'watchedepisodes', 'playcount', 'lastplayed', 'dateadded']

    def nickel_browse(self):
        p = self.params
        if self.section == 'streaming':                 # catalogue TMDb (nickel_stream), mêmes filtres
            from resources.lib.plugin.nickel_stream import stream_list
            self.li.extend(stream_list({k: v for k, v in p.items() if k in ('genre', 'sort', 'seen', 'q', 'row', 'live_seen', 'page', 'row_paging', 'carousel', 'with_tv', 'scope', 'display_seen')}))
            set_plugincontent(content='movies', category='Streaming')
            return
        if self.section not in self.BROWSE_SECTIONS:
            return
        dbtype, method_name, key, content, category = self.BROWSE_SECTIONS[self.section]
        seen, sort = p.get('seen', ''), p.get('sort', '') or 'title'
        genre = p.get('genre', '')
        query = p.get('q', '').strip()                  # recherche (loupe de l'en-tête) : titre contenant le texte
        if seen in ('later', 'fav'):
            from resources.lib.plugin.nickel_lists import list_entries
            items = list_entries(seen, dbtype, sort='title' if dbtype == 'tvshow' and sort == 'runtime' else sort,
                                 genre=genre)
            if query:
                items = [i for i in items if query.lower() in i[1].getLabel().lower()]
            self.li.extend(items)
            set_plugincontent(content=content, category=category)
            return
        rules = []
        if seen == 'unwatched':
            rules.append({'field': 'playcount', 'operator': 'is', 'value': '0'})
        elif seen == 'watched':
            rules.append({'field': 'playcount', 'operator': 'greaterthan', 'value': '0'})
        elif seen == 'progress':
            rules.append(self.filter_inprogress)
        if genre == 'Documentaires':
            rules.append({'or': [{'field': 'tag', 'operator': 'is', 'value': 'Documentaires'},
                                 {'field': 'genre', 'operator': 'contains', 'value': ['Documentaire', 'Documentary']}]})
        elif genre:
            rules.append({'field': 'genre', 'operator': 'is', 'value': genre})
        if query:
            rules.append({'or': [{'field': 'title', 'operator': 'contains', 'value': query},
                                 {'field': 'originaltitle', 'operator': 'contains', 'value': query}]})
        method, order = self.BROWSE_SORTS.get(sort, self.BROWSE_SORTS['title'])
        if dbtype == 'tvshow' and sort == 'runtime':
            method, order = self.BROWSE_SORTS['title']
        props = JSON_MAP['movie_properties'] if dbtype == 'movie' else self.SHOW_PROPERTIES
        # rangée sans filtre : fenêtre de pages (paging.py), seule la tranche affichée est lue dans la base ; avec un
        # filtre (vus, genre, recherche, choisis dans l'en-tête), toute la liste filtrée
        paged = p.get('row_paging') == 'window' and not (seen or genre or query or p.get('display_seen'))
        limits = None
        if paged:
            from resources.lib.plugin.paging import window
            start, end, center = window(p.get('carousel', ''))
            limits = {'start': start, 'end': end}
        result = json_call(method_name, properties=props, sort={'method': method, 'order': order, 'ignorearticle': True},
                           query_filter={'and': rules} if rules else None, limits=limits, parent='nickel_browse')
        found = result.get('result', {}).get(key, [])
        first = len(self.li)
        if dbtype == 'movie':
            add_items(self.li, found, type='movie')
        else:
            self.li.extend(self._browse_show(show) for show in found)
        if paged:
            from resources.lib.plugin.paging import mark
            mark(self.li[first:], start, center, result.get('result', {}).get('limits', {}).get('total', 0))
        set_plugincontent(content=content, category=category)

    @staticmethod
    def _browse_show(show):
        """Série de l'interface des catégories : ouverte dans la bibliothèque (saisons), avec résumé, genres et note."""
        li = ListItem(show['title'], offscreen=True)
        tag = li.getVideoInfoTag()
        tag.setMediaType('tvshow')
        tag.setDbId(show['tvshowid'])
        tag.setTitle(show['title'])
        tag.setPlot(show.get('plot') or '')
        tag.setYear(show.get('year') or 0)
        tag.setGenres(show.get('genre') or [])
        tag.setStudios(show.get('studio') or [])
        tag.setMpaa(show.get('mpaa') or '')
        tag.setPlaycount(show.get('playcount') or 0)
        if show.get('rating'):
            tag.setRating(float(show['rating']), 0, '', True)
        episodes, watched = int(show.get('episode') or 0), int(show.get('watchedepisodes') or 0)
        li.setProperty('TotalSeasons', str(show.get('season') or 0))
        li.setProperty('TotalEpisodes', str(episodes))
        li.setProperty('WatchedEpisodes', str(watched))
        li.setProperty('UnWatchedEpisodes', str(max(episodes - watched, 0)))
        li.setArt({k: v for k, v in (show.get('art') or {}).items() if v})
        return 'videodb://tvshows/titles/{}/'.format(show['tvshowid']), li, True

    def nickel_recent(self):
        """Nickel : rangée « Récent » de l'entrée TV de l'accueil : les 12 dernières chaînes regardées."""
        if self.section == 'tv':
            self.li.extend(nickel_recent_channels(12))
        elif self.section == 'youtube':                 # raccourcis vers les rubriques de l'interface TV de YouTube
            from resources.lib.plugin.nickel_youtube import shortcut_items
            self.li.extend(shortcut_items())
        elif self.section == 'web':                     # pages récentes de Chromium (session TV)
            from resources.lib.plugin.nickel_web import items, recent
            self.li.extend(items(recent(12)))
        set_plugincontent(content='videos', category='Récent')

    def nickel_resume(self):
        """Nickel : titres en cours de l'entrée choisie (films, documentaires compris, ou épisodes), triés par date de
        dernière lecture ; le premier est le dernier titre vu (fond de l'accueil). Sans entrée connue : rien."""
        if self.section == 'streaming':             # titres de Streaming en cours (suivi du helper)
            from resources.lib.plugin.nickel_stream import _state_items, load_state
            self.li.extend(_state_items({'seen': 'progress'}, load_state(), limit=25))
            set_plugincontent(content='videos', category='Reprendre')
            return
        if self.section in ('tv', 'youtube'):       # replays / vidéos YouTube commencés (suivis par le service)
            from resources.lib.plugin.nickel_replay import resume_items
            self.li.extend(resume_items(source='replay' if self.section == 'tv' else 'youtube'))
            set_plugincontent(content='videos', category='Reprendre')
            return
        kinds = self.NICKEL_SECTIONS.get(self.section, ())
        inprogress = [self.filter_inprogress]
        items = []
        if 'movie' in kinds:
            movies = json_call('VideoLibrary.GetMovies', properties=JSON_MAP['movie_properties'],
                               sort=self.sort_lastplayed, query_filter={'and': inprogress}, parent='nickel_resume')
            for m in movies.get('result', {}).get('movies', []):
                items.append(('movie', m))
        if 'episode' in kinds:
            episodes = json_call('VideoLibrary.GetEpisodes', properties=JSON_MAP['episode_properties'],
                                 sort=self.sort_lastplayed, query_filter={'and': inprogress}, parent='nickel_resume')
            for e in episodes.get('result', {}).get('episodes', []):
                # comme in_progress : studio et classification viennent de la série
                show = json_call('VideoLibrary.GetTVShowDetails', params={'tvshowid': e.get('tvshowid')},
                                 properties=['studio', 'mpaa'], parent='nickel_resume')
                details = show.get('result', {}).get('tvshowdetails', {})
                e['studio'] = details.get('studio', [])
                e['mpaa'] = details.get('mpaa', '')
                items.append(('episode', e))
        items.sort(key=lambda t: t[1].get('lastplayed') or '', reverse=True)
        for kind, item in items[:25]:
            add_items(self.li, [item], type=kind)
        set_plugincontent(content='videos', category='Reprendre')

    def next_up(self):
        filters = [self.filter_inprogress]

        json_query = json_call('VideoLibrary.GetTVShows',
                               properties=['title', 'lastplayed',
                                           'studio', 'mpaa'],
                               sort=self.sort_lastplayed, limit=25,
                               query_filter={'and': filters},
                               parent='next_up'
                               )

        try:
            json_query = json_query['result']['tvshows']
        except Exception:
            log('Widget next_up: No TV shows found')
            return

        for episode in json_query:
            use_last_played_season = True
            studio = episode.get('studio', '')
            mpaa = episode.get('mpaa', '')
            last_played_query = json_call('VideoLibrary.GetEpisodes',
                                          properties=['seasonid', 'season'],
                                          sort={'order': 'descending', 'method': 'lastplayed'}, limit=1,
                                          query_filter={'and': [
                                              {'or': [self.filter_inprogress, self.filter_watched]}, self.filter_no_specials]},
                                          params={'tvshowid': int(
                                              episode['tvshowid'])},
                                          parent='next_up'
                                          )

            if last_played_query['result']['limits']['total'] < 1:
                use_last_played_season = False

            ''' Return the next episode of last played season'''
            if use_last_played_season:
                episode_query = json_call('VideoLibrary.GetEpisodes',
                                          properties=JSON_MAP['episode_properties'],
                                          sort={'order': 'ascending', 'method': 'episode'}, limit=1,
                                          query_filter={'and': [self.filter_unwatched, {'field': 'season', 'operator': 'is', 'value': str(
                                              last_played_query['result']['episodes'][0].get('season'))}]},
                                          params={'tvshowid': int(
                                              episode['tvshowid'])},
                                          parent='next_up'
                                          )

                if episode_query['result']['limits']['total'] < 1:
                    use_last_played_season = False

            ''' If no episode is left of the last played season, fall back to the very first unwatched episode'''
            if not use_last_played_season:
                episode_query = json_call('VideoLibrary.GetEpisodes',
                                          properties=JSON_MAP['episode_properties'],
                                          sort={'order': 'ascending', 'method': 'episode'}, limit=1,
                                          query_filter={
                                              'and': [self.filter_unwatched, self.filter_no_specials]},
                                          params={'tvshowid': int(
                                              episode['tvshowid'])},
                                          parent='next_up'
                                          )

            try:
                episode_details = episode_query['result']['episodes']
                ''' Add tv show studio and mpaa to episode dictionary '''
                episode_details[0]['studio'] = studio
                episode_details[0]['mpaa'] = mpaa
            except Exception:
                log(
                    f"Widget next_up: No next episodes found for {episode['title']}")
            else:
                add_items(self.li, episode_details, type='episode')
                set_plugincontent(content='episodes',
                                  category=ADDON.getLocalizedString(32600))


def nickel_recent_channels(limit=20):
    """Accueil, Bas sur TV : chaînes regardées récemment (la plus récente d'abord), lancées par le helper."""
    import xbmcgui
    res = json_call('PVR.GetChannels', params={'channelgroupid': 'alltv'},
                    properties=['thumbnail', 'lastplayed', 'channelnumber'], parent='nickel_recent_channels')
    chans = [c for c in res.get('result', {}).get('channels', []) if c.get('lastplayed')]
    chans.sort(key=lambda c: c.get('lastplayed') or '', reverse=True)
    out = []
    for c in chans[:limit]:
        li = xbmcgui.ListItem(c.get('label') or '', offscreen=True)
        li.setArt({'thumb': c.get('thumbnail') or '', 'icon': c.get('thumbnail') or '', 'fanart': c.get('thumbnail') or ''})
        tag = li.getVideoInfoTag()
        tag.setTitle(c.get('label') or '')
        out.append((f"plugin://script.nickel.helper/?nickel=play_channel&id={c['channelid']}", li, False))
    return out
