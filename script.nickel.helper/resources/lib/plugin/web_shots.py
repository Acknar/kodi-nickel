# Nickel : captures des pages Web pour les vignettes de l'accès rapide (nickel_web.py). Lancé en arrière-plan par le
# Python du système (pas celui de Kodi) :
#   python3 -I web_shots.py <dossier des captures> <profil Chromium> <adresse>...
# Chaque page est ouverte dans un Chromium sans fenêtre (--headless), avec un profil temporaire qui reprend seulement
# les cookies du Chromium de la session TV (bandeaux de cookies déjà acceptés ou refusés, sessions ouvertes) ; la
# capture 1280×720 est enregistrée sous <empreinte de l'adresse>-<date>.png, l'ancienne supprimée.
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time


def key(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def main(out, profile, urls):
    os.makedirs(out, exist_ok=True)
    lock = os.path.join(out, '.en-cours')
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        if time.time() - os.path.getmtime(lock) < 600:       # une série de captures est déjà en cours
            return
        os.remove(lock)
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    try:
        with tempfile.TemporaryDirectory(prefix='nickel-web-') as tmp:
            os.makedirs(os.path.join(tmp, 'Default'))
            cookies = os.path.join(profile, 'Cookies')
            if os.path.exists(cookies):
                shutil.copyfile(cookies, os.path.join(tmp, 'Default', 'Cookies'))
            for url in urls:
                if not url.startswith(('http://', 'https://')):
                    continue
                dst = os.path.join(out, f'{key(url)}-{int(time.time())}.png')
                part = os.path.join(tmp, 'capture.png')
                try:
                    subprocess.run(['chromium-browser', '--headless=new', '--disable-gpu', '--no-first-run',
                                    '--hide-scrollbars', '--mute-audio', '--password-store=basic',
                                    f'--user-data-dir={tmp}', '--window-size=1280,720',
                                    '--virtual-time-budget=8000', f'--screenshot={part}', url],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   timeout=40)
                except subprocess.TimeoutExpired:
                    continue
                if os.path.exists(part) and os.path.getsize(part) > 2000:
                    old = glob.glob(os.path.join(out, key(url) + '-*.png'))
                    shutil.move(part, dst)
                    for f in old:
                        os.remove(f)
    finally:
        os.remove(lock)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
