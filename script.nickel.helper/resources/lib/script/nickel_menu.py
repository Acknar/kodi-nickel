# Nickel : entrées du menu principal configurables (maquette v3 21).
#
# Réglages (Skin.String / Skin.HasSetting), pour chaque entrée films, series, tv, streaming, youtube, web, apps :
#   Nickel_Menu_Hide_<entrée>    entrée masquée            Nickel_Menu_Label_<entrée>   libellé choisi (vide : d'origine)
#   Nickel_Lib_films / _series   « library » (bibliothèque de Kodi) ou un dossier (navigation dans les fichiers)
#   Nickel_TV_Provider           extension TV (pvr.*)       Nickel_TV_Replay             extension, app:…, ou none
#   Nickel_App_<entrée>          nickel (catalogue Streaming), app:<clé du helper>, android:<paquet>,
#                                desktop:<entrée de bureau>, url:<adresse>
# Premier clic sur une entrée pas encore configurée : la question correspondante (bibliothèque, fournisseur et replay,
# application), avec « masquer l'entrée ». Une installation déjà en place est reprise sans question : bibliothèque
# remplie, extension TV active, Catch-up TV & More installé.
# Même code sous Android et sous Linux : seules la liste des applications et leur lancement diffèrent.

import json
import os

import xbmc
import xbmcgui
import xbmcvfs

HOME = xbmcgui.Window(10000)
DIALOG = xbmcgui.Dialog()
ENTRIES = [('films', 'Films'), ('series', 'Séries'), ('tv', 'TV'), ('streaming', 'Streaming'), ('youtube', 'YouTube'),
           ('web', 'Web'), ('apps', 'Apps')]
NAMES = dict(ENTRIES)
ICON = {'dot': 'nickel/sep/flat_dot_normal_l.png', 'hide': 'nickel/icons/osd_exit_bold.png',
        'more': 'nickel/icons/osd_more_bold.png', 'device': 'nickel/icons/osd_settings_bold.png',
        'disk': 'nickel/genres/channels_bold.png', 'network': 'nickel/genres/categories_bold.png',
        'server': 'nickel/genres/live_bold.png', 'tv': 'nickel/genres/channels_bold.png',
        'live': 'nickel/genres/live_bold.png', 'online': 'nickel/genres/entertainment_bold.png',
        'replay': 'nickel/genres/replay_bold.png', 'app': 'nickel/genres/arts_bold.png',
        'web': 'nickel/genres/categories_bold.png', 'cinema': 'nickel/genres/cinema_bold.png',
        'rename': 'nickel/icons/osd_alpha_bold.png', 'show': 'nickel/icons/osd_watched_all_bold.png',
        'reset': 'nickel/icons/osd_restart_bold.png', 'add': 'nickel/icons/osd_add_bold.png',
        'search': 'nickel/icons/osd_search_bold.png'}
STREAM_PATH = 'plugin://script.nickel.helper/?nickel=stream'
LIB_PATHS = {'films': 'videodb://movies/titles/', 'series': 'videodb://tvshows/titles/'}
LIB_CONTENT = {'films': 'Library.HasContent(Movies)', 'series': 'Library.HasContent(TVShows)'}
# Catch-up TV & More : directement les chaînes françaises (menu « Télévision de rattrapage / France »)
CATCHUP = 'plugin.video.catchuptvandmore'
CATCHUP_FR = ('plugin://plugin.video.catchuptvandmore/resources/lib/main/generic_menu/?_pickle_=8004953a000000000000'
              '007d94288c075f7469746c655f948c064672616e6365948c08786d6c74765f6964944e8c076974656d5f6964948c0966725f72'
              '65706c617994752e')

