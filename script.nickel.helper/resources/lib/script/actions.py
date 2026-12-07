# author: realcopacetic

from resources.lib.utilities import (ADDON, DIALOG, clear_playlists, condition,
                                     infolabel, json_call, log,
                                     skin_string, window_property, xbmc, urllib)


def clean_filename(label=False, **kwargs):
    json_response = json_call('Settings.GetSettingValue',
                              params={'setting': 'filelists.showextensions'},
                              parent='clean_filename'
                              )

    subtraction = 1 if json_response['result']['value'] is True else 0
    if not label:
        label = infolabel('$INFO[ListItem.Label]')
    count = label.count('.') - subtraction
    label = label.replace('.', ' ', count).replace('_', ' ').strip()

    window_property('Return_Label', set=label)


def globalsearch_input(**kwargs):
    # Nickel : mode=streaming (loupe de Streaming) -> résultats TMDb ; sinon bibliothèque. Le mode reste posé pour
    # « nouvelle recherche » depuis la fenêtre des résultats.
    home = xbmcgui.Window(10000)
    if 'mode' in kwargs:
        mode = kwargs.get('mode', '')
        if mode == 'auto':                                 # loupe de l'en-tête des onglets : Streaming -> TMDb
            mode = 'streaming' if infolabel('Container.FolderPath').startswith(
                'plugin://script.nickel.helper/?nickel=stream') else ''
        if mode:
            home.setProperty('nickel_search', mode)
        else:
            home.clearProperty('nickel_search')
    kb = xbmc.Keyboard(
        infolabel('$INFO[Skin.String(globalsearch)]'), infolabel('$LOCALIZE[137]'))
    kb.doModal()
    if not kb.isConfirmed():
        return
    text = kb.getText()
    skin_string('globalsearch', set=text)
    _nickel_search_layout(text, home)
    xbmc.executebuiltin('ActivateWindow(1180)')
    _nickel_search_focus(home)


def _nickel_search_conf():
    import json as _j
    path = os.path.join(xbmcvfs.translatePath(ADDON.getAddonInfo('path')), 'resources', 'search.json')
    with open(path, encoding='utf-8') as f:
        return _j.load(f)


def _nickel_search_layout(text, home):
    """Compte les résultats de chaque rangée (mêmes chemins que la fenêtre 1180, écrits par tools/gen_dialogs.py) et
    choisit la plus grande taille d'affiche qui tient à l'écran, sans descendre sous celle de la grille."""
    import math
    conf = _nickel_search_conf()
    mode = 'streaming' if home.getProperty('nickel_search') == 'streaming' else 'library'
    sizes, ep, (_, area_h) = conf['sizes'], conf['episode_ratio'], conf['area']
    counts = {}
    for row in conf['rows']:
        home.clearProperty(f"nickel_search_n_{row['key']}")
        if row['mode'] != mode:
            continue
        path = row['path'].replace(conf['query'], text)
        res = _nickel_rpc('Files.GetDirectory', directory=path, media='video', limits={'start': 0, 'end': 40})
        counts[row['key']] = (len(res.get('files') or []), row['episodes'])
    shown = {k: v for k, v in counts.items() if v[0]}
    for key, (n, _) in shown.items():
        home.setProperty(f'nickel_search_n_{key}', str(n))
    if not shown:
        home.setProperty('nickel_search_empty', 'Aucun film, aucune série ne correspond sur TMDb.' if mode == 'streaming'
                         else 'Aucun film, aucune série, aucun documentaire, aucun épisode ne correspond.')
    else:
        home.clearProperty('nickel_search_empty')
    w = sizes[-1]
    rows = len(shown)
    posters = sum(1 for n, e in shown.values() if not e)
    episodes = sum(1 for n, e in shown.values() if e)
    for n, e in shown.values():                           # largeur : toute la rangée la plus fournie tient
        w = min(w, (1760 / n - 30) / (ep * 16 / 9 if e else 1))
    if rows:                                              # hauteur : toutes les rangées tiennent
        w = min(w, (area_h - 74 * rows - 10 * (rows - 1)) / (1.5 * posters + ep * episodes))
    size = max([k for k, s in enumerate(sizes) if s <= math.floor(w)] or [0])
    home.setProperty('nickel_search_size', str(size))


def _nickel_search_focus(home):
    """Focus sur la première rangée remplie (le contenu, surtout celui de TMDb, arrive après l'ouverture)."""
    conf = _nickel_search_conf()
    size = int(home.getProperty('nickel_search_size') or 0)
    ids = [row['ids'][size] for row in conf['rows'] if home.getProperty(f"nickel_search_n_{row['key']}")]
    if not ids:
        return
    for _ in range(100):
        xbmc.sleep(100)
        if not xbmc.getCondVisibility('Window.IsActive(1180)'):
            return
        if xbmc.getCondVisibility(f'Integer.IsGreater(Container({ids[0]}).NumItems,0)'):
            xbmc.executebuiltin(f'SetFocus({ids[0]})')
            return


def hex_contrast_check(**kwargs):
    from resources.lib.service.art import ImageEditor   # PIL : chargé seulement ici
    image = ImageEditor()
    hex = kwargs.get('hex', '')

    if hex:
        r = int(hex[2:-4], 16)
        g = int(hex[4:-2], 16)
        b = int(hex[6:], 16)
        rgb = (r, g, b)
        luminosity = image.return_luminosity(rgb)
        best_contrast = 'dark' if luminosity > 0.179 else 'light'

        xbmc.executebuiltin(
            f'Skin.SetString(Accent_Color_Contrast,{best_contrast})')


def play_radio(**kwargs):
    import random
    clear_playlists()

    dbid = int(kwargs.get('id', xbmc.getInfoLabel('ListItem.DBID')))

    json_response = json_call('AudioLibrary.GetSongDetails',
                              params={'properties': ['genre'], 'songid': dbid},
                              parent='play_radio'
                              )

    if json_response['result']['songdetails'].get('genre', None):
        genre = json_response['result']['songdetails']['genre']
        genre = random.choice(genre)

    if genre:
        json_call('Playlist.Add',
                  item={'songid': dbid},
                  params={'playlistid': 0},
                  parent='play_radio'
                  )

        json_response = json_call('AudioLibrary.GetSongs',
                                  params={'properties': ['genre']},
                                  sort={'method': 'random'},
                                  limit=24,
                                  query_filter={'genre': genre},
                                  parent='play_radio'
                                  )

        for count in json_response['result']['songs']:
            if count.get('songid', None):
                songid = int(count['songid'])

                json_call('Playlist.Add',
                          item={'songid': songid},
                          params={'playlistid': 0},
                          parent='play_radio'
                          )

        json_call('Playlist.GetItems',
                  params={'playlistid': 0},
                  parent='play_radio'
                  )

        json_call('Player.Open',
                  item={'playlistid': 0, 'position': 0},
                  parent='play_radio'
                  )


def shuffle_artist(**kwargs):
    clear_playlists()

    dbid = int(kwargs.get('id', False))
    json_call('Player.Open',
              item={'artistid': dbid},
              options={'shuffled': True},
              parent='shuffle_artist')


import xbmcgui  # Nickel


# --- Nickel : écran « Audio et sous-titres » (Custom_1196_Nickel_Streams.xml) ---------------------------------
# Les pistes de la vidéo en cours sont écrites dans des propriétés de la fenêtre d'accueil :
#   nickel_audio_<i>_label / _selected (i = 0..N-1), nickel_audio_count ; idem nickel_sub_<i>_*, nickel_sub_off_selected.
NICKEL_LANGS = {
    'fre': 'Français', 'fra': 'Français', 'fr': 'Français', 'eng': 'Anglais', 'en': 'Anglais',
    'kor': 'Coréen', 'ko': 'Coréen', 'jpn': 'Japonais', 'ja': 'Japonais', 'spa': 'Espagnol', 'es': 'Espagnol',
    'ger': 'Allemand', 'deu': 'Allemand', 'de': 'Allemand', 'ita': 'Italien', 'it': 'Italien',
    'chi': 'Chinois', 'zho': 'Chinois', 'zh': 'Chinois', 'por': 'Portugais', 'pt': 'Portugais',
    'rus': 'Russe', 'ru': 'Russe', 'dut': 'Néerlandais', 'nld': 'Néerlandais', 'nl': 'Néerlandais',
    'swe': 'Suédois', 'dan': 'Danois', 'nor': 'Norvégien', 'fin': 'Finnois', 'pol': 'Polonais',
    'ara': 'Arabe', 'hin': 'Hindi', 'tur': 'Turc', 'gre': 'Grec', 'ell': 'Grec', 'heb': 'Hébreu',
}
NICKEL_MAX_STREAMS = 12


