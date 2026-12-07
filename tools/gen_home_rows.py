#!/usr/bin/env python3
"""Accueil, Bas sous une entrée du menu (Films, Séries, TV, Streaming) : sélection rapide en rangées empilées.

  4599 Récent      TV seulement : les 12 dernières chaînes regardées
  4600 Reprendre   films / épisodes en cours ; Streaming : titres en cours ; TV : replays commencés
  4601 Plus tard   liste « Plus tard » du helper, filtrée sur l'entrée (TV : replay et chaînes)
  4602 Favoris     favoris, filtrés de même

Les rangées vides sont sautées (Haut / Bas) et repliées ; la rangée au focus est en bas de l'écran, la suivante
dépasse en dessous (indice qu'il y a autre chose). Bas sur la dernière rangée : l'action de l'entrée (bibliothèque).

Écrit skin.nickel/16x9/Nickel_Home_Rows.xml (variables, include Nickel_Home_Resume) et la navigation de la liste
3000 de Home.xml (entre les marqueurs nickel_home_rows). Usage : python3 -I tools/gen_home_rows.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # lancé avec python3 -I : dossier des outils
# interface des catégories, partie bibliothèque
from gen_browse import (BROWSE, CONTENT_VARS, FREE, LOCKED, lib_entry, section_content,  # noqa: E402
                        video_info_click)

SKIN = Path(__file__).resolve().parent.parent / "skin.nickel/16x9"
SECTION = "$INFO[Container(3000).ListItem.Property(name)]"
H = "plugin://script.nickel.helper/?"
ROWS = [
    (4599, "$VAR[Nickel_Quick_Title_4599]", f"{H}info=nickel_recent&amp;section={SECTION}"),
    (4600, "Reprendre",
     f"{H}info=nickel_resume&amp;section={SECTION}&amp;r=$INFO[Window(home).Property(nickel_rows_rev)]"),
    (4601, "Plus tard", f"{H}nickel=list&amp;kind=later&amp;section={SECTION}"),
    (4602, "Favoris", f"{H}nickel=list&amp;kind=fav&amp;section={SECTION}"),
]
IDS = [r[0] for r in ROWS]
LIBX = "$EXP[Nickel_Browse_Lib]"     # focus dans la partie bibliothèque (gen_browse.py)
STEP = 400                  # écart des rangées : le titre de la suivante passe sous les titres des affiches
FOCUS = "[" + " | ".join(f"Control.HasFocus({i})" for i in IDS) + "]"
QUICK_OK = ("[String.IsEqual(Container(3000).ListItem.Property(name),films) | "
            "String.IsEqual(Container(3000).ListItem.Property(name),series) | "
            "String.IsEqual(Container(3000).ListItem.Property(name),streaming)]")
# L'entrée choisie prend la main avant les rangées, même si un raccourci est déjà chargé.
def section(name):
    return f"String.IsEqual(Container(3000).ListItem.Property(name),{name})"


SETUP = " | ".join(
    [f"[{section(name)} + String.IsEmpty(Skin.String(Nickel_Lib_{name})) + !Library.HasContent({kind})]"
     for name, kind in (("films", "Movies"), ("series", "TVShows"))]
    + [f"[{section(name)} + String.IsEmpty(Skin.String(Nickel_App_{name}))]"
       for name in ("streaming", "youtube", "web")]
    + [f"[{section('tv')} + String.IsEmpty(Skin.String(Nickel_TV_Provider)) + !PVR.HasTVChannels]"])
DIRECT = " | ".join(
    ["$EXP[Nickel_First_Setup]"]
    + [f"[{section(name)} + !String.IsEmpty(Skin.String(Nickel_Lib_{name})) + "
       f"!String.IsEqual(Skin.String(Nickel_Lib_{name}),library)]" for name in ("films", "series")]
    + [f"[{section('streaming')} + !String.IsEqual(Skin.String(Nickel_App_streaming),nickel)]"])
ACTION = "$INFO[Container(3000).ListItem.Property(action)]"
CLEAR_LAST = ("ClearProperty(nickel_b_last,home)",)


def full(i):
    return f"Integer.IsGreater(Container({i}).NumItems,0)"


def empty(i):
    return f"!Integer.IsGreater(Container({i}).NumItems,0)"


def down_chain(tag, targets, extra=""):
    """Bas (ou OK) vers la première rangée non vide de targets ; après la dernière : la bibliothèque de la catégorie
    dans l'accueil (catégories servies par gen_browse.py), sinon l'action de l'entrée (fenêtre Vidéos, lanceurs)."""
    x = [extra] if extra else []
    act = "SetFocus({})" if tag == "onclick" else "{}"
    out = ""
    for k, t in enumerate(targets):
        cond = " + ".join([empty(y) for y in targets[:k]] + [full(t)] + x)
        out += f'\t\t\t<{tag} condition="{cond}">{act.format(t)}</{tag}>\n'
    pre = [empty(y) for y in targets] + x
    # entrée dans la bibliothèque depuis l'accès rapide : elle commence à sa première rangée
    out += f'\t\t\t<{tag} condition="{" + ".join(pre + [BROWSE])}">ClearProperty(nickel_b_lastlib,home)</{tag}>\n'
    for c, t in lib_entry(pre + [BROWSE]):
        out += f'\t\t\t<{tag} condition="{c}">{act.format(t)}</{tag}>\n'
    # Sans rangée, l'en-tête donne encore accès à la recherche et aux options.
    cond = " + ".join(pre + [BROWSE, "$EXP[Nickel_B_Empty_Rows]"])
    out += f'\t\t\t<{tag} condition="{cond}">{act.format(4499)}</{tag}>\n'
    # après la dernière rangée : l'action de l'entrée (Apps, TV, Web, YouTube : ouvre l'application)
    out += f'\t\t\t<{tag} condition="{" + ".join(pre + ["!" + BROWSE])}">{ACTION}</{tag}>\n'
    return out


