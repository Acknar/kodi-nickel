#!/usr/bin/env python3
"""Interface des catégories dans l'accueil (docs/plan-interface-unique.md, maquette v3 22) : partie bibliothèque.

Une seule fenêtre, l'accueil : sous l'accès rapide (rangées Récent / Reprendre / Plus tard / Favoris,
tools/gen_home_rows.py), la bibliothèque de la catégorie — panneau du haut (image à droite, titre, infos, résumé),
rangées d'affiches (liste filtrée, Ajoutés récemment, genres) ou grille — et l'en-tête des options (vus, genres, tri,
recherche). Catégories servies : Films, Séries et Streaming (catalogue TMDb : rangées éditoriales puis une rangée
par genre).

État : propriétés de l'accueil lues ici (nickel_b_seen, nickel_b_genre, nickel_b_sort, nickel_b_view), changées par
les menus des options (script.nickel.helper, resources/lib/script/nickel_browse.py) ; nickel_b_last retient la
dernière liste au focus (retour d'un film, d'une fiche, d'une série).

Navigation (une seule table, ici et dans gen_home_rows.py) :
  rangées : Haut / Bas d'une rangée à l'autre ; Haut sur la première : l'en-tête des options ;
            Retour : l'en-tête (avec un filtre, un tri ou une recherche : remis à zéro d'abord)
  en-tête des options : Gauche / Droite entre section, vus, genres, tri, loupe ; Bas : les rangées (ou la grille) ;
            Retour : la dernière rangée de l'accès rapide, sinon le menu centré
Kodi ne laisse les contrôles décider de Retour que dans l'accueil (fenêtre Vidéos ou fenêtre personnalisée : Retour
ferme la fenêtre ou remonte d'un dossier) : d'où une seule fenêtre.

Écrit skin.nickel/16x9/Nickel_Browse.xml et la section nickel_browse de Timers.xml.
Usage : python3 -I tools/gen_browse.py
"""
from pathlib import Path

SKIN = Path(__file__).resolve().parent.parent / "skin.nickel/16x9"
GREY = "nickel_dim"
WHITE = "$VAR[Light_Color]"
H = "plugin://script.nickel.helper/?"
P = "Window(home).Property"

# --- état et catégorie -----------------------------------------------------------------------------------------------
NAME = "Container(3000).ListItem.Property(name)"               # catégorie choisie dans le menu de l'accueil
SECTION = f"$INFO[{NAME}]"
SERIES = f"String.IsEqual({NAME},series)"
STREAM = f"String.IsEqual({NAME},streaming)"
BROWSE = f"[String.IsEqual({NAME},films) | {SERIES} | {STREAM}]"   # catégories servies : Films, Séries, Streaming
FILTERED = (f"[!String.IsEmpty({P}(nickel_b_seen)) | !String.IsEmpty({P}(nickel_b_genre)) | "
            f"!String.IsEmpty({P}(nickel_b_sort))]")
# affichage choisi par le système (plus de bouton) : grille pour une recherche, carrousel unique pour une seule rangée
# (genre choisi, ou une seule rangée non vide : CAR_EFF), rangées sinon
# Une seule liste (filtre « vus » ou genre choisi, ou une seule rangée non vide) : carrousel jusqu'à 12 titres, grille
# au-delà ; recherche : grille. Le nombre de titres est celui de la liste filtrée 4701 (toujours chargée).
NO_SEARCH = f"String.IsEmpty({P}(nickel_b_search))"
SEARCH = f"!{NO_SEARCH}"
SINGLE = f"[!String.IsEmpty({P}(nickel_b_seen)) | !String.IsEmpty({P}(nickel_b_genre))]"
MANY = "Integer.IsGreater(Container(4701).NumItems,12)"
ROWS_VIEW = f"[{NO_SEARCH} + !{SINGLE}]"                       # rangées, sauf une seule rangée non vide (ROWS_EFF)
CAROUSEL = f"[{NO_SEARCH} + {SINGLE} + !{MANY}]"
GRID = f"[{SEARCH} | [{SINGLE} + {MANY}]]"                    # complété par GRID_EFF plus bas
STATE = (f"genre=$INFO[{P}(nickel_b_genre_q)]&amp;sort=$INFO[{P}(nickel_b_sort)]"
         f"&amp;q=$INFO[{P}(nickel_b_search_q)]")
MAIN_PATH = f"{H}info=nickel_browse&amp;section={SECTION}&amp;seen=&amp;{STATE}&amp;browse_filters=1"

# --- listes de la bibliothèque ---------------------------------------------------------------------------------------
GENRES = 8                                       # rangées « genre » : les 8 genres les plus fournis
ROWS = [(4701, "$VAR[Nickel_B_Main_Title]"), (4702, "$VAR[Nickel_B_Recent_Title]")]
ROWS += [(4711 + i, f"$VAR[Nickel_B_Title_{4711 + i}]") for i in range(GENRES)]
# chemins des rangées : bibliothèque (Films, Séries) ; Streaming : rangées du catalogue TMDb (nickel_stream), mêmes filtres
_FILTERS = f"&amp;seen=&amp;{STATE}"
LIB_PATHS = {4702: f"{H}info=nickel_browse&amp;section={SECTION}&amp;seen=&amp;sort=dateadded"}
LIB_PATHS.update({4711 + i: f"{H}nickel=genre&amp;type={SECTION}&amp;index={i}&amp;seen="
                            f"&amp;sort=$INFO[{P}(nickel_b_sort)]" for i in range(GENRES)})
STREAM_ROWS = {4702: ("$INFO[Window(home).Property(nickel_stream_tv_title)]", "tv"),
               4711: ("Nouveautés au cinéma", "now"), 4712: ("Les mieux notés", "top"),
               4713: ("Séries populaires", "tvpop"), 4714: ("Films à venir", "upcoming")}
# Les genres TMDb ont chacun un contrôle permanent. Les rangées éloignées ne chargent pas leurs affiches.
STREAM_GENRES = range(4715, 4739)
CORE = [rid for rid, _ in ROWS]
for rid in STREAM_GENRES:
    label = f"$INFO[Container({rid}).ListItemAbsolute(0).Property(nickel_genre)]"
    STREAM_ROWS[rid] = (label, f"genre{rid - STREAM_GENRES.start}")
    if rid not in CORE:
        ROWS.append((rid, label))
LIB = [r[0] for r in ROWS]
assert LIB == sorted(LIB), "below_lib() suppose les rangées dans l'ordre des identifiants"
GRID_ID = 4790
# pagination d'une rangée en cours (fenêtre de pages, helper : nickel_stream_page). Les minuteurs n'acceptent pas $EXP.
PAGING = (f"{BROWSE} + !String.IsEmpty({P}(nickel_paging_row))"
          f" + String.IsEqual({P}(nickel_paging_row),{P}(nickel_b_last))")
CAROUSEL_ID = 4791
HEADER = [4499, 4501, 4502, 4503, 4512, 4513, 4514]          # mêmes identifiants que l'en-tête de la fenêtre Vidéos (menus déroulés)
QUICK = [4599, 4600, 4601, 4602]                 # rangées de l'accès rapide (gen_home_rows.py)
STEP = 440


def full(i):
    if i == 4701:      # liste filtrée : quand un filtre ou un tri est choisi ; Streaming : toujours (Tendances de la semaine)
        return f"[Integer.IsGreater(Container(4701).NumItems,0) + [{FILTERED} | {STREAM}]]"
    return f"Integer.IsGreater(Container({i}).NumItems,0)"


def empty(i):
    return f"![{full(i)}]"


