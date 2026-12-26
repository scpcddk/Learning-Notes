"""Select and render repository notes for the engineering practice directory."""
from hashlib import sha256
from html import escape
import re
from urllib.parse import quote

from markdown_it import MarkdownIt

from card_art import case_art

GROUPS = {
    "heat-station": ("物联网与云原生全栈实战（换热站项目）", "换热站项目"),
    "backend": ("后端服务与数据库系统工程", "后端与数据库"),
    "ai": ("AI 工程与大模型应用实践", "AI 工程"),
    "infrastructure": ("基础设施与环境部署手册", "基础设施"),
}
MARKDOWN = MarkdownIt("commonmark").enable("table")
FRONT_MATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
CALLOUT = re.compile(r"^\[![A-Za-z]+\][ \t]*[^\n]*\n?")
METADATA = re.compile(r"^(?:文档路径|修订日期|更新时间|版本|关联笔记|笔记定位|维护人|服务器|环境)\s*[：:]")
SECTION_NOISE = re.compile(r"\s*§\s*\d+(?:\.\d+)*.*$")
NUMBERED_PREFIX = re.compile(r"^\d+\.\s+")


def note_blocks(markdown):
    tokens = MARKDOWN.parse(FRONT_MATTER.sub("", markdown, count=1))
    for parent, inline in zip(tokens, tokens[1:]):
        if parent.type not in {"heading_open", "paragraph_open"} or inline.type != "inline":
            continue
        parts = []
        for token in inline.children:
            if token.type in {"text", "code_inline"}:
                parts.append(token.content)
            elif token.type in {"softbreak", "hardbreak"}:
                parts.append("\n")
        text = CALLOUT.sub("", "".join(parts))
        yield parent.type, text.strip()


def note_summary(blocks, anchor):
    collecting = not anchor
    excerpt = []
    for kind, text in blocks:
        if not collecting:
            start = text.find(anchor)
            if start == -1:
                continue
            collecting = True
            text = text[start:]
        if kind != "paragraph_open":
            continue
        for line in text.splitlines():
            line = NUMBERED_PREFIX.sub("", SECTION_NOISE.sub("", " ".join(line.split()))).strip()
            if (METADATA.match(line) or line.startswith(("运行命令前", "批量命令使用", "在本地执行 SQL"))
                    or len(line) < 12 or not re.search(r"[\u3400-\u9fff]", line)):
                continue
            for sentence in re.split(r"(?<=[。！？；])", line):
                part = sentence.strip()
                if not part:
                    continue
                excerpt.append(part)
                description = " ".join(excerpt)
                if len(description) < 35:
                    continue
                if len(description) <= 50:
                    return description
                end = max(description.rfind(mark, 34, 49) for mark in "，、。； ")
                return description[:end if end >= 34 else 49].rstrip() + "…"
    return " ".join(excerpt)


def collect_practices(repo, config, features, routes, source_prefix, labs_by_source):
    if config.keys() != GROUPS.keys():
        raise ValueError("工程实战归档的分类配置与栏目不一致")
    featured = {item["path"]: item for item in features}
    seen, included = set(), set()
    sections = {group: [] for group in GROUPS}
    for group in sections:
        for note in config[group]:
            name = note["path"]
            path = repo / name
            text = path.read_text(encoding="utf-8-sig").strip()
            digest = sha256(text.encode()).digest()
            if name in included or digest in seen:
                raise ValueError(f"工程实战归档存在重复笔记：{name}")
            blocks = list(note_blocks(text))
            feature = featured.get(name, {})
            heading = next((text for kind, text in blocks if kind == "heading_open"), path.stem)
            title = note.get("title") or feature.get("title") or heading
            summary = note_summary(blocks, note.get("from"))
            tags = note.get("tags") or feature.get("tags")
            if not summary or not tags:
                raise ValueError(f"工程实战笔记缺少可提取的摘要或技术标签：{name}")
            href = "../" + routes[name] if name in routes else source_prefix + quote(name)
            labs = labs_by_source.get(name, ())
            lab_url = "../" + labs[0].url if labs else ""
            diagram = note.get("diagram") or feature.get("diagram")
            sections[group].append(dict(title=title, href=href, label=note["label"], summary=summary, tags=tags,
                                        lab_url=lab_url, diagram=diagram))
            seen.add(digest)
            included.add(name)
    if missing := featured.keys() - included:
        raise ValueError(f"首页精选缺少实战归档条目：{', '.join(sorted(missing))}")
    return sections


