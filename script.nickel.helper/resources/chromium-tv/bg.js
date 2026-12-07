// Au démarrage de Chromium, l'onglet ouvert d'office est la page Nouvel onglet de Chromium (celle de Google) : le
// remplacement de l'extension ne vaut que pour les onglets ouverts ensuite. Cet onglet passe donc à la page Nickel.
const PAGE = chrome.runtime.getURL("newtab.html?f");   // ?f : déjà rechargée, focus dans la page
function toNickel() {
  chrome.tabs.query({}, (tabs) => {
    for (const t of tabs) {
      const u = t.pendingUrl || t.url || "";
      if (u.startsWith("chrome://newtab") || u.startsWith("chrome-search://") || u.includes("/_/chrome/newtab")) {
        chrome.tabs.update(t.id, { url: PAGE });
      }
    }
  });
}
chrome.runtime.onStartup.addListener(toNickel);
chrome.runtime.onInstalled.addListener(toNickel);
toNickel();
