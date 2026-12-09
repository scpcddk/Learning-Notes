"""Build the site-wide index and navigation from the routes shipped to Pages."""
from collections import defaultdict
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, unquote

from card_art import case_art, hero_topology, lab_art
from interactive_labs import GALLERY_GROUPS, embed_lab, install_labs
from practice_archive import GROUPS as PRACTICE_GROUPS, collect_practices, practice_page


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


HOME_LABS = {
    "llm_stream_recovery": ("STREAMING RECOVERY", "逐帧核对屏幕缓冲与已提交历史，观察 SSE 断流回滚和 429 退避重试。", ("SSE", "历史回滚", "Retry-After")),
    "mysql_mvcc_concurrency": ("MYSQL CONCURRENCY", "对比 RC 与 RR 的读取结果，跟踪 Undo 版本链、行锁移交和死锁回滚。", ("MVCC", "Undo Log", "行锁与死锁")),
    "nginx_502_troubleshooting": ("NGINX TROUBLESHOOTING", "跟踪 502 请求折返，逐层核对 8080 监听、容器网络和 Worker 配置。", ("Nginx 502", "Docker Bridge", "配置重载")),
    7: ("CPU DESIGN", "逐拍追踪 CPU 数据通路，辨认流水线前递、停顿和关键路径。", ("五级流水线", "冒险与前递", "关键路径")),
    8: ("MEMORY & I/O", "沿信号线跟踪 TLB、页表和两级 Cache，再观察缺失回填。", ("Cache", "地址翻译", "AMAT")),
    5: ("DIGITAL MODULES", "比较三种进位结构，观察多体交叉编址怎样重叠访存。", ("RCA / CLA", "前缀树", "多体交叉")),
    "review_planner_simulation": ("REVIEW SETTLEMENT", "回放原判、回看和人工改判三条路径，核对排期变化与备份回滚。", ("AI 改判", "复习排期", "备份回滚")),
}
HOME_LAB_PREFIX = {"AI": "AI LAB", "数据库工程": "DB LAB", "云原生": "OPS LAB"}
CASE_SUBJECTS = {"云原生": "CLOUD NATIVE", "编程语言": "BACKEND", "数据库": "DATABASE", "AI": "AI ENGINEERING"}
HERO_CASES = (
    ("云原生/运维与服务部署/换热站项目/云平台部署与运维踩坑手册.md",
     "换热站物联网全栈与 Nginx 排障闭环", "全栈实战"),
    ("软件工程与计算机基础/软件测试/软件测试实践记录/MySQL 测试实践.md",
     "选课系统 MySQL 约束与事务回滚验收", "数据库工程"),
)


def home_hero_index(board_count, practice_count, labs, routes):
    counts = (
        ("#subjects", board_count, "知识板块", "DOMAINS"),
        ("#all-labs", len(labs), "交互实验室", "SIMULATORS"),
        ("#cases", practice_count, "工程实战", "CASE STUDIES"),
    )
    statistics = "".join(
        f'<a href="{href}"><strong>{count:02d}</strong><span>{title}</span><small lang="en">{label}</small></a>'
        for href, count, title, label in counts
    )
    cpu_lab = next((lab for lab in labs if lab.subject == "计算机组成原理" and lab.chapter == 7), None)
    picks = [(cpu_lab.url + "?tab=pipeline", "CPU 五级流水线与冒险动态仿真", "第 7 章 SVG")] if cpu_lab else []
    picks.extend((routes[source], title, badge) for source, title, badge in HERO_CASES if source in routes)
    shortcuts = "".join(
        f'<li><a href="{escape(href, quote=True)}"><span>{escape(title)}</span>'
        f'<small>{escape(badge)}</small><span class="hero-index-arrow" aria-hidden="true">→</span></a></li>'
        for href, title, badge in picks
    )
    tags = "".join(f"<li>{label}</li>" for label in (
        "Computer Organization", "Spring Boot", "MySQL", "Docker / Nginx", "LLM / SSE",
    ))
    return (
        '<aside class="hero-index" aria-label="知识图谱索引"><div class="hero-index-content">'
        f'<div class="hero-index-diagram">{hero_topology()}</div>'
        f'<nav class="hero-index-counts" aria-label="首页栏目统计">{statistics}</nav>'
        f'<nav class="hero-index-shortcuts" aria-label="精选代表作"><ul>{shortcuts}</ul></nav>'
        f'<ul class="hero-index-tags" lang="en" aria-label="核心技术">{tags}</ul>'
        '<div class="hero-index-colophon" lang="en"><span>CONTINUOUSLY UPDATED · 2026</span>'
        '<span>GITHUB PAGES ARCHIVE</span></div></div></aside>'
    )


def quick_index_image(image, size):
    width, height = size
    return (f'<img class="quick-index-art" src="{escape(image, quote=True)}" alt="" '
            f'width="{width}" height="{height}" loading="lazy" decoding="async">')


