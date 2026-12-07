"""Défilement sans fin des rangées de la bibliothèque (Films, Séries) : fenêtre de pages, comme les rangées Streaming.

Une rangée ne garde que trois pages de PAGE titres (la précédente, la courante, la suivante) : la mémoire de Kodi ne
dépend pas de la taille de la bibliothèque. Les titres des pages voisines portent nickel_window_target (numéro de la
page) : quand le focus y arrive, le skin lance l'action nickel_stream_page, qui recentre la fenêtre (propriété
nickel_stream_page_<rangée>) et retrouve le titre sélectionné par nickel_window_key.
"""
import xbmcgui

PAGE = 40
HOME = xbmcgui.Window(10000)


def window(carousel):
    """(début, fin, page centrale) des titres à charger pour la rangée carousel."""
    anchor = HOME.getProperty(f'nickel_stream_page_{carousel}') if carousel else ''
    center = int(anchor) if anchor.isdecimal() and int(anchor) > 0 else 1
    first = max(1, center - 1)
    return (first - 1) * PAGE, (center + 1) * PAGE, center


def mark(items, start, center, total):
    """Pose les propriétés de la fenêtre sur les éléments [(chemin, ListItem, dossier)] chargés à partir de start ;
    total : nombre de titres de la rangée entière."""
    end = start + len(items)
    for n, (path, li, _) in enumerate(items):
        page = (start + n) // PAGE + 1
        li.setProperty('nickel_window_key', path)
        li.setProperty('nickel_window_center', str(center))
        if 1 < page < center or (page > center and end < total):
            li.setProperty('nickel_window_target', str(page))
    return items
