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


def contribution_text(item):
    if isinstance(item, dict):
        return " ".join(part for part in (item.get("title", ""), item.get("detail", ""), item.get("highlight", "")) if part)
    return str(item)


PROJECT_SPECS = {
    "student-course": ("SPEC · TX / LOCK", "backend"),
    "heat-station": ("SPEC · EDGE → CLOUD", "iot"),
    "review-planner": ("SPEC · LLM / RULES", "ai"),
}


def render_hero_kpis(project, detail, labs):
    slug = project["slug"]
    presets = {
        "student-course": [
            ("实库验收", "MySQL 实库", "course_selection_test 独立库"),
            ("并发锁控", "0 条脏写", "FOR UPDATE 行锁与外键回滚"),
            ("工程实证", f"{len(detail)} 项验证", "停招锁控 / 审计回滚 / 启动回归"),
            ("交互实验", f"{len(labs)} 项推演", "事务锁控与 MVCC 逐拍对照"),
        ],
        "heat-station": [
            ("系统交付", "6 大组件", "Spring Boot · Docker · Nginx · EMQX · MinIO · SRS"),
            ("端到端链路", "4 条链路", "API / MQTT 遥测 / 存储 / 视频"),
            ("故障与迁移", f"{len(detail)} 项实证", "数据流 / 502 / 乱码溯源 / 阿里云"),
            ("交互实验", f"{len(labs)} 项模拟", "数据流故障注入与迁移排障"),
        ],
        "review-planner": [
            ("版本迭代", "4 轮迭代", "v1.0.0 → v1.2.0 · 22 项复习记录"),
            ("离线回归", "60 项判定", "4 套离线脚本 · 12 轮实库测试"),
            ("工程实证", f"{len(detail)} 项验证", "双轨审计 / 幂等恢复 / 原子备份"),
            ("交互实验", f"{len(labs)} 项模拟", "复习结算状态机与 SSE 恢复"),
        ],
    }
    items = presets.get(slug)
    if not items:
        return ""
    cells = "".join(
        '<div class="project-kpi">'
        f'<span class="project-kpi-label">{escape(label)}</span>'
        f'<strong class="project-kpi-value">{escape(value)}</strong>'
        f'<small class="project-kpi-note">{escape(note)}</small>'
        '</div>'
        for label, value, note in items
    )
    return f'<div class="project-kpi-strip" aria-label="项目关键指标">{cells}</div>'


