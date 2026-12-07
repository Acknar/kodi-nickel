# Nickel : options de l'interface des catégories (docs/plan-interface-unique.md, maquette v3 22).
#
# L'interface vit dans l'accueil ; son état tient dans quelques propriétés de l'accueil, lues par le skin (contenus des
# listes, libellés de l'en-tête) :
#   nickel_b_seen   '' (Tous), unwatched, watched, later (À voir), fav (Favoris) ; « En cours » = rangée Reprendre
#   nickel_b_genre  '' (Tous) ou le nom du genre (Documentaires compris)
#   nickel_b_sort   '' (Titre), dateadded, lastplayed, year, rating, runtime
#   nickel_b_search texte de la recherche (nickel_b_search_q : le même, encodé pour le chemin des listes)
# L'affichage est choisi par le skin : grille pour une recherche, carrousel unique pour une seule rangée, rangées sinon.
# Les menus se déroulent sous l'entrée de l'en-tête (mêmes identifiants que l'en-tête de la fenêtre Vidéos : 4501 vus,
# 4502 genres, 4503 tri), avec le menu déroulé habituel (_nickel_dropdown).

import xbmc
import xbmcgui

from resources.lib.nickel_rows import LIBRARY_ROWS
from resources.lib.script.nickel_dropdown import _nickel_dropdown
from resources.lib.script.actions import (NICKEL_DOT, NICKEL_SEEN_ICONS, _nickel_genre_icon,
                                          _nickel_rpc)

HOME = xbmcgui.Window(10000)

# « En cours » n'est plus un filtre : c'est la rangée Reprendre de l'accès rapide
SEEN = [('', 'Tous'), ('unwatched', 'Non vus'), ('watched', 'Déjà vus'), ('later', 'À voir'), ('fav', 'Favoris')]
SEEN_SERIES = ['Toutes', 'Non vues', 'Déjà vues', 'À voir', 'Favoris']        # libellés au féminin pour les séries
# catégorie choisie dans le menu de l'accueil -> (méthode JSON-RPC, clé du résultat, invite de la recherche)
SECTIONS = {'films': ('VideoLibrary.GetMovies', 'movies', 'Rechercher un film'),
            'series': ('VideoLibrary.GetTVShows', 'tvshows', 'Rechercher une série'),
            'streaming': (None, None, 'Rechercher un film ou une série (TMDb)')}
# Streaming : tris du catalogue TMDb (nickel_stream.SORTS)
SORTS_STREAM = [('', 'Popularité', NICKEL_DOT), ('rating', 'Note', 'nickel/icons/osd_star_bold.png'),
                ('date', 'Date de sortie', 'nickel/icons/osd_calendar_bold.png')]


def _section():
    name = xbmc.getInfoLabel('Container(3000).ListItem.Property(name)')
    return name if name in SECTIONS else 'films'
SEEN_ICONS = [NICKEL_SEEN_ICONS[0], NICKEL_SEEN_ICONS[1], NICKEL_SEEN_ICONS[3], 'nickel/icons/osd_bookmark_bold.png',
              'nickel/icons/osd_star_bold.png']
SORTS = [('', 'Titre', NICKEL_DOT), ('dateadded', "Date d'ajout", 'nickel/icons/osd_calendar_bold.png'),
         ('lastplayed', 'Dernière lecture', 'nickel/icons/osd_restart_bold.png'),
         ('year', 'Année', 'nickel/icons/osd_calendar_bold.png'), ('rating', 'Note', 'nickel/icons/osd_star_bold.png'),
         ('runtime', 'Durée', 'nickel/icons/osd_clock_bold.png')]


def _state(key):
    return HOME.getProperty(f'nickel_b_{key}')




def _reset_pages():
    for row in LIBRARY_ROWS:
        HOME.clearProperty(f'nickel_stream_page_{row}')
        HOME.clearProperty(f'nickel_carousel_limit_{row}')


def _rows_to_start():
    """Après un changement de filtre ou de tri : chaque rangée revient à son premier titre, une fois rechargée (Kodi
    garderait sinon le titre sélectionné, et la rangée paraîtrait non triée). Les pages Streaming retenues sont
    effacées par l'appelant avant le changement (_reset_pages), pour que les listes ne se rechargent qu'une fois."""
    # dans le script lui-même (un fil serait arrêté avec lui) : il se termine un peu plus tard, rien n'attend après
    xbmc.sleep(900)
    for rid in LIBRARY_ROWS:
        try:
            HOME.getControl(rid).selectItem(0)
        except RuntimeError:                               # rangée absente de la fenêtre
            pass


def _set(key, value):
    if value:
        HOME.setProperty(f'nickel_b_{key}', value)
    else:
        HOME.clearProperty(f'nickel_b_{key}')