# Fournisseurs de chaînes : catégorie, détail, icône, extensions TV de Kodi (kodi-pvr et dépôt officiel)
ORANGE_TV = 'android:com.orange.owtv.tv'
PVR_CHOICES = [
    ('Free (Freebox TV)', 'opérateur', 'tv', ['pvr.freebox', 'pvr.iptvsimple']),
    ('Orange, SFR, Bouygues…', 'liste de chaînes M3U', 'tv', ['pvr.iptvsimple']),
    ('Tuner TNT réseau', 'HDHomeRun, VBox, DVBLink', 'live', ['pvr.hdhomerun', 'pvr.vbox', 'pvr.dvblink']),
    ('Serveur TV', 'Tvheadend, NextPVR, MythTV, DVBViewer…', 'live',
     ['pvr.hts', 'pvr.nextpvr', 'pvr.mythtv', 'pvr.dvbviewer', 'pvr.argustv', 'pvr.vdr.vnsi',
      'pvr.mediaportal.tvserver', 'pvr.wmc', 'pvr.njoy', 'pvr.pctv', 'pvr.stalker', 'pvr.octonet']),
    ('Décodeur Enigma2', 'Vu+, Dreambox…', 'tv', ['pvr.vuplus']),
    ('Chaînes en ligne', 'Pluto TV, Zattoo, Filmon, waipu.tv', 'online',
     ['pvr.plutotv', 'pvr.zattoo', 'pvr.filmon', 'pvr.waipu', 'pvr.teleboy']),
    ('Serveur multimédia', 'Jellyfin (Kofin)', 'server', ['pvr.kofin']),
]
FREEBOX_M3U = 'http://mafreebox.freebox.fr/freeboxtv/playlist.m3u'
REPLAYS = [  # libellé, détail, extension
    ('Catch-up TV & More', '', CATCHUP),
    ('Orange TV France', 'Replay Orange dans Nickel', 'plugin.video.orange.fr'),
    ('France.tv', '', 'plugin.video.francetv'),
    ('Arte', '', 'plugin.video.arteplussept'),
]
# applications connues, proposées si elles sont installées (Android : paquet ; Linux : clé du helper ou entrée)
KNOWN_APPS = {
    'streaming': [('Netflix', 'android:com.netflix.ninja'), ('Disney+', 'android:com.disney.disneyplus'),
                  ('Prime Video', 'android:com.amazon.amazonvideo.livingroom'),
                  ('Canal+', 'android:com.canal.android.canal'), ('Molotov', 'android:tv.molotov.app')],
    'youtube': [('SmartTube', 'android:com.teamsmart.videomanager.tv'),
                ('SmartTube', 'android:com.liskovsoft.smarttubetv.beta'),
                ('YouTube', 'android:com.google.android.youtube.tv'), ('YouTube', 'app:youtube-tv')],
    'web': [('Firefox', 'android:org.mozilla.firefox'), ('Chrome', 'android:com.android.chrome'),
            ('TV Bro', 'android:com.phlox.tvwebbrowser')],
}


# ------------------------------------------------------------------ outils
def android():
    return xbmc.getCondVisibility('System.Platform.Android')


def skin(key):
    return xbmc.getInfoLabel(f'Skin.String({key})')


def set_skin(key, value):
    if value:
        xbmc.executebuiltin(f'Skin.SetString({key},{value})')
    else:
        xbmc.executebuiltin(f'Skin.Reset({key})')


def label(name):
    return skin(f'Nickel_Menu_Label_{name}') or NAMES.get(name, name)


def hidden(name):
    return xbmc.getCondVisibility(f'Skin.HasSetting(Nickel_Menu_Hide_{name})')


def rpc(method, **params):
    out = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    return out.get('result') or {}


def choose(heading, rows, preselect=0):
    """Choix Nickel (DialogSelect au fond flouté, icônes, détail à droite) : [(libellé, détail, icône)] -> indice."""
    from resources.lib.script.nickel_dropdown import _nickel_blur_screen
    _nickel_blur_screen()
    items = []
    for text, detail, icon in rows:
        li = xbmcgui.ListItem(text, detail or '', offscreen=True)
        path = ICON.get(icon, icon)
        li.setArt({'icon': path, 'thumb': path})
        items.append(li)
    return DIALOG.select(heading, items, preselect=preselect, useDetails=True)


def addon_state(addonid):
    """'enabled', 'disabled', 'available' (dans un dépôt, à installer) ou '' (absent)."""
    d = rpc('Addons.GetAddonDetails', addonid=addonid, properties=['enabled', 'installed'])
    a = d.get('addon') or {}
    if a.get('installed'):
        return 'enabled' if a.get('enabled') else 'disabled'
    return 'available' if a else ''


def hide_entry(name):
    xbmc.executebuiltin(f'Skin.SetBool(Nickel_Menu_Hide_{name})')
    DIALOG.notification(label(name), 'Retiré du menu (Paramètres → Menu principal pour le réafficher)',
                        ICON['hide'], 5000)


def install(addonid, name):
    """Installe une extension d'un dépôt (Kodi demande confirmation) ; True une fois installée et active."""
    state = addon_state(addonid)
    if state == 'disabled':
        rpc('Addons.SetAddonEnabled', addonid=addonid, enabled=True)
        return True
    if state == 'enabled':
        return True
    if state != 'available':
        hint = (f'Installez le paquet kodi-{addonid.replace(".", "-")} du système, puis revenez.'
                if not android() and addonid.startswith('pvr.') else
                'Installez-la depuis son dépôt (Apps → Extensions), puis revenez.')
        DIALOG.ok(name, f'{name} n\'est pas disponible dans les dépôts de cet appareil.\n{hint}')
        return False
    xbmc.executebuiltin(f'InstallAddon({addonid})')
    monitor = xbmc.Monitor()
    for _ in range(240):                                   # 2 min au plus (confirmation, téléchargement)
        if monitor.waitForAbort(0.5):
            return False
        if addon_state(addonid) == 'enabled':
            return True
    return False


