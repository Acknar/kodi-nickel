"""Menus déroulés de l'en-tête (fenêtre Python Nickel_Dropdown.xml) et fond flouté des menus.

Déplacé d'actions.py le 7 décembre 2026 ; actions.py réexporte les actions (RunScript action=…)."""
import os
import xbmcgui
import xbmcvfs
from resources.lib.utilities import ADDON, condition, infolabel, xbmc


# --- Nickel : menus de l'en-tête déroulés sur place (maquette v3 19) -------------------------------------------------
# Le choix courant reste à la place de l'entrée de l'en-tête ; Bas fait remonter la liste (fixedlist, focus en haut,
# sans boucle : « Tous » reste en tête) ; OK valide, Retour / Gauche / Droite annulent. L'entrée réelle de l'en-tête est masquée pendant ce
# temps (propriété nickel_dropdown = son id), le reste de l'en-tête est atténué et le contenu dessous flouté.
DROPDOWN_ROW = 84


DROPDOWN_ROWS_MAX = 9


class _NickelDropdown(xbmcgui.WindowXMLDialog):
    """Menu déroulé de l'en-tête. Gauche / Droite : le menu de l'entrée voisine remplace celui-ci dans la même fenêtre
    (fond flouté et assombri conservés, pas de fermeture / réouverture). Chaque menu est servi par sa fonction
    habituelle (nickel_pick_seen…), lancée dans un fil : son appel à _nickel_dropdown retrouve la fenêtre ouverte, y
    met ses choix et attend la fermeture ; seul le dernier menu affiché reçoit le choix."""
    entries, current, x, style, choice, button = [], 0, 0, 'filter', -1, 0

    def onInit(self):
        import threading
        self.token = 0
        self.done = threading.Event()
        self.threads = []
        self.layout()

    def layout(self):
        lid, other = (101, 100) if self.style == 'section' else (100, 101)
        self.getControl(other).setVisible(False)
        lst = self.getControl(lid)
        lst.setVisible(True)
        lst.reset()
        items = []
        for label, icon in self.entries:
            li = xbmcgui.ListItem(label, offscreen=True)
            li.setArt({'icon': icon})
            items.append(li)
        lst.addItems(items)
        lst.setPosition(self.x, self.y if self.y is not None else lst.getY())
        lst.setHeight(min(len(items), DROPDOWN_ROWS_MAX) * DROPDOWN_ROW)
        # chevrons : au-dessus du choix courant (choix cachés en haut), sous la liste (choix cachés en bas)
        icon_x = self.x + (32 if lid == 100 else 0)
        self.getControl(104).setPosition(icon_x, lst.getY() - 38)
        self.getControl(105).setPosition(icon_x, lst.getY() + min(len(items), DROPDOWN_ROWS_MAX) * DROPDOWN_ROW + 4)
        lst.selectItem(self.current)
        self.setFocusId(lid)

    def swap(self, button_id, entries, current, style):
        """Appelé par le fil du menu voisin : ses choix remplacent ceux affichés -> jeton de ce menu."""
        self.token += 1
        self.button, self.entries, self.current, self.style = button_id, entries, current, style
        x = self.header_x.get(button_id, self.x)
        self.x = x - 112 if style == 'filter' else x
        self.choice = -1
        xbmcgui.Window(10000).setProperty('nickel_dropdown', str(button_id))   # entrée réelle de l'en-tête masquée
        self.layout()
        return self.token

    def onClick(self, control_id):
        self.choice = self.getControl(control_id).getSelectedPosition()
        self.close()

    def onAction(self, action):
        # 1, 2 : gauche / droite : le menu de l'entrée voisine ; 9, 10, 92 : retour
        if action.getId() in (1, 2):
            order = self.order
            ids = [b for b, _ in order]
            k = ids.index(self.button) + (-1 if action.getId() == 1 else 1) if self.button in ids else -1
            if not 0 <= k < len(ids):
                self.choice = -1
                self.close()                    # au bout de l'en-tête : le menu se referme
                return
            bid, name = order[k]
            import threading
            xbmcgui.Window(xbmcgui.getCurrentWindowId()).setFocusId(bid)
            from resources.lib.script import actions          # actions du menu voisin (nickel_pick_…, nickel_browse_…)
            t = threading.Thread(target=getattr(actions, name))
            self.threads.append(t)
            t.start()
        elif action.getId() in (9, 10, 92):
            self.choice = -1
            self.close()


# En-tête des onglets (grouplist à gauche 80, sans espace) : titre, puis case d'icône de 112 px et libellé pour chaque
# filtre. Kodi ne donne pas la position calculée des éléments d'un grouplist (getX() vaut 0) : on la recalcule avec
# la largeur des libellés, mesurée dans les polices du skin (à 2 px près ; l'entrée réelle est masquée de toute façon).
NICKEL_HEADER = [(4499, 'Inter-Bold.ttf', 48), (4501, 'Inter-SemiBold.ttf', 48), (4502, 'Inter-SemiBold.ttf', 48),
                 (4503, 'Inter-SemiBold.ttf', 48)]   # polices Nickel_Bar_Title / Nickel_Bar_Item


def _nickel_header_x(button_id):
    from PIL import ImageFont
    fonts = xbmcvfs.translatePath('special://skin/fonts/Inter/')
    x = 80
    for n, (bid, font, size) in enumerate(NICKEL_HEADER):
        if n:
            x += 112                                       # case d'icône devant le libellé
        if bid == button_id:
            return x
        label = infolabel(f'Control.GetLabel({bid})')
        try:
            x += round(ImageFont.truetype(os.path.join(fonts, font), size).getlength(label)) + 2
        except OSError:
            x += 22 * len(label)
    return x