# une seule rangée non vide : la présentation en rangées passe d'elle-même en carrousel unique (expression du skin)
# Les fournisseurs de Streaming répondent séparément : une seule rangée prête
# pendant le chargement ne doit pas faire basculer le focus vers la grille.
ONE_ROW = f"!{STREAM} + [" + " | ".join(f"[{full(r)} + " + " + ".join(empty(x) for x in CORE if x != r) + "]" for r in CORE) + "]"
ROWS_EFF = f"[{ROWS_VIEW} + !$EXP[Nickel_B_One_Row]]"                                   # rangées affichées
CAR_EFF = f"[{CAROUSEL} | [{ROWS_VIEW} + $EXP[Nickel_B_One_Row] + !{MANY}]]"             # carrousel affiché
GRID = f"[{GRID} | [{ROWS_VIEW} + $EXP[Nickel_B_One_Row] + {MANY}]]"                    # grille affichée


def focus_any(ids):
    return "[" + " | ".join(f"Control.HasFocus({i})" for i in ids) + "]"


LIB_FOCUS = f"[{focus_any(LIB + [GRID_ID, CAROUSEL_ID] + HEADER)} | [$EXP[Nickel_B_Paging] + [Control.HasFocus(4010) | String.IsEmpty(System.CurrentControlID)]]]"   # partie bibliothèque active (rangées, grille, en-tête des options)


# un changement de rangée toutes les 0,15 s au plus (0,25 s en appui maintenu) : le skin pose nickel_rowlock au focus
# d'une rangée, le service du helper l'efface (service/monitor.py). Évite les rangées qui se chevauchent et les sauts illisibles en défilement rapide.
FREE = "String.IsEmpty(Window(home).Property(nickel_rowlock))"
# Le verrou dure le temps d'un glissement (0,18 s) : deux glissements ne se superposent jamais. Une touche arrivée
# pendant le verrou (clic rapide) est notée (nickel_rowhold = up / down) et rejouée par le service à la fin du glissement ;
# une deuxième (touche maintenue : répétitions toutes les quelques centièmes) passe en mode maintenu (hold) : verrou de
# 0,33 s, rien n'est rejoué (les répétitions suivantes font avancer).
HELD = "String.IsEmpty(Window(home).Property(nickel_rowhold))"
LOCKED = (f'\t\t\t\t\t<onup condition="!{FREE} + {HELD}">SetProperty(nickel_rowhold,up,home)</onup>\n'
          f'\t\t\t\t\t<onup condition="!{FREE} + !{HELD}">SetProperty(nickel_rowhold,hold,home)</onup>\n'
          f'\t\t\t\t\t<ondown condition="!{FREE} + {HELD}">SetProperty(nickel_rowhold,down,home)</ondown>\n'
          f'\t\t\t\t\t<ondown condition="!{FREE} + !{HELD}">SetProperty(nickel_rowhold,hold,home)</ondown>\n'
          f'\t\t\t\t\t<onfocus>SetProperty(nickel_rowlock,1,home)</onfocus>\n')


def locked(pairs):
    return [(f"{FREE} + {c}" if c else FREE, a) for c, a in pairs]


def first(targets, conds=()):
    """[(condition, cible)] : première cible non vide de targets."""
    out = []
    for k, t in enumerate(targets):
        out.append((" + ".join(list(conds) + [empty(x) for x in targets[:k]] + [full(t)]), t))
    return out


def lib_entry(conds=()):
    """Entrée dans la bibliothèque (depuis l'accès rapide ou le menu) : la grille, ou la première rangée non vide."""
    out = [(" + ".join(list(conds) + [GRID]), GRID_ID), (" + ".join(list(conds) + [CAR_EFF]), CAROUSEL_ID)]
    out += first(CORE, list(conds) + [ROWS_EFF])
    return out


def to_header(conds=()):
    """Haut sur la première rangée (ou la grille, le carrousel) : l'en-tête des options."""
    return [(" + ".join(conds), "4499")]


def back_actions(pairs):
    """Cibles de navigation -> actions pour <onback> (Kodi n'y suit pas un simple numéro de contrôle)."""
    return [(c, f"SetFocus({a})" if str(a).isdigit() else a) for c, a in pairs]


def back(header=False, indent=5):
    active = f"[{FILTERED} | {SEARCH} | !String.IsEmpty({P}(nickel_b_scope))]"
    actions = []
    if header:
        actions.extend(back_actions(quick_exit([f"!{active}"])))
    actions.append((active if header else None, "SetFocus(4499)"))
    actions.append((active, "RunScript(script.nickel.helper,action=nickel_browse_reset)"))
    return lines("onback", actions, indent)


def quick_exit(conds=()):
    """Haut sur la première rangée (ou la grille) : la dernière rangée non vide de l'accès rapide, sinon le menu principal."""
    # retour vers l'accès rapide marqué : il redescend d'en haut (nickel_from_lib, effacé par le minuteur du même nom)
    some = " + ".join(list(conds) + ["[" + " | ".join(full(q) for q in QUICK) + "]"])
    out = [(some, "SetProperty(nickel_from_lib,1,home)")] + first(QUICK[::-1], conds)
    none = " + ".join(list(conds) + [empty(q) for q in QUICK])
    out += [(none, "SetFocus(3000)")]
    return out


def header_down(button_id):
    """Bas depuis l'en-tête des options : la rangée quittée (le bloc n'a pas bougé), sinon l'entrée habituelle. Kodi
    prend la première cible dont la condition est vraie."""
    last = [(f"{ROWS_EFF} + String.IsEqual({P}(nickel_b_lastlib),{r}) + {full(r)}", r) for r in LIB]
    # Une liste vide refuse le focus. Garder le bouton actif pendant son chargement
    # ou quand le filtre ne renvoie aucun titre.
    entry = [(f"{condition} + {full(target)}", target) if target in (GRID_ID, CAROUSEL_ID)
             else (condition, target) for condition, target in lib_entry()]
    return last + entry + [("", button_id)]


# Rangée « courante » : la dernière rangée qui a eu le focus (onfocus des rangées : nickel_b_lastlib). Le bloc garde sa
# position (et ses fondus) quand on remonte à l'en-tête, sans revenir à la première rangée. Les conditions des
# animations sont réévaluées à chaque image, même bloc caché : une seule propriété comparée, jamais une liste de
# Control.HasFocus (709 copies d'une condition de 30 rangées coûtaient 15 à 25 % de CPU au repos, 7 décembre 2026).
LASTLIB = f"{P}(nickel_b_lastlib)"


def at_lib(rid):
    return f"String.IsEqual({LASTLIB},{rid})"


def below_lib(rid):
    """La rangée courante est sous rid (LIB est dans l'ordre croissant des identifiants)."""
    return f"Integer.IsGreater({LASTLIB},{rid})"


def lines(tag, pairs, indent=5):
    t = "\t" * indent
    return "".join(f'{t}<{tag} condition="{c}">{a}</{tag}>\n' if c else f'{t}<{tag}>{a}</{tag}>\n'
                   for c, a in pairs)


# --- mise en page ---------------------------------------------------------------------------------------------------
def poster_layouts(rid):
    layouts = []
    for tag, condition, active in [('itemlayout', '', False),
                                   ('focusedlayout', f' condition="Control.HasFocus({rid})"', True),
                                   ('focusedlayout', f' condition="!Control.HasFocus({rid})"', False)]:
        w, h, top, left, slot = (240, 360, 0, 12, 264) if active else (180, 270, 45, 0, 202)
        layouts.append(f"""					<{tag}{condition} width="{slot}" height="360">
						<include content="Nickel_Poster_Art">
							<param name="left" value="{left}" />
							<param name="top" value="{top}" />
							<param name="width" value="{w}" />
							<param name="height" value="{h}" />
							<param name="corner" value="{round(w * 0.145)}" />
							<param name="corner_left" value="{left + w - round(w * 0.145)}" />
						</include>
					</{tag}>
""")
    return ''.join(layouts)


