(() => {
  const $ = id => document.getElementById(id);
  const id = 'note-06415abcd721';
  const body = document.body;
  const article = $('note-body');
  const rail = $('rail');
  const actions = document.querySelector('.top-actions');
  const compact = matchMedia('(max-width: 1230px)');
  const number = i => String(i + 1).padStart(2, '0');
  const clean = s => s.replace(/^[一二三四五六七八九十]+、/, '');
  const icon = path => '<svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
  actions.insertAdjacentHTML('beforeend', `
    <button id="focus" aria-pressed="false" title="专注阅读">${icon('M3 9V4h5m8 0h5v5m0 6v5h-5M8 20H3v-5')}<span>专注阅读</span></button>
    <button id="outline" aria-controls="rail" aria-expanded="false" aria-label="本篇目录">${icon('M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1')}</button>
    <details id="more"><summary aria-label="更多操作" title="更多操作">•••</summary><div></div></details>`);
  const more = $('more');
  const panel = more.querySelector('div');
  panel.append($('source'), $('print'), ...document.querySelectorAll('.ln-topbar-links > *'));
  $('source').textContent = 'Markdown 原文 ↗';
  $('focus').setAttribute('aria-label','专注阅读');
  $('focus').onclick = () => {
    const anchor = [...article.children].find(el => el.getBoundingClientRect().bottom > 70);
    const offset = anchor?.getBoundingClientRect().top;
    const on = body.classList.toggle('focused');
    if (anchor && scrollY > 0) window.scrollBy({top:anchor.getBoundingClientRect().top-offset,behavior:'instant'});
    $('focus').title = $('focus').ariaLabel = on ? '退出专注' : '专注阅读';
    $('focus').setAttribute('aria-pressed', on);
    $('focus').querySelector('span').textContent = on ? '退出专注' : '专注阅读';
    setOutline(false);
  };
  const details = rail.querySelector('details');
  const summary = details.querySelector('summary');
  summary.innerHTML = '本篇目录 <small>CONTENTS</small>' + icon('M6 9l6 6 6-6');
  function setOutline(open) {
    body.classList.toggle('show-outline', open);
    $('outline').setAttribute('aria-expanded',open);
    if (open) details.open = true;
  }
  $('outline').onclick = () => setOutline(!body.classList.contains('show-outline'));
  compact.onchange = () => setOutline(false);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      if (body.classList.contains('show-outline')) $('outline').focus();
      setOutline(false);
      more.open = false;
    }
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('#more summary')) more.open = false;
    if (!e.target.closest('#outline, #rail') || e.target.closest('#toc a')) setOutline(false);
    const link = e.target.closest('a[href^="#"]');
    if (!link || !link.hash) return;
    if (link.hash === '#main') { e.preventDefault(); document.querySelector('main').focus(); return; }
    if (link.hash.startsWith('#'+id)) {
      const target = $(link.hash.slice(1)) || $('doc-title');
      e.preventDefault();
      e.stopPropagation();
      history.pushState(null,'',location.href.split('#')[0]+link.hash);
      window.scrollTo({top:target.getBoundingClientRect().top + scrollY - 90,behavior:'instant'});
      if (link.closest('#sidebar')) $('shade').click();
    } else link.setAttribute('href','index.html'+link.hash);
  },true);
  // The base reader owns hashchange. Keep its original template on other notes.
  window.addEventListener('hashchange', e => {
    e.stopImmediatePropagation();
    if (!location.hash.startsWith('#'+id)) location.replace('index.html'+location.hash);
    else if (location.hash === '#'+id) window.scrollTo({top:0,behavior:'instant'});
    else $(location.hash.slice(1))?.scrollIntoView();
  },true);

  function decorate() {
    if (!article.querySelector('h2') || article.dataset.book) return;
    article.dataset.book = 'true';
    ready.disconnect();
    $('doc-group').innerHTML = '<span>CLOUD NATIVE</span> <i></i> DOCKER';
    $('doc-title').insertAdjacentHTML('afterend',`
      <p class="lead">让本地、CI 和服务器获得同一个应用版本，能够追溯、更新和回退。</p>
      <div class="subjects"><span>Docker</span><span>GHCR</span><span>CI/CD</span></div>`);
    const intro = article.querySelector('blockquote');
    if (intro) {
      const lines = intro.textContent.trim().split('\n');
      const note = document.createElement('aside');
      note.className = 'environment';
      note.textContent = lines.slice(1).join(' ');
      article.querySelector('h3').before(note);
      intro.remove();
    }
    const heads = [...article.querySelectorAll('h2')];
    const links = [...$('toc').querySelectorAll('a:not(.sub)')];
    heads.forEach((h,i) => {
      h.textContent = clean(h.textContent);
      const link = links[i];
      link.textContent = h.textContent;
      link.title = h.textContent;
      h.dataset.no = link.dataset.no = number(i);
    });
    const code = article.querySelector('code.language-text');
    if (code && code.textContent.includes('ghcr.io/')) {
      const fig = code.closest('figure');
      const ref = code.textContent.split('\n')[0];
      fig.classList.add('reference');
      fig.previousElementSibling.remove();
      fig.querySelector('figcaption span').innerHTML = '<b>FIG. 01</b> 镜像引用结构';
      code.textContent = ref;
      fig.querySelector('pre').hidden = true;
      const parts = ref.split(/[/:]/);
      const labels = ['注册服务','命名空间','镜像名称','版本标签'];
      const strip = document.createElement('div');
      strip.className = 'reference-parts';
      parts.forEach((part,i) => {
        const item = document.createElement('div');
        item.innerHTML = '<strong></strong><small>'+labels[i]+'</small>';
        item.firstChild.textContent = part;
        strip.append(item);
      });
      fig.append(strip);
    }
    article.querySelectorAll('.code-block').forEach(fig => {
      const code = fig.querySelector('code');
      fig.classList.toggle('terminal', /language-(bash|shell|sh)$/.test(code.className));
      fig.classList.toggle('short', !fig.classList.contains('reference') && !code.textContent.trim().includes('\n'));
      const copy = fig.querySelector('.copy-code');
      copy.title = copy.ariaLabel = fig.classList.contains('reference') ? '复制完整镜像引用' : '复制代码';
      const draw = () => {
        if (copy.textContent === '复制代码') copy.innerHTML = icon('M8 8h12v13H8zM4 16V3h12');
      };
      draw();
      new MutationObserver(draw).observe(copy,{childList:true});
    });
    const update = () => {
      let parent;
      for (const link of $('toc').children) {
        if (!link.classList.contains('sub')) parent = link;
        if (link.classList.contains('active')) break;
      }
      let expanded = false;
      for (const link of $('toc').children) {
        if (link.classList.contains('sub')) link.hidden = !expanded;
        else {
          expanded = link === parent;
          link.classList.toggle('current',expanded);
        }
      }
    };
    new MutationObserver(update).observe($('toc'),{attributes:true,attributeFilter:['class'],subtree:true});
    update();
    if (location.hash.includes('-h')) requestAnimationFrame(()=>$(location.hash.slice(1))?.scrollIntoView());
  }
  const ready = new MutationObserver(decorate);
  ready.observe(article,{childList:true});
  decorate();
})();
