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


def home_collections(features, routes, labs, practice_count):
    cards = []
    for item in features:
        url = routes[item["path"]]
        tags = "".join(f"<li>{escape(tag)}</li>" for tag in item["tags"])
        cards.append(f'<a class="case-card" href="{escape(url)}">'
                     f'<h3>{escape(item["title"])}</h3><p>{escape(item["summary"])}</p>'
                     f'<ul class="case-tags" aria-label="技术栈">{tags}</ul>'
                     '<span class="case-cta">阅读完整复盘 <span aria-hidden="true">→</span></span></a>')
    lab_cards = []
    for lab in labs:
        chapter = f"第 {lab.chapter} 章" if lab.chapter and lab.subject == "计算机组成原理" else lab.subject
        lab_cards.append(f'<li><a class="home-lab-card" href="{escape(lab.url)}">'
                         f'<div class="home-lab-heading"><h3>{escape(lab.title)}</h3>'
                         f'<span>{escape(chapter)}</span></div>'
                         f'<p>{escape(lab.summary)}</p></a></li>')
    return ('<div class="home-collections"><section id="cases" class="case-collection" aria-labelledby="cases-title">'
            '<div class="case-heading"><h2 id="cases-title">精选工程实战与排障复盘</h2>'
            f'<a class="interactive-badge practice-link" href="practice/">全部实战 · {practice_count} 篇 '
            '<span aria-hidden="true">→</span></a></div>'
            '<div class="case-grid">' + ''.join(cards) + '</div></section>'
            '<section id="all-labs" class="lab-collection" aria-labelledby="labs-title"><div class="labs-heading">'
            '<h2 id="labs-title">交互式实验室</h2>'
            f'<a class="interactive-badge" href="labs/">实验目录 · {len(labs)} 项</a></div>'
            '<ul class="home-lab-grid">' + ''.join(lab_cards) + '</ul></section></div>')


def build_navigation(output, repo, templates, github, branch, data_pattern, labs):
    install_labs(repo, output, labs)
    shared = output / "shared"
    asset_paths = {}
    for name in ("reader-tools.js", "reader-tools.css", "navigation.css"):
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
    (archive / "index.html").write_text(practice_page(practices, assets("../shared")), encoding="utf-8", newline="\n")
    practice_count = sum(map(len, practices.values()))
    index.append(dict(title="全部工程实战", subject="站点导航", url="practice/",
                      text="排障复盘、项目部署、数据库设计与工程实战归档"))
    home = output / "index.html"
    markup = home.read_text(encoding="utf-8")
    markup = markup.replace("<!--HOME_COLLECTIONS-->", home_collections(features, routes, labs, practice_count))
    home.write_text(markup, encoding="utf-8", newline="\n")
    (shared / "search-index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
    print(f"Indexed {len(index)} routes, {practice_count} practices ({len(features)} featured), and {len(labs)} labs.")