# Une seule source <content> par liste. Plusieurs <content> dans une liste créent un CMultiProvider : sous Kodi 22 RC2,
# ses CDirectoryProvider finissent par verrouiller un mutex déjà libéré (SIGABRT dans CDirectoryProvider::UpdateURL ou
# IsUpdating, 7 plantages le 5 décembre 2026 en naviguant). L'adresse de la source unique est une variable : elle
# change avec la section (et, pour la liste principale, avec le mode « vus »). Le filtrage immédiat par node.visible
# (helper, plugin/widget.py) reste : il s'applique aussi aux éléments d'une source unique.
CONTENT_VARS = {}


def content_var(name, cases, attrs=""):
    """Source unique d'une liste : variable « name » (première condition vraie), enregistrée pour variables()."""
    vals = "".join(f'\t\t<value condition="{c}">{p}</value>\n' for c, p in cases)
    # Un chemin vide est interprété par Kodi comme le répertoire racine de l'appareil.
    vals += f'\t\t<value>{H}info=nickel_empty</value>\n'
    CONTENT_VARS[name] = f'\t<variable name="{name}">\n{vals}\t</variable>\n'
    return f'<content target="videos"{attrs}>$VAR[{name}]</content>'


def section_cases(path, sections):
    return [(f"String.IsEqual({NAME},{s})", f"{path.replace(SECTION, s)}&amp;widget={s}") for s in sections]


def section_content(path, sections, name, attrs=""):
    return content_var(name, section_cases(path, sections), attrs)


def saved_path(saved):
    """Listes enregistrées (déjà vus de Streaming, À voir, Favoris) : leur propre adresse."""
    query = f"seen={saved}&amp;{STATE}&amp;scope=$INFO[{P}(nickel_b_scope)]"
    return (f"{H}info=nickel_browse&amp;section={SECTION}&amp;{query}&amp;widget={SECTION}"
            f"&amp;live_seen=1&amp;browse_filters=1&amp;revision=$INFO[{P}(nickel_{saved}_revision)]")


def stream_path(rid):
    row = STREAM_ROWS.get(rid)
    path = MAIN_PATH.replace(SECTION, "streaming") if rid == 4701 else f"{H}nickel=stream&amp;row={row[1]}{_FILTERS}"
    if rid == 4701:
        path += f"&amp;revision=$INFO[{P}(nickel_info_seen_revision)]"
    path += f"&amp;display_seen=$INFO[{P}(nickel_b_seen)]"
    if rid in STREAM_GENRES:
        path += "&amp;hidden=$INFO[Skin.String(Nickel_Stream_Hidden_Genres)]"
    path += f"&amp;scope=$INFO[{P}(nickel_b_scope)]&amp;row_paging=window&amp;carousel={rid}"
    return f"{path}&amp;widget=streaming&amp;live_seen=1"


def near(rid):
    """Rangée de genre Streaming proche de la rangée courante (± 3) : seules celles-là chargent leurs affiches."""
    return "[" + " | ".join(at_lib(n) for n in STREAM_GENRES if abs(rid - n) <= 3) + "]"


def row_active(rid):
    """Rangée traitée par Kodi. Le bloc des rangées n'a pas de <visible> (il s'efface par un fondu, et le nombre de
    titres des rangées décide du carrousel) : chaque rangée visible, même transparente, est traitée à chaque image.
    Les rangées de genre Streaming éloignées et toutes les rangées hors bibliothèque sont donc cachées (32 rangées
    traitées en permanence coûtaient 16 % de CPU au repos)."""
    return BROWSE if rid in CORE else f"{STREAM} + {near(rid)}"


def browse_content(rid, grid=False, list_id=None):
    """Source de la liste rid (grid : la grille, list_id : une autre liste qui montre les titres de rid, le carrousel).
    Chaque liste a sa propre adresse (paramètre list=) : deux listes qui demandent la même adresse partagent un seul
    chargement dans Kodi, cas où ses CDirectoryProvider détruisent les anciens éléments sous leur verrou (plantages
    natifs du 5 décembre 2026 ; sans binaire Kodi corrigé)."""
    lid = GRID_ID if grid else (list_id or rid)
    cases = []
    if grid:      # recherche Streaming : films et séries du catalogue dans la même liste (helper : with_tv=1)
        cases.append((f"{STREAM} + {SEARCH}", stream_path(4701) + "&amp;with_tv=1"))
    if rid == 4701:
        seen = f"{P}(nickel_b_seen)"
        cases += [(f"{STREAM} + String.IsEqual({seen},watched)", saved_path("watched"))]
        cases += [(f"{BROWSE} + String.IsEqual({seen},{k})", saved_path(k)) for k in ("later", "fav")]
    if rid == 4701 or rid in STREAM_ROWS:
        active = STREAM
        if rid not in CORE:
            active += f" + {near(rid)}"
        cases.append((active, stream_path(rid)))
    if rid in CORE:
        path = LIB_PATHS.get(rid, MAIN_PATH + "&amp;live_seen=1")
        if not grid and not list_id:
            # rangée : fenêtre de pages (helper, plugin/paging.py), sans limite de titres ; « vus » choisi dans l'en-tête
            # change l'adresse de la liste principale (display_seen) : liste filtrée complète, sans fenêtre
            if rid == 4701:
                path += f"&amp;display_seen=$INFO[{P}(nickel_b_seen)]"
            path += f"&amp;row_paging=window&amp;carousel={rid}"
        cases += section_cases(path + f"&amp;revision=$INFO[{P}(nickel_info_seen_revision)]", ("films", "series"))
    attrs = "" if grid else f' limit="$VAR[Nickel_B_Page_Limit_{rid}]"'
    cases = [(c, f"{path}&amp;list={lid}") for c, path in cases]
    return content_var(f"Nickel_B_Content_{lid}", cases, attrs)


def video_info_click(cid):
    item = f"Container({cid}).ListItem"
    movie = f"String.IsEqual({item}.DBType,movie)"
    streaming = f"String.StartsWith({item}.FileNameAndPath,plugin://script.nickel.helper/?nickel=stream_play)"
    show = (f"String.IsEqual({item}.DBType,tvshow) + [String.StartsWith({item}.FolderPath,{H}nickel=stream) "
            f"| String.StartsWith({item}.FolderPath,plugin://plugin.video.themoviedb.helper/)]")
    library = (f"Integer.IsGreater({item}.DBID,0) + [{movie} | String.IsEqual({item}.DBType,tvshow) "
               f"| String.IsEqual({item}.DBType,episode)]")
    return f'<onclick condition="[{streaming} + {movie}] | [{show}] | [{library}]">Action(Info)</onclick>'


