#!/usr/bin/env python3
"""Génère les écrans de réglages Nickel (maquettes v3 07 et 08) :
  skin.nickel/16x9/Custom_1197_Nickel_Settings.xml   paramètres rapides (ouverts par la roue de l'accueil)
  skin.nickel/16x9/Custom_1198_Nickel_Appearance.xml apparence : couleur d'accent et séparateurs
Les valeurs affichées à droite des paramètres viennent de script.nickel.helper (action nickel_settings_values)."""
from pathlib import Path

SKIN = Path(__file__).resolve().parent.parent / "skin.nickel/16x9"
H = "RunScript(script.nickel.helper,action="

HEADER = """		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="nickel_bg">nickel/white.png</texture>
		</control>
		<!-- fond tournant des films (image tirée par le service du helper, comme sur l'accueil), voilé pour la lecture -->
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<aspectratio>scale</aspectratio>
			<fadetime>800</fadetime>
			<texture background="true">$INFO[Window(home).Property(background_global_fanart)]</texture>
		</control>
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="D20C0C0B">nickel/white.png</texture>
		</control>
		<control type="label">
			<left>80</left>
			<top>48</top>
			<width>1300</width>
			<height>64</height>
			<aligny>center</aligny>
			<font>Nickel_Bar_Title</font>
			<textcolor>$VAR[Light_Color]</textcolor>
			<label>{title}</label>
		</control>
		<control type="label">
			<right>80</right>
			<top>48</top>
			<width>240</width>
			<height>64</height>
			<align>right</align>
			<aligny>center</aligny>
			<font>Nickel_Clock</font>
			<textcolor>$VAR[Light_Color]</textcolor>
			<label>$INFO[System.Time]</label>
			<visible>!Window.IsVisible(busydialog) + !Window.IsVisible(busydialognocancel) + !Window.IsVisible(notification) + !Window.IsVisible(extendedprogressdialog)</visible>
		</control>
"""


def window(wid, comment, title, body, default, onload=""):
    window_id = f' id="{wid}"' if wid is not None else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!--
	{comment}
	Fichier généré par tools/gen_settings_dialogs.py : modifier le générateur, pas ce fichier.
-->
<window type="dialog"{window_id}>
	<defaultcontrol always="true">{default}</defaultcontrol>
	<zorder>1</zorder>
{onload}	<animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
	<animation effect="fade" start="100" end="0" time="160">WindowClose</animation>
	<controls>
{HEADER.format(title=title)}{body}	</controls>
</window>
"""


# ---------------------------------------------------------------- 07 paramètres rapides
SETTINGS = [
    ("Sous-titres", "$INFO[Window(home).Property(nickel_q_sub)]", [f"{H}nickel_pick_subtitles)"]),
    ("Langue audio", "$INFO[Window(home).Property(nickel_q_audio)]", [f"{H}nickel_pick_audio)"]),
    ("Son", "Volume et sortie audio", ["Dialog.Close(1197)", "ActivateWindow(systemsettings,audio)"]),
    ("Affichage", "$INFO[System.ScreenResolution]", ["Dialog.Close(1197)", "ActivateWindow(systemsettings,display)"]),
    ("Navigateur web", "$INFO[Window(home).Property(nickel_q_web)]", [f"{H}nickel_pick_browser)"]),
    ("Souris (air mouse)", "$INFO[Window(home).Property(nickel_q_mouse)]", [f"{H}nickel_pick_mouse)"]),
    ("Télécommande", "Fonctions des touches spéciales", [f"{H}nickel_remote_settings)"]),
    ("Paramètres de l’appareil", "Réseau, applications, stockage et télécommandes",
     ["StartAndroidActivity(,android.settings.SETTINGS)"], "System.Platform.Android"),
    ("Accueil Android TV", "Démarrage et bouton Home", [f"{H}nickel_android_home)"], "System.Platform.Android"),
    ("Menu principal", "Afficher, renommer, choisir bibliothèque ou application", ["ActivateWindow(1193)"]),
    ("Genres de Streaming", "Afficher ou masquer les carrousels par genre", [f"{H}nickel_stream_genres)"]),
    ("Écran de veille", "$INFO[Window(home).Property(nickel_q_saver)]", [f"{H}nickel_pick_screensaver)"]),
    ("Apparence", "Couleur d'accent, séparateurs", ["ActivateWindow(1198)"]),
    ("Extensions", "Mes extensions, installer, mettre à jour", ["Dialog.Close(1197)", "ActivateWindow(addonbrowser)"]),
    ("Tous les paramètres de Kodi…", "", ["Dialog.Close(1197)", "ActivateWindow(settings)"]),
]



def chevrons(lid, left, up_top, down_top, up="", down=""):
    """Chevrons haut / bas d'une liste plus longue que l'écran : choix cachés au-dessus, au-dessous."""
    up = up or f"Container({lid}).HasPrevious"
    down = down or f"Container({lid}).HasNext"
    out = ""
    for name, top, cond in (("up", up_top, up), ("down", down_top, down)):
        out += f"""		<control type="image">
			<left>{left}</left>
			<top>{top}</top>
			<width>48</width>
			<height>48</height>
			<texture colordiffuse="nickel_dim">nickel/icons/osd_chevron_{name}_bold.png</texture>
			<visible>{cond}</visible>
			<animation effect="fade" time="200">VisibleChange</animation>
		</control>
