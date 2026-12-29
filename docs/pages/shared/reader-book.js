// Reader controls are mounted once. Reformat only when the reader replaces an article.
(() => {
  const $ = id => document.getElementById(id);
  const body = document.body;
  const host = $('note-body') || $('main-content');
  const actions = document.querySelector('.top-actions');
  if (!host || !actions) return;
  const number = i => String(i + 1).padStart(2, '0');
  const icon = path => '<svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const native = $('rail') || $('reading-rail');
  const rail = native || make('aside', 'reading-rail');
  if (!native) {
    // Linux, algorithms and discrete mathematics previously had no native rail.
    const layout = $('document');
    const column = make('div','article-main');
    column.append(...layout.childNodes);
    layout.classList.add('document-layout');
    rail.id = 'rail';
    rail.innerHTML = '<nav id="toc" class="toc" aria-label="本篇目录"></nav>';
    layout.append(column,rail);
  }
  const toc = $('toc');
  if (!rail.querySelector('details')) {
    const wrap = make('details','');
    wrap.open = true;
    wrap.innerHTML = '<summary class="rail-label"></summary>';
    rail.querySelector('.rail-label')?.remove();
    wrap.append(toc);
    rail.prepend(wrap);
  }
  const details = rail.querySelector('details');
  details.querySelector('summary').innerHTML = '本篇目录 <small>CONTENTS</small>' + icon('M6 9l6 6 6-6');
  actions.insertAdjacentHTML('beforeend', `
    <button type="button" id="focus" aria-pressed="false" title="专注阅读" aria-label="专注阅读">${icon('M3 9V4h5m8 0h5v5m0 6v5h-5M8 20H3v-5')}<span>专注阅读</span></button>
    <button type="button" id="outline" aria-controls="${rail.id}" aria-expanded="false" aria-label="本篇目录">${icon('M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1')}</button>
    <details id="more"><summary aria-label="更多操作" title="更多操作">•••</summary><div></div></details>`);
  const more = $('more');
  const panel = more.querySelector('div');
  const FONT_KEY = 'learning-notes-font-size';
  const fontRow = make('div', 'ln-font-row');
  fontRow.setAttribute('role', 'group');
  fontRow.setAttribute('aria-label', '正文字号');
  const fontSizes = [['sm', 'A-'], ['md', '标准'], ['lg', 'A+']];
  function applyFontSize(size) {
    const val = ['sm', 'md', 'lg'].includes(size) ? size : 'md';
    document.documentElement.dataset.fontSize = val;
    try { localStorage.setItem(FONT_KEY, val); } catch {}
    for (const btn of fontRow.querySelectorAll('button')) {
      btn.setAttribute('aria-pressed', String(btn.dataset.size === val));
    }
  }
  for (const [id, label] of fontSizes) {
    const b = make('button', '', label);
    b.type = 'button';
    b.dataset.size = id;
    b.title = id === 'sm' ? '紧凑字号' : id === 'lg' ? '宽松大字号' : '标准字号';
    b.onclick = event => { event.stopPropagation(); applyFontSize(id); };
    fontRow.append(b);
  }
  let savedFont = 'md';
  try { savedFont = localStorage.getItem(FONT_KEY) || 'md'; } catch {}
  applyFontSize(savedFont);
  const source = make('a','');
  source.target = '_blank';
  source.rel = 'noopener';
  source.hidden = true;
  const modeToggle = make('button','');
  modeToggle.type = 'button';
  modeToggle.hidden = true;
  modeToggle.onclick = () => {
    const sw = $('mode-switch');
    const target = sw?.querySelector('button[aria-pressed="false"]');
    target?.click();
    more.open = false;
  };
  const print = $('print') || $('print-btn');
  panel.append(fontRow, modeToggle, source);
  if (print) {
    print.textContent = '打印';
    panel.append(print);
  }
  document.addEventListener('DOMContentLoaded', () => {
    panel.append(...actions.querySelectorAll('.ln-topbar-links > *'));
  });
  more.addEventListener('toggle', () => {
    if (!more.open) return;
    const sw = document.querySelector('#document:not([hidden]) #mode-switch:not([hidden])');
    const nextMode = sw?.querySelector('button[aria-pressed="false"]');
    modeToggle.hidden = !nextMode;
    if (nextMode) modeToggle.textContent = '切换到' + nextMode.textContent;
    const link = document.querySelector('#document:not([hidden]) #source:not([hidden]), .chapter-tools .source-link');
    source.hidden = !link;
    if (link) {
      source.href = link.href;
      source.textContent = link.textContent;
    }
  });
  function setOutline(open) {
    body.classList.toggle('show-outline',open);
    $('outline').setAttribute('aria-expanded',open);
    if (open) details.open = true;
  }
  let article;
  function focus(on) {
    body.classList.toggle('focused',on);
    $('focus').title = $('focus').ariaLabel = on ? '退出专注' : '专注阅读';
    $('focus').setAttribute('aria-pressed',on);
    $('focus').querySelector('span').textContent = $('focus').title;
    setOutline(false);
  }
  $('focus').onclick = () => {
    const anchor = [...article.children].find(el => el.getBoundingClientRect().bottom > 70);
    const offset = anchor?.getBoundingClientRect().top;
    focus(!body.classList.contains('focused'));
    if (anchor && scrollY > 0) window.scrollBy({top:anchor.getBoundingClientRect().top-offset,behavior:'instant'});
  };
  $('outline').onclick = () => setOutline(!body.classList.contains('show-outline'));
  matchMedia('(max-width:1230px)').onchange = () => setOutline(false);
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (body.classList.contains('show-outline')) $('outline').focus();
    setOutline(false);
    more.open = false;
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('#more summary, #more .ln-font-row')) more.open = false;
    if (!e.target.closest('#outline, .reading-rail') || e.target.closest('#toc a')) setOutline(false);
  });

  function metadata() {
    const first = article.firstElementChild;
    const intro = first?.matches('h1') ? first.nextElementSibling : first;
    if (!intro?.matches('blockquote') || intro.querySelector('a,code,img,ul,ol,pre,table')) return;
    const lines = intro.textContent.trim().split(/\n+/).map(s => s.trim()).filter(Boolean);
    const fields = lines.map(line => line.match(/^(定位|摘要|简介|创建时间|更新时间|分析类型|研究状态|关键词|标签|示例环境|命令环境)[：:]\s*(.+)$/));
    if (!fields.length || fields.some(f => !f)) return;
    const info = make('div','book-info');
    const meta = make('div','book-meta');
    const tags = make('div','book-tags');
    const notes = [];
    for (const [,key,value] of fields) {
      if (/^(定位|摘要|简介)$/.test(key)) info.append(make('p','lead',value));
      else if (/环境$/.test(key)) notes.push(key+'：'+value);
      else if (/^(关键词|标签)$/.test(key)) {
        for (const tag of value.split(/[、,，]/)) tags.append(make('span','',tag.trim()));
      } else meta.append(make('span','',key+'：'+value));
    }
    if (meta.childElementCount) {
      info.append(meta);
      for (const badge of document.querySelectorAll('#doc-meta span')) {
        if (fields.some(([,key,value]) => key === '研究状态' && value === badge.textContent)) badge.hidden = true;
      }
    }
    if (tags.childElementCount) info.append(tags);
    intro.replaceWith(info);
    if (notes.length) {
      const command = article.querySelector('figure:has(code:is(.language-bash,.language-sh,.language-shell))');
      const note = make('aside','environment',notes.join(' '));
      if (command) (command.previousElementSibling?.matches('h3') ? command.previousElementSibling : command).before(note);
      else info.append(note);
    }
  }

  function codeBlocks() {
    let index = 0;
    for (const fig of article.querySelectorAll('figure.code-block')) {
      const code = fig.querySelector('pre code');
      if (!code || fig.dataset.formatted) continue;
      fig.dataset.formatted = 'true';
      const lang = code.className.match(/language-([\w+-]+)/)?.[1] || fig.querySelector('figcaption span')?.textContent.toLowerCase();
      const raw = code.textContent.trimEnd();
      const terminal = /^(bash|shell|sh|zsh|console|powershell|pwsh|cmd)$/.test(lang);
      fig.classList.toggle('terminal',terminal);
      fig.classList.toggle('short',!raw.includes('\n'));
      if (lang === 'text') {
        fig.classList.add(/[│└├─]/.test(raw) ? 'drawing' : 'plain');
        // Only reflow an unambiguous four-part reference with matching annotations.
        const [ref,...lines] = raw.split('\n');
        const match = ref.match(/^([\w.-]+\.[\w.-]+)\/([\w.-]+)\/([\w.-]+):([\w.-]+)$/);
        if (match && lines.length === 4 && ['tag','镜像名','命名空间','registry'].every((k,i)=>lines[i].toLowerCase().includes(k))) {
          fig.classList.add('reference');
          const label = fig.querySelector('figcaption span');
          label.replaceChildren(make('b','','FIG. '+number(index++)),'镜像引用结构');
          const strip = make('div','reference-parts');
          const labels = ['注册服务','命名空间','镜像名称','版本标签'];
          match.slice(1).forEach((part,i) => {
            const item = make('div','');
            item.append(make('strong','',part),make('small','',labels[i]));
            strip.append(item);
          });
          fig.append(strip);
          const original = make('details','original-diagram');
          original.append(make('summary','','原始标注'),fig.querySelector('pre'));
          fig.append(original);
          fig.dataset.reference = ref;
        }
      }
      const copy = fig.querySelector('.copy-code');
      if (!copy) continue;
      copy.title = copy.ariaLabel = fig.dataset.reference ? '复制完整镜像引用' : '复制代码';
      const draw = () => {
        if (copy.textContent === '复制代码') copy.innerHTML = icon('M8 8h12v13H8zM4 16V3h12');
      };
      draw();
      new MutationObserver(draw).observe(copy,{childList:true});
    }
  }
  let headings = [];
  let lastParent = null;
  function markSection() {
    const links = toc.children;
    if (!links.length) return;
    let parent = null;
    const current = toc.querySelector('.active');
    if (current) {
      parent = current;
      while (parent?.classList.contains('sub')) parent = parent.previousElementSibling;
    }
    if (!parent) {
      for (let i = 0; i < links.length; i++) {
        if (!links[i].classList.contains('sub')) { parent = links[i]; break; }
      }
    }
    if (parent === lastParent) return;
    lastParent = parent;
    active.disconnect();
    let expanded = true;
    for (let i = 0; i < links.length; i++) {
      const link = links[i];
      if (link.classList.contains('sub')) {
        const shouldHide = !expanded;
        if (link.hidden !== shouldHide) link.hidden = shouldHide;
      } else {
        expanded = link === parent;
        if (link.classList.contains('current') !== expanded) link.classList.toggle('current', expanded);
      }
    }
    active.observe(toc, {attributes:true, attributeFilter:['class'], subtree:true});
  }
  const active = new MutationObserver(markSection);
  const prefix = /^(?:[一二三四五六七八九十百]+、|\d+[、.]\s+)\s*/;
  let lastNonNative = -1;
  function outline() {
    active.disconnect();
    lastParent = null;
    lastNonNative = -1;
    headings = [...article.querySelectorAll('h2,h3')].filter(h => !h.closest('details'));
    if (!native) {
      if (window.MathJax?.typesetClear) MathJax.typesetClear([toc]);
      toc.replaceChildren();
      headings.forEach((h,i) => {
        const a = make('a',h.tagName === 'H3' ? 'sub' : '');
        if (h.querySelector('.math-inline,.math-display')) {
          const clone = h.cloneNode(true);
          for (const btn of clone.querySelectorAll('.ln-anchor-btn')) btn.remove();
          for (const tag of clone.querySelectorAll('a,mark,strong,b,em,i,del,s')) tag.replaceWith(...tag.childNodes);
          a.innerHTML = clone.innerHTML;
        } else {
          a.textContent = h.textContent;
        }
        a.href = '#'+(h.id || 'heading-'+i);
        a.onclick = e => {e.preventDefault(); h.scrollIntoView({block:'start', behavior:'instant'});};
        toc.append(a);
      });
      rail.hidden = !headings.length;
      toc.firstElementChild?.classList.add('active');
      lastNonNative = 0;
      const tocMath = [...toc.querySelectorAll('.math-inline,.math-display')];
      if (tocMath.length && window.MathJax?.startup?.promise) {
        MathJax.startup.promise.then(() => MathJax.typesetPromise(tocMath)).catch(() => {});
      }
    }
    const numbers = new Map();
    let index = 0;
    for (const h of headings) {
      if (h.tagName !== 'H2') continue;
      const no = number(index++);
      if (h.firstChild?.nodeType === Node.TEXT_NODE) h.firstChild.data = h.firstChild.data.replace(prefix,'');
      h.dataset.no = no;
      if (h.id) numbers.set(h.id,no);
    }
    [...toc.children].forEach((a,i) => {
      const no = numbers.get(a.hash?.slice(1)) || (!native && headings[i]?.dataset.no);
      if (no) {
        a.dataset.no = no;
        if (a.firstChild?.nodeType === Node.TEXT_NODE) a.firstChild.data = a.firstChild.data.replace(prefix,'');
      }
      a.title = a.textContent.replace(/\\\(|\\\)/g, '');
    });
    active.observe(toc,{attributes:true,attributeFilter:['class'],subtree:true});
    markSection();
  }
  if (!native) {
    let frame;
    addEventListener('scroll', () => {
      if (frame || !headings.length) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        let lo = 0, hi = headings.length - 1, current = 0;
        while (lo <= hi) {
          const mid = (lo + hi) >> 1;
          if (headings[mid].getBoundingClientRect().top < 140) { current = mid; lo = mid + 1; }
          else hi = mid - 1;
        }
        if (current !== lastNonNative) {
          if (lastNonNative >= 0) toc.children[lastNonNative]?.classList.remove('active');
          toc.children[current]?.classList.add('active');
          lastNonNative = current;
        }
      });
    },{passive:true});
  }
  const tables = new ResizeObserver(entries => {
    for (const {target} of entries) target.classList.toggle('has-overflow',target.scrollWidth > target.clientWidth + 1);
  });
  const changes = new MutationObserver(refresh);
  function refresh() {
    changes.disconnect();
    tables.disconnect();
    article = $('note-body') || host.querySelector('article.prose');
    const reading = !!article?.firstElementChild && !article.closest('[hidden]');
    $('focus').hidden = !reading;
    body.classList.toggle('book-open',reading);
    body.classList.toggle('book-own-title', reading && article.firstElementChild.matches('h1') &&
      article.querySelectorAll(':scope > h1').length === 1);
    setOutline(false);
    if (reading) {
      metadata();
      codeBlocks();
      outline();
      for (const table of article.querySelectorAll('.table-scroll')) tables.observe(table);
      for (const quote of article.querySelectorAll('blockquote')) {
        const type = quote.textContent.trim().match(/^(?:\[!(\w+)\]|(注意|警告|常见错误|误区|核心结论|关键结论|总结|实践经验|提示)[：:\s])/);
        if (type) quote.dataset.kind = (type[1] || type[2]).toLowerCase();
      }
    } else {
      headings = [];
      focus(false);
    }
    $('outline').hidden = !reading || rail.hidden || !toc.childElementCount;
    changes.observe(host,{childList:true});
    if ($('document')) changes.observe($('document'),{attributes:true,attributeFilter:['hidden']});
  }
  refresh();
})();