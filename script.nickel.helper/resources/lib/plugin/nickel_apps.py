# Nickel : page Apps (Custom_1192_Nickel_Apps.xml) : extensions vidéo installées, par ordre alphabétique, puis
# « Ajouter une extension » en dernier.
#
#   plugin://script.nickel.helper/?nickel=apps[&r=N]   liste (r : change après une installation ou une suppression,
#                                                      pour que la page recharge la liste)
#
# Chaque élément porte : addonid, kind (plugin : s'ouvre dans la fenêtre Vidéos ; script : lancé ; add : ajouter),
# settings (true si l'extension a des réglages). La page décide de l'action (ouvrir, régler, supprimer).

import json

import xbmc
import xbmcgui
import xbmcplugin

HIDDEN = {'script.nickel.helper', 'script.nickel.dev'}     # rouages de Nickel, pas des applications


def _rpc(method, **params):
    out = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    return out.get('result') or {}


def apps():
    found = {}
    # (enabled=True dans la requête la fait échouer : le filtre est fait ici)
    for a in _rpc('Addons.GetAddons', type='xbmc.addon.video',
                  properties=['name', 'thumbnail', 'fanart', 'summary', 'description', 'enabled']).get('addons') or []:
        if a['addonid'] not in HIDDEN and a.get('enabled'):
            found[a['addonid']] = a
    return sorted(found.values(), key=lambda a: (a.get('name') or a['addonid']).lower())


def apps_items(handle, params):
    items = []
    for a in apps():
        li = xbmcgui.ListItem(a.get('name') or a['addonid'], offscreen=True)
        li.setArt({'icon': a.get('thumbnail') or '', 'thumb': a.get('thumbnail') or '', 'fanart': a.get('fanart') or ''})
        li.getVideoInfoTag().setPlot(a.get('description') or a.get('summary') or '')
        kind = 'plugin' if a.get('type') == 'xbmc.python.pluginsource' else 'script'
        li.setProperty('addonid', a['addonid'])
        li.setProperty('kind', kind)
        path = (f"plugin://{a['addonid']}/" if kind == 'plugin'
                else f"plugin://script.nickel.helper/?nickel=app_run&id={a['addonid']}")
        items.append((path, li, False))
    li = xbmcgui.ListItem('Ajouter une extension', offscreen=True)
    li.setArt({'icon': 'nickel/icons/osd_add_bold.png'})
    li.getVideoInfoTag().setPlot('Extensions vidéo du dépôt de Kodi, recherche, ou fichier zip.')
    li.setProperty('kind', 'add')
    items.append(('plugin://script.nickel.helper/?nickel=add_addon', li, False))
    xbmcplugin.setContent(handle, 'files')
    xbmcplugin.addDirectoryItems(handle, items)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def route(params):
    import sys
    handle = int(sys.argv[1])
    action = params.get('nickel')
    if action == 'apps':
        apps_items(handle, params)
    elif action == 'app_run':
        xbmc.executebuiltin(f"RunAddon({params.get('id', '')})")
    elif action == 'add_addon':
        xbmc.executebuiltin('RunScript(script.nickel.helper,action=nickel_add_addon)')