"""
    return out

def settings_list():
    items = ""
    for label, value, actions, *condition in SETTINGS:
        visible = f"\n\t\t\t\t\t\t<visible>{condition[0]}</visible>" if condition else ""
        clicks = "".join(f"\n\t\t\t\t\t\t<onclick>{a}</onclick>" for a in actions)
        items += f"""					<item>
						<label>{label}</label>
						<label2>{value}</label2>{visible}{clicks}
					</item>
"""

    def layout(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        if focused:
            labels = """					<control type="label">
						<width>1000</width>
						<height>110</height>
						<aligny>center</aligny>
						<font>Nickel_List_Focused</font>
						<textcolor>$VAR[Light_Color]</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>Control.HasFocus(9400)</visible>
					</control>
					<control type="label">
						<width>1000</width>
						<height>110</height>
						<aligny>center</aligny>
						<font>Nickel_List</font>
						<textcolor>nickel_dim</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>!Control.HasFocus(9400)</visible>
					</control>
"""
            valcolor = "$VAR[Light_Color]"
        else:
            labels = """					<control type="label">
						<width>1000</width>
						<height>110</height>
						<aligny>center</aligny>
						<font>Nickel_List</font>
						<textcolor>nickel_dim</textcolor>
						<label>$INFO[ListItem.Label]</label>
					</control>
"""
            valcolor = "nickel_dim"
        return f"""				<{tag} width="1760" height="110">
{labels}					<control type="label">
						<left>220</left>
						<width>880</width>
						<height>110</height>
						<align>right</align>
						<aligny>center</aligny>
						<font>Nickel_Filter</font>
						<textcolor>{valcolor}</textcolor>
						<label>$INFO[ListItem.Label2]</label>
					</control>
				</{tag}>