def _nickel_lang(code, name=''):
    code = (code or '').lower()
    if code in NICKEL_LANGS:
        return NICKEL_LANGS[code]
    if code and code not in ('und', 'unk', 'mis', 'zxx'):
        english = xbmc.convertLanguage(code, xbmc.ENGLISH_NAME)
        if english:
            return english
    return name or 'Piste inconnue'


def _nickel_known_lang(code):
    code = (code or '').lower()
    if not code or code in ('und', 'unk', 'mis', 'zxx'):
        return ''
    return _nickel_lang(code)


def _nickel_channels(n):
    return {1: 'mono', 2: 'stéréo', 6: '5.1', 7: '6.1', 8: '7.1'}.get(n, f'{n} canaux' if n else '')


def nickel_streams(**kwargs):
    """Remplit les propriétés de l'écran audio / sous-titres à partir du lecteur vidéo.
    Note aussi l'identifiant Jellyfin du média (nickel_jf_id) pour les images de chapitres."""
    import re
    m = re.search(r'[?&]id=([0-9a-f]{32})', infolabel('Player.Filenameandpath') or '')
    if m:
        xbmcgui.Window(10000).setProperty('nickel_jf_id', m.group(1))
    else:
        xbmcgui.Window(10000).clearProperty('nickel_jf_id')
    result = json_call('Player.GetProperties',
                       params={'playerid': 1, 'properties': ['audiostreams', 'currentaudiostream', 'subtitles',
                                                             'currentsubtitle', 'subtitleenabled']},
                       parent='nickel_streams').get('result', {})
    home = xbmcgui.Window(10000)
    for kind in ('audio', 'sub'):
        for i in range(NICKEL_MAX_STREAMS):
            home.clearProperty(f'nickel_{kind}_{i}_label')
            home.clearProperty(f'nickel_{kind}_{i}_selected')
    current_audio = (result.get('currentaudiostream') or {}).get('index', -1)
    audio = result.get('audiostreams') or []
    for i, s in enumerate(audio[:NICKEL_MAX_STREAMS]):
        known = _nickel_known_lang(s.get('language'))
        parts = [known or s.get('name') or f'Piste {i + 1}']
        ch = _nickel_channels(s.get('channels', 0))
        if ch:
            parts.append(ch)
        label = ' '.join(parts)
        if s.get('isimpaired'):
            label = f'Audiodescription ({label})'
        elif s.get('isoriginal'):
            label += ' (original)'
        home.setProperty(f'nickel_audio_{i}_label', label)
        if s.get('index') == current_audio:
            home.setProperty(f'nickel_audio_{i}_selected', 'true')
            if known:   # pas de langue connue : rien dans les infos du lecteur
                home.setProperty('nickel_audio_current', label.replace(' (original)', ''))
    home.setProperty('nickel_audio_count', str(len(audio)))
    if not any(s.get('index') == current_audio and _nickel_known_lang(s.get('language')) for s in audio):
        home.clearProperty('nickel_audio_current')
    home.clearProperty('nickel_sub_current')
    enabled = bool(result.get('subtitleenabled'))
    current_sub = (result.get('currentsubtitle') or {}).get('index', -1)
    subs = result.get('subtitles') or []
    for i, s in enumerate(subs[:NICKEL_MAX_STREAMS]):
        label = _nickel_known_lang(s.get('language')) or s.get('name', '').strip('() ') or f'Sous-titres {i + 1}'
        if s.get('isforced'):
            label += ' (forcés)'
        if s.get('isimpaired'):
            label += ' (malentendants)'
        home.setProperty(f'nickel_sub_{i}_label', label)
        if enabled and s.get('index') == current_sub:
            home.setProperty(f'nickel_sub_{i}_selected', 'true')
            home.setProperty('nickel_sub_current', f'Sous-titres {label[0].lower()}{label[1:]}')
    home.setProperty('nickel_sub_count', str(len(subs)))
    if enabled and subs:
        home.clearProperty('nickel_sub_off_selected')
    else:
        home.setProperty('nickel_sub_off_selected', 'true')


def nickel_set_stream(kind, index, **kwargs):
    """kind = audio | sub | suboff ; index = position dans la liste écrite par nickel_streams."""
    if kind == 'audio':
        json_call('Player.SetAudioStream', params={'playerid': 1, 'stream': int(index)}, parent='nickel_set_stream')
    elif kind == 'sub':
        json_call('Player.SetSubtitle', params={'playerid': 1, 'subtitle': int(index), 'enable': True},
                  parent='nickel_set_stream')
    elif kind == 'suboff':
        json_call('Player.SetSubtitle', params={'playerid': 1, 'subtitle': 'off'}, parent='nickel_set_stream')
    xbmc.sleep(150)
    nickel_streams()


