"""Extension de sources de Streaming : choix des flux, disponibilité d'un titre, épisodes voisins.

Version publique : aucune extension de sources n'est branchée. Le helper lit alors les titres de Streaming avec
TMDb Helper (son lecteur configuré). Pour brancher une extension, remplacer ces fonctions.
"""


def enabled():
    return False


def availability(kind, video_id, timeout=6):
    """'available', 'empty' ou 'unknown' pour un film (kind movie) ou un épisode (kind series)."""
    return 'unknown'


def series_videos(imdb, timeout=6):
    return []


def open_streams(kind, video_id):
    return False


def play_neighbour(key, direction):
    return None
