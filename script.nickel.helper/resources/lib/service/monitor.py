# author: realcopacetic

import xml.etree.ElementTree as ET

import xbmc
import xbmcgui

from resources.lib.service.art import SlideshowMonitor
from resources.lib.service.player import PlayerMonitor
from resources.lib.utilities import (CROPPED_FOLDERPATH, LOOKUP_XML,
                                     TEMP_FOLDERPATH, condition, create_dir,
                                     infolabel, log, validate_path)

XMLSTR = '''<?xml version="1.0" encoding="utf-8"?>
<data>
    <backgrounds />
    <clearlogos />
</data>
'''


class Monitor(xbmc.Monitor):
    def __init__(self):
        # Poller
        self.start = True
        self.idle = False
        self.nickel_replay_item = None   # Nickel : élément au focus du Replay (icônes Plus tard / favori)
        # Setup
        self.cropped_folder = CROPPED_FOLDERPATH
        self.temp_folder = TEMP_FOLDERPATH
        self.lookup = LOOKUP_XML
        # Monitors
        self.player_monitor = None
        self.art_monitor = SlideshowMonitor()
        # Run
        self._create_dirs()
        self._nickel_start_rowlock()
        self._nickel_start_nav_sound()
        self._on_start()

    def onNotification(self, sender, method, data):
        if sender != 'upnextprovider.SIGNAL' or method != 'Other.script.nickel.helper_play_action':
            return
        from base64 import b64decode
        import json
        from resources.lib.service.episodes import launch, identity
        try:
            key = json.loads(b64decode(json.loads(data)[0], validate=True))['key']
            if key and key == identity(xbmc.Player()):
                launch('next')
        except (ValueError, KeyError, TypeError, IndexError, RuntimeError):
            return

    def _nickel_start_rowlock(self):
        """Nickel : rythme des vues en rangées. Le skin pose nickel_rowlock au focus d'une rangée ; ce fil l'efface après
        un glissement (0,18 s) : deux glissements ne se superposent jamais. Pendant ce temps, le skin note la première
        touche reçue (nickel_rowhold = up / down : clic rapide, rejoué ici à la fin du glissement) ou, dès la deuxième,
        une touche maintenue (hold : verrou de 0,33 s, une rangée par tiers de seconde, rien n'est rejoué)."""
        import threading
        import time
        home = xbmcgui.Window(10000)

        def run():
            while not self.abortRequested():
                if home.getProperty('nickel_rowlock'):
                    t0 = time.time()
                    limit = 0.18
                    while time.time() - t0 < limit and not self.abortRequested():
                        if home.getProperty('nickel_rowhold') == 'hold':
                            limit = 0.33
                        xbmc.sleep(10)
                    pending = home.getProperty('nickel_rowhold')
                    home.clearProperty('nickel_rowhold')
                    home.clearProperty('nickel_rowlock')
                    if pending in ('up', 'down') and xbmc.getCondVisibility(
                            '[Window.IsActive(home) | Window.IsActive(videos) | Window.IsActive(1199)] + '
                            '!System.HasActiveModalDialog'):
                        xbmc.executebuiltin(f'Action({pending})')
                # au repos : 40 interrogations par seconde (100 coûtaient 10 à 13 % de CPU à Kodi) ; le verrou commence
                # au plus 25 ms après la touche, sa durée est comptée à partir de là
                xbmc.sleep(25)
        threading.Thread(target=run, daemon=True).start()

    def _nickel_start_nav_sound(self):
        """Nickel : son de déplacement. Le pack de sons Nickel ne joue rien sur les touches de direction (Kodi le
        jouerait à chaque répétition d'une touche maintenue, même quand rien ne bouge) ; ce fil joue cursor.wav quand
        le focus passe à un autre contrôle ou que l'élément sélectionné de la liste au focus change, dans la même
        fenêtre. Rien pendant une lecture (réglage de Kodi : sons seulement hors lecture), au pointeur, ni juste après
        l'ouverture ou la fermeture d'une fenêtre (focus posé par Kodi ou le skin, pas par l'utilisateur)."""
        import os
        import threading
        import time
        import xbmcvfs
        pack = xbmcvfs.translatePath('special://home/addons/resource.uisounds.nickel/resources/')
        sound = os.path.join(pack, 'cursor.wav')
        try:
            # Kodi charge les sons au démarrage : pack mis à jour depuis (sons de direction encore actifs), ou pack
            # Nickel pas choisi -> le service ne joue rien, pour ne pas doubler le son de Kodi
            with open(os.path.join(pack, 'sounds.xml'), encoding='utf-8') as f:
                own = '<name>up</name>' not in f.read()
            own = own and os.stat(os.path.join(pack, 'sounds.xml')).st_mtime < os.stat('/proc/self').st_ctime
            import json
            r = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.GetSettingValue',
                                                           'params': {'setting': 'lookandfeel.soundskin'}})))
            own = own and r.get('result', {}).get('value') == 'resource.uisounds.nickel'
        except OSError:
            own = False
        if not own:
            xbmc.log('[nickel] son de déplacement : laissé à Kodi (pack de sons pas encore rechargé)', xbmc.LOGINFO)
            return

        def run():
            prev = (None, None, None, None)
            changed = 0.0
            tick = 0
            while not self.abortRequested():
                xbmc.sleep(40)
                if not tick % 100:                         # skin relu toutes les 4 s
                    skin = xbmc.getSkinDir()
                tick += 1
                if skin != 'skin.nickel':
                    continue
                win, dlg = xbmcgui.getCurrentWindowId(), xbmcgui.getCurrentWindowDialogId()
                ctl = xbmc.getInfoLabel('System.CurrentControlId')
                item = xbmc.getInfoLabel(f'Container({ctl}).CurrentItem') if ctl else ''
                cur = (win, dlg, ctl, item)
                if cur[:2] != prev[:2]:
                    changed = time.time()
                elif cur != prev and time.time() - changed > 0.35 and not xbmc.getCondVisibility(
                        'Player.HasMedia | Window.IsVisible(10099)'):
                    xbmc.playSFX(sound, False)
                prev = cur
        threading.Thread(target=run, daemon=True).start()

    def _conditions_met(self):
        return (
            self._get_skindir() and not self.idle
        )

    def _create_dirs(self):
        if not validate_path(self.cropped_folder):
            create_dir(self.cropped_folder)
        if not validate_path(self.temp_folder):
            create_dir(self.temp_folder)
        if not validate_path(self.lookup):
            root = ET.fromstring(XMLSTR)
            ET.ElementTree(root).write(
                self.lookup, xml_declaration=True, encoding="utf-8")

    def _get_skindir(self):
        skindir = xbmc.getSkinDir()
        if 'skin.nickel' in skindir:
            return True

    def _on_start(self):
        if self.start:
            log('Monitor started', force=True)
            self.start = False
            self.player_monitor = PlayerMonitor()
            self.art_monitor.fanart_read()
            _nickel_player_keymap()
        else:
            log('Monitor resumed', force=True) if self._conditions_met() else None
        while not self.abortRequested() and self._conditions_met():
            self.poller()
        self._on_stop()

    def _on_stop(self):
        log(f'Monitor idle', force=True)
        while not self.abortRequested() and not self._conditions_met():
            self.waitForAbort(2)
        if not self.abortRequested():
            self._on_start()
        else:
            self.art_monitor.fanart_write()
            del self.player_monitor
            del self.art_monitor
            log(f'Monitor stopped', force=True)

    def _nickel_replay_state(self):
        """Replay (liste 525) : les icônes « Plus tard » / « favori » suivent l'élément au focus."""
        if not condition('Control.IsVisible(525)'):
            self.nickel_replay_item = None
            return
        item = infolabel('Container(525).ListItem.FileNameAndPath') or infolabel('Container(525).ListItem.FolderPath')
        if item != self.nickel_replay_item and not condition('Container(525).Scrolling'):
            self.nickel_replay_item = item
            from resources.lib.script.actions import nickel_list_state
            nickel_list_state(container='525')

    def poller(self):
        self._nickel_replay_state()
        # video playing fullscreen
        if condition(
            'VideoPlayer.IsFullscreen'
        ):
            self.waitForAbort(1)

        # info screen visible and main menu selected
        elif condition(
            '[Window.Is(movieinformation) | '
            'Window.Is(musicinformation) | '
            'Window.Is(songinformation)] + !['
            'Control.HasFocus(3201) | '
            'Control.HasFocus(3202) | '
            'Control.HasFocus(3203) | '
            'Control.HasFocus(3204) | '
            'Control.HasFocus(3205) | '
            'Control.HasFocus(3206) | '
            'Control.HasFocus(3207) | '
            'Control.HasFocus(3208) | '
            'Control.HasFocus(3209)]'
        ):
            # (Copacetic y posait des propriétés pour ses infoscreens : plus lues par Nickel)
            self.waitForAbort(0.2)

        # media view is visible and container content type not empty
        elif condition(
            '[Window.Is(videos) | Window.Is(music)] + '
            '[Container.Content(movies) | '
            'Container.Content(sets) | '
            'Container.Content(tvshows) | '
            'Container.Content(seasons) | '
            'Container.Content(episodes) | '
            'Container.Content(videos) | '
            'Container.Content(artists) | '
            'Container.Content(albums) | '
            'Container.Content(songs) | '
            'Container.Content(musicvideos)]'
        ):
            # (Copacetic y posait les propriétés Season_* : plus lues ; le sondage rapide reste pour le Replay)
            self.waitForAbort(0.2)

        # slideshow window is visible run SlideshowMonitor()
        elif condition(
            '[Window.IsVisible(home) | '
            'Window.IsVisible(favouritesbrowser) | '
            'Window.IsVisible(skinsettings) | '
            'Window.IsVisible(appearancesettings) | '
            'Window.IsVisible(mediasettings) | '
            'Window.IsVisible(playersettings) | '
            'Window.IsVisible(servicesettings) | '
            'Window.IsVisible(systemsettings) | '
            'Window.IsVisible(pvrsettings) | '
            'Window.IsVisible(gamesettings) | '
            'Window.IsVisible(profiles) | '
            'Window.IsVisible(systeminfo) | '
            'Window.IsVisible(filemanager) | '
            'Window.IsVisible(addonsettings) + !String.IsEmpty(ListItem.Art(fanart)) | '
            'Window.IsVisible(addonbrowser) + !Container.Content(addons) | '
            'Window.IsVisible(mediasource) | '
            'Window.IsVisible(smartplaylisteditor) | '
            'Window.IsVisible(musicplaylisteditor) | '
            'Window.IsVisible(radiochannels) | Window.IsVisible(tvchannels) | '
            'Window.IsVisible(radioguide) | Window.IsVisible(tvguide) | '
            'Window.IsVisible(radiosearch) | Window.IsVisible(tvsearch) | '
            'Window.IsVisible(radiotimers) | Window.IsVisible(tvtimers) | '
            'Window.IsVisible(radiotimerrules) | Window.IsVisible(tvtimerrules) | '
            'Container.Content(genres) | '
            'Container.Content(years) | '
            'Container.Content(playlists) | '
            'Container.Content(sources) | '
            'Container.Content(studios) | '
            'Container.Content(directors) | '
            'Container.Content(tags) | '
            'Container.Content(countries) | '
            'Container.Content(roles) | '
            'Container.Content() + [Window.Is(videos) | Window.Is(music)]]'
        ):
            self.art_monitor.background_slideshow()
            self.waitForAbort(1)
        # else wait for next poll
        else:
            self.waitForAbort(1)

    def onScreensaverActivated(self):
        self.idle = True

    def onScreensaverDeactivated(self):
        self.idle = False


