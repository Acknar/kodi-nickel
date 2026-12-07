#!/usr/bin/env python3
"""Génère skin.nickel/16x9/Custom_1196_Nickel_Streams.xml (écran « Audio et sous-titres », maquette v3 10).
Les éléments des deux listes sont statiques (12 pistes au plus par colonne) ; leurs libellés viennent des propriétés
écrites par script.nickel.helper (action nickel_streams)."""
from pathlib import Path

MAX = 12
OUT = Path(__file__).resolve().parent.parent / "skin.nickel/16x9/Custom_1196_Nickel_Streams.xml"
H = "RunScript(script.nickel.helper,action=nickel_set_stream"


def item(label, onclick, selected, visible=None):
    vis = f"\n\t\t\t\t\t\t<visible>{visible}</visible>" if visible else ""
    return f"""					<item>
						<label>{label}</label>
						<property name="selected">{selected}</property>
						<onclick>{onclick}</onclick>{vis}
					</item>
"""


def layouts(width):
    def label(font, color, visible):
        return f"""					<control type="label">
						<left>58</left>
						<width>{width - 58}</width>
						<height>82</height>
						<aligny>center</aligny>
						<font>{font}</font>
						<textcolor>{color}</textcolor>
						<label>$INFO[ListItem.Label]</label>
						<visible>{visible}</visible>
					</control>
"""
    check = """					<control type="image">
						<top>21</top>
						<width>40</width>
						<height>40</height>
						<texture colordiffuse="$VAR[Light_Color]">nickel/icons/osd_watched_done_bold.png</texture>
						<visible>String.IsEqual(ListItem.Property(selected),true)</visible>
					</control>
"""
    sel = "String.IsEqual(ListItem.Property(selected),true)"
    item = (f'				<itemlayout width="{width}" height="82">\n' + check
            + label("Nickel_List", "$VAR[Light_Color]", sel)
            + label("Nickel_List", "nickel_dim", "!" + sel) + "				</itemlayout>\n")
    focus = (f'				<focusedlayout width="{width}" height="82">\n' + check
             + label("Nickel_List_Focused", "$VAR[Light_Color]", "Control.HasFocus($ID)")
             + label("Nickel_List", "$VAR[Light_Color]", "!Control.HasFocus($ID) + " + sel)
             + label("Nickel_List", "nickel_dim", "!Control.HasFocus($ID) + !" + sel) + "				</focusedlayout>\n")
    return item + focus


def column(cid, left, width, heading, items, onleft, onright):
    return f"""		<control type="label">
			<left>{left}</left>
			<top>230</top>
			<width>{width}</width>
			<height>40</height>
			<font>Nickel_Meta</font>
			<textcolor>nickel_faint</textcolor>
			<label>{heading}</label>
		</control>
		<control type="list" id="{cid}">
			<left>{left}</left>
			<top>284</top>
			<width>{width}</width>
			<height>{82 * 6}</height>
			<orientation>vertical</orientation>
			<scrolltime tween="cubic" easing="out">200</scrolltime>
			<onleft>{onleft}</onleft>
			<onright>{onright}</onright>
			<ondown>9210</ondown>
{layouts(width).replace('$ID', str(cid))}			<content>
{''.join(items)}			</content>
		</control>
		<include content="Nickel_Chevrons"><param name="id" value="{cid}" /><param name="left" value="{left + width - 48}" /><param name="up" value="226" /><param name="down" value="{284 + 82 * 6 + 4}" /></include>
"""


audio = [item(f"$INFO[Window(home).Property(nickel_audio_{i}_label)]", f"{H},kind=audio,index={i})",
              f"$INFO[Window(home).Property(nickel_audio_{i}_selected)]",
              f"!String.IsEmpty(Window(home).Property(nickel_audio_{i}_label))") for i in range(MAX)]
subs = [item("Désactivés", f"{H},kind=suboff,index=0)", "$INFO[Window(home).Property(nickel_sub_off_selected)]")]
subs += [item(f"$INFO[Window(home).Property(nickel_sub_{i}_label)]", f"{H},kind=sub,index={i})",
              f"$INFO[Window(home).Property(nickel_sub_{i}_selected)]",
              f"!String.IsEmpty(Window(home).Property(nickel_sub_{i}_label))") for i in range(MAX)]
