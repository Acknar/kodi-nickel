"""Visibilité immédiate des éléments des rangées de l'accueil, y compris pendant une requête."""
from urllib.parse import quote

import xbmcplugin


def _matches_filter(name, value):
    prop = f"Window(home).Property(nickel_b_{name})"
    return f"String.IsEqual({prop},{value})" if value else f"String.IsEmpty({prop})"


def add_items(handle, items, section, *, query=None):
    query = query or {}
    if section in (None, '', 'streaming'):
        kinds = set()
        for _, item, _ in items:
            kind = item.getProperty('nickel_kind')
            if not kind:
                media = item.getVideoInfoTag().getMediaType()
                if media == 'movie':
                    kind = 'FILM'
                elif media in ('tvshow', 'season', 'episode'):
                    kind = 'SÉRIE'
            kinds.add(kind)
            if {'FILM', 'SÉRIE'} <= kinds:
                for _, poster, _ in items:
                    poster.setProperty('nickel_mixed_types', '1')
                break
    # Le chemin de ces rangées inclut tous les filtres. Un node.visible sur
    # chaque nouvelle affiche laisse la liste vide le temps que Kodi l'évalue.
    if section == "streaming" and query.get("row_paging") == "window" and not any(
            query.get(key) for key in ("display_seen", "seen", "genre", "q")):
        xbmcplugin.addDirectoryItems(handle, items)
        return
    if section in ("films", "series", "tv", "streaming", "web", "youtube", "apps"):
        visible = f"String.IsEqual(Container(3000).ListItem.Property(name),{section})"
        if section == "streaming" and "scope" in query:
            visible += " + " + _matches_filter("scope", query["scope"])
        live = query.get("live_seen") == "1"
        seen = query.get("seen", "")
        if query.get("browse_filters") == "1":
            for name, value in (("genre_q", quote(query.get("genre", ""), safe="")),
                                ("search_q", quote(query.get("q", ""), safe="")),
                                ("sort", quote(query.get("sort", ""), safe=""))):
                visible += " + " + _matches_filter(name, value)
            if not live:
                visible += " + " + _matches_filter("seen", quote(seen, safe=""))
        if live:
            if seen in ("watched", "later", "fav"):
                visible += " + " + _matches_filter("seen", seen)
        for _, item, _ in items:
            condition = visible
            if live and not seen:
                status = "watched" if item.getVideoInfoTag().getPlayCount() > 0 else "unwatched"
                allowed = _matches_filter("seen", "")
                if section != "streaming" or status == "unwatched":
                    allowed += " | " + _matches_filter("seen", status)
                condition += " + [" + allowed + "]"
            item.setProperty("node.visible", condition)
    xbmcplugin.addDirectoryItems(handle, items)