# ------------------------------------------------------------------ Films / Séries : bibliothèque
def library(name):
    value = skin(f'Nickel_Lib_{name}')
    if not value and xbmc.getCondVisibility(LIB_CONTENT[name]):
        return 'library'                                   # bibliothèque déjà remplie (Jellyfin, sources Kodi…)
    return value


def open_library(name, value):
    xbmc.executebuiltin(f'ActivateWindow(Videos,{LIB_PATHS[name] if value == "library" else value})')


def pick_library(name):
    what = label(name).lower()
    rows = [("Mémoire de l'appareil", '', 'device'), ('Disque dur ou clé USB', '', 'disk'),
            ('Réseau local', '', 'network'), ('Serveur multimédia', 'Jellyfin, Emby, Plex', 'server'),
            (f'Masquer {label(name)} du menu', '', 'hide'), ('Plus tard', '', 'dot')]
    i = choose(f'Où sont vos {what} ?', rows)
    if i == 4:
        hide_entry(name)
    if i < 0 or i >= 4:
        return ''
    if i == 3:
        servers = [a for a in ('plugin.video.jellyfin', 'plugin.video.emby', 'plugin.video.plexmod',
                               'plugin.video.composite_for_plex') if addon_state(a) == 'enabled']
        if servers and xbmc.getCondVisibility(LIB_CONTENT[name]):
            set_skin(f'Nickel_Lib_{name}', 'library')
            return 'library'
        DIALOG.ok('Serveur multimédia', 'Installez l\'extension de votre serveur (Jellyfin, Emby, Plex) depuis Apps, '
                  'laissez-la remplir la bibliothèque, puis revenez.')
        return ''
    if i == 2:
        kinds = [('Partage Windows (SMB)', 'smb://', 'network'), ('NFS', 'nfs://', 'network'),
                 ('UPnP / DLNA', 'upnp://', 'network')]
        k = choose('Type de partage', [(a, '', c) for a, b, c in kinds])
        if k < 0:
            return ''
        start = kinds[k][1]
    elif i == 1:
        start = '/storage/' if android() else ('/run/media/' if os.path.isdir('/run/media') else '/media/')
    else:
        start = '/storage/emulated/0/' if android() else os.path.expanduser('~') + '/'
    path = DIALOG.browse(0, f'Dossier des {what}', 'files', '', False, False, start)
    if not path or path == start:
        return ''
    set_skin(f'Nickel_Lib_{name}', path)
    return path


# ------------------------------------------------------------------ TV : fournisseur et replay
def pvr_states():
    out = {}
    for _, _, _, ids in PVR_CHOICES:
        for a in ids:
            out.setdefault(a, addon_state(a))
    return out


def tv_provider():
    value = skin('Nickel_TV_Provider')
    if value:
        return value
    states = pvr_states()
    active = [a for a, s in states.items() if s == 'enabled']
    if active:                                             # extension TV déjà active : reprise sans question
        set_skin('Nickel_TV_Provider', active[0])
        return active[0]
    return ''


def pick_tv():
    states = pvr_states()
    rows = []
    for title, detail, icon, ids in PVR_CHOICES:
        usable = [a for a in ids if states.get(a)]
        note = detail if usable else f'{detail} · non disponible ici'
        if any(states.get(a) == 'enabled' for a in ids):
            note = f'{detail} · actif'
        rows.append((title, note, icon))
    rows += [('Toutes les extensions TV…', '', 'more'), (f'Masquer {label("tv")} du menu', '', 'hide')]
    has_orange = android() and any(value == ORANGE_TV for _, value in android_apps())
    if has_orange:
        rows.insert(0, ('Orange TV', 'Application Android TV · direct et replay', 'tv'))
    orange_kodi = states.get('pvr.iptvsimple') == 'enabled' and addon_state('plugin.video.orange.fr') == 'enabled'
    if orange_kodi:
        rows.insert(0, ('Orange TV dans Nickel', 'Chaînes, guide et replay · IPTV Simple configuré pour Orange', 'tv'))
    i = choose('Fournisseur de chaînes', rows)
    if i < 0:
        return ''
    if orange_kodi:
        if i == 0:
            set_skin('Nickel_TV_Replay', 'plugin.video.orange.fr')
            set_skin('Nickel_TV_Provider', 'pvr.iptvsimple')
            return 'pvr.iptvsimple'
        i -= 1
    if has_orange:
        if i == 0:
            set_skin('Nickel_TV_Provider', ORANGE_TV)
            return ORANGE_TV
        i -= 1
    if i == len(PVR_CHOICES):
        xbmc.executebuiltin('ActivateWindow(addonbrowser,addons://all/kodi.pvrclient/,return)')
        return ''
    if i == len(PVR_CHOICES) + 1:
        hide_entry('tv')
        return ''
    title, _, _, ids = PVR_CHOICES[i]
    candidates = [a for a in ids if states.get(a)] or ids[:1]
    addonid = candidates[0]
    if len(candidates) > 1 and i not in (0,):              # plusieurs extensions possibles : choix précis
        names = [(xbmc.getInfoLabel(f'System.AddonTitle({a})') or a, states.get(a, ''), 'tv') for a in candidates]
        k = choose(title, names)
        if k < 0:
            return ''
        addonid = candidates[k]
    if not install(addonid, title):
        return ''
    set_skin('Nickel_TV_Provider', addonid)
    if i == 0 and addonid == 'pvr.iptvsimple':
        DIALOG.ok('Free', f'Dans les réglages d\'IPTV Simple, liste de chaînes (M3U) :\n{FREEBOX_M3U}\n'
                  '(Freebox sur le même réseau.)')
    elif i == 1:
        DIALOG.ok(title, 'Dans les réglages d\'IPTV Simple, indiquez l\'adresse de la liste de chaînes (M3U) '
                  'fournie par votre opérateur.')
    xbmc.executebuiltin(f'Addon.OpenSettings({addonid})')
    return addonid