def row(n, rid, title):
    """Rangée n : titre et affiches ; une rangée vide au-dessus la fait remonter (pas de trou)."""
    shifts = "".join(f'\t\t\t\t<animation effect="slide" end="0,-{STEP}" time="0" condition="{empty(LIB[k])}">'
                     f'Conditional</animation>\n' for k in range(min(n, len(CORE))))
    # rangée quittée vers le bas : elle s'efface vite, avant de passer sous le panneau (pas de rangée coupée par son
    # bord pendant le glissement) ; elle revient en fondu quand on remonte
    if LIB[n + 1:]:
        shifts += (f'\t\t\t\t<animation effect="fade" start="100" end="0" time="120" condition="{below_lib(rid)}">'
                   f'Conditional</animation>\n')
    if rid in CORE:
        above = CORE[:n][::-1]
        up = first(above) + to_header([empty(x) for x in above]) if above else to_header()
        down = first(LIB[n + 1:len(CORE) + 1])
    else:
        # rangée de genre voisine non vide (une rangée vide, TMDb sans réponse, ne bloque pas la descente) ; les
        # rangées à plus de 3 crans sont cachées (row_active)
        up = first(LIB[max(0, n - 3):n][::-1])
        down = first(LIB[n + 1:n + 4])
    nav = lines("onup", locked(up)) + lines("ondown", locked(down)) + LOCKED
    nav += lines("onup", [("", "noop")]) + lines("ondown", [("", "noop")])
    return f"""			<control type="group">
				<top>{n * STEP}</top>
				<visible>{row_active(rid)}</visible>
{shifts}				<control type="label">
					<width>1200</width>
					<height>44</height>
					<font>Nickel_Heading</font>
					<textcolor>{GREY}</textcolor>
					<label>{title}</label>
					<visible>{full(rid)}</visible>
				</control>
				<control type="list" id="{rid}">
					<top>52</top>
					<width>1840</width>
					<height>360</height>
					<orientation>horizontal</orientation>
					<preloaditems>2</preloaditems>
					<scrolltime tween="cubic" easing="out">250</scrolltime>
					<onleft>noop</onleft>
					<onright>noop</onright>
{nav}{back()}
					<onfocus>SetProperty(nickel_b_last,{rid},home)</onfocus>
					<onfocus>SetProperty(nickel_b_lastlib,{rid},home)</onfocus>
{video_info_click(rid)}
{poster_layouts(rid)}					{browse_content(rid)}
				</control>
			</control>
"""


def block():
    """Rangées : le bloc glisse pour amener la rangée au focus en haut (sous le panneau, qui les masque)."""
    slides = ""
    for n, rid in enumerate(LIB):
        if not n:
            continue
        slides += (f'\t\t\t<animation effect="slide" end="0,-{n * STEP}" time="180" tween="linear" '
                   f'condition="{at_lib(rid)}">Conditional</animation>\n')
        slides += "".join(f'\t\t\t<animation effect="slide" end="0,{STEP}" time="180" tween="linear" '
                          f'condition="{at_lib(rid)} + {empty(LIB[k])}">Conditional</animation>\n'
                          for k in range(min(n, len(CORE))))
    rows = "".join(row(n, *r) for n, r in enumerate(ROWS))
    return f"""		<control type="group">
			<left>80</left>
			<top>478</top>
			<!-- pas de <visible> : les listes restent chargées (le nombre de rangées non vides décide du carrousel) -->
			<animation effect="fade" start="100" end="0" time="0" condition="!{ROWS_EFF}">Conditional</animation>
{slides}{rows}		</control>
"""


def carousel():
    """Affichage carrousel (comme la vue 520 de la fenêtre Vidéos) : liste filtrée, affiche au focus agrandie, infos
    alignées à droite contre elle, effacées pendant le déplacement. Choisi par le bouton d'affichage, ou
    automatiquement quand un genre est choisi."""
    c = f"Container({CAROUSEL_ID}).ListItem"
    nav = lines("onup", to_header(), indent=3)
    art = lambda top, w, h, corner, left: f"""				<include content="Nickel_Poster_Art">
					<param name="top" value="{top}" />
					<param name="width" value="{w}" />
					<param name="height" value="{h}" />
					<param name="corner" value="{corner}" />
					<param name="corner_left" value="{left}" />
				</include>
"""
    return f"""		<control type="fixedlist" id="{CAROUSEL_ID}">
			<left>720</left>
			<top>180</top>
			<width>1360</width>
			<height>760</height>
			<orientation>horizontal</orientation>
			<scrolltime tween="cubic" easing="out">420</scrolltime>
			<visible allowhiddenfocus="true">{CAR_EFF}</visible>
{video_info_click(CAROUSEL_ID)}
{nav}{back(indent=3)}
			<onfocus>SetProperty(nickel_b_last,{CAROUSEL_ID},home)</onfocus>
			<itemlayout width="440" height="760">
{art(60, 400, 600, 58, 342)}			</itemlayout>
			<focusedlayout width="520" height="760">
{art(0, 480, 720, 70, 410)}			</focusedlayout>
			{browse_content(4701, list_id=CAROUSEL_ID)}
		</control>
		<control type="group">
			<visible>{CAR_EFF}</visible>
			<animation effect="fade" start="100" end="0" time="140" condition="Container({CAROUSEL_ID}).OnNext | Container({CAROUSEL_ID}).OnPrevious | Container({CAROUSEL_ID}).Scrolling">Conditional</animation>
			<control type="grouplist">
				<left>112</left>
				<top>160</top>
				<width>560</width>
				<height>780</height>
				<orientation>vertical</orientation>
				<itemgap>6</itemgap>
				<usecontrolcoords>true</usecontrolcoords>
				<control type="textbox">
					<width>560</width>
					<height>auto</height>
					<align>right</align>
					<font>Nickel_Title</font>
					<textcolor>{WHITE}</textcolor>
					<label>$INFO[{c}.Label]</label>
				</control>
				<control type="label">
					<width>560</width>
					<height>40</height>
					<align>right</align>
					<font>Nickel_Meta</font>
					<textcolor>nickel_text2</textcolor>
					<label>[UPPERCASE]$INFO[{c}.Year]$INFO[{c}.Duration(mins), / , MIN][/UPPERCASE]</label>
				</control>
				<control type="textbox">
					<width>560</width>
					<height>58</height>
					<align>right</align>
					<aligny>top</aligny>
					<font>Nickel_Row</font>
					<textcolor>nickel_text2</textcolor>
					<label>[UPPERCASE]$INFO[{c}.Genre][/UPPERCASE]</label>
					<autoscroll>false</autoscroll>
					<visible>!String.IsEmpty({c}.Genre)</visible>
				</control>
				<control type="label">
					<width>560</width>
					<height>42</height>
					<align>right</align>
					<font>Nickel_Heading</font>
					<textcolor>$VAR[Accent_Color]</textcolor>
					<label>$INFO[{c}.Rating,★ ]</label>
					<visible>!String.IsEmpty({c}.Rating)</visible>
				</control>
				<control type="label">
					<width>560</width>
					<height>38</height>
					<align>right</align>
					<font>Nickel_Row</font>
					<textcolor>nickel_faint</textcolor>
					<label>$INFO[{c}.Director]</label>
					<visible>!String.IsEmpty({c}.Director)</visible>
				</control>
				<control type="image">
					<width>560</width>
					<height>16</height>
					<texture />
				</control>
				<control type="textbox">
					<width>560</width>
					<height>264</height>
					<align>right</align>
					<aligny>top</aligny>
					<font>Nickel_Row</font>
					<textcolor>nickel_text2</textcolor>
					<label>$INFO[{c}.Plot]</label>
					<autoscroll delay="23400" time="2600" repeat="10000">true</autoscroll>
				</control>
			</control>
		</control>
{nothing(empty_list(CAROUSEL_ID, CAR_EFF))}"""


def empty_list(cid, shown):
    return f"{shown} + !Integer.IsGreater(Container({cid}).NumItems,0) + !Container({cid}).IsUpdating"


