#!/usr/bin/env python3
"""Supprime le code mort du skin, prudemment et en boucle jusqu'à stabilité :
une définition (include, variable, expression, constante) est retirée seulement si son nom n'apparaît NULLE PART
ailleurs, sous aucune forme (fichiers 16x9, modèles Skin Shortcuts, helper Python). Les noms construits à
l'exécution ($VAR[Widget$PARAM[n]_View]) sont gardés : leur motif les protège.
Usage : python3 -I tools/prune_dead.py [--dry]"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
X = ROOT / "skin.nickel/16x9"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_unused import blocks  # noqa: E402

EXTRA_FILES = list((ROOT / "script.nickel.helper").rglob("*.py")) + list((ROOT / "skin.nickel/shortcuts").rglob("*.xml"))


def dyn_patterns(text):
    pats = []
    # (?:\$PARAM\[[^\]]+\]|[^\],$])* : un nom peut contenir plusieurs $PARAM, ex. $VAR[$PARAM[art]($PARAM[pos])Content]
    seg = r"(?:\$PARAM\[[^\]]+\]|[^\],$\[])*"
    for rx in (rf"\$VAR\[({seg}\$PARAM\[[^\]]+\]{seg})", rf"\$EXP\[({seg}\$PARAM\[[^\]]+\]{seg})",
               r'content="([^"]*\$PARAM\[[^\]]+\][^"]*)"'):
        for m in re.finditer(rx, text):
            parts = re.split(r"\$PARAM\[[^\]]+\]", m.group(1))
            if all(p == "" for p in parts):
                continue          # nom entièrement passé en paramètre : protégé par la recherche du nom ailleurs
            pats.append(re.compile("^" + ".*".join(re.escape(x) for x in parts) + "$"))
    return pats


def main(dry):
    extra = "".join(p.read_text(errors="ignore") for p in EXTRA_FILES)
    total = 0
    for rnd in range(1, 40):
        files = {p: p.read_text(encoding="utf-8") for p in X.glob("*.xml")}
        alltext = "\n".join(files.values()) + extra
        pats = dyn_patterns(alltext)
        defs = []
        for p, t in files.items():
            for tag in ("include", "variable", "expression", "constant"):
                for name, a, b in blocks(t, tag):
                    defs.append((p, tag, name, a, b))
        # texte de chaque nom hors de ses propres définitions
        by_name = {}
        for p, tag, name, a, b in defs:
            by_name.setdefault(name, []).append((p, a, b))
        dead = []
        for name, locs in by_name.items():
            if any(r.match(name) for r in pats):
                continue
            count = len(re.findall(re.escape(name), extra))
            for p, t in files.items():
                tt = t
                for pp, a, b in sorted([l for l in locs if l[0] == p], key=lambda x: -x[1]):
                    tt = tt[:a] + tt[b:]
                count += len(re.findall(r"(?<![\w.])" + re.escape(name) + r"(?![\w])", tt))
                if count:
                    break
            if not count:
                dead.extend(locs)
        if not dead:
            break
        total += len(dead)
        print(f"tour {rnd} : {len(dead)} définitions mortes")
        if dry:
            break
        per = {}
        for p, a, b in dead:
            per.setdefault(p, []).append((a, b))
        for p, rngs in per.items():
            t = files[p]
            for a, b in sorted(rngs, reverse=True):
                a2 = t.rfind("\n", 0, a) + 1
                b2 = b + 1 if t[b:b + 1] == "\n" else b
                t = t[:a2] + t[b2:]
            p.write_text(t, encoding="utf-8")
    print("total", total)


if __name__ == "__main__":
    main("--dry" in sys.argv)
