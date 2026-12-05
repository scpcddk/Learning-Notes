// Embedded in standalone labs so downloaded HTML works without a server.
(() => {
  const root = document.documentElement;
  const key = 'learning-notes-theme';
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  let host;
  try {
    if (window.parent !== window) host = window.parent.document.documentElement;
  } catch { /* Cross-origin frames still follow their browser preference. */ }

  function apply() {
    let value = host?.dataset.theme;
    if (!value && location.protocol === 'file:') value = new URLSearchParams(location.search).get('theme');
    if (value !== 'dark' && value !== 'light') {
      try { value = localStorage.getItem(key); } catch {}
    }
    const darkDefault = root.dataset.themeDefault !== 'light' && scheme.matches;
    root.dataset.theme = value === 'dark' || value === 'light'
      ? value : darkDefault ? 'dark' : 'light';
  }
  if (host) new MutationObserver(apply).observe(host, { attributes: true, attributeFilter: ['data-theme'] });
  window.addEventListener('storage', apply);
  scheme.addEventListener('change', apply);
  apply();
})();