def tv_replay():
    value = skin('Nickel_TV_Replay')
    if not value and addon_state(CATCHUP) == 'enabled':
        set_skin('Nickel_TV_Replay', CATCHUP)
        return CATCHUP
    return value


def pick_replay():
    rows = []
    for title, detail, addonid in REPLAYS:
        state = addon_state(addonid)
        rows.append((title, 'installé' if state == 'enabled' else 'à installer' if state else 'dépôt à ajouter',
                     'replay'))
    rows += [('Application installée…', '', 'more'), ('Aucun', '', 'dot')]
    i = choose('Service de replay', rows)
    if i < 0:
        return ''
    if i < len(REPLAYS):
        title, _, addonid = REPLAYS[i]
        if not install(addonid, title):
            return ''
        value = addonid
    elif i == len(REPLAYS):
        value = browse_apps('Replay : quelle application ?')
        if not value:
            return ''
    else:
        value = 'none'
    set_skin('Nickel_TV_Replay', value)
    return value


def nickel_replay(**kwargs):
    """Entrée « Replay » de la TV (Catch-up TV & More passe par le skin, qui ouvre directement ses chaînes)."""
    value = tv_replay() or pick_replay()
    if not value or value == 'none':
        return
    if value == CATCHUP:
        xbmc.executebuiltin(f'ActivateWindow(Videos,{CATCHUP_FR},return)')
    elif value.startswith(('app:', 'android:', 'desktop:', 'url:')):
        launch(value)
    else:
        xbmc.executebuiltin(f'ActivateWindow(Videos,plugin://{value}/,return)')


# ------------------------------------------------------------------ applications
def android_apps():
    files = rpc('Files.GetDirectory', directory='androidapp://sources/apps/', media='files').get('files') or []
    if not files:
        _, packages = xbmcvfs.listdir('androidapp://sources/apps/')
        names = {value[8:]: title for rows in KNOWN_APPS.values() for title, value in rows
                 if value.startswith('android:')}
        return sorted(((names.get(pkg, pkg), 'android:' + pkg) for pkg in packages), key=lambda t: t[0].lower())
    return sorted(((f.get('label', ''), 'android:' + f['file'].rstrip('/').rsplit('/', 1)[-1]) for f in files),
                  key=lambda t: t[0].lower())


def desktop_apps():
    from resources.lib.script.actions import NICKEL_DESKTOP_DIRS
    seen, out = set(), []
    for d in NICKEL_DESKTOP_DIRS:
        d = os.path.expanduser(d)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith('.desktop') or f in seen:
                continue
            seen.add(f)
            name, show = '', True
            try:
                with open(os.path.join(d, f), encoding='utf-8', errors='ignore') as fh:
                    for line in fh:
                        if line.startswith('[') and line.strip() != '[Desktop Entry]':
                            break
                        if line.startswith('Name=') and not name:
                            name = line[5:].strip()
                        if line.strip() in ('NoDisplay=true', 'Hidden=true', 'Terminal=true'):
                            show = False
            except OSError:
                continue
            if name and show:
                out.append((name, 'desktop:' + f[:-8]))
    return sorted(out, key=lambda t: t[0].lower())


def installed_apps():
    return android_apps() if android() else desktop_apps()


def app_available(value, installed_ids):
    if value.startswith('app:'):
        from resources.lib.script.actions import NICKEL_APPS
        entry = NICKEL_APPS.get(value[4:])
        return bool(entry) and not android()
    return value in installed_ids