def nickel_speed(**kwargs):
    """Nickel : vitesse de lecture (tempo) choisie dans une liste ; Kodi ne change le tempo que par pas
    (PlayerControl(TempoUp/TempoDown)), on répète donc le pas jusqu'à la valeur voulue."""
    speeds = [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
    sync = json_call('Settings.GetSettingValue', params={'setting': 'videoplayer.usedisplayasclock'},
                     parent='nickel_speed').get('result', {}).get('value')
    if not sync:   # Kodi ne change le tempo que si la lecture est synchronisée sur l'affichage
        DIALOG.ok('Vitesse de lecture', 'Pour changer la vitesse, activer « Synchroniser la lecture sur '
                  "l'affichage » (Paramètres → Lecteur → Vidéos).")
        return

    def current():
        try:
            return float(infolabel('Player.PlaySpeed').replace(',', '.'))
        except ValueError:
            return 1.0
    now = current()
    labels = [('Normale' if s == 1.0 else f'{s:.1f}'.replace('.', ',') + ' ×') for s in speeds]
    pre = min(range(len(speeds)), key=lambda i: abs(speeds[i] - now))
    choice = DIALOG.select('Vitesse de lecture', labels, preselect=pre)
    if choice < 0:
        return
    target = speeds[choice]
    for _ in range(20):
        now = current()
        if abs(now - target) < 0.05:
            break
        xbmc.executebuiltin('PlayerControl(TempoUp)' if now < target else 'PlayerControl(TempoDown)')
        xbmc.sleep(150)


# --- Nickel : paramètres rapides (Custom_1197_Nickel_Settings.xml) ----------------------------------------------
NICKEL_SUB_CHOICES = [('forced_only', 'Passages en langue étrangère seulement'), ('none', 'Désactivés'),
                      ('French', 'Français'), ('English', 'Anglais'), ('original', 'Langue originale du film')]
NICKEL_AUDIO_CHOICES = [('original', 'Version originale'), ('French', 'Français'), ('English', 'Anglais'),
                        ('mediadefault', 'Piste par défaut du fichier')]
NICKEL_SUB_SIZES = [(32, 'petite'), (42, 'moyenne'), (54, 'grande')]


def _nickel_get(setting):
    return json_call('Settings.GetSettingValue', params={'setting': setting},
                     parent='nickel_settings').get('result', {}).get('value')


def _nickel_set(setting, value):
    json_call('Settings.SetSettingValue', params={'setting': setting, 'value': value}, parent='nickel_settings')


def _nickel_label(choices, value):
    for v, label in choices:
        if v == value:
            return label
    return _nickel_lang(str(value)) if value else ''


def _nickel_size_label(size):
    return min(NICKEL_SUB_SIZES, key=lambda s: abs(s[0] - (size or 42)))[1]


def nickel_home(**kwargs):
    """Touche Accueil : fermer les dialogues, puis retrouver le menu centré de Nickel."""
    home = xbmcgui.Window(10000)
    home.clearProperty('nickel_b_last')
    home.clearProperty('nickel_b_restore')
    home.clearProperty('nickel_paging_row')
    # Retour annule le choix courant. Une fermeture forcée peut renvoyer
    # l'index présélectionné au script et ouvrir son sous-menu après l'accueil.
    for _ in range(8):
        if not xbmc.getCondVisibility('System.HasActiveModalDialog'):
            break
        xbmc.executebuiltin('Action(Back)', True)
        xbmc.sleep(150)
    xbmc.executebuiltin('Dialog.Close(all,true)', True)
    xbmc.executebuiltin('ActivateWindow(home)', True)
    if xbmc.getSkinDir() == 'skin.nickel' and xbmc.getCondVisibility('Window.IsActive(home)'):
        xbmc.executebuiltin('SetFocus(3000)')


def nickel_remote_settings(**kwargs):
    if xbmc.getCondVisibility('System.Platform.Android'):
        xbmc.executebuiltin('StartAndroidActivity(org.nickel.home,org.nickel.home.REMOTE)')
        return
    import os
    import xml.etree.ElementTree as ET
    import xbmcvfs
    keys = [('settings', 'Paramètres'), ('guide', 'Guide'), ('info', 'Info'), ('red', 'Rouge'),
            ('green', 'Vert'), ('yellow', 'Jaune'), ('blue', 'Bleu')]
    choices = [('Fonction d’origine', ''), ('Accueil Nickel', 'RunScript(script.nickel.helper,action=nickel_home)'),
               ('Paramètres Nickel', 'ActivateWindow(1197)'), ('Apparence', 'ActivateWindow(1198)'),
               ('Applications', 'ActivateWindow(1192)'), ('Guide TV', 'ActivateWindow(TVGuide)')]
    path = xbmcvfs.translatePath('special://profile/keymaps/nickel-remote.xml')
    empty = '<keymap><global><keyboard /></global></keymap>'
    try:
        tree = ET.parse(path) if os.path.exists(path) else ET.ElementTree(ET.fromstring(empty))
    except ET.ParseError:                                  # fichier abîmé : repart d'un fichier vide
        tree = ET.ElementTree(ET.fromstring(empty))
    keyboard = tree.find('global/keyboard')
    if keyboard is None:
        tree = ET.ElementTree(ET.fromstring(empty))
        keyboard = tree.find('global/keyboard')
    actions = dict((action, label) for label, action in choices)
    pos = DIALOG.select('Télécommande', [label + '  ·  ' + actions.get(keyboard.findtext(key) or '', 'Personnalisée')
                                         for key, label in keys])
    if pos < 0:
        return
    key, label = keys[pos]
    selected = DIALOG.select(label, [name for name, _ in choices])
    if selected < 0:
        return
    node = keyboard.find(key)
    if node is not None:
        keyboard.remove(node)
    action = choices[selected][1]
    if action:
        ET.SubElement(keyboard, key).text = action
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tree.write(path + '.tmp', encoding='utf-8', xml_declaration=True)
    os.replace(path + '.tmp', path)
    xbmc.executebuiltin('Action(reloadkeymaps)')


def nickel_android_home(**kwargs):
    from resources.lib.script.nickel_menu import android_apps
    if any(value == 'android:org.nickel.home' for _, value in android_apps()):
        xbmc.executebuiltin('StartAndroidActivity(org.nickel.home,org.nickel.home.CONFIGURE)')
    else:
        DIALOG.ok('Accueil Android TV', 'Installez Accueil-Nickel.apk sur cette TV, puis revenez ici pour choisir son accueil.')


def nickel_settings_values(**kwargs):
    """Écrit les valeurs affichées à droite des paramètres rapides (propriétés nickel_q_*)."""
    home = xbmcgui.Window(10000)
    sub = _nickel_label(NICKEL_SUB_CHOICES, _nickel_get('locale.subtitlelanguage'))
    home.setProperty('nickel_q_sub', f"{sub}, taille {_nickel_size_label(_nickel_get('subtitles.fontsize'))}")
    home.setProperty('nickel_q_audio', _nickel_label(NICKEL_AUDIO_CHOICES, _nickel_get('locale.audiolanguage')))
    app = infolabel('Skin.String(Nickel_Streaming_App)')
    app = NICKEL_APP_ALIASES.get(app, app)
    name = NICKEL_APPS[app]['name'] if app in NICKEL_APPS else infolabel('Skin.String(Nickel_Streaming_Name)')
    home.setProperty('nickel_q_stream', f'Service : {name}' if name else 'Service : à choisir')
    if xbmc.getCondVisibility('System.Platform.Android'):
        from resources.lib.script.nickel_menu import android_apps
        chosen = infolabel('Skin.String(Nickel_App_web)')
        name = next((name for name, value in android_apps() if value == chosen), '')
        home.setProperty('nickel_q_web', name or chosen.partition(':')[2] or 'À configurer')
    else:
        home.setProperty('nickel_q_web', _nickel_browser()[1])
    home.setProperty('nickel_q_mouse', _nickel_mouse_mode()[1])
    home.setProperty('nickel_q_saver', saver_label())


def nickel_pick_subtitles(**kwargs):
    values = [v for v, _ in NICKEL_SUB_CHOICES]
    current = _nickel_get('locale.subtitlelanguage')
    i = DIALOG.select('Sous-titres', [l for _, l in NICKEL_SUB_CHOICES],
                      preselect=values.index(current) if current in values else -1)
    if i >= 0:
        _nickel_set('locale.subtitlelanguage', values[i])
        if values[i] != 'none':
            size = _nickel_get('subtitles.fontsize') or 42
            pre = min(range(len(NICKEL_SUB_SIZES)), key=lambda k: abs(NICKEL_SUB_SIZES[k][0] - size))
            j = DIALOG.select('Taille des sous-titres', [l.capitalize() for _, l in NICKEL_SUB_SIZES], preselect=pre)
            if j >= 0:
                _nickel_set('subtitles.fontsize', NICKEL_SUB_SIZES[j][0])
    nickel_settings_values()


def nickel_pick_audio(**kwargs):
    values = [v for v, _ in NICKEL_AUDIO_CHOICES]
    current = _nickel_get('locale.audiolanguage')
    i = DIALOG.select('Langue audio', [l for _, l in NICKEL_AUDIO_CHOICES],
                      preselect=values.index(current) if current in values else -1)
    if i >= 0:
        _nickel_set('locale.audiolanguage', values[i])
    nickel_settings_values()


def nickel_pick_streaming(**kwargs):
    """Service ouvert par l'entrée « Streaming » du menu : une application (NICKEL_APPS, plus bas), un add-on vidéo
    installé, ou aucun (liste des add-ons)."""
    addons = json_call('Addons.GetAddons', params={'type': 'xbmc.addon.video', 'enabled': True},
                       properties=['name'], parent='nickel_pick_streaming').get('result', {}).get('addons', [])
    # les add-ons script.* (assistants de skin) ne sont pas des services de streaming
    addons = sorted([a for a in addons if not a['addonid'].startswith('script.')], key=lambda a: a.get('name', '').lower())
    choices = [('', '', 'Aucun (liste des add-ons vidéo)')]
    choices += [('app', key, f"Application {a['name']}") for key, a in NICKEL_APPS.items() if a.get('streaming', True)]
    choices += [('addon', a['addonid'], a.get('name', a['addonid'])) for a in addons]
    app = infolabel('Skin.String(Nickel_Streaming_App)')
    app = NICKEL_APP_ALIASES.get(app, app)
    addon = infolabel('Skin.String(Nickel_Streaming_Addon)')
    pre = next((k for k, c in enumerate(choices) if (c[0] == 'app' and c[1] == app) or
                (not app and c[0] == 'addon' and c[1] == addon)), 0)
    i = DIALOG.select('Service de streaming', [c[2] for c in choices], preselect=pre)
    if i < 0:
        return
    kind, value, label = choices[i]
    for key in ('Nickel_Streaming_App', 'Nickel_Streaming_Addon', 'Nickel_Streaming_Name'):
        xbmc.executebuiltin(f'Skin.Reset({key})')
    if kind == 'app':
        xbmc.executebuiltin(f'Skin.SetString(Nickel_Streaming_App,{value})')
        xbmc.executebuiltin(f"Skin.SetString(Nickel_Streaming_Name,{NICKEL_APPS[value]['name']})")
    elif kind == 'addon':
        xbmc.executebuiltin(f'Skin.SetString(Nickel_Streaming_Addon,{value})')
        xbmc.executebuiltin(f'Skin.SetString(Nickel_Streaming_Name,{label.replace(",", " ")})')
    xbmc.sleep(100)
    nickel_settings_values()


# --- Nickel : applications lancées depuis le menu (entrée « Streaming ») ------------------------------------------
# Liste fermée : le skin ne passe qu'une clé, jamais une commande. Les applications s'ouvrent par-dessus Kodi
# (fenêtre au premier plan) ; en les quittant on retrouve Kodi dessous.
NICKEL_APPS = {
    # Les applications s'ouvrent par leur entrée de bureau (fichier .desktop), comme depuis Bigscreen :
    # kstart --application <entrée>.
    # YouTube : l'application « YouTube » de la session TV (youtube-tv.desktop, interface TV de YouTube ;
    # entrée de bureau installée avec la session TV, hors de ce dépôt)
    'youtube-tv': {'name': 'YouTube', 'desktop': 'youtube-tv', 'streaming': False},
    # Web : le navigateur choisi dans Paramètres → Navigateur web (Firefox par défaut)
    'web': {'name': 'Web', 'desktop': '', 'streaming': False},
    # TF1+ : le site TF1+ dans ce navigateur (le replay TF1+ de Catch-up TV & More est refusé par TF1 ; le site, lui,
    # garde la connexion au compte)
    'tf1plus': {'name': 'TF1+', 'desktop': '', 'url': 'https://www.tf1.fr/', 'kiosk': 'nickel-tf1plus',
                'streaming': False},
}
# navigateurs reconnus (entrée de bureau -> nom) ; seuls ceux installés sont proposés
NICKEL_BROWSERS = [
    ('org.mozilla.firefox', 'Firefox'), ('firefox', 'Firefox'),
    # Chromium de la session TV (entrée du compte tv, posée par la configuration de la machine) : plein écran et navigation aux flèches
    # entre les liens (--enable-spatial-navigation), pilotable à la télécommande ; préféré à l'entrée du paquet
    ('chromium-tv', 'Chromium'), ('org.chromium.Chromium', 'Chromium'), ('chromium-browser', 'Chromium'), ('google-chrome', 'Google Chrome'), ('com.google.Chrome', 'Google Chrome'),
    ('com.brave.Browser', 'Brave'), ('brave-browser', 'Brave'), ('com.vivaldi.Vivaldi', 'Vivaldi'),
    ('org.kde.falkon', 'Falkon'), ('org.gnome.Epiphany', 'GNOME Web'), ('org.kde.angelfish', 'Angelfish'),
    ('com.microsoft.Edge', 'Microsoft Edge'),
]
NICKEL_DESKTOP_DIRS = ['~/.local/share/applications', '~/.local/share/flatpak/exports/share/applications',
                       '/var/lib/flatpak/exports/share/applications', '/usr/share/applications',
                       '/usr/local/share/applications']


def _nickel_installed_browsers():
    import os
    seen, out = set(), []
    for desktop, name in NICKEL_BROWSERS:
        if any(os.path.exists(os.path.join(os.path.expanduser(d), desktop + '.desktop')) for d in NICKEL_DESKTOP_DIRS):
            if name not in seen:
                seen.add(name)
                out.append((desktop, name))
    return out


def _nickel_browser():
    """(entrée de bureau, nom) du navigateur choisi, sinon le premier installé (Firefox)."""
    chosen = infolabel('Skin.String(Nickel_Web_Browser)')
    installed = _nickel_installed_browsers()
    for desktop, name in installed:
        if desktop == chosen:
            return desktop, name
    return installed[0] if installed else ('org.mozilla.firefox', 'Firefox')


def nickel_pick_browser(**kwargs):
    if xbmc.getCondVisibility('System.Platform.Android'):
        from resources.lib.script.nickel_menu import pick_app
        pick_app('web')
        nickel_settings_values()
        return
    installed = _nickel_installed_browsers()
    if not installed:
        DIALOG.notification('Web', 'Aucun navigateur installé')
        return
    current = _nickel_browser()[0]
    pre = next((k for k, (d, _) in enumerate(installed) if d == current), 0)
    i = DIALOG.select('Navigateur web', [n for _, n in installed], preselect=pre)
    if i >= 0:
        xbmc.executebuiltin(f'Skin.SetString(Nickel_Web_Browser,{installed[i][0]})')
        xbmc.sleep(100)
    nickel_settings_values()
NICKEL_APP_ALIASES = {}


def nickel_launch_app(app='', **kwargs):
    import glob
    import os
    import subprocess
    import xbmcvfs
    entry = NICKEL_APPS.get(NICKEL_APP_ALIASES.get(app, app))
    if not entry:
        DIALOG.notification('Streaming', 'Aucune application choisie (Paramètres → Streaming)')
        return
    if entry.get('kiosk'):
        _nickel_launch_kiosk(entry)
        return
    desktop = entry['desktop'] or (_nickel_browser()[0] if app == 'web' else '')
    dirs = [os.path.expanduser('~/.local/share/applications'), '/var/lib/flatpak/exports/share/applications',
            '/usr/share/applications', '/usr/local/share/applications']
    if not any(glob.glob(os.path.join(d, desktop + '.desktop')) for d in dirs):
        DIALOG.notification(entry['name'], "Application absente de la session TV", time=6000)
        return
    cmd = ['kstart', '--application', desktop]
    log(f"Nickel : lancement de {entry['name']} : {' '.join(cmd)}", force=True)
    # kstart rend la main dès l'application lancée ; sa sortie va dans special://temp/nickel-app.log
    with open(xbmcvfs.translatePath('special://temp/nickel-app.log'), 'ab') as logf:
        logf.write(f"\n=== {entry['name']} : {' '.join(cmd)}\n".encode())
        logf.flush()
        try:
            subprocess.run(cmd, stdout=logf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log(f"Nickel : échec du lancement de {entry['name']} : {exc}", force=True)
            DIALOG.notification(entry['name'], "Lancement impossible", time=6000)

def _nickel_launch_kiosk(entry):
    """Site web en plein écran, comme YouTube : Firefox en mode kiosque avec un profil dédié
    (~/.local/share/<kiosk>/profile, qui garde la connexion au compte, session restaurée à chaque démarrage). Déjà ouvert : sa fenêtre est ramenée au
    premier plan par le lanceur de la session TV (/usr/local/libexec/hs-tv-lancer) au lieu d'en ouvrir une seconde.
    Firefox n'est pas attendu (il tourne tant que la page est ouverte)."""
    import os
    import subprocess
    import xbmcvfs
    profile = os.path.expanduser(f"~/.local/share/{entry['kiosk']}/profile")
    os.makedirs(profile, mode=0o700, exist_ok=True)
    # rester connecté : la session (onglets et cookies de session, où le site garde souvent la connexion) est
    # toujours restaurée, même après un arrêt brutal ; la page d'accueil n'est ouverte que la première fois
    prefs = {
        'browser.startup.page': 3,
        'browser.startup.homepage': entry['url'],
        'browser.sessionstore.resume_from_crash': True,
        'browser.sessionstore.max_resumed_crashes': -1,
        'privacy.clearOnShutdown.cookies': False,
        'privacy.clearOnShutdown_v2.cookiesAndStorage': False,
        'privacy.sanitize.sanitizeOnShutdown': False,
        'network.cookie.lifetimePolicy': 0,
        'browser.shell.checkDefaultBrowser': False,
        'browser.aboutwelcome.enabled': False,
        'datareporting.policy.dataSubmissionEnabled': False,
        'toolkit.telemetry.enabled': False,
        'media.ffmpeg.vaapi.enabled': True,
        'media.autoplay.default': 0,
        'full-screen-api.warning.timeout': 0,
    }
    with open(os.path.join(profile, 'user.js'), 'w') as f:
        f.write(f"// Profil « {entry['name']} » (skin Nickel, script.nickel.helper)\n")
        for key, value in prefs.items():
            value = 'true' if value is True else 'false' if value is False else \
                str(value) if isinstance(value, int) else f'"{value}"'
            f.write(f'user_pref("{key}", {value});\n')
    # sans adresse en argument : Firefox restaure la session (ou ouvre la page d'accueil la première fois) ;
    # une adresse ajouterait un onglet à chaque démarrage
    cmd = ['firefox', '--kiosk', '--no-remote', '--profile', profile]
    lancer = '/usr/local/libexec/hs-tv-lancer'
    if os.access(lancer, os.X_OK):
        cmd = [lancer, 'firefox', profile, '--'] + cmd
    log(f"Nickel : lancement de {entry['name']} : {' '.join(cmd)}", force=True)
    try:
        with open(xbmcvfs.translatePath('special://temp/nickel-app.log'), 'ab') as logf:
            logf.write(f"\n=== {entry['name']} : {' '.join(cmd)}\n".encode())
            logf.flush()
            subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True)
    except OSError as exc:
        log(f"Nickel : échec du lancement de {entry['name']} : {exc}", force=True)
        DIALOG.notification(entry['name'], "Lancement impossible", time=6000)


# Souris (air mouse) : pointer (défaut), move (comportement de Kodi), off (désactivée)
NICKEL_MOUSE_MODES = [('point', 'Pointer sans faire défiler'), ('move', "Bouger l'interface (comme Kodi)"),
                      ('off', 'Désactivée')]


def _nickel_mouse_mode():
    enabled = json_call('Settings.GetSettingValue', params={'setting': 'input.enablemouse'},
                        parent='nickel_mouse').get('result', {}).get('value', True)
    mode = 'off' if not enabled else (infolabel('Skin.String(Nickel_Mouse_Mode)') or 'point')
    return next((m for m in NICKEL_MOUSE_MODES if m[0] == mode), NICKEL_MOUSE_MODES[0])


def nickel_pick_mouse(**kwargs):
    current = _nickel_mouse_mode()[0]
    pre = next((k for k, (m, _) in enumerate(NICKEL_MOUSE_MODES) if m == current), 0)
    i = DIALOG.select('Souris (air mouse)', [l for _, l in NICKEL_MOUSE_MODES], preselect=pre)
    if i < 0 or NICKEL_MOUSE_MODES[i][0] == current:
        return
    mode = NICKEL_MOUSE_MODES[i][0]
    json_call('Settings.SetSettingValue', params={'setting': 'input.enablemouse', 'value': mode != 'off'},
              parent='nickel_pick_mouse')
    if mode == 'move':
        xbmc.executebuiltin('Skin.SetString(Nickel_Mouse_Mode,move)')
    else:
        xbmc.executebuiltin('Skin.Reset(Nickel_Mouse_Mode)')
    xbmc.sleep(200)
    nickel_settings_values()
    # les modes s'appliquent par des includes conditionnels, lus au chargement du skin
    xbmc.executebuiltin('Dialog.Close(all,true)')
    xbmc.executebuiltin('ReloadSkin()')


# --- Nickel : logos de chaînes lisibles sur fond sombre ----------------------------------------------------------------
# Les logos à fond transparent dont le texte ou les chiffres sont noirs (France 2 à 5, franceinfo, KTO…) disparaissent
# sur le fond sombre. Kodi ne sait pas recolorer une image : le helper en fait une copie où le noir et les couleurs très
# sombres passent en blanc, dans addon_data/script.nickel.helper/logos/<nom de la chaîne>.png. Le skin la pose
# par-dessus le logo d'origine (même forme, mêmes transparences) ; sans copie (logo déjà lisible, ou plaque sombre
# avec texte blanc comme LCP ou CNews), rien ne se charge et le logo d'origine reste seul.
import os  # Nickel
import xbmcvfs  # Nickel
# PIL n'est importé que dans les fonctions qui traitent une image : chaque RunScript charge ce module dans un
# nouvel interpréteur de Kodi, qui garde une partie de ce qu'il a chargé.

NICKEL_LOGO_WHITE = (235, 237, 238)


def _nickel_logo_whiten(image):
    from PIL import Image
    image = image.convert('RGBA')
    image.thumbnail((512, 512))                            # un tuple Python par pixel ensuite : logo réduit d'abord
    px = list(image.getdata())
    opaque = [p for p in px if p[3] > 40]
    if not opaque or sum(1 for p in px if p[3] < 200) / len(px) < 0.25:
        return None                                        # pas de transparence : logo sur son propre fond

    def dark(r, g, b):                                     # noir, gris foncé, ou couleur très sombre (bleu nuit)
        m = max(r, g, b)
        return m < 90 or (m < 125 and m - min(r, g, b) < 50)
    if sum(1 for r, g, b, a in opaque if dark(r, g, b)) / len(opaque) < 0.15:
        return None                                        # déjà lisible sur fond sombre
    if sum(1 for r, g, b, a in opaque if a > 200 and min(r, g, b) > 200) / len(opaque) > 0.04:
        return None                                        # texte blanc sur plaque sombre : déjà lisible
    out = Image.new('RGBA', image.size)
    out.putdata([NICKEL_LOGO_WHITE + (a,) if a and dark(r, g, b) else (r, g, b, a) for r, g, b, a in px])
    return out


def nickel_tv_logos(**kwargs):
    import io
    import json as _json
    import urllib.request
    from PIL import Image
    home = xbmcgui.Window(10000)
    if home.getProperty('nickel_logos_running'):
        return
    home.setProperty('nickel_logos_running', '1')
    try:
        folder = xbmcvfs.translatePath('special://profile/addon_data/script.nickel.helper/logos/')
        os.makedirs(folder, exist_ok=True)
        index_path = os.path.join(folder, 'index.json')    # nom de chaîne -> adresse du logo déjà examinée
        try:
            with open(index_path) as f:
                index = _json.load(f)
        except (OSError, ValueError):
            index = {}
        channels = []
        for group in ('alltv', 'allradio'):
            result = json_call('PVR.GetChannels', params={'channelgroupid': group}, properties=['icon'],
                               parent='nickel_tv_logos').get('result', {})
            channels += result.get('channels', [])
        changed = False
        monitor = xbmc.Monitor()
        for ch in channels:
            if monitor.abortRequested():
                break
            name, url = ch.get('label', ''), ch.get('icon', '')
            if not name or '/' in name or not url.startswith('http') or index.get(name) == url:
                continue
            target = os.path.join(folder, name + '.png')
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Kodi Nickel)'})
                with urllib.request.urlopen(req, timeout=3) as r:
                    white = _nickel_logo_whiten(Image.open(io.BytesIO(r.read())))
            except Exception as e:
                xbmc.log(f'[script.nickel.helper] logo {name} : {e}', xbmc.LOGWARNING)
                continue
            if white:
                white.save(target)
            elif os.path.exists(target):
                os.remove(target)
            index[name] = url
            changed = True
        if changed:
            with open(index_path, 'w') as f:
                _json.dump(index, f)
    finally:
        home.clearProperty('nickel_logos_running')


