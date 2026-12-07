// Toutes les pages (skin Nickel, Chromium de la session TV) :
//  - Retour de la télécommande (Échap) : page précédente, sauf si la page l'a déjà utilisée (fermer un menu) ou si
//    une vidéo est en plein écran (Échap en sort) ;
//  - Haut alors que la page est tout en haut et qu'aucun lien n'est plus haut : barre de recherche / d'adresse.
(() => {
  let bar = null;
  function target(text) {
    const t = text.trim();
    if (!t) return null;
    if (/^[a-z]+:\/\//i.test(t)) return t;
    if (!/\s/.test(t) && /^[^.]+\.[^.]{2,}/.test(t)) return "https://" + t;
    return "https://www.google.com/search?q=" + encodeURIComponent(t);
  }
  function closeBar() { if (bar) { bar.remove(); bar = null; } }
  function openBar() {
    if (bar) return;
    bar = document.createElement("div");
    const root = bar.attachShadow({ mode: "open" });   // ouvert : le clavier Nickel y trouve le champ
    root.innerHTML = `<style>
      .b { position: fixed; z-index: 2147483647; top: 24px; left: 80px; right: 80px; }
      input { width: 100%; box-sizing: border-box; font: 36px sans-serif; padding: 18px 28px; border-radius: 16px;
              border: 3px solid #e8a33d; background: #1b1b1a; color: #ebedee; outline: none;
              box-shadow: 0 12px 40px rgba(0,0,0,.6); }
    </style><div class="b"><input type="text" spellcheck="false" autocomplete="off"></div>`;
    const input = root.querySelector("input");
    input.value = location.href;
    input.addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (e.key === "Enter") { const u = target(input.value); if (u) location.href = u; closeBar(); }
      else if (e.key === "Escape" || e.key === "ArrowDown") { e.preventDefault(); closeBar(); }
    });
    document.documentElement.append(bar);
    input.focus(); input.select();
  }
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (bar || e.defaultPrevented || document.fullscreenElement) return;
      e.preventDefault();
      history.back();
    } else if (e.key === "ArrowUp" && !bar) {
      const before = document.activeElement, y = window.scrollY;
      const editing = before && (before.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(before.tagName));
      if (editing || y > 0) return;
      setTimeout(() => { if (document.activeElement === before && window.scrollY === 0) openBar(); }, 120);
    }
  });
})();
