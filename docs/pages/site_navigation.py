"""Build the site-wide index and navigation from the routes shipped to Pages."""
from collections import defaultdict
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import quote, unquote

from interactive_labs import embed_lab, install_labs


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


def home_collections(features, routes, labs):
    cards = []
    for item in features:
        url = routes[item["path"]]
        cards.append(f'<a class="case-card" href="{escape(url)}"><small>{escape(item["subject"])}</small>'
                     f'<h3>{escape(item["title"])}</h3><p>{escape(item["summary"])}</p></a>')
    links = ''.join(f'<a href="{lab.url}">{escape(lab.title)}</a>' for lab in labs)
    return ('<section class="case-collection" aria-labelledby="cases"><h2 id="cases">精选工程实战与排障复盘</h2>'
            '<div class="case-grid">' + ''.join(cards) + '</div></section>'
            '<section class="lab-collection" aria-labelledby="all-labs"><div><h2 id="all-labs">'
            '<a href="labs/">交互式实验室</a></h2><span class="interactive-badge">可交互演示</span></div>'
            '<nav aria-label="章节实验">' + links + '</nav></section>')


def build_navigation(output, repo, templates, github, branch, data_pattern, labs):
    install_labs(repo, output, labs)
    shared = output / "shared"
    for name in ("reader-tools.js", "reader-tools.css", "navigation.css"):
        shutil.copyfile(templates / "shared" / name, shared / name)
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
        assets = (f'<link rel="stylesheet" href="{prefix}/navigation.css">'
                  f'<link rel="stylesheet" href="{prefix}/reader-tools.css">'
                  f'<script defer src="{prefix}/reader-tools.js"></script>')
        text = text.replace("</head>", assets + "</head>", 1)
        if page != output / "index.html":
            text = text.replace("<!--HOME_COLLECTIONS-->", "")
        page.write_text(text, encoding="utf-8", newline="\n")

    for lab in labs:
        index.append(dict(title=lab.title, subject=lab.subject + " · 交互式实验室",
                          text=" ".join(lab.tags), url=lab.url))
    for path in (lab.note.relative_to(repo).as_posix() for lab in labs):
        if path not in routes:
            raise ValueError(f"实验室关联的笔记缺少站内路由：{path}")
    features = json.loads((templates / "shared/featured.json").read_text(encoding="utf-8"))
    home = output / "index.html"
    markup = home.read_text(encoding="utf-8")
    markup = markup.replace("<!--HOME_COLLECTIONS-->", home_collections(features, routes, labs))
    home.write_text(markup, encoding="utf-8", newline="\n")
    (shared / "search-index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
    print(f"Indexed {len(index)} reading and navigation routes, {len(features)} case studies and {len(labs)} labs.")
