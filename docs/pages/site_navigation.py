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
from interactive_labs import embed_lab, install_labs
from practice_archive import collect_practices, practice_page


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
    7: ("CPU DESIGN", "逐拍追踪 CPU 数据通路，辨认流水线前递、停顿和关键路径。", ("五级流水线", "冒险与前递", "关键路径")),
    8: ("MEMORY & I/O", "沿信号线跟踪 TLB、页表和两级 Cache，再观察缺失回填。", ("Cache", "地址翻译", "AMAT")),
    1: ("DIGITAL LOGIC", "点动 CMOS 门的输入，沿上拉和下拉网络观察输出。", ("CMOS", "位级补码", "溢出判定")),
    2: ("COMBINATIONAL LOGIC", "圈选卡诺图，联动门电路和波形，观察一致项消除毛刺。", ("卡诺图", "竞争冒险", "一致项")),
    3: ("SEQUENTIAL LOGIC", "用上升沿驱动状态机，并与时钟波形的采样点对照。", ("触发器", "Moore / Mealy", "时序约束")),
    5: ("DIGITAL MODULES", "比较三种进位结构，观察多体交叉编址怎样重叠访存。", ("RCA / CLA", "前缀树", "多体交叉")),
    6: ("MIPS ARCHITECTURE", "拆解 MIPS 指令，逐步追踪分支跳转、函数调用和栈帧变化。", ("MIPS 指令", "分支跳转", "栈帧")),
}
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


def collection_card(kind, url, eyebrow, title, summary, tags, action, illustration):
    art = f'<div class="art collection-art">{illustration}</div>' if illustration else ""
    chips = "".join(f"<span>{escape(tag)}</span>" for tag in tags)
    return (f'<a class="subject {kind}-card" href="{escape(url, quote=True)}">{art}'
            f'<div class="subject-copy"><span class="number" lang="en">{escape(eyebrow)}</span>'
            f'<h3>{escape(title)}</h3><p>{escape(summary)}</p><div class="chips">{chips}</div>'
            f'<strong>{action}<span aria-hidden="true">→</span></strong></div></a>')


def collection_section(section, title, directory, text, count, cards):
    return (f'<section id="{section}" class="home-collection" aria-labelledby="{section}-title">'
            f'<div class="shelf-heading collection-heading"><h2 id="{section}-title">{title}</h2>'
            f'<a class="interactive-badge collection-link" href="{directory}/">{text} · {count} '
            f'<span aria-hidden="true">→</span></a></div>'
            f'<div class="subjects root-catalog collection-grid">{"".join(cards)}</div></section>')


def home_collections(features, routes, labs, practice_count):
    labs_by_chapter = {lab.chapter: lab for lab in labs if lab.subject == "计算机组成原理"}
    lab_entries = [(chapter, lab.title, lab.url) for chapter, lab in sorted(labs_by_chapter.items())]
    lab_cards = [quick_index_panel("实验速查", "LAB INDEX", lab_entries,
                                   quick_index_image("shared/lab-index-art.webp", (1774, 887)))]
    for chapter, (name, summary, tags) in HOME_LABS.items():
        lab = labs_by_chapter.get(chapter)
        if lab:
            lab_cards.append(collection_card("home-lab", lab.url, f"LAB {chapter:02d} / {name}", lab.title,
                                             summary, tags, "启动交互实验", lab_art(chapter)))
    case_entries = [
        (index, item.get("index_title", item["title"]), routes[item["path"]])
        for index, item in enumerate(features, 1)
    ]
    case_cards = [quick_index_panel("实战速查", "CASE INDEX", case_entries)]
    for index, item in enumerate(features, 1):
        subject = CASE_SUBJECTS.get(item["subject"])
        eyebrow = f"CASE {index:02d}" + (f" / {subject}" if subject else "")
        illustration = case_art(index, item["diagram"]) if "diagram" in item else ""
        case_cards.append(collection_card("case", routes[item["path"]], eyebrow, item["title"],
                                          item.get("card_summary", item["summary"]), item["tags"], "阅读完整复盘", illustration))
    return ('<div class="home-collections">'
            + collection_section("cases", "精选工程实战与排障复盘", "practice", "全部实战", f"{practice_count} 篇", case_cards)
            + collection_section("all-labs", "交互式实验室", "labs", "实验目录", f"{len(labs)} 项", lab_cards)
            + "</div>")


def build_navigation(output, repo, templates, github, branch, data_pattern, labs):
    install_labs(repo, output, labs)
    shared = output / "shared"
    for name in ("lab-index-art.webp", "case-index-map-light.webp", "case-index-map-dark.webp"):
        (shared / name).write_bytes((templates / "shared" / name).read_bytes())
    asset_paths = {}
    for name in ("reader-tools.js", "reader-tools.css", "navigation.css", "practice-filter.js"):
        data = (templates / "shared" / name).read_bytes()
        (shared / name).write_bytes(data)
        asset_paths[name] = f"{name}?v={sha256(data).hexdigest()[:12]}"

    def assets(prefix):
        return (f'<link rel="stylesheet" href="{prefix}/{asset_paths["navigation.css"]}">'
                f'<link rel="stylesheet" href="{prefix}/{asset_paths["reader-tools.css"]}">'
                f'<script defer src="{prefix}/{asset_paths["reader-tools.js"]}"></script>')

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
        page.write_text(text, encoding="utf-8", newline="\n")

    for lab in labs:
        index.append(dict(title=lab.title, subject=lab.subject + " · 交互式实验室",
                          text=" ".join((*lab.tags, lab.summary)), url=lab.url))
    for path in (lab.note.relative_to(repo).as_posix() for lab in labs):
        if path not in routes:
            raise ValueError(f"实验室关联的笔记缺少站内路由：{path}")
    features = json.loads((templates / "shared/featured.json").read_text(encoding="utf-8"))
    config = json.loads((templates / "shared/practice-archive.json").read_text(encoding="utf-8"))
    practices = collect_practices(repo, config, features, routes, source_prefix)
    archive = output / "practice"
    archive.mkdir(exist_ok=True)
    (archive / "index.html").write_text(
        practice_page(practices, assets("../shared"), asset_paths["practice-filter.js"]), encoding="utf-8", newline="\n"
    )
    practice_count = sum(map(len, practices.values()))
    index.append(dict(title="全部工程实战", subject="站点导航", url="practice/",
                      text="换热站项目、后端服务与数据库、AI 工程、基础设施部署手册与排障复盘"))
    home = output / "index.html"
    markup = home.read_text(encoding="utf-8")
    board_count = len(re.findall(r'<a class="subject\b', markup))
    markup = markup.replace("<!--HOME_HERO_INDEX-->", home_hero_index(board_count, practice_count, labs, routes))
    markup = markup.replace("<!--HOME_COLLECTIONS-->", home_collections(features, routes, labs, practice_count))
    home.write_text(markup, encoding="utf-8", newline="\n")
    (shared / "search-index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
    print(f"Indexed {len(index)} routes, {practice_count} practices ({len(features)} featured), and {len(labs)} labs.")