def chain(tag, targets, fallback, before=(), extra=""):
    """Première rangée non vide de targets (dans l'ordre), sinon fallback (précédé des actions before).
    extra : condition ajoutée à chaque ligne. Les conditions sont évaluées avant d'exécuter : pas d'enchaînement."""
    out = ""
    x = f" + {extra}" if extra else ""
    act = "SetFocus({})" if tag == "onclick" else "{}"
    for k, t in enumerate(targets):
        cond = " + ".join([empty(y) for y in targets[:k]] + [full(t)])
        out += f'\t\t\t<{tag} condition="{cond}{x}">{act.format(t)}</{tag}>\n'
    cond = " + ".join(empty(y) for y in targets)
    for a in list(before) + [fallback]:
        out += (f'\t\t\t<{tag} condition="{cond}{x}">{a}</{tag}>\n' if targets else
                f'\t\t\t<{tag}{f" condition={chr(34)}{extra}{chr(34)}" if extra else ""}>{a}</{tag}>\n')
    return out


def per_row(tpl, default=""):
    """Valeurs d'une variable : rangée au focus."""
    out = "".join(f'\t\t<value condition="Control.HasFocus({i})">{tpl.format(c=f"Container({i}).ListItem")}</value>\n'
                  for i in IDS)
    return out + (f"\t\t<value>{default}</value>\n" if default else "")


