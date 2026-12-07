#!/usr/bin/env python3
"""Fenêtres Kodi au style Nickel (mêmes codes que la liste des genres et les écrans 1196-1198) :
  DialogSelect.xml        listes de choix de Kodi (Trier, vitesse, choix du helper, etc.)
  DialogSettings.xml      réglages de Kodi en dialogue (sous-titres, audio, vidéo pendant la lecture…)
  VideoOSDBookmarks.xml   chapitres et signets (vignettes 16:9 ; secours : images de chapitres de Jellyfin)
  Nickel_Dialog_Variables.xml  variables associées
Style : fond sombre plein écran, titre en haut à gauche, heure à droite, lignes grises, ligne au focus en blanc
et plus grande, boutons texte séparés par des « / » métal. Fichiers générés : modifier ce script."""
from pathlib import Path

SKIN = Path(__file__).resolve().parent.parent / "skin.nickel/16x9"
GREY = "nickel_dim"
WHITE = "$VAR[Light_Color]"


def header(title_xml, bg="nickel_bg"):
    return f"""		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="{bg}">nickel/white.png</texture>
		</control>
{title_xml}		<control type="label">
			<right>80</right>
			<top>48</top>
			<width>240</width>
			<height>64</height>
			<align>right</align>
			<aligny>center</aligny>
			<font>Nickel_Clock</font>
			<textcolor>{WHITE}</textcolor>
			<label>$INFO[System.Time]</label>
			<visible>!Window.IsVisible(busydialog) + !Window.IsVisible(busydialognocancel) + !Window.IsVisible(notification) + !Window.IsVisible(extendedprogressdialog)</visible>
		</control>
"""


def title(id_=None, label=""):
    ident = f' id="{id_}"' if id_ else ""
    lab = f"\n\t\t\t<label>{label}</label>" if label else ""
    return f"""		<control type="label"{ident}>
			<left>80</left>
			<top>48</top>
			<width>1500</width>
			<height>64</height>
			<aligny>center</aligny>
			<font>Nickel_Bar_Title</font>
			<textcolor>{WHITE}</textcolor>{lab}
		</control>
"""


def text_button(id_, label, extra=""):
    lab = f"\n\t\t\t\t<label>{label}</label>" if label else ""
    return f"""			<control type="button" id="{id_}">
				<width>auto</width>
				<height>70</height>
				<font>Nickel_Heading</font>{lab}
				<textcolor>nickel_dim</textcolor>
				<focusedcolor>{WHITE}</focusedcolor>
				<disabledcolor>nickel_track</disabledcolor>
				<texturefocus />
				<texturenofocus />
				<textoffsetx>0</textoffsetx>
				<aligny>center</aligny>
				<animation effect="zoom" start="100" end="122" center="auto" time="150">Focus</animation>
				<animation effect="zoom" start="122" end="100" center="auto" time="150">Unfocus</animation>{extra}
			</control>
"""


def slash(id_, visible="true"):
    return f"""			<control type="image" id="{id_}">
				<width>110</width>
				<height>44</height>
				<top>13</top>
				<aspectratio>keep</aspectratio>
				<texture colordiffuse="$VAR[Accent_Color]">$VAR[Nickel_Slash_Texture]</texture>
				<visible>{visible}</visible>
			</control>
"""


def window(comment, body, default, extra_head=""):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!--
	Nickel : {comment}
	Fichier généré par tools/gen_dialogs.py : modifier le générateur, pas ce fichier.
-->
<window>
{extra_head}	<defaultcontrol always="true">{default}</defaultcontrol>
	<animation effect="fade" start="0" end="100" time="180">WindowOpen</animation>
	<animation effect="fade" start="100" end="0" time="150">WindowClose</animation>
	<controls>
{body}	</controls>
</window>
"""


# ------------------------------------------------------------------ DialogSelect

def chevrons(lid, left, up_top, down_top, up="", down="", ids=(0, 0)):
    """Chevrons haut / bas d'une liste plus longue que l'écran : choix cachés au-dessus, au-dessous."""
    up = up or f"Container({lid}).HasPrevious"
    down = down or f"Container({lid}).HasNext"
    out = ""
    for name, top, cond, cid in (("up", up_top, up, ids[0]), ("down", down_top, down, ids[1])):
        out += f"""		<control type="image"{f' id="{cid}"' if cid else ''}>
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

def select_list(id_, detailed):
    h = 104 if detailed else 82
    th = 64 if detailed else h          # hauteur de la ligne de titre

    def label(left, font, color, vis):
        return f"""					<control type="label">
						<left>{left}</left>
						<width>1300</width>
						<height>{th}</height>
						<aligny>center</aligny>
						<font>{font}</font>
						<textcolor>{color}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>{vis}</visible>
					</control>
"""

    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        # aligné sur le titre du menu ; icône devant le choix (fournie par le menu, ou d'après le nom du tri) : le libellé
        # se décale. Pas de coche : le choix en cours est mis en avant par le focus à l'ouverture
        main = ""
        for has_icon, left in (("$EXP[Nickel_Select_Has_Icon]", 68), ("!$EXP[Nickel_Select_Has_Icon]", 0)):
            if focused:
                main += label(left, "Nickel_List_Focused", WHITE, f"{has_icon} + Control.HasFocus({id_})")
                main += label(left, "Nickel_List", GREY, f"{has_icon} + !Control.HasFocus({id_})")
            else:
                main += label(left, "Nickel_List", GREY, has_icon)
        icon = f"""					<control type="image">
						<left>0</left>
						<top>{th // 2 - 24}</top>
						<width>48</width>
						<height>48</height>
						<aspectratio>keep</aspectratio>
						<texture colordiffuse="{WHITE if focused else GREY}">$VAR[Nickel_Select_Icon]</texture>
						<visible>$EXP[Nickel_Select_Has_Icon]</visible>
					</control>
"""
        sub = ""
        if detailed:
            sub = f"""					<control type="label">
						<left>0</left>
						<top>60</top>
						<width>1300</width>
						<height>36</height>
						<font>Nickel_Row</font>
						<textcolor>nickel_faint</textcolor>
						<label>$INFO[ListItem.Label2]</label>
					</control>
"""
        return f"""				<{tag} width="1500" height="{h}">
{icon}{main}{sub}				</{tag}>
"""
    return f"""		<control type="list" id="{id_}">
			<left>80</left>
			<top>164</top>
			<width>1500</width>
			<height>{h * (8 if detailed else 9)}</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
			<onright>9001</onright>
			<ondown>9001</ondown>
{lay(False)}{lay(True)}		</control>
""" + chevrons(id_, 806, 112, 168 + h * (8 if detailed else 9), f"Control.IsVisible({id_}) + Container({id_}).HasPrevious",
               f"Control.IsVisible({id_}) + Container({id_}).HasNext")


def dialog_select():
    head = """	<onload condition="String.IsEqual(Window(home).Property(SelectDialog),Active)">SetProperty(SelectDialog,Active2,home)</onload>
	<onload condition="String.IsEmpty(Window(home).Property(SelectDialog))">SetProperty(SelectDialog,Active,home)</onload>
	<onunload condition="String.IsEqual(Window(home).Property(SelectDialog),Active)">ClearProperty(SelectDialog,home)</onunload>
	<onunload condition="String.IsEqual(Window(home).Property(SelectDialog),Active2)">SetProperty(SelectDialog,Active,home)</onunload>
	<onunload>ClearProperty(nickel_blur,home)</onunload>
	<zorder>2</zorder>
"""
    buttons = f"""		<control type="grouplist" id="9001">
			<left>80</left>
			<top>960</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<onup condition="Control.IsVisible(3)">3</onup>
			<onup condition="Control.IsVisible(6)">6</onup>
{text_button(5, "")}{slash(9091, "Control.IsVisible(5) + Control.IsVisible(8)")}{text_button(8, "")}{slash(9092, "[Control.IsVisible(5) | Control.IsVisible(8)]")}{text_button(7, "$LOCALIZE[222]")}		</control>
"""
    # fond : l'écran capturé juste avant le menu et flouté par le helper (_nickel_blur_screen), assombri ; sans capture
    # (menus ouverts par Kodi, ou avant que le flou soit prêt), un fond sombre presque opaque : le texte de l'écran
    # dessous ne se superpose pas à celui du menu
    blur = """		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="E60C0C0B">nickel/white.png</texture>
		</control>
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<aspectratio>scale</aspectratio>
			<fadetime>300</fadetime>
			<texture background="true">$INFO[Window(home).Property(nickel_blur)]</texture>
		</control>
"""
    body = blur + header(title(1), bg="A80C0C0B") + """		<control type="label" id="2">
			<visible>false</visible>
		</control>
""" + select_list(3, False) + select_list(6, True) + buttons
    (SKIN / "DialogSelect.xml").write_text(window(
        "listes de choix de Kodi (Trier, vitesse, choix du helper…), au style de la liste des genres.",
        body, 3, head))


# ------------------------------------------------------------------ DialogSettings
def settings_controls(w=1500):
    """Modèles que Kodi recopie pour chaque réglage (ids imposés par Kodi)."""
    row = f"""				<width>{w}</width>
				<height>82</height>
				<font>Nickel_List</font>
				<textcolor>{GREY}</textcolor>
				<focusedcolor>{WHITE}</focusedcolor>
				<disabledcolor>nickel_track</disabledcolor>
				<textoffsetx>0</textoffsetx>
				<aligny>center</aligny>"""
    return f"""		<control type="button" id="7">
{row}
				<label2 />
				<textcolor2>{GREY}</textcolor2>
				<texturefocus />
				<texturenofocus />
			</control>
		<control type="radiobutton" id="8">
{row}
				<texturefocus />
				<texturenofocus />
				<radioposx>{w - 40}</radioposx>
				<radiowidth>40</radiowidth>
				<radioheight>40</radioheight>
				<textureradioonfocus colordiffuse="{WHITE}">nickel/icons/osd_watched_done_bold.png</textureradioonfocus>
				<textureradioonnofocus colordiffuse="{GREY}">nickel/icons/osd_watched_done.png</textureradioonnofocus>
				<textureradioofffocus colordiffuse="{WHITE}">nickel/icons/osd_watched_none_bold.png</textureradioofffocus>
				<textureradiooffnofocus colordiffuse="{GREY}">nickel/icons/osd_watched_none.png</textureradiooffnofocus>
				<textureradioondisabled colordiffuse="nickel_track">nickel/icons/osd_watched_done.png</textureradioondisabled>
				<textureradiooffdisabled colordiffuse="nickel_track">nickel/icons/osd_watched_none.png</textureradiooffdisabled>
			</control>
		<control type="spincontrolex" id="9">
{row}
				<texturefocus />
				<texturenofocus />
				<textureup />
				<textureupfocus />
				<texturedown />
				<texturedownfocus />
				<textureupdisabled />
				<texturedowndisabled />
				<spinwidth>1</spinwidth>
				<spinheight>1</spinheight>
				<reverse>true</reverse>
			</control>
		<control type="image" id="11">
				<width>{w}</width>
				<height>24</height>
				<texture />
			</control>
		<control type="edit" id="12">
{row}
				<texturefocus />
				<texturenofocus />
			</control>
		<control type="sliderex" id="13">
{row}
				<texturefocus />
				<texturenofocus />
				<sliderwidth>420</sliderwidth>
				<sliderheight>28</sliderheight>
				<texturesliderbar border="5,0,5,0" colordiffuse="nickel_disabled">nickel/slider_track.png</texturesliderbar>
				<textureslidernib colordiffuse="$VAR[Accent_Color]">nickel/slider_nib.png</textureslidernib>
				<textureslidernibfocus colordiffuse="{WHITE}">nickel/slider_nib.png</textureslidernibfocus>
			</control>
		<control type="label" id="14">
				<width>{w}</width>
				<height>70</height>
				<aligny>bottom</aligny>
				<font>Nickel_Meta</font>
				<textcolor>nickel_faint</textcolor>
			</control>
"""