# --- Nickel : titre de l'onglet -> type : Films / Séries / Streaming / Tout (maquette v3 20) -----------------------
# Films comprend les documentaires : « Documentaires » est un genre (menu Genres), plus un type.
# genre « Documentaires » : ce que Jellyfin range en Documentaires (étiquette) ou dont la fiche porte le genre
# Documentaire, en films comme en séries
NICKEL_DOCUS_PATH = ('videodb://movies/titles/?xsp=%7B%22rules%22%3A%7B%22or%22%3A%5B%7B%22field%22%3A%22tag%22%2C'
                     '%22operator%22%3A%22is%22%2C%22value%22%3A%5B%22Documentaires%22%5D%7D%2C%7B%22field%22%3A'
                     '%22genre%22%2C%22operator%22%3A%22contains%22%2C%22value%22%3A%5B%22Documentaire%22%2C'
                     '%22Documentary%22%5D%7D%5D%7D%2C%22type%22%3A%22movies%22%7D')
NICKEL_TV_DOCUS_PATH = ('videodb://tvshows/titles/?xsp=%7B%22rules%22%3A%7B%22or%22%3A%5B%7B%22field%22%3A%22tag%22%2C'
                        '%22operator%22%3A%22is%22%2C%22value%22%3A%5B%22Documentaires%22%5D%7D%2C%7B%22field%22%3A'
                        '%22genre%22%2C%22operator%22%3A%22contains%22%2C%22value%22%3A%5B%22Documentaire%22%2C'
                        '%22Documentary%22%5D%7D%5D%7D%2C%22type%22%3A%22tvshows%22%7D')