def practice_page(sections, assets, filter_script, masthead=""):
    count = sum(map(len, sections.values()))
    links = [f'<a href="#all" aria-current="location">全部显示 <span>{count}</span></a>']
    groups = []
    art_index = 0
    for group, entries in sections.items():
        if not entries:
            continue
        title, short = GROUPS[group]
        heading, paren, qualifier = title.partition("（")
        if qualifier:
            heading += f'<span>{paren}{qualifier}</span>'
        links.append(f'<a href="#{group}">{short} <span>{len(entries)}</span></a>')
        cards = []
        for item in entries:
            art_index += 1
            visual = (f'<div class="practice-card-visual">{case_art(art_index, item["diagram"])}</div>'
                      if item.get("diagram") else "")
            tags = "".join(f"<li>{escape(tag)}</li>" for tag in item["tags"])
            body = (f'{visual}'
                    f'<span class="practice-location">{escape(item["label"])}</span>'
                    f'<h3>{escape(item["title"])}</h3>'
                    f'<p class="lab-summary">{escape(item["summary"])}</p>'
                    f'<ul class="lab-tags">{tags}</ul>')
            href = escape(item["href"])
            if item["lab_url"]:
                cards.append(f'<article class="lab-card case-with-lab">{body}<div class="case-actions">'
                             f'<a class="case-read" href="{href}" aria-label="阅读原笔记：{escape(item["title"])}">阅读原笔记</a>'
                             f'<a class="case-live" href="{escape(item["lab_url"])}">交互现场 <span aria-hidden="true">→</span></a>'
                             '</div></article>')
            else:
                cards.append(f'<a class="lab-card" href="{href}">{body}'
                             '<div class="case-actions case-actions--single">'
                             '<span class="case-read-cue">阅读原笔记 <span aria-hidden="true">→</span></span>'
                             '</div></a>')
        groups.append(f'<section class="lab-group" id="{group}" aria-labelledby="{group}-title">'
                      f'<div class="practice-heading"><h2 id="{group}-title">{heading}</h2>'
                      f'<span>{len(entries)} 篇</span></div><div class="lab-grid">{"".join(cards)}</div></section>')
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="共 {count} 篇工程实战记录、故障排障复盘与可复用部署手册，涵盖换热站监控平台、后端与数据库、AI 工程与基础设施。">
  <title>全部工程实战 · 学习笔记</title>
  <link rel="icon" href="../favicon.png" type="image/png">
  <link rel="stylesheet" href="../shared/design-system.css">
  <link rel="stylesheet" href="../shared/labs.css">
  <script src="../shared/theme.js"></script>
  {assets}
  <script defer src="../shared/{filter_script}"></script>
</head>
<body class="practice-index">
  {masthead}
  <div class="lab-layout">
    <main id="all">
      <div class="lab-hero">
        <h1>全部工程实战</h1>
        <p>项目记录、排障复盘与可复用的部署手册。</p>
      </div>
      <div class="practice-toolbar">
        <nav class="practice-groups" aria-label="按分类筛选">{"".join(links)}</nav>
        <div class="toolbar-search">
          <label class="inline-filter-box"><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3.5h12L9.5 8.8v3.7l-3 1.2V8.8L2 3.5z"/></svg><input id="practice-filter-input" type="search" placeholder="筛选实战标题或标签…" aria-label="按关键词筛选工程实战"></label>
          <p class="practice-count" role="status">共 {count} 篇</p>
        </div>
      </div>
      <p id="practice-filter-empty" class="filter-empty" role="status" hidden>没有找到匹配的实战记录，请尝试其他关键词或切换全部分类。</p>
      <div class="practice-sections">{"".join(groups)}</div>
      <footer class="ln-colophon">
        <div class="ln-colophon-meta"><span class="ln-colophon-kicker">COLOPHON</span><span>全部工程实战 · 个人学习笔记</span></div>
        <div class="ln-colophon-links"><button class="ln-colophon-btn" type="button" data-contact-trigger aria-haspopup="dialog">打开联系卡片</button><a href="https://github.com/scpcddk" target="_blank" rel="noopener">GitHub 主页 ↗</a><a href="../">返回学习导航 ↗</a></div>
      </footer>
    </main>
  </div>
</body>
</html>
"""
