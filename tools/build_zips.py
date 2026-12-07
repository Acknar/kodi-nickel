#!/usr/bin/env python3
"""Construit les zips installables (« Installer depuis un fichier zip ») des add-ons Nickel.

Usage : python3 -I tools/build_zips.py [dossier_sortie]   (défaut : build/)
Chaque zip contient le dossier de l'add-on à sa racine, comme l'attend Kodi.
"""
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDONS = ("script.nickel.helper", "skin.nickel", "resource.uisounds.nickel", "screensaver.nickel.photos")
SKIP_NAMES = {".git", ".github", ".gitignore", ".gitattributes", "__pycache__", ".DS_Store"}
# fichiers générés sur la TV, jamais embarqués
SKIP_FILES = {"script-skinshortcuts-includes.xml"}


def build(addon, out):
    src = ROOT / addon
    version = ET.parse(src / "addon.xml").getroot().get("version")
    dest = out / f"{addon}-{version}.zip"
    n = 0
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src)
            if any(part in SKIP_NAMES for part in rel.parts) or p.name in SKIP_FILES or p.is_dir():
                continue
            z.write(p, f"{addon}/{rel.as_posix()}")
            n += 1
    print(f"{dest.name} : {n} fichiers, {dest.stat().st_size // 1024} Kio")
    return dest


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build"
    out.mkdir(parents=True, exist_ok=True)
    for a in ADDONS:
        build(a, out)