NICKEL_DOCUS_MARK = '%22is%22%2C%22value%22%3A%5B%22Documentaires'
NICKEL_SECTIONS = [
    ('Films', 'videodb://movies/titles/'),
    ('Séries', 'videodb://tvshows/titles/'),
    ('Streaming', 'plugin://script.nickel.helper/?nickel=stream'),
    ('Tout', 'plugin://script.nickel.helper/?nickel=all'),
]
NICKEL_BASE = {'movie': 'videodb://movies/titles/', 'tvshow': 'videodb://tvshows/titles/', 'docu': NICKEL_DOCUS_PATH,
               'tvdocu': NICKEL_TV_DOCUS_PATH, 'all': 'plugin://script.nickel.helper/?nickel=all',
               'streaming': 'plugin://script.nickel.helper/?nickel=stream'}


def _nickel_kind(path=None):
    """Type de l'onglet ouvert : movie, docu (Films, genre Documentaires), tvshow, all (Tout), streaming."""
    path = infolabel('Container.FolderPath') if path is None else path
    if path.startswith('plugin://script.nickel.helper/?nickel=stream'):
        return 'streaming'
    if path.startswith('plugin://script.nickel.helper/?nickel=all'):
        return 'all'
    if path.startswith('plugin://script.nickel.helper/?nickel=list'):
        for t in ('tvshow', 'docu', 'all', 'streaming'):
            if f'type={t}' in path:
                return t
        return 'movie'
    if condition('Container.Content(tvshows)') or path.startswith('videodb://inprogresstvshows'):
        return 'tvdocu' if NICKEL_DOCUS_MARK in path else 'tvshow'
    return 'docu' if NICKEL_DOCUS_MARK in path else 'movie'


