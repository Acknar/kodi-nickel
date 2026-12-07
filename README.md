# Nickel

Skin Kodi 22 « Piers » pour une TV de salon, pilotée à la télécommande. Projet personnel et non commercial, dérivé
de [Copacetic](https://github.com/realcopacetic/skin.copacetic) de **realcopacetic**, à qui revient le design
d'origine. Interface en français.

*A personal, non-commercial Kodi 22 skin for a living-room TV, derived from Copacetic by realcopacetic. French UI.
Licensed CC BY-NC-SA 4.0 (designs) and GPL-3.0 (code), like the original.*

![Accueil](docs/screenshots/00-accueil.jpg)

## Ce qu'il fait

- **Un seul écran** : tout se passe dans l'accueil, sans changer de fenêtre. Le menu centré (Films, Séries, TV,
  Streaming, YouTube, Web, Apps) descend sur un **accès rapide** propre à chaque entrée, puis, pour Films, Séries et
  Streaming, sur la **bibliothèque** en rangées.
- **Accès rapide** : Reprendre, Plus tard, Favoris ; chaînes récentes pour la TV ; raccourcis vers les rubriques de
  YouTube ; pages récentes et favoris du navigateur, avec une capture de chaque page. Bas après la dernière rangée
  ouvre l'application.
- **Bibliothèque** : rangées par thème ; en-tête avec filtres (vus, à voir, favoris…), genres, tri et recherche, chacun
  dans un menu qui se déroule sur place (Gauche / Droite passent au menu voisin). L'affichage suit le contenu : rangées,
  carrousel pour une liste courte, grille pour une longue liste ou une recherche. Retour efface d'abord les filtres.
- **Streaming** : le catalogue TMDb (via TMDb Helper) dans la même interface : rangées éditoriales (nouveautés, mieux
  notés, séries populaires, films à venir) puis une rangée par genre, chacune masquable dans les réglages ; recherche
  tolérante aux fautes, films et séries ensemble ; ce qui y est lu est retenu (en cours, déjà vus, épisodes lus).
- **Navigation au rythme de la télécommande** : appuis rapides et maintenus sans à-coups, son de déplacement seulement
  quand le focus bouge vraiment.
- **Web à la télécommande** : une extension Chromium (`script.nickel.helper/resources/chromium-tv`) ajoute une page
  de départ, Retour = page précédente, une barre de recherche par Haut et un clavier à l'écran au même dessin que celui
  de Kodi.
- **Fiches et épisodes** : une fiche commune à tous les onglets (Lire / Reprendre, épisodes, marquer comme vu, Plus
  tard, Favori, distribution) ; écran des épisodes avec choix de la saison ; marquage « vu » au générique de fin quand
  la vidéo a un chapitre de générique.
- **TV** : chaînes, guide, replay, lecteur en direct et en différé ; lecteur, clavier et réglages redessinés.

## Captures

| | |
|---|---|
| ![Accès rapide](docs/screenshots/01-acces-rapide.jpg) | ![Bibliothèque](docs/screenshots/02-bibliotheque.jpg) |
| ![Menu déroulé](docs/screenshots/03-menu.jpg) | ![Carrousel](docs/screenshots/04-carrousel.jpg) |
| ![Recherche](docs/screenshots/05-recherche.jpg) | ![Streaming](docs/screenshots/06-streaming.jpg) |
| ![YouTube](docs/screenshots/07-youtube.jpg) | ![Fiche](docs/screenshots/08-fiche.jpg) |
| ![Épisodes](docs/screenshots/12-episodes.jpg) | ![Clavier](docs/screenshots/09-clavier.jpg) |
| ![Paramètres](docs/screenshots/10-parametres.jpg) | ![Guide TV](docs/screenshots/11-guide.jpg) |

## Installation

Nickel vise **Kodi 22** (xbmc.gui 5.18).

1. Construire les zips : `python3 tools/build_zips.py` (dans `build/`).
2. Dans Kodi : *Extensions → Installer depuis un fichier zip* : `script.nickel.helper`, puis `resource.uisounds.nickel`,
   puis `skin.nickel`.
3. Dépendances installées depuis le dépôt officiel de Kodi : `script.skinshortcuts` 3.x, `service.upnext`,
   `script.module.pil`. Pour Streaming : `plugin.video.themoviedb.helper` (les titres se lisent avec le lecteur
   configuré dans TMDb Helper). Pour le replay : `plugin.video.catchuptvandmore`.

Nickel a été fait pour une installation précise (bibliothèque Jellyfin, TV sous Plasma Bigscreen) : les entrées
YouTube et Web supposent des applications de la machine (YouTube en interface TV dans un Firefox dédié, Chromium avec
l'extension fournie).

## Outils

Une grande partie des fenêtres est générée : modifier le générateur, pas le fichier produit.

- `tools/gen_browse.py` : la bibliothèque de l'accueil (en-tête, rangées, carrousel, grille) ;
- `tools/gen_home_rows.py` : l'accès rapide et la navigation du menu ;
- `tools/gen_dialogs.py` : boîtes de dialogue, clavier, menus déroulés ;
- `tools/gen_icons.py`, `tools/gen_textures.py` : icônes et textures ;
- `tools/audit_unused.py` et `tools/prune_dead.py` : repèrent et retirent le code mort.

## Licences et crédits

- **Design** : Creative Commons BY-NC-SA 4.0, comme Copacetic. Attribution : realcopacetic (design d'origine) ;
  usage non commercial ; partage dans les mêmes conditions. Voir [LICENSE.md](LICENSE.md).
- **Code** (skin et `script.nickel.helper`, fork de script.copacetic.helper) : GPL-3.0.
- **Sons** (`resource.uisounds.nickel`) : sons de Kodi (Team Kodi), GPL-2.0-or-later.
- **Police** : Inter (SIL Open Font License), voir `skin.nickel/fonts/Inter/LICENSE.txt`.
- L'historique git de Copacetic est conservé sous le commit Nickel.