def quick_index_panel(title, label, entries, artwork=""):
    links = "".join(
        f'<li><a href="{escape(url, quote=True)}"><span aria-hidden="true">{number:02d}</span>{escape(text)}</a></li>'
        for number, text, url in entries
    )
    return (
        f'<nav class="quick-index" aria-label="{escape(title, quote=True)}">'
        f'{artwork}'
        f'<div class="index-heading"><strong>{escape(title)}</strong><span lang="en">{escape(label)}</span></div>'
        f'<ol>{links}</ol></nav>'
    )


def collection_card(kind, url, eyebrow, title, summary, tags, action, illustration, lab_url=None):
    art = f'<div class="art collection-art">{illustration}</div>' if illustration else ""
    chips = "".join(f"<span>{escape(tag)}</span>" for tag in tags)
    body = (f'{art}<div class="subject-copy"><span class="number" lang="en">{escape(eyebrow)}</span>'
            f'<h3>{escape(title)}</h3><p>{escape(summary)}</p><div class="chips">{chips}</div>')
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


def home_nav(practice_count, featured_lab_count, board_count):
    items = (
        ("cases", "实战复盘", practice_count, "篇",
         '<path d="M6 5.5 3.4 10.3m4.6-4.8 2.6 4.8"/>'
         '<circle cx="7" cy="4" r="1.5"/><circle cx="2.6" cy="11.4" r="1.4"/><circle cx="11.4" cy="11.4" r="1.4"/>'),
        ("all-labs", "交互实验室", featured_lab_count, "项精选",
         '<rect x="2.5" y="2.5" width="9" height="9" rx="1.5"/>'
         '<path d="M5 1v1.5M9 1v1.5M5 11.5V13m4-1.5V13M1 5h1.5m9 4H13M4 7h1.4l1-1.6 1.2 3L8.7 7H10"/>'),
        ("subjects", "知识板块", board_count, "个",
         '<rect x="1.4" y="1.4" width="11.2" height="11.2" rx="1.6"/><path d="M7 1.4v11.2M1.4 7h11.2"/>'),
    )
    links = "".join(
        f'<a href="#{section}" aria-label="{title}，{count} {unit}">'
        '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" focusable="false" '
        f'fill="none" stroke="currentColor" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round">{icon}</svg>'
        f'<span class="home-nav-label">{title}</span><span class="home-nav-count" aria-hidden="true">{count:02d}</span></a>'
        for section, title, count, unit, icon in items
    )
    return f'<nav class="home-nav" aria-label="首页栏目">{links}</nav>'


def home_collections(features, routes, featured_labs, labs, practices, labs_by_source):
    subjects = {lab.subject for lab in labs}
    lab_groups = [(title, f"labs/index.html#{anchor}")
                  for subject, (anchor, title) in GALLERY_GROUPS.items() if subject in subjects]
    lab_entries = [(index, title, href) for index, (title, href) in enumerate(lab_groups, 1)]
    lab_cards = [quick_index_panel("实验分类", "LAB INDEX", lab_entries,
                                   quick_index_image("shared/lab-index-art.webp", (1774, 887)))]
    for key, lab, name, summary, tags in featured_labs:
        prefix = f"LAB {lab.chapter:02d}" if lab.chapter else HOME_LAB_PREFIX.get(lab.subject, "LAB")
        lab_cards.append(collection_card(
            "home-lab", lab.url, f"{prefix} / {name}", lab.title, summary, tags, "启动交互实验", lab_art(key)
        ))
    case_groups = [(group, PRACTICE_GROUPS[group][1]) for group, entries in practices.items() if entries]
    case_entries = [(index, title, f"practice/index.html#{group}")
                    for index, (group, title) in enumerate(case_groups, 1)]
    case_cards = [quick_index_panel("实战分类", "CASE INDEX", case_entries)]
    for index, item in enumerate(features, 1):
        subject = CASE_SUBJECTS.get(item["subject"])
        eyebrow = f"CASE {index:02d}" + (f" / {subject}" if subject else "")
        illustration = case_art(index, item["diagram"]) if "diagram" in item else ""
        related = labs_by_source.get(item["path"], ())
        case_cards.append(collection_card("case", routes[item["path"]], eyebrow, item["title"],
                                          item.get("card_summary", item["summary"]), item["tags"], "阅读完整复盘",
                                          illustration, lab_url=related[0].url if related else None))
    return ('<div class="home-collections">'
            + collection_section("cases", "精选工程实战与排障复盘", "practice", "全部实战", f"{sum(map(len, practices.values()))} 篇", case_cards)
            + collection_section("all-labs", "交互式实验室", "labs", "实验目录", f"{len(labs)} 项", lab_cards)
            + "</div>")


