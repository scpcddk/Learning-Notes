/* One preference across catalogs and readers; no dependency on network/storage. */
(() => {
  const root = document.documentElement;
  const key = 'learning-notes-theme';
  const system = matchMedia('(prefers-color-scheme: dark)');
  let preference;
  let updatePageLight;
  try { preference = localStorage.getItem(key); } catch {}
  const valid = value => value === 'dark' || value === 'light';
  root.dataset.theme = valid(preference) ? preference : system.matches ? 'dark' : 'light';

  function syncThemeColor() {
    const color = root.dataset.theme === 'dark' ? '#222d27' : '#f7f8f4';
    let meta = document.querySelector('meta[name="theme-color"]');
    if (!meta && document.head) {
      meta = document.createElement('meta');
      meta.name = 'theme-color';
      document.head.append(meta);
    }
    if (meta && meta.content !== color) meta.content = color;
  }
  syncThemeColor();

  function updateControls() {
    syncThemeColor();
    const dark = root.dataset.theme === 'dark';
    for (const button of document.querySelectorAll('#theme, #theme-btn, .catalog-theme')) {
      button.setAttribute('aria-label', dark ? '切换浅色模式' : '切换深色模式');
      button.setAttribute('aria-pressed', String(dark));
      button.title = dark ? '切换浅色模式' : '切换深色模式';
      button.textContent = dark ? '浅色' : '深色';
    }
  }

  function setupPageLight() {
    const body = document.body;
    const motion = matchMedia('screen and (min-width: 769px) and (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference) and (forced-colors: none)');
    const light = document.createElement('div');
    light.className = 'ln-page-light';
    light.setAttribute('aria-hidden', 'true');
    let frame = 0;
    let x, y;
    let active = false;
    let idle;
    const drafting = body.querySelector(':scope > .page-ornament:not(.lab-ornament)');
    if (drafting) light.append(document.createElement('span'));
    let supported = null;

    function fade() {
      clearTimeout(idle);
      cancelAnimationFrame(frame);
      frame = 0;
      if (active) {
        active = false;
        light.removeAttribute('data-active');
      }
    }

    function ensureReady() {
      if (!motion.matches) {
        supported = false;
        fade();
        light.remove();
        return false;
      }
      if (supported !== null) return supported;
      if (!light.isConnected) body.prepend(light);
      const surface = getComputedStyle(body);
      supported = surface.backgroundImage === 'none' && surface.backgroundColor === getComputedStyle(light).color;
      if (!supported) {
        fade();
        light.remove();
      }
      return supported;
    }

    function update() {
      supported = null;
      if (light.isConnected) ensureReady();
    }

    root.addEventListener('pointermove', event => {
      if (event.pointerType === 'touch' || body.classList.contains('focused') || !ensureReady()) return;
      x = event.clientX;
      y = event.clientY;
      if (!frame) frame = requestAnimationFrame(() => {
        frame = 0;
        light.style.transform = `translate3d(${x}px, ${y}px, 0) translate(-50%, -50%)`;
        if (drafting) {
          // Counter-translate the repeating artwork so it stays on the grid.
          light.firstElementChild.style.transform = `translate3d(${-(x % 480)}px, ${-(y % 320)}px, 0)`;
          clearTimeout(idle);
          idle = setTimeout(fade, 140);
        }
        if (!active) {
          active = true;
          light.setAttribute('data-active', '');
        }
      });
    }, {passive: true});
    root.addEventListener('pointerleave', fade);
    root.addEventListener('pointercancel', fade);
    window.addEventListener('blur', fade);
    window.addEventListener('pagehide', fade);
    motion.addEventListener('change', update);
    if (drafting) {
      const visibility = () => {
        body.toggleAttribute('data-paper-paused', document.hidden);
        if (document.hidden) fade();
      };
      document.addEventListener('visibilitychange', visibility);
      visibility();
    }
    return update;
  }

  new MutationObserver(() => {
    updateControls();
    updatePageLight?.();
  }).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  document.addEventListener('DOMContentLoaded', () => {
    updateControls();
    updatePageLight = setupPageLight();
    document.querySelector('.catalog-theme')?.addEventListener('click', () => {
      const value = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = value;
      preference = value;
      try { localStorage.setItem(key, value); } catch {}
    });
  });
  document.addEventListener('click', event => {
    if (event.target.closest('#theme, #theme-btn, .catalog-theme')) preference = root.dataset.theme;
  });
  window.addEventListener('storage', event => {
    if (event.key !== key && event.key !== null) return;
    preference = event.newValue;
    root.dataset.theme = valid(preference) ? preference : system.matches ? 'dark' : 'light';
  });
  system.addEventListener('change', event => {
    try { preference = localStorage.getItem(key); } catch {}
    if (!valid(preference)) root.dataset.theme = event.matches ? 'dark' : 'light';
  });
})();
