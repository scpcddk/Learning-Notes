"""Render the project portfolio using the site's published notes and labs."""

from collections import defaultdict
from html import escape
from shutil import copyfile
from urllib.parse import quote

from PIL import Image


def project_url(project):
    return f"projects/{project['slug']}/"


def project_tags(project):
    tags = "".join(f"<li>{escape(tag)}</li>" for tag in project["tags"])
    return f'<ul class="portfolio-tags" aria-label="技术栈">{tags}</ul>'


def home_projects(projects):
    cards = []
    for project in projects:
        title = escape(project["title"])
        cards.append(f"""
<a class="portfolio-card" href="{project_url(project)}">
  <div class="portfolio-cover">
    <img src="shared/project-covers/{quote(project["slug"])}.webp" width="1536" height="1024" alt="" loading="lazy" decoding="async" fetchpriority="low">
  </div>
  <div class="portfolio-card-copy">
    <span class="portfolio-field">{escape(project["field"])}</span>
    <h3>{title}</h3>
    <p>{escape(project["summary"])}</p>
    {project_tags(project)}
    <span class="portfolio-card-action">查看项目 <span aria-hidden="true">→</span></span>
  </div>
</a>""")
    return ('<section id="projects" class="home-collection" aria-labelledby="projects-title">'
            '<div class="shelf-heading collection-heading"><h2 id="projects-title">代表项目</h2></div>'
            f'<div class="portfolio-grid">{"".join(cards)}</div></section>')


def project_link(href, label):
    return f'<a href="{escape(href, quote=True)}">{escape(label)} <span aria-hidden="true">↗</span></a>'


def project_connections(projects, archive, labs, repo):
    note_projects, lab_projects, note_labs = defaultdict(list), defaultdict(list), defaultdict(list)
    for project in projects:
        notes = [*project["evidence"], *project.get("notes", ()), *archive.get(project.get("archive"), ())]
        paths = {item["path"] for item in notes}
        for item in project.get("labs", ()):
            lab = labs[item["id"]]
            lab_projects[item["id"]].append(project)
            paths.add(lab.note.relative_to(repo).as_posix())
            if path := item.get("from_note"):
                paths.add(path)
                note_labs[path].append(lab)
        for path in paths:
            note_projects[path].append(project)
    return note_projects, lab_projects, note_labs


def note_project_panel(prefix, projects, labs):
    links = [project_link(prefix + project_url(project), project["title"]) for project in projects]
    links.extend(project_link(prefix + lab.url, f"体验{lab.title}实验") for lab in labs)
    return ('<nav class="note-project-panel" aria-label="关联项目与实验">'
            '<span>相关项目与实验</span>' + "".join(links) + '</nav>')


def project_page(project, detail, notes, labs, screenshot, assets):
    title = escape(project["title"])
    contributions = "".join(f"<li>{escape(item)}</li>" for item in project["contributions"])
    boundary = f'<p class="project-boundary">{escape(project["boundary"])}</p>' if "boundary" in project else ""
    evidence = "".join(
        f'<article><h3>{escape(item["title"])}</h3><p>{escape(item["result"])}</p>'
        f'{project_link(href, "查看验证记录")}</article>'
        for item, href in detail
    )
    timeline = ""
    if data := project.get("timeline"):
        steps = "".join(f"<li><strong>{escape(actor)}</strong><span>{escape(action)}</span></li>"
                        for actor, action in data["steps"])
        timeline = (f'<section class="project-section" aria-labelledby="timeline-title">'
                    f'<h2 id="timeline-title">{escape(data["title"])}</h2><ol class="project-timeline">{steps}</ol></section>')
    lab_section = ""
    if labs:
        lab_items = "".join(
            f'<li>{project_link("../../" + lab.url, lab.title)}<p>{escape(context)}</p></li>'
            for lab, context in labs
        )
        lab_section = (f'<section class="project-section" id="experiments" aria-labelledby="experiments-title">'
                       f'<h2 id="experiments-title">关联实验</h2><ul class="project-resources">{lab_items}</ul></section>')
    resources = "".join(f'<li>{project_link(href, name)}</li>' for name, href in notes)
    if source := project.get("source"):
        resources += f'<li>{project_link(source, "ReviewPlanner 源码仓库（Gitee）")}</li>'
    materials_title = f"项目笔记 · {len(notes)} 篇" if project.get("archive") else "项目笔记与证据"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(project["summary"], quote=True)}">
  <title>{title} · 代表项目 · 学习笔记</title>
  <link rel="icon" href="../../favicon.png" type="image/png">
  <link rel="stylesheet" href="../../shared/design-system.css">
  <link rel="stylesheet" href="../../shared/labs.css">
  <script src="../../shared/theme.js"></script>
  {assets}