# Nickel : lecteur vidéo plein écran, Bas ouvre le panneau de commandes (comme OK) au lieu du grand saut arrière de Kodi.
# Gauche / Droite gardent le saut. La TV en direct (FullscreenLiveTV) n'est pas concernée (Bas : chaîne suivante).
NICKEL_PLAYER_KEYMAP = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Écrit par script.nickel.helper (skin Nickel) : Bas ouvre le panneau du lecteur. -->
<keymap>
  <FullscreenVideo>
    <keyboard>
      <down>OSD</down>
    </keyboard>
  </FullscreenVideo>
</keymap>
"""


def _nickel_player_keymap():
    """Installe (ou met à jour) special://profile/keymaps/nickel-lecteur.xml, puis recharge les keymaps de Kodi."""
    import os
    import xbmcvfs
    path = xbmcvfs.translatePath('special://profile/keymaps/nickel-lecteur.xml')
    try:
        with open(path, encoding='utf-8') as f:
            if f.read() == NICKEL_PLAYER_KEYMAP:
                return
    except OSError:
        pass
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(NICKEL_PLAYER_KEYMAP)
    except OSError as error:
        xbmc.log(f'[script.nickel.helper] keymap du lecteur : {error}', xbmc.LOGWARNING)
        return
    xbmc.executebuiltin('Action(reloadkeymaps)')

