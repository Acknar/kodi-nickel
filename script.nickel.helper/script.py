# author: realcopacetic

from resources.lib.script import actions
from resources.lib.utilities import clear_cache, sys


class Main:
    def __init__(self, *args):
        self.params = {}
        for arg in args:
            key, separator, value = arg.partition('=')
            if separator:
                if value.startswith('\'"') and value.endswith('"\'') and len(value) >= 4:
                    value = value[2:-2]
                self.params[key] = value
        action = self.params.get('action', '')
        if not action.isidentifier() or action.startswith('_'):
            return
        function = clear_cache if action == 'clear_cache' else getattr(actions, action, None)
        if not callable(function) or (function is not clear_cache and
                                      not getattr(function, '__module__', '').startswith('resources.lib.script.')):
            return
        try:
            function(**self.params)
        finally:
            # Nickel : la propriété du menu déroulé est posée par le skin au clic ; jamais laissée derrière soi
            if self.params.get('action', '').startswith(('nickel_pick_', 'nickel_sort_menu', 'nickel_browse_')):
                import xbmcgui
                xbmcgui.Window(10000).clearProperty('nickel_dropdown')


if __name__ == '__main__':
    Main(*sys.argv[1:])
