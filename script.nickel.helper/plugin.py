# author: realcopacetic, sualfred

import sys


def remote_shortcut():
    # Le compagnon utilise cette URL exacte. Les autres requêtes suivent le routeur habituel.
    routes = {'?nickel=home&section=' + section: section for section in ('youtube', 'streaming', 'tv')}
    section = routes.get(sys.argv[2]) if len(sys.argv) > 2 else None
    if not section:
        return False

    from resources.lib.script.nickel_menu import open_remote_section
    if not open_remote_section(section):
        return False
    import xbmcplugin
    xbmcplugin.endOfDirectory(int(sys.argv[1]), cacheToDisc=False)
    return True


if __name__ == '__main__':
    if sys.argv[2:3] == ['?info=nickel_empty']:
        import xbmcplugin
        xbmcplugin.endOfDirectory(int(sys.argv[1]), cacheToDisc=False)
    elif not remote_shortcut():
        from resources.lib.plugin.main import Main
        Main()
