/* Shared tools for static catalogs and hash-routed readers. */
(() => {
  'use strict';
  const scriptUrl = document.currentScript.src;
  const siteRoot = new URL('../', scriptUrl);
  const indexUrl = new URL('search-index.json', scriptUrl);
  const bodyIndexUrl = new URL('search-index-body.json', scriptUrl);
  const localPreview = location.protocol === 'file:';
  function pageUrl(href, base = location.href) {
    const url = new URL(href, base);
    if (localPreview && url.protocol === 'file:' && url.pathname.startsWith(siteRoot.pathname)
      && url.pathname.endsWith('/')) url.pathname += 'index.html';
    return url.href;
  }

  if (localPreview) {
    const normalize = link => {
      if (link.protocol === 'file:' && link.pathname.endsWith('/')) link.href = pageUrl(link.href);
    };
    for (const link of document.links) normalize(link);
    for (const event of ['click', 'auxclick']) {
      document.addEventListener(event, e => {
        const link = e.target.closest('a[href]');
        if (link) normalize(link);
      }, true);
    }
  }

  async function fetchIndexFile(jsonUrl, jsName, globalKey) {
    if (!localPreview) {
      const response = await fetch(jsonUrl);
      if (!response.ok) throw new Error('搜索索引未能加载');
      return response.json();
    }
    // Browsers block fetch() for file URLs, but can load a local classic script.
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = new URL(jsName, scriptUrl).href;
      script.onload = () => {
        const records = window[globalKey];
        delete window[globalKey];
        script.remove();
        if (Array.isArray(records)) resolve(records);
        else reject(new Error('搜索索引无效'));
      };
      script.onerror = () => {
        script.remove();
        reject(new Error('搜索索引未能加载'));
      };
      document.head.append(script);
    });
  }

  const searchRecords = () => fetchIndexFile(indexUrl, 'search-index.js', 'learningNotesSearchRecords');
  const searchBodies = () => fetchIndexFile(bodyIndexUrl, 'search-index-body.js', 'learningNotesSearchBodies');

  const node = (tag, cls, text) => {
    const element = document.createElement(tag);
    if (cls) element.className = cls;
    if (text !== undefined) element.textContent = text;
    return element;
  };

  function setupSearch() {
    const host = document.querySelector('[data-reader-actions], .catalog-actions, .top-actions, .lab-nav .actions')
      || document.querySelector('body > header nav, body > header');
    if (!host) return;
    // The math readers also have a book-local search. Keep it available with its own label.
    const bookSearch = host.querySelector('#search-trigger');
    if (bookSearch) {
      bookSearch.querySelector('kbd')?.remove();
      bookSearch.setAttribute('aria-label', '筛选本科笔记与公式');
      bookSearch.title = '筛选本科笔记与公式';
      const oldIcon = bookSearch.querySelector('svg');
      if (oldIcon) {
        oldIcon.setAttribute('viewBox', '0 0 16 16');
        oldIcon.setAttribute('width', '14');
        oldIcon.setAttribute('height', '14');
        oldIcon.setAttribute('stroke-width', '1.5');
        oldIcon.setAttribute('stroke-linecap', 'round');
        oldIcon.setAttribute('stroke-linejoin', 'round');
        oldIcon.innerHTML = '<path d="M2 3.5h12L9.5 8.8v3.7l-3 1.2V8.8L2 3.5z"/>';
      }
      const label = bookSearch.querySelector('.search-label');
      if (label) label.textContent = '本科筛选';
      bookSearch.classList.add('ln-book-search');
    }
    const glyph = node('span', 'ln-search-glyph');
    glyph.setAttribute('aria-hidden', 'true');
    const shortcut = /Mac|iPhone|iPad/i.test(navigator.platform) ? '⌘ K' : 'Ctrl+K';
    let trigger = host.querySelector('[data-site-search]');
    if (trigger) {
      trigger.querySelector('kbd').textContent = shortcut;
    } else {
      trigger = node('button', 'ln-search-trigger');
      trigger.type = 'button';
      trigger.setAttribute('aria-haspopup', 'dialog');
      trigger.setAttribute('aria-label', '全站搜索');
      trigger.setAttribute('aria-keyshortcuts', 'Control+K Meta+K');
      trigger.append(glyph.cloneNode(), node('span', 'ln-search-title', '全站搜索'), node('kbd', '', shortcut));
      host.prepend(trigger);
    }

    const dialog = node('dialog', 'ln-search-dialog');
    dialog.setAttribute('aria-label', '搜索全部学习笔记');
    const form = node('div', 'ln-search-form');
    const input = node('input', 'ln-query');
    input.type = 'search';
    input.placeholder = '搜索全部笔记的标题与正文';
    input.autocomplete = 'off';
    input.setAttribute('aria-label', '搜索全部笔记的标题与正文');
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-controls', 'ln-search-results');
    input.setAttribute('aria-expanded', 'false');
    const close = node('button', 'ln-search-close', '关闭');
    close.type = 'button';
    const tabs = node('div', 'ln-search-tabs');
    tabs.setAttribute('role', 'group');
    tabs.setAttribute('aria-label', '按内容类型筛选搜索结果');
    const tabDefs = [
      ['all', '全部'],
      ['lab', '交互实验'],
      ['project', '项目与实战'],
      ['note', '笔记与资料'],
    ];
    let scope = 'all';
    for (const [id, label] of tabDefs) {
      const btn = node('button', '', label);
      btn.type = 'button';
      btn.dataset.scope = id;
      btn.setAttribute('aria-pressed', String(id === 'all'));
      tabs.append(btn);
    }
    const info = node('p', 'ln-search-status');
    info.setAttribute('role', 'status');
    const results = node('ul', 'ln-search-results');
    results.id = 'ln-search-results';
    results.setAttribute('role', 'listbox');
    results.setAttribute('aria-label', '搜索结果');
    const recentList = node('ul', 'ln-recent-list');
    recentList.setAttribute('aria-label', '最近浏览');
    recentList.hidden = true;
    const retry = node('button', 'ln-search-retry', '重新加载');
    retry.type = 'button';
    retry.hidden = true;
    form.append(glyph.cloneNode(), input, close);
    dialog.append(form, tabs, info, retry, recentList, results);
    document.body.append(dialog);
    let index, pending, bodiesLoaded = false, bodiesPending = false, loadFailed = false, active = -1, matches = [], timer, returnFocus;
    const classify = record => {
      if (record.url.startsWith('labs/') || record.subject.includes('交互式实验室')) return 'lab';
      if (record.subject === '代表项目' || record.url === 'practice/' || record.url.startsWith('projects/')) return 'project';
      return 'note';
    };
    const kindLabels = { lab: '交互实验', project: '项目/实战', note: '笔记' };
    const RECENT_KEY = 'ln-recent-v1';
    function readRecent() {
      try {
        const raw = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]');
        return Array.isArray(raw) ? raw.filter(x => x && x.url && x.title).slice(0, 6) : [];
      } catch { return []; }
    }
    function writeRecent(list) {
      try { localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, 6))); } catch {}
    }
    function recordVisit(entry) {
      if (!entry || !entry.url || !entry.title) return;
      const list = readRecent().filter(x => x.url !== entry.url);
      list.unshift(entry);
      writeRecent(list);
    }
    function currentRelUrl() {
      try {
        const base = new URL(siteRoot, location.href);
        const cur = new URL(location.href);
        if (cur.origin !== base.origin || !cur.pathname.startsWith(base.pathname)) return '';
        const rel = cur.pathname.slice(base.pathname.length).replace(/index\.html$/, '') + cur.hash;
        if (!rel || rel === '404.html') return '';
        return rel;
      } catch { return ''; }
    }
    function trackCurrentPage() {
      const url = currentRelUrl();
      if (!url) return;
      const h1 = document.querySelector('.document-head h1, .chapter-header h1, main h1, h1');
      const title = (h1?.textContent || document.title || '').replace(/\s+/g, ' ').trim();
      if (!title) return;
      const subject = (document.title.split('·')[0] || '学习笔记').trim();
      recordVisit({ url, title, subject, kind: classify({ url, subject }) });
    }
    setTimeout(trackCurrentPage, 250);
    addEventListener('hashchange', () => setTimeout(trackCurrentPage, 150));

    function highlight(container, value, terms) {
      const lower = value.toLowerCase();
      let cursor = 0;
      while (cursor < value.length) {
        let start = Infinity, hit = '';
        for (const term of terms) {
          const pos = lower.indexOf(term, cursor);
          if (pos >= 0 && (pos < start || (pos === start && term.length > hit.length))) {
            start = pos;
            hit = term;
          }
        }
        if (!hit) { container.append(value.slice(cursor)); break; }
        container.append(value.slice(cursor, start), node('mark', '', value.slice(start, start + hit.length)));
        cursor = start + hit.length;
      }
    }

    function activeList() {
      return recentList.hidden ? results : recentList;
    }

    function select(position, scroll = true) {
      const list = activeList();
      results.children[active]?.setAttribute('aria-selected', 'false');
      recentList.children[active]?.setAttribute('aria-selected', 'false');
      active = position;
      const item = list.children[active];
      if (!item) { input.removeAttribute('aria-activedescendant'); return; }
      item.setAttribute('aria-selected', 'true');
      input.setAttribute('aria-activedescendant', item.id);
      if (scroll) item.scrollIntoView({block:'nearest'});
    }

    function update() {
      const terms = [...new Set(input.value.toLowerCase().trim().split(/\s+/u).filter(Boolean))];
      results.replaceChildren();
      recentList.replaceChildren();
      recentList.hidden = true;
      matches = [];
      select(-1);
      input.setAttribute('aria-expanded', 'false');
      if (loadFailed) {
        info.textContent = localPreview ? '本地搜索索引未能加载，请确认站点已完整构建。' : '搜索索引未能加载，请检查网络后重试。';
        retry.hidden = false;
        return;
      }
      if (!terms.length) {
        const recent = readRecent().filter(item => scope === 'all' || (item.kind || classify(item)) === scope);
        if (recent.length) {
          info.replaceChildren(node('span', '', '最近浏览 · ↑↓ 选择，Enter 打开'));
          const clearBtn = node('button', 'ln-recent-clear', '清空');
          clearBtn.type = 'button';
          clearBtn.addEventListener('click', () => { writeRecent([]); update(); input.focus(); });
          info.append(clearBtn);
          matches = recent.map(record => ({ record, score: 1, first: 0 }));
          recent.forEach((record, i) => {
            const item = node('li');
            item.setAttribute('role', 'option');
            item.setAttribute('aria-selected', 'false');
            item.id = 'ln-recent-' + i;
            const link = node('a');
            link.href = pageUrl(record.url, siteRoot);
            link.tabIndex = -1;
            const kind = record.kind || classify(record);
            const meta = node('span', 'ln-result-meta');
            meta.append(node('span', 'ln-result-subject', record.subject || '最近访问'), node('span', 'ln-result-badge', kindLabels[kind] || '笔记'));
            link.append(meta, node('strong', '', record.title));
            item.append(link);
            recentList.append(item);
          });
          recentList.hidden = false;
          input.setAttribute('aria-expanded', 'true');
          select(0, false);
        } else {
          info.textContent = '输入关键词，可用空格组合多个词。';
        }
        return;
      }
      if (!index) {
        info.textContent = '正在加载搜索索引…';
        return;
      }
      for (const record of index) {
        if (scope !== 'all' && record.kind !== scope) continue;
        let score = 0, first = Infinity;
        for (const term of terms) {
          const titlePos = record.titleKey.indexOf(term), bodyPos = record.bodyKey.indexOf(term);
          const headingMatch = record.headingKey.includes(term);
          const subjectMatch = record.subjectKey.includes(term);
          if (titlePos < 0 && bodyPos < 0 && !headingMatch && !subjectMatch) { score = -1; break; }
          if (titlePos >= 0) score += titlePos === 0 ? 14 : 10;
          if (headingMatch) score += 6;
          if (subjectMatch) score += 3;
          if (bodyPos >= 0) { score += 1; first = Math.min(first, bodyPos); }
        }
        if (score >= 0) matches.push({record, score, first});
      }
      matches.sort((a,b) => b.score - a.score || a.first - b.first);
      const total = matches.length;
      matches = matches.slice(0, 24);
      info.textContent = total ? '找到 ' + total + ' 篇' + (total > matches.length ? '，显示前 24 篇' : '') + ' · ↑↓ 选择，Enter 打开' : '没有找到匹配的笔记，请尝试更短的关键词。';
      matches.forEach(({record, first}, i) => {
        const item = node('li');
        item.setAttribute('role', 'option');
        item.setAttribute('aria-selected', 'false');
        item.id = 'ln-hit-' + i;
        const link = node('a');
        link.href = pageUrl(record.url, siteRoot);
        link.tabIndex = -1;
        const title = node('strong'), summary = node('small');
        highlight(title, record.title, terms);
        const start = Math.max(0, (Number.isFinite(first) ? first : 0) - 30);
        const snippet = (start ? '…' : '') + record.text.slice(start, start + 120) + (start + 120 < record.text.length ? '…' : '');
        highlight(summary, snippet, terms);
        const meta = node('span', 'ln-result-meta');
        meta.append(node('span', 'ln-result-subject', record.subject), node('span', 'ln-result-badge', kindLabels[record.kind]));
        link.append(meta, title, summary);
        item.append(link);
        results.append(item);
      });
      if (matches.length) { input.setAttribute('aria-expanded', 'true'); select(0, false); }
    }

    async function loadBodies() {
      if (bodiesLoaded || bodiesPending || !index) return;
      bodiesPending = true;
      try {
        const bodies = await searchBodies();
        for (let i = 0; i < index.length && i < bodies.length; i++) {
          if (!bodies[i]) continue;
          index[i].text = index[i].text ? index[i].text + ' ' + bodies[i] : bodies[i];
          index[i].bodyKey = index[i].text.toLowerCase();
        }
        bodiesLoaded = true;
        if (dialog.open && input.value.trim()) update();
      } catch {
        // Primary title/heading/lead search remains usable if full-body index fails.
      } finally { bodiesPending = false; }
    }

    async function load() {
      if (index || pending) return;
      loadFailed = false;
      retry.hidden = true;
      pending = true;
      try {
        const records = await searchRecords();
        index = records.map(record => ({...record, kind: classify(record), titleKey: record.title.toLowerCase(),
          headingKey: (record.headings || []).join(' ').toLowerCase(),
          subjectKey: record.subject.toLowerCase(), bodyKey: record.text.toLowerCase()}));
        update();
        loadBodies();
      } catch {
        loadFailed = true;
        update();
      } finally { pending = false; }
    }

    function open() {
      if (dialog.open) { input.focus(); input.select(); return; }
      returnFocus = document.activeElement;
      dialog.showModal();
      input.focus();
      input.select();
      update();
      load();
    }
    trigger.addEventListener('click', open);
    close.addEventListener('click', () => dialog.close());
    tabs.addEventListener('click', event => {
      const btn = event.target.closest('button[data-scope]');
      if (!btn) return;
      scope = btn.dataset.scope;
      for (const b of tabs.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b === btn));
      update();
      input.focus();
    });
    retry.addEventListener('click', () => { load(); update(); input.focus(); });
    dialog.addEventListener('click', event => {
      if (event.target === dialog) {
        const bounds = dialog.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
      }
    });
    dialog.addEventListener('close', () => { if (returnFocus?.isConnected) returnFocus.focus({preventScroll:true}); });
    recentList.addEventListener('click', event => { if (event.target.closest('a')) dialog.close(); });
    results.addEventListener('click', event => {
      const a = event.target.closest('a');
      if (!a) return;
      const idx = [...results.children].indexOf(a.closest('li'));
      const hit = matches[idx]?.record;
      if (hit) recordVisit({ url: hit.url, title: hit.title, subject: hit.subject, kind: hit.kind || classify(hit) });
      dialog.close();
    });
    input.addEventListener('input', () => {
      clearTimeout(timer);
      recentList.hidden = true;
      // Drop the previous selection immediately while the next results are computing.
      select(-1);
      timer = setTimeout(update, 70);
    });
    window.addEventListener('keydown', event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault(); event.stopImmediatePropagation(); open(); return;
      }
      if (!dialog.open || event.isComposing) return;
      if (event.key === 'Escape') {
        event.preventDefault(); event.stopImmediatePropagation(); dialog.close(); return;
      }
      if (event.target !== input || !['ArrowUp', 'ArrowDown', 'Enter'].includes(event.key)) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (active === -1) { clearTimeout(timer); update(); }
      if (!matches.length) return;
      if (event.key === 'Enter') { activeList().children[active]?.querySelector('a')?.click(); return; }
      select((active + (event.key === 'ArrowDown' ? 1 : -1) + matches.length) % matches.length);
    }, true);
  }

  function enhanceCode(root) {
    root.querySelectorAll('pre').forEach(pre => {
      if (pre.dataset.lnCode || pre.closest('mjx-container, .mermaid, .mermaid-diagram')) return;
      pre.dataset.lnCode = 'ready';
      const existing = pre.closest('.code-block, .course-example');
      if (existing?.querySelector('.copy-code') || pre.closest('.course-example')?.querySelector('.copy-code')) return;
      const code = pre.querySelector('code') || pre;
      const language = Array.from(code.classList).find(cls => cls.startsWith('language-'))?.slice(9)
        || code.dataset.language || pre.dataset.language || 'text';
      const bar = node('div', 'ln-code-bar');
      bar.append(node('span', '', language.toUpperCase()));
      const button = node('button', '', '复制代码');
      button.type = 'button';
      let reset;
      button.addEventListener('click', async () => {
        let copied = false;
        try { await navigator.clipboard.writeText(code.textContent); copied = true; }
        catch {
          const range = document.createRange(); range.selectNodeContents(code);
          const selection = window.getSelection();
          selection.removeAllRanges(); selection.addRange(range);
          try { copied = document.execCommand('copy'); } catch {}
        }
        button.textContent = copied ? '已复制' : '已选中，请复制';
        clearTimeout(reset); reset = setTimeout(() => { button.textContent = '复制代码'; }, 1800);
      });
      bar.append(button);
      pre.before(bar);
    });
  }

  function enhanceAnchors(article) {
    if (!article) return;
    let seq = 0;
    for (const h of article.querySelectorAll('h2, h3')) {
      if (h.closest('details') || h.querySelector('.ln-anchor-btn') || !h.textContent.trim()) continue;
      if (!h.id) h.id = 'sec-' + (++seq);
      const btn = node('button', 'ln-anchor-btn');
      btn.type = 'button';
      btn.setAttribute('aria-label', '复制本节链接');
      btn.title = '复制本节链接';
      let timer;
      btn.addEventListener('click', async event => {
        event.stopPropagation();
        const isSpaHash = /^#(note|chapter|doc|section|topic|material)-/.test(location.hash);
        const url = isSpaHash ? location.href : (location.href.split('#')[0] + '#' + encodeURIComponent(h.id));
        let ok = false;
        try { await navigator.clipboard.writeText(url); ok = true; } catch {}
        if (!ok) {
          const tmp = document.createElement('textarea');
          tmp.value = url;
          tmp.style.cssText = 'position:fixed;opacity:0';
          document.body.append(tmp); tmp.select();
          try { ok = document.execCommand('copy'); } catch {}
          tmp.remove();
        }
        if (ok) {
          btn.dataset.copied = 'true';
          btn.title = '已复制链接';
          clearTimeout(timer);
          timer = setTimeout(() => { delete btn.dataset.copied; btn.title = '复制本节链接'; }, 1600);
        }
      });
      h.append(btn);
    }
  }

  let lastMetaArticle = null, lastMetaSig = '';
  function updateReadMeta(article) {
    const existing = document.querySelector('.ln-read-meta');
    if (!article) { lastMetaArticle = null; lastMetaSig = ''; existing?.remove(); return; }
    const sig = article.childElementCount + ':' + (article.firstElementChild?.tagName || '') + ':' + (article.lastElementChild?.tagName || '');
    if (article === lastMetaArticle && sig === lastMetaSig && existing?.isConnected) return;
    lastMetaArticle = article;
    lastMetaSig = sig;
    const text = (article.textContent || '').replace(/\s+/g, ' ').trim();
    const cjk = (text.match(/[\u4e00-\u9fff]/g) || []).length;
    const latin = (text.replace(/[\u4e00-\u9fff]/g, ' ').match(/[A-Za-z0-9_]+/g) || []).length;
    const count = cjk + latin;
    if (count < 120) { existing?.remove(); return; }
    const minutes = Math.max(1, Math.round(count / 350));
    const host = document.querySelector('.document-head .document-meta, .chapter-header .reading-note, .document-head p');
    if (!host) { existing?.remove(); return; }
    const label = `约 ${count.toLocaleString()} 字 · 预计 ${minutes} 分钟`;
    let badge = host.querySelector('.ln-read-meta');
    if (!badge) {
      existing?.remove();
      badge = node('span', 'ln-read-meta');
      host.append(badge);
    }
    if (badge.textContent !== label) badge.textContent = label;
  }

  function setupReading() {
    if (document.body.classList.contains('catalog-page')) return;
    const main = document.querySelector('main');
    if (!main) return;
    const nativeRail = document.querySelector('.reading-rail');
    const nativeProgress = document.querySelector('.reading-progress, #progress-bar, .progress > #progress');
    let article, rail, progress, headings = [], railButtons = [], lastCurrent = -1, scheduled = false, scrolling = false;
    function position() {
      scrolling = false;
      if (!article) return;
      let fraction = null;
      if (progress) {
        const box = article.getBoundingClientRect();
        fraction = Math.max(0, Math.min(1, (68 - box.top) / Math.max(1, box.height - window.innerHeight + 68)));
      }
      let current = -1;
      if (rail && !rail.hidden && headings.length) {
        let lo = 0, hi = headings.length - 1;
        current = 0;
        while (lo <= hi) {
          const mid = (lo + hi) >> 1;
          if (headings[mid].getBoundingClientRect().top <= 120) { current = mid; lo = mid + 1; }
          else hi = mid - 1;
        }
      }
      if (fraction !== null) progress.style.transform = 'scaleX(' + fraction + ')';
      if (current !== -1 && current !== lastCurrent) {
        if (lastCurrent >= 0) railButtons[lastCurrent]?.removeAttribute('aria-current');
        railButtons[current]?.setAttribute('aria-current', 'location');
        lastCurrent = current;
      }
    }
    function refresh() {
      scheduled = false;
      changes.disconnect();
      enhanceCode(main);
      article = Array.from(main.querySelectorAll('[data-reader-article], #note-body, article.prose')).find(el => !el.closest('[hidden]') && el.textContent.trim());
      enhanceAnchors(article);
      updateReadMeta(article);
      const currentHeadings = article ? [...article.querySelectorAll('h2,h3')].filter(h => !h.closest('details') && h.textContent.trim()) : [];
      const long = article && (currentHeadings.length >= 3 || article.textContent.length > 1400);
      if (!nativeProgress && long && !progress) {
        progress = node('div', 'ln-reading-progress');
        progress.setAttribute('aria-hidden', 'true'); document.body.append(progress);
      }
      if (progress) progress.hidden = !long;
      const showRail = !nativeRail && long && currentHeadings.length;
      if (showRail) {
        if (!article.parentElement.classList.contains('ln-reading-columns')) {
          const wrapper = node('div', 'ln-reading-columns');
          article.before(wrapper); wrapper.append(article);
        }
        const wrapper = article.parentElement;
        if (!rail || rail.parentElement !== wrapper) {
          rail?.remove();
          rail = node('aside', 'ln-reading-rail');
          rail.setAttribute('aria-label', '本篇目录');
          wrapper.append(rail);
          headings = [];
        }
        if (currentHeadings.length !== headings.length || currentHeadings.some((h,i) => h !== headings[i])) {
          headings = currentHeadings;
          railButtons = [];
          lastCurrent = -1;
          rail.replaceChildren(node('strong', '', '本篇目录'));
          for (const heading of headings) {
            const item = node('button', heading.tagName === 'H3' ? 'ln-subheading' : '', heading.textContent);
            item.type = 'button';
            item.addEventListener('click', () => heading.scrollIntoView({block:'start', behavior:'instant'}));
            rail.append(item);
            railButtons.push(item);
          }
        }
      }
      if (rail) {
        rail.hidden = !showRail;
        rail.parentElement.classList.toggle('ln-with-rail', Boolean(showRail));
      }
      position();
      changes.observe(main, {childList:true, subtree:true, attributes:true, attributeFilter:['hidden']});
    }
    const changes = new MutationObserver(records => {
      if (scheduled) return;
      if (records.every(r => r.target.closest?.('mjx-container, .ln-code-bar, .ln-reading-rail, .reading-rail, .mobile-toc, .mermaid-diagram, .copy-code, .ln-anchor-btn, .ln-read-meta'))) return;
      scheduled = true; setTimeout(refresh, 0);
    });
    function scroll() {
      if (!scrolling && (rail || progress)) { scrolling = true; requestAnimationFrame(position); }
    }
    addEventListener('scroll', scroll, {passive:true});
    addEventListener('resize', scroll);
    refresh();
  }

  function setupHomeNavigation() {
    const masthead = document.querySelector('.home-masthead');
    if (!masthead) return;
    const destinations = [...masthead.querySelectorAll('.home-nav a[href^="#"]')]
      .map(link => ({link, section: document.getElementById(link.hash.slice(1))}))
      .filter(({section}) => section);
    const catalog = masthead.closest('.catalog-page, .project-page') || document.body;
    let observer;
    let line = 0;
    let pending = false;
    let lastHeight;
    let lastLine = -1;
    let lastInnerHeight = -1;
    let scrolled = false;

    function updateLocation() {
      pending = false;
      let current;
      for (const {link, section} of destinations) {
        if (section.getBoundingClientRect().top <= line + 1) current = link;
      }
      for (const {link} of destinations) {
        if (link === current) {
          if (link.getAttribute('aria-current') !== 'location') link.setAttribute('aria-current', 'location');
        } else if (link.hasAttribute('aria-current')) {
          link.removeAttribute('aria-current');
        }
      }
    }

    function scheduleUpdate() {
      if (!pending) {
        pending = true;
        requestAnimationFrame(updateLocation);
      }
    }

    function watchSections(entries) {
      const box = Array.isArray(entries) ? entries[0]?.borderBoxSize?.[0] : null;
      const isSticky = getComputedStyle(masthead).position === 'sticky';
      const height = isSticky ? Math.round(box ? box.blockSize : masthead.offsetHeight) : 0;
      if (height !== lastHeight) {
        const defaultHeight = !isSticky ? 0 : innerWidth <= 1240 ? 110 : 80;
        if (lastHeight !== undefined || height !== defaultHeight) {
          catalog.style.setProperty('--home-header-height', `${height}px`);
        }
        lastHeight = height;
      }
      const nextLine = Math.max(0, Math.min(innerHeight - 2, (isSticky ? (lastHeight || 80) : 0) + 60));
      if (nextLine === lastLine && innerHeight === lastInnerHeight && observer) return;
      line = nextLine;
      lastLine = nextLine;
      lastInnerHeight = innerHeight;
      observer?.disconnect();
      if ('IntersectionObserver' in window) {
        // A narrow band below the sticky header tracks long sections without ratio thresholds.
        const bottom = Math.max(0, innerHeight - line - 2);
        observer = new IntersectionObserver(scheduleUpdate, {rootMargin: `-${line}px 0px -${bottom}px 0px`});
        for (const {section} of destinations) observer.observe(section);
      }
      scheduleUpdate();
    }

    function onScroll() {
      const next = scrollY > 8;
      if (next !== scrolled) {
        scrolled = next;
        masthead.toggleAttribute('data-scrolled', next);
      }
      if (!observer) scheduleUpdate();
    }

    addEventListener('scroll', onScroll, {passive: true});
    addEventListener('scrollend', scheduleUpdate, {passive: true});
    addEventListener('hashchange', scheduleUpdate);
    addEventListener('pageshow', onScroll);
    addEventListener('resize', () => watchSections());
    if ('ResizeObserver' in window) new ResizeObserver(watchSections).observe(masthead);
    else requestAnimationFrame(() => watchSections());
    requestAnimationFrame(onScroll);
  }

  function setupBackToTop() {
    if (document.body.classList.contains('catalog-page') && !document.querySelector('.home-intro')) return;
    const btn = node('button', 'ln-back-top');
    btn.type = 'button';
    btn.setAttribute('aria-label', '回到顶部');
    btn.title = '回到顶部';
    btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 13V3m-4.5 4.5L8 3l4.5 4.5"/></svg>';
    document.body.append(btn);
    let visible = false, ticking = false;
    function sync() {
      ticking = false;
      const show = scrollY > 480;
      if (show !== visible) {
        visible = show;
        btn.toggleAttribute('data-visible', show);
      }
    }
    btn.addEventListener('click', () => {
      const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: reduced ? 'instant' : 'smooth' });
    });
    addEventListener('scroll', () => {
      if (!ticking) { ticking = true; requestAnimationFrame(sync); }
    }, { passive: true });
    sync();
  }

  function setupMediaLightbox() {
    if (!document.body.classList.contains('reader-page')) return;
    let dlg, stage, caption, returnFocus;
    function ensure() {
      if (dlg) return dlg;
      dlg = node('dialog', 'ln-media-lightbox');
      dlg.setAttribute('aria-label', '图表原图预览');
      const bar = node('div', 'ln-lightbox-bar');
      caption = node('span', 'ln-lightbox-caption', '图表预览');
      const closeBtn = node('button', 'ln-lightbox-close', '关闭');
      closeBtn.type = 'button';
      closeBtn.setAttribute('aria-label', '关闭图表预览');
      bar.append(caption, closeBtn);
      stage = node('div', 'ln-lightbox-stage');
      dlg.append(bar, stage);
      document.body.append(dlg);
      closeBtn.addEventListener('click', () => dlg.close());
      dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
      dlg.addEventListener('close', () => {
        stage.replaceChildren();
        if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
      });
      return dlg;
    }
    document.addEventListener('click', event => {
      const img = event.target.closest('#note-body img, article.prose img');
      if (img && !img.closest('a, .interactive-lab')) {
        const rect = img.getBoundingClientRect();
        if (rect.width < 48 && rect.height < 48) return;
        const modal = ensure();
        const clone = document.createElement('img');
        clone.src = img.currentSrc || img.src;
        clone.alt = img.alt || '';
        caption.textContent = img.alt || '图片预览';
        stage.replaceChildren(clone);
        returnFocus = document.activeElement;
        modal.showModal();
        return;
      }
      const diagram = event.target.closest('#note-body .mermaid-diagram svg, article.prose .mermaid-diagram svg');
      if (diagram) {
        const modal = ensure();
        const clone = diagram.cloneNode(true);
        clone.removeAttribute('style');
        caption.textContent = '流程图预览';
        stage.replaceChildren(clone);
        returnFocus = document.activeElement;
        modal.showModal();
      }
    });
  }

  setupSearch();
  setupHomeNavigation();
  setupReading();
  setupBackToTop();
  setupMediaLightbox();
})();