def variables():
    head = """	<expression name="Nickel_Home_Rows_Focus">%s</expression>
	<expression name="Nickel_Has_Rows">%s</expression>
	<expression name="Nickel_Down_Opens">%s</expression>
""" % (FOCUS, " | ".join(full(i) for i in IDS) + " | $EXP[Nickel_Browse_Has_Rows]",
       # sans rangée, Bas lance l'entrée (Apps, TV, Web…) : chevron aussi
       f"!{QUICK_OK} + !String.IsEmpty(Container(3000).ListItem.Property(action))")
    head += f'\t<expression name="Nickel_First_Setup">{SETUP}</expression>\n'
    head += f'\t<expression name="Nickel_Direct_Entry">{DIRECT}</expression>\n'
    # première rangée : « Récent » (chaînes, pages), ou « Raccourcis » pour YouTube (rubriques de l'interface TV)
    v = ('\t<variable name="Nickel_Quick_Title_4599">\n'
         '\t\t<value condition="String.IsEqual(Container(3000).ListItem.Property(name),youtube)">Raccourcis</value>\n'
         '\t\t<value>Récent</value>\n\t</variable>\n')
    v += "\t<variable name=\"Nickel_Home_Background\">\n"
    for i in IDS:
        if i == 4599:                      # chaînes (Récent) : le fond reste celui des replays (Reprendre)
            continue
        c = f"Container({i}).ListItem"
        at = at_row(IDS.index(i))               # focus dans la bibliothèque : la photo de la rangée quittée reste
        for art in ('fanart', 'tvshow.fanart', 'thumb', 'poster'):
            v += f'\t\t<value condition="{at} + !String.IsEmpty({c}.Art({art}))">$INFO[{c}.Art({art})]</value>\n'
    # menu (aucune rangée au focus) : premier élément de Reprendre, sinon de Plus tard, sinon des Favoris (Récent :
    # logos de chaînes, pas de photo)
    for r in (4600, 4601, 4602):
        c = f"Container({r}).ListItemAbsolute(0)"
        for art in ('fanart', 'tvshow.fanart', 'thumb', 'poster'):
            v += f'\t\t<value condition="!String.IsEmpty({c}.Art({art}))">$INFO[{c}.Art({art})]</value>\n'
    v += '\t</variable>\n'
    v += "\t<variable name=\"Nickel_Resume_Logo\">\n"
    for i in IDS:
        c = f"Container({i}).ListItem"
        v += (f'\t\t<value condition="Control.HasFocus({i}) + !String.IsEmpty({c}.Art(clearlogo))">$INFO[{c}.Art(clearlogo)]</value>\n'
              f'\t\t<value condition="Control.HasFocus({i})">$INFO[{c}.Art(tvshow.clearlogo)]</value>\n')
    v += "\t</variable>\n\t<variable name=\"Nickel_Resume_Title\">\n"
    for i in IDS:
        c = f"Container({i}).ListItem"
        v += (f'\t\t<value condition="Control.HasFocus({i}) + String.IsEqual({c}.DBType,episode)">$INFO[{c}.TVShowTitle]</value>\n'
              f'\t\t<value condition="Control.HasFocus({i}) + !String.IsEmpty({c}.Title)">$INFO[{c}.Title]</value>\n'
              f'\t\t<value condition="Control.HasFocus({i})">$INFO[{c}.Label]</value>\n')
    v += "\t</variable>\n\t<variable name=\"Nickel_Resume_Meta\">\n"
    for i in IDS:
        c = f"Container({i}).ListItem"
        v += (f'\t\t<value condition="Control.HasFocus({i}) + String.IsEqual({c}.DBType,episode)">$INFO[{c}.Season,S, / ]'
              f'$INFO[{c}.Episode,É, / ]$INFO[{c}.Title,, / ]$INFO[{c}.Duration(mins),, MIN]</value>\n'
              # année / durée / genre, sans « / » en tête quand l'année ou la durée manque
              f'\t\t<value condition="Control.HasFocus({i}) + !String.IsEmpty({c}.Year)">$INFO[{c}.Year]'
              f'$INFO[{c}.Duration(mins), / , MIN]$INFO[{c}.Genre, / ]</value>\n'
              f'\t\t<value condition="Control.HasFocus({i}) + !String.IsEmpty({c}.Duration)">'
              f'$INFO[{c}.Duration(mins),, MIN]$INFO[{c}.Genre, / ]</value>\n'
              f'\t\t<value condition="Control.HasFocus({i})">$INFO[{c}.Genre]</value>\n')
    v += "\t</variable>\n\t<variable name=\"Nickel_Resume_Plot\">\n" + per_row("$INFO[{c}.Plot]") + "\t</variable>\n"
    # pas de logo pour l'élément au focus : le titre s'affiche en texte
    v += '\t<expression name="Nickel_Resume_No_Logo">' + " + ".join(
        f"[!Control.HasFocus({i}) | [String.IsEmpty(Container({i}).ListItem.Art(clearlogo)) + "
        f"String.IsEmpty(Container({i}).ListItem.Art(tvshow.clearlogo))]]" for i in IDS) + "</expression>\n"
    return head + v


def at_row(n):
    """Rangée n « courante » : au focus, ou, focus dans la bibliothèque, dernière rangée non vide (celle qu'on vient de
    quitter) : le bloc garde sa position et ses fondus pendant la transition, sans saut."""
    rid = IDS[n]
    return (f"[Control.HasFocus({rid}) | [{LIBX} + {full(rid)}" + "".join(f" + {empty(x)}" for x in IDS[n + 1:]) + "]]")


def rows(layouts):
    out = ""
    for n, (rid, title, path) in enumerate(ROWS):
        sections = {4599: ("tv", "web", "youtube"),
                    4600: ("films", "series", "tv", "youtube", "streaming"),
                    4601: ("films", "series", "tv", "streaming"),
                    4602: ("films", "series", "tv", "streaming", "web")}[rid]
        # rangée vide au-dessus : celle-ci remonte d'un cran ; une rangée plus bas au focus : celle-ci s'efface
        shifts = "".join(f'\t\t\t\t<animation effect="slide" end="0,-{STEP}" time="0" condition="{empty(IDS[k])}">'
                         f'Conditional</animation>\n' for k in range(n))
        fades = (f'\t\t\t\t<animation effect="fade" start="100" end="0" time="0" condition="!{at_row(n)}">'
                 'Conditional</animation>\n')
        mouse = ('\t\t\t\t\t<include condition="!Skin.String(Nickel_Mouse_Mode,move)">Nickel_Mouse_4600</include>\n'
                 if rid == 4600 else "")
        out += f"""			<control type="group">
				<top>{n * STEP}</top>
{shifts}{fades}				<control type="label">
					<top>-54</top>
					<width>600</width>
					<height>44</height>
					<font>Nickel_Heading</font>
					<textcolor>$VAR[Light_Color]</textcolor>
					<label>{title}</label>
					<visible>{full(rid)} + {FOCUS} + !$EXP[Infoscreen_IsVisible] + !$EXP[globalsearch_IsVisible]</visible>
					<animation effect="fade" start="0" end="100" time="350" delay="150">Visible</animation>
					<!-- un seul fondu « Hidden » : deux fondus à conditions opposées laissaient l'accès rapide invisible -->
					<animation effect="fade" start="100" end="0" time="150">Hidden</animation>
					<animation effect="slide" end="0,-520" time="450" tween="cubic" easing="out" condition="$EXP[Nickel_Browse_Lib]">Hidden</animation>
				</control>
				<control type="list" id="{rid}">
					<width>1840</width>
					<height>340</height>
					<orientation>horizontal</orientation>
					<scrolltime tween="cubic" easing="out">300</scrolltime>
{mouse}					<visible allowhiddenfocus="true">{FOCUS} + !$EXP[Infoscreen_IsVisible] + !$EXP[globalsearch_IsVisible]</visible>
					<animation effect="fade" start="0" end="100" time="350" delay="150">Visible</animation>
					<animation effect="slide" start="0,240" end="0,0" time="450" tween="cubic" easing="out" condition="!String.IsEqual(Window(home).Property(nickel_from_lib),1)">Visible</animation>
					<animation effect="slide" start="0,-520" end="0,0" time="450" tween="cubic" easing="out" condition="String.IsEqual(Window(home).Property(nickel_from_lib),1)">Visible</animation>
					<!-- un seul fondu « Hidden » : deux fondus à conditions opposées laissaient l'accès rapide invisible -->
					<animation effect="fade" start="100" end="0" time="150">Hidden</animation>
					<animation effect="slide" end="0,-520" time="450" tween="cubic" easing="out" condition="$EXP[Nickel_Browse_Lib]">Hidden</animation>
{chain("onup", IDS[:n][::-1], "3000", before=CLEAR_LAST, extra=FREE).replace(chr(9) * 3, chr(9) * 5)}{down_chain("ondown", IDS[n + 1:], extra=FREE).replace(chr(9) * 3, chr(9) * 5)}{LOCKED}					<!-- Retour : le menu principal (l'en-tête de l'accès rapide est celui du menu) ; filtres, tri et recherche de
					     la catégorie effacés (une autre catégorie peut être choisie) -->
					<onback>RunScript(script.nickel.helper,action=nickel_browse_reset)</onback>
					<onback>ClearProperty(nickel_b_last,home)</onback>
					<onback>SetFocus(3000)</onback>
					<onfocus>SetProperty(nickel_b_last,{rid},home)</onfocus>
{video_info_click(rid)}
{layouts}					{section_content(path, sections, name=f'Nickel_Quick_Content_{rid}')}
				</control>
			</control>
"""
    slides = ""
    for n, rid in enumerate(IDS):
        at = at_row(n)
        if n:
            # repositionnement immédiat (un glissement faisait passer les rangées sur la zone d'infos) ; les rangées
            # s'effacent et réapparaissent en fondu
            slides += (f'\t\t\t<animation effect="slide" end="0,-{n * STEP}" time="0" '
                       f'condition="{at}">Conditional</animation>\n')
            slides += "".join(f'\t\t\t<animation effect="slide" end="0,{STEP}" time="0" '
                              f'condition="{at} + {empty(IDS[k])}">Conditional</animation>\n'
                              for k in range(n))
    return slides, out


