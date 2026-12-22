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


def project_nav_label(project):
    return project.get("short_title") or {
        "student-course": "学生选课系统",
        "heat-station": "换热站监控",
        "review-planner": "ReviewPlanner",
    }.get(project["slug"], project["title"])


def project_masthead(projects, current_index, github):
    pills = ['<a class="project-nav-all" href="../../#projects"><span class="home-nav-label">← 全部项目</span></a>']
    for index, item in enumerate(projects, 1):
        current = ' aria-current="page"' if index - 1 == current_index else ""
        href = "./" if index - 1 == current_index else f"../{quote(item['slug'])}/"
        pills.append(
            f'<a href="{href}"{current}>'
            f'<span class="home-nav-label">{escape(project_nav_label(item))}</span>'
            f'<span class="home-nav-count" aria-hidden="true">{index:02d}</span></a>'
        )
    repo_url = escape(github, quote=True)
    return f"""  <div class="home-masthead">
  <header>
    <a class="brand" href="../../"><img class="site-mark" src="../../favicon.png" width="42" height="42" alt=""><span>学习笔记<small>LEARNING NOTES</small></span></a>
    <nav class="home-nav project-nav" aria-label="代表项目导航">{"".join(pills)}</nav>
    <div class="catalog-actions">
      <button class="ln-search-trigger" data-site-search type="button" aria-label="全站搜索" aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K"><span class="ln-search-glyph" aria-hidden="true"></span><span class="ln-search-title">搜索</span> <kbd>Ctrl+K</kbd></button>
      <button class="catalog-theme" type="button" aria-label="切换深色模式" aria-pressed="false">深色</button>
      <button class="ln-contact-nav" type="button" data-contact-trigger aria-haspopup="dialog">联系作者</button>
      <a class="repo" href="{repo_url}" aria-label="在 GitHub 查看"><span class="ln-repo-word">在 </span>GitHub<span class="ln-repo-word"> 查看</span> ↗</a>
    </div>
  </header>
  </div>"""


def project_pager(projects, current_index):
    if current_index > 0:
        prev_project = projects[current_index - 1]
        prev_html = (
            f'<a class="project-pager-link project-pager-prev" href="../{quote(prev_project["slug"])}/">'
            '<span class="project-pager-dir"><span aria-hidden="true">←</span> 上一个项目</span>'
            f'<strong>{escape(prev_project["title"])}</strong>'
            f'<small>{escape(prev_project["field"])}</small></a>'
        )
    else:
        prev_html = (
            '<a class="project-pager-link project-pager-prev" href="../../#projects">'
            '<span class="project-pager-dir"><span aria-hidden="true">←</span> 返回首页</span>'
            '<strong>查看全部代表项目</strong>'
            '<small>返回项目总览与交互实验</small></a>'
        )
    if current_index + 1 < len(projects):
        next_project = projects[current_index + 1]
        next_html = (
            f'<a class="project-pager-link project-pager-next" href="../{quote(next_project["slug"])}/">'
            '<span class="project-pager-dir">下一个项目 <span aria-hidden="true">→</span></span>'
            f'<strong>{escape(next_project["title"])}</strong>'
            f'<small>{escape(next_project["field"])}</small></a>'
        )
    else:
        next_html = (
            '<a class="project-pager-link project-pager-next" href="../../#projects">'
            '<span class="project-pager-dir">项目总览 <span aria-hidden="true">→</span></span>'
            '<strong>查看全部代表项目</strong>'
            '<small>回到首页继续浏览实验与复盘</small></a>'
        )
    return f'<nav class="project-pager" aria-label="切换代表项目">{prev_html}{next_html}</nav>'


def project_page(project, projects, current_index, detail, notes, labs, screenshot, assets, github):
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
    cover_src = f'../../shared/project-covers/{quote(project["slug"])}.webp'
    project_no = f"PROJECT {current_index + 1:02d}"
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
{project_masthead(projects, current_index, github)}
  <div class="lab-layout">
    <main>
      <section class="project-hero" aria-labelledby="project-title">
        <div class="project-hero-copy">
          <span class="portfolio-field">{escape(project["field"])}</span>
          <h1 id="project-title">{title}</h1>
          <p>{escape(project["description"])}</p>
          <div class="project-meta"><span>{escape(project["status"])}</span>{project_tags(project)}</div>
          <nav class="portfolio-actions" aria-label="项目内容">
            <a class="portfolio-primary" href="#evidence">查看工程验证</a>
            {'<a href="#experiments">体验关联实验</a>' if labs else ''}
            <a href="#materials">阅读项目笔记</a>
          </nav>
        </div>
        <figure class="project-hero-cover">
          <div class="portfolio-cover" data-project-no="{project_no}">
            <img src="{cover_src}" width="1536" height="1024" alt="{title} 项目视觉封面" fetchpriority="high" decoding="async">
          </div>
        </figure>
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
      {project_pager(projects, current_index)}
    </main>
    <footer class="ln-colophon">
      <div class="ln-colophon-meta"><span>Learning Notes · 代表项目</span></div>
      <div class="ln-colophon-links"><a href="../../#projects">查看其他项目</a><button class="ln-colophon-btn" type="button" data-contact-trigger aria-haspopup="dialog">联系作者</button></div>
    </footer>
  </div>
</body>
</html>
"""


def build_project_pages(output, repo, projects, note_routes, section_routes, practice_groups, labs, assets, frame,
                        github="https://github.com/scpcddk/Learning-Notes"):
    search_records = []

    def note_url(item):
        path = item["path"]
        if heading := item.get("heading"):
            return "../../" + section_routes[path][heading]
        return "../../" + note_routes[path]

    for current_index, project in enumerate(projects):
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
        html = project_page(project, projects, current_index, detail, notes, related_labs, screenshot, assets, github)
        (directory / "index.html").write_text(frame(html), encoding="utf-8", newline="\n")
        search_records.append(dict(
            title=project["title"], subject="代表项目", url=route,
            headings=[item["title"] for item in project["evidence"]],
            text=" ".join((project["summary"], *project["tags"], *project["contributions"])),
        ))
    return search_records
