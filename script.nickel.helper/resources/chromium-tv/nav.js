// Adresse ou recherche Google à partir du texte saisi (ou dicté)
function nickelTarget(text) {
  const t = text.trim();
  if (!t) return null;
  if (/^[a-z]+:\/\//i.test(t)) return t;
  if (!/\s/.test(t) && /^[^.]+\.[^.]{2,}/.test(t)) return "https://" + t;
  return "https://www.google.com/search?q=" + encodeURIComponent(t);
}