def browse_apps(heading):
    apps = installed_apps()
    if not apps:
        DIALOG.notification(heading, 'Aucune application trouvée', ICON['app'], 4000)
        return ''
    i = choose(heading, [(n, '', 'app') for n, v in apps])
    return apps[i][1] if i >= 0 else ''


def pick_app(name):
    ids = {v for _, v in installed_apps()}
    rows, values = [], []
    if name == 'streaming':
        rows.append(('Catalogue Nickel', '', 'cinema'))
        values.append('nickel')
    for title, value in KNOWN_APPS.get(name, []):
        if app_available(value, ids) and value not in values:
            rows.append((title, '', 'app'))
            values.append(value)
    if name == 'youtube':
        rows.append(('Navigateur web', '', 'web'))
        values.append('url:https://www.youtube.com/tv')
    if name == 'web' and not android():
        rows.append(('Navigateur choisi', '', 'web'))
        values.append('app:web')
    rows.append(('Parcourir les applications…', '', 'more'))
    rows.append((f'Retirer {label(name)} du menu', '', 'hide'))
    i = choose(f'{label(name)} : quelle application ?', rows)
    if i < 0:
        return ''
    if i == len(values):
        value = browse_apps(f'{label(name)} : quelle application ?')
    elif i == len(values) + 1:
        hide_entry(name)
        return ''
    else:
        value = values[i]
    if value == 'nickel' and not install('plugin.video.themoviedb.helper', 'TheMovieDb Helper'):
        return ''
    if value:
        set_skin(f'Nickel_App_{name}', value)
    return value


def _open_android(value, section=None):
    """Ouvre la destination via le compagnon pour que Home revienne à Kodi."""
    from urllib.parse import quote
    if section is None:
        if not any(pkg == 'android:org.nickel.home' for _, pkg in android_apps()):
            return False
        section = xbmc.getInfoLabel('Container(3000).ListItem.Property(name)') or 'apps'
    if value.startswith('android:'):
        path = 'launch/' + quote(section, safe='') + '/' + quote(value[8:], safe='')
    else:
        path = 'web/' + quote(section, safe='') + '?url=' + quote(value[4:], safe='')
    xbmc.executebuiltin(f'StartAndroidActivity(org.nickel.home,org.nickel.home.OPEN,,nickelapp://{path})')
    return True


def open_remote_section(section):
    """Ouvrir la destination configurée sans simuler OK sur le contrôle au focus."""
    if not android() or xbmc.getSkinDir() != 'skin.nickel' or xbmc.getCondVisibility(
            f'Skin.HasSetting(Nickel_Menu_Hide_{section})'):
        return False
    if section == 'tv':
        provider = skin('Nickel_TV_Provider')
        if provider == ORANGE_TV:
            return _open_android(provider, section)
        if not provider.startswith('pvr.'):
            return False
        tv_replay()
        xbmc.executebuiltin('Dialog.Close(all,true)', True)
        xbmc.executebuiltin('ActivateWindow(TVChannels)')
        return True
    value = skin(f'Nickel_App_{section}')
    if value.startswith(('android:', 'url:')):
        return _open_android(value, section)
    return False


