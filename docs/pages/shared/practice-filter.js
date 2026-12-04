(() => {
  const filters = document.querySelector('.practice-groups');
  const status = document.querySelector('.practice-count');
  const links = [...filters.querySelectorAll('a')];
  const sections = [...document.querySelectorAll('.practice-sections > section')];
  const counts = new Map(sections.map(section => [section.id, section.querySelectorAll('.lab-card').length]));
  const total = [...counts.values()].reduce((sum, n) => sum + n, 0);

  function update() {
    const group = location.hash.slice(1);
    const active = counts.has(group) ? group : 'all';
    for (const section of sections) section.hidden = active !== 'all' && section.id !== active;
    for (const link of links) {
      if (link.hash === '#' + active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    status.textContent = active === 'all' ? `共 ${total} 篇` : `显示 ${counts.get(active)} / ${total} 篇`;
  }

  filters.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const next = link.hasAttribute('aria-current') ? '#all' : link.hash;
    if (next !== location.hash) history.pushState(null, '', next);
    update();
  });
  window.addEventListener('hashchange', update);
  update();
})();
