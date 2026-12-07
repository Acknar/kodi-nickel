# author: realcopacetic, sualfred

import re
import urllib.parse as urllib

import xbmcplugin
from resources.lib.plugin import widget

from resources.lib.plugin.content import *
from resources.lib.utilities import sys
from resources.lib.plugin.listing import PluginListing


class Main:
    def __init__(self):
        self._parse_argv()
        if self.params.get('nickel') == 'home':
            from resources.lib.script.actions import nickel_home
            nickel_home()
            section = self.params.get('section', '')
            if section in ('films', 'series', 'tv', 'streaming', 'youtube', 'web', 'apps'):
                import xbmc
                if xbmc.getSkinDir() == 'skin.nickel':
                    count = xbmc.getInfoLabel('Container(3000).NumItems')
                    for index in range(int(count or 0)):
                        label = f'Container(3000).ListItemAbsolute({index}).Property(name)'
                        if xbmc.getInfoLabel(label) == section:
                            xbmc.executebuiltin(f'SetFocus(3000,{index},absolute)', True)
                            # Attendre le changement de sélection avant d'activer l'entrée.
                            for _ in range(20):
                                if (xbmc.getCondVisibility('Window.IsActive(home) + Control.HasFocus(3000)')
                                        and xbmc.getInfoLabel('Container(3000).ListItem.Property(name)') == section):
                                    xbmc.executebuiltin('Action(Select)', True)
                                    break
                                xbmc.sleep(25)
                            break
            xbmcplugin.endOfDirectory(int(sys.argv[1]), cacheToDisc=False)
            return
        if self.params.get('nickel') in ('stream', 'stream_play', 'stream_forget'):   # Nickel : type Streaming
            from resources.lib.plugin.nickel_stream import route
            route(self.params)
            return
        if self.params.get('nickel') in ('apps', 'app_run', 'add_addon'):        # Nickel : page Apps
            from resources.lib.plugin.nickel_apps import route
            route(self.params)
            return
        if self.params.get('nickel'):                      # Nickel : listes (À voir, Favoris, genres, Tout)
            from resources.lib.plugin.nickel_lists import route
            route(self.params)
            return
        self.info = self.params.get('info')
        self.action = self.params.get('action')
        if self.info:
            self.getinfos()
        elif self.action:
            xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
        else:
            self.listing()

    def _parse_argv(self):
        query = sys.argv[2].removeprefix('?')
        # Les anciens raccourcis encadraient le titre brut pour y conserver les esperluettes.
        query = re.sub(r"""(^|&)title='"(.*?)"'(?=&|$)""",
                       lambda m: m[1] + 'title=' + urllib.quote_plus(m[2]),
                       query, count=1)
        self.params = dict(urllib.parse_qsl(query))

    def getinfos(self):
        li = list()
        plugin = PluginContent(self.params, li)
        self._execute(plugin, self.info)
        self._additems(li)

    def listing(self):
        li = list()
        PluginListing(self.params,li)
        self._additems(li)

    def _execute(self, plugin, action):
        getattr(plugin, action.lower())()

    def _additems(self, li):
        widget.add_items(int(sys.argv[1]), li, self.params.get("widget"), query=self.params)
        xbmcplugin.endOfDirectory(handle=int(sys.argv[1]))