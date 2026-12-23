// Embedded in standalone labs so downloaded HTML works without a server.
(() => {
  const root = document.documentElement;
  const key = 'learning-notes-theme';
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  let host;
  try {
    if (window.parent !== window) host = window.parent.document.documentElement;
  } catch { /* Cross-origin frames still follow their browser preference. */ }

  function syncButtons() {
    const dark = root.dataset.theme === 'dark';
    for (const btn of document.querySelectorAll('#theme, .ln-lab-theme')) {
      btn.setAttribute('aria-pressed', String(dark));
      btn.setAttribute('aria-label', dark ? '切换浅色模式' : '切换深色模式');
      btn.title = dark ? '切换浅色模式' : '切换深色模式';
      btn.textContent = dark ? '浅色' : '深色';
    }
  }

  function apply() {
    let value = host?.dataset.theme;
    if (!value && location.protocol === 'file:') value = new URLSearchParams(location.search).get('theme');
    if (value !== 'dark' && value !== 'light') {
      try { value = localStorage.getItem(key); } catch {}
    }
    const darkDefault = root.dataset.themeDefault !== 'light' && scheme.matches;
    root.dataset.theme = value === 'dark' || value === 'light'
      ? value : darkDefault ? 'dark' : 'light';
    syncButtons();
  }

  function toggleTheme() {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem(key, next); } catch {}
    syncButtons();
  }

  function mountCoaThemeToggle() {
    if (root.dataset.labKind !== 'coa' || document.getElementById('theme')) return;
    const headerWrap = document.querySelector('header.masthead > .wrap, header.top > .wrap');
    if (!headerWrap) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'theme';
    btn.className = 'ln-lab-theme';
    btn.addEventListener('click', toggleTheme);
    const links = headerWrap.querySelector('.ln-topbar-links');
    if (links) {
      links.prepend(btn);
    } else {
      const label = headerWrap.querySelector('.course, .eyebrow');
      if (label) {
        let row = headerWrap.querySelector('.ln-lab-top-row');
        if (!row) {
          row = document.createElement('div');
          row.className = 'ln-lab-top-row';
          label.before(row);
          row.append(label);
        }
        row.append(btn);
      } else {
        headerWrap.prepend(btn);
      }
    }
    syncButtons();
  }

  if (host) new MutationObserver(apply).observe(host, { attributes: true, attributeFilter: ['data-theme'] });
  new MutationObserver(syncButtons).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  window.addEventListener('storage', apply);
  scheme.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    mountCoaThemeToggle();
    syncButtons();
  });
  apply();
})();