def build_navigation(output, repo, templates, github, branch, data_pattern, labs):
    install_labs(repo, output, labs, github)
    shared = output / "shared"
    for name in ("lab-index-art.webp", "case-index-map-light.webp", "case-index-map-dark.webp",
                 "catalog-corner.webp", "catalog-medieval-vine.webp"):
        (shared / name).write_bytes((templates / "shared" / name).read_bytes())
    asset_paths = {}
    for name in ("reader-tools.js", "reader-tools.css", "navigation.css", "practice-filter.js", "ornaments.css",
                 "contact.js", "contact.css"):
        data = (templates / "shared" / name).read_bytes()
        (shared / name).write_bytes(data)
        asset_paths[name] = f"{name}?v={sha256(data).hexdigest()[:12]}"

    def assets(prefix):
        return (f'<link rel="stylesheet" href="{prefix}/{asset_paths["navigation.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["reader-tools.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["contact.css"]}">'
                f'<script defer src="{prefix}/{asset_paths["reader-tools.js"]}"></script>'
                f'<script defer data-repository="{escape(github, quote=True)}" '
                f'src="{prefix}/{asset_paths["contact.js"]}"></script>')

    def with_ornament(text, prefix, *, lab=False):
        kind = " lab-ornament" if lab else ""
        frame = f'<div class="page-ornament{kind}" aria-hidden="true">' + "".join(
            f'<img class="corner-{corner}" src="{prefix}/catalog-corner.webp" alt="" '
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
    source_prefix = f"{github}/blob/{quote(branch, safe='')}/"
    index, routes = [], {}
    for page in sorted(output.rglob("index.html")):
        text = page.read_text(encoding="utf-8")
        gallery = page == output / "labs/index.html"
        if not gallery and not re.search(r'<body class="(?:reader-page|catalog-page)\b', text):
            continue
        directory = page.parent.relative_to(output).as_posix()
        base = "" if directory == "." else directory + "/"
        title = readable(re.search(r"<title>(.*?)</title>", text, re.S)[1]).split(" · ")[0]
        match = data_pattern.search(text)
        if match:
            entries = json.loads(match[2])
            for entry in entries:
                url = base + "#" + quote(entry["id"])
                src = entry.get("source", "")
                path = unquote(src[len(source_prefix):]) if src.startswith(source_prefix) else ""
                if path:
                    routes[path] = url
                if path in by_source:
                    entry["labPanel"] = "".join(embed_lab(lab, relative(output / unquote(lab.url), page.parent))
                                                for lab in by_source[path])
                if entry.get("pending"):
                    continue
                body = readable(entry.get("full") or entry.get("summary") or "") or entry.get("search", "")
                examples = " ".join(str(v) for example in entry.get("examples", []) for v in example.values())
                index.append(dict(title=entry["title"], subject=title, url=url,
                                  text=" ".join(filter(None, (entry.get("group"), body, examples)))))
            payload = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
            text = text[:match.start(2)] + payload + text[match.end(2):]
        else:
            index.append(dict(title=title, subject="站点导航", url=base or "./", text=title))
        prefix = relative(shared, page.parent)
        text = text.replace("</head>", assets(prefix) + "</head>", 1)
        if page != output / "index.html":
            text = text.replace("<!--HOME_COLLECTIONS-->", "")
        page.write_text(with_ornament(text, prefix), encoding="utf-8", newline="\n")

    for lab in labs:
        page = output / unquote(lab.url)
        prefix = relative(shared, page.parent)
        text = with_ornament(page.read_text(encoding="utf-8"), prefix, lab=True)
        page.write_text(text, encoding="utf-8", newline="\n")
        index.append(dict(title=lab.title, subject=lab.subject + " · 交互式实验室",
                          text=" ".join((*lab.tags, lab.summary)), url=lab.url))
    for path in (lab.note.relative_to(repo).as_posix() for lab in labs):
        if path not in routes:
            raise ValueError(f"实验室关联的笔记缺少站内路由：{path}")
    features = json.loads((templates / "shared/featured.json").read_text(encoding="utf-8"))
    config = json.loads((templates / "shared/practice-archive.json").read_text(encoding="utf-8"))
    practices = collect_practices(repo, config, features, routes, source_prefix, by_source)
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
    markup = markup.replace("<!--HOME_NAV-->", home_nav(practice_count, len(featured_labs), board_count))
    markup = markup.replace("<!--HOME_HERO_INDEX-->", home_hero_index(board_count, practice_count, labs, routes))
    markup = markup.replace("<!--HOME_COLLECTIONS-->",
                            home_collections(features, routes, featured_labs, labs, practices, by_source))
    home.write_text(markup, encoding="utf-8", newline="\n")
    search_data = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    (shared / "search-index.json").write_text(search_data, encoding="utf-8")
    (shared / "search-index.js").write_text(f"window.learningNotesSearchRecords={search_data};\n", encoding="utf-8")
    print(f"Indexed {len(index)} routes, {practice_count} practices ({len(features)} featured), and {len(labs)} labs.")