def nothing(condition):
    """Recherche ou filtres sans aucun titre : un message à la place de la liste vide."""
    return f"""		<control type="label">
			<left>80</left>
			<top>300</top>
			<width>1760</width>
			<height>70</height>
			<font>Nickel_Section</font>
			<textcolor>nickel_text2</textcolor>
			<label>$VAR[Nickel_B_Nothing]</label>
			<visible>{condition}</visible>
			<animation effect="fade" start="0" end="100" time="200" delay="600">Visible</animation>
		</control>
"""


def grid():
    nav = lines("onup", to_header(), indent=3)
    lay = ""
    for focused in (False, True):
        tag = "focusedlayout" if focused else "itemlayout"
        art = """				<include content="Nickel_Poster_Art">
					<param name="width" value="216" />
					<param name="height" value="324" />
					<param name="corner" value="32" />
					<param name="corner_left" value="184" />
				</include>
"""
        if focused:
            art = ('\t\t\t\t<control type="group">\n\t\t\t\t\t<animation effect="zoom" start="100" end="115" '
                   'center="108,162" time="150" reversible="false">Focus</animation>\n'
                   + art.replace("\n\t\t\t\t", "\n\t\t\t\t\t").replace("\t\t\t\t<include", "\t\t\t\t\t<include", 1)
                   + "\t\t\t\t</control>\n")
        lay += f'\t\t\t<{tag} width="246" height="380">\n{art}\t\t\t</{tag}>\n'
    return f"""		<!-- grille : toute la catégorie, avec les filtres et le tri -->
		<control type="panel" id="{GRID_ID}">
			<left>80</left>
			<top>240</top>
			<width>1800</width>
			<height>840</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">300</scrolltime>
			<visible allowhiddenfocus="true">{GRID}</visible>
{video_info_click(GRID_ID)}
{nav}{back(indent=3)}
			<onfocus>SetProperty(nickel_b_last,{GRID_ID},home)</onfocus>
{lay}			{browse_content(4701, grid=True)}
		</control>
		<include content="Nickel_Chevrons"><param name="id" value="{GRID_ID}" /><param name="left" value="956" /><param name="up" value="192" /><param name="down" value="1032" /></include>
{nothing(empty_list(GRID_ID, GRID))}		<control type="grouplist">
			<left>80</left>
			<top>140</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>28</itemgap>
			<visible>{GRID}</visible>
			<control type="label">
				<width max="460">auto</width>
				<height>70</height>
				<aligny>center</aligny>
				<font>Nickel_Meta</font>
				<textcolor>nickel_text2</textcolor>
				<visible>{SEARCH}</visible>
				<label>$VAR[Nickel_B_Main_Title]</label>
			</control>
			<control type="label">
				<width>auto</width>
				<height>70</height>
				<aligny>center</aligny>
				<font>Nickel_Section</font>
				<textcolor>{WHITE}</textcolor>
				<label>$VAR[Nickel_B_Title]</label>
			</control>
			<control type="label">
				<width>auto</width>
				<height>70</height>
				<aligny>center</aligny>
				<font>Nickel_Meta</font>
				<textcolor>nickel_text2</textcolor>
				<label>[UPPERCASE]$VAR[Nickel_B_Meta][/UPPERCASE]</label>
			</control>
		</control>
"""


def header():
    """En-tête des options (mêmes identifiants et même style que celui de la fenêtre Vidéos)."""
    def button(bid, label, action, left, right, color=GREY):
        max_width = {4499: 310, 4501: 204, 4502: 340, 4503: 415}[bid]
        font = "Nickel_Bar_Title" if bid == 4499 else "Nickel_Bar_Item"
        nav = f"<onleft>{left or 'noop'}</onleft>\n\t\t\t\t\t"
        return f"""				<control type="button" id="{bid}">
					<width max="{max_width}">auto</width>
					<height>64</height>
					<include content="Nickel_Bar_Button_Style"><param name="color" value="{color}" /><param name="font" value="{font}" /></include>
					<label>{label}</label>
					<animation effect="fade" start="100" end="0" time="0" condition="String.IsEqual({P}(nickel_dropdown),{bid})">Conditional</animation>
					{nav}<onright>{right}</onright>
{lines("ondown", header_down(bid))}{back(header=True)}
					<onclick>SetProperty(nickel_dropdown,{bid},home)</onclick>
					<onclick>RunScript(script.nickel.helper,action={action})</onclick>
				</control>
"""

    def slash(sid, owner, tex):
        return (f'\t\t\t\t<include content="Nickel_Header_Slash"><param name="id" value="{sid}" />'
                f'<param name="owner" value="{owner}" /><param name="texture" value="{tex}" />'
                f'<param name="visible" value="true" /></include>\n')

    def icon_button(bid, tex, tex_bold, action, left, right, x):
        if tex.startswith("$VAR"):
            # les textures d'un bouton n'acceptent pas de variable : bouton transparent, icône dessinée par des images
            # (comme le bouton d'affichage de la fenêtre Vidéos)
            images = (f"""		<control type="image">
			<left>{x}</left>
			<top>57</top>
			<width>46</width>
			<height>46</height>
			<texture colordiffuse="{WHITE}">{tex}</texture>
			<visible>!Control.HasFocus({bid})</visible>
		</control>
		<control type="image">
			<left>{x - 7}</left>
			<top>50</top>
			<width>60</width>
			<height>60</height>
			<texture colordiffuse="{WHITE}">{tex_bold}</texture>
			<visible>Control.HasFocus({bid})</visible>
		</control>
""")
            return images + icon_button(bid, "", "", action, left, right, x)
        return f"""		<control type="button" id="{bid}">
			<left>{x}</left>
			<top>57</top>
			<width>46</width>
			<height>46</height>
			<texturenofocus colordiffuse="{WHITE}">{tex}</texturenofocus>
			<texturefocus colordiffuse="{WHITE}">{tex_bold}</texturefocus>
			<animation effect="zoom" start="100" end="130" center="auto" time="150">Focus</animation>
			<animation effect="zoom" start="130" end="100" center="auto" time="150">Unfocus</animation>
			<onleft>{left}</onleft>
			{f"<onright>{right}</onright>" if right else ""}
{lines("ondown", header_down(bid), indent=3)}{back(header=True, indent=3)}
			<onclick>{action}</onclick>
		</control>
"""
    return f"""		<control type="grouplist" id="4500">
			<left>80</left>
			<top>48</top>
			<width>1370</width>
			<height>64</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<!-- au bout de la liste : la loupe (sinon Kodi revient au début de la liste) -->
			<onright>4512</onright>
			<onleft>noop</onleft>
{button(4499, "$VAR[Nickel_B_Section_Label]", "nickel_browse_section", "", 4501, WHITE)}{slash(4596, 4501, "$VAR[Nickel_B_Sep_Seen]")}{button(4501, "$VAR[Nickel_B_Seen_Label]", "nickel_browse_seen", 4499, 4502)}{slash(4591, 4502, "$VAR[Nickel_B_Sep_Genre]")}{button(4502, "$VAR[Nickel_B_Genre_Label]", "nickel_browse_genre", 4501, 4503)}{slash(4592, 4503, "$VAR[Nickel_B_Sep_Sort]")}{button(4503, "$VAR[Nickel_B_Sort_Label]", "nickel_browse_sort", 4502, 4512)}		</control>
{icon_button(4512, "nickel/icons/osd_search.png", "nickel/icons/osd_search_bold.png",
             "RunScript(script.nickel.helper,action=nickel_browse_search)", 4503, 4513, 1464)}{icon_button(4513, "nickel/icons/osd_settings.png", "nickel/icons/osd_settings_bold.png",
             "ActivateWindow(1197)", 4512, 4514, 1550)}{icon_button(4514, "nickel/icons/osd_power.png", "nickel/icons/osd_power_bold.png",
             "ActivateWindow(1195)", 4513, "", 1636)}"""