def _nickel_update(target):
    """Applique un filtre (genre, vus, tri de Streaming) : depuis la liste sans filtre, le premier filtre s'empile
    (Retour y revient), les suivants remplacent le filtre courant (Retour ne repasse pas par chacun)."""
    current = infolabel('Container.FolderPath')
    unfiltered = current in (NICKEL_BASE['movie'], NICKEL_BASE['tvshow'], NICKEL_BASE['all'], NICKEL_BASE['streaming'])
    xbmc.executebuiltin(f'Container.Update({target})' if unfiltered and target != current
                        else f'Container.Update({target},replace)')


def nickel_pick_section(**kwargs):
    """Titre de l'onglet : Films / Séries / Streaming / Tout. Même écran, la liste est remplacée (Retour ne repasse
    pas par l'ancien type)."""
    kind = _nickel_kind()
    current = {'movie': 0, 'docu': 0, 'tvshow': 1, 'tvdocu': 1, 'streaming': 2, 'all': 3}[kind]
    i = _nickel_dropdown(4499, [(name, '') for name, _ in NICKEL_SECTIONS], current, style='section')
    if i < 0 or i == current:
        return
    xbmc.executebuiltin(f'Container.Update({NICKEL_SECTIONS[i][1]},replace)')


# --- Nickel : filtre « vus » de l'en-tête (Films, Séries, Docus) -> menu de choix --------------------------------------
NICKEL_IN_PROGRESS = {
    'movie': 'videodb://movies/titles/?xsp=%7B%22rules%22%3A%7B%22and%22%3A%5B%7B%22field%22%3A%22inprogress%22%2C'
             '%22operator%22%3A%22true%22%2C%22value%22%3A%5B%5D%7D%5D%7D%2C%22type%22%3A%22movies%22%7D',
    'all': 'plugin://script.nickel.helper/?nickel=all&seen=progress',
    'docu': 'videodb://movies/titles/?xsp=%7B%22rules%22%3A%7B%22and%22%3A%5B%7B%22field%22%3A%22tag%22%2C%22operator'
            '%22%3A%22is%22%2C%22value%22%3A%5B%22Documentaires%22%5D%7D%2C%7B%22field%22%3A%22inprogress%22%2C'
            '%22operator%22%3A%22true%22%2C%22value%22%3A%5B%5D%7D%5D%7D%2C%22type%22%3A%22movies%22%7D',
    'tvshow': 'videodb://inprogresstvshows/',
    'tvdocu': 'videodb://inprogresstvshows/',
}
NICKEL_SEEN_ICONS = ['nickel/sep/flat_dot_normal_l.png', 'nickel/icons/osd_unwatched_bold.png',
                     'nickel/icons/osd_watched_progress_bold.png', 'nickel/icons/osd_watched_all_bold.png']