subs.append(item("Rechercher en ligne…", "Dialog.Close(1196)</onclick>\n\t\t\t\t\t\t<onclick>ActivateWindow(subtitlesearch)", "false"))


def bottom_button(bid, label, onclick, left, right):
    return f"""			<control type="button" id="{bid}">
				<width>auto</width>
				<height>70</height>
				<font>Nickel_Heading</font>
				<label>{label}</label>
				<textcolor>nickel_dim</textcolor>
				<focusedcolor>$VAR[Light_Color]</focusedcolor>
				<texturefocus />
				<texturenofocus />
				<textoffsetx>0</textoffsetx>
				<aligny>center</aligny>
				<animation effect="zoom" start="100" end="122" center="auto" time="150">Focus</animation>
				<animation effect="zoom" start="122" end="100" center="auto" time="150">Unfocus</animation>
				<onclick>{onclick}</onclick>
				<onleft>{left}</onleft>
				<onright>{right}</onright>
				<onup>9202</onup>
			</control>
"""


def slash(sid):
    return f"""			<control type="image" id="{sid}">
				<width>110</width>
				<height>44</height>
				<top>13</top>
				<aspectratio>keep</aspectratio>
				<texture colordiffuse="$VAR[Accent_Color]">$VAR[Nickel_Slash_Texture]</texture>
			</control>
"""


xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!--
	Nickel : audio et sous-titres sur un seul écran (maquette v3 10). Fichier généré par tools/gen_streams_dialog.py.
	Ouvert par l'icône sous-titres du lecteur : ActivateWindow(1196). Les pistes sont lues par script.nickel.helper
	(action nickel_streams) et changées par nickel_set_stream (JSON-RPC Player.SetAudioStream / Player.SetSubtitle).
-->
<window type="dialog" id="1196">
	<defaultcontrol always="true">9201</defaultcontrol>
	<zorder>1</zorder>
	<onload>RunScript(script.nickel.helper,action=nickel_streams)</onload>
	<animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
	<animation effect="fade" start="100" end="0" time="160">WindowClose</animation>
	<controls>
		<control type="image">
			<width>1920</width>
			<height>1080</height>
			<texture colordiffuse="D20C0C0B">nickel/white.png</texture>
		</control>
		<control type="label">
			<left>80</left>
			<top>48</top>
			<width>1200</width>
			<height>60</height>
			<aligny>center</aligny>
			<font>Nickel_OSD_Title</font>
			<textcolor>$VAR[Light_Color]</textcolor>
			<label>Audio et sous-titres</label>
		</control>
		<control type="label">
			<right>80</right>
			<top>48</top>
			<width>240</width>
			<height>60</height>
			<align>right</align>
			<aligny>center</aligny>
			<font>Nickel_Clock</font>
			<textcolor>$VAR[Light_Color]</textcolor>
			<label>$INFO[System.Time]</label>
			<visible>!Window.IsVisible(busydialog) + !Window.IsVisible(busydialognocancel) + !Window.IsVisible(notification) + !Window.IsVisible(extendedprogressdialog)</visible>
		</control>
{column(9201, 80, 640, "AUDIO", audio, 9201, 9202)}{column(9202, 760, 1000, "SOUS-TITRES", subs, 9201, 9202)}		<control type="grouplist" id="9210">
			<left>80</left>
			<top>836</top>
			<width>1760</width>
			<height>70</height>
			<orientation>horizontal</orientation>
			<itemgap>0</itemgap>
			<usecontrolcoords>true</usecontrolcoords>
{bottom_button(9211, "Décalage sous-titres$INFO[Player.SubtitleDelay, : ]", "Dialog.Close(1196)</onclick>\n\t\t\t\t<onclick>Action(SubtitleDelay)", 9211, 9212)}{slash(9221)}{bottom_button(9212, "Taille et style…", "Dialog.Close(1196)</onclick>\n\t\t\t\t<onclick>ActivateWindow(osdsubtitlesettings)", 9211, 9213)}{slash(9222)}{bottom_button(9213, "Décalage audio$INFO[Player.AudioDelay, : ]", "Dialog.Close(1196)</onclick>\n\t\t\t\t<onclick>Action(AudioDelay)", 9212, 9213)}		</control>
	</controls>
</window>
"""
OUT.write_text(xml)
print(OUT)
