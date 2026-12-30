"""Discover standalone HTML labs alongside their notes and publish portable navigation."""

from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from os.path import relpath
from pathlib import Path
import re
from urllib.parse import quote

from card_art import lab_art


SUBJECTS = {
    "计算机组成原理": "软件工程与计算机基础/计算机组成原理",
    "计算机网络": "软件工程与计算机基础/计算机网络",
    "算法": "算法",
    "AI": "AI",
    "数据库工程": "云原生/数据库与中间件",
    "Java": "编程语言/JAVA",
    "云原生": "云原生/运维与服务部署",
}
GALLERY_GROUPS = {
    "计算机组成原理": ("computer-organization", "计算机组成原理"),
    "计算机网络": ("computer-networking", "计算机网络"),
    "算法": ("algorithms", "算法"),
    "AI": ("ai-engineering", "AI 工程实战"),
    "数据库工程": ("database-engineering", "数据库工程实战"),
    "Java": ("java-engineering", "Java 后端实战"),
    "云原生": ("cloud-operations", "云原生运维实战"),
}
SHARED = Path(__file__).resolve().parent / "shared"
CHAPTER_FILE = re.compile(r"^(\d+)_([\w-]+)\.html$", re.I)
TAB = re.compile(r"""\blabel\s*:\s*['"]([^'"]+)['"]\s*,\s*description\s*:""")
THEME_JS = SHARED / "lab-theme.js"
THEME_CSS = SHARED / "lab-theme.css"


@dataclass(frozen=True)
class Lab:
    source: Path
    note: Path
    title: str
    subject: str
    tags: tuple
    summary: str
    chapter: int
    url: str
    badge: str = ""


