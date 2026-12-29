/* Smoke-test the built Pages site in Chrome without a web server. */
'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const site = fs.realpathSync(process.argv[2] || 'docs/site');
const chrome = process.env.CHROME_BIN || (process.platform === 'win32'
  ? path.join(process.env.ProgramFiles || 'C:/Program Files', 'Google/Chrome/Application/chrome.exe')
  : process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'google-chrome');
const siteUrl = new URL('https://pages-audit.invalid/Learning-Notes/');
const mediaTypes = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.pdf': 'application/pdf', '.wasm': 'application/wasm',
  '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.woff': 'font/woff', '.woff2': 'font/woff2',
};
const failures = [];

class BrowserStartupTimeout extends Error {}

function htmlFiles(directory) {
  return fs.readdirSync(directory, {withFileTypes: true}).flatMap(entry => {
    const filename = path.join(directory, entry.name);
    return entry.isDirectory() ? htmlFiles(filename) : entry.name.endsWith('.html') ? [filename] : [];
  });
}

function encodedPath(filename) {
  return path.relative(site, filename).split(path.sep).map(encodeURIComponent).join('/');
}

async function audit() {
  const profile = fs.mkdtempSync(path.join(path.dirname(site), '.pages-browser-'));
  const browser = spawn(chrome, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-sandbox', '--disable-breakpad',
    '--disable-background-networking', '--remote-debugging-pipe', '--user-data-dir=' + profile, 'about:blank',
  ], {windowsHide: true, stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe']});
  const exited = once(browser, 'close').catch(() => {});
  const pending = new Map();
  let nextId = 0;
  let sessionId;
  let buffer = '';
  let stage = 'browser startup';
  let browserStderr = '';
  browser.stderr.setEncoding('utf8');
  browser.stderr.on('data', chunk => {
    browserStderr = (browserStderr + chunk).slice(-4000);
  });

  function send(method, params = {}, session = sessionId) {
    return new Promise((resolve, reject) => {
      const id = ++nextId;
      const starting = stage === 'browser startup';
      const timeout = setTimeout(() => {
        pending.delete(id);
        const message = method + ' timed out during ' + stage;
        const details = browserStderr.trim();
        reject(starting ? new BrowserStartupTimeout(details ? message + '\n' + details : message) : new Error(message));
      }, starting ? 30000 : 12000);
      pending.set(id, {resolve, reject, timeout});
      browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: session || undefined}) + '\0');
    });
  }

  browser.on('error', error => failures.push(chrome + ': ' + error.message));
  browser.stdio[3].on('error', () => {});
  browser.stdio[4].setEncoding('utf8');
  browser.stdio[4].on('data', chunk => {
    buffer += chunk;
    let end;
    while ((end = buffer.indexOf('\0')) >= 0) {
      const message = JSON.parse(buffer.slice(0, end));
      buffer = buffer.slice(end + 1);
      if (message.id) {
        const request = pending.get(message.id);
        if (!request) continue;
        clearTimeout(request.timeout);
        pending.delete(message.id);
        if (message.error) request.reject(new Error(message.error.message));
        else request.resolve(message.result);
      } else if (message.method === 'Fetch.requestPaused') {
        serve(message.params);
      } else if (message.method === 'Runtime.exceptionThrown') {
        const detail = message.params.exceptionDetails;
        failures.push(stage + ': ' + (detail.exception?.description || detail.text).split('\n')[0]);
      } else if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error') {
        failures.push(stage + ': ' + message.params.args.map(arg => arg.value ?? arg.description).join(' ').slice(0, 240));
      }
    }
  });

  function serve({requestId, request}) {
    const url = new URL(request.url);
    if (url.origin !== siteUrl.origin) {
      send('Fetch.failRequest', {requestId, errorReason: 'BlockedByClient'}).catch(() => {});
      return;
    }
    const route = url.pathname.startsWith(siteUrl.pathname) ? url.pathname.slice(siteUrl.pathname.length) : '../';
    let file = path.resolve(site, decodeURIComponent(route));
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    const found = file.startsWith(site + path.sep) && fs.existsSync(file) && fs.statSync(file).isFile();
    if (!found && url.pathname !== '/favicon.ico') failures.push(stage + ': missing ' + url.pathname);
    send('Fetch.fulfillRequest', {
      requestId, responseCode: found ? 200 : 204,
      responseHeaders: [{name: 'Content-Type', value: mediaTypes[path.extname(file)] || 'application/octet-stream'}],
      body: found ? fs.readFileSync(file).toString('base64') : '',
    }).catch(() => {}); // Chrome can cancel a request when switching to another page.
  }

  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
    assert(!result.exceptionDetails, result.exceptionDetails?.exception?.description);
    return result.result.value;
  }

  async function waitForPage(url) {
    stage = decodeURI(url.href);
    for (let i = 0; i < 200; i++) {
      if (await evaluate(`location.href === ${JSON.stringify(url.href)} && document.readyState === 'complete'`)) return;
      await new Promise(resolve => setTimeout(resolve, 35));
    }
    throw new Error('Page did not finish loading: ' + url.href);
  }

  async function navigate(url) {
    stage = decodeURI(url.href);
    const loaded = await send('Page.navigate', {url: url.href});
    assert(!loaded.errorText, loaded.errorText);
    await waitForPage(url);
  }

  async function follow(selector) {
    const href = await evaluate(`(() => {
      const link = document.querySelector(${JSON.stringify(selector)});
      if (!link) return null;
      setTimeout(() => link.click(), 20);
      return link.href;
    })()`);
    assert(href, 'Missing project link ' + selector);
    await waitForPage(new URL(href));
  }

  const viewport = (width, height) => send('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor: 1, mobile: false});
  function inspect() {
    return evaluate(`(async () => {
      const images = [...document.images].filter(i => i.getClientRects().length && !i.closest('[hidden]'));
      for (const image of images) image.loading = 'eager';
      await Promise.race([Promise.allSettled(images.map(image => image.decode())), new Promise(r => setTimeout(r, 750))]);
      return {
        text: document.body.innerText.trim().length,
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        broken: images.filter(i => i.complete && !i.naturalWidth).map(i => i.currentSrc || i.src)
      };
    })()`);
  }

  try {
    // Chrome already opens about:blank on launch. A second tab can stall startup on CI.
    const {targetInfos} = await send('Target.getTargets', {}, null);
    const initialPage = targetInfos.find(target => target.type === 'page' && target.url === 'about:blank');
    const {targetId} = initialPage ?? await send('Target.createTarget', {url: 'about:blank'}, null);
    ({sessionId} = await send('Target.attachToTarget', {targetId, flatten: true}, null));
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Fetch.enable', {patterns: [{urlPattern: 'http*://*'}]});
    stage = 'page checks';

    const pages = htmlFiles(site).sort();
    for (const file of pages) {
      await viewport(1440, 1000);
      await navigate(new URL(encodedPath(file), siteUrl));
      for (const width of [1440, 390]) {
        await viewport(width, 1000);
        const {text, overflow, broken} = await inspect();
        if (!text && encodedPath(file) !== 'pdfjs/web/viewer.html') failures.push(stage + ': empty page');
        if (overflow > 3) failures.push(stage + ': horizontal overflow at ' + width + 'px (' + overflow + 'px)');
        for (const image of broken) failures.push(stage + ': broken image ' + image);
      }
    }

    const entries = JSON.parse(fs.readFileSync(path.join(site, 'shared/search-index.json'), 'utf8'));
    const routes = entries.filter(entry => entry.url.includes('#')).sort((a, b) => a.url.localeCompare(b.url));
    let reader = '';
    for (const entry of routes) {
      const url = new URL(entry.url, siteUrl);
      const parent = new URL(url.href);
      parent.hash = '';
      if (reader !== parent.href) {
        await navigate(parent);
        reader = parent.href;
      }
      stage = decodeURI(url.href);
      const rendered = await evaluate(`(async () => {
        const hash = ${JSON.stringify(url.hash)};
        const normalize = value => value.replace(/\\s+/g, '').replace(/[：:]/g, ':');
        const expectedTitle = normalize(${JSON.stringify(entry.title)});
        if (location.hash !== hash) {
          const updated = new Promise(resolve => addEventListener('hashchange', resolve, {once: true}));
          location.hash = hash;
          await updated;
        }
        // A reader can still be loading its article after hashchange fires.
        const deadline = performance.now() + 3000;
        let opened = normalize(document.title).includes(expectedTitle);
        while (!opened && performance.now() < deadline) {
          await new Promise(resolve => setTimeout(resolve, 25));
          opened = normalize(document.title).includes(expectedTitle);
        }
        return {opened, title: document.title, overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
      })()`);
      if (!rendered.opened) failures.push(stage + ': expected ' + entry.title + ', reader opened ' + rendered.title);
      if (rendered.overflow > 3) failures.push(stage + ': reader horizontal overflow (' + rendered.overflow + 'px)');
    }

    await viewport(1440, 1000);
    await navigate(siteUrl);
    const homeCase = await evaluate(`document.querySelector('#cases a.case-read')?.href`);
    assert.ok(homeCase, 'Homepage should expose featured case links');
    await navigate(new URL(homeCase));
    assert.equal(await evaluate(`(async () => {
      const id = location.hash.slice(1);
      const body = document.querySelector('#note-body');
      for (let i = 0; i < 80 && !body.firstElementChild; i++) await new Promise(r => setTimeout(r, 25));
      return !body.hidden && (
        body.querySelector('h1')?.id === id ||
        Boolean(document.getElementById(id)?.contains(document.querySelector('#doc-title')))
      );
    })()`), true, 'Homepage case link should open the full article at its title');

    const reviewEntry = entries.find(entry => entry.title.includes('ReviewPlanner') && entry.url.startsWith('ai/#'));
    assert.ok(reviewEntry, 'Missing ReviewPlanner article in search index');
    await navigate(new URL(reviewEntry.url + '-h1', siteUrl));
    assert.equal(await evaluate(`(async () => {
      const id = location.hash.slice(1);
      const body = document.querySelector('#note-body');
      for (let i = 0; i < 80 && !body.firstElementChild; i++) await new Promise(r => setTimeout(r, 25));
      return !body.hidden && (
        body.querySelector('h1')?.id === id ||
        Boolean(document.getElementById(id)?.contains(document.querySelector('#doc-title')))
      ) && !body.querySelector('blockquote').textContent.includes('**');
    })()`), true, 'ReviewPlanner article should open at its title with valid emphasis');

    // Run against the real article rather than a fixed-width mock.
    assert.equal(await evaluate(`(() => {
      const article = document.getElementById('note-body');
      const details = document.querySelector('#rail details');
      const focus = document.getElementById('focus');
      const width = article.clientWidth;
      details.open = false;
      const stable = article.clientWidth === width;
      details.open = true;
      focus.click();
      const wider = article.clientWidth > width && !document.getElementById('sidebar').offsetWidth;
      focus.click();
      return stable && wider && article.clientWidth === width && !!article.querySelector('h2[data-no]');
    })()`), true, 'Reader width should only change when focus mode is explicitly toggled');
    await viewport(390, 844);
    assert.equal(await evaluate(`(() => {
      const rail = document.getElementById('rail');
      const toggle = document.getElementById('outline');
      const width = document.getElementById('note-body').clientWidth;
      toggle.click();
      const opened = rail.offsetWidth > 0 && document.getElementById('note-body').clientWidth === width;
      toggle.click();
      return opened && !rail.offsetWidth;
    })()`), true, 'Mobile contents should open and close without resizing the article');
    await viewport(1440, 1000);

    for (const query of ['技术决策与工程实践', '为什么校内二手交易平台难以成功']) {
      const article = entries.find(entry => entry.title === query);
      assert.ok(article, 'Missing article in search index: ' + query);
      await navigate(new URL(article.url + '-h1', siteUrl));
      assert.equal(await evaluate(`(async () => {
        const id = location.hash.slice(1);
        const body = document.querySelector('#note-body');
        for (let i = 0; i < 80 && !body.firstElementChild; i++) await new Promise(r => setTimeout(r, 25));
        return !body.querySelector(':scope > h1') && document.getElementById(id)?.contains(document.querySelector('#doc-title'));
      })()`), true, query + ' should display one title and preserve its original anchor');
    }

    for (const lab of ['nginx_502_troubleshooting', 'mysql_mvcc_concurrency']) {
      await viewport(390, 844);
      await navigate(new URL('labs/' + lab + '.html', siteUrl));
      const back = await evaluate(`(() => {
        const link = document.querySelector('.lab-note-link a');
        link.scrollIntoView();
        return link.href;
      })()`);
      await navigate(new URL(back));
      assert.equal(await evaluate(`document.getElementById(location.hash.slice(1))?.classList.contains('practice-section-start')`),
        true, lab + ' should return to the corresponding section of its source note');
    }

    await viewport(1440, 1000);
    await navigate(siteUrl);
    const ranked = await evaluate(`(async () => {
      document.querySelector('[data-site-search]').click();
      const input = document.querySelector('.ln-query');
      input.value = '502';
      input.dispatchEvent(new Event('input', {bubbles: true}));
      for (let i = 0; i < 80 && !document.querySelector('.ln-search-results a'); i++) await new Promise(r => setTimeout(r, 50));
      return [...document.querySelectorAll('.ln-search-results strong')].map(result => result.textContent);
    })()`);
    const nginxRank = ranked.findIndex(title => title.includes('Nginx') && !title.includes('实验'));
    const aiRank = ranked.findIndex(title => title.includes('会话分支'));
    assert(nginxRank >= 0 && (aiRank < 0 || nginxRank < aiRank), '502 search should rank an Nginx note above AI workflow mentions');

    await navigate(siteUrl);
    const homeOrder = await evaluate(`[...document.querySelectorAll('main section[id]')].map(section => section.id)`);
    assert.deepEqual(homeOrder, ['projects', 'all-labs', 'cases', 'subjects', 'product-business', 'about']);
    for (const width of [320, 1121, 1180, 1241, 1280, 1363]) {
      await viewport(width, 936);
      const layout = await evaluate(`(() => {
        const header = document.querySelector('.home-masthead > header');
        const nav = header.querySelector('.home-nav').getBoundingClientRect();
        const controls = header.querySelector('.catalog-actions').getBoundingClientRect();
        const root = document.documentElement;
        return controls.right <= header.getBoundingClientRect().right + 1 &&
          (controls.bottom <= nav.top || nav.right <= controls.left + 1) && root.scrollWidth === root.clientWidth;
      })()`);
      assert(layout, 'Homepage navigation should fit at ' + width + 'px');
    }
    await viewport(1440, 900);
    const nextHeadingsVisible = await evaluate(`(() => {
      const bottom = selector => document.querySelector(selector).getBoundingClientRect().bottom;
      window.scrollTo({top: 0, behavior: 'instant'});
      const afterProjects = bottom('#all-labs .collection-heading') <= innerHeight;
      document.getElementById('cases').scrollIntoView({behavior: 'instant', block: 'start'});
      const afterCases = bottom('#subjects .shelf-heading') <= innerHeight;
      return afterProjects && afterCases;
    })()`);
    assert(nextHeadingsVisible, 'Each desktop section should leave space to read the next section heading');
    await viewport(1440, 1000);
    const projects = {
      'student-course': ['mysql_mvcc_concurrency'],
      'heat-station': ['nginx_502_troubleshooting'],
      'review-planner': ['review_planner_simulation', 'llm_stream_recovery'],
    };
    for (const [project, labs] of Object.entries(projects)) {
      await navigate(siteUrl);
      await follow(`#projects a[href$="/${project}/"]`);
      assert(await evaluate(`document.querySelector('h1#project-title').textContent.trim().length > 0`));
      if (project === 'heat-station') {
        assert.equal(await evaluate(`document.querySelectorAll('#materials li').length`), 14);
        assert(await evaluate(`document.querySelector('.project-capture img').naturalWidth > 0`));
      }
      await follow('#evidence article a');
      assert(await evaluate(`document.getElementById(location.hash.slice(1))?.textContent.trim().length > 0`),
        project + ' evidence should open the matching note section');
      if (project === 'student-course') {
        assert(await evaluate(`!!document.querySelector('#note-projects a[href$="mysql_mvcc_concurrency.html"]')`),
          'Student project note should link directly to the MySQL lab');
      }
      await follow(`#note-projects a[href$="/${project}/"]`);
      for (const lab of labs) {
        await follow(`#experiments a[href$="/${lab}.html"]`);
        assert(await evaluate(`!!document.querySelector('.lab-note-link a[href*="#note-"]')`),
          lab + ' should retain its knowledge note entry');
        await follow(`.lab-note-link a[href$="/${project}/index.html"]`);
        assert(await evaluate(`!!document.querySelector('#experiments')`), lab + ' should return to its project');
      }
    }

    const mathTocEntry = entries.find(entry => entry.url.startsWith('probability-statistics/#') && entry.title.includes('第二章'));
    assert.ok(mathTocEntry, 'Missing probability-statistics chapter 2 in search index');
    await navigate(new URL(mathTocEntry.url, siteUrl));
    assert.equal(await evaluate(`(async () => {
      const toc = document.getElementById('toc');
      for (let i = 0; i < 120; i++) {
        const items = [...toc.querySelectorAll('.math-inline')];
        if (items.length && items.every(el => el.querySelector('mjx-container svg'))) {
          return ![...toc.querySelectorAll('a')].some(a => a.textContent.includes('$') || a.textContent.includes('\\\\('));
        }
        await new Promise(r => setTimeout(r, 50));
      }
      return false;
    })()`), true, 'TOC headings with formulas should be typeset by MathJax');

    await navigate(pathToFileURL(path.join(site, 'index.html')));
    const offlineSearch = await evaluate(`(async () => {
      const board = document.querySelector('.root-catalog .subject[href$="/index.html"]');
      document.querySelector('[data-site-search]').click();
      const input = document.querySelector('.ln-query');
      input.value = 'CPU';
      input.dispatchEvent(new Event('input', {bubbles: true}));
      for (let i = 0; i < 80; i++) {
        if (document.querySelector('.ln-search-results a')) {
          return {found: true, board: board?.protocol};
        }
        await new Promise(r => setTimeout(r, 50));
      }
      return {found: false, board: board?.protocol};
    })()`);
    if (!offlineSearch.found) failures.push(stage + ': offline search did not return results');
    if (offlineSearch.board !== 'file:') failures.push(stage + ': offline board link misses its index page');
    console.log(`Checked ${pages.length} HTML pages at two widths, ${routes.length} indexed reading routes, and file:// preview in Chrome.`);
  } finally {
    browser.kill();
    await exited;
    const expectedProfile = path.join(path.dirname(site), path.basename(profile));
    if (path.basename(profile).startsWith('.pages-browser-') && fs.realpathSync(profile) === expectedProfile) {
      fs.rmSync(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 150});
    }
  }
}

async function checkRendering() {
  try {
    await audit();
  } catch (error) {
    if (!(error instanceof BrowserStartupTimeout) || failures.length) throw error;
    console.warn(error.message + '. Retrying with a fresh Chrome process.');
    await audit();
  }
}

checkRendering().catch(error => failures.push(error.message)).finally(() => {
  const unique = [...new Set(failures)];
  if (!unique.length) return;
  for (const failure of unique) console.error(failure);
  process.exitCode = 1;
});
