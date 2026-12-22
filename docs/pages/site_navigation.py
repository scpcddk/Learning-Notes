"""Build the site-wide index and navigation from the routes shipped to Pages."""
from collections import defaultdict
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from shutil import copytree
from urllib.parse import quote, unquote

from PIL import Image

from card_art import case_art, lab_art
from interactive_labs import GALLERY_GROUPS, embed_lab, install_labs, link_lab_note
from practice_archive import GROUPS as PRACTICE_GROUPS, collect_practices, practice_page
from project_portfolio import (
    build_project_pages, home_projects, note_project_panel, project_connections, project_url,
)


class TextContent(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def readable(markup):
    parser = TextContent()
    parser.feed(markup)
    return " ".join(" ".join(parser.parts).split())


def relative(path, directory):
    return Path(os.path.relpath(path, directory)).as_posix()


ARTICLE_DATA_ASSIGNMENT = "document.currentScript.articleData="


def write_article_data(directory, name, data):
    # Classic scripts also work when a locally generated page is opened via file://.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    revision = sha256(payload.encode()).hexdigest()[:12]
    asset = Path("article-data") / f"{name}-{revision}.js"
    (directory / asset.parent).mkdir(exist_ok=True)
    (directory / asset).write_text(ARTICLE_DATA_ASSIGNMENT + payload + ";\n", encoding="utf-8", newline="\n")
    return asset.as_posix()


def read_article_data(path):
    return json.loads(path.read_text(encoding="utf-8").removeprefix(ARTICLE_DATA_ASSIGNMENT).removesuffix(";\n"))


HOME_LABS = {
    7: ("COMPUTER ORGANIZATION", "对照单周期、多周期与流水线数据通路，逐拍观察冒险、前递和停顿。", ("CPU", "五级流水线", "数据冒险")),
    "docker_network": ("DOCKER NETWORKING", "拖动容器切换网桥，追踪请求与回包，排查跨网访问失败和端口冲突。", ("Docker Bridge", "网络隔离", "端口映射")),
    "nginx_502_troubleshooting": ("CLOUD NATIVE", "跟踪 502 请求折返，逐层核对 8080 监听、容器网络和 Worker 配置。", ("Nginx 502", "Docker Bridge", "配置重载")),
    "review_planner_simulation": ("AI ENGINEERING", "回放原判、回看和人工改判三条路径，核对排期、中断恢复与备份回滚。", ("AI 改判", "复习排期", "备份回滚")),
}
CASE_SUBJECTS = {"云原生": "CLOUD NATIVE", "编程语言": "BACKEND", "数据库": "DATABASE", "AI": "AI ENGINEERING"}
HOME_PRODUCT_ARTICLES = (
    ("现象分析/企业权力结构与发展阶段的适应性分析.md", "CORPORATE GOVERNANCE",
     "从集权与分权出发，探讨权力分配、利益冲突、企业文化与组织改革的适用边界。"),
    ("商业模式分析/高频业务引流与企业多业务协同.md", "BUSINESS MODEL",
     "用访问频率和触达概率分析业务引流，再追问集团实际获得了多少增量。"),
    ("现象分析/为什么校内二手交易平台难以成功.md", "MARKET FEASIBILITY",
     "从校园供需观察出发，沿着冷启动、显示器和交付问题修正产品方案。"),
    ("产品分析/软件功能的冰山模型与简洁性设计.md", "PRODUCT DESIGN",
     "从微信的功能组织出发，研究如何分离系统复杂性与用户使用成本。"),
)


def home_hero_art(article_count, lab_count, practice_count, board_count):
    metrics = (
        ("product-business", article_count, "产品与商业思考"),
        ("all-labs", lab_count, "交互实验"),
        ("cases", practice_count, "实战复盘"),
        ("subjects", board_count, "知识板块"),
    )
    links = "".join(
        f'<a href="#{target}"><strong>{count:02d}</strong><span>{label}</span></a>'
        for target, count, label in metrics
    )
    return f"""
<figure class="hero-illustration">
  <div class="hero-stage">
    <div class="hero-art-canvas">
      <img src="shared/home-book-chip.webp" width="1586" height="992" style="--hero-paper-filter:url(#hero-paper-ink)"
           alt="金色电路从翻开的笔记本延伸，托起一枚芯片" fetchpriority="high">
      <svg class="hero-paper-filter" width="0" height="0" aria-hidden="true">
        <defs>
          <filter id="hero-paper-ink" color-interpolation-filters="sRGB">
            <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  2.2 2.2 1.2 0 -.73" result="ink"/>
            <feComposite in="SourceGraphic" in2="ink" operator="in"/>
          </filter>
        </defs>
      </svg>
      <span class="hero-circuit-glow" aria-hidden="true">
        <span style="--node-x:7.12%;--node-y:42.24%;--node-delay:0s"></span>
        <span style="--node-x:16.58%;--node-y:27.62%;--node-delay:-1.4s"></span>
        <span style="--node-x:83.35%;--node-y:24.19%;--node-delay:-2.7s"></span>
        <span style="--node-x:87.70%;--node-y:36.79%;--node-delay:-1s"></span>
        <span style="--node-x:90.29%;--node-y:52.62%;--node-delay:-3.2s"></span>
      </span>
    </div>
  </div>
  <nav class="hero-metrics" aria-label="站点内容概览">{links}</nav>
</figure>
"""


def quick_index_image(image, size):
    width, height = size
    return (f'<img class="quick-index-art" src="{escape(image, quote=True)}" alt="" '
            f'width="{width}" height="{height}" loading="lazy" decoding="async">')


def quick_index_panel(title, label, entries, artwork=""):
    links = "".join(
        f'<li><a href="{escape(url, quote=True)}"><span aria-hidden="true">{number:02d}</span>{escape(text)}</a></li>'
        for number, (text, url) in enumerate(entries, 1)
    )
    heading_label = f'<span lang="en">{escape(label)}</span>' if label else ""
    return (
        f'<nav class="quick-index" aria-label="{escape(title, quote=True)}">'
        f'{artwork}'
        f'<div class="index-heading"><strong>{escape(title)}</strong>{heading_label}</div>'
        f'<ol>{links}</ol></nav>'
    )


def collection_card(kind, url, eyebrow, title, summary, tags, action, illustration, lab_url=None):
    art = f'<div class="art collection-art">{illustration}</div>' if illustration else ""
    chips = ('<div class="chips">' + "".join(f"<span>{escape(tag)}</span>" for tag in tags) + '</div>') if tags else ""
    body = (f'{art}<div class="subject-copy"><span class="number" lang="en">{escape(eyebrow)}</span>'
            f'<h3>{escape(title)}</h3><p>{escape(summary)}</p>{chips}')
    href = escape(url, quote=True)
    if lab_url:
        return (f'<article class="subject {kind}-card case-with-lab">{body}'
                f'<div class="case-actions"><a class="case-read" href="{href}" '
                f'aria-label="{action}：{escape(title, quote=True)}">{action}</a>'
                f'<a class="case-live" href="{escape(lab_url, quote=True)}">交互现场 <span aria-hidden="true">→</span></a>'
                '</div></div></article>')
    return (f'<a class="subject {kind}-card" href="{href}">{body}'
            f'<strong>{action}<span aria-hidden="true">→</span></strong></div></a>')


def collection_section(section, title, directory, text, count, cards):
    return (f'<section id="{section}" class="home-collection" aria-labelledby="{section}-title">'
            f'<div class="shelf-heading collection-heading"><h2 id="{section}-title">{title}</h2>'
            f'<a class="interactive-badge collection-link" href="{directory}/">{text} · {count} '
            f'<span aria-hidden="true">→</span></a></div>'
            f'<div class="subjects root-catalog collection-grid">{"".join(cards)}</div></section>')


def home_lab_picks(labs):
    labs_by_chapter = {lab.chapter: lab for lab in labs if lab.subject == "计算机组成原理"}
    labs_by_key = {**labs_by_chapter, **{lab.source.stem: lab for lab in labs}}
    return [(key, labs_by_key[key], *details) for key, details in HOME_LABS.items() if key in labs_by_key]


def home_nav(project_count, practice_count, lab_count, board_count, article_count):
    items = [
        ("projects", "代表项目", project_count, "个",
         '<rect x="1.5" y="4.5" width="11" height="8" rx="1.1"/><path d="M5 4.5v-2h4v2m-7.5 3h11"/>'),
        ("all-labs", "交互实验", lab_count, "项",
         '<rect x="2.5" y="2.5" width="9" height="9" rx="1.5"/>'
         '<path d="M5 1v1.5M9 1v1.5M5 11.5V13m4-1.5V13M1 5h1.5m9 4H13M4 7h1.4l1-1.6 1.2 3L8.7 7H10"/>'),
        ("cases", "实战复盘", practice_count, "篇",
         '<path d="M6 5.5 3.4 10.3m4.6-4.8 2.6 4.8"/>'
         '<circle cx="7" cy="4" r="1.5"/><circle cx="2.6" cy="11.4" r="1.4"/><circle cx="11.4" cy="11.4" r="1.4"/>'),
        ("subjects", "知识板块", board_count, "个",
         '<rect x="1.4" y="1.4" width="11.2" height="11.2" rx="1.6"/><path d="M7 1.4v11.2M1.4 7h11.2"/>'),
    ]
    if article_count:
        items.append(("product-business", "产品思考", article_count, "篇",
                         '<path d="M7 1.5 12.5 7 7 12.5 1.5 7Z M4 7h6m-3-3v6"/>'))
    links = "".join(
        f'<a href="#{section}" aria-label="{title}，{count} {unit}">'
        '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" focusable="false" '
        f'fill="none" stroke="currentColor" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round">{icon}</svg>'
        f'<span class="home-nav-label">{title}</span><span class="home-nav-count" aria-hidden="true">{count:02d}</span></a>'
        for section, title, count, unit, icon in items
    )
    return f'<nav class="home-nav" aria-label="首页栏目">{links}</nav>'


def home_collections(features, routes, featured_labs, labs, practices, labs_by_source, product_articles, product_sections):
    lab_subjects = {lab.subject for lab in labs}
    lab_entries = [(title, f"labs/#{anchor}") for subject, (anchor, title) in GALLERY_GROUPS.items()
                   if subject in lab_subjects]
    lab_cards = [quick_index_panel("实验导览", "LAB INDEX", lab_entries,
                                   quick_index_image("shared/lab-index-art.webp", (1774, 887)))]
    for index, (key, lab, name, summary, tags) in enumerate(featured_labs, 1):
        lab_cards.append(collection_card(
            "home-lab", lab.url, f"LAB {index:02d} / {name}", lab.title, summary, tags, "启动交互实验", lab_art(key)
        ))
    case_entries = [(short, f"practice/#{group}") for group, (_, short) in PRACTICE_GROUPS.items()
                    if practices[group]]
    case_cards = [quick_index_panel("实战导览", "CASE INDEX", case_entries)]
    for index, item in enumerate(features, 1):
        subject = CASE_SUBJECTS.get(item["subject"])
        eyebrow = f"CASE {index:02d}" + (f" / {subject}" if subject else "")
        illustration = case_art(index, item["diagram"]) if "diagram" in item else ""
        related = labs_by_source.get(item["path"], ())
        case_cards.append(collection_card("case", routes[item["path"]], eyebrow, item["title"],
                                          item["card_summary"], item["tags"], "阅读完整复盘",
                                          illustration, lab_url=related[0].url if related else None))
    product_section = ""
    if product_articles:
        product_links = [(section["title"], f"product-business/#{section['id']}") for section in product_sections]
        cards = [quick_index_panel("产品导览", "PRODUCT & BUSINESS", product_links,
                                   quick_index_image("shared/product-index-art.webp", (2021, 778)))]
        for path, label, summary in HOME_PRODUCT_ARTICLES:
            if path not in product_articles:
                continue
            entry, url = product_articles[path]
            image = entry.get("homeCover") or entry.get("cover")
            illustration = (f'<img src="product-business/{escape(image, quote=True)}" alt="" '
                            'loading="lazy" decoding="async">') if image else ""
            cards.append(collection_card("home-thought", url, label, entry["title"], summary, (), "阅读文章", illustration))
        product_section = collection_section("product-business", "产品与商业思考", "product-business", "全部文章",
                                             f"{len(product_articles)} 篇", cards)
    primary = ('<div class="home-collections">'
            + collection_section("all-labs", "交互式实验室", "labs", "实验目录", f"{len(labs)} 项", lab_cards)
            + collection_section("cases", "精选工程实战与排障复盘", "practice", "全部实战", f"{sum(map(len, practices.values()))} 篇", case_cards)
            + "</div>")
    return primary, product_section


def link_practice_labs(entry, section, labs, output, page):
    headings = [heading for heading in entry["headings"] if heading["level"] == 2 and heading["title"] == section]
    if len(headings) != 1:
        raise ValueError(f'实战复盘《{entry["title"]}》需要一个匹配的二级标题：{section}')

    anchor = headings[0]["id"]
    body = entry["full"]
    heading = re.search(rf'(<h2 id="{re.escape(anchor)}")>[^\n]*</h2>', body)
    if heading is None:
        raise ValueError(f'实战复盘《{entry["title"]}》缺少正文锚点：{anchor}')
    end = heading.end()
    intro = re.match(r'(?:\s*<h[3-6]\b[^>]*>[^\n]*</h[3-6]>)*\s*<p\b[^>]*>.*?</p>', body[end:], re.S)
    if intro:
        end += intro.end()

    links = []
    for lab in labs:
        href = escape(relative(output / unquote(lab.url), page.parent), quote=True)
        label = escape(f"打开交互演示：{lab.title}", quote=True)
        links.append(f'<p><a href="{href}" target="_blank" rel="noopener" aria-label="{label}">打开交互演示 ↗</a></p>')
    marker = heading.end(1)
    entry["full"] = (body[:marker] + ' class="practice-section-start"' + body[marker:end]
                     + "\n" + "\n".join(links) + body[end:])
    return anchor


def build_navigation(output, repo, templates, github, branch, data_pattern, config_pattern, labs):
    install_labs(repo, output, labs, github)
    shared = output / "shared"
    copytree(templates / "shared/project-covers", shared / "project-covers", dirs_exist_ok=True)
    for name in ("home-book-chip.webp", "about-bird.webp", "lab-index-art.webp", "case-index-map-light.webp", "case-index-map-dark.webp", "product-index-art.webp",
                 "catalog-medieval-vine.webp", "grain.webp", "draft.svg", "traces.svg", "margin.svg"):
        (shared / name).write_bytes((templates / "shared" / name).read_bytes())
    with Image.open(templates / "shared/catalog-corner.webp") as corner:
        corner.thumbnail((336, 336), Image.Resampling.LANCZOS)
        corner.save(shared / "catalog-corner-336.webp", quality=86, method=6)
    asset_paths = {}
    for name in ("reader-book.css", "reader-book.js", "reader-tools.js", "reader-tools.css", "navigation.css", "portfolio.css", "about.css", "practice-filter.js", "ornaments.css",
                 "contact.js", "contact.css"):
        data = (templates / "shared" / name).read_bytes()
        (shared / name).write_bytes(data)
        asset_paths[name] = f"{name}?v={sha256(data).hexdigest()[:12]}"

    def assets(prefix, *, reader=False):
        book = ""
        if reader:
            book = (f'<link rel="stylesheet" href="{prefix}/{asset_paths["reader-book.css"]}">'
                    f'<script defer src="{prefix}/{asset_paths["reader-book.js"]}"></script>')
        return (f'<link rel="stylesheet" href="{prefix}/{asset_paths["navigation.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["portfolio.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["reader-tools.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["contact.css"]}">'
                f'{book}<script defer src="{prefix}/{asset_paths["reader-tools.js"]}"></script>'
                f'<script defer data-repository="{escape(github, quote=True)}" '
                f'src="{prefix}/{asset_paths["contact.js"]}"></script>')

    def with_ornament(text, prefix, *, lab=False):
        kind = " lab-ornament" if lab else ""
        frame = f'<div class="page-ornament{kind}" aria-hidden="true">' + "".join(
            f'<img class="corner-{corner}" src="{prefix}/catalog-corner-336.webp" alt="" '
            'width="160" height="160" loading="lazy" decoding="async" fetchpriority="low">'
            for corner in ("top-left", "top-right", "bottom-left", "bottom-right")
        ) + '<span class="side-vine side-vine-left"></span><span class="side-vine side-vine-right"></span></div>'
        stylesheet = f'<link rel="stylesheet" href="{prefix}/{asset_paths["ornaments.css"]}">'
        text = text.replace("</head>", stylesheet + "</head>", 1)
        return re.sub(r"<body\b[^>]*>", lambda match: match[0] + "\n" + frame, text, count=1)

    by_source = defaultdict(list)
    for lab in labs:
        by_source[lab.note.relative_to(repo).as_posix()].append(lab)
        by_source[lab.source.relative_to(repo).as_posix()].append(lab)
    config = json.loads((templates / "shared/practice-archive.json").read_text(encoding="utf-8"))
    projects = json.loads((templates / "shared/project-portfolio.json").read_text(encoding="utf-8"))
    labs_by_id = {lab.source.stem: lab for lab in labs}
    note_projects, lab_projects, note_labs = project_connections(projects, config, labs_by_id, repo)
    practice_sections = {note["path"]: note["lab_section"] for group in config.values()
                         for note in group if "lab_section" in note}
    practice_routes, article_start_routes, section_routes = {}, {}, {}
    source_prefix = f"{github}/blob/{quote(branch, safe='')}/"
    index, routes, product_articles = [], {}, {}
    product_sections = []
    for page in sorted(output.rglob("index.html")):
        text = page.read_text(encoding="utf-8")
        gallery = page == output / "labs/index.html"
        if not gallery and not re.search(r'<body class="(?:reader-page|catalog-page)\b', text):
            continue
        directory = page.parent.relative_to(output).as_posix()
        base = "" if directory == "." else directory + "/"
        title = readable(re.search(r"<title>(.*?)</title>", text, re.S)[1]).split(" · ")[0]
        if directory == "product-business":
            product_config = json.loads(config_pattern.search(text)[2])
            product_sections = product_config["sections"]
        match = data_pattern.search(text)
        if match:
            entries = json.loads(match[2])
            for entry in entries:
                url = base + "#" + quote(entry["id"])
                src = entry.get("source", "")
                path = unquote(src[len(source_prefix):]) if src.startswith(source_prefix) else ""
                if path:
                    routes[path] = url
                    headings = entry.get("headings", ())
                    if headings and headings[0]["level"] == 1:
                        article_start_routes[path] = base + "#" + quote(headings[0]["id"])
                    section_routes[path] = {heading["title"]: base + "#" + quote(heading["id"]) for heading in headings}
                if path in note_projects:
                    entry["projectPanel"] = note_project_panel(relative(output, page.parent) + "/",
                                                              note_projects[path], note_labs.get(path, ()))
                related_labs = by_source.get(path, ())
                if related_labs:
                    if directory == "computer-organization" and entry["kind"] == "diagram" and len(related_labs) == 1:
                        lab = related_labs[0]
                        entry["labUrl"] = relative(output / unquote(lab.url), page.parent)
                        routes[path] = lab.url
                        # The standalone lab is indexed below. Its legacy hash redirects out of the reader.
                        continue
                    elif path in practice_sections:
                        anchor = link_practice_labs(entry, practice_sections[path], related_labs, output, page)
                        practice_routes[path] = base + "#" + quote(anchor)
                    else:
                        entry["labPanel"] = "".join(embed_lab(lab, relative(output / unquote(lab.url), page.parent))
                                                    for lab in related_labs)
                if directory == "product-business":
                    product_articles[entry["relative"]] = (entry, url)
                if entry.get("pending"):
                    continue
                body = readable(entry.get("full") or entry.get("summary") or "") or entry.get("search", "")
                examples = " ".join(str(v) for example in entry.get("examples", []) for v in example.values())
                headings = [heading["title"] for heading in entry.get("headings", ()) if heading["level"] <= 3]
                index.append(dict(title=entry["title"], subject=title, url=url, headings=headings,
                                  text=" ".join(filter(None, (entry.get("group"), body, examples)))))
            if directory == "product-business":
                article_search = {}
                for entry in entries:
                    article_search[entry["id"]] = entry.pop("search", "")
                    if not entry.get("pending"):
                        entry["bodyUrl"] = write_article_data(page.parent, entry["id"], entry.pop("full"))
                product_config["articleSearchUrl"] = write_article_data(page.parent, "search", article_search)
            payload = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
            text = text[:match.start(2)] + payload + text[match.end(2):]
            if directory == "product-business":
                payload = json.dumps(product_config, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
                text = config_pattern.sub(lambda match: match[1] + payload + match[3], text, count=1)
        else:
            index.append(dict(title=title, subject="站点导航", url=base or "./", text=title))
        prefix = relative(shared, page.parent)
        links = assets(prefix, reader='<body class="reader-page' in text)
        text = text.replace("</head>", links + "</head>", 1)
        if page != output / "index.html":
            for marker in ("PROJECTS", "COLLECTIONS", "PRODUCT", "ABOUT"):
                text = text.replace(f"<!--HOME_{marker}-->", "")
        page.write_text(with_ornament(text, prefix), encoding="utf-8", newline="\n")

    for lab in labs:
        page = output / unquote(lab.url)
        prefix = relative(shared, page.parent)
        path = lab.note.relative_to(repo).as_posix()
        if path not in routes:
            raise ValueError(f"实验室关联的笔记缺少站内路由：{path}")
        route, fragment = practice_routes.get(path, routes[path]).split("#", 1)
        reader = relative(output / unquote(route) / "index.html", page.parent)
        project_links = [("../" + project_url(project) + "index.html", "查看项目 · " + project["title"])
                         for project in lab_projects.get(lab.source.stem, ())]
        text = link_lab_note(page.read_text(encoding="utf-8"), f"{reader}#{fragment}", project_links)
        text = with_ornament(text, prefix, lab=True)
        page.write_text(text, encoding="utf-8", newline="\n")
        index.append(dict(title=lab.title, subject=lab.subject + " · 交互式实验室",
                          text=" ".join((*lab.tags, lab.summary)), url=lab.url))
    if missing := practice_sections.keys() - practice_routes.keys():
        raise ValueError(f"实战复盘缺少可定位的实验笔记：{', '.join(sorted(missing))}")
    practice_routes = routes | practice_routes
    features = json.loads((templates / "shared/featured.json").read_text(encoding="utf-8"))
    practices = collect_practices(repo, config, features, practice_routes, source_prefix, by_source)
    archive = output / "practice"
    archive.mkdir(exist_ok=True)
    (archive / "index.html").write_text(
        with_ornament(practice_page(practices, assets("../shared"), asset_paths["practice-filter.js"]), "../shared"),
        encoding="utf-8", newline="\n"
    )
    practice_count = sum(map(len, practices.values()))
    index.append(dict(title="全部工程实战", subject="站点导航", url="practice/",
                      text="换热站项目、后端服务与数据库、AI 工程、基础设施部署手册与排障复盘"))
    home = output / "index.html"
    markup = home.read_text(encoding="utf-8")
    board_count = len(re.findall(r'<a class="subject\b', markup))
    featured_labs = home_lab_picks(labs)
    index.extend(build_project_pages(output, repo, projects, routes | article_start_routes, section_routes, practices,
                                     labs_by_id, assets("../../shared"),
                                     lambda page: with_ornament(page, "../../shared"), github))
    collections, product = home_collections(features, routes | article_start_routes, featured_labs, labs,
                                            practices, by_source, product_articles, product_sections)
    markup = markup.replace("<!--HOME_NAV-->", home_nav(len(projects), practice_count, len(labs), board_count, len(product_articles)))
    markup = markup.replace("<!--HOME_HERO_ART-->", home_hero_art(len(product_articles), len(labs), practice_count, board_count))
    markup = markup.replace("<!--HOME_PROJECTS-->", home_projects(projects))
    markup = markup.replace("<!--HOME_COLLECTIONS-->", collections).replace("<!--HOME_PRODUCT-->", product)
    audit_note = "云原生/运维与服务部署/学生选课系统/技术决策与工程实践.md"
    audit_url = section_routes[audit_note]["2.2 学籍变更与审计回滚"]
    about = (templates / "home-about.html").read_text(encoding="utf-8")
    markup = markup.replace("<!--HOME_ABOUT-->", about.replace("<!--ABOUT_AUDIT_URL-->", escape(audit_url, quote=True)))
    markup = markup.replace("</head>", f'<link rel="stylesheet" href="shared/{asset_paths["about.css"]}"></head>', 1)
    home.write_text(markup, encoding="utf-8", newline="\n")
    search_data = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    (shared / "search-index.json").write_text(search_data, encoding="utf-8")
    (shared / "search-index.js").write_text(f"window.learningNotesSearchRecords={search_data};\n", encoding="utf-8")
    print(f"Indexed {len(index)} routes, {practice_count} practices ({len(features)} featured), and {len(labs)} labs.")
