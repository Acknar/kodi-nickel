#!/usr/bin/env python3
"""Calibre le défilement automatique des descriptions (<autoscroll> des textbox) sur une vitesse de lecture lente.

Kodi fait défiler un texte ligne par ligne : delay = attente avant de commencer, time = durée par ligne,
repeat = pause en bas avant de revenir en haut. Pour chaque textbox (largeur, hauteur, police) :
  - mots par ligne  = largeur / largeur moyenne d'un mot français dans cette police (espace compris) ;
  - time  = mots par ligne / vitesse de lecture ;
  - delay = lignes visibles x time (on commence à défiler quand le texte visible a été lu) ;
  - repeat = 10 s.
Un texte long défile donc plus longtemps qu'un court, au même rythme de lecture.

Usage : python3 -I tools/calibre_defilement.py   (puis python3 -I tools/gen_dialogs.py)
"""
import glob
import re
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
SKIN = ROOT / "skin.nickel"
MOTS_PAR_MINUTE = 180          # lecture lente à moyenne
REPEAT_MS = 10000
INTERLIGNE = 1.21              # hauteur de ligne d'Inter / taille de police
# échantillon de résumé (français courant) pour la largeur moyenne d'un mot
ECHANTILLON = ("Marleau débarque à Saint-Tropez pour une mission très spéciale : le petit-fils du richissime "
               "Léonard Michelli a été kidnappé. Signe que les ravisseurs ne plaisantent pas, une course contre "
               "la montre commence pour retrouver l'enfant sain et sauf avant la fin du week-end.")
AUTOSCROLL = re.compile(r'<autoscroll delay="\d+" time="\d+" repeat="\d+">true</autoscroll>')


def fonts():
    out = {}
    text = (SKIN / "16x9/Font.xml").read_text()
    for m in re.finditer(r"<name>([^<]+)</name>\s*<filename>([^<]+)</filename>\s*<size>(\d+)</size>", text):
        out.setdefault(m.group(1), (m.group(2), int(m.group(3))))
    return out


def reglage(width, height, font_file, size):
    f = ImageFont.truetype(str(SKIN / "fonts" / font_file), size)
    mots = ECHANTILLON.split()
    px_par_mot = f.getlength(ECHANTILLON) / len(mots)
    mots_par_ligne = max(1.0, width / px_par_mot)
    time_ms = round(mots_par_ligne / MOTS_PAR_MINUTE * 60000 / 100) * 100
    lignes = max(1, int(height // (size * INTERLIGNE)))
    return lignes * time_ms, time_ms


def main():
    table = fonts()
    files = sorted(glob.glob(str(SKIN / "16x9/*.xml"))) + [str(ROOT / "tools/gen_dialogs.py")]
    for path in files:
        p = Path(path)
        s = p.read_text()
        out, last, changed = [], 0, 0
        for m in AUTOSCROLL.finditer(s):
            start = s.rfind('type="textbox"', 0, m.start())
            blk = s[start:m.start()]
            w = re.search(r"<width>(\d+)</width>", blk)
            h = re.search(r"<height>(\d+)</height>", blk)
            fo = re.search(r"<font>([^<$]+)</font>", blk)
            if not (w and h and fo and fo.group(1) in table):
                continue                                   # textbox générique (Defaults.xml…) : laissé tel quel
            delay, time_ms = reglage(int(w.group(1)), int(h.group(1)), *table[fo.group(1)])
            out.append(s[last:m.start()])
            out.append(f'<autoscroll delay="{delay}" time="{time_ms}" repeat="{REPEAT_MS}">true</autoscroll>')
            last = m.end()
            changed += 1
            print(f"{p.name}: {w.group(1)}x{h.group(1)} {fo.group(1)} -> début {delay / 1000:.0f} s, "
                  f"{time_ms / 1000:.1f} s par ligne")
        if changed:
            out.append(s[last:])
            p.write_text("".join(out))


if __name__ == "__main__":
    main()