"""
    return f"""		<control type="list" id="9400">
			<left>80</left>
			<top>164</top>
			<width>1760</width>
			<!-- 8 lignes visibles au plus (le bas de l'écran est à 1080) : la liste défile au-delà -->
			<height>{110 * min(len(SETTINGS), 8)}</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
{layout(False)}{layout(True)}			<content>
{items}			</content>
		</control>
""" + chevrons(9400, 936, 112, 1032)


# ---------------------------------------------------------------- 21 menu principal (entrées configurables)
MENU = [("films", "Films"), ("series", "Séries"), ("tv", "TV"), ("streaming", "Streaming"), ("youtube", "YouTube"),
        ("web", "Web"), ("apps", "Apps")]


def menu_list():
    """Une ligne par entrée : nom (libellé choisi), interrupteur affiché / masqué, réglage actuel (helper :
    nickel_menu_details) ; OK : actions de l'entrée (nickel_menu_config)."""
    items = ""
    for name, _ in MENU:
        items += f"""					<item>
						<label>$VAR[Nickel_Menu_Label_{name}]</label>
						<label2>$VAR[Nickel_Menu_State_{name}]</label2>
						<property name="detail">$INFO[Window(home).Property(nickel_menu_detail_{name})]</property>
						<onclick>{H}nickel_menu_config,name={name})</onclick>
					</item>
"""

    return toggle_list(items)


def toggle_list(items=None, rows=7):
    """Liste à interrupteurs (rows lignes visibles) commune aux entrées statiques et aux genres chargés par le helper."""
    content = f"<content>\n{items}\t\t\t</content>" if items is not None else ""
    def layout(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        name_font, name_color = ("Nickel_List_Focused", "$VAR[Light_Color]") if focused else ("Nickel_List", "nickel_dim")
        hide = "String.IsEqual(ListItem.Label2,Masqué)"
        return f"""				<{tag} width="1760" height="96">
					<control type="label">
						<width>380</width>
						<height>96</height>
						<aligny>center</aligny>
						<font>{name_font}</font>
						<textcolor>{name_color}</textcolor>
						<label>$INFO[ListItem.Label]</label>
					</control>
					<!-- interrupteur : piste couleur d'accent et bouton à droite si l'entrée est affichée -->
					<control type="image">
						<left>400</left>
						<top>30</top>
						<width>72</width>
						<height>36</height>
						<texture colordiffuse="$VAR[Accent_Color]">nickel/toggle_track.png</texture>
						<visible>!{hide}</visible>
					</control>
					<control type="image">
						<left>400</left>
						<top>30</top>
						<width>72</width>
						<height>36</height>
						<texture colordiffuse="nickel_track">nickel/toggle_track.png</texture>
						<visible>{hide}</visible>
					</control>
					<control type="image">
						<left>440</left>
						<top>34</top>
						<width>28</width>
						<height>28</height>
						<texture colordiffuse="nickel_bg">nickel/toggle_knob.png</texture>
						<visible>!{hide}</visible>
					</control>
					<control type="image">
						<left>404</left>
						<top>34</top>
						<width>28</width>
						<height>28</height>
						<texture colordiffuse="nickel_text2">nickel/toggle_knob.png</texture>
						<visible>{hide}</visible>
					</control>
					<control type="label">
						<left>496</left>
						<width>170</width>
						<height>96</height>
						<aligny>center</aligny>
						<font>Nickel_Meta</font>
						<textcolor>nickel_dim</textcolor>
						<label>$INFO[ListItem.Label2]</label>
					</control>
					<control type="label">
						<left>680</left>
						<width>1080</width>
						<height>96</height>
						<aligny>center</aligny>
						<font>Nickel_Filter</font>
						<textcolor>{"$VAR[Light_Color]" if focused else "nickel_text2"}</textcolor>
						<label>$INFO[ListItem.Property(detail)]</label>
					</control>
				</{tag}>
"""
    return f"""		<control type="list" id="9500">
			<left>80</left>
			<top>164</top>
			<width>1760</width>
			<height>{96 * rows}</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
{layout(False)}{layout(True)}			{content}
		</control>
""" + chevrons(9500, 936, 112, 164 + 96 * rows + 4)


# ---------------------------------------------------------------- 08 apparence
ACCENTS = [  # nom, couleur ARGB (vide = nickel par défaut du skin) : grille de 16 pastilles (2 rangées)
    ("Nickel", "ffdad4c6", ""),
    ("Laiton", "ffc2a36b", "ffc2a36b"),
    ("Cuivre", "ffc98a5e", "ffc98a5e"),
    ("Bronze", "ffa97142", "ffa97142"),
    ("Or", "ffe8a13a", "ffe8a13a"),
    ("Corail", "ffe57a5a", "ffe57a5a"),
    ("Rouge", "ffd9534f", "ffd9534f"),
    ("Framboise", "ffc94f7c", "ffc94f7c"),
    ("Violet", "ff9a7fd1", "ff9a7fd1"),
    ("Lavande", "ffb7a6e0", "ffb7a6e0"),
    ("Acier bleu", "ff86a8d6", "ff86a8d6"),
    ("Bleu", "ff4f8fd9", "ff4f8fd9"),
    ("Turquoise", "ff4fb3a6", "ff4fb3a6"),
    ("Vert", "ff7fb069", "ff7fb069"),
]


SEP_OPTIONS = [  # réglage, libellé, valeurs (valeur, libellé) ; la première est celle par défaut
    ("Nickel_Sep_Shape", "Séparateur", [("slash", "barre oblique /"), ("dash", "tiret –"), ("star", "astérisque *"),
                                         ("dot", "point •"), ("square", "carré ■")]),
    ("Nickel_Sep_Weight", "Épaisseur", [("normal", "normale"), ("bold", "épaisse"), ("fine", "fine")]),
    ("Nickel_Sep_Size", "Taille", [("l", "grande"), ("m", "moyenne"), ("s", "petite")]),
]
SEP_DEFAULTS = [(k, v[0][0]) for k, _, v in SEP_OPTIONS]


def appearance_list():
    swatches = ""
    for name, color, value in ACCENTS:
        if value:
            clicks = (f"<onclick>Skin.SetString(User_Defined_Accent_Color,{value})</onclick>\n\t\t\t\t\t\t"
                      f"<onclick>{H}hex_contrast_check,hex={value})</onclick>")
        else:
            clicks = ("<onclick>Skin.Reset(User_Defined_Accent_Color)</onclick>\n\t\t\t\t\t\t"
                      "<onclick>Skin.Reset(Accent_Color_Contrast)</onclick>")
        swatches += f"""					<item>
						<label>{name}</label>
						<property name="swatch">{color}</property>
						<property name="current">$VAR[Nickel_Accent_Current_{name.replace(' ', '_')}]</property>
						{clicks}
					</item>
"""
    items = ""
    # couleur libre : sélecteur de couleurs de Kodi
    items += f"""					<item>
						<label>Couleur libre…</label>
						<property name="color">ffebedee</property>
						<property name="custom">true</property>
						<property name="current">$VAR[Nickel_Accent_Current_Custom]</property>
						<onclick>Skin.SetColor(User_Defined_Accent_Color,31410,dad4c6)</onclick>
						<onclick>{H}hex_contrast_check,hex=$INFO[Skin.String(User_Defined_Accent_Color)])</onclick>
					</item>
"""
    # séparateurs : forme, épaisseur, taille (chaque appui passe à la valeur suivante, la fenêtre se rouvre
    # pour rafraîchir l'aperçu : les listes statiques gardent les $VAR en cache)
    for pos, (key, label, values) in enumerate(SEP_OPTIONS, start=1):
        cycle = ""
        for i, (v, _) in enumerate(values):
            nxt = values[(i + 1) % len(values)][0]
            cur = (f"String.IsEqual(Skin.String({key}),{v})" if i else
                   f"[String.IsEmpty(Skin.String({key})) | String.IsEqual(Skin.String({key}),{v})]")
            if key != "Nickel_Sep_Shape" and i == 0:
                pass
            cycle += f"\n\t\t\t\t\t\t<onclick condition=\"{cur}\">Skin.SetString({key},{nxt})</onclick>"
        fill = "".join(f"\n\t\t\t\t\t\t<onclick condition=\"String.IsEmpty(Skin.String({k}))\">Skin.SetString({k},{d})</onclick>"
                       for k, d in SEP_DEFAULTS if k != key)
        items += f"""					<item>
						<label>{label}</label>
						<property name="kind">{key}</property>
						<property name="color">ffebedee</property>{cycle}{fill}
						<onclick>SetProperty(nickel_appearance_row,{pos},home)</onclick>
						<onclick>Dialog.Close(1198,true)</onclick>
						<onclick>ActivateWindow(1198)</onclick>
					</item>
"""
    variables = ""
    for name, color, value in ACCENTS:
        cond = (f"String.IsEqual(Skin.String(User_Defined_Accent_Color),{value})" if value
                else "String.IsEmpty(Skin.String(User_Defined_Accent_Color))")
        variables += f"""	<variable name="Nickel_Accent_Current_{name.replace(' ', '_')}">
		<value condition="{cond}">true</value>
	</variable>
"""
    known = " + ".join(f"!String.IsEqual(Skin.String(User_Defined_Accent_Color),{v})" for _, _, v in ACCENTS if v)
    variables += f"""	<variable name="Nickel_Accent_Current_Custom">
		<value condition="!String.IsEmpty(Skin.String(User_Defined_Accent_Color)) + {known}">true</value>
	</variable>
"""

    def layout(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        name_font = "Nickel_List_Focused" if focused else "Nickel_List"
        name_vis = "Control.HasFocus(9500)" if focused else "true"
        alt = ""
        if focused:
            alt = """					<control type="label">
						<left>70</left>
						<width>620</width>
						<height>84</height>
						<aligny>center</aligny>
						<font>Nickel_List</font>
						<textcolor>$VAR[Light_Color]</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>!Control.HasFocus(9500)</visible>
					</control>
"""
        return f"""				<{tag} width="1760" height="84">
					<control type="image">
						<top>22</top>
						<width>40</width>
						<height>40</height>
						<texture colordiffuse="$VAR[Light_Color]">nickel/icons/osd_watched_done_bold.png</texture>
						<visible>String.IsEqual(ListItem.Property(current),true)</visible>
					</control>
					<control type="label">
						<left>70</left>
						<width>620</width>
						<height>84</height>
						<aligny>center</aligny>
						<font>{name_font}</font>
						<textcolor>$VAR[Light_Color]</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>{name_vis}</visible>
					</control>
{alt}					<control type="label">
						<left>700</left>
						<width>1060</width>
						<height>84</height>
						<aligny>center</aligny>
						<font>Nickel_Body</font>
						<textcolor>nickel_dim</textcolor>
						<label>$VAR[Nickel_Accent_Sublabel]</label>
					</control>
				</{tag}>
"""
    # aperçu unique : boutons et séparateurs, barre, note, chevron, dans la couleur de la ligne au focus
    C = "$VAR[Nickel_Appearance_Preview_Color]"
    preview = f"""		<control type="group">
			<left>80</left>
			<top>150</top>
			<control type="image">
				<width>1760</width>
				<height>280</height>
				<texture colordiffuse="FF161615" border="10">nickel/badge.png</texture>
			</control>
			<control type="grouplist">
				<left>60</left>
				<top>40</top>
				<width>1200</width>
				<height>70</height>
				<orientation>horizontal</orientation>
				<itemgap>0</itemgap>
				<usecontrolcoords>true</usecontrolcoords>
				<control type="label">
					<width>auto</width>
					<height>70</height>
					<aligny>center</aligny>
					<font>Nickel_List_Focused</font>
					<textcolor>$VAR[Light_Color]</textcolor>
					<label>Lire</label>
				</control>
				<control type="image">
					<width>110</width>
					<height>46</height>
					<top>12</top>
					<aspectratio>keep</aspectratio>
					<texture colordiffuse="{C}">$VAR[Nickel_Slash_Texture]</texture>
				</control>
				<control type="label">
					<width>auto</width>
					<height>70</height>
					<aligny>center</aligny>
					<font>Nickel_List</font>
					<textcolor>nickel_dim</textcolor>
					<label>Reprendre</label>
				</control>
				<control type="image">
					<width>110</width>
					<height>46</height>
					<top>12</top>
					<aspectratio>keep</aspectratio>
					<texture colordiffuse="{C}">$VAR[Nickel_Slash_Texture]</texture>
				</control>
				<control type="label">
					<width>auto</width>
					<height>70</height>
					<aligny>center</aligny>
					<font>Nickel_List</font>
					<textcolor>nickel_dim</textcolor>
					<label>Bande-annonce</label>
				</control>
			</control>
			<control type="label">
				<left>1300</left>
				<top>40</top>
				<width>400</width>
				<height>70</height>
				<align>right</align>
				<aligny>center</aligny>
				<font>Nickel_List_Focused</font>
				<textcolor>{C}</textcolor>
				<label>★ 7.4</label>
			</control>
			<control type="label">
				<left>60</left>
				<top>150</top>
				<width>200</width>
				<height>40</height>
				<font>Nickel_OSD_Time</font>
				<textcolor>$VAR[Light_Color]</textcolor>
				<label>00:42:10</label>
			</control>
			<control type="label">
				<left>1500</left>
				<top>150</top>
				<width>200</width>
				<height>40</height>
				<align>right</align>
				<font>Nickel_OSD_Time</font>
				<textcolor>$VAR[Light_Color]</textcolor>
				<label>-01:12:05</label>
			</control>
			<control type="image">
				<left>60</left>
				<top>206</top>
				<width>1640</width>
				<height>10</height>
				<texture border="5" colordiffuse="nickel_track">nickel/flat_bar.png</texture>
			</control>
			<control type="image">
				<left>60</left>
				<top>206</top>
				<width>600</width>
				<height>10</height>
				<texture border="5" colordiffuse="{C}">$VAR[Nickel_Bar_Texture]</texture>
			</control>
			<control type="image">
				<left>846</left>
				<top>232</top>
				<width>68</width>
				<height>39</height>
				<texture colordiffuse="{C}">$VAR[Nickel_Chevron_Texture]</texture>
			</control>
		</control>
"""
    def sw(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        size = 76 if focused else 64
        off = 0 if focused else 6
        return f"""				<{tag} width="110" height="120">
					<control type="image">
						<left>{off}</left>
						<top>{off}</top>
						<width>{size}</width>
						<height>{size}</height>
						<texture colordiffuse="$INFO[ListItem.Property(swatch)]">$VAR[Nickel_Disc_Texture]</texture>
					</control>
					<control type="image">
						<left>22</left>
						<top>22</top>
						<width>32</width>
						<height>32</height>
						<texture colordiffuse="FF141414">nickel/icons/osd_watched_done_bold.png</texture>
						<visible>String.IsEqual(ListItem.Property(current),true)</visible>
					</control>
				</{tag}>
"""
    grid = f"""		<control type="label">
			<left>80</left>
			<top>446</top>
			<width>1200</width>
			<height>44</height>
			<font>Nickel_Heading</font>
			<textcolor>$VAR[Light_Color]</textcolor>
			<label>Couleur d'accent$INFO[Container(9510).ListItem.Label, : ]</label>
		</control>
		<control type="panel" id="9510">
			<left>80</left>
			<top>500</top>
			<width>1760</width>
			<height>120</height>
			<orientation>vertical</orientation>
			<ondown>9500</ondown>
{sw(False)}{sw(True)}			<content>
{swatches}			</content>
		</control>
"""
    lst = preview + grid + f"""		<control type="list" id="9500">
			<left>80</left>
			<top>640</top>
			<width>1760</width>
			<height>{84 * 5}</height>
			<onup>9510</onup>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
{layout(False)}{layout(True)}			<content>
{items}			</content>
		</control>
""" + chevrons(9500, 936, 596, 1032)
    return lst, variables



# ---------------------------------------------------------------- page Apps (extensions vidéo, gestion)
def apps_window():
    """Custom_1192_Nickel_Apps.xml : extensions vidéo (helper, nickel=apps), « Ajouter une extension » en dernier.
    Bouton à côté de l'horloge : mode gestion, engrenage (réglages) et poubelle (désinstaller) sur chaque ligne ;
    Droite / Gauche choisissent entre ouvrir, l'engrenage et la poubelle."""
    M = "!String.IsEmpty(Window(home).Property(nickel_apps_manage))"
    BTN = "Window(home).Property(nickel_app_btn)"
    ADD = "String.IsEqual(ListItem.Property(kind),add)"
    tool = f"{M} + !{ADD}"

    def icons(focused):
        out = ""
        for n, (name, ico) in enumerate((("settings", "osd_settings"), ("remove", "osd_delete"))):
            sel = f"Control.HasFocus(4530) + String.IsEqual({BTN},{name})"
            for vis, tex, col, sz in (((f"{sel}" if focused else "false"), f"{ico}_bold", "$VAR[Light_Color]", 52),
                                      ((f"![{sel}]" if focused else "true"), ico, "nickel_dim", 44)):
                out += f"""					<control type="image">
						<left>{900 + n * 96 + (52 - sz) // 2}</left>
						<top>{(72 - sz) // 2}</top>
						<width>{sz}</width>
						<height>{sz}</height>
						<texture colordiffuse="{col}">nickel/icons/{tex}.png</texture>
						<visible>{tool} + {vis}</visible>
					</control>
"""
        return out

    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        font = "Nickel_Section" if focused else "Nickel_Filter"
        color = "$VAR[Light_Color]" if focused else "nickel_dim"
        return f"""				<{tag} width="1100" height="72">
					<control type="label">
						<width>860</width>
						<height>72</height>
						<aligny>center</aligny>
						<font>{font if focused else "Nickel_Filter"}</font>
						<textcolor>{color}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>{"Control.HasFocus(4530)" if focused else "true"}</visible>
					</control>
""" + (f"""					<control type="label">
						<width>860</width>
						<height>72</height>
						<aligny>center</aligny>
						<font>Nickel_Filter</font>
						<textcolor>nickel_dim</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>!Control.HasFocus(4530)</visible>
					</control>
""" if focused else "") + icons(focused) + f"""				</{tag}>
"""

    H_ = "RunScript(script.nickel.helper,action="
    body = f"""		<control type="list" id="4530">
			<left>80</left>
			<top>164</top>
			<width>1100</width>
			<height>792</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
			<onup>4531</onup>
			<!-- conditions évaluées avant d'exécuter : pas d'enchaînement -->
			<onright condition="{tool} + String.IsEmpty({BTN})">SetProperty(nickel_app_btn,settings,home)</onright>
			<onright condition="{tool} + String.IsEqual({BTN},settings)">SetProperty(nickel_app_btn,remove,home)</onright>
			<onleft condition="String.IsEqual({BTN},remove)">SetProperty(nickel_app_btn,settings,home)</onleft>
			<onleft condition="String.IsEqual({BTN},settings)">ClearProperty(nickel_app_btn,home)</onleft>
			<onclick condition="{ADD}">{H_}nickel_add_addon)</onclick>
			<onclick condition="{tool} + String.IsEqual({BTN},settings)">Addon.OpenSettings($INFO[ListItem.Property(addonid)])</onclick>
			<onclick condition="{tool} + String.IsEqual({BTN},remove)">{H_}nickel_app_remove,id=$INFO[ListItem.Property(addonid)])</onclick>
			<onclick condition="[!{M} | String.IsEmpty({BTN})] + String.IsEqual(ListItem.Property(kind),plugin)">ActivateWindow(Videos,plugin://$INFO[ListItem.Property(addonid)]/,return)</onclick>
			<onclick condition="[!{M} | String.IsEmpty({BTN})] + String.IsEqual(ListItem.Property(kind),script)">RunAddon($INFO[ListItem.Property(addonid)])</onclick>
{lay(False)}{lay(True)}			<content target="videos">plugin://script.nickel.helper/?nickel=apps&amp;r=$INFO[Window(home).Property(nickel_apps_rev)]</content>
		</control>
""" + chevrons(4530, 606, 112, 960) + f"""		<!-- mode gestion : interrupteur à côté de l'horloge (piste couleur d'accent, bouton à droite quand il est actif) -->
		<control type="button" id="4531">
			<left>1548</left>
			<top>58</top>
			<width>80</width>
			<height>44</height>
			<texturenofocus />
			<texturefocus />
			<onclick condition="{M}">ClearProperty(nickel_apps_manage,home)</onclick>
			<onclick condition="{M}">ClearProperty(nickel_app_btn,home)</onclick>
			<onclick condition="!{M}">SetProperty(nickel_apps_manage,1,home)</onclick>
			<ondown>4530</ondown>
		</control>
		<control type="group">
			<left>1552</left>
			<top>62</top>
			<animation effect="zoom" start="100" end="125" center="1588,80" time="150" condition="Control.HasFocus(4531)">Conditional</animation>
			<control type="image">
				<width>72</width>
				<height>36</height>
				<texture colordiffuse="$VAR[Accent_Color]">nickel/toggle_track.png</texture>
				<visible>{M}</visible>
			</control>
			<control type="image">
				<width>72</width>
				<height>36</height>
				<texture colordiffuse="nickel_track">nickel/toggle_track.png</texture>
				<visible>!{M}</visible>
			</control>
			<control type="image">
				<left>40</left>
				<top>4</top>
				<width>28</width>
				<height>28</height>
				<texture colordiffuse="nickel_bg">nickel/toggle_knob.png</texture>
				<visible>{M}</visible>
			</control>
			<control type="image">
				<left>4</left>
				<top>4</top>
				<width>28</width>
				<height>28</height>
				<texture colordiffuse="{"$VAR[Light_Color]"}">nickel/toggle_knob.png</texture>
				<visible>!{M}</visible>
			</control>
		</control>
		<control type="group">
			<animation effect="fade" start="100" end="0" time="120" condition="Container(4530).Scrolling">Conditional</animation>
			<control type="image">
				<left>1260</left>
				<top>180</top>
				<width>580</width>
				<height>420</height>
				<aspectratio aligny="top">keep</aspectratio>
				<texture background="true">$INFO[Container(4530).ListItem.Art(thumb)]</texture>
			</control>
			<control type="textbox">
				<left>1260</left>
				<top>640</top>
				<width>580</width>
				<height>320</height>
				<font>Nickel_Row</font>
				<textcolor>nickel_text2</textcolor>
				<label>$INFO[Container(4530).ListItem.Plot]</label>
				<autoscroll delay="24300" time="2700" repeat="10000">true</autoscroll>
			</control>
		</control>
"""
    onload = (f"\t<onload>ClearProperty(nickel_apps_manage,home)</onload>\n\t<onload>ClearProperty(nickel_app_btn,home)</onload>\n"
              f"\t<onload>{H_}nickel_apps_refresh)</onload>\n")
    xml = window(1192, "Nickel : page Apps (extensions vidéo, ajouter, régler, supprimer).", "$VAR[Nickel_Menu_Label_apps]",
                 body, 4530, onload).replace('<window type="dialog" id="1192">', '<window type="window" id="1192">', 1)
    (SKIN / "Custom_1192_Nickel_Apps.xml").write_text(xml)

def main():
    apps_window()
    (SKIN / "Custom_1197_Nickel_Settings.xml").write_text(window(
        1197, "Nickel : paramètres rapides (maquette v3 07), ouverts par la roue de l'accueil : ActivateWindow(1197).",
        "Paramètres", settings_list(), 9400,
        onload=f"\t<onload>{H}nickel_settings_values)</onload>\n"))
    (SKIN / "Custom_1193_Nickel_Menu.xml").write_text(window(
        1193, "Nickel : menu principal (maquette v3 21) : afficher / masquer, renommer et configurer chaque entrée.",
        "Menu principal", menu_list(), 9500,
        onload=f"\t<onload>{H}nickel_menu_details)</onload>\n"))
    (SKIN / "Nickel_Stream_Genres.xml").write_text(window(
        None, "Genres visibles dans les carrousels de Streaming.", "Genres de Streaming", toggle_list(), 9500))
    lst, variables = appearance_list()
    # une option (métal, séparateur…) rouvre la fenêtre pour rafraîchir l'aperçu : la ligne est reprise au chargement
    # (les actions de chargement passent après le focus par défaut, un SetFocus juste après ActivateWindow non), sans
    # fondu d'ouverture
    row = "String.IsEqual(Window(home).Property(nickel_appearance_row),{})"
    reload = "".join(f'\t<onload condition="{row.format(n)}">SetFocus(9500,{n},absolute)</onload>\n'
                     for n in range(1, len(SEP_OPTIONS) + 1)) + "\t<onload>ClearProperty(nickel_appearance_row,home)</onload>\n"
    (SKIN / "Custom_1198_Nickel_Appearance.xml").write_text(window(
        1198, "Nickel : apparence (maquette v3 08) : couleur d'accent (préréglages ou couleur libre) et séparateurs.",
        "Apparence", lst, 9510, onload=reload).replace(
        '<animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>',
        '<animation effect="fade" start="0" end="100" time="200" condition="String.IsEmpty(Window(home).Property('
        'nickel_appearance_row))">WindowOpen</animation>', 1))
    (SKIN / "Nickel_Appearance_Variables.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- Généré par tools/gen_settings_dialogs.py : variables de l'écran Apparence (Custom_1198) -->
<includes>
{variables}	<variable name="Nickel_Appearance_Preview_Color">
		<value condition="Control.HasFocus(9510)">$INFO[Container(9510).ListItem.Property(swatch)]</value>
		<value>$VAR[Accent_Color]</value>
	</variable>
	<variable name="Nickel_Accent_Sublabel">
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Shape) + [String.IsEmpty(Skin.String(Nickel_Sep_Shape)) | String.IsEqual(Skin.String(Nickel_Sep_Shape),slash)]">barre oblique /</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Shape) + String.IsEqual(Skin.String(Nickel_Sep_Shape),dash)">tiret –</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Shape) + String.IsEqual(Skin.String(Nickel_Sep_Shape),star)">astérisque *</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Shape) + String.IsEqual(Skin.String(Nickel_Sep_Shape),dot)">point •</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Shape) + String.IsEqual(Skin.String(Nickel_Sep_Shape),square)">carré ■</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Weight) + [String.IsEmpty(Skin.String(Nickel_Sep_Weight)) | String.IsEqual(Skin.String(Nickel_Sep_Weight),normal)]">normale</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Weight) + String.IsEqual(Skin.String(Nickel_Sep_Weight),bold)">épaisse</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Weight) + String.IsEqual(Skin.String(Nickel_Sep_Weight),fine)">fine (contour pour • et ■)</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Size) + [String.IsEmpty(Skin.String(Nickel_Sep_Size)) | String.IsEqual(Skin.String(Nickel_Sep_Size),l)]">grande</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Size) + String.IsEqual(Skin.String(Nickel_Sep_Size),m)">moyenne</value>
		<value condition="String.IsEqual(ListItem.Property(kind),Nickel_Sep_Size) + String.IsEqual(Skin.String(Nickel_Sep_Size),s)">petite</value>
		<value condition="String.IsEqual(ListItem.Property(custom),true)">sélecteur de couleurs</value>
		<value condition="String.IsEqual(ListItem.Property(current),true)">couleur actuelle</value>
	</variable>
</includes>
""")
    print("ok")


if __name__ == "__main__":
    main()
