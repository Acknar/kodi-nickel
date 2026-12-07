// Clavier Nickel (Chromium de la session TV) : s'affiche en bas de l'écran dès qu'un champ de texte a le focus, se
// pilote à la télécommande. Flèches : choisir une touche ; OK : la taper ; Retour : fermer le clavier. Touches
// spéciales : Valider (Entrée dans le champ, ou envoi du formulaire), Retour arrière, Effacer (vide le champ), Maj,
// Symboles, disposition (QWERTY / AZERTY, retenue), Espace, ← et → (curseur). Le texte du champ est recopié en haut du clavier, avec le curseur. Le texte est
// inséré par la commande d'édition du navigateur (les sites voient une vraie saisie). La dictée (bouton micro) tape
// dans le même champ, clavier ouvert ou non.
// Vrai clavier : dès qu'une touche de saisie y est tapée, le clavier Nickel se ferme et ne s'ouvre plus de lui-même
// pendant 5 minutes après la dernière touche (dans tous les onglets) ; Entrée garde alors son rôle habituel.
(() => {
  if (window.__nickelKeyboard) return;
  window.__nickelKeyboard = true;

  // Même disposition que le clavier Nickel de Kodi : en haut le texte du champ (avec le curseur) et Valider ; grille
  // de 13 colonnes, rangées centrées ; à droite Effacer, Tout effacer, Maj, Symboles ; en bas ← Espace →.
  // Positions en unités de touche (15 de large : 13 pour la grille, 2 pour la colonne de droite).
  const LAYOUTS = {
    qwerty: { normal: ["1234567890-=`", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"],
              shift: ["!@#$%^&*()_+~", "QWERTYUIOP{}|", 'ASDFGHJKL:"', "ZXCVBNM<>?"] },
    azerty: { normal: ["1234567890°+", "azertyuiop^$", "qsdfghjklmù*", "wxcvbn,;:!"],
              shift: ["&é\"'(-è_çà)=", "AZERTYUIOP¨£", "QSDFGHJKLM%µ", "WXCVBN?./§"] },
  };
  const SYMBOLS = ["€£¥°§«»¿¡©®™µ", "àâäçéèêëîïôöù", "ûüÿœæñ¨´^•…", "@#&%*+=<>|"];
  const LAYOUT_NAMES = { qwerty: "QWERTY", azerty: "AZERTY" };
  // colonne de droite, sous Valider : Retour arrière, Effacer (vide le champ), Maj, Symboles ; la disposition est à la
  // hauteur de la rangée du bas (Espace, puis ← → du curseur)
  const SIDE = [["back", "Retour arrière"], ["clear", "Effacer"], ["shift", "Maj"], ["sym", "Symboles"]];
  let layout = "qwerty";                                 // même disposition que le clavier Nickel de Kodi par défaut
  try { chrome.storage.local.get("kbLayout", (v) => { if (LAYOUTS[v.kbLayout]) layout = v.kbLayout; }); } catch (e) { /* */ }
  const TEXT_TYPES = /^(text|search|email|url|password|tel|number)$/i;

  let host = null, root = null, target = null, shift = false, sym = false;
  const REAL_KEYS_MS = 5 * 60 * 1000;
  let realKeys = 0;                                    // dernière touche de saisie d'un vrai clavier
  try {
    chrome.storage.local.get("realKeys", (v) => { realKeys = Math.max(realKeys, v.realKeys || 0); });
  } catch (e) { /* page sans accès au stockage de l'extension */ }
  function typing() { return Date.now() - realKeys < REAL_KEYS_MS; }
  function noteRealKey() {
    realKeys = Date.now();
    try { chrome.storage.local.set({ realKeys }); } catch (e) { /* idem */ }
  }

  function deepActive() {
    let el = document.activeElement;
    while (el && el.shadowRoot && el.shadowRoot.activeElement) el = el.shadowRoot.activeElement;
    return el;
  }
  function editable(el) {
    if (!el || el.disabled || el.readOnly) return false;
    if (el.tagName === "TEXTAREA" || el.isContentEditable) return true;
    return el.tagName === "INPUT" && TEXT_TYPES.test(el.type || "text");
  }
  function keys() {
    // [{kind, label, x, w, r}] : r = rangée (0 : texte et Valider ; 1 à 4 : grille ; 5 : Espace ← → et disposition)
    const out = [{ kind: "ok", label: "Valider", x: 13, w: 2, r: 0 }];
    const rowsChars = sym ? SYMBOLS : LAYOUTS[layout][shift ? "shift" : "normal"];
    rowsChars.forEach((chars, n) => {
      const list = [...chars], off = (13 - list.length) / 2;
      list.forEach((c, k) => out.push({ kind: "char", label: c, x: off + k, w: 1, r: n + 1 }));
      out.push({ kind: SIDE[n][0], label: SIDE[n][1], x: 13, w: 2, r: n + 1 });
    });
    out.push({ kind: "space", label: "Espace", x: 0, w: 9, r: 5 }, { kind: "left", label: "←", x: 9, w: 2, r: 5 },
             { kind: "right", label: "→", x: 11, w: 2, r: 5 },
             { kind: "layout", label: LAYOUT_NAMES[layout], x: 13, w: 2, r: 5 });
    return out;
  }
  let cur = null;                                       // touche sélectionnée {r, x}
  function current(list) {
    const same = list.filter((k) => k.r === cur.r);
    return same.find((k) => k.x <= cur.x + 0.01 && cur.x < k.x + k.w - 0.01) || same[0];
  }
  function mirror() {
    if (!root || !target) return;
    const box = root.querySelector(".t");
    let text = "value" in target ? target.value : target.innerText || "";
    let pos = typeof target.selectionStart === "number" ? target.selectionStart : text.length;
    if (target.type === "password") text = "•".repeat(text.length);
    const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    box.innerHTML = esc(text.slice(0, pos)) + '<i class="c"></i>' + esc(text.slice(pos));
  }
  function render() {
    const list = keys();
    if (!cur) cur = { r: 1, x: 0 };
    const k0 = current(list);
    cur = { r: k0.r, x: k0.x + Math.min(cur.x - k0.x, k0.w - 0.5) };
    const html = list.map((k) => `<span class="key ${k === k0 ? "f" : ""} ${k.kind !== "char" ? "s" : ""}
        ${(k.kind === "shift" && shift) || (k.kind === "sym" && sym) ? "on" : ""}"
        style="left:calc(${k.x} * var(--u)); top:calc(${k.r} * var(--p)); width:calc(${k.w} * var(--u) - var(--g))">${
        k.label === " " ? "&nbsp;" : k.label.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</span>`).join("");
    root.querySelector(".k").innerHTML = '<div class="t"></div>' + html;
    mirror();
  }
  function move(dr, dc) {
    const list = keys(), k0 = current(list);
    if (dc) {
      const row = list.filter((k) => k.r === k0.r).sort((a, b) => a.x - b.x);
      const n = row[(row.indexOf(k0) + dc + row.length) % row.length];
      cur = { r: n.r, x: n.x + Math.min(cur.x - k0.x, n.w - 0.5) };
    } else {
      const r = k0.r + dr;
      const row = list.filter((k) => k.r === r);
      if (!row.length) return;
      // la touche de la rangée d'arrivée sous la même colonne (sinon la plus proche)
      const cx = cur.x;
      const hit = row.find((k) => k.x <= cx && cx < k.x + k.w)
        || row.reduce((a, b) => (Math.abs(b.x + b.w / 2 - cx) < Math.abs(a.x + a.w / 2 - cx) ? b : a));
      cur = { r, x: Math.max(hit.x, Math.min(cx, hit.x + hit.w - 0.5)) };
    }
    render();
  }
  function open(el) {
    target = el;
    if (host) { render(); return; }
    host = document.createElement("div");
    root = host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>
      .p { position: fixed; z-index: 2147483647; left: 0; right: 0; bottom: 0; padding: 2.4vh 0 2vh;
           background: rgba(12,12,11,.96); box-shadow: 0 -10px 40px rgba(0,0,0,.6); user-select: none;
           font: 600 3vh "Inter", sans-serif; color: #ebedee; }
      /* touches de chiffres et de lettres carrées : le pas horizontal (--u) est celui des rangées (--p) */
      .k { position: relative; margin: 0 auto; --p: 8vh; --u: var(--p); --g: .9vh;
           width: calc(15 * var(--u) - var(--g)); height: calc(6 * var(--p) - var(--g)); }
      .key { position: absolute; height: calc(var(--p) - var(--g)); display: flex; align-items: center;
             justify-content: center; border-radius: 1.1vh; background: #1f1f1e; color: #d8dadb; }
      .key.s { font-size: 2.1vh; white-space: nowrap; }
      .key.on { color: #e8a33d; }
      .key.f { background: #e4dccd; color: #141413; }
      .t { position: absolute; left: 0; top: 0; width: calc(13 * var(--u) - var(--g)); height: calc(var(--p) - var(--g));
           border-radius: 1.1vh; background: #2a2a29; display: flex; align-items: center; padding: 0 1.4vw;
           box-sizing: border-box; font-weight: 500; white-space: pre; overflow: hidden; }
      .c { display: inline-block; width: .2vw; height: 3.6vh; background: #ebedee; margin: 0 .1vw;
           animation: b 1s steps(1) infinite; }
      @keyframes b { 50% { opacity: 0; } }
      .h { text-align: center; color: #8a8c8e; font: 400 2vh sans-serif; margin-top: 1vh; }
    </style><div class="p"><div class="k"></div>
      <div class="h">Flèches : choisir · OK : taper · Retour : fermer le clavier · micro : dictée</div></div>`;
    document.documentElement.append(host);
    render();
  }
  function close() {
    if (host) { host.remove(); host = null; root = null; }
  }
  function type(text) {
    if (!target) return;
    target.focus();
    if (!document.execCommand("insertText", false, text) && "value" in target) {
      target.value += text;
      target.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }
  function caret(step) {
    // curseur d'un caractère vers la gauche ou la droite (champ ou zone de texte, ou texte modifiable de la page)
    target.focus();
    if (typeof target.selectionStart === "number") {
      const pos = Math.max(0, Math.min(target.value.length, (step < 0 ? target.selectionStart : target.selectionEnd) + step));
      target.setSelectionRange(pos, pos);
    } else {
      const sel = window.getSelection();
      if (sel) sel.modify("move", step < 0 ? "backward" : "forward", "character");
    }
  }
  function submit() {
    const el = target;
    close();
    if (!el) return;
    el.focus();
    const opts = { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true };
    const go = el.dispatchEvent(new KeyboardEvent("keydown", opts));
    el.dispatchEvent(new KeyboardEvent("keyup", opts));
    if (go && el.form) el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit();
  }
  function press() {
    const k = current(keys()), kind = k.kind, value = k.label;
    if (kind === "char") { type(value); if (shift) { shift = false; render(); } }
    else if (kind === "space") type(" ");
    else if (kind === "back") { target.focus(); document.execCommand("delete"); }
    else if (kind === "layout") {
      layout = layout === "qwerty" ? "azerty" : "qwerty";
      try { chrome.storage.local.set({ kbLayout: layout }); } catch (e) { /* */ }
      render();
    }
    else if (kind === "left" || kind === "right") caret(kind === "left" ? -1 : 1);
    else if (kind === "clear") { target.focus(); document.execCommand("selectAll"); document.execCommand("delete"); }
    else if (kind === "shift") { shift = !shift; sym = false; render(); }
    else if (kind === "sym") { sym = !sym; shift = false; render(); }
    else if (kind === "ok") { submit(); return; }
    mirror();
  }

  // touches de la télécommande : prises avant la page et avant la navigation spatiale tant que le clavier est ouvert
  window.addEventListener("keydown", (e) => {
    if (!e.isTrusted) return;          // Entrée simulée par Valider (ou par la page) : laissée au champ
    // touche de saisie d'un vrai clavier (lettre, chiffre, Effacer) : clavier Nickel fermé, saisie normale
    if ((e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey) || e.key === "Backspace" || e.key === "Delete") {
      noteRealKey();
      close();
      return;
    }
    if (!host) {
      if (typing()) return;
      // OK sur un champ déjà sélectionné (clavier fermé) : rouvre le clavier
      if (e.key === "Enter" && editable(deepActive()) && !e.isComposing) {
        e.preventDefault(); e.stopImmediatePropagation(); open(deepActive());
      }
      return;
    }
    const moves = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] };
    if (moves[e.key]) {
      move(...moves[e.key]);
    } else if (e.key === "Enter") {
      press();
    } else if (e.key === "Escape") {
      close();
    } else {
      return;                       // autres touches (clavier réel, dictée) : saisie normale dans le champ
    }
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);

  // un champ de texte prend le focus : clavier ; le focus part ailleurs : clavier fermé
  document.addEventListener("focusin", () => {
    const el = deepActive();
    if (editable(el) && !typing()) open(el);
  }, true);
  document.addEventListener("focusout", () => {
    setTimeout(() => {
      const el = deepActive();
      if (host && !editable(el)) close();
      else if (host && el !== target) open(el);
    }, 0);
  }, true);
  document.addEventListener("input", () => mirror(), true);
  window.nickelKeyboardOpen = (el) => open(el || deepActive());
})();
