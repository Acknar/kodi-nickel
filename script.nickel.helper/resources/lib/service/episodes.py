"""Navigation du lecteur et proposition de l'épisode suivant."""
import json
from base64 import b64encode
import re
from threading import Event, Thread

import xbmc
import xbmcgui

from resources.lib import sources
from resources.lib.plugin.nickel_stream import _rpc

HOME = xbmcgui.Window(10000)
NAV = 'nickel_episode_nav'


def credits_start(duration):
    """Position du générique de fin dans la version effectivement en lecture."""
    players = _rpc('Player.GetActivePlayers')
    video = next((p for p in players if p['type'] == 'video'), None)
    if not video:
        return None
    chapters = _rpc('Player.GetChapters', playerid=video['playerid']).get('chapters', [])
    for chapter in chapters:
        name = (chapter.get('name') or '').strip().casefold()
        position = chapter.get('time', 0)
        if name in {'credits', 'end credits', 'closing credits', 'end titles', 'générique de fin'}:
            if duration / 2 < position < duration:
                return position
    return None


def identity(player):
    if not player.isPlayingVideo():
        return ''
    tag = player.getVideoInfoTag()
    session = json.loads(HOME.getProperty('nickel_mf_episode') or '{}')
    imdb = tag.getIMDBNumber()
    if (re.fullmatch(r'tt[0-9]+', imdb or '') and imdb == session.get('imdb')
            and (tag.getSeason(), tag.getEpisode()) == (session.get('season'), session.get('episode'))):
        return f'{imdb}:{tag.getSeason()}:{tag.getEpisode()}'
    if tag.getMediaType() == 'episode' and tag.getDbId() > 0:
        return f'db:{tag.getDbId()}'
    return ''


def neighbours(key):
    if key.startswith('db:'):
        current = _rpc('VideoLibrary.GetEpisodeDetails', episodeid=int(key[3:]),
                       properties=['tvshowid', 'season', 'episode']).get('episodedetails', {})
        if current.get('tvshowid', -1) < 0:
            return {}
        entries = _rpc('VideoLibrary.GetEpisodes', tvshowid=current['tvshowid'],
                       properties=['season', 'episode', 'title']).get('episodes', [])
        number = current['season'], current['episode']
    else:
        imdb, season, episode = key.split(':')
        number = int(season), int(episode)
        entries = sources.series_videos(imdb)
        if not entries:
            return {}
    ordered = {}
    for item in entries:
        s, e = item.get('season'), item.get('episode')
        if str(s).isdecimal() and str(e).isdecimal() and (int(s) > 0 or number[0] == 0):
            ordered[int(s), int(e)] = item
    result = {'key': key}
    for direction, position in [('next', min((n for n in ordered if n > number), default=None)),
                                ('previous', max((n for n in ordered if n < number), default=None))]:
        if position is not None:
            item = ordered[position]
            result[direction] = {'id': item.get('episodeid'), 'season': position[0], 'episode': position[1], 'label': f'S{position[0]} E{position[1]}',
                                 'title': item.get('title') or item.get('name') or ''}
    return result


def launch(direction):
    data = json.loads(HOME.getProperty(NAV) or '{}')
    target = data.get(direction)
    key = data.get('key')
    if not target or key != identity(xbmc.Player()):
        return
    if key.startswith('db:'):
        _rpc('Player.Open', item={'episodeid': target['id']})
    else:
        sources.play_neighbour(key, direction)


class EpisodeMonitor:
    def __init__(self):
        self.stop_event = Event()

    def stop(self):
        self.stop_event.set()
        for prop in (NAV, 'nickel_has_next', 'nickel_has_previous'):
            HOME.clearProperty(prop)

    def start(self, player):
        self.stop()
        key = identity(player)
        if not key:
            return
        self.stop_event = Event()
        Thread(target=self.watch, args=(player, key, self.stop_event), daemon=True).start()

    def watch(self, player, key, stop):
        try:
            nav = neighbours(key)
            if stop.is_set() or not nav or identity(player) != key:
                return
            HOME.setProperty(NAV, json.dumps(nav))
            for direction in ('next', 'previous'):
                if direction in nav:
                    HOME.setProperty('nickel_has_' + direction, '1')
            if 'next' in nav and not key.startswith('db:'):
                tag = player.getVideoInfoTag()
                next_item = nav['next']
                payload = {
                    'current_episode': {'episodeid': key, 'tvshowid': tag.getIMDBNumber(),
                                        'season': tag.getSeason(), 'episode': tag.getEpisode(),
                                        'title': tag.getTitle(), 'showtitle': tag.getTVShowTitle()},
                    'next_episode': {'episodeid': f"{tag.getIMDBNumber()}:{next_item['season']}:{next_item['episode']}",
                                     'tvshowid': tag.getIMDBNumber(), 'season': next_item['season'], 'episode': next_item['episode'],
                                     'title': next_item['title'], 'showtitle': tag.getTVShowTitle()},
                    'play_info': {'key': key},
                }
                offset = credits_start(player.getTotalTime())
                if offset:
                    payload['notification_offset'] = offset
                if not stop.is_set() and identity(player) == key:
                    encoded = b64encode(json.dumps(payload).encode()).decode('ascii')
                    _rpc('JSONRPC.NotifyAll', sender='script.nickel.helper.SIGNAL',
                         message='upnext_data', data=[encoded])
        except (RuntimeError, ValueError, OSError, KeyError) as exc:
            xbmc.log(f'[Nickel] Navigation des épisodes indisponible ({type(exc).__name__})', xbmc.LOGWARNING)