def nickel_pick_seen(**kwargs):
    """Tous / Non vus / En cours / Déjà vus / À voir / Favoris. « Non vus » et « Déjà vus » passent par le mode vus de
    Kodi (bouton 10 : tous -> non vus -> vus), « En cours » par la liste des titres en cours, « À voir » (Plus tard) et
    « Favoris » par les listes du helper."""
    path = infolabel('Container.FolderPath')
    helper_list = path.startswith('plugin://script.nickel.helper/?nickel=list')
    kind = _nickel_kind(path)
    labels = (['Toutes', 'Non vues', 'En cours', 'Déjà vues'] if kind in ('tvshow', 'tvdocu') else
              ['Tous', 'Non vus', 'En cours', 'Déjà vus']) + ['À voir', 'Favoris']
    icons = NICKEL_SEEN_ICONS + ['nickel/icons/osd_bookmark_bold.png', 'nickel/icons/osd_star_bold.png']
    progress = 'inprogress' in path or 'seen=progress' in path
    mode_label = infolabel('Control.GetLabel(10)')
    mode = 1 if mode_label == xbmc.getLocalizedString(16101) else 2 if mode_label == xbmc.getLocalizedString(16102) else 0
    if helper_list:
        current = 4 if 'kind=later' in path else 5
    elif kind in ('all', 'streaming'):
        current = 1 if 'seen=unwatched' in path else 2 if 'seen=progress' in path else 3 if 'seen=watched' in path else 0
    else:
        current = 2 if progress else {0: 0, 1: 1, 2: 3}[mode]
    # « En cours » n'est plus proposé (c'est la rangée Reprendre de l'accès rapide) : menu sans lui, indices d'origine
    shown = [0, 1, 3, 4, 5]
    pick = _nickel_dropdown(4501, [(labels[k], icons[k]) for k in shown], shown.index(current) if current in shown else 0)
    i = shown[pick] if pick >= 0 else -1
    if i < 0 or i == current:
        return
    if kind in ('all', 'streaming') and i < 4:
        from urllib.parse import parse_qs, quote
        query = parse_qs(path.partition('?')[2])
        target = NICKEL_BASE[kind] + {0: '', 1: '&seen=unwatched', 2: '&seen=progress', 3: '&seen=watched'}[i]
        for k in ('genre', 'sort'):
            value = (query.get(k) or [''])[0]
            target += f'&{k}={quote(value, safe="")}' if value else ''
        _nickel_update(target)
        return
    if i in (4, 5):
        listing = 'later' if i == 4 else 'fav'
        list_type = {'tvdocu': 'tvshow'}.get(kind, kind)
        _nickel_update(f'plugin://script.nickel.helper/?nickel=list&kind={listing}&type={list_type}')
        return
    if i == 2:
        _nickel_update(NICKEL_IN_PROGRESS[kind])
        xbmc.sleep(400)
        target_mode = 0
    else:
        if progress or helper_list:
            _nickel_update(NICKEL_BASE[kind])
            xbmc.sleep(400)
            mode_label = infolabel('Control.GetLabel(10)')
            mode = 1 if mode_label == xbmc.getLocalizedString(16101) else 2 if mode_label == xbmc.getLocalizedString(16102) else 0
        target_mode = {0: 0, 1: 1, 3: 2}[i]
    xbmc.sleep(250)                                        # le menu déroulé finit de se fermer
    for _ in range((target_mode - mode) % 3):              # mode vus de Kodi : tous -> non vus -> vus -> tous
        xbmc.executebuiltin('SendClick(10025,10)')         # fenêtre Vidéos nommée : pas le menu qui se ferme
        xbmc.sleep(200)
    # tri : dernière lecture (récente d'abord) pour « en cours » et « déjà vus » ; retour au titre seulement si c'est
    # ce tri-là qui était en place (le tri choisi par l'utilisateur est gardé sinon)
    if i in (2, 3):
        xbmc.executebuiltin('Container.SetSortMethod(41)')  # 41 : dernière lecture
        xbmc.executebuiltin('Container.SetSortDirection(descending)')
    elif infolabel('Container.SortMethod') == 'Dernière lecture':
        xbmc.executebuiltin('Container.SetSortMethod(29)')  # 29 : titre
        xbmc.executebuiltin('Container.SetSortDirection(ascending)')


# --- Nickel : fond flouté des menus de choix ---------------------------------------------------------------------------
# Kodi ne floute pas l'écran en direct : juste avant d'ouvrir un menu, l'écran est capturé (TakeScreenshot), réduit et
# flouté ; le menu (DialogSelect.xml) l'affiche assombri sous la liste (propriété nickel_blur).
def nickel_source_background(**kwargs):
    """Floute uniquement l'image de la fiche en dehors du chemin critique de la lecture."""
    import hashlib
    import tempfile
    from pathlib import Path
    from urllib.parse import quote
    from PIL import Image, ImageFilter, ImageOps

    home = xbmcgui.Window(10000)
    source = home.getProperty('nickel_source_art')
    if not source:
        return
    folder = Path(xbmcvfs.translatePath('special://temp/nickel-source-art/'))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (hashlib.sha256(source.encode()).hexdigest() + '.jpg')
        if not target.is_file():
            # image:// laisse Kodi résoudre les illustrations locales, distantes ou déjà en cache.
            uri = source if source.startswith('image://') else f'image://{quote(source, safe="")}/'
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                original = Path(temp) / 'original'
                if not xbmcvfs.copy(uri, str(original)):
                    return
                with Image.open(original) as image:
                    image.draft('RGB', (960, 540))
                    image = ImageOps.fit(image.convert('RGB'), (480, 270))
                    blurred = image.filter(ImageFilter.GaussianBlur(7))
                    result = Path(temp) / 'blur.jpg'
                    blurred.save(result, quality=86)
                    result.replace(target)
        if home.getProperty('nickel_source_art') == source:
            target.touch()
            home.setProperty('nickel_source_blur', str(target))
            for old in sorted(folder.glob('*.jpg'), key=lambda f: f.stat().st_mtime, reverse=True)[8:]:
                old.unlink(missing_ok=True)
    except (OSError, ValueError, RuntimeError) as error:
        xbmc.log(f'[script.nickel.helper] fond de la source : {type(error).__name__}', xbmc.LOGWARNING)


# (id Kodi de Container.SetSortMethod, libellé, icône, décroissant)
NICKEL_SORTS = [
    (29, 'Titre', 'nickel/sep/flat_dot_normal_l.png', False),
    (40, "Date d'ajout", 'nickel/icons/osd_calendar_bold.png', True),
    (41, 'Dernière lecture', 'nickel/icons/osd_restart_bold.png', True),
    (16, 'Année', 'nickel/icons/osd_calendar_bold.png', True),
    (17, 'Note', 'nickel/icons/osd_star_bold.png', True),
    (9, 'Durée', 'nickel/icons/osd_clock_bold.png', True),
]


NICKEL_STREAM_SORTS = [('', 'Popularité', 'nickel/sep/flat_dot_normal_l.png'),
                       ('rating', 'Note', 'nickel/icons/osd_star_bold.png'),
                       ('date', 'Date de sortie', 'nickel/icons/osd_calendar_bold.png')]


def _nickel_sort_stream(path):
    """Streaming : le tri se fait chez TMDb (popularité, note, date de sortie) : paramètre de la liste."""
    from urllib.parse import parse_qs
    cur = (parse_qs(path.partition('?')[2]).get('sort') or [''])[0]
    current = next((n for n, t in enumerate(NICKEL_STREAM_SORTS) if t[0] == cur), 0)
    i = _nickel_dropdown(4503, [(f'Trier : {t[1]}', t[2]) for t in NICKEL_STREAM_SORTS], current)
    if i < 0 or i == current:
        return
    _nickel_update(_nickel_stream_target(path, sort=NICKEL_STREAM_SORTS[i][0]))


def nickel_sort_menu(**kwargs):
    """« Trier » : menu déroulé sous l'entrée (tris utiles de la bibliothèque, chacun dans son sens naturel)."""
    path = infolabel('Container.FolderPath')
    if _nickel_kind(path) == 'streaming':
        return _nickel_sort_stream(path)
    sorts = [t for t in NICKEL_SORTS if not (t[0] == 9 and condition('Container.Content(tvshows)'))]
    method = infolabel('Container.SortMethod')
    current = next((n for n, t in enumerate(sorts) if t[1] == method), 0)
    i = _nickel_dropdown(4503, [(f'Trier : {t[1]}', t[2]) for t in sorts], current)
    if i < 0:
        return
    sid, _, _, descending = sorts[i]
    if i != current:
        xbmc.executebuiltin(f'Container.SetSortMethod({sid})')
        xbmc.sleep(150)
    # Kodi 22 : Container.SetSortDirection(ascending|descending) (Container.SortDirection ne bascule plus rien)
    xbmc.executebuiltin(f"Container.SetSortDirection({'descending' if descending else 'ascending'})")


# Genres : icône d'après le nom (même table que la variable Nickel_Sep_Genre du skin), point sinon
NICKEL_GENRE_ICONS = [
    ('Science', 'scifi'), ('Sci-Fi', 'scifi'), ('Action', 'action'), ('Aventure', 'adventure'), ('Adventure', 'adventure'),
    ('Animation', 'kids'), ('Enfant', 'kids'), ('Kids', 'kids'), ('Jeunesse', 'kids'), ('Comédie', 'comedy'),
    ('Comedy', 'comedy'), ('Crime', 'crime'), ('Policier', 'crime'), ('Documentaire', 'documentary'),
    ('Docu', 'documentary'), ('Drame', 'drama'), ('Drama', 'drama'), ('Famil', 'family'), ('Fantastique', 'fantasy'),
    ('Fantasy', 'fantasy'), ('Guerre', 'war'), ('War', 'war'), ('Histoire', 'history'), ('History', 'history'),
    ('Horreur', 'horror'), ('Horror', 'horror'), ('Musique', 'arts'), ('Music', 'arts'), ('Mystère', 'mystery'),
    ('Mystery', 'mystery'), ('Romance', 'romance'), ('Téléfilm', 'channels'), ('Thriller', 'thriller'),
    ('Western', 'western'), ('News', 'news'), ('Info', 'news'), ('Reality', 'entertainment'),
    ('Talk', 'entertainment'), ('Soap', 'series'),
]
NICKEL_DOT = 'nickel/sep/flat_dot_normal_l.png'


