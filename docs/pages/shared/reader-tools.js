/* Shared tools for static catalogs and hash-routed readers. */
(() => {
  'use strict';
  const scriptUrl = document.currentScript.src;
  const siteRoot = new URL('../', scriptUrl);
  const indexUrl = new URL('search-index.json', scriptUrl);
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

  async function searchRecords() {
    if (!localPreview) {
      const response = await fetch(indexUrl);
      if (!response.ok) throw new Error('搜索索引未能加载');
      return response.json();
    }
    // Browsers block fetch() for file URLs, but can load a local classic script.
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = new URL('search-index.js', scriptUrl).href;
      script.onload = () => {
        const records = window.learningNotesSearchRecords;
        delete window.learningNotesSearchRecords;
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
    const info = node('p', 'ln-search-status');
    info.setAttribute('role', 'status');
    const results = node('ul', 'ln-search-results');
    results.id = 'ln-search-results';
    results.setAttribute('role', 'listbox');
    results.setAttribute('aria-label', '搜索结果');
    const retry = node('button', 'ln-search-retry', '重新加载');
    retry.type = 'button';
    retry.hidden = true;
    form.append(glyph.cloneNode(), input, close);
    dialog.append(form, info, retry, results);
    document.body.append(dialog);
    let index, pending, loadFailed = false, active = -1, matches = [], timer, returnFocus;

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

    function select(position, scroll = true) {
      results.children[active]?.setAttribute('aria-selected', 'false');
      active = position;
      const item = results.children[active];
      if (!item) { input.removeAttribute('aria-activedescendant'); return; }
      item.setAttribute('aria-selected', 'true');
      input.setAttribute('aria-activedescendant', item.id);
      if (scroll) item.scrollIntoView({block:'nearest'});
    }

    function update() {
      const terms = [...new Set(input.value.toLowerCase().trim().split(/\s+/u).filter(Boolean))];
      results.replaceChildren();
      matches = [];
      select(-1);
      input.setAttribute('aria-expanded', 'false');
      if (loadFailed) {
        info.textContent = localPreview ? '本地搜索索引未能加载，请确认站点已完整构建。' : '搜索索引未能加载，请检查网络后重试。';
        retry.hidden = false;
        return;
      }
      if (!terms.length) {
        info.textContent = '输入关键词，可用空格组合多个词。';
        return;
      }
      if (!index) {
        info.textContent = '正在加载搜索索引…';
        return;
      }
      for (const record of index) {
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
        link.append(node('span', 'ln-result-subject', record.subject), title, summary);
        item.append(link);
        results.append(item);
      });
      if (matches.length) { input.setAttribute('aria-expanded', 'true'); select(0, false); }
    }

    async function load() {
      if (index || pending) return;
      loadFailed = false;
      retry.hidden = true;
      pending = true;
      try {
        const records = await searchRecords();
        index = records.map(record => ({...record, titleKey: record.title.toLowerCase(),
          headingKey: (record.headings || []).join(' ').toLowerCase(),
          subjectKey: record.subject.toLowerCase(), bodyKey: record.text.toLowerCase()}));
        update();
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
    retry.addEventListener('click', () => { load(); update(); input.focus(); });
    dialog.addEventListener('click', event => {
      if (event.target === dialog) {
        const bounds = dialog.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
      }
    });
    dialog.addEventListener('close', () => { if (returnFocus?.isConnected) returnFocus.focus({preventScroll:true}); });
    results.addEventListener('click', event => { if (event.target.closest('a')) dialog.close(); });
    input.addEventListener('input', () => {
      clearTimeout(timer);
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
      if (event.key === 'Enter') { results.children[active]?.querySelector('a').click(); return; }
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

  function setupReading() {
    if (document.body.classList.contains('catalog-page')) return;
    const main = document.querySelector('main');
    if (!main) return;
    const nativeRail = document.querySelector('.reading-rail');
    const nativeProgress = document.querySelector('.reading-progress, #progress-bar, .progress > #progress');
    let article, rail, progress, headings = [], scheduled = false, scrolling = false;
    function position() {
      scrolling = false;
      if (!article) return;
      if (progress) {
        const box = article.getBoundingClientRect();
        const fraction = (68 - box.top) / Math.max(1, box.height - window.innerHeight + 68);
        progress.style.transform = 'scaleX(' + Math.max(0, Math.min(1, fraction)) + ')';
      }
      if (rail && !rail.hidden) {
        let current = 0;
        for (let i = 0; i < headings.length; i++) {
          if (headings[i].getBoundingClientRect().top > 120) break;
          current = i;
        }
        Array.from(rail.querySelectorAll('button')).forEach((button, i) => {
          if (i === current) button.setAttribute('aria-current', 'location');
          else button.removeAttribute('aria-current');
        });
      }
    }
    function refresh() {
      scheduled = false;
      changes.disconnect();
      enhanceCode(main);
      article = Array.from(main.querySelectorAll('[data-reader-article], #note-body, article.prose')).find(el => !el.closest('[hidden]') && el.textContent.trim());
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
          rail.replaceChildren(node('strong', '', '本篇目录'));
          for (const heading of headings) {
            const item = node('button', heading.tagName === 'H3' ? 'ln-subheading' : '', heading.textContent);
            item.type = 'button';
            item.addEventListener('click', () => heading.scrollIntoView({block:'start'}));
            rail.append(item);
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
      if (records.every(r => r.target.closest?.('mjx-container, .ln-code-bar, .ln-reading-rail, .mermaid-diagram, .copy-code'))) return;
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
      const next = scrollY > 1;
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

  setupSearch();
  setupHomeNavigation();
  setupReading();
})();