INFO = """	<!-- sélection rapide (tools/gen_home_rows.py) : menu en haut à gauche, infos du titre, rangées Reprendre / Plus tard / Favoris -->
	<include name="Nickel_Home_Resume">
		<control type="group">
			<visible>$EXP[Nickel_Home_Rows_Focus] + !$EXP[Infoscreen_IsVisible] + !$EXP[globalsearch_IsVisible]</visible>
			<animation effect="fade" start="0" end="100" time="350" delay="100">Visible</animation>
			<animation effect="slide" start="0,240" end="0,0" time="450" tween="cubic" easing="out" condition="!String.IsEqual(Window(home).Property(nickel_from_lib),1)">Visible</animation>
			<animation effect="slide" start="0,-170" end="0,0" time="450" tween="cubic" easing="out" condition="String.IsEqual(Window(home).Property(nickel_from_lib),1)">Visible</animation>
			<animation effect="fade" start="100" end="0" time="150">Hidden</animation>
			<animation effect="slide" end="0,-170" time="450" tween="cubic" easing="out" condition="$EXP[Nickel_Browse_Lib]">Hidden</animation>
			<control type="image">
				<left>80</left>
				<top>170</top>
				<width>620</width>
				<height>230</height>
				<aspectratio align="left" aligny="bottom">keep</aspectratio>
				<fadetime>0</fadetime>
				<texture>$VAR[Nickel_Resume_Logo]</texture>
			</control>
			<control type="label">
				<left>80</left>
				<top>250</top>
				<width>1100</width>
				<height>140</height>
				<aligny>bottom</aligny>
				<font>Nickel_Title</font>
				<textcolor>$VAR[Light_Color]</textcolor>
				<label>$VAR[Nickel_Resume_Title]</label>
				<visible>$EXP[Nickel_Resume_No_Logo]</visible>
			</control>
			<control type="label">
				<left>80</left>
				<top>430</top>
				<width>1100</width>
				<height>40</height>
				<font>Nickel_Meta</font>
				<textcolor>DDDAD4C6</textcolor>
				<label>[UPPERCASE]$VAR[Nickel_Resume_Meta][/UPPERCASE]</label>
			</control>
			<control type="textbox">
				<left>80</left>
				<top>478</top>
				<width>1100</width>
				<height>104</height>
				<aligny>top</aligny>
				<font>Nickel_Body</font>
				<textcolor>nickel_text2</textcolor>
				<label>$VAR[Nickel_Resume_Plot]</label>
				<autoscroll delay="13200" time="4400" repeat="10000">true</autoscroll>
			</control>
		</control>
"""
LAYOUTS = """					<itemlayout width="430" height="340">
						<include content="Nickel_Thumb_Art">
							<param name="texture" value="$VAR[Nickel_Row_Thumb]" />
							<param name="top" value="31" />
							<param name="width" value="400" />
							<param name="height" value="225" />
							<param name="corner" value="52" />
							<param name="corner_left" value="348" />
						</include>
						<control type="progress">
							<left>12</left>
							<top>234</top>
							<width>376</width>
							<height>10</height>
							<info>ListItem.PercentPlayed</info>
							<visible>Integer.IsGreater(ListItem.PercentPlayed,0)</visible>
							<texturebg border="5" colordiffuse="A0000000">nickel/flat_bar.png</texturebg>
							<midtexture border="5" colordiffuse="$VAR[Accent_Color]">nickel/flat_bar.png</midtexture>
						</control>
						<control type="label">
							<top>268</top>
							<width>400</width>
							<height>36</height>
							<font>Nickel_Row</font>
							<textcolor>nickel_text3</textcolor>
							<scroll>false</scroll>
							<label>$VAR[Nickel_Row_Label]</label>
						</control>
						<control type="label">
							<top>300</top>
							<width>400</width>
							<height>30</height>
							<font>Nickel_Row</font>
							<textcolor>nickel_faint</textcolor>
							<label>[UPPERCASE]$VAR[Nickel_Row_Label2][/UPPERCASE]</label>
						</control>
					</itemlayout>
					<focusedlayout width="486" height="340">
						<include content="Nickel_Thumb_Art">
							<param name="texture" value="$VAR[Nickel_Row_Thumb]" />
							<param name="top" value="0" />
							<param name="width" value="456" />
							<param name="height" value="256" />
							<param name="corner" value="59" />
							<param name="corner_left" value="397" />
						</include>
						<control type="progress">
							<left>12</left>
							<top>234</top>
							<width>432</width>
							<height>10</height>
							<info>ListItem.PercentPlayed</info>
							<visible>Integer.IsGreater(ListItem.PercentPlayed,0)</visible>
							<texturebg border="5" colordiffuse="A0000000">nickel/flat_bar.png</texturebg>
							<midtexture border="5" colordiffuse="$VAR[Accent_Color]">nickel/flat_bar.png</midtexture>
						</control>
						<control type="label">
							<top>268</top>
							<width>456</width>
							<height>40</height>
							<font>Nickel_Row_Focused</font>
							<textcolor>$VAR[Light_Color]</textcolor>
							<scroll>false</scroll>
							<label>$VAR[Nickel_Row_Label]</label>
						</control>
						<control type="label">
							<top>306</top>
							<width>456</width>
							<height>30</height>
							<font>Nickel_Row</font>
							<textcolor>nickel_text3</textcolor>
							<label>[UPPERCASE]$VAR[Nickel_Row_Label2][/UPPERCASE]</label>
						</control>
					</focusedlayout>
"""


BELOW = " | ".join(f"[Control.HasFocus({r}) + [{' | '.join(full(x) for x in IDS[k + 1:])}]]"
                  for k, r in enumerate(IDS[:-1]))


def badge(top, w, h):
    return f"""						<include content="Nickel_Poster_Markers">
							<param name="top" value="{top}" />
							<param name="width" value="{w}" />
							<param name="height" value="{h}" />
							<param name="badge_bottom" value="26" />
						</include>
"""


def main():
    layouts = (LAYOUTS.replace("\t\t\t\t\t</itemlayout>", badge(31, 400, 225) + "\t\t\t\t\t</itemlayout>")
               .replace("\t\t\t\t\t</focusedlayout>", badge(0, 456, 256) + "\t\t\t\t\t</focusedlayout>"))
    slides, body = rows(layouts)
    include = INFO + f"""		<control type="group">
			<left>80</left>
			<top>684</top>
			<!-- pas de <visible> ici : Kodi ne charge pas le contenu d'une liste dans un groupe caché -->
{slides}{body}		</control>
	</include>
"""
    (SKIN / "Nickel_Home_Rows.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par tools/gen_home_rows.py : ne pas modifier à la main. -->\n'
        "<includes>\n" + variables() + "".join(CONTENT_VARS.values()) + "\n" + include + "</includes>\n")
    # Home.xml : Bas sur le menu -> première rangée non vide, sinon l'action de l'entrée
    hx = (SKIN / "Home.xml").read_text()
    # menu 3000 : Bas -> première rangée non vide (sinon l'action de l'entrée) ; OK sur Films, Séries, Streaming : comme
    # Bas
    # depuis le menu, la dernière rangée retenue est oubliée (sinon le retour d'une application lancée par le menu
    # rendrait le focus à une rangée qui n'est plus affichée)
    menu_down = re.sub(r'(\t\t\t<ondown condition="([^"]*)">' + re.escape(ACTION) + '</ondown>\n)',
                       lambda m: f'\t\t\t<ondown condition="{m.group(2)}">{CLEAR_LAST[0]}</ondown>\n' + m.group(1),
                       down_chain("ondown", IDS, extra="!$EXP[Nickel_Direct_Entry]"))
    nav = ("\t\t\t<!-- nickel_home_nav : généré par tools/gen_home_rows.py -->\n"
           + f"\t\t\t<onclick>{CLEAR_LAST[0]}</onclick>\n"
           + f'\t\t\t<ondown condition="$EXP[Nickel_Direct_Entry]">{CLEAR_LAST[0]}</ondown>\n'
           + f'\t\t\t<ondown condition="$EXP[Nickel_Direct_Entry]">{ACTION}</ondown>\n'
           + f'\t\t\t<onclick condition="$EXP[Nickel_Direct_Entry]">{ACTION}</onclick>\n'
           + menu_down
           + down_chain("onclick", IDS, extra=QUICK_OK + " + !$EXP[Nickel_Direct_Entry]")
           + f'\t\t\t<onclick condition="!{QUICK_OK} + !$EXP[Nickel_Direct_Entry]">{ACTION}</onclick>\n'
           + "\t\t\t<!-- fin nickel_home_nav -->\n")
    if "<!-- nickel_home_nav" in hx:
        a = hx.index("\t\t\t<!-- nickel_home_nav")
        b = hx.index("<!-- fin nickel_home_nav -->\n") + len("<!-- fin nickel_home_nav -->\n")
    else:
        a = hx.index('\t\t\t<ondown condition="Integer.IsGreater(Container(', hx.index('<control type="list" id="3000">'))
        b = hx.index('</ondown>\n', hx.index('$INFO[Container(3000).ListItem.Property(action)]</ondown>', a) - 1) + len('</ondown>\n')
    hx = hx[:a] + nav + hx[b:]
    hx = re.sub(r'<param name="selected_visible" value="[^"]*" />', f'<param name="selected_visible" value="{FOCUS}" />', hx)
    (SKIN / "Home.xml").write_text(hx)
    # Timers.xml : ancien minuteur nickel_quick_return (Streaming dans la fenêtre Vidéos) retiré
    tf = SKIN / "Timers.xml"
    t = tf.read_text()
    if "<!-- nickel_quick_return" in t:
        a = t.index("  <!-- nickel_quick_return")
        b = t.index("  <!-- fin nickel_quick_return -->\n") + len("  <!-- fin nickel_quick_return -->\n")
        tf.write_text(t[:a] + t[b:])
    print("ok")


if __name__ == "__main__":
    main()