def dialog_settings():
    hide = ("![Window.IsVisible(shutdownmenu) | Window.IsVisible(sliderdialog) | Window.IsVisible(yesnodialog) | "
            "Window.IsTopMost(selectdialog) | Window.IsTopMost(filebrowser) | Window.IsVisible(subtitlesearch) | "
            "Window.IsVisible(virtualkeyboard) | Window.IsVisible(addonsettings)]")
    body = f"""		<control type="group">
			<visible>{hide}</visible>
{header(title(2))}			<control type="grouplist" id="5">
				<left>80</left>
				<top>150</top>
				<width>1500</width>
				<height>790</height>
				<orientation>vertical</orientation>
				<itemgap>0</itemgap>
				<onright>9001</onright>
				<ondown>9001</ondown>
				<pagecontrol>60</pagecontrol>
			</control>
""" + chevrons(5, 806, 102, 944).replace(chr(10) + chr(9) + chr(9), chr(10) + chr(9) + chr(9) + chr(9)) + f"""			<control type="scrollbar" id="60">
				<left>1830</left>
				<top>150</top>
				<width>4</width>
				<height>790</height>
				<texturesliderbackground colordiffuse="30EBEDEE">nickel/white.png</texturesliderbackground>
				<texturesliderbar colordiffuse="90EBEDEE">nickel/white.png</texturesliderbar>
				<texturesliderbarfocus colordiffuse="{WHITE}">nickel/white.png</texturesliderbarfocus>
				<orientation>vertical</orientation>
				<showonepage>false</showonepage>
				<onleft>5</onleft>
			</control>
			<control type="grouplist" id="9001">
				<left>80</left>
				<top>960</top>
				<width>1760</width>
				<height>70</height>
				<orientation>horizontal</orientation>
				<itemgap>0</itemgap>
				<usecontrolcoords>true</usecontrolcoords>
				<onup>5</onup>
{text_button(28, "$LOCALIZE[186]")}{slash(9091, "Control.IsVisible(28) + [Control.IsVisible(30) | Control.IsVisible(29)]")}{text_button(30, "")}{slash(9092, "Control.IsVisible(30) + Control.IsVisible(29)")}{text_button(29, "$LOCALIZE[222]")}			</control>
		</control>
"""
    # les modèles sont des contrôles cachés de la fenêtre (Kodi les masque et les recopie)
    body = settings_controls().replace("\n\t\t\t", "\n\t\t\t") + body
    (SKIN / "DialogSettings.xml").write_text(window(
        "réglages de Kodi en dialogue (osdsubtitlesettings, osdaudiosettings, osdvideosettings, etc.).",
        body, 5, "\t<zorder>2</zorder>\n"))


# ------------------------------------------------------------------ chapitres et signets
def bookmarks():
    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        w, h = (480, 270) if focused else (400, 225)
        top = 0 if focused else 22
        lab_font = "Nickel_Heading" if focused else "Nickel_Row"
        lab_col = WHITE if focused else GREY
        vis = f"\n\t\t\t\t\t\t<visible>Control.HasFocus(11)</visible>" if focused else ""
        alt = ""
        if focused:
            alt = f"""					<control type="label">
						<top>{top + h + 14}</top>
						<width>{w}</width>
						<height>40</height>
						<font>Nickel_Row</font>
						<textcolor>{GREY}</textcolor>
						<label>$VAR[Nickel_Chapter_Label]</label>
						<visible>!Control.HasFocus(11)</visible>
					</control>
"""
        return f"""				<{tag} width="{w + 40}" height="360">
					<control type="image">
						<top>{top}</top>
						<width>{w}</width>
						<height>{h}</height>
						<texture colordiffuse="nickel_key">nickel/white.png</texture>
					</control>
					<control type="image">
						<top>{top}</top>
						<width>{w}</width>
						<height>{h}</height>
						<aspectratio>scale</aspectratio>
						<texture background="true">$VAR[Nickel_Chapter_Thumb]</texture>
					</control>
					<control type="label">
						<top>{top + h + 14}</top>
						<width>{w}</width>
						<height>40</height>
						<font>{lab_font}</font>
						<textcolor>{lab_col}</textcolor>
						<label>$VAR[Nickel_Chapter_Label]</label>{vis}
					</control>
{alt}					<control type="label">
						<top>{top + h + 54}</top>
						<width>{w}</width>
						<height>34</height>
						<font>Nickel_Row</font>
						<textcolor>nickel_faint</textcolor>
						<label>$INFO[ListItem.Label2]</label>
					</control>
				</{tag}>
"""
    body = f"""		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="8C0C0C0B">nickel/white.png</texture>
		</control>
		<control type="image">
			<top>380</top>
			<width>1920</width>
			<height>700</height>
			<texture colordiffuse="F80C0C0B">nickel/gradient_bottom.png</texture>
		</control>
		<control type="label">
			<left>80</left>
			<top>560</top>
			<width>1200</width>
			<height>60</height>
			<aligny>center</aligny>
			<font>Nickel_OSD_Title</font>
			<textcolor>{WHITE}</textcolor>
			<label>Chapitres</label>
		</control>
		<control type="label">
			<left>80</left>
			<top>700</top>
			<width>1200</width>
			<height>60</height>
			<aligny>center</aligny>
			<font>Nickel_List</font>
			<textcolor>{GREY}</textcolor>
			<label>Ce fichier n'a ni chapitre ni signet.</label>
			<visible>Integer.IsEqual(Container(11).NumItems,0)</visible>
		</control>
		<control type="fixedlist" id="11">
			<left>80</left>
			<top>640</top>
			<width>1840</width>
			<height>360</height>
			<orientation>horizontal</orientation>
			<focusposition>0</focusposition>
			<movement>2</movement>
			<scrolltime tween="cubic" easing="out">300</scrolltime>
			<ondown>9001</ondown>
{lay(False)}{lay(True)}		</control>
		<control type="grouplist" id="9001">
			<left>80</left>
			<top>990</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<onup>11</onup>
{text_button(2, "Ajouter un signet")}{slash(9091)}{text_button(3, "Effacer les signets")}{text_button(4, "", chr(10) + chr(9)*4 + "<visible>false</visible>")}		</control>
"""
    (SKIN / "VideoOSDBookmarks.xml").write_text(window(
        "chapitres et signets pendant la lecture (ouverts par l'icône chapitres du lecteur).",
        body, 11, "\t<onload>RunScript(script.nickel.helper,action=nickel_streams)</onload>\n"))