_NICKEL_DD = None          # menu déroulé ouvert (réutilisé par le menu voisin, voir _NickelDropdown)


def _nickel_dropdown(button_id, entries, current=0, style='filter', anchor=None):
    """Déroule [(libellé, icône)] sous l'entrée button_id de l'en-tête -> indice choisi (-1 si annulé, ou si un menu
    voisin a pris sa place)."""
    global _NICKEL_DD
    d = _NICKEL_DD
    if d is not None:                                      # Gauche / Droite depuis un menu ouvert : même fenêtre
        token = d.swap(button_id, entries, current, style)
        d.done.wait()
        return d.choice if d.token == token else -1
    if anchor is None:
        order = NICKEL_DROPDOWN_ORDER['home' if condition('Window.IsActive(home)') else 'videos']
        header_x = {bid: _nickel_header_x(bid) for bid, _ in order}
        header_x.setdefault(button_id, _nickel_header_x(button_id))
    else:
        # L'en-tête des épisodes ne comporte que le choix de saison.
        order = []
        header_x = {button_id: anchor[0]}
    x = header_x[button_id]
    x = x - 112 if style == 'filter' else x
    home = xbmcgui.Window(10000)
    home.clearProperty('nickel_blur')
    home.setProperty('nickel_dropdown', str(button_id))   # déjà posée par le skin au clic (entrée masquée, touches
    try:                                                   # gardées sur l'entrée jusqu'à l'ouverture du menu)
        _nickel_blur_screen()
        d = _NickelDropdown('Nickel_Dropdown.xml', ADDON.getAddonInfo('path'), 'Default', '1080i')
        d.entries, d.current, d.x, d.style, d.button = entries, current, x, style, button_id
        d.order, d.header_x = order, header_x
        d.y = anchor[1] if anchor is not None else None
        _NICKEL_DD = d
        d.doModal()
        _NICKEL_DD = None
        d.done.set()                                       # les menus voisins attendent la fermeture
        for t in d.threads:                                # et appliquent leur choix avant la fin du script
            t.join()
        choice = d.choice if d.token == 0 else -1
        d.threads = []                                     # les fils gardaient la fenêtre : cycle jamais libéré,
        del d                                              # fenêtre perdue à chaque menu (environ 3 Mo)
        import gc
        gc.collect()
    finally:
        _NICKEL_DD = None
        home.clearProperty('nickel_dropdown')
    return choice


# Gauche / Droite dans un menu déroulé : le menu de l'entrée voisine (interface des catégories dans l'accueil, ou
# en-tête de la fenêtre Vidéos) ; au bout de l'en-tête, le menu se referme simplement
NICKEL_DROPDOWN_ORDER = {
    'home': [(4499, 'nickel_browse_section'), (4501, 'nickel_browse_seen'), (4502, 'nickel_browse_genre'), (4503, 'nickel_browse_sort')],
    'videos': [(4499, 'nickel_pick_section'), (4501, 'nickel_pick_seen'), (4502, 'nickel_pick_genre'),
               (4503, 'nickel_sort_menu')],
}


def _nickel_blur_screen(crop_top=0):
    """Capture l'écran avant l'ouverture d'un menu, puis le floute dans un processus à part (blur_process.py : décodée
    dans Kodi, la capture laissait environ 7 Mo par menu). Rend la main dès que la capture est écrite (le menu n'y
    figure pas) ; le fond flouté apparaît en fondu quand il est prêt (propriété nickel_blur de l'accueil, lue par
    Nickel_Dropdown.xml et DialogSelect.xml). crop_top (pixels sur 1080) : ne garde que ce qui est sous l'en-tête."""
    import subprocess
    import threading
    import uuid
    home = xbmcgui.Window(10000)
    home.clearProperty('nickel_blur')
    request_id = uuid.uuid4().hex
    home.setProperty('nickel_blur_request', request_id)
    shot = os.path.join(xbmcvfs.translatePath('special://temp/'), f'nickel-menu-{request_id}.png')
    xbmc.executebuiltin(f'TakeScreenshot({shot})')
    for _ in range(40):                                    # 2 s au plus
        if os.path.exists(shot) and os.path.getsize(shot) > 0:
            break
        xbmc.sleep(25)
    else:
        if os.path.exists(shot):
            os.remove(shot)
        return
    folder = xbmcvfs.translatePath('special://temp/nickel-menu-blur/')
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, f'flou-{request_id}.jpg')
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blur_process.py')
    try:
        proc = subprocess.Popen(['python3', '-I', script, shot, out, str(int(crop_top))],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except OSError as error:
        xbmc.log(f'[script.nickel.helper] flou : {error}', xbmc.LOGWARNING)
        os.remove(shot)
        return

    def publish():
        try:
            _, err = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            err = b'trop long'
        if proc.returncode or not os.path.exists(out):
            xbmc.log(f'[script.nickel.helper] flou : {err.decode(errors="replace")[-300:]}', xbmc.LOGWARNING)
            return
        if home.getProperty('nickel_blur_request') != request_id:
            os.remove(out)                                 # un autre menu a demandé son propre fond
            return
        home.setProperty('nickel_blur', out)
        now = os.path.getmtime(out)
        for name in os.listdir(folder):                    # anciens fonds (plus d'une minute)
            old = os.path.join(folder, name)
            if old != out and os.path.getmtime(old) < now - 60:
                os.remove(old)
    threading.Thread(target=publish, daemon=True).start()