def home_projects(projects):
    cards = []
    for project in projects:
        title = escape(project["title"])
        spec, accent = PROJECT_SPECS.get(project["slug"], ("SPEC · SYSTEM", "backend"))
        cards.append(f"""
<a class="portfolio-card" href="{project_url(project)}">
  <div class="portfolio-cover" data-spec="{escape(spec, quote=True)}" data-accent="{escape(accent, quote=True)}">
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


def section_heading(index, eyebrow, title, heading_id, meta=""):
    meta_html = f'<span class="project-sec-meta">{escape(meta)}</span>' if meta else ""
    return (
        '<div class="project-sec-head">'
        '<div class="project-sec-title-group">'
        f'<span class="project-sec-kicker"><span class="project-sec-no">{index:02d}</span><span>{escape(eyebrow)}</span></span>'
        f'<h2 id="{heading_id}">{escape(title)}</h2>'
        '</div>'
        f'{meta_html}'
        '</div>'
    )


def render_contributions(items):
    rows = []
    for idx, item in enumerate(items, 1):
        if isinstance(item, dict):
            heading = f'<h3>{escape(item["title"])}</h3>' if item.get("title") else ""
            detail = f'<p>{escape(item["detail"])}</p>'
            highlight = (
                f'<span class="contrib-note">{escape(item["highlight"])}</span>'
                if item.get("highlight") else ""
            )
        else:
            heading = ""
            detail = f'<p>{escape(str(item))}</p>'
            highlight = ""
        rows.append(
            f'<li class="contrib-item">'
            f'<span class="contrib-no" aria-hidden="true">{idx:02d}</span>'
            f'<div class="contrib-body">{heading}{detail}{highlight}</div>'
            f'</li>'
        )
    return f'<ol class="contrib-list">{"".join(rows)}</ol>'


def render_dossier(dossier):
    if not dossier:
        return ""
    rows = "".join(
        f'<div class="dossier-row"><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>'
        for label, value in dossier["items"]
    )
    return (
        '<aside class="project-dossier" aria-label="工程档案摘要">'
        '<div class="dossier-head">'
        f'<span class="dossier-kicker">{escape(dossier.get("label", "ENGINEERING DOSSIER"))}</span>'
        f'<h3>{escape(dossier.get("title", "工程档案"))}</h3>'
        '</div>'
        f'<dl class="dossier-list">{rows}</dl>'
        '</aside>'
    )


def render_evidence(detail):
    cards = []
    for idx, (item, href) in enumerate(detail, 1):
        code = item.get("code") or f"CASE {idx:02d}"
        scenario = (
            f'<p class="proof-scenario">{escape(item["scenario"])}</p>'
            if item.get("scenario") else ""
        )
        metrics_html = ""
        if metrics := item.get("metrics"):
            chips = "".join(f'<span>{escape(m)}</span>' for m in metrics)
            metrics_html = f'<div class="proof-metrics" aria-label="关键验证结论">{chips}</div>'
        cards.append(
            '<article class="proof-card">'
            f'<span class="proof-code">{escape(code)}</span>'
            f'<h3>{escape(item["title"])}</h3>'
            f'{scenario}'
            f'<p class="proof-result">{escape(item["result"])}</p>'
            f'{metrics_html}'
            f'<div class="proof-foot">{project_link(href, "查看验证记录")}</div>'
            '</article>'
        )
    grid_mod = " project-proof--four" if len(detail) == 4 else ""
    return f'<div class="project-proof{grid_mod}">{"".join(cards)}</div>'


def render_timeline(data, sec_no):
    steps = []
    for idx, (actor, action) in enumerate(data["steps"], 1):
        tone = "is-secondary" if idx in (2, 4) else "is-primary"
        steps.append(
            f'<li class="seq-step {tone}">'
            f'<div class="seq-head"><span class="seq-no">T{idx}</span><strong>{escape(actor)}</strong></div>'
            f'<p>{escape(action)}</p>'
            '</li>'
        )
    return (
        '<section class="project-section" aria-labelledby="timeline-title">'
        f'{section_heading(sec_no, data.get("eyebrow", "SEQUENCE"), data["title"], "timeline-title")}'
        f'<ol class="project-timeline">{"".join(steps)}</ol>'
        '</section>'
    )


def render_architecture(data, sec_no):
    nodes = []
    for stage, name, desc in data["nodes"]:
        nodes.append(
            '<li class="arch-node">'
            f'<span class="arch-stage">{escape(stage)}</span>'
            f'<h3>{escape(name)}</h3>'
            f'<p>{escape(desc)}</p>'
            '</li>'
        )
    return (
        '<section class="project-section" aria-labelledby="arch-title">'
        f'{section_heading(sec_no, data.get("eyebrow", "ARCHITECTURE"), data["title"], "arch-title")}'
        f'<ol class="project-arch">{"".join(nodes)}</ol>'
        '</section>'
    )


def render_labs(labs, sec_no):
    if not labs:
        return ""
    items = []
    for idx, (lab, context) in enumerate(labs, 1):
        href = "../../" + lab.url
        items.append(
            '<li class="lab-entry">'
            f'<a class="lab-entry-link" href="{escape(href, quote=True)}">'
            f'<span class="lab-entry-no">LAB {idx:02d}</span>'
            '<div class="lab-entry-body">'
            f'<strong>{escape(lab.title)}</strong>'
            f'<p>{escape(context)}</p>'
            '</div>'
            '<span class="lab-entry-cta">进入实验 <span aria-hidden="true">→</span></span>'
            '</a>'
            '</li>'
        )
    return (
        '<section class="project-section" id="experiments" aria-labelledby="experiments-title">'
        f'{section_heading(sec_no, "INTERACTIVE LABS", "关联实验", "experiments-title", f"{len(labs)} 项交互演示")}'
        f'<ul class="project-labs">{"".join(items)}</ul>'
        '</section>'
    )


def render_materials(notes, source, materials_title, sec_no):
    items = []
    for idx, note in enumerate(notes, 1):
        name, href, cat = note
        cat_html = f'<span class="bib-cat">{escape(cat)}</span>' if cat else ""
        items.append(
            '<li class="bib-item">'
            f'<a class="bib-link" href="{escape(href, quote=True)}">'
            f'<span class="bib-no">{idx:02d}</span>'
            f'<span class="bib-title">{escape(name)}</span>'
            f'{cat_html}'
            '<span class="bib-arrow" aria-hidden="true">↗</span>'
            '</a>'
            '</li>'
        )
    if source:
        idx = len(notes) + 1
        items.append(
            '<li class="bib-item bib-source">'
            f'<a class="bib-link" href="{escape(source, quote=True)}">'
            f'<span class="bib-no">{idx:02d}</span>'
            '<span class="bib-title">ReviewPlanner 源码仓库（Gitee）</span>'
            '<span class="bib-cat">源码仓库</span>'
            '<span class="bib-arrow" aria-hidden="true">↗</span>'
            '</a>'
            '</li>'
        )
    count_meta = f"{len(notes) + (1 if source else 0)} 篇参考文档"
    return (
        '<section class="project-section" id="materials" aria-labelledby="materials-title">'
        f'{section_heading(sec_no, "REFERENCE ARCHIVE", materials_title, "materials-title", count_meta)}'
        f'<ol class="project-bibliography">{"".join(items)}</ol>'
        '</section>'
    )


LIGHTBOX_SCRIPT = """<script>
(() => {
  const dlg = document.getElementById('project-lightbox');
  if (!dlg) return;
  document.querySelectorAll('[data-lightbox-open]').forEach(el => {
    el.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      dlg.showModal();
    });
  });
  dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
})();
</script>"""


def project_page(project, projects, current_index, detail, notes, labs, screenshot, lightbox, assets, github):
    title = escape(project["title"])
    contributions_html = render_contributions(project["contributions"])
    dossier_html = "" if screenshot else render_dossier(project.get("dossier"))
    # Avoid repeating boundary if already covered inside the dossier
    boundary = (
        f'<p class="project-boundary">{escape(project["boundary"])}</p>'
        if ("boundary" in project and not dossier_html) else ""
    )
    contrib_cls = "project-contribution"
    if screenshot:
        contrib_cls += " has-capture"
    elif dossier_html:
        contrib_cls += " has-dossier"

    evidence_html = render_evidence(detail)

    sec_no = 3
    extra_sections = []
    if data := project.get("timeline"):
        extra_sections.append(render_timeline(data, sec_no))
        sec_no += 1
    if data := project.get("architecture"):
        extra_sections.append(render_architecture(data, sec_no))
        sec_no += 1
    if labs:
        extra_sections.append(render_labs(labs, sec_no))
        sec_no += 1
    materials_title = f"项目笔记 · {len(notes)} 篇" if project.get("archive") else "项目笔记与证据"
    extra_sections.append(render_materials(notes, project.get("source"), materials_title, sec_no))

    cover_src = f'../../shared/project-covers/{quote(project["slug"])}.webp'
    project_no = f"PROJECT {current_index + 1:02d}"
    spec, accent = PROJECT_SPECS.get(project["slug"], ("SPEC · SYSTEM", "backend"))
    kpi_strip = render_hero_kpis(project, detail, labs)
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
      <section class="project-hero" data-accent="{escape(accent, quote=True)}" aria-labelledby="project-title">
        <div class="project-hero-grid">
          <div class="project-hero-copy">
            <div class="project-kicker-line">
              <span class="project-no-badge">{project_no}</span>
              <span class="portfolio-field">{escape(project["field"])}</span>
              <span class="project-kicker-sep" aria-hidden="true">/</span>
              <span class="project-status">{escape(project["status"])}</span>
            </div>
            <h1 id="project-title">{title}</h1>
            <p class="project-lead">{escape(project["description"])}</p>
            <div class="project-meta">{project_tags(project)}</div>
            <nav class="portfolio-actions project-hero-actions" aria-label="项目内容">
              <a class="portfolio-primary" href="#evidence">查看工程验证 <span aria-hidden="true">↓</span></a>
              {'<a class="portfolio-secondary" href="#experiments">体验关联实验</a>' if labs else ''}
              <a class="portfolio-secondary" href="#materials">阅读项目笔记</a>
            </nav>
          </div>
          <figure class="project-hero-cover">
            <div class="portfolio-cover" data-project-no="{project_no}" data-spec="{escape(spec, quote=True)}" data-accent="{escape(accent, quote=True)}">
              <img src="{cover_src}" width="1536" height="1024" alt="{title} 项目视觉封面" fetchpriority="high" decoding="async">
            </div>
          </figure>
        </div>
        {kpi_strip}
      </section>

      <section class="project-section" aria-labelledby="contribution-title">
        {section_heading(1, "CONTRIBUTIONS & SCOPE", "我的工作", "contribution-title")}
        <div class="{contrib_cls}">
          <div class="contrib-col">{contributions_html}{boundary}</div>
          {screenshot or dossier_html}
        </div>
      </section>

      <section class="project-section" id="evidence" aria-labelledby="evidence-title">
        {section_heading(2, "VERIFICATION", "工程验证", "evidence-title", f"{len(detail)} 项实证记录")}
        {evidence_html}
      </section>

      {"".join(extra_sections)}
      {project_pager(projects, current_index)}
    </main>
    <footer class="ln-colophon">
      <div class="ln-colophon-meta"><span>Learning Notes · 代表项目</span></div>
      <div class="ln-colophon-links"><a href="../../#projects">查看其他项目</a><button class="ln-colophon-btn" type="button" data-contact-trigger aria-haspopup="dialog">联系作者</button></div>
    </footer>
  </div>
  {lightbox}
  {LIGHTBOX_SCRIPT if lightbox else ""}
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
        notes = [(note["title"], note_url(note), note.get("category", "")) for note in project.get("notes", ())]
        if group := project.get("archive"):
            notes.extend((
                note["title"],
                "../" + note["href"] if note["href"].startswith("../") else note["href"],
                note.get("label", ""),
            ) for note in practice_groups[group])
        screenshot = ""
        lightbox = ""
        if image := project.get("image"):
            source = repo / image["path"]
            name = "field-test" + source.suffix
            with Image.open(source) as original:
                width, height = original.size
            copyfile(source, directory / name)
            fig_title = escape(image.get("title", "项目运行截图"))
            alt_text = escape(image["alt"], quote=True)
            caption_text = escape(image["caption"])
            href_name = quote(name)
            screenshot = (
                '<figure class="project-capture">'
                '<div class="capture-bar">'
                '<span class="capture-fig">FIG. 01</span>'
                f'<span class="capture-title">{fig_title}</span>'
                f'<a class="capture-zoom" href="{href_name}" data-lightbox-open>查看大图 <span aria-hidden="true">↗</span></a>'
                '</div>'
                f'<a class="capture-frame" href="{href_name}" data-lightbox-open aria-label="点击放大查看：{alt_text}">'
                f'<img src="{href_name}" alt="{alt_text}" width="{width}" height="{height}" loading="lazy" decoding="async">'
                '</a>'
                f'<figcaption>{caption_text}</figcaption>'
                '</figure>'
            )
            lightbox = (
                '<dialog id="project-lightbox" class="project-lightbox" aria-label="项目原图预览">'
                '<div class="lightbox-head">'
                f'<span>FIG. 01 · {fig_title}</span>'
                '<form method="dialog"><button type="submit" class="lightbox-close" aria-label="关闭原图预览">关闭</button></form>'
                '</div>'
                f'<img src="{href_name}" alt="{alt_text}" width="{width}" height="{height}">'
                f'<p class="lightbox-cap">{caption_text}</p>'
                '</dialog>'
            )
        related_labs = [(labs[item["id"]], item["context"]) for item in project.get("labs", ())]
        html = project_page(project, projects, current_index, detail, notes, related_labs, screenshot, lightbox, assets, github)
        (directory / "index.html").write_text(frame(html), encoding="utf-8", newline="\n")
        search_records.append(dict(
            title=project["title"], subject="代表项目", url=route,
            headings=[item["title"] for item in project["evidence"]],
            text=" ".join((project["summary"], *project["tags"], *(contribution_text(c) for c in project["contributions"]))),
        ))
    return search_records
