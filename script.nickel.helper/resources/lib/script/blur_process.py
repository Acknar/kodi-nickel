"""Fond flouté des menus, calculé hors de Kodi : python3 -I blur_process.py <capture.png> <sortie.jpg> [crop_top]

Lancé par actions._nickel_blur_screen dans un processus à part. Décodée dans Kodi, une capture 1080p laissait environ
7 Mo par menu ouvert dans le processus de Kodi (mémoire de PIL jamais rendue par l'interpréteur du script) ; ici, toute
la mémoire est rendue à la fin du processus. Pas d'import de Kodi : ce fichier tourne avec le python3 du système.
"""
import os
import sys
import time

from PIL import Image, ImageFilter


def main(shot, out, crop_top=0):
    try:
        for attempt in range(20):                          # Kodi 22 écrit la capture de façon asynchrone
            try:
                with Image.open(shot) as image:
                    image = image.convert('RGB')
                break
            except (OSError, SyntaxError):
                if attempt == 19:
                    raise
                time.sleep(0.05)
        if crop_top:                                       # pixels sur 1080 : l'en-tête reste net au-dessus du menu
            image = image.crop((0, round(image.height * crop_top / 1080), image.width, image.height))
        # flou fort : réduit à 320 px puis flouté, le texte dessous ne se lit plus une fois agrandi
        image.thumbnail((320, 180))
        image = image.filter(ImageFilter.GaussianBlur(7))
        part = out + '.part'
        image.save(part, 'JPEG', quality=90)
        os.replace(part, out)                              # Kodi ne voit jamais un fichier à moitié écrit
    finally:
        try:
            os.remove(shot)
        except OSError:
            pass


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
