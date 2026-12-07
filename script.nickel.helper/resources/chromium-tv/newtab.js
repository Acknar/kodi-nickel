// Page de départ : champ de recherche sélectionné d'emblée (la dictée de la télécommande y tape le texte), puis
// favoris et sites fréquents en tuiles, atteints avec les flèches (navigation spatiale de Chromium).
//
// Ouverte comme page Nouvel onglet, Chromium garde le focus clavier dans sa barre d'adresse (cachée en plein écran) :
// les touches de la télécommande n'arrivent pas à la page. Rechargée une fois par l'extension (?f), la page reçoit le
// focus.
if (!location.search.includes("f")) {
  chrome.tabs.getCurrent((t) => { if (t) chrome.tabs.update(t.id, { url: chrome.runtime.getURL("newtab.html?f") }); });
}
const q = document.getElementById("q");
document.getElementById("search").addEventListener("submit", (e) => {
  e.preventDefault();
  const url = nickelTarget(q.value);
  if (url) location.href = url;
});
// Haut depuis une tuile sans tuile au-dessus : le champ de recherche
document.addEventListener("keydown", (e) => {
  const before = document.activeElement;
  if (e.key !== "ArrowUp" || !before || !before.classList.contains("tile")) return;
  setTimeout(() => { if (document.activeElement === before) q.focus(); }, 80);
});
q.addEventListener("keydown", (e) => {          // Bas depuis le champ : première tuile
  if (e.key === "ArrowDown") { const t = document.querySelector(".tile"); if (t) { e.preventDefault(); t.focus(); } }
});
function icon(url) {
  const u = new URL(chrome.runtime.getURL("/_favicon/"));
  u.searchParams.set("pageUrl", url); u.searchParams.set("size", "64");
  return u.toString();
}
function fill(id, items, emptyText) {
  const row = document.getElementById(id);
  if (!items.length) { row.innerHTML = `<div class="empty">${emptyText}</div>`; return; }
  for (const { title, url } of items) {
    const a = document.createElement("a");
    a.className = "tile"; a.href = url;
    const img = document.createElement("img"); img.src = icon(url);
    const s = document.createElement("span");
    s.textContent = title || new URL(url).hostname.replace(/^www\./, "");
    a.append(img, s); row.append(a);
  }
}
chrome.bookmarks.getTree((tree) => {
  const out = [];
  (function walk(nodes) { for (const n of nodes) { if (n.url) out.push(n); if (n.children) walk(n.children); } })(tree);
  fill("favs", out.slice(0, 24), "Aucun favori : Ctrl+D sur une page, ou l'étoile de la barre d'adresse.");
});
chrome.topSites.get((sites) => fill("top", sites.slice(0, 12), "Les sites visités apparaîtront ici."));
q.focus();