def genres():
    """Genres présents dans la catégorie (films ou séries), Documentaires en un seul (étiquette Jellyfin ou genre de la
    fiche)."""
    method, key, _ = SECTIONS[_section()]
    if method is None:                                   # Streaming : genres de TMDb
        from resources.lib.plugin.nickel_stream import genre_names
        return genre_names()
    counts = {}
    for m in _nickel_rpc(method, properties=['genre']).get(key) or []:
        for g in m.get('genre') or []:
            counts[g] = counts.get(g, 0) + 1
    names = [g for g in counts if not g.startswith(('Documentaire', 'Documentary'))]
    return sorted(names + ['Documentaires'], key=lambda g: g.lower())


def nickel_browse_section(**kwargs):
    section = _section()
    positions = {xbmc.getInfoLabel(f'Container(3000).ListItemAbsolute({pos}).Property(name)'): pos
                 for pos in range(int(xbmc.getInfoLabel('Container(3000).NumItems') or 0))}
    if section == 'streaming':
        choices = [('', 'Streaming'), ('movie', 'Films'), ('tv', 'Séries')]
        current = _state('scope')
    else:
        choices = [('films', 'Films'), ('series', 'Séries')]
        current = section
    index = next((i for i, (key, _) in enumerate(choices) if key == current), 0)
    icons = {'Films': 'nickel/genres/cinema.png', 'Séries': 'nickel/genres/series.png',
             'Streaming': 'nickel/icons/osd_play.png'}
    choice = _nickel_dropdown(4499, [(label, icons[label]) for _, label in choices], index, style='section_icons')
    if choice < 0 or choice == index:
        return
    target = choices[choice][0]
    if section == 'streaming':
        nickel_browse_reset()
        _set('scope', target)
        return
    if target in positions:
        nickel_browse_reset()
        HOME.setFocusId(3000)
        xbmc.sleep(200)
        HOME.getControl(3000).selectItem(positions[target])
        for _ in range(20):
            if xbmc.getInfoLabel('Container(3000).ListItem.Property(name)') == target:
                break
            xbmc.sleep(25)
        xbmc.executebuiltin('SetFocus(4499)', True)


def nickel_browse_seen(**kwargs):
    cur = next((n for n, (k, _) in enumerate(SEEN) if k == _state('seen')), 0)
    labels = SEEN_SERIES if _section() == 'series' else [label for _, label in SEEN]
    i = _nickel_dropdown(4501, list(zip(labels, SEEN_ICONS)), cur)
    if i >= 0 and i != cur:
        _reset_pages()
        _set('seen', SEEN[i][0])
        _rows_to_start()


def nickel_browse_genre(**kwargs):
    names = genres()
    cur = names.index(_state('genre')) + 1 if _state('genre') in names else 0
    i = _nickel_dropdown(4502, [('Tous', NICKEL_DOT)] + [(g, _nickel_genre_icon(g)) for g in names], cur)
    if i >= 0 and i != cur:
        _apply_genre(names[i - 1] if i else '')


def _apply_genre(name):
    import urllib.parse
    _reset_pages()
    _set('genre', name)
    _set('genre_q', urllib.parse.quote(name, safe=''))
    _set('genre_icon', _nickel_genre_icon(name) if name else '')
    _rows_to_start()


def nickel_browse_sort(**kwargs):
    sorts = (SORTS_STREAM if _section() == 'streaming' else
             [t for t in SORTS if not (t[0] == 'runtime' and _section() == 'series')])   # pas de durée pour une série
    cur = next((n for n, (k, _, _) in enumerate(sorts) if k == _state('sort')), 0)
    i = _nickel_dropdown(4503, [(f'Trier : {label}', icon) for _, label, icon in sorts], cur)
    if i >= 0 and i != cur:
        _reset_pages()
        _set('sort', sorts[i][0])
        _rows_to_start()


def nickel_browse_search(**kwargs):
    """Loupe de l'en-tête : recherche dans la catégorie, résultats en grille sur place (texte vide : recherche effacée)."""
    import urllib.parse
    kb = xbmc.Keyboard(_state('search'), SECTIONS[_section()][2])
    kb.doModal()
    if not kb.isConfirmed():
        return
    text = kb.getText().strip()
    _reset_pages()
    _set('search', text)
    _set('search_q', urllib.parse.quote(text, safe=''))


def nickel_browse_reset(**kwargs):
    """Nouvelle catégorie : filtres et affichage remis à zéro."""
    for key in ('seen', 'genre', 'genre_q', 'genre_icon', 'sort', 'search', 'search_q', 'lastlib', 'scope'):
        _set(key, '')
    _reset_pages()
    xbmc.log('[nickel] interface des catégories : état remis à zéro', xbmc.LOGDEBUG)
