/* Shared anti-crawler contact modal, topbar entry, and colophon wiring. */
(() => {
  'use strict';
  if (window.__lnContactReady) return;
  window.__lnContactReady = true;

  const EMAIL_USER = 'abc3604960';
  const EMAIL_DOMAIN = 'foxmail.com';
  const GITHUB_URL = 'https://github.com/scpcddk';
  const REPOSITORY_URL = document.currentScript?.dataset.repository || GITHUB_URL + '/Learning-Notes';
  const LABS_HOME = document.currentScript?.dataset.labsHome || '';
  const SITE_HOME = document.currentScript?.dataset.siteHome || '';
  const assembleEmail = () => [EMAIL_USER, EMAIL_DOMAIN].join('@');

  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function createContactButton(extraClass = '') {
    const btn = el('button', ('ln-contact-nav ' + extraClass).trim(), '联系作者');
    btn.type = 'button';
    btn.setAttribute('data-contact-trigger', '');
    btn.setAttribute('aria-haspopup', 'dialog');
    return btn;
  }

  function topbarLinks(light = false, includeLabNav = false) {
    const group = el('div', 'ln-topbar-links');
    if (includeLabNav) {
      const hasHomeLink = !!document.querySelector('header a[href$="../index.html"], header a[href="../"]');
      if (SITE_HOME && !hasHomeLink) {
        const home = el('a', 'ln-topbar-back', '首页');
        home.href = SITE_HOME;
        home.target = '_top';
        group.append(home);
      }
      if (LABS_HOME) {
        const labs = el('a', 'ln-topbar-back', '实验室目录');
        labs.href = LABS_HOME;
        labs.target = '_top';
        group.append(labs);
      }
    }
    const repo = el('a', 'ln-topbar-repo');
    repo.href = REPOSITORY_URL;
    repo.setAttribute('aria-label', '在 GitHub 查看');
    repo.append(el('span', 'ln-repo-word', '在 '), 'GitHub', el('span', 'ln-repo-word', ' 查看'), ' ↗');
    group.append(createContactButton(light ? 'ln-contact-nav-light' : ''), repo);
    if (light) group.classList.add('ln-topbar-links-light');
    return group;
  }

  function mountTopbarEntry() {
    if (document.querySelector('header [data-contact-trigger]')) return;

    const catalogActions = document.querySelector('.catalog-actions');
    if (catalogActions) {
      const repo = catalogActions.querySelector('.repo');
      const btn = createContactButton();
      if (repo) repo.before(btn);
      else catalogActions.append(btn);
      return;
    }

    const topActions = document.querySelector('.top-actions');
    if (topActions) {
      topActions.append(topbarLinks());
      return;
    }

    const labNavActions = document.querySelector('.lab-nav .actions');
    if (labNavActions) {
      labNavActions.append(topbarLinks());
      return;
    }

    const mast = document.querySelector('header.mast');
    if (mast) {
      const rightControl = mast.querySelector('#theme, #reset, button:last-of-type');
      const links = topbarLinks(false, true);
      if (rightControl) {
        const group = el('div', 'ln-mast-actions');
        rightControl.before(group);
        group.append(rightControl, links);
      } else {
        mast.append(links);
      }
      return;
    }

    const labHeader = document.querySelector('header.masthead > .wrap, header.top > .wrap');
    if (labHeader) {
      const label = labHeader.querySelector('.course, .eyebrow');
      const links = topbarLinks(true, true);
      const existingRow = labHeader.querySelector('.ln-lab-top-row');
      if (existingRow) {
        const themeBtn = existingRow.querySelector('#theme, .ln-lab-theme');
        if (themeBtn) links.prepend(themeBtn);
        existingRow.append(links);
      } else if (label) {
        const row = el('div', 'ln-lab-top-row');
        label.before(row);
        row.append(label, links);
      } else {
        labHeader.prepend(links);
      }
    }
  }

  async function writeClipboard(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch {}
    const focused = document.activeElement;
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
    dialog.append(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch {}
    area.remove();
    focused?.focus({ preventScroll: true });
    return ok;
  }

  let dialog, emailValueEl, copyStatus, wechatToggle, wechatPanel, returnFocus;

  function resetCopyButtons() {
    if (!dialog) return;
    for (const btn of dialog.querySelectorAll('[data-copy-email]')) {
      clearTimeout(btn._lnResetTimer);
      btn.textContent = btn.dataset.defaultLabel || '复制邮箱';
    }
  }

  function ensureDialog() {
    if (dialog) return dialog;
    dialog = el('dialog', 'ln-contact-dialog');
    dialog.setAttribute('aria-labelledby', 'ln-contact-title');

    const card = el('div', 'ln-contact-card');
    const head = el('div', 'ln-contact-head');
    const titleWrap = el('div');
    const eyebrow = el('span', 'ln-contact-eyebrow', 'ABOUT & CONTACT');
    const title = el('h2', 'ln-contact-title', '联系 Decent');
    title.id = 'ln-contact-title';
    titleWrap.append(eyebrow, title);

    const closeBtn = el('button', 'ln-contact-close', '×');
    closeBtn.type = 'button';
    closeBtn.setAttribute('aria-label', '关闭联系卡片');
    head.append(titleWrap, closeBtn);

    const bio = el(
      'p',
      'ln-contact-bio',
      '聚焦 Java 后端、云原生排障与 AI 应用工程化。目前对实习、校招及技术交流保持开放。'
    );

    const stack = el('div', 'ln-contact-stack');

    const emailBlock = el('div', 'ln-contact-block');
    const emailRow = el('div', 'ln-contact-row');
    const emailInfo = el('div');
    emailInfo.append(el('span', 'ln-contact-label', 'EMAIL'));
    emailValueEl = el('span', 'ln-contact-email-value');
    emailValueEl.setAttribute('aria-live', 'polite');
    emailInfo.append(emailValueEl);

    const copyBtn = el('button', 'ln-contact-copy', '复制邮箱');
    copyBtn.type = 'button';
    copyBtn.dataset.copyEmail = '';
    copyBtn.dataset.defaultLabel = '复制邮箱';
    emailRow.append(emailInfo, copyBtn);
    copyStatus = el('p', 'ln-contact-copy-status');
    copyStatus.setAttribute('role', 'status');
    emailBlock.append(emailRow, copyStatus);

    const wechatBlock = el('div', 'ln-contact-block');
    wechatToggle = el('button', 'ln-wechat-toggle');
    wechatToggle.type = 'button';
    wechatToggle.setAttribute('aria-expanded', 'false');
    wechatToggle.setAttribute('aria-controls', 'ln-wechat-panel');
    wechatToggle.append(
      el('span', '', '微信交流 · 点击查看添加方式'),
      el('span', 'ln-wechat-chevron', '▾')
    );

    wechatPanel = el('div', 'ln-wechat-panel');
    wechatPanel.id = 'ln-wechat-panel';
    wechatPanel.hidden = true;
    const wechatNote = el(
      'p',
      '',
      '为保护个人隐私暂不直接公开微信号。如需微信沟通或岗位内推，请先发送邮件至上方邮箱（支持一键复制），收到后第一时间回复添加。'
    );
    const wechatActions = el('div', 'ln-wechat-actions');
    const quickCopyBtn = el('button', 'ln-contact-copy-secondary', '一键复制邮箱');
    quickCopyBtn.type = 'button';
    quickCopyBtn.dataset.copyEmail = '';
    quickCopyBtn.dataset.defaultLabel = '一键复制邮箱';
    wechatActions.append(quickCopyBtn);
    wechatPanel.append(wechatNote, wechatActions);
    wechatBlock.append(wechatToggle, wechatPanel);

    stack.append(emailBlock, wechatBlock);

    const foot = el('div', 'ln-contact-foot');
    foot.append(el('span', '', 'GitHub 主页'));
    const ghLink = el('a', 'ln-contact-github', 'https://github.com/scpcddk ↗');
    ghLink.href = GITHUB_URL;
    ghLink.target = '_blank';
    ghLink.rel = 'noopener';
    foot.append(ghLink);

    card.append(head, bio, stack, foot);
    dialog.append(card);
    document.body.append(dialog);

    closeBtn.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener('close', () => {
      resetCopyButtons();
      emailValueEl.textContent = '';
      if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
    });

    wechatToggle.addEventListener('click', () => {
      const expanded = wechatToggle.getAttribute('aria-expanded') === 'true';
      wechatToggle.setAttribute('aria-expanded', String(!expanded));
      wechatPanel.hidden = expanded;
    });

    dialog.addEventListener('click', async event => {
      const btn = event.target.closest('[data-copy-email]');
      if (!btn) return;
      const addr = assembleEmail();
      emailValueEl.textContent = addr;
      copyStatus.textContent = '';
      clearTimeout(btn._lnResetTimer);
      const copied = await writeClipboard(addr);
      if (!dialog.open) return;
      btn.textContent = copied ? '已复制邮箱 ✓' : btn.dataset.defaultLabel;
      if (!copied) {
        copyStatus.textContent = '复制未成功，请选中上方邮箱后手动复制。';
        return;
      }
      btn._lnResetTimer = setTimeout(() => {
        btn.textContent = btn.dataset.defaultLabel || '复制邮箱';
      }, 2200);
    });

    return dialog;
  }

  function openContactModal() {
    try {
      if (window.parent !== window && typeof window.parent.__lnOpenContactModal === 'function') {
        window.parent.__lnOpenContactModal();
        return;
      }
    } catch {}
    const modal = ensureDialog();
    if (modal.open) return;
    emailValueEl.textContent = assembleEmail();
    copyStatus.textContent = '';
    wechatPanel.hidden = true;
    wechatToggle.setAttribute('aria-expanded', 'false');
    resetCopyButtons();
    returnFocus = document.activeElement;
    modal.showModal();
  }

  window.__lnOpenContactModal = openContactModal;

  document.addEventListener('click', event => {
    const trigger = event.target.closest('[data-contact-trigger]');
    if (!trigger) return;
    event.preventDefault();
    openContactModal();
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountTopbarEntry);
  } else {
    mountTopbarEntry();
  }
})();