def _nickel_genre_icon(name):
    for key, icon in NICKEL_GENRE_ICONS:
        if key in name:
            return f'nickel/genres/{icon}_bold.png'
    return NICKEL_DOT


def _nickel_rpc(method, **params):
    import json as _j
    out = _j.loads(xbmc.executeJSONRPC(_j.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})))
    return out.get('result') or {}


def _nickel_stream_target(path, **changes):
    """Chemin de Streaming avec les filtres actuels (genre, tri, vus), modifiés par changes (valeur vide = retiré)."""
    from urllib.parse import parse_qs, quote
    query = {k: v[0] for k, v in parse_qs(path.partition('?')[2]).items() if k in ('genre', 'sort', 'seen')}
    query.update(changes)
    return NICKEL_BASE['streaming'] + ''.join(f'&{k}={quote(v, safe="")}' for k, v in query.items() if v)


def _nickel_pick_genre_stream(path):
    """Genres de Streaming : ceux de TMDb (films, et séries sans équivalent) ; « Documentaire » s'affiche
    « Documentaires » comme ailleurs."""
    from urllib.parse import parse_qs
    from resources.lib.plugin.nickel_stream import genre_names
    names = genre_names()
    shown = ['Documentaires' if n == 'Documentaire' else n for n in names]
    cur = (parse_qs(path.partition('?')[2]).get('genre') or [''])[0]
    current = names.index(cur) + 1 if cur in names else 0
    entries = [('Tous', NICKEL_DOT)] + [(g, _nickel_genre_icon(g)) for g in shown]
    i = _nickel_dropdown(4502, entries, current)
    if i < 0 or i == current:
        return
    _nickel_update(_nickel_stream_target(path, genre=names[i - 1] if i else ''))


def _nickel_pick_genre_all(path):
    """Genres de « Tout » : ceux des films et des séries réunis ; la liste du helper filtre (genre=NOM ou docu)."""
    from urllib.parse import parse_qs, quote
    titles = (_nickel_rpc('VideoLibrary.GetMovies', properties=['genre']).get('movies') or []) + \
             (_nickel_rpc('VideoLibrary.GetTVShows', properties=['genre']).get('tvshows') or [])
    genres = {g for t in titles for g in t.get('genre') or []
              if not g.startswith('Documentaire') and not g.startswith('Documentary')}
    names = sorted(genres | {'Documentaires'}, key=lambda g: g.lower())
    query = parse_qs(path.partition('?')[2])
    cur = (query.get('genre') or [''])[0]
    cur = 'Documentaires' if cur == 'docu' else cur
    current = names.index(cur) + 1 if cur in names else 0
    entries = [('Tous', NICKEL_DOT)] + [(g, _nickel_genre_icon(g)) for g in names]
    i = _nickel_dropdown(4502, entries, current)
    if i < 0 or i == current:
        return
    target = NICKEL_BASE['all']
    if i:
        target += '&genre=' + ('docu' if names[i - 1] == 'Documentaires' else quote(names[i - 1], safe=''))
    _nickel_update(target)


def nickel_pick_genre(**kwargs):
    """« Genres » : Tous + les genres présents dans l'onglet, déroulés sous l'entrée. Films : « Documentaires » est un
    genre (les films que Jellyfin range en Documentaires, étiquette posée par son add-on) ; il remplace le genre
    « Documentaire » des fiches. Le choix remplace la liste (pas d'étape en plus pour Retour)."""
    import re
    path = infolabel('Container.FolderPath')
    kind = _nickel_kind(path)
    if kind == 'all':
        return _nickel_pick_genre_all(path)
    if kind == 'streaming':
        return _nickel_pick_genre_stream(path)
    shows = kind in ('tvshow', 'tvdocu')
    if shows:
        base = NICKEL_BASE['tvshow']
        titles = _nickel_rpc('VideoLibrary.GetTVShows', properties=['genre']).get('tvshows') or []
        ids = {g['label']: g['genreid'] for g in _nickel_rpc('VideoLibrary.GetGenres', type='tvshow').get('genres') or []}
    else:
        base = NICKEL_BASE['movie']
        titles = _nickel_rpc('VideoLibrary.GetMovies', properties=['genre']).get('movies') or []
        ids = {g['label']: g['genreid'] for g in _nickel_rpc('VideoLibrary.GetGenres', type='movie').get('genres') or []}
    counts = {}
    for t in titles:
        for g in t.get('genre') or []:
            counts[g] = counts.get(g, 0) + 1
    genres = [g for g in counts if g in ids and not g.startswith('Documentaire') and not g.startswith('Documentary')]
    names = sorted(genres + ['Documentaires'], key=lambda g: g.lower())
    m = re.search(r'/genres/(\d+)/', path)
    current_id = int(m.group(1)) if m else None
    if kind in ('docu', 'tvdocu'):
        current = names.index('Documentaires') + 1
    else:
        current = next((n + 1 for n, g in enumerate(names) if g in ids and ids[g] == current_id), 0)
    entries = [('Tous', NICKEL_DOT)] + [(g, _nickel_genre_icon(g)) for g in names]
    i = _nickel_dropdown(4502, entries, current)
    if i < 0 or i == current:
        return
    if i == 0:
        target = base
    elif names[i - 1] == 'Documentaires':
        target = NICKEL_TV_DOCUS_PATH if shows else NICKEL_DOCUS_PATH
    else:
        target = base.replace('/titles/', '/genres/') + f'{ids[names[i - 1]]}/'
    _nickel_update(target)


# --- Nickel : entrées du menu principal configurables (maquette v3 21) : resources/lib/script/nickel_menu.py ---------
from resources.lib.script.nickel_menu import (nickel_add_addon, nickel_app_remove, nickel_apps_refresh, nickel_menu, nickel_replay_forget, nickel_menu_config,  # noqa: E402,F401
                                              nickel_menu_details, nickel_pick_screensaver, nickel_replay,
                                              nickel_screensaver, saver_label)
# --- Nickel : options de l'interface des catégories : resources/lib/script/nickel_browse.py ------------------------
from resources.lib.script.nickel_browse import (nickel_browse_genre, nickel_browse_reset,  # noqa: E402,F401
                                                nickel_browse_search, nickel_browse_section, nickel_browse_seen, nickel_browse_sort)


def nickel_kb_clear(**kwargs):
    """Clavier virtuel de Kodi : bouton Effacer, vide le texte saisi (le texte du clavier est remplacé par un texte vide,
    comme le fait la saisie à distance de Kodi)."""
    import json
    xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Input.SendText',
                                    'params': {'text': '', 'done': False}}))



# --- Nickel : modules par thème (7 décembre 2026). Les actions publiques sont réexportées : script.py les cherche ici
# (RunScript(script.nickel.helper,action=…)).
from resources.lib.script.nickel_dropdown import _nickel_dropdown  # noqa: E402
from resources.lib.script.nickel_mylist import (  # noqa: E402,F401
    nickel_list_state, nickel_toggle_favourite, nickel_toggle_later)
from resources.lib.script.nickel_info import (  # noqa: E402,F401
    nickel_episode_availability, nickel_info_details, nickel_info_open, nickel_info_return, nickel_movie_availability,
    nickel_movie_sources, nickel_next_episode, nickel_resume_position, nickel_series_episodes, nickel_show_resume,
    nickel_stream_genres, nickel_stream_page, nickel_toggle_watched)