</head>
<body class="project-page">
  <div class="lab-layout">
    <header class="lab-nav">
      <a class="project-home" href="../../#projects">← 全部代表项目</a>
      <div class="actions" aria-label="页面工具"><button type="button" class="catalog-theme">切换主题</button></div>
    </header>
    <main>
      <section class="project-hero" aria-labelledby="project-title">
        <span class="portfolio-field">{escape(project["field"])}</span>
        <h1 id="project-title">{title}</h1>
        <p>{escape(project["description"])}</p>
        <div class="project-meta"><span>{escape(project["status"])}</span>{project_tags(project)}</div>
        <nav class="portfolio-actions" aria-label="项目内容">
          <a class="portfolio-primary" href="#evidence">查看工程验证</a>
          {'<a href="#experiments">体验关联实验</a>' if labs else ''}
          <a href="#materials">阅读项目笔记</a>
        </nav>
      </section>
      <section class="project-section project-contribution" aria-labelledby="contribution-title">
        <div><h2 id="contribution-title">我的工作</h2><ul>{contributions}</ul>{boundary}</div>
        {screenshot}
      </section>
      <section class="project-section" id="evidence" aria-labelledby="evidence-title">
        <h2 id="evidence-title">工程验证</h2>
        <div class="project-proof">{evidence}</div>
      </section>
      {timeline}
      {lab_section}
      <section class="project-section" id="materials" aria-labelledby="materials-title">
        <h2 id="materials-title">{materials_title}</h2>
        <ul class="project-resources">{resources}</ul>
      </section>
    </main>
    <footer class="ln-colophon">
      <div class="ln-colophon-meta"><span>Learning Notes · 代表项目</span></div>
      <div class="ln-colophon-links"><a href="../../#projects">查看其他项目</a><button class="ln-colophon-btn" type="button" data-contact-trigger aria-haspopup="dialog">联系作者</button></div>
    </footer>
  </div>
</body>
</html>
"""


def build_project_pages(output, repo, projects, note_routes, section_routes, practice_groups, labs, assets, frame):
    search_records = []

    def note_url(item):
        path = item["path"]
        if heading := item.get("heading"):
            return "../../" + section_routes[path][heading]
        return "../../" + note_routes[path]

    for project in projects:
        route = project_url(project)
        directory = output / route
        directory.mkdir(parents=True, exist_ok=True)
        detail = [(item, note_url(item)) for item in project["evidence"]]
        notes = [(note["title"], note_url(note)) for note in project.get("notes", ())]
        if group := project.get("archive"):
            notes.extend((note["title"], "../" + note["href"] if note["href"].startswith("../") else note["href"])
                         for note in practice_groups[group])
        screenshot = ""
        if image := project.get("image"):
            source = repo / image["path"]
            name = "field-test" + source.suffix
            with Image.open(source) as original:
                width, height = original.size
            copyfile(source, directory / name)
            screenshot = (f'<figure class="project-capture"><a href="{quote(name)}">'
                          f'<img src="{quote(name)}" alt="{escape(image["alt"], quote=True)}" '
                          f'width="{width}" height="{height}"></a><figcaption>{escape(image["caption"])}</figcaption></figure>')
        related_labs = [(labs[item["id"]], item["context"]) for item in project.get("labs", ())]
        html = project_page(project, detail, notes, related_labs, screenshot, assets)
        (directory / "index.html").write_text(frame(html), encoding="utf-8", newline="\n")
        search_records.append(dict(
            title=project["title"], subject="代表项目", url=route,
            headings=[item["title"] for item in project["evidence"]],
            text=" ".join((project["summary"], *project["tags"], *project["contributions"])),
        ))
    return search_records