def launch(value):
    if android() and value.startswith(('android:', 'url:')) and _open_android(value):
        return
    if value == 'nickel':
        xbmc.executebuiltin(f'ActivateWindow(Videos,{STREAM_PATH})')
    elif value.startswith('app:'):
        from resources.lib.script.actions import nickel_launch_app
        nickel_launch_app(app=value[4:])
    elif value.startswith('android:'):
        xbmc.executebuiltin(f'StartAndroidActivity({value[8:]})')
    elif value.startswith('url:'):
        url = value[4:]
        if android():
            xbmc.executebuiltin(f'StartAndroidActivity(,android.intent.action.VIEW,,{url})')
        else:
            import subprocess
            subprocess.Popen(['xdg-open', url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    elif value.startswith('desktop:'):
        import subprocess
        try:
            subprocess.run(['kstart', '--application', value[8:]], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            subprocess.Popen(['gtk-launch', value[8:]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)


# ------------------------------------------------------------------ entrées du menu
def nickel_menu(name='', **kwargs):
    """Clic sur une entrée du menu principal : l'ouvre, ou pose d'abord la question si elle n'est pas configurée."""
    if name in LIB_PATHS:
        value = library(name) or pick_library(name)
        if value:
            open_library(name, value)
    elif name == 'tv':
        provider = tv_provider()
        if not provider:
            provider = pick_tv()
            if provider and provider != ORANGE_TV and not skin('Nickel_TV_Replay'):
                pick_replay()
        else:
            tv_replay()                                    # reprise silencieuse de Catch-up TV & More
        if provider == ORANGE_TV:
            launch(provider)
        elif provider:
            xbmc.executebuiltin('ActivateWindow(TVChannels)')
    elif name in ('streaming', 'youtube', 'web'):
        value = skin(f'Nickel_App_{name}') or pick_app(name)
        if value:
            launch(value)


def describe(name):
    if name in LIB_PATHS:
        value = library(name)
        return ('Bibliothèque de Kodi' if value == 'library' else f'Dossier : {value}') if value else 'À configurer'
    if name == 'tv':
        provider = tv_provider()
        if provider == ORANGE_TV:
            return 'Orange TV · application Android TV'
        replay = tv_replay()
        text = (xbmc.getInfoLabel(f'System.AddonTitle({provider})') or provider) if provider else 'À configurer'
        if replay and replay != 'none':
            if replay.startswith(('app:', 'android:', 'desktop:', 'url:')):
                text += ' · Replay : ' + replay.split(':', 1)[1]
            else:
                text += ' · Replay : ' + (xbmc.getInfoLabel(f'System.AddonTitle({replay})') or replay)
        return text
    if name in ('streaming', 'youtube', 'web'):
        value = skin(f'Nickel_App_{name}')
        if not value:
            return 'À configurer'
        if value == 'nickel':
            return 'Catalogue Nickel (TMDb)'
        if value.startswith('url:'):
            return 'Navigateur : ' + value[4:]
        if value == 'app:web':
            from resources.lib.script.actions import _nickel_browser
            return 'Navigateur : ' + _nickel_browser()[1]
        if value.startswith('app:'):
            from resources.lib.script.actions import NICKEL_APPS
            return 'Application : ' + NICKEL_APPS.get(value[4:], {}).get('name', value[4:])
        return 'Application : ' + value.split(':', 1)[1]
    return 'Extensions et applications'


def nickel_menu_details(**kwargs):
    for name, _ in ENTRIES:
        HOME.setProperty(f'nickel_menu_detail_{name}', describe(name))


def nickel_menu_config(name='', **kwargs):
    """Paramètres → Menu principal → une entrée : afficher / masquer, renommer, changer, remettre à zéro."""
    if name not in NAMES:
        return
    rows = [('Afficher dans le menu' if hidden(name) else 'Masquer du menu', '', 'show' if hidden(name) else 'hide'),
            ('Renommer…', '', 'rename')]
    actions = ['toggle', 'rename']
    if name in LIB_PATHS:
        rows.append(('Changer la bibliothèque…', describe(name), 'disk'))
        actions.append('library')
    elif name == 'tv':
        rows += [('Changer le fournisseur de chaînes…', describe(name).split(' · ')[0], 'tv'),
                 ('Changer le service de replay…', '', 'replay')]
        actions += ['provider', 'replay']
        if skin('Nickel_TV_Replay') == 'plugin.video.orange.fr':
            rows.append(('Compte Orange…', 'Identifiants pour le direct et le replay', 'tv'))
            actions.append('orange_account')
    elif name != 'apps':
        rows.append(('Changer l\'application…', describe(name), 'app'))
        actions.append('app')
    if name == 'streaming' and skin('Nickel_App_streaming') == 'nickel' and xbmc.getCondVisibility(
            'System.AddonIsEnabled(plugin.video.themoviedb.helper)'):
        rows.extend([('Lecteur des films…', '', 'cinema'), ('Lecteur des épisodes…', '', 'tv')])
        actions.extend(['player_movie', 'player_tv'])
    rows.append(('Remettre à zéro', '', 'reset'))
    actions.append('reset')
    i = choose(label(name), rows)
    if i < 0:
        return
    act = actions[i]
    if act == 'toggle':
        xbmc.executebuiltin(f'Skin.ToggleSetting(Nickel_Menu_Hide_{name})')
    elif act == 'rename':
        new = DIALOG.input(f'Nom de l\'entrée « {NAMES[name]} »', label(name)).strip()
        set_skin(f'Nickel_Menu_Label_{name}', '' if new == NAMES[name] else new)
    # « Changer… » : la nouvelle valeur n'est enregistrée qu'une fois choisie (annuler garde l'actuelle)
    elif act == 'library':
        pick_library(name)
    elif act == 'orange_account':
        xbmc.executebuiltin('Addon.OpenSettings(plugin.video.orange.fr)')
    elif act == 'provider':
        pick_tv()
    elif act == 'replay':
        pick_replay()
    elif act == 'app':
        pick_app(name)
    elif act in ('player_movie', 'player_tv'):
        media = 'movie' if act == 'player_movie' else 'tv'
        xbmc.executebuiltin(f'RunScript(plugin.video.themoviedb.helper,set_defaultplayer={media})')
    elif act == 'reset':
        for key in (f'Nickel_Menu_Label_{name}', f'Nickel_Lib_{name}', f'Nickel_App_{name}'):
            set_skin(key, '')
        xbmc.executebuiltin(f'Skin.Reset(Nickel_Menu_Hide_{name})')
        if name == 'tv':
            set_skin('Nickel_TV_Provider', '')
            set_skin('Nickel_TV_Replay', '')
    xbmc.sleep(150)
    nickel_menu_details()


# ------------------------------------------------------------------ mode veille (écrans de veille de Kodi)
# Paramètres → Écran de veille : l'écran de veille de Kodi (intégré, installé ou d'un dépôt) et le délai avant la mise
# en veille (réglages screensaver.mode et screensaver.time de Kodi). Kodi ne se met pas en veille pendant la lecture
# d'une vidéo (en pause, il assombrit seulement si « assombrir en pause » est actif). Accueil : Haut sur les icônes du
# haut (plus rien au-dessus) met en veille tout de suite.
SAVER_NAMES = {
    'screensaver.xbmc.builtin.dim': ('Assombrir', ''),
    'screensaver.xbmc.builtin.black': ('Écran noir', ''),
    'screensaver.atv4': ('Vues aériennes (Aerial)', ''),
    'screensaver.bing': ('Photos de la semaine (Bing)', ''),
    'screensaver.digitalclock': ('Horloge', ''),
    'screensaver.kaster': ('Photos du monde (Kaster)', ''),
    'screensaver.picture.slideshow': ('Diaporama d\'images', ''),
    'screensaver.turnoff': ('Éteindre l\'écran', ''),
    'screensaver.unsplash': ('Photos Unsplash', ''),
    'screensaver.videosaver': ('Vos vidéos (Video ScreenSaver)', ''),
}
SAVER_DELAYS = [1, 2, 3, 5, 10, 15, 20, 30, 45, 60]


# Hors service, pas proposés : Aerial (screensaver.atv4), vidéos d'Apple (sylvan.apple.com) signées par une autorité
# privée d'Apple, absente des certificats de Kodi et du système ; Unsplash (screensaver.unsplash), le service
# source.unsplash.com qu'il interroge est fermé (erreur 503 depuis 2024)
BROKEN_SAVERS = {'screensaver.atv4', 'screensaver.unsplash'}


def saver_list():
    """[(id, nom, détail, installé)] : intégrés et installés d'abord, puis ceux des dépôts."""
    out = []
    for installed in (True, False):
        for a in rpc('Addons.GetAddons', type='xbmc.ui.screensaver', installed=installed,
                     properties=['name']).get('addons') or []:
            if a['addonid'] in BROKEN_SAVERS or any(a['addonid'] == o[0] for o in out):
                continue
            name, detail = SAVER_NAMES.get(a['addonid'], (a.get('name') or a['addonid'], ''))
            out.append((a['addonid'], name, detail, installed))
    return out


def saver_label():
    mode = rpc('Settings.GetSettingValue', setting='screensaver.mode').get('value') or ''
    delay = rpc('Settings.GetSettingValue', setting='screensaver.time').get('value') or 0
    if not mode:
        return 'Aucun'
    name = SAVER_NAMES.get(mode, (xbmc.getInfoLabel(f'System.AddonTitle({mode})') or mode, ''))[0]
    return f'{name}, après {delay} min'


def nickel_pick_screensaver(**kwargs):
    savers = saver_list()
    mode = rpc('Settings.GetSettingValue', setting='screensaver.mode').get('value') or ''
    rows = [(n, '' if inst else 'à installer', 'show') for _, n, d, inst in savers]
    rows += [('Autres écrans de veille…', '', 'more'), ('Aucun', '', 'dot')]
    pre = next((k for k, s in enumerate(savers) if s[0] == mode), len(savers) + 1)
    i = choose('Écran de veille', rows, preselect=pre)
    if i < 0:
        return
    if i == len(savers):        # catalogue de Kodi (tous les dépôts) : installé là, il apparaît ensuite ici
        xbmc.executebuiltin('ActivateWindow(AddonBrowser,addons://all/xbmc.ui.screensaver/,return)')
        return
    if i == len(savers) + 1:
        rpc('Settings.SetSettingValue', setting='screensaver.mode', value='')
    else:
        addonid, name, _, _ = savers[i]
        if not install(addonid, name):
            return
        delay = rpc('Settings.GetSettingValue', setting='screensaver.time').get('value') or 5
        k = choose('Mise en veille après', [(f'{m} min', '', 'dot') for m in SAVER_DELAYS],
                   preselect=SAVER_DELAYS.index(delay) if delay in SAVER_DELAYS else 3)
        if k < 0:
            return
        rpc('Settings.SetSettingValue', setting='screensaver.mode', value=addonid)
        rpc('Settings.SetSettingValue', setting='screensaver.time', value=SAVER_DELAYS[k])
        if addonid not in ('screensaver.xbmc.builtin.dim', 'screensaver.xbmc.builtin.black') and \
                DIALOG.yesno(name, 'Régler cet écran de veille maintenant ?', nolabel='Plus tard', yeslabel='Régler'):
            xbmc.executebuiltin(f'Addon.OpenSettings({addonid})')
    HOME.setProperty('nickel_q_saver', saver_label())


def nickel_screensaver(**kwargs):
    """Accueil, Haut sur les icônes du haut : mise en veille tout de suite (ou explication s'il n'y en a pas)."""
    if rpc('Settings.GetSettingValue', setting='screensaver.mode').get('value'):
        xbmc.executebuiltin('ActivateScreensaver')
    else:
        DIALOG.notification('Mode veille', 'Aucun écran de veille : Paramètres → Écran de veille', ICON['show'], 4000)


# --- onglet Apps : « + » de l'en-tête, ajouter des extensions ---------------------------------------------------------
ADD_ADDON = [('Extensions vidéo', 'add', 'ActivateWindow(AddonBrowser,addons://all/xbmc.addon.video/,return)'),
             ('Rechercher une extension', 'search', 'ActivateWindow(AddonBrowser,addons://search/,return)'),
             ('Depuis un fichier zip', 'disk', 'InstallFromZip'),
             ('Toutes les extensions', 'more', 'ActivateWindow(AddonBrowser,addons://,return)')]


def nickel_add_addon(**kwargs):
    i = choose('Ajouter une extension', [(t, '', icon) for t, icon, _ in ADD_ADDON])
    if i >= 0:
        xbmc.executebuiltin(ADD_ADDON[i][2])


def _apps_changed():
    """Page Apps : nouvelle valeur de r dans le chemin de la liste -> Kodi la recharge."""
    HOME.setProperty('nickel_apps_rev', str(int(HOME.getProperty('nickel_apps_rev') or 0) + 1))


def nickel_app_remove(id='', **kwargs):
    """Poubelle de la page Apps. Kodi 22 n'a pas de commande de désinstallation (seule sa fiche d'extension le fait) :
    après confirmation, l'extension est désactivée, son dossier supprimé, puis Kodi relit ses extensions
    (UpdateLocalAddons). Seulement les extensions installées par l'utilisateur (special://home/addons), jamais celles
    fournies avec Kodi ; les réglages (addon_data) et les dépendances restent, comme avec Kodi."""
    import shutil
    if not id:
        return
    a = rpc('Addons.GetAddonDetails', addonid=id, properties=['name', 'path']).get('addon') or {}
    name, path = a.get('name') or id, os.path.realpath(a.get('path') or '')
    home = os.path.realpath(xbmcvfs.translatePath('special://home/addons'))
    if not path or os.path.dirname(path) != home or os.path.basename(path) != id:
        DIALOG.notification(name, 'Fournie avec Kodi : elle ne peut pas être supprimée', ICON['hide'], 4000)
        return
    if not DIALOG.yesno(name, f'Supprimer « {name} » ?', nolabel='Annuler', yeslabel='Supprimer',
                        defaultbutton=xbmcgui.DLG_YESNO_NO_BTN):
        return
    rpc('Addons.SetAddonEnabled', addonid=id, enabled=False)
    xbmc.sleep(500)
    try:
        shutil.rmtree(path)
    except OSError as e:
        xbmc.log(f'[nickel] suppression de {id} impossible : {e}', xbmc.LOGERROR)
        DIALOG.notification(name, 'Suppression impossible', ICON['hide'], 4000)
        return
    xbmc.executebuiltin('UpdateLocalAddons')
    xbmc.sleep(1500)
    _apps_changed()
    DIALOG.notification(name, 'Supprimée', ICON['hide'], 3000)


def nickel_apps_refresh(**kwargs):
    """Ouverture de la page Apps : liste rechargée seulement si les extensions ont changé (ajout depuis le catalogue)."""
    ids = ','.join(sorted(a['addonid'] for a in rpc('Addons.GetAddons', type='xbmc.addon.video',
                                                    properties=['enabled']).get('addons') or [] if a.get('enabled')))
    if ids != HOME.getProperty('nickel_apps_sig'):
        HOME.setProperty('nickel_apps_sig', ids)
        _apps_changed()


def nickel_replay_forget(key='', **kwargs):
    """Menu contextuel d'un replay de « Reprendre » (accueil, TV) : retiré du suivi."""
    import urllib.parse
    from resources.lib.plugin.nickel_replay import forget
    forget(urllib.parse.unquote(key))
    # rangées de l'accueil : leur chemin contient nickel_rows_rev, une nouvelle valeur les recharge
    HOME.setProperty('nickel_rows_rev', str(int(HOME.getProperty('nickel_rows_rev') or 0) + 1))
