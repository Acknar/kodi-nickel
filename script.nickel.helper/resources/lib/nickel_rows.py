"""Identifiants des rangées de l'accueil : source unique pour le helper et tools/gen_browse.py (qui l'importe)."""
QUICK_ROWS = (4599, 4600, 4601, 4602)                  # accès rapide : Récent, Reprendre, Plus tard, Favoris
LIBRARY_ROWS = (4701, 4702, *range(4711, 4739))        # bibliothèque ; Films et Séries s'arrêtent à 4718
GRID, CAROUSEL = 4790, 4791
# rangées Streaming : nom de la rangée du catalogue (nickel_stream.stream_list, paramètre row)
STREAM_ROW_NAMES = {4701: '', 4702: 'tv', 4711: 'now', 4712: 'top', 4713: 'tvpop', 4714: 'upcoming'}
STREAM_GENRES = range(4715, 4739)                      # une rangée par genre TMDb : genre0, genre1…
STREAM_ROW_NAMES.update({rid: f'genre{rid - STREAM_GENRES.start}' for rid in STREAM_GENRES})
