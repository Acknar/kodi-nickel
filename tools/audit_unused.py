#!/usr/bin/env python3
"""Repère le code mort du skin : includes, variables, expressions et constantes jamais référencés (calcul en
point fixe : ce qui n'est utilisé que par du code mort est mort aussi), images de media/ jamais citées, polices
jamais utilisées. Usage : python3 -I tools/audit_unused.py [--json]"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIN = ROOT / "skin.nickel"
X = SKIN / "16x9"


def blocks(text, tag):
    """(nom, début, fin) des définitions <tag name="..."> ... </tag> de premier niveau dans <includes>."""
    out = []
    for m in re.finditer(rf'<{tag} name="([^"]+)"', text):
        start = m.start()
        if tag in ("expression", "constant"):
            end = text.index(f"</{tag}>", start) + len(f"</{tag}>")
        else:
            depth, i = 0, start
            pat = re.compile(rf"<{tag}\b[^>]*?(/?)>|</{tag}>")
            for mm in pat.finditer(text, start):
                if mm.group(0).startswith("</"):
                    depth -= 1
                elif mm.group(1) != "/":
                    depth += 1
                if depth == 0:
                    end = mm.end()
                    break
        out.append((m.group(1), start, end))
    return out


def main():
    files = {p.name: p.read_text(encoding="utf-8") for p in X.glob("*.xml")}
    extra = ""  # références hors 16x9 : helper Python, modèles Skin Shortcuts, addon.xml, outils générateurs
    for p in list((ROOT / "script.nickel.helper").rglob("*.py")) + list((SKIN / "shortcuts").rglob("*.xml")) \
            + [SKIN / "addon.xml"]:
        extra += p.read_text(encoding="utf-8", errors="ignore")
    defs = {}
    for f, t in files.items():
        for tag in ("include", "variable", "expression", "constant"):
            for name, a, b in blocks(t, tag):
                defs.setdefault((tag, name), []).append((f, a, b))
    ref_pat = {
        "include": lambda n: [rf'<include[^>]*content="{re.escape(n)}"', rf"<include[^>]*>{re.escape(n)}</include>",
                              rf'\$PARAM\[[^\]]+\]', rf'value="{re.escape(n)}"'],
        "variable": lambda n: [rf"\$VAR\[{re.escape(n)}[\],]"],
        "expression": lambda n: [rf"\$EXP\[{re.escape(n)}\]"],
        "constant": lambda n: [rf">{re.escape(n)}<", rf'"{re.escape(n)}"', rf"\b{re.escape(n)}\b"],
    }
    dead = set()
    while True:
        # texte vivant : tout sauf les définitions mortes
        live = {}
        for f, t in files.items():
            cuts = sorted((a, b) for (tag, n), locs in defs.items() if (tag, n) in dead for ff, a, b in locs if ff == f)
            s, last = "", 0
            for a, b in cuts:
                if a >= last:
                    s += t[last:a]
                    last = b
            live[f] = s + t[last:]
        changed = False
        # références dont le nom est construit à partir d'un paramètre : $VAR[Widget$PARAM[n]_View] -> motif
        livetxt = "\n".join(live.values()) + extra
        dyn_refs = {"variable": [], "expression": [], "include": []}
        for tag, rx in (("variable", r"\$VAR\[([^\],]*\$PARAM\[[^\]]+\][^\],]*)"),
                        ("expression", r"\$EXP\[([^\]]*\$PARAM\[[^\]]+\][^\]]*)"),
                        ("include", r'<include[^>]*content="([^"]*\$PARAM\[[^\]]+\][^"]*)"')):
            for m in re.finditer(rx, livetxt):
                parts = re.split(r"\$PARAM\[[^\]]+\]", m.group(1))
                dyn_refs[tag].append(re.compile("^" + ".*".join(re.escape(x) for x in parts) + "$"))
        for (tag, n), locs in defs.items():
            if (tag, n) in dead:
                continue
            if tag in dyn_refs and any(r.match(n) for r in dyn_refs[tag]):
                continue
            body_ranges = {(f, a, b) for f, a, b in locs}
            used = False
            for f, t in live.items():
                for pat in ref_pat[tag](n)[: (1 if tag != "include" else 2)] if tag == "include" else ref_pat[tag](n):
                    for m in re.finditer(pat, t):
                        used = True
                        break
                    if used:
                        break
                if used:
                    break
            if not used and tag == "include":
                # include passé en paramètre (value="Nom") puis utilisé via $PARAM
                used = any(re.search(rf'value="{re.escape(n)}"', t) for t in live.values())
            if not used and tag == "constant":
                used = any(re.search(rf">{re.escape(n)}<|\b{re.escape(n)}\b", t.replace(f'name="{n}"', "")) for t in live.values())
            if not used and re.search(re.escape(n), extra):
                used = True
            if not used:
                dead.add((tag, n))
                changed = True
        if not changed:
            break
    # images
    alltext = "\n".join(files.values()) + extra
    media = SKIN / "media"
    unused_media = []
    # chemins construits à l'exécution (dossier/$INFO[...].png, icons/$PARAM[icon].png) : dossiers à ne pas toucher
    dyn = set(m.group(1) for m in re.finditer(r'([\w./-]+/)(?:[\w-]*)\$(?:INFO|PARAM|VAR|ESCINFO)\[', alltext))
    for p in media.rglob("*"):
        rel0 = p.relative_to(media).as_posix() if p.is_file() else ""
        if p.is_file() and any(rel0.startswith(d) for d in dyn):
            continue
        if p.is_file():
            rel = p.relative_to(media).as_posix()
            stem = rel.rsplit(".", 1)[0]
            if rel not in alltext and stem not in alltext and p.name not in alltext:
                unused_media.append(rel)
    res = {"dead": sorted(f"{t}:{n}" for t, n in dead), "unused_media": sorted(unused_media), "dynamic_dirs": sorted(dyn)}
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        from collections import Counter
        print(Counter(d.split(":")[0] for d in res["dead"]), len(unused_media), "images non citées")
    return res


if __name__ == "__main__":
    main()