def panel():
    """Titre, infos et résumé de l'élément au focus, en haut à gauche (par-dessus les rangées qui remontent).
    Résumé : aligné en haut, 139 px pour 4 lignes. Kodi dessine aussi la ligne suivante dès qu'elle commence dans la
    boîte, et le texte (Nickel_Body : pas de 33,75 px, glyphes de 28 px commençant 6 px sous le haut de la ligne)
    déborde : la boîte coupe entre le bas de la 4e ligne (136) et le haut de la 5e (142)."""
    return f"""		<control type="group">
			<visible>{ROWS_EFF}</visible>
			<control type="image">
				<left>80</left>
				<top>128</top>
				<width>560</width>
				<height>110</height>
				<aspectratio align="left" aligny="center">keep</aspectratio>
				<fadetime>0</fadetime>
				<texture>$VAR[Nickel_B_Logo]</texture>
			</control>
			<control type="label">
				<left>80</left>
				<top>150</top>
				<width>1100</width>
				<height>90</height>
				<aligny>center</aligny>
				<font>Nickel_Title</font>
				<textcolor>{WHITE}</textcolor>
				<label>$VAR[Nickel_B_Title]</label>
				<visible>$EXP[Nickel_B_No_Logo]</visible>
			</control>
			<control type="label">
				<left>80</left>
				<top>244</top>
				<width>1100</width>
				<height>40</height>
				<font>Nickel_Meta</font>
				<textcolor>nickel_text2</textcolor>
				<label>[UPPERCASE]$VAR[Nickel_B_Meta][/UPPERCASE]</label>
			</control>
			<control type="textbox">
				<left>80</left>
				<top>300</top>
				<width>1000</width>
				<height>139</height>
				<aligny>top</aligny>
				<font>Nickel_Body</font>
				<textcolor>nickel_text2</textcolor>
				<label>$VAR[Nickel_B_Plot]</label>
				<autoscroll delay="16000" time="4000" repeat="10000">true</autoscroll>
			</control>
		</control>
"""


def variables_and_sources():
    return variables() + "".join(CONTENT_VARS.values())


