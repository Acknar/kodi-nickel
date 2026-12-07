# author: realcopacetic

from xbmc import Player
from resources.lib.service.episodes import EpisodeMonitor, credits_start

from resources.lib.script.actions import clean_filename
from resources.lib.utilities import condition, json_call, log, window_property


class PlayerMonitor(Player):
    def __init__(self):
        Player.__init__(self)
        self.episodes = EpisodeMonitor()
        self.nickel_stream = None                          # Nickel : titre de Streaming suivi (vu, en cours)
        self.nickel_pos = (0, 0)

    # --- Nickel : suivi des titres lancés depuis Streaming (plugin nickel_stream, stream_play) -----------------------
    def _nickel_stream_start(self):
        import json
        import threading
        import time
        import xbmcgui
        home = xbmcgui.Window(10000)
        raw = home.getProperty('nickel_stream_current')
        home.clearProperty('nickel_stream_current')
        try:
            current = json.loads(raw) if raw else None
        except ValueError:
            current = None
        if not current or time.time() - current.get('time', 0) > 600:   # lancé il y a plus de 10 min : pas lui
            # sinon, un replay lancé depuis une liste de Catch-up TV & More (rangée « Reprendre » de l'entrée TV)
            from resources.lib.plugin.nickel_replay import current_item
            try:
                current = current_item()
            except Exception:
                current = None
        home.clearProperty('nickel_active_show')
        tag = self.getVideoInfoTag()
        if not current and tag.getMediaType() in ('movie', 'episode') and tag.getDbId() > 0:
            current = {'kind': 'library', 'dbtype': tag.getMediaType(), 'dbid': tag.getDbId()}
        if current and current.get('type') == 'tv':
            if tag.getSeason() >= 0 and tag.getEpisode() >= 0:
                current['episode_key'] = f'{tag.getSeason()}:{tag.getEpisode()}'
            current['imdb'] = tag.getIMDBNumber()
            home.setProperty('nickel_active_show', json.dumps(current))
        if not current:
            self.nickel_stream = None
            return
        self.nickel_stream = current
        self.nickel_pos = (0, 0)

        def poll():
            import xbmc
            monitor = xbmc.Monitor()
            checked = False
            started = False
            while self.nickel_stream is current and not monitor.abortRequested():
                try:
                    if self.isPlayingVideo():
                        pos, total = self.getTime(), self.getTotalTime()
                        if not checked and total > 0 and current.get('kind') != 'replay':
                            current['credits_at'] = credits_start(total)
                            checked = True
                        if self.nickel_stream is not current:
                            return
                        self.nickel_pos = pos, total
                        if not started and pos > 0 and total > 0 and current.get('episode_key'):
                            from resources.lib.plugin.nickel_stream import record
                            if self.nickel_stream is not current:      # arrêt pendant ce tour : déjà enregistré
                                return
                            record(current, pos, total)
                            started = True
                        self._check_credits(current, pos, total)
                except RuntimeError:                       # plus de lecture en cours
                    pass
                except Exception as error:                 # le suivi ne doit pas s'arrêter en silence
                    xbmc.log(f'[script.nickel.helper] suivi de lecture : {error!r}', xbmc.LOGWARNING)
                if monitor.waitForAbort(1):
                    break
        threading.Thread(target=poll, daemon=True).start()

    @staticmethod
    def _save_library_read(current):
        kind, dbid = current['dbtype'], current['dbid']
        params = {kind + 'id': dbid}
        details = json_call(f'VideoLibrary.Get{kind.title()}Details', params=params, properties=['playcount', 'resume'],
                            parent='nickel_credits').get('result', {}).get(kind + 'details')
        if details is None:
            return False
        if not details.get('playcount') or (details.get('resume') or {}).get('position'):
            params.update(playcount=max(1, details.get('playcount') or 0), resume={'position': 0, 'total': 0})
            return 'error' not in json_call(f'VideoLibrary.Set{kind.title()}Details', params=params, parent='nickel_credits')
        return True

    def _check_credits(self, current, position, total):
        offset = current.get('credits_at')
        if not offset or position < offset or current.get('credits_checked'):
            return
        current['credits_checked'] = True                  # une seule tentative, même si la bibliothèque échoue
        if current.get('kind') == 'library':
            current['credits_reached'] = self._save_library_read(current)
        else:
            from resources.lib.plugin.nickel_stream import record
            record(current, position, total)
            current['credits_reached'] = True

    def onPlayBackSeek(self, time, seekOffset):
        current = self.nickel_stream
        if current and self.nickel_pos[1] > 0:
            self.nickel_pos = time / 1000, self.nickel_pos[1]
            self._check_credits(current, *self.nickel_pos)

    def _nickel_stream_stop(self, ended=False):
        current, (position, total) = self.nickel_stream, self.nickel_pos
        self.nickel_stream = None
        if not current or not total:
            return
        if current.get('kind') == 'library':
            if current.get('credits_reached'):
                self._save_library_read(current)
            return
        if current.get('kind') == 'replay':
            from resources.lib.plugin.nickel_replay import record
        else:
            from resources.lib.plugin.nickel_stream import record
        try:
            record(current, total if ended else position, total)
        except Exception as e:                            # le suivi ne doit jamais gêner la lecture
            log(f'Nickel streaming : suivi non enregistré ({e})')

    def onPlayBackEnded(self):
        self.episodes.stop()
        self._nickel_stream_stop(ended=True)

    def onAVStarted(self):
        if self.isPlayingVideo():
            self._nickel_stream_start()
            self.episodes.start(self)
        if self.isPlayingVideo():
            # Clean filename
            item = self.getPlayingItem()
            label = item.getLabel()
            if label:
                clean_filename(label=label)
            else:
                window_property('Return_Label', clear=True)
            
            # Get set id
            tag = self.getVideoInfoTag()
            dbid = tag.getDbId()
            if dbid and condition('VideoPlayer.Content(movie)'):
                query = json_call(
                    'VideoLibrary.GetMovieDetails',
                    params={'properties': [
                        'setid'], 'movieid': dbid},
                    parent='get_set_id'
                )
                if query['result'].get('moviedetails', None):
                    setid = int(query['result']['moviedetails']['setid'])
                    window_property('VideoPlayer_SetID', set=setid)


        # Album artist on music playback
        if self.isPlayingAudio():
            window_property('MusicPlayer_AlbumArtist', set=self.getMusicInfoTag().getAlbumArtist())

    def onPlayBackStopped(self):
        self.episodes.stop()
        self._nickel_stream_stop()
        # Clean properties
        window_property('MusicPlayer_AlbumArtist', clear=True)
        window_property('VideoPlayer_SetID', clear=True)
        window_property('Return_Label', clear=True)