class LabHead(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.title = ""
        self.in_title = False
        self.has_icon = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            attr = dict(attrs)
            self.meta[attr.get("name", "")] = attr.get("content", "")
        elif tag == "link" and "icon" in dict(attrs).get("rel", "").lower().split():
            self.has_icon = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def discover_labs(repo):
    repo = Path(repo).resolve()
    folders = [(repo / path, name) for name, path in SUBJECTS.items()]
    folders.append((repo / "simulators", None))
    labs = []
    urls = set()
    for folder, subject in folders:
        for source in sorted(folder.rglob("*.html")):
            text = source.read_text(encoding="utf-8-sig")
            head = LabHead()
            head.feed(text.partition("</head>")[0])
            filename = CHAPTER_FILE.fullmatch(source.name)
            if not filename and "lab-note" not in head.meta:
                continue
            if "lab-note" in head.meta:
                note = (source.parent / head.meta["lab-note"]).resolve()
            else:
                notes = list(source.parent.glob("*.md"))
                if len(notes) != 1:
                    raise ValueError(f"{source}: 请用 lab-note 指定关联的 Markdown 笔记。")
                note = notes[0]
            if not note.is_relative_to(repo) or note.suffix.lower() not in {".md", ".c"} or not note.is_file():
                raise ValueError(f"{source}: 无效的 lab-note 路径 {note}")
            owner = next((s for s, d in SUBJECTS.items() if note.is_relative_to(repo / d)), None)
            if note.is_relative_to(repo / "云原生/Docker"):
                owner = "云原生"
            elif note.is_relative_to(repo / "云原生/运维与服务部署/学生选课系统"):
                owner = "数据库工程"
            if not owner or (subject and subject != owner):
                raise ValueError(f"{source}: 关联笔记须属于对应学科。")
            title = head.title.partition(" · ")[0].strip()
            tags = (tuple(t.strip() for t in head.meta["lab-tags"].split(",") if t.strip())
                    if "lab-tags" in head.meta else tuple(TAB.findall(text)))
            if not title or not tags:
                raise ValueError(f"{source}: 请提供 title 和 lab-tags 或模块 label。")
            chapter = int(head.meta.get("lab-order", filename[1] if filename else 0))
            url = "labs/" + quote(source.name)
            if url.casefold() in urls or source.name.lower() == "index.html":
                raise ValueError(f"重复的实验室发布路径：{url}")
            urls.add(url.casefold())
            summary = head.meta.get("lab-summary", "").strip() or " · ".join(tags)
            badge = head.meta.get("lab-badge", "").strip()
            labs.append(Lab(source, note, title, owner, tags, summary, chapter, url, badge))
    return sorted(labs, key=lambda lab: (list(SUBJECTS).index(lab.subject), lab.chapter, lab.title))


def embed_lab(lab, href):
    """HTML for a reader which hosts the lab; href is relative to the reader URL."""
    url = escape(href, quote=True)
    title = escape(lab.title)
    if lab.subject == "计算机组成原理":
        return (f'<p class="interactive-lab"><a href="{url}" target="_blank" rel="noopener">'
                f'打开《{title}》交互演示 ↗</a></p>')
    return (f'<section class="interactive-lab" aria-label="{title}模拟器">'
            f'<p><strong class="lab-badge">可交互演示</strong>　'
            f'<a href="{url}" target="_blank" rel="noopener">独立打开《{title}》</a></p>'
            f'<iframe src="{url}" title="{title}交互模拟器" loading="lazy" '
            'style="display:block;width:100%;height:clamp(420px,75vh,820px);'
            'border:1px solid var(--line);border-radius:12px;background:var(--paper)"></iframe></section>')


def link_lab_note(text, href, projects=(), prev_lab=None, next_lab=None):
    links = [(href, "阅读关联笔记"), *projects]
    refs = '<div class="lab-note-refs">' + "".join(
        f'<a href="{escape(url, quote=True)}" target="_top">{escape(label)} ↗</a>'
        for url, label in links
    ) + '</div>'
    pager_links = []
    if prev_lab:
        pager_links.append(
            f'<a class="lab-pager-link" href="{escape(quote(prev_lab.source.name), quote=True)}" target="_top">'
            f'← 上一个：{escape(prev_lab.title)}</a>'
        )
    if next_lab:
        pager_links.append(
            f'<a class="lab-pager-link" href="{escape(quote(next_lab.source.name), quote=True)}" target="_top">'
            f'下一个：{escape(next_lab.title)} →</a>'
        )
    pager = f'<div class="lab-note-pager">{"".join(pager_links)}</div>' if pager_links else ""
    nav = f'<nav class="lab-note-link" aria-label="关联笔记与相邻实验">{refs}{pager}</nav>\n'
    return text.replace("</main>", nav + "</main>", 1)


def gallery(repo, labs, *, offline):
    def card(lab):
        href = quote(lab.source.relative_to(repo).as_posix()) if offline else quote(lab.source.name)
        tags = "".join(f"<li>{escape(tag)}</li>" for tag in lab.tags)
        number = lab.badge or (f"第 {lab.chapter} 章" if lab.chapter else lab.subject)
        art_key = lab.chapter if lab.subject == "计算机组成原理" else lab.source.stem
        illustration = "" if offline else lab_art(art_key, base="../shared")
        visual = f'<div class="lab-card-visual">{illustration}</div>' if illustration else ""
        return (f'<a class="lab-card" href="{href}">{visual}<header><span>{escape(number)}</span>'
                f'<span class="lab-badge">可交互演示</span></header><h3>{escape(lab.title)}</h3>'
                f'<p class="lab-summary">{escape(lab.summary)}</p>'
                f'<ul class="lab-tags">{tags}</ul></a>')

    groups = []
    category_links = []
    for subject, (anchor, title) in GALLERY_GROUPS.items():
        entries = [lab for lab in labs if lab.subject == subject]
        if not entries:
            continue
        cards = "".join(card(lab) for lab in entries)
        category_links.append(f'<a href="#{anchor}">{title} <span>{len(entries)}</span></a>')
        groups.append(f'<section class="lab-group" id="{anchor}" aria-labelledby="{anchor}-title">'
                      f'<h2 id="{anchor}-title">{title}</h2><div class="lab-grid">{cards}</div></section>')
    shared = "docs/pages/shared/" if offline else "../shared/"
    favicon = "docs/pages/favicon.png" if offline else "../favicon.png"
    offline_contact = (f'<link rel="stylesheet" href="{shared}contact.css">'
                       f'<script defer src="{shared}contact.js"></script>') if offline else ""
    body_attr = "" if offline else ' class="labs-index"'
    masthead = (
        f'<header class="lab-nav"><span class="brand"><img class="site-mark" src="{favicon}" width="42" height="42" alt="">'
        f'<span>学习笔记<small>LEARNING NOTES</small></span></span>'
        f'<nav class="actions" aria-label="导航"><button type="button" class="catalog-theme" aria-label="切换深色模式" aria-pressed="false">深色</button></nav></header>'
    ) if offline else "<!--LABS_MASTHEAD-->"
    layout_open = f'<div class="lab-layout">\n{masthead}' if offline else f'{masthead}\n<div class="lab-layout">'
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{len(labs)} 个交互式计算机与工程模拟器，覆盖计算机组成原理、网络、算法、AI 工程、MySQL、Java 与云原生排障。">
<title>交互式实验室 · 学习笔记</title>
<link rel="icon" href="{favicon}" type="image/png">
<link rel="stylesheet" href="{shared}design-system.css"><link rel="stylesheet" href="{shared}labs.css">
<script src="{shared}theme.js"></script>{offline_contact}</head>
<body{body_attr}>{layout_open}
<main><div class="lab-hero"><h1>交互式实验室</h1>
<p>{len(labs)} 个模拟器 · {sum(len(lab.tags) for lab in labs)} 个核心模块<br>选择实验，加载预设，逐步观察信号、数据与状态的变化。</p></div>
<div class="lab-toolbar">
<nav class="lab-categories" aria-label="实验分类">{"".join(category_links)}</nav>
<div class="toolbar-search"><label class="inline-filter-box"><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3.5h12L9.5 8.8v3.7l-3 1.2V8.8L2 3.5z"/></svg><input id="lab-filter-input" type="search" placeholder="筛选实验名称或标签…" aria-label="按关键词筛选交互实验"></label><p id="lab-filter-count" class="lab-filter-count" role="status">共 {len(labs)} 项</p></div>
</div>
<p id="lab-filter-empty" class="filter-empty" role="status" hidden>没有找到匹配的交互实验，请尝试其他关键词。</p>
{''.join(groups)}
<footer class="ln-colophon"><div class="ln-colophon-meta"><span class="ln-colophon-kicker">COLOPHON</span><span>交互式实验室 · 个人学习笔记</span></div><div class="ln-colophon-links"><button class="ln-colophon-btn" type="button" data-contact-trigger aria-haspopup="dialog">打开联系卡片</button><a href="https://github.com/scpcddk" target="_blank" rel="noopener">GitHub 主页 ↗</a></div></footer>
</main></div>
<script>
(() => {{
  const input = document.getElementById('lab-filter-input');
  const status = document.getElementById('lab-filter-count');
  const empty = document.getElementById('lab-filter-empty');
  const groups = [...document.querySelectorAll('.lab-group')];
  const entries = groups.map(group => ({{
    group,
    items: [...group.querySelectorAll('.lab-card')].map(card => ({{
      card,
      haystack: (group.querySelector('h2')?.textContent + ' ' + card.textContent).toLowerCase(),
    }})),
  }}));
  const total = entries.reduce((sum, g) => sum + g.items.length, 0);
  if (input) input.addEventListener('input', () => {{
    const terms = input.value.toLowerCase().trim().split(/\\s+/).filter(Boolean);
    let shown = 0;
    for (const {{ group, items }} of entries) {{
      let count = 0;
      for (const {{ card, haystack }} of items) {{
        const match = terms.every(t => haystack.includes(t));
        card.hidden = !match;
        if (match) count++;
      }}
      group.hidden = count === 0;
      shown += count;
    }}
    if (empty) empty.hidden = shown > 0;
    if (status) status.textContent = terms.length ? `匹配 ${{shown}} / ${{total}} 项` : `共 ${{total}} 项`;
  }});
}})();
if (location.protocol === 'file:') document.addEventListener('click', event => {{
  const card = event.target.closest('a.lab-card');
  if (card) {{ const url = new URL(card.href); url.searchParams.set('theme', document.documentElement.dataset.theme); card.href = url.href; }}
}});
</script></body></html>
"""


def themed_lab(text, *, coa=False):
    css = '<style data-lab-theme>\n' + THEME_CSS.read_text(encoding="utf-8") + '</style>'
    js = '<script data-lab-theme>\n' + THEME_JS.read_text(encoding="utf-8") + '</script>'
    text = re.sub(r"<(style|script) data-lab-theme>.*?</\1>\n?", "", text, flags=re.S)
    text = re.sub(r'\sdata-lab-kind="coa"', "", text, count=1)
    if coa:
        text = re.sub(r"<html\b", '<html data-lab-kind="coa"', text, count=1)
    return text.replace("</head>", css + "\n" + js + "\n</head>", 1)


def without_lab_contact(text):
    return re.sub(r"<(style|script) data-lab-contact\b[^>]*>.*?</\1>\n?"
                  r"|<link data-lab-contact\b[^>]*>\n?", "", text, flags=re.S)


def contact_lab(text, github, *, labs_home="index.html", site_home="../index.html"):
    css = '<style data-lab-contact>\n' + (SHARED / "contact.css").read_text(encoding="utf-8") + '</style>'
    js = (f'<script data-lab-contact data-repository="{escape(github, quote=True)}"'
          f' data-labs-home="{escape(labs_home, quote=True)}"'
          f' data-site-home="{escape(site_home, quote=True)}">\n'
          + (SHARED / "contact.js").read_text(encoding="utf-8") + '</script>')
    text = without_lab_contact(text)
    return text.replace("</head>", css + "\n" + js + "\n</head>", 1)


def install_labs(repo, output, labs, github):
    output = Path(output)
    folder = output / "labs"
    folder.mkdir(parents=True, exist_ok=True)
    shared = output / "shared"
    shared.mkdir(parents=True, exist_ok=True)
    for name in ("theme.js", "design-system.css", "labs.css", "contact.css", "contact.js"):
        (shared / name).write_bytes((SHARED / name).read_bytes())
    # Some notes also expose a copy of a simulator as a downloadable resource.
    # Those copies live at different depths from their repository sources.
    for page in output.rglob("*.html"):
        text = page.read_text(encoding="utf-8-sig")
        if "<link data-lab-contact " in text:
            page.write_text(contact_lab(text, github, labs_home="", site_home=""), encoding="utf-8", newline="\n")
    for lab in labs:
        # Custom demos define their own dark styles. Keep rendering controls
        # and synchronize the data-theme attribute for same-origin embedding.
        text = contact_lab(themed_lab(lab.source.read_text(encoding="utf-8-sig"),
                                      coa=lab.subject == "计算机组成原理"), github)
        head = LabHead()
        head.feed(text.partition("</head>")[0])
        if not head.has_icon:
            text = text.replace("</head>", '<link rel="icon" href="../favicon.png" type="image/png">\n</head>', 1)
        (folder / lab.source.name).write_text(text, encoding="utf-8")
    (folder / "index.html").write_text(gallery(Path(repo).resolve(), labs, offline=False), encoding="utf-8")


if __name__ == "__main__":
    repository = SHARED.parents[2]
    entries = discover_labs(repository)
    (repository / "index.html").write_text(gallery(repository, entries, offline=True), encoding="utf-8")
    for entry in entries:
        text = without_lab_contact(entry.source.read_text(encoding="utf-8"))
        if entry.subject == "计算机组成原理":
            text = themed_lab(text, coa=True)
        prefix = quote(Path(relpath(SHARED, entry.source.parent)).as_posix())
        assets = (f'<link data-lab-contact rel="stylesheet" href="{prefix}/contact.css">\n'
                  f'<script data-lab-contact defer src="{prefix}/contact.js"></script>\n')
        entry.source.write_text(text.replace("</head>", assets + "</head>", 1), encoding="utf-8", newline="\n")