def variables():
    focusable = LIB + [GRID_ID, CAROUSEL_ID]

    # élément affiché par le panneau : (condition, conteneur), la première vraie l'emporte
    # groupes de conditions exclusives entre elles (dans l'ordre de priorité)
    groups = [[(f"Control.HasFocus({i})", i) for i in focusable],
              [(GRID, GRID_ID), (CAR_EFF, CAROUSEL_ID)],         # en-tête au focus : la grille, ou le carrousel
              # en-tête au focus après une rangée : l'élément de la rangée quittée (le bloc n'a pas bougé)
              [(f"String.IsEqual({P}(nickel_b_lastlib),{r}) + {full(r)}", r) for r in LIB],
              [(c, t) for c, t in first(CORE)]]
    sources = [x for g in groups for x in g]

    def field(name, tpl):
        vals = "".join(f'\t\t<value condition="{c}">{tpl.format(c=f"Container({t}).ListItem")}</value>\n'
                       for c, t in sources)
        return f'\t<variable name="{name}">\n{vals}\t</variable>\n'

    # titre en image (logo) quand l'élément affiché en a un : comme dans l'accès rapide
    # chaque groupe a son expression (Nickel_B_Src_n : une de ses conditions est vraie), reprise par référence
    src_exprs = "".join(f'\t<expression name="Nickel_B_Src_{k}">' + " | ".join(f"[{c}]" for c, _ in g) + "</expression>\n"
                        for k, g in enumerate(groups[:-1]))
    no_logo = " | ".join(
        "[" + " + ".join([f"!$EXP[Nickel_B_Src_{j}]" for j in range(k)]
                         + [f"[{c}]", f"String.IsEmpty(Container({t}).ListItem.Art(clearlogo))"])
        + "]" for k, g in enumerate(groups) for c, t in g)

    nothing_var = ('\t<variable name="Nickel_B_Nothing">\n'
                   f'\t\t<value condition="{SEARCH}">Aucun résultat pour « $INFO[{P}(nickel_b_search)] »</value>\n'
                   '\t\t<value condition="$EXP[Nickel_B_Empty_Rows]">Aucun titre dans cette catégorie</value>\n'
                   '\t\t<value>Aucun titre ne correspond à ces filtres</value>\n\t</variable>\n')
    empty_rows = " + ".join([ROWS_EFF] + [empty(r) for r in LIB])
    v = (f'\t<expression name="Nickel_B_Empty_Rows">{empty_rows}</expression>\n' + nothing_var + f'\t<expression name="Nickel_B_One_Row">{ONE_ROW}</expression>\n'
         f'\t<expression name="Nickel_Browse">{BROWSE}</expression>\n'
         f'\t<expression name="Nickel_Browse_Lib">{LIB_FOCUS}</expression>\n'
         f'\t<expression name="Nickel_Browse_Has_Rows">{BROWSE} + [{" | ".join(full(i) for i in LIB)}]</expression>\n')
    v += (f'\t<variable name="Nickel_B_Section_Label">\n'
          f'\t\t<value condition="{STREAM} + String.IsEqual({P}(nickel_b_scope),movie)">Films</value>\n'
          f'\t\t<value condition="{STREAM} + String.IsEqual({P}(nickel_b_scope),tv)">Séries</value>\n'
          '\t\t<value>$INFO[Container(3000).ListItem.Label]</value>\n\t</variable>\n')
    # pas de limite de titres : les rangées sont bornées par leur fenêtre de pages (3 pages, helper) ; la limite 256 / 257
    # (nickel_carousel_limit_<rangée>, posée par nickel_stream_page) ne sert qu'à faire recharger la rangée
    for rid in LIB:
        v += (f'\t<variable name="Nickel_B_Page_Limit_{rid}">\n'
              f'\t\t<value condition="{BROWSE} + {ROWS_VIEW}">$INFO[{P}(nickel_carousel_limit_{rid})]</value>\n'
              '\t\t<value>0</value>\n\t</variable>\n')
    v += (f'\t<expression name="Nickel_B_Paging">{PAGING}</expression>\n'
          '\t<variable name="Nickel_Home_Entry_Focus">\n'
          f'\t\t<value condition="$EXP[Nickel_B_Paging]">noop</value>\n'
          '\t\t<value>SetFocus(3000)</value>\n\t</variable>\n')
    v += field("Nickel_B_Fanart", "$INFO[{c}.Art(fanart)]")
    v += field("Nickel_B_Title", "$INFO[{c}.Label]")
    v += field("Nickel_B_Logo", "$INFO[{c}.Art(clearlogo)]")
    v += src_exprs + f'\t<expression name="Nickel_B_No_Logo">{no_logo}</expression>\n'
    v += field("Nickel_B_Meta", "$INFO[{c}.Property(nickel_kind),, / ]$INFO[{c}.Year]$INFO[{c}.Duration(mins), / , MIN]$INFO[{c}.Genre, / ]$INFO[{c}.Rating,   ★ ]")
    v += field("Nickel_B_Plot", "$INFO[{c}.Plot]")
    seen = [("unwatched", "Non vus"), ("watched", "Déjà vus"), ("later", "À voir"),
            ("fav", "Favoris")]
    seen_f = {"unwatched": "Non vues", "watched": "Déjà vues"}          # séries : au féminin
    v += ('\t<variable name="Nickel_B_Seen_Label">\n'
          + "".join(f'\t\t<value condition="{SERIES} + String.IsEqual({P}(nickel_b_seen),{k})">{lab}</value>\n'
                    for k, lab in seen_f.items())
          + "".join(f'\t\t<value condition="String.IsEqual({P}(nickel_b_seen),{k})">{lab}</value>\n' for k, lab in seen)
          + f"\t\t<value condition=\"{SERIES}\">Toutes</value>\n\t\t<value>Tous</value>\n\t</variable>\n")
    v += (f'\t<variable name="Nickel_B_Recent_Title">\n'
          f'\t\t<value condition="{STREAM}">$INFO[Window(home).Property(nickel_stream_tv_title)]</value>\n'
          f'\t\t<value condition="{SERIES}">Ajoutées récemment</value>\n'
          "\t\t<value>Ajoutés récemment</value>\n\t</variable>\n")
    for rid in LIB_PATHS:
        row = STREAM_ROWS.get(rid)
        if rid != 4702:
            v += (f'\t<variable name="Nickel_B_Title_{rid}">\n'
                  f'\t\t<value condition="{STREAM}">{row[0] if row else ""}</value>\n'
                  f'\t\t<value>$INFO[Container({rid}).ListItem.Property(nickel_genre)]</value>\n\t</variable>\n')
    v += (f'\t<variable name="Nickel_B_Genre_Label">\n\t\t<value condition="!String.IsEmpty({P}(nickel_b_genre))">'
          f'$INFO[{P}(nickel_b_genre)]</value>\n\t\t<value>Genres</value>\n\t</variable>\n')
    sorts = [("dateadded", "Date d'ajout"), ("lastplayed", "Dernière lecture"), ("year", "Année"), ("rating", "Note"),
             ("runtime", "Durée")]
    v += ('\t<variable name="Nickel_B_Sort_Value">\n'
          f'\t\t<value condition="{STREAM} + String.IsEqual({P}(nickel_b_sort),rating)">Note</value>\n'
          f'\t\t<value condition="{STREAM} + String.IsEqual({P}(nickel_b_sort),date)">Date de sortie</value>\n'
          f'\t\t<value condition="{STREAM}">Popularité</value>\n'
          + "".join(f'\t\t<value condition="String.IsEqual({P}(nickel_b_sort),{k})">{lab}</value>\n'
                    for k, lab in sorts)
          + "\t\t<value>Titre</value>\n\t</variable>\n")
    v += ('\t<variable name="Nickel_B_Sort_Label">\n'
          f'\t\t<value condition="!String.IsEmpty({P}(nickel_b_genre)) | !String.IsEmpty({P}(nickel_b_seen))">'
          '$VAR[Nickel_B_Sort_Value]</value>\n'
          '\t\t<value>Trier : $VAR[Nickel_B_Sort_Value]</value>\n\t</variable>\n')
    # titre de la liste filtrée : genre et / ou vus, sinon « Tous les films » (tri seul)
    # icône du choix en cours à la place du point devant chaque entrée de l'en-tête (comme l'en-tête de la fenêtre
    # Vidéos) : point pour Tous / Titre
    seen_icons = [("unwatched", "osd_unwatched_bold"), ("watched", "osd_watched_all_bold"),
                  ("later", "osd_bookmark_bold"), ("fav", "osd_star_bold")]
    sort_icons = [("dateadded", "osd_calendar_bold"), ("lastplayed", "osd_restart_bold"), ("year", "osd_calendar_bold"),
                  ("date", "osd_calendar_bold"),
                  ("rating", "osd_star_bold"), ("runtime", "osd_clock_bold")]
    for name, key, icons in (("Nickel_B_Sep_Seen", "seen", seen_icons), ("Nickel_B_Sep_Sort", "sort", sort_icons)):
        v += (f'\t<variable name="{name}">\n'
              + "".join(f'\t\t<value condition="String.IsEqual({P}(nickel_b_{key}),{k})">nickel/icons/{ic}.png</value>\n'
                        for k, ic in icons)
              + "\t\t<value>$VAR[Nickel_Slash_Texture]</value>\n\t</variable>\n")
    v += ('\t<variable name="Nickel_B_Sep_Genre">\n'
          f'\t\t<value condition="!String.IsEmpty({P}(nickel_b_genre_icon))">$INFO[{P}(nickel_b_genre_icon)]</value>\n'
          "\t\t<value>$VAR[Nickel_Slash_Texture]</value>\n\t</variable>\n")
    v += ('\t<variable name="Nickel_B_Main_Title">\n'
          f'\t\t<value condition="{SEARCH}">Recherche : $INFO[{P}(nickel_b_search)]</value>\n'
          f'\t\t<value condition="!String.IsEmpty({P}(nickel_b_genre)) + !String.IsEmpty({P}(nickel_b_seen))">'
          f'$INFO[{P}(nickel_b_genre)] / $VAR[Nickel_B_Seen_Label]</value>\n'
          f'\t\t<value condition="!String.IsEmpty({P}(nickel_b_genre))">$INFO[{P}(nickel_b_genre)]</value>\n'
          f'\t\t<value condition="!String.IsEmpty({P}(nickel_b_seen))">$VAR[Nickel_B_Seen_Label]</value>\n'
          f"\t\t<value condition=\"{STREAM}\">$INFO[Window(home).Property(nickel_stream_title)]</value>\n"
          f"\t\t<value condition=\"{SERIES}\">Toutes les séries</value>\n"
          "\t\t<value>Tous les films</value>\n\t</variable>\n")
    return v


def photo():
    """Fond de la présentation en rangées : sombre, avec l'image de l'élément au focus en haut à droite (1300 x 470,
    fondue vers la gauche et vers le bas). En venant de l'accès rapide, l'ensemble apparaît en fondu par-dessus sa
    photo. Grille : tout l'écran sombre."""
    dark = 'colordiffuse="nickel_bg"'
    return f"""			<control type="image">
				<width>1920</width>
				<height>1080</height>
				<texture {dark}>nickel/white.png</texture>
			</control>
			<control type="group">
				<visible>{ROWS_EFF}</visible>
				<control type="image">
					<left>620</left>
					<width>1300</width>
					<height>470</height>
					<aspectratio aligny="top">scale</aspectratio>
					<fadetime>400</fadetime>
					<texture background="true" colordiffuse="8CFFFFFF">$VAR[Nickel_B_Fanart]</texture>
				</control>
				<control type="image"><width>1920</width><height>260</height><texture colordiffuse="F00C0C0B">nickel/gradient_top.png</texture></control>
				<control type="image"><left>620</left><width>800</width><height>470</height><texture {dark}>nickel/gradient_left.png</texture></control>
				<control type="image"><top>300</top><width>1920</width><height>172</height><texture {dark}>nickel/gradient_bottom.png</texture></control>
			</control>
"""


def away(slide=0):
    """Hors de la bibliothèque (accès rapide, menu) : effacé et, pour les rangées et le texte, décalé vers le bas.
    En y entrant, l'animation s'inverse : les rangées montent à la suite de celles de l'accès rapide, le texte prend la
    place de celui de l'accès rapide, la photo s'assombrit là où elle sera cachée."""
    c = 'condition="!$EXP[Nickel_Browse_Lib]"'
    t = 'time="450" tween="cubic" easing="out"'
    # le fondu part vite vers l'effacement : à l'entrée (sens inverse), la bibliothèque n'apparaît qu'en fin de mouvement,
    # une fois l'accès rapide effacé (pas de titres superposés)
    out = (f'\t\t\t<animation effect="fade" start="100" end="0" time="450" tween="quadratic" easing="out" {c}>'
           f'Conditional</animation>\n')
    if slide:
        out += f'\t\t\t<animation effect="slide" end="0,{slide}" {t} {c}>Conditional</animation>\n'
    return out


