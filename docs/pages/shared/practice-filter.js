(() => {
  const filters = document.querySelector('.practice-groups');
  const status = document.querySelector('.practice-count');
  const input = document.getElementById('practice-filter-input');
  const empty = document.getElementById('practice-filter-empty');
  const links = [...filters.querySelectorAll('a')];
  const sections = [...document.querySelectorAll('.practice-sections > section')];
  const cardsBySection = new Map(sections.map(section => [
    section.id,
    [...section.querySelectorAll('.lab-card')].map(card => ({
      card,
      haystack: (section.querySelector('h2')?.textContent + ' ' + card.textContent).toLowerCase(),
    })),
  ]));
  const counts = new Map(sections.map(section => [section.id, cardsBySection.get(section.id).length]));
  const total = [...counts.values()].reduce((sum, n) => sum + n, 0);

  function update() {
    const group = location.hash.slice(1);
    const active = counts.has(group) ? group : 'all';
    const terms = (input?.value || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const section of sections) {
      const inGroup = active === 'all' || section.id === active;
      let sectionShown = 0;
      for (const { card, haystack } of cardsBySection.get(section.id)) {
        const match = inGroup && terms.every(t => haystack.includes(t));
        card.hidden = !match;
        if (match) sectionShown++;
      }
      section.hidden = sectionShown === 0;
      shown += sectionShown;
    }
    for (const link of links) {
      if (link.hash === '#' + active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    if (empty) empty.hidden = shown > 0;
    if (terms.length) status.textContent = `匹配 ${shown} / ${total} 篇`;
    else status.textContent = active === 'all' ? `共 ${total} 篇` : `显示 ${counts.get(active)} / ${total} 篇`;
  }

  filters.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const next = link.hasAttribute('aria-current') ? '#all' : link.hash;
    if (next !== location.hash) history.pushState(null, '', next);
    update();
  });
  input?.addEventListener('input', update);
  window.addEventListener('hashchange', update);
  update();
})();