def variables():
    thumbs = "".join(
        f"""		<value condition="Integer.IsEqual(ListItem.CurrentItem,{i + 1}) + !String.IsEmpty(Window(home).Property(nickel_jf_id))">http://127.0.0.1:8096/Items/$INFO[Window(home).Property(nickel_jf_id)]/Images/Chapter/{i}</value>
""" for i in range(60))
    chap = "".join(
        f"""		<value condition="String.StartsWith(ListItem.Label,Chapter) + Integer.IsEqual(ListItem.CurrentItem,{i + 1})">Chapitre {i + 1}</value>
""" for i in range(60))
    (SKIN / "Nickel_Dialog_Variables.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- Généré par tools/gen_dialogs.py -->
<includes>
	<!-- vignette de chapitre : image de chapitre de Jellyfin (index = position - 1 ; Kodi ne sait pas extraire
	     les vignettes d'un flux Jellyfin), sinon celle de Kodi (fichiers locaux) -->
	<variable name="Nickel_Chapter_Thumb">
{thumbs}		<value>$INFO[ListItem.Thumb]</value>
	</variable>
	<variable name="Nickel_Chapter_Label">
{chap}		<value>$INFO[ListItem.Label]</value>
	</variable>
	<variable name="Nickel_Bg_Interval_Label">
		<value condition="Skin.String(Background_Interval,300)">5 minutes</value>
		<value condition="Skin.String(Background_Interval,600)">10 minutes</value>
		<value condition="Skin.String(Background_Interval,900)">15 minutes</value>
		<value condition="Skin.String(Background_Interval,1800)">30 minutes</value>
		<value>1 minute</value>
	</variable>
{search_variables()}	<!-- titre du menu contextuel : élément au focus de la fenêtre dessous (programme du guide, film, extension…) -->
	<variable name="Nickel_Context_Title">
		<value condition="!String.IsEmpty(ListItem.Title)">$INFO[ListItem.Title]</value>
		<value condition="!String.IsEmpty(ListItem.Label) + !String.IsEqual(ListItem.Label,..)">$INFO[ListItem.Label]</value>
		<value condition="Window.IsVisible(tvguide) + !String.IsEmpty(Container.ListItem.Title)">$INFO[Container.ListItem.Title]</value>
		<value condition="!String.IsEmpty(Container.ListItem.Label) + !String.IsEqual(Container.ListItem.Label,..)">$INFO[Container.ListItem.Label]</value>
		<value>Options</value>
	</variable>
</includes>
""")


# ------------------------------------------------------------------ DialogConfirm (oui/non, OK, progression)
def dialog_confirm():
    hide = ("!Window.Is(progressdialog) | [!Window.IsVisible(shutdownmenu) + !Window.IsVisible(selectdialog) + "
            "![Window.Is(progressdialog) + [Window.IsActive(yesnodialog) | Window.IsActive(okdialog)]]]")
    body = f"""		<control type="group">
			<visible>{hide}</visible>
			<control type="image">
				<width>1920</width>
				<height>1080</height>
				<texture colordiffuse="EC0C0C0B">nickel/white.png</texture>
			</control>
			<control type="grouplist">
				<left>80</left>
				<top>300</top>
				<width>1500</width>
				<height>560</height>
				<orientation>vertical</orientation>
				<itemgap>20</itemgap>
				<control type="textbox" id="1">
					<width>1500</width>
					<height max="200">auto</height>
					<font>Nickel_OSD_Title</font>
					<textcolor>{WHITE}</textcolor>
					<label>$INFO[Control.GetLabel(1)]$INFO[System.Progressbar,  ,%]</label>
				</control>
				<control type="textbox" id="9">
					<width>1500</width>
					<height max="320">auto</height>
					<font>Nickel_List</font>
					<textcolor>nickel_text2</textcolor>
				</control>
			</control>
			<control type="progress" id="20">
				<left>80</left>
				<top>880</top>
				<width>800</width>
				<height>10</height>
				<texturebg border="5" colordiffuse="nickel_disabled">nickel/flat_bar.png</texturebg>
				<midtexture border="5" colordiffuse="$VAR[Accent_Color]">nickel/flat_bar.png</midtexture>
			</control>
			<control type="grouplist" id="9001">
				<left>80</left>
				<top>930</top>
				<width>1760</width>
				<height>70</height>
				<orientation>horizontal</orientation>
				<itemgap>0</itemgap>
				<usecontrolcoords>true</usecontrolcoords>
{text_button(10, "")}{slash(9091, "Control.IsVisible(10) + [Control.IsVisible(11) | Control.IsVisible(12)]")}{text_button(11, "")}{slash(9092, "Control.IsVisible(11) + Control.IsVisible(12)")}{text_button(12, "")}			</control>
		</control>
"""
    head = ("\t<onunload condition=\"String.IsEmpty(Window(Home).Property(SkinInitStarted))\">"
            "ReplaceWindow(Startup.xml)</onunload>\n\t<zorder>3</zorder>\n")
    (SKIN / "DialogConfirm.xml").write_text(window(
        "boîtes de confirmation de Kodi (oui / non, OK, progression), au style Nickel.", body, 9001, head))


# ------------------------------------------------------------------ paramètres de Kodi (Settings, SettingsCategory, AddonSettings)
KODI_SECTIONS = [  # libellé, description, action
    ("Lecteur", "Vidéos, musique, langues, sous-titres, disques", "ActivateWindow(playersettings)"),
    ("Médias", "Bibliothèque, vidéos, musique, images", "ActivateWindow(mediasettings)"),
    ("TV en direct", "Guide, chaînes, enregistrements", "ActivateWindow(pvrsettings)"),
    ("Services", "Partage, contrôle à distance, météo", "ActivateWindow(servicesettings)"),
    ("Interface", "Langue, région, skin, économiseur d'écran", "ActivateWindow(interfacesettings)"),
    ("Système", "Affichage, audio, entrées, alimentation, journal", "ActivateWindow(systemsettings)"),
    ("Extensions", "Mes extensions, installer, mettre à jour", "ActivateWindow(addonbrowser)"),
    ("Gestionnaire de fichiers", "Sources et fichiers", "ActivateWindow(filemanager)"),
    ("Informations système", "Matériel, stockage, réseau, versions", "ActivateWindow(systeminfo)"),
    ("Journal des évènements", "Notifications et erreurs récentes", "ActivateWindow(eventlog)"),
    ("Réglages du skin", "Apparence, menu de l'accueil, fonds d'écran", "ActivateWindow(skinsettings)"),
]


def text_rows(list_id, items, width=1500, top=150, rows=8):
    h = 108
    content = "".join(f"""				<item>
					<label>{l}</label>
					<label2>{d}</label2>
					<onclick>{a}</onclick>
				</item>
""" for l, d, a in items)

    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        lines = ""
        if focused:
            lines += f"""					<control type="label">
						<width>{width}</width>
						<height>58</height>
						<aligny>bottom</aligny>
						<font>Nickel_List_Focused</font>
						<textcolor>{WHITE}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>Control.HasFocus({list_id})</visible>
					</control>
"""
        vis = f"!Control.HasFocus({list_id})" if focused else "true"
        lines += f"""					<control type="label">
						<width>{width}</width>
						<height>58</height>
						<aligny>bottom</aligny>
						<font>Nickel_List</font>
						<textcolor>{GREY}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>{vis}</visible>
					</control>
					<control type="label">
						<top>64</top>
						<width>{width}</width>
						<height>32</height>
						<font>Nickel_Row</font>
						<textcolor>{'nickel_text3' if focused else 'nickel_faint'}</textcolor>
						<label>$INFO[ListItem.Label2]</label>
					</control>
"""
        return f"""			<{tag} width="{width}" height="{h}">
{lines}			</{tag}>
"""
    return f"""		<control type="list" id="{list_id}">
			<left>80</left>
			<top>{top}</top>
			<width>{width}</width>
			<height>{h * rows}</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
{lay(False)}{lay(True)}			<content>
{content}			</content>
		</control>
""" + chevrons(list_id, 80 + width // 2 - 24, top - 48, top + h * rows + 4)


def kodi_settings_home():
    body = header(title(None, "Paramètres de Kodi"), bg="nickel_bg") + text_rows(9600, KODI_SECTIONS, rows=8)
    (SKIN / "Settings.xml").write_text(window(
        "accueil des paramètres de Kodi (« Tous les paramètres de Kodi… ») : sections de Kodi en liste, comme ses réglages.",
        body, 9600, "\t<backgroundcolor>nickel_bg</backgroundcolor>\n"))


def category_button():
    """Modèle 10 : rubrique de la colonne de gauche (rubrique en cours en blanc)."""
    return f"""		<control type="togglebutton" id="10">
				<width>420</width>
				<height>76</height>
				<font>Nickel_List</font>
				<textcolor>{GREY}</textcolor>
				<focusedcolor>{WHITE}</focusedcolor>
				<textoffsetx>0</textoffsetx>
				<aligny>center</aligny>
				<texturefocus />
				<texturenofocus />
				<alttexturefocus />
				<alttexturenofocus />
				<alttextcolor>{WHITE}</alttextcolor>
			</control>
"""


def two_columns(buttons_xml, desc_left=600):
    """Rubriques à gauche (3), réglages à droite (5), description en bas (6)."""
    return (settings_controls(1240) + category_button() + header(title(2), bg="nickel_bg") + f"""		<control type="grouplist" id="3">
			<left>80</left>
			<top>150</top>
			<width>420</width>
			<height>780</height>
			<orientation>vertical</orientation>
			<itemgap>0</itemgap>
			<onright>5</onright>
		</control>
		<control type="image">
			<left>540</left>
			<top>160</top>
			<width>2</width>
			<height>740</height>
			<texture colordiffuse="nickel_line">nickel/white.png</texture>
		</control>
		<control type="grouplist" id="5">
			<left>600</left>
			<top>150</top>
			<width>1240</width>
			<height>780</height>
			<orientation>vertical</orientation>
			<itemgap>0</itemgap>
			<onleft>3</onleft>
			<ondown>9001</ondown>
			<pagecontrol>61</pagecontrol>
		</control>
		<!-- fondu en bas de la liste : pas de ligne coupée net au bord -->
		<control type="image">
			<left>600</left>
			<top>870</top>
			<width>1240</width>
			<height>62</height>
			<texture colordiffuse="nickel_bg">nickel/gradient_bottom.png</texture>
		</control>
		<control type="scrollbar" id="61">
			<left>1866</left>
			<top>150</top>
			<width>4</width>
			<height>780</height>
			<texturesliderbackground colordiffuse="nickel_line">nickel/white.png</texturesliderbackground>
			<texturesliderbar colordiffuse="nickel_faint">nickel/white.png</texturesliderbar>
			<texturesliderbarfocus colordiffuse="{WHITE}">nickel/white.png</texturesliderbarfocus>
			<orientation>vertical</orientation>
			<showonepage>false</showonepage>
			<onleft>5</onleft>
		</control>
""" + chevrons(3, 266, 102, 934) + chevrons(5, 1196, 102, 934) + f"""		<control type="textbox" id="6">
			<left>{desc_left}</left>
			<top>950</top>
			<width>1000</width>
			<height>90</height>
			<font>Nickel_Row</font>
			<textcolor>nickel_faint</textcolor>
		</control>
{buttons_xml}""")


def settings_category():
    extra = chr(10) + chr(9) * 4 + "<onclick>settingslevelchange</onclick>"
    level = f"""		<control type="grouplist" id="9001">
			<right>80</right>
			<top>970</top>
			<width>700</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<align>right</align>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<onup>5</onup>
{text_button(20, "", extra)}		</control>
"""
    (SKIN / "SettingsCategory.xml").write_text(window(
        "pages de réglages de Kodi (Lecteur, Médias, Système…) : rubriques à gauche, réglages à droite, niveau en bas.",
        two_columns(level), 3, "\t<backgroundcolor>nickel_bg</backgroundcolor>\n"))


def addon_settings():
    buttons = f"""		<control type="grouplist" id="9001">
			<left>600</left>
			<top>960</top>
			<width>1240</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<align>right</align>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<onup>5</onup>
{text_button(28, "$LOCALIZE[186]")}{slash(9091)}{text_button(30, "Par défaut")}{slash(9092)}{text_button(29, "$LOCALIZE[222]")}		</control>
"""
    (SKIN / "DialogAddonSettings.xml").write_text(window(
        "réglages d'une extension (extensions vidéo…), au style des paramètres Nickel.",
        two_columns(buttons, desc_left=80), 3, "\t<zorder>2</zorder>\n"))


# ------------------------------------------------------------------ menu contextuel
def context_menu():
    """Menu contextuel de Kodi : comme Copacetic, la vraie liste 996 est cachée et ses boutons sont recopiés en
    libellés (gris au repos, blanc gras et plus grand au focus), sur fond plein avec le titre de l'élément."""
    rows = "".join(f"""			<control type="label">
				<width>1300</width>
				<height>76</height>
				<aligny>center</aligny>
				<font>Nickel_List</font>
				<textcolor>{GREY}</textcolor>
				<label>$INFO[Control.GetLabel({i})]</label>
				<visible>Control.IsVisible({i}) + !Control.HasFocus({i})</visible>
			</control>
			<control type="label">
				<width>1300</width>
				<height>76</height>
				<aligny>center</aligny>
				<font>Nickel_List_Focused</font>
				<textcolor>{WHITE}</textcolor>
				<label>$INFO[Control.GetLabel({i})]</label>
				<visible>Control.IsVisible({i}) + Control.HasFocus({i})</visible>
			</control>
""" for i in [4015, 4016, 4017, 4018] + list(range(1001, 1021)))
    title_xml = f"""		<control type="label">
			<left>80</left>
			<top>48</top>
			<width>1500</width>
			<height>64</height>
			<aligny>center</aligny>
			<font>Nickel_OSD_Title</font>
			<textcolor>{WHITE}</textcolor>
			<label>$VAR[Nickel_Context_Title]</label>
		</control>
"""
    special = (Path(__file__).resolve().parent / "context_special_buttons.xml").read_text()
    body = header(title_xml) + f"""		<control type="grouplist">
			<left>80</left>
			<top>150</top>
			<width>1300</width>
			<height>900</height>
			<orientation>vertical</orientation>
			<itemgap>0</itemgap>
{rows}		</control>
		<control type="grouplist" id="996">
			<visible allowhiddenfocus="true">false</visible>
			<onleft>Close</onleft>
			<onright>Close</onright>
{special}			<control type="button" id="1000">
				<texturefocus />
				<texturenofocus />
			</control>
		</control>
"""
    (SKIN / "DialogContextMenu.xml").write_text(window(
        "menu contextuel de Kodi (touche Menu ou appui long), au style des listes Nickel.", body, 996,
        "\t<zorder>2</zorder>\n"))


# ------------------------------------------------------------------ journal des évènements (absent de Copacetic)
def event_log():
    """Fenêtre eventlog de Kodi : liste 50 (évènement, description, date), boutons Effacer (10) et Niveau (11)."""
    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        font = "Nickel_List_Focused" if focused else "Nickel_List"
        col = WHITE if focused else GREY
        vis = "\n\t\t\t\t\t\t<visible>Control.HasFocus(50)</visible>" if focused else ""
        rest = ""
        if focused:
            rest = f"""					<control type="label">
						<width>1500</width>
						<height>58</height>
						<aligny>bottom</aligny>
						<font>Nickel_List</font>
						<textcolor>{GREY}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>!Control.HasFocus(50)</visible>
					</control>
"""
        return f"""			<{tag} width="1760" height="108">
					<control type="label">
						<width>1500</width>
						<height>58</height>
						<aligny>bottom</aligny>
						<font>{font}</font>
						<textcolor>{col}</textcolor>
						<label>$INFO[ListItem.Label]</label>{vis}
					</control>
{rest}					<control type="label">
						<top>64</top>
						<width>1500</width>
						<height>32</height>
						<font>Nickel_Row</font>
						<textcolor>{'nickel_text3' if focused else 'nickel_faint'}</textcolor>
						<label>$INFO[ListItem.Label2]$INFO[ListItem.Property(Event.Description), / ]</label>
					</control>
			</{tag}>
"""
    body = header(title(None, "Journal des évènements")) + f"""		<control type="list" id="50">
			<viewtype label="Liste">list</viewtype>
			<left>80</left>
			<top>150</top>
			<width>1760</width>
			<height>756</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
			<ondown>9001</ondown>
{lay(False)}{lay(True)}		</control>
""" + chevrons(50, 936, 102, 910) + f"""		<control type="label">
			<left>80</left>
			<top>180</top>
			<width>1500</width>
			<height>60</height>
			<font>Nickel_List</font>
			<textcolor>{GREY}</textcolor>
			<label>Aucun évènement.</label>
			<visible>Integer.IsEqual(Container(50).NumItems,0)</visible>
		</control>
		<control type="grouplist" id="9001">
			<left>80</left>
			<top>960</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
			<onup>50</onup>
{text_button(10, "Tout effacer")}{text_button(11, "", chr(10) + chr(9)*4 + "<visible>false</visible>")}		</control>
"""
    (SKIN / "EventLog.xml").write_text(window(
        "journal des évènements de Kodi (notifications, erreurs d'extensions), absent de Copacetic.", body, 50,
        "\t<views>50</views>\n\t<backgroundcolor>nickel_bg</backgroundcolor>\n"))


# ------------------------------------------------------------------ infos d'un programme du guide / d'un enregistrement
def pvr_info():
    """DialogPVRInfo (pvrguideinfo, pvrrecordinginfo) : titre, chaîne et horaires, image, résumé ; boutons de Kodi
    (5 regarder, 10 lire, 8 lire l'enregistrement, 6 enregistrer, 9 programmer, 11 rappel, 4 trouver les mêmes)
    séparés par des « / » ; Kodi masque ceux qui ne s'appliquent pas et nomme 6, 9 et 11."""
    order = [(5, "Regarder"), (10, "Lire"), (8, "Lire l'enregistrement"), (6, ""), (9, ""), (11, ""), (4, "Trouver les mêmes")]
    btns = ""
    for n, (bid, lab) in enumerate(order):
        if n:
            before = " | ".join(f"Control.IsVisible({b})" for b, _ in order[:n])
            btns += slash(9090 + n, f"Control.IsVisible({bid}) + [{before}]")
        btns += text_button(bid, lab)
    title_xml = f"""		<control type="label">
			<left>80</left>
			<top>48</top>
			<width>1500</width>
			<height>64</height>
			<aligny>center</aligny>
			<font>Nickel_OSD_Title</font>
			<textcolor>{WHITE}</textcolor>
			<label>$INFO[ListItem.Title]</label>
		</control>
"""
    body = header(title_xml) + f"""		<control type="label">
			<left>80</left>
			<top>116</top>
			<width>1500</width>
			<height>40</height>
			<font>Nickel_Meta</font>
			<textcolor>nickel_text2</textcolor>
			<label>[UPPERCASE]$INFO[ListItem.ChannelName]$INFO[ListItem.Date, / ]$INFO[ListItem.Duration(mins), / , MIN]$INFO[ListItem.Genre, / ][/UPPERCASE]</label>
		</control>
		<control type="label">
			<left>80</left>
			<top>170</top>
			<width>1000</width>
			<height>44</height>
			<font>Nickel_Heading</font>
			<textcolor>nickel_text3</textcolor>
			<label>$INFO[ListItem.EpisodeName]</label>
		</control>
		<control type="textbox">
			<left>80</left>
			<top>230</top>
			<width>1000</width>
			<height>612</height>
			<aligny>top</aligny>
			<font>Nickel_Body</font>
			<textcolor>nickel_text2</textcolor>
			<label>$INFO[ListItem.Plot]</label>
			<autoscroll delay="72000" time="4000" repeat="10000">true</autoscroll>
		</control>
		<control type="image">
			<left>1160</left>
			<top>180</top>
			<width>680</width>
			<height>520</height>
			<aspectratio aligny="top">keep</aspectratio>
			<texture background="true">$INFO[ListItem.Icon]</texture>
		</control>
		<control type="grouplist" id="9001">
			<left>80</left>
			<top>960</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
{btns}			<control type="button" id="7">
				<visible>false</visible>
			</control>
		</control>
"""
    (SKIN / "DialogPVRInfo.xml").write_text(window(
        "infos d'un programme du guide ou d'un enregistrement, au style de la fiche Nickel.", body, 9001,
        "\t<zorder>2</zorder>\n"))


# ------------------------------------------------------------------ fiche d'une extension
def addon_info():
    """DialogAddonInfo : nom, auteur et version, description, icône ; boutons de Kodi (12 ouvrir, 9 configurer,
    8 mettre à jour, 7 activer/désactiver, 6 installer/désinstaller, 10 dépendances, 14 versions) séparés par
    des « / » ; Kodi nomme 12, 6 et 7 et masque ce qui ne s'applique pas."""
    order = [(12, ""), (9, "Configurer"), (8, "Mettre à jour"), (7, ""), (6, ""), (10, "Dépendances"), (14, "Versions")]
    btns = ""
    for n, (bid, lab) in enumerate(order):
        if n:
            before = " | ".join(f"Control.IsVisible({b})" for b, _ in order[:n])
            btns += slash(9090 + n, f"Control.IsVisible({bid}) + [{before}]")
        btns += text_button(bid, lab)
    title_xml = f"""		<control type="label">
			<left>80</left>
			<top>48</top>
			<width>1500</width>
			<height>64</height>
			<aligny>center</aligny>
			<font>Nickel_OSD_Title</font>
			<textcolor>{WHITE}</textcolor>
			<label>$INFO[ListItem.AddonName]</label>
		</control>
"""
    body = header(title_xml) + f"""		<control type="label">
			<left>80</left>
			<top>116</top>
			<width>1500</width>
			<height>40</height>
			<font>Nickel_Meta</font>
			<textcolor>nickel_text2</textcolor>
			<label>[UPPERCASE]$INFO[ListItem.AddonCreator]$INFO[ListItem.AddonVersion, / VERSION ]$INFO[ListItem.AddonInstallDate, / INSTALLÉE LE ][/UPPERCASE]</label>
		</control>
		<control type="label">
			<left>80</left>
			<top>170</top>
			<width>1000</width>
			<height>44</height>
			<font>Nickel_Heading</font>
			<textcolor>nickel_text3</textcolor>
			<label>$INFO[ListItem.AddonSummary]</label>
		</control>
		<control type="textbox">
			<left>80</left>
			<top>230</top>
			<width>1000</width>
			<height>612</height>
			<aligny>top</aligny>
			<font>Nickel_Body</font>
			<textcolor>nickel_text2</textcolor>
			<label>$INFO[ListItem.AddonDescription]</label>
			<autoscroll delay="72000" time="4000" repeat="10000">true</autoscroll>
		</control>
		<control type="image">
			<left>1300</left>
			<top>180</top>
			<width>540</width>
			<height>540</height>
			<aspectratio aligny="top">keep</aspectratio>
			<texture background="true">$INFO[ListItem.Icon]</texture>
		</control>
		<control type="radiobutton" id="13">
			<visible allowhiddenfocus="true">false</visible>
		</control>
		<control type="list" id="50">
			<visible allowhiddenfocus="true">false</visible>
		</control>
		<control type="grouplist" id="9001">
			<left>80</left>
			<top>960</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
{btns}		</control>
"""
    (SKIN / "DialogAddonInfo.xml").write_text(window(
        "fiche d'une extension (navigateur d'extensions, Apps), au style de la fiche Nickel.", body, 9001,
        "\t<zorder>2</zorder>\n"))


# ------------------------------------------------------------------ réglages du skin (remplace la page Copacetic)
BG_STEPS = [("", "1 min"), ("300", "5 min"), ("600", "10 min"), ("900", "15 min"), ("1800", "30 min")]


def skin_settings():
    """SkinSettings.xml : page Nickel (Interface > Habillage > Configurer, et « Réglages du skin »)."""
    cycle = ""
    for i, (v, _) in enumerate(BG_STEPS):
        nxt = BG_STEPS[(i + 1) % len(BG_STEPS)][0]
        cur = (f"String.IsEqual(Skin.String(Background_Interval),{v})" if v else
               "[String.IsEmpty(Skin.String(Background_Interval)) | !Skin.String(Background_Interval,300) + "
               "!Skin.String(Background_Interval,600) + !Skin.String(Background_Interval,900) + "
               "!Skin.String(Background_Interval,1800)]")
        act = f"Skin.SetString(Background_Interval,{nxt})" if nxt else "Skin.Reset(Background_Interval)"
        cycle += f"&#10;" if False else ""
        cycle += f'<onclick condition="{cur}">{act}</onclick>'
    items = [
        ("Apparence", "Couleur d'accent, séparateurs", "ActivateWindow(1198)"),
        ("Paramètres Nickel", "Sous-titres, audio, affichage, streaming", "ActivateWindow(1197)"),
        ("Menu de l'accueil", "Entrées et ordre du menu (Skin Shortcuts)",
         "RunScript(script.skinshortcuts,type=manage&amp;group=mainmenu)"),
    ]
    rows = text_rows(9700, items, rows=8)
    # ligne « Fonds d'écran » : plusieurs onclick et libellé variable -> ajoutée à la main dans le contenu
    bg_item = f"""				<item>
					<label>Fonds d'écran</label>
					<label2>Chaque image reste $VAR[Nickel_Bg_Interval_Label]</label2>
					{cycle}
					<onclick>ReplaceWindow(skinsettings)</onclick>
				</item>
"""
    rows = rows.replace("			</content>", bg_item + "			</content>", 1)
    body = header(title(None, "Réglages du skin")) + rows
    (SKIN / "SkinSettings.xml").write_text(window(
        "réglages du skin : liens vers Apparence et Paramètres Nickel, menu de l'accueil, durée des fonds d'écran.",
        body, 9700, "\t<backgroundcolor>nickel_bg</backgroundcolor>\n"))


# ------------------------------------------------------------------ menus de l'en-tête déroulés (maquette v3 19)
def dropdown():
    """Nickel_Dropdown.xml : ouvert par le helper (_nickel_dropdown), qui remplit la liste et la place sur l'entrée de
    l'en-tête. Liste 100 : filtres (icône dans la case de 112 px, libellé comme l'en-tête) ; liste 101 : titre de
    l'onglet (Films / Séries / Docus…), sans icône, police du titre. Focus toujours en haut (à la place de l'entrée),
    Bas fait remonter la liste d'un cran ; elle ne boucle pas (« Tous » reste le premier choix, en haut)."""
    def lst(lid, icon, font, font_focus):
        def lay(focused):
            tag = "focusedlayout" if focused else "itemlayout"
            ico = ("""						<control type="image">
							<top>19</top>
							<width>112</width>
							<height>46</height>
							<aspectratio>keep</aspectratio>
							<texture colordiffuse="$VAR[Accent_Color]">$INFO[ListItem.Icon]</texture>
						</control>
""" if icon else "")
            return f"""				<{tag} height="84" width="1400">
{ico}						<control type="label">
							<left>{112 if icon else 0}</left>
							<width>1200</width>
							<height>84</height>
							<aligny>center</aligny>
							<font>{font_focus if focused else font}</font>
							<textcolor>{WHITE if focused else "nickel_dim"}</textcolor>
							<label>$INFO[ListItem.Label]</label>
						</control>
				</{tag}>
"""
        return f"""		<control type="fixedlist" id="{lid}">
			<left>0</left>
			<top>38</top>
			<width>1400</width>
			<height>336</height>
			<orientation>vertical</orientation>
			<focusposition>0</focusposition>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
			<!-- Kodi fait boucler une liste dont Haut / Bas n'ont pas de cible ou visent la liste elle-même (Haut sur le
			     premier choix -> dernier). Cible : un bouton invisible qui rend le focus à la liste, sélection intacte. -->
			<onup>102</onup>
			<ondown>102</ondown>
{lay(False)}{lay(True)}		</control>
"""
    body = f"""		<!-- tout l'écran, en-tête compris : assombri tout de suite, puis flouté dès que la capture est prête (helper) -->
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="A80C0C0B">nickel/white.png</texture>
		</control>
		<control type="image" id="106">
			<width>1920</width>
			<height>1080</height>
			<aspectratio>stretch</aspectratio>
			<fadetime>160</fadetime>
			<texture background="true">$INFO[Window(home).Property(nickel_blur)]</texture>
		</control>
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="8C0C0C0B">nickel/white.png</texture>
			<visible>!String.IsEmpty(Window(home).Property(nickel_blur))</visible>
		</control>
{lst(100, True, "Nickel_Bar_Item", "Nickel_Bar_Item_Focus")}{lst(101, False, "Nickel_Bar_Title", "Nickel_Bar_Title_Focus")}		<control type="button" id="102">
			<visible allowhiddenfocus="true">false</visible>
			<onfocus condition="Control.IsVisible(100)">SetFocus(100)</onfocus>
			<onfocus condition="!Control.IsVisible(100)">SetFocus(101)</onfocus>
		</control>
		<!-- chevrons (placés par le helper au-dessus du choix courant et sous la liste) : choix cachés -->
{chevrons(0, 0, 0, 0, "[Control.IsVisible(100) + !String.IsEmpty(Container(100).ListItemNoWrap(-1).Label)] | "
          "[Control.IsVisible(101) + !String.IsEmpty(Container(101).ListItemNoWrap(-1).Label)]",
          "[Control.IsVisible(100) + !String.IsEmpty(Container(100).ListItemNoWrap(9).Label)] | "
          "[Control.IsVisible(101) + !String.IsEmpty(Container(101).ListItemNoWrap(9).Label)]", ids=(104, 105))}"""
    (SKIN / "Nickel_Dropdown.xml").write_text(window(
        "menus de l'en-tête déroulés sur place (maquette v3 19) : le choix courant reste à la place de l'entrée, "
        "Bas fait remonter la liste, OK valide, Retour annule.", body, 100,
        '\t<zorder>2</zorder>\n').replace("<window>", '<window type="dialog">', 1).replace(
        '<animation effect="fade" start="0" end="100" time="180">WindowOpen</animation>',
        '<!-- invisible les 0,2 premières secondes : le fond est capturé pendant ce temps (helper) -->\n'
        '\t<animation effect="fade" start="0" end="100" delay="200" time="160">WindowOpen</animation>', 1).replace(
        # liste vide à l'ouverture : c'est le helper qui donne le focus, une fois la liste remplie
        '\t<defaultcontrol always="true">100</defaultcontrol>\n', '', 1))


# ------------------------------------------------------------------ recherche (loupe de l'accueil, des onglets, de Streaming)
# Rangées séparées (Films, Séries, Documentaires, Épisodes ; ou Films et Séries de TMDb depuis Streaming), dans une
# liste verticale qui défile. Taille adaptative : le helper compte les résultats avant d'ouvrir la fenêtre et choisit
# la plus grande taille d'affiche qui tient (largeur : la rangée la plus fournie ; hauteur : toutes les rangées), sans
# descendre sous l'affiche de la grille des onglets (216 x 324) : au-delà, les rangées défilent.
# Le helper lit les chemins et les tailles dans resources/search.json (écrit ici : une seule source).
import json as _json

SEARCH_Q = "$INFO[Skin.String(globalsearch)]"
SEARCH_SIZES = [216, 250, 290, 340, 400]                     # largeur d'affiche (hauteur x 1,5)
SEARCH_EP = 0.9                                              # hauteur des vignettes d'épisodes = 0,9 x largeur d'affiche
SEARCH_AREA = (130, 820)                                     # haut et hauteur de la zone des rangées


def _search_xsp(kind, typ, fields, tag=None):
    from urllib.parse import quote
    rules = ",".join('{"field":"%s","operator":"contains","value":["@Q@"]}' % f for f in fields)
    if tag:
        js = ('{"rules":{"and":[{"field":"tag","operator":"%s","value":["Documentaires"]},{"or":[%s]}]},"type":"%s"}'
              % (tag, rules, typ))
    else:
        js = '{"rules":{"or":[%s]},"type":"%s"}' % (rules, typ)
    return f"videodb://{kind}/?xsp=" + quote(js, safe="").replace("%40Q%40", SEARCH_Q)


_TMDB_SEARCH = "plugin://plugin.video.themoviedb.helper/?info=search&tmdb_type={}&query=" + SEARCH_Q
_MOVIE_FIELDS = ["title", "originaltitle", "actor", "director", "set"]
# clé, mode (library / streaming), titre, chemin, épisodes ?, action
SEARCH_ROWS = [
    ("films", "library", "Films", _search_xsp("movies/titles", "movies", _MOVIE_FIELDS, "isnot"), False, "Action(Info)"),
    ("series", "library", "Séries", _search_xsp("tvshows/titles", "tvshows", ["title", "originaltitle", "actor"]), False,
     "ActivateWindow(Videos,$INFO[ListItem.FolderPath],return)"),
    ("docus", "library", "Documentaires", _search_xsp("movies/titles", "movies", _MOVIE_FIELDS, "is"), False, "Action(Info)"),
    ("episodes", "library", "Épisodes", _search_xsp("recentlyaddedepisodes", "episodes", ["title", "actor"]), True,
     "Action(Info)"),
    ("tmdb_films", "streaming", "Films", _TMDB_SEARCH.format("movie"), False, "Action(Info)"),
    ("tmdb_series", "streaming", "Séries", _TMDB_SEARCH.format("tv"), False, "Action(Info)"),
]


def search_row_id(r, k):
    return 9820 + r * 10 + k


def search_variables():
    """Titre et ligne d'infos de l'élément au focus dans la recherche (ListItem seul désignerait la fenêtre dessous)."""
    title_v, meta_v = "", ""
    for r, (key, mode, label, path, episodes, action) in enumerate(SEARCH_ROWS):
        for k in range(len(SEARCH_SIZES)):
            i = search_row_id(r, k)
            if episodes:
                title_v += (f'\t\t<value condition="Control.HasFocus({i})">$INFO[Container({i}).ListItem.TVShowTitle]'
                            f'$INFO[Container({i}).ListItem.Title, / ]</value>\n')
                meta_v += (f'\t\t<value condition="Control.HasFocus({i})">$INFO[Container({i}).ListItem.Season,S]'
                           f'$INFO[Container({i}).ListItem.Episode,É, ]</value>\n')
            else:
                title_v += f'\t\t<value condition="Control.HasFocus({i})">$INFO[Container({i}).ListItem.Title]</value>\n'
                meta_v += (f'\t\t<value condition="Control.HasFocus({i})">$INFO[Container({i}).ListItem.Year]'
                           f'$INFO[Container({i}).ListItem.Genre, / ]</value>\n')
    return ("\t<!-- recherche : élément au focus (rangées générées : search_window) -->\n"
            f'\t<variable name="Nickel_Search_Focus_Title">\n{title_v}\t</variable>\n'
            f'\t<variable name="Nickel_Search_Focus_Meta">\n{meta_v}\t</variable>\n')


def search_window():
    # un grouplist par taille d'affiche (seul celui de la taille choisie est visible, donc seul il charge ses rangées)
    groups = ""
    for k, w in enumerate(SEARCH_SIZES):
        groups += _search_groups(k, w)
    info = f"""		<control type="label">
			<left>80</left>
			<top>968</top>
			<width>1760</width>
			<height>52</height>
			<font>Nickel_Heading</font>
			<textcolor>{WHITE}</textcolor>
			<label>$VAR[Nickel_Search_Focus_Title]</label>
		</control>
		<control type="label">
			<left>80</left>
			<top>1018</top>
			<width>1760</width>
			<height>40</height>
			<font>Nickel_Meta</font>
			<textcolor>nickel_text2</textcolor>
			<label>[UPPERCASE]$VAR[Nickel_Search_Focus_Meta][/UPPERCASE]</label>
		</control>
		<control type="label">
			<left>80</left>
			<top>180</top>
			<width>1500</width>
			<height>60</height>
			<font>Nickel_List</font>
			<textcolor>{GREY}</textcolor>
			<label>$INFO[Window(home).Property(nickel_search_empty)]</label>
		</control>
		<control type="button" id="9810">
			<visible allowhiddenfocus="true">false</visible>
			<onfocus>Dialog.Close(1180)</onfocus>
			<onfocus>RunScript(script.nickel.helper,action=globalsearch_input)</onfocus>
		</control>
"""
    title_xml = title(None, "Recherche : « $INFO[Skin.String(globalsearch)] »")
    body = header(title_xml) + groups + info
    (SKIN / "Custom_1180_globalsearch.xml").write_text(window(
        "résultats de la recherche (loupe de l'accueil, des onglets et de Streaming) : rangées Films, Séries, "
        "Documentaires, Épisodes de la bibliothèque, ou Films et Séries de TMDb depuis Streaming ; taille des "
        "affiches adaptée au nombre de résultats (helper : globalsearch_input).", body, 9800,
        "\t<!-- globalsearch -->\n\t<backgroundcolor>nickel_bg</backgroundcolor>\n").replace(
        "<window>", '<window type="dialog" id="1180">', 1))
    helper = SKIN.parent.parent / "script.nickel.helper/resources/search.json"
    helper.write_text(_json.dumps({
        "sizes": SEARCH_SIZES, "episode_ratio": SEARCH_EP, "area": SEARCH_AREA, "query": SEARCH_Q,
        "rows": [{"key": key, "mode": mode, "path": path, "episodes": episodes,
                  "ids": [search_row_id(r, k) for k in range(len(SEARCH_SIZES))]}
                 for r, (key, mode, label, path, episodes, action) in enumerate(SEARCH_ROWS)],
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _search_groups(k, w):
    """Grouplist des rangées pour la taille k (visible si nickel_search_size = k) : chaque groupe a la hauteur exacte
    de sa rangée à cette taille, le grouplist défile jusqu'à la rangée qui a le focus."""
    out = f"""		<control type="grouplist" id="{9800 + k}">
			<left>76</left>
			<top>{SEARCH_AREA[0]}</top>
			<width>1800</width>
			<height>{SEARCH_AREA[1]}</height>
			<orientation>vertical</orientation>
			<itemgap>10</itemgap>
			<scrolltime tween="cubic" easing="out">250</scrolltime>
			<onup>9810</onup>
			<visible>String.IsEqual(Window(home).Property(nickel_search_size),{k})</visible>
"""
    for r, (key, mode, label, path, episodes, action) in enumerate(SEARCH_ROWS):
        count = f"Window(home).Property(nickel_search_n_{key})"
        rid = search_row_id(r, k)
        if episodes:
            h = round(w * SEARCH_EP)
            iw = round(h * 16 / 9)
            art = "$VAR[Nickel_Episode_Thumb]"
        else:
            h, iw, art = round(w * 1.5), w, "$INFO[ListItem.Art(poster)]"
        sort = "" if path.startswith("plugin://") else ' sortby="title"'
        same = [(r2, row) for r2, row in enumerate(SEARCH_ROWS) if row[1] == mode]
        nav = ""
        for direction, seq in (("ondown", [x for x in same if x[0] > r]), ("onup", [x for x in same if x[0] < r][::-1])):
            for r2, row in seq:
                nav += (f'\n\t\t\t\t\t<{direction} condition="Integer.IsGreater(Window(home).Property(nickel_search_n_'
                        f'{row[0]}),0)">{search_row_id(r2, k)}</{direction}>')
        nav += "\n\t\t\t\t\t<onup>9810</onup>" if not [x for x in same if x[0] < r] else ""

        def lay(focused):
            tag = "focusedlayout" if focused else "itemlayout"
            zoom = (f'\n\t\t\t\t\t\t<animation effect="zoom" start="100" end="106" center="auto" time="150" '
                    f'condition="Control.HasFocus({rid})">Conditional</animation>') if focused else ""
            return f"""				<{tag} width="{iw + 30}" height="{h + 30}">
					<control type="image">
						<left>6</left>
						<top>14</top>
						<width>{iw}</width>
						<height>{h}</height>
						<aspectratio>scale</aspectratio>
						<texture background="true">{art}</texture>{zoom}
					</control>
				</{tag}>
"""
        out += f"""			<!-- {label} ({mode}) -->
			<control type="group">
				<height>{h + 30 + 44}</height>
				<visible>Integer.IsGreater({count},0)</visible>
				<control type="label">
					<left>4</left>
					<width>1200</width>
					<height>44</height>
					<font>Nickel_Heading</font>
					<textcolor>{GREY}</textcolor>
					<label>{label}$INFO[{count}, / ]</label>
				</control>
				<control type="list" id="{rid}">
					<top>44</top>
					<width>1800</width>
					<height>{h + 30}</height>
					<orientation>horizontal</orientation>
					<scrolltime tween="cubic" easing="out">250</scrolltime>{nav}
					<onclick>{action}</onclick>
{lay(False)}{lay(True)}					<content target="videos"{sort} limit="40">{path.replace("&", "&amp;")}</content>
				</control>
			</control>
"""
    return out + "\t\t</control>\n" + chevrons(9800 + k, 928, SEARCH_AREA[0] - 46, SEARCH_AREA[0] + SEARCH_AREA[1] + 2)


# ------------------------------------------------------------------ Films / Séries / Docus : vue en rangées (maquette v3 18)
# Vue 526 de la fenêtre Vidéos : la liste du dossier (« Tous les films »…, conteneur de la vue, triable) puis deux
# rangées de la bibliothèque (en cours, ajoutés récemment) ; en haut, l'élément au focus comme dans Streaming.
from urllib.parse import quote as _quote


def _xsp(rules, kind="movies"):
    import json
    return "?xsp=" + _quote(json.dumps({"rules": rules, "type": kind}, separators=(",", ":")), safe="")


# genre « Documentaires » (maquette v3 20) : étiquette Jellyfin ou genre Documentaire de la fiche ; Films les comprend
_DOC_IS = {"or": [{"field": "tag", "operator": "is", "value": ["Documentaires"]},
                  {"field": "genre", "operator": "contains", "value": ["Documentaire", "Documentary"]}]}
_PROGRESS = {"field": "inprogress", "operator": "true", "value": []}
# dossier des Docus (même test que l'en-tête : règle « tag is Documentaires » dans le chemin)
IS_DOCUS = "$EXP[Nickel_Section_Docus]"     # Nickel_Views.xml (aussi les listes Favoris / Plus tard)
IS_SHOWS = "$EXP[Nickel_Section_Shows]"
IS_ALL = "$EXP[Nickel_Section_All]"          # type « Tout » (maquette v3 20) : films et séries ensemble
IS_STREAM = "$EXP[Nickel_Section_Stream]"    # type « Streaming » (maquette v3 20) : listes TMDb du helper
_H = "plugin://script.nickel.helper/?"


def _helper(query, types=("tvshow", "docu", "movie", "all", "streaming")):
    return tuple(_H + query.replace("{t}", t).replace("&", "&amp;") for t in types)


GENRE_ROWS = 8      # rangées « genre » : les 8 genres les plus fournis de l'onglet
# Streaming : rangées reprenant les filtres de la liste principale (propriété posée par le helper)
_SQ = "$INFO[Window(home).Property(nickel_stream_query)]"
_STREAM_EXTRA = {0: ("Nouveautés au cinéma", "now"), 1: ("Les mieux notés", "top"), 2: ("Séries populaires", "tvpop")}
ROWS = [  # id, titre (séries / docus / films / tout / streaming), contenu (idem), tri
    (5301, ("Reprendre",) * 5,
     ("videodb://inprogresstvshows/",
      "videodb://movies/titles/" + _xsp({"and": [_DOC_IS, _PROGRESS]}),
      "videodb://movies/titles/" + _xsp({"and": [_PROGRESS]}),
      _H + "nickel=all&amp;seen=progress",
      _H + "nickel=stream&amp;seen=progress&amp;row=state"), "lastplayed"),
    (5303, ("Plus tard",) * 5, _helper("nickel=list&kind=later&type={t}"), ""),
    (5304, ("Favoris",) * 5, _helper("nickel=list&kind=fav&type={t}"), ""),
    (5302, ("Ajoutées récemment", "Ajoutés récemment", "Ajoutés récemment", "Ajoutés récemment",
            "$INFO[Window(home).Property(nickel_stream_tv_title)]"),
     ("videodb://tvshows/titles/",
      "videodb://movies/titles/" + _xsp(_DOC_IS),
      "videodb://movies/titles/",
      _H + "nickel=all&amp;order=dateadded",
      _H + "nickel=stream&amp;row=tv" + _SQ), "dateadded"),
] + [(5311 + i, (f"$INFO[Container({5311 + i}).ListItem.Property(nickel_genre)]",) * 4
      + (_STREAM_EXTRA.get(i, ("", ""))[0],),
      _helper(f"nickel=genre&type={{t}}&index={i}")[:4]
      + ((_H + f"nickel=stream&amp;row={_STREAM_EXTRA[i][1]}" + _SQ) if i in _STREAM_EXTRA else "",), "")
   for i in range(GENRE_ROWS)]
ROW_IDS = [526] + [r[0] for r in ROWS]


def _pick(values):
    """Valeur selon la rubrique : séries, docus, films, tout, streaming."""
    shows, docus, films, everything, stream = values
    return (f'\t\t<value condition="{IS_STREAM}">{stream}</value>\n'
            f'\t\t<value condition="{IS_ALL}">{everything}</value>\n'
            f'\t\t<value condition="{IS_SHOWS}">{shows}</value>\n'
            f'\t\t<value condition="{IS_DOCUS}">{docus}</value>\n\t\t<value>{films}</value>\n')


# Fusion avec l'accès rapide de l'accueil (maquette v3 22) : Reprendre, Plus tard et Favoris sont sur l'accueil ;
# dans la fenêtre Vidéos, à la racine d'un type (sans filtre), ces rangées sont retirées et la bibliothèque commence
# à Ajoutés récemment (Films, Séries, Tout) ou aux Tendances (Streaming). Haut depuis la première rangée : retour à
# l'accès rapide ; Retour : l'en-tête des options ; Retour depuis l'en-tête : le menu principal.
QUICK_IDS = (5301, 5303, 5304)
QUICK_HIDDEN = "$EXP[Nickel_Rows_Quick_Hidden]"


def _empty(rid):
    if rid in QUICK_IDS:
        return f"![Integer.IsGreater(Container({rid}).NumItems,0) + !{QUICK_HIDDEN}]"
    return f"!Integer.IsGreater(Container({rid}).NumItems,0)"


def _full(rid):
    if rid in QUICK_IDS:
        return f"[Integer.IsGreater(Container({rid}).NumItems,0) + !{QUICK_HIDDEN}]"
    return f"Integer.IsGreater(Container({rid}).NumItems,0)"


# Films / Séries / Tout sans filtre : pas de rangée « Tous les films » (la liste du dossier, 526, reste le conteneur
# de la vue mais glisse sous le haut d'écran) ; « Reprendre » vient en tête. Avec un genre ou un mode vus, la liste
# filtrée revient en tête. Si toutes les rangées sont vides, la liste reste affichée.
NO_MAIN = "$EXP[Nickel_Rows_No_Main]"
NO_MAIN_EXPR = (
    "[String.IsEqual(Container.FolderPath,videodb://movies/titles/) | "
    "String.IsEqual(Container.FolderPath,videodb://tvshows/titles/) | "
    "String.IsEqual(Container.FolderPath,plugin://script.nickel.helper/?nickel=all)] + "
    "!String.IsEqual(Control.GetLabel(10),$LOCALIZE[16101]) + !String.IsEqual(Control.GetLabel(10),$LOCALIZE[16102]) + ["
    + " | ".join(f"Integer.IsGreater(Container({r[0]}).NumItems,0)" for r in ROWS if r[0] not in QUICK_IDS) + "]")
QUICK_HIDDEN_EXPR = NO_MAIN_EXPR
# Haut depuis la première rangée de la bibliothèque : l'accueil
TO_QUICK = ("ActivateWindow(home)",)


def library_rows():
    def lay(focused):
        tag = "focusedlayout" if focused else "itemlayout"
        # l'affiche sélectionnée grandit dans une case plus large : un espace reste avec ses voisines
        w, h, top, left, slot = (200, 300, 0, 22, 244) if focused else (180, 270, 15, 0, 202)
        return f"""				<{tag} width="{slot}" height="300">
					<include content="Nickel_Poster_Art">
						<param name="left" value="{left}" />
						<param name="top" value="{top}" />
						<param name="width" value="{w}" />
						<param name="height" value="{h}" />
						<param name="corner" value="{round(w * 0.145)}" />
						<param name="corner_left" value="{left + w - round(w * 0.145)}" />
					</include>
				</{tag}>
"""
    free = "String.IsEmpty(Window(home).Property(nickel_rowlock))"
    held = "String.IsEmpty(Window(home).Property(nickel_rowhold))"

    def moves(n, step):
        """Haut / Bas : la prochaine rangée non vide (les rangées vides entre deux sont sautées)."""
        tag = "ondown" if step > 0 else "onup"
        out = ""
        js = range(n + 1, len(ROW_IDS)) if step > 0 else range(n - 1, -1, -1)
        for j in js:
            between = [ROW_IDS[k] for k in (range(n + 1, j) if step > 0 else range(j + 1, n))]
            cond = " + ".join([free] + [_empty(r) for r in between] + ([_full(ROW_IDS[j])] if j else []))
            if j == 0:      # remonter vers la liste du dossier : l'accès rapide si elle est retirée
                out += "".join(f'\t\t\t\t\t<{tag} condition="{cond} + {NO_MAIN}">{a}</{tag}>\n' for a in TO_QUICK)
                cond += f" + !{NO_MAIN}"
            out += f'\t\t\t\t\t<{tag} condition="{cond}">{ROW_IDS[j]}</{tag}>\n'
        if step < 0 and n == 0:     # liste du dossier en tête : l'en-tête des options
            out = f'\t\t\t\t\t<onup condition="{free}">4500</onup>\n'
        return out

    def row(n, rid, title, extra):
        view = '\t\t\t\t\t<viewtype label="Rangées">list</viewtype>\n' if n == 0 else ""
        vis = ("\t\t\t\t\t<visible>[Container.Content(movies) | Container.Content(tvshows) | Container.Content(sets)] + "
               "!$EXP[Nickel_Replay]</visible>\n" if n == 0 else "")
        # une rangée vide au-dessus fait remonter celle-ci d'un cran (pas de trou)
        shifts = "".join(f'\t\t\t\t<animation effect="slide" end="0,-364" time="0" condition="{_empty(ROW_IDS[k])}">'
                         f'Conditional</animation>\n' for k in range(1, n))
        return f"""			<control type="group">
				<top>{n * 364}</top>
				<height>364</height>
				<!-- la liste reste visible même vide : Kodi ne charge pas le contenu d'une liste cachée -->
				<visible>Control.IsVisible(526)</visible>
{shifts}				<control type="label">
					<width>1200</width>
					<height>44</height>
					<font>Nickel_Heading</font>
					<textcolor>{GREY}</textcolor>
					<label>{title}</label>
					<visible>{f"!{NO_MAIN}" if n == 0 else _full(rid)}</visible>
				</control>
				<control type="list" id="{rid}">
					<include>Nickel_Back_View</include>{f"""
					<visible>!{QUICK_HIDDEN}</visible>""" if rid in QUICK_IDS else ""}
{view}					<top>52</top>
					<width>1840</width>
					<height>300</height>
{vis}					<include condition="!Skin.String(Nickel_Mouse_Mode,move)">Nickel_Mouse_Stream_Row</include>
					<orientation>horizontal</orientation>
					<scrolltime tween="cubic" easing="out">250</scrolltime>
{moves(n, -1)}{moves(n, 1)}					<onup condition="!{free} + {held}">SetProperty(nickel_rowhold,up,home)</onup>
					<onup condition="!{free} + !{held}">SetProperty(nickel_rowhold,hold,home)</onup>
					<ondown condition="!{free} + {held}">SetProperty(nickel_rowhold,down,home)</ondown>
					<ondown condition="!{free} + !{held}">SetProperty(nickel_rowhold,hold,home)</ondown>
					<onfocus>SetProperty(nickel_rowlock,1,home)</onfocus>
{lay(False)}{lay(True)}{extra}				</control>
			</control>
"""
    groups = row(0, 526, "$VAR[Nickel_Rows_Title_526]", "")
    for n, (rid, _, _, sort) in enumerate(ROWS, start=1):
        attrs = f' sortby="{sort}" sortorder="descending"' if sort else ""
        groups += row(n, rid, f"$VAR[Nickel_Rows_Title_{rid}]",
                      f'\t\t\t\t\t<content target="videos" limit="30"{attrs}>$VAR[Nickel_Rows_Content_{rid}]</content>\n')
    # glissement du bloc : la rangée au focus monte en haut ; chaque rangée vide au-dessus réduit le glissement
    slides = (f'\t\t\t<animation effect="slide" end="0,-364" time="180" tween="linear" condition="{NO_MAIN} + '
              f'!Control.HasFocus({ROW_IDS[1]})' + "".join(f" + !Control.HasFocus({r})" for r in ROW_IDS[2:])
              + '">Conditional</animation>\n')
    for n, rid in enumerate(ROW_IDS):
        if not n:
            continue
        slides += (f'\t\t\t<animation effect="slide" end="0,-{n * 364}" time="180" tween="linear" '
                   f'condition="Control.HasFocus({rid})">Conditional</animation>\n')
        slides += "".join(f'\t\t\t<animation effect="slide" end="0,364" time="180" tween="linear" '
                          f'condition="Control.HasFocus({rid}) + {_empty(ROW_IDS[k])}">Conditional</animation>\n'
                          for k in range(1, n))
    body = f"""	<!-- 526 : rangées (vue de base de Films, Séries, Docus ; maquette v3 18) -->
	<include name="Nickel_View_Rows">
		<!-- rangées : le bloc glisse d'un seul tenant pour amener la rangée au focus en haut -->
		<control type="group">
			<left>80</left>
			<top>478</top>
{slides}{groups}		</control>
		<!-- haut d'écran (élément au focus) dessiné par-dessus les rangées, comme dans Streaming -->
		<control type="group">
			<visible>Control.IsVisible(526)</visible>
			<!-- repères de Timers.xml (nickel_rows_focus, où $EXP n'est pas résolu) : liste du dossier retirée ;
			     rangées de l'accès rapide retirées -->
			<control type="label" id="5399">
				<width>1</width>
				<height>1</height>
				<label></label>
				<visible>{NO_MAIN}</visible>
			</control>
			<control type="label" id="5398">
				<width>1</width>
				<height>1</height>
				<label></label>
				<visible>{QUICK_HIDDEN}</visible>
			</control>
			<control type="image">
				<width>1920</width>
				<height>470</height>
				<texture colordiffuse="nickel_bg">nickel/white.png</texture>
			</control>
			<control type="image">
				<left>620</left>
				<width>1300</width>
				<height>470</height>
				<aspectratio aligny="top">scale</aspectratio>
				<fadetime>400</fadetime>
				<texture background="true" colordiffuse="8CFFFFFF">$VAR[Nickel_Rows_Fanart]</texture>
			</control>
			<control type="image">
				<width>1920</width>
				<height>260</height>
				<texture colordiffuse="F00C0C0B">nickel/gradient_top.png</texture>
			</control>
			<control type="image">
				<left>620</left>
				<width>800</width>
				<height>470</height>
				<texture colordiffuse="nickel_bg">nickel/gradient_left.png</texture>
			</control>
			<control type="image">
				<top>300</top>
				<width>1920</width>
				<height>172</height>
				<texture colordiffuse="nickel_bg">nickel/gradient_bottom.png</texture>
			</control>
			<control type="label">
				<left>80</left>
				<top>150</top>
				<width>1100</width>
				<height>90</height>
				<aligny>center</aligny>
				<font>Nickel_Title</font>
				<textcolor>{WHITE}</textcolor>
				<label>$VAR[Nickel_Rows_Title]</label>
			</control>
			<control type="label">
				<left>80</left>
				<top>244</top>
				<width>1100</width>
				<height>40</height>
				<font>Nickel_Meta</font>
				<textcolor>nickel_text2</textcolor>
				<label>$VAR[Nickel_Rows_Meta]</label>
			</control>
			<control type="textbox">
				<left>80</left>
				<top>300</top>
				<width>1000</width>
				<height>139</height>
				<aligny>top</aligny>
				<font>Nickel_Body</font>
				<textcolor>nickel_text2</textcolor>
				<label>$VAR[Nickel_Rows_Plot]</label>
				<autoscroll delay="16000" time="4000" repeat="10000">true</autoscroll>
			</control>
		</control>
	</include>
"""
    # variables : titres et contenus des rangées selon la rubrique ; élément au focus (rangée active, sinon la vue)
    var = (f'\t<expression name="Nickel_Rows_No_Main">{NO_MAIN_EXPR}</expression>\n'
           f'\t<expression name="Nickel_Rows_Quick_Hidden">{QUICK_HIDDEN_EXPR}</expression>\n')
    helper = "String.StartsWith(Container.FolderPath,plugin://script.nickel.helper/?nickel=list)"
    var += ('\t<variable name="Nickel_Rows_Title_526">\n'
            f'\t\t<value condition="{helper} + String.Contains(Container.FolderPath,kind=fav)">Favoris</value>\n'
            f'\t\t<value condition="{helper}">Plus tard</value>\n'
            f'{_pick(("Toutes les séries", "Tous les documentaires", "Tous les films", "Films et séries", "$INFO[Window(home).Property(nickel_stream_title)]"))}\t</variable>\n')
    for rid, titles, contents, _ in ROWS:
        var += f'\t<variable name="Nickel_Rows_Title_{rid}">\n{_pick(titles)}\t</variable>\n'
        var += f'\t<variable name="Nickel_Rows_Content_{rid}">\n{_pick(contents)}\t</variable>\n'
    fields = {
        "Nickel_Rows_Fanart": "$INFO[{c}.Art(fanart)]",
        "Nickel_Rows_Title": "$INFO[{c}.Label]",
        "Nickel_Rows_Meta": "[UPPERCASE]$INFO[{c}.Year]$INFO[{c}.Duration(mins), / , MIN]$INFO[{c}.Genre, / ]"
                            "[/UPPERCASE]$INFO[{c}.Rating,   ★ ]",
        "Nickel_Rows_Plot": "$INFO[{c}.Plot]",
    }
    for name, tpl in fields.items():
        vals = "".join(f'\t\t<value condition="Control.HasFocus({rid})">{tpl.format(c=f"Container({rid}).ListItem")}'
                       f'</value>\n' for rid, *_ in ROWS)
        for k, (rid, *_) in enumerate(ROWS):
            cond = " + ".join([NO_MAIN] + [_empty(r[0]) for r in ROWS[:k]] + [_full(rid)])
            vals += f'\t\t<value condition="{cond}">{tpl.format(c=f"Container({rid}).ListItem(0)")}</value>\n'
        if name == "Nickel_Rows_Title":                    # élément « .. » d'une liste vide : pas de titre
            vals += '\t\t<value condition="Container(526).ListItem.IsParentFolder"></value>\n'
        var += f'\t<variable name="{name}">\n{vals}\t\t<value>{tpl.format(c="Container(526).ListItem")}</value>\n\t</variable>\n'
    # Timers.xml : la liste du dossier retirée ne garde pas le focus (ouverture, Bas depuis l'en-tête) -> première
    # rangée non vide
    stops = "".join(
        '    <onstop condition="Control.HasFocus(526) + Control.IsVisible(5399) + '
        + " + ".join([_empty(r[0]) for r in ROWS[:k]] + [_full(rid)]) + f'">SetFocus({rid})</onstop>\n'
        for k, (rid, *_) in enumerate(ROWS)).replace(QUICK_HIDDEN, "Control.IsVisible(5398)")
    timer = ("  <!-- nickel_rows_focus : généré par tools/gen_dialogs.py (library_rows) -->\n  <timer>\n"
             "    <name>nickel_rows_focus</name>\n"
             "    <start reset=\"true\">Window.IsActive(videos) + Control.HasFocus(526) + Control.IsVisible(5399)</start>\n"
             "    <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(nickel_rows_focus),0)</stop>\n"
             + stops + "  </timer>\n  <!-- fin nickel_rows_focus -->\n")
    tf = SKIN / "Timers.xml"
    t = tf.read_text()
    if "<!-- nickel_rows_focus" in t:
        a = t.index("  <!-- nickel_rows_focus")
        b = t.index("  <!-- fin nickel_rows_focus -->\n") + len("  <!-- fin nickel_rows_focus -->\n")
        t = t[:a] + timer + t[b:]
    else:
        t = t.replace("<timers>\n", "<timers>\n" + timer, 1)
    tf.write_text(t)
    (SKIN / "Nickel_Rows.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Généré par tools/gen_dialogs.py (library_rows) : ne pas modifier '
        'à la main. -->\n<includes>\n' + body + "\n" + var + "</includes>\n")



# ------------------------------------------------------------------ clavier (remplace le clavier à rouleaux de Copacetic)
# Champ de texte puis Valider en haut ; sous Valider, Effacer, Maj (verrouillage), Symboles, Disposition ; grille des
# caractères (Kodi la remplit selon la disposition choisie, AZERTY…), rangées de touches décalées ; en bas ←, Espace, →. Retour annule (pas de touche Annuler). Le clavier s'ouvre sur le champ : au clavier physique, on tape
# puis Entrée valide (OK sur le champ = Valider, comportement de Kodi) ; à la télécommande, Bas descend sur les touches
# et OK y tape le caractère. Les télécommandes envoient la même touche Entrée qu'un clavier : Entrée ne peut pas
# valider ailleurs que sur le champ.
KB_COLS, KB_ROWS = 13, 4            # dispositions de Kodi : 4 rangées, 13 touches au plus (system/keyboardlayouts)
KB_U, KB_GAP, KB_H, KB_PITCH = 116, 8, 96, 106       # pas d'une touche, espace, hauteur, pas d'une rangée
KB_WIDTH = KB_COLS + 2              # grille + colonne de droite (Valider, puis Effacer dessous)
KB_LEFT = (1920 - (KB_WIDTH * KB_U - KB_GAP)) // 2
# bloc (champ, grille, rangée du bas : 676 px de haut) centré sous l'en-tête (112 à 1080)
KB_FIELD_TOP = (112 + 1080 - 676) // 2
KB_TOP = KB_FIELD_TOP + 140
# rangée du bas : (id Kodi, libellé, largeur en touches) ; 303-304 : bascules (Kodi les sélectionne)
KB_BOTTOM = [(32, "Espace", 9), (305, "←", 2), (306, "→", 2)]     # flèches du curseur à droite de l'espace
# colonne de droite, sous Valider : une touche par rangée de caractères (303-304 : bascules que Kodi sélectionne)
# colonne de droite, sous Valider : Retour arrière, Effacer (vide le texte : helper nickel_kb_clear), Maj, Symboles,
# puis la disposition, à la hauteur de la rangée du bas (← Espace →)
KB_CLEAR = 320
KB_SIDE = [(8, "Retour arrière"), (KB_CLEAR, "Effacer"), (303, "Maj"), (304, "Symboles"), (309, "")]


def _kb_key(cid, left, top, width, label="", toggle=False, extra="", height=KB_H, accent=False, font="Nickel_List"):
    typ = "togglebutton" if toggle else "button"
    alt = (f"""
			<alttexturefocus border="12" colordiffuse="$VAR[Accent_Color]">nickel/badge.png</alttexturefocus>
			<alttexturenofocus border="12" colordiffuse="$VAR[Accent_Color]">nickel/badge.png</alttexturenofocus>
			<alttextcolor>nickel_bg</alttextcolor>""" if toggle else "")
    lab = f"\n\t\t\t<label>{label}</label>" if label else ""
    base = "$VAR[Accent_Color]" if accent else "nickel_key"
    color = "nickel_bg" if accent else "nickel_text2"
    return f"""		<control type="{typ}" id="{cid}">
			<left>{left}</left>
			<top>{top}</top>
			<width>{width}</width>
			<height>{height}</height>
			<font>{font}</font>{lab}
			<textoffsetx>0</textoffsetx>
			<align>center</align>
			<aligny>center</aligny>
			<textcolor>{color}</textcolor>
			<focusedcolor>nickel_bg</focusedcolor>
			<texturenofocus border="12" colordiffuse="{base}">nickel/badge.png</texturenofocus>
			<texturefocus border="12" colordiffuse="FFEBEDEE">nickel/badge.png</texturefocus>{alt}
			<animation effect="zoom" start="100" end="106" center="auto" time="120">Focus</animation>
			<animation effect="zoom" start="106" end="100" center="auto" time="120">Unfocus</animation>
{extra}		</control>
"""


def keyboard():
    """DialogKeyboard.xml (voir plus haut). Touches de caractères : 100 + 20 x rangée + colonne (ids de Kodi) ; les
    touches vides de la disposition sont masquées et sautées ; Haut / Bas gardent le rang de la touche."""
    def kid(r, c):
        return 100 + 20 * r + c

    def lbl(cid):
        return f"!String.IsEmpty(Control.GetLabel({cid}))"

    def emp(cid):
        return f"String.IsEmpty(Control.GetLabel({cid}))"

    def x(u):
        return KB_LEFT + round(u * KB_U)

    def y(r):
        return KB_TOP + r * KB_PITCH

    def last(r, tag):
        """Dernière touche non vide de la rangée r (12 ou moins)."""
        return "".join(f'\t\t\t<{tag} condition="{lbl(kid(r, c))}{"".join(" + " + emp(kid(r, k)) for k in range(c + 1, KB_COLS))}">'
                       f"{kid(r, c)}</{tag}>\n" for c in range(KB_COLS - 1, -1, -1))

    bottom_at = []                      # colonne -> touche du bas qui la couvre
    for cid, _, span in KB_BOTTOM:
        bottom_at += [cid] * span
    # Réserver trois quarts de touche au décalage total, y compris sur les dispositions à 13 caractères.
    pitch = KB_COLS * KB_U / (KB_COLS + (KB_ROWS - 1) / 4)
    grid_w = KB_COLS * KB_U - KB_GAP
    body = header(title(311), bg="nickel_bg")    # opaque : l'en-tête de l'accueil ne transparaît pas sous le titre
    body += f"""		<control type="edit" id="312">
			<left>{KB_LEFT}</left>
			<top>{KB_FIELD_TOP}</top>
			<width>{grid_w}</width>
			<height>96</height>
			<font>Nickel_List</font>
			<textcolor>{WHITE}</textcolor>
			<focusedcolor>{WHITE}</focusedcolor>
			<textoffsetx>28</textoffsetx>
			<aligny>center</aligny>
			<texturenofocus border="12" colordiffuse="nickel_key">nickel/badge.png</texturenofocus>
			<texturefocus border="12" colordiffuse="FF2E2E2C">nickel/badge.png</texturefocus>
			<ondown>{kid(0, 6)}</ondown>
			<onright>300</onright>
		</control>
""" + _kb_key(300, x(KB_COLS), KB_FIELD_TOP, 2 * KB_U - KB_GAP, "Valider", height=96, accent=True,
              extra="\t\t\t<onleft>312</onleft>\n\t\t\t<onright>310</onright>\n\t\t\t<ondown>8</ondown>\n") \
        + _kb_key(310, 1920 - 80 - 240 - 230, 40, 210, "Afficher", height=80,
                  extra="\t\t\t<onleft>300</onleft>\n\t\t\t<ondown>300</ondown>\n")
    side = [cid for cid, _ in KB_SIDE]
    for r, (cid, label) in enumerate(KB_SIDE):
        up = 300 if r == 0 else side[r - 1]
        down = f"\t\t\t<ondown>{side[r + 1]}</ondown>\n" if r + 1 < len(side) else ""
        if r < KB_ROWS:                  # face à une rangée de la grille
            lr = last(r, "onleft") + f"\t\t\t<onright>{kid(r, 0)}</onright>\n"
            top = y(r)
        else:                            # face à la rangée du bas (← Espace →)
            lr = f"\t\t\t<onleft>{KB_BOTTOM[-1][0]}</onleft>\n\t\t\t<onright>{KB_BOTTOM[0][0]}</onright>\n"
            top = y(KB_ROWS) + 16
        click = ("\t\t\t<onclick>RunScript(script.nickel.helper,action=nickel_kb_clear)</onclick>\n"
                 if cid == KB_CLEAR else "")
        body += _kb_key(cid, x(KB_COLS), top, 2 * KB_U - KB_GAP, label, toggle=cid in (303, 304),
                        font="Nickel_Row" if cid in (8, 309) else "Nickel_List",   # libellés longs
                        extra=lr + click + f"\t\t\t<onup>{up}</onup>\n" + down)
    for r in range(KB_ROWS):
        # Un quart de touche entre rangées : le même indice est toujours le voisin vertical le plus proche.
        body += '\t\t<control type="group">\n'
        for c in range(KB_COLS):
            cid = kid(r, c)
            left = round((c + r / 4) * pitch)
            nav = ""
            end = side[r]                       # au bout de la rangée : la touche de droite
            if c < KB_COLS - 1:
                nav += (f'\t\t\t<onright condition="{lbl(kid(r, c + 1))}">{kid(r, c + 1)}</onright>\n'
                        f'\t\t\t<onright condition="!{lbl(kid(r, c + 1))}">{end}</onright>\n')
            else:
                nav += f"\t\t\t<onright>{end}</onright>\n"
            nav += (f"\t\t\t<onleft>{kid(r, c - 1)}</onleft>\n" if c else
                    f"\t\t\t<onleft>{side[r]}</onleft>\n")
            for tag, rr in (("onup", r - 1), ("ondown", r + 1)):
                if 0 <= rr < KB_ROWS:
                    t = kid(rr, c)
                    nav += f'\t\t\t<{tag} condition="{lbl(t)}">{t}</{tag}>\n'
                    nav += last(rr, tag).replace('condition="', f'condition="{emp(t)} + ')
                elif rr < 0:
                    nav += "\t\t\t<onup>312</onup>\n"
                else:
                    column = int((left + pitch / 2) / KB_U)
                    nav += f"\t\t\t<ondown>{bottom_at[column]}</ondown>\n"
            body += _kb_key(cid, KB_LEFT + left, y(r), round(pitch) - KB_GAP,
                            # visible tant que Kodi n'a pas rempli les touches (le focus est posé avant)
                            extra=f"\t\t\t<visible>{lbl(cid)} | String.IsEmpty(Control.GetLabel(100))</visible>\n" + nav)
        body += "\t\t</control>\n"
    u = 0
    for k, (cid, label, span) in enumerate(KB_BOTTOM):
        # aux deux bouts : la disposition, à droite de la rangée du bas
        prev_ = KB_BOTTOM[k - 1][0] if k else KB_SIDE[-1][0]
        next_ = KB_BOTTOM[k + 1][0] if k + 1 < len(KB_BOTTOM) else KB_SIDE[-1][0]
        col = max(0, min(KB_COLS - 1, round((u + span / 2) * KB_U / pitch - (KB_ROWS - 1) / 4 - 0.5)))
        up = (f'\t\t\t<onup condition="{lbl(kid(3, col))}">{kid(3, col)}</onup>\n'
              + last(3, "onup").replace('condition="', f'condition="{emp(kid(3, col))} + '))
        body += _kb_key(cid, x(u), y(KB_ROWS) + 16, span * KB_U - KB_GAP, label,
                        extra=f"\t\t\t<onleft>{prev_}</onleft>\n\t\t\t<onright>{next_}</onright>\n" + up)
        u += span
    head = ('\t<zorder>2</zorder>\n\t<onload condition="String.IsEqual(Window(home).Property(globalsearch_focusing),true)">'
            'ClearProperty(globalsearch_focusing,home)</onload>\n')
    (SKIN / "DialogKeyboard.xml").write_text(window(
        "clavier virtuel de Kodi, disposé comme un clavier ordinaire (caractères et mode remplis par Kodi).",
        body, 312, head))


if __name__ == "__main__":
    dialog_select()
    dialog_settings()
    bookmarks()
    variables()
    dialog_confirm()
    kodi_settings_home()
    settings_category()
    addon_settings()
    context_menu()
    event_log()
    pvr_info()
    addon_info()
    skin_settings()
    search_window()
    dropdown()
    library_rows()
    keyboard()
    print("ok")