def include():
    rows_block = block()             # pas de chevrons dans la présentation en rangées (choix de l'auteur, 2026-12-04)

    loaded = " + ".join(f"!Container({rid}).IsUpdating" for rid in LIB)
    empty_label = nothing(f"$EXP[Nickel_B_Empty_Rows] + {loaded}")

    def part(body, slide=0):
        return f"\t\t<control type=\"group\">\n{away(slide)}{body}\t\t</control>\n"
    return f"""	<!-- partie bibliothèque de l'interface des catégories (tools/gen_browse.py) : chargée dès que la catégorie est
	     choisie (une liste cachée ne charge pas son contenu) ; hors de la bibliothèque, chaque partie est effacée et
	     décalée, et y revient par une animation continue depuis l'accès rapide -->
	<include name="Nickel_Browse">
		<control type="group">
			<visible>$EXP[Nickel_Browse]</visible>
			<!-- le temps que les parties s'effacent (catégorie choisie dans le menu, ouverture de l'accueil) -->
			<animation effect="fade" start="0" end="100" delay="420" time="40">Visible</animation>
			<animation effect="fade" start="0" end="100" delay="420" time="40">WindowOpen</animation>
{part(photo())}{part(rows_block, 520)}{part(empty_label)}{part(panel(), 170)}{part(grid(), 520)}{part(carousel(), 520)}{part(header())}		</control>
	</include>
"""


def timers():
    """Retour d'un film, d'une fiche ou d'une série : la liste qui avait le focus le reprend (accès rapide compris)."""
    targets = QUICK + LIB + [GRID_ID, CAROUSEL_ID]
    stops = "".join(f'    <onstop condition="String.IsEqual({P}(nickel_b_last),{t}) + {full(t)}">SetFocus({t})</onstop>\n'
                    for t in targets)
    ready = " | ".join(f"[String.IsEqual({P}(nickel_b_last),{t}) + {full(t)}]" for t in targets)
    # Le menu principal et les accès rapides partagent la fenêtre de la recherche.
    # Leur rendre le focus termine la recherche, y compris via la touche Home.
    outside = " | ".join(f"Control.HasFocus({n})" for n in (3000, *QUICK))
    paging = f"{BROWSE} + String.IsEmpty({P}(nickel_paging_row)) + Window.IsActive(home) + !String.IsEmpty(ListItem.Property(nickel_window_target))"
    # L'accueil reste la même fenêtre pendant un changement d'onglet. Une fiche ou
    # un menu modal peut masquer la liste 3000 sans que l'utilisateur change d'onglet.
    # Le contrôle d'entrée peut recevoir le focus avant que 3000 soit prêt, ou pendant
    # la pagination. Reprendre dès que le menu peut recevoir le focus.
    entry_ready = (f"Window.IsActive(home) + Control.HasFocus(4010) + {full(3000)}"
                   f" + !System.HasActiveModalDialog + ![{PAGING}] + String.IsEmpty({P}(nickel_b_restore))")
    section_timers = ""
    for section in ("films", "series", "streaming"):
        selected = f"String.IsEqual({NAME},{section})"
        section_timers += (f"  <timer>\n    <name>nickel_quitte_{section}</name>\n"
                           f"    <start>Window.IsActive(home) + {selected}</start>\n"
                           f"    <stop>Window.IsActive(home) + !String.IsEmpty({NAME}) + !{selected}</stop>\n"
                           "    <onstop>RunScript(script.nickel.helper,action=nickel_browse_reset)</onstop>\n  </timer>\n")
    return ("  <!-- nickel_browse : généré par tools/gen_browse.py -->\n" + section_timers +
            "  <timer>\n    <name>nickel_episode_refresh</name>\n"
            "    <start>Window.IsActive(videos) + !System.HasActiveModalDialog + !Window.IsVisible(movieinformation) + !String.IsEmpty(Window(videos).Property(nickel_episode_refresh))</start>\n"
            "    <stop>String.IsEmpty(Window(videos).Property(nickel_episode_refresh))</stop>\n"
            "    <onstart>ClearProperty(nickel_episode_refresh,videos)</onstart>\n"
            "    <onstart>Container.Refresh</onstart>\n  </timer>\n"
            "  <timer>\n    <name>nickel_retour_fiche</name>\n"
            "    <start>Window.IsVisible(home) + Window.IsVisible(movieinformation)</start>\n"
            "    <stop>!Window.IsVisible(movieinformation)</stop>\n"
            f"    <onstart>SetProperty(nickel_info_origin,$INFO[{P}(nickel_b_last)],home)</onstart>\n"
            f"    <onstop condition=\"Window.IsActive(home) + !String.IsEmpty({P}(nickel_info_origin))\">RunScript(script.nickel.helper,action=nickel_info_return,row=$INFO[{P}(nickel_info_origin)])</onstop>\n  </timer>\n"
            "  <timer>\n    <name>nickel_entree_accueil</name>\n"
            f"    <start>{entry_ready}</start>\n    <stop>![{entry_ready}]</stop>\n"
            "    <onstart>SetFocus(3000)</onstart>\n  </timer>\n"
            "  <timer>\n    <name>nickel_carousel_window</name>\n"
            f"    <start>{paging}</start>\n    <stop>![{paging}]</stop>\n"
            "    <onstart>RunScript(script.nickel.helper,action=nickel_stream_page,row=$INFO[System.CurrentControlID])</onstart>\n  </timer>\n"
            "  <timer>\n    <name>nickel_fin_recherche</name>\n"
            f"    <start>{SEARCH} + Window.IsActive(home) + [{outside}]</start>\n"
            f"    <stop>{NO_SEARCH}</stop>\n"
            "    <onstart>ClearProperty(nickel_b_search_q,home)</onstart>\n"
            "    <onstart>ClearProperty(nickel_b_search,home)</onstart>\n  </timer>\n"
            "  <timer>\n    <name>nickel_browse_restore</name>\n"
            f"    <start reset=\"true\">Window.IsActive(home) + String.IsEqual({P}(nickel_b_restore),1)</start>\n"
            f"    <stop>{ready} | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(nickel_browse_restore),3)</stop>\n"
            + stops + "    <onstop>ClearProperty(nickel_b_restore,home)</onstop>\n  </timer>\n"
            "  <timer>\n    <name>nickel_from_lib</name>\n"
            f"    <start reset=\"true\">String.IsEqual({P}(nickel_from_lib),1)</start>\n"
            "    <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(nickel_from_lib),1)</stop>\n"
            "    <onstop>ClearProperty(nickel_from_lib,home)</onstop>\n  </timer>\n"
            "  <!-- fin nickel_browse -->\n")


def main():
    body = include()                     # avant les variables : include() enregistre les sources (CONTENT_VARS)
    (SKIN / "Nickel_Browse.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par tools/gen_browse.py : ne pas modifier à la main. -->\n'
        "<includes>\n" + variables_and_sources() + "\n" + body + "</includes>\n")
    tf = SKIN / "Timers.xml"
    t = tf.read_text()
    block_ = timers()
    if "<!-- nickel_browse :" in t:
        a = t.index("  <!-- nickel_browse :")
        b = t.index("  <!-- fin nickel_browse -->\n") + len("  <!-- fin nickel_browse -->\n")
        t = t[:a] + block_ + t[b:]
    else:
        t = t.replace("<timers>\n", "<timers>\n" + block_, 1)
    tf.write_text(t)
    print("ok")


if __name__ == "__main__":
    main()
