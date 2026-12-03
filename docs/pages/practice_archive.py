"""Select and render repository notes for the engineering practice directory."""
from hashlib import sha256
from html import escape
import re
from urllib.parse import quote


GROUPS = {
    "troubleshooting": "排障与回归",
    "deployment": "项目部署与运维",
    "database": "数据库设计与验证",
    "engineering": "工程实战与集成",
}


def collect_practices(repo, config, features, routes, source_prefix):
    candidates = {}
    for folder, group in config["folders"].items():
        for path in sorted((repo / folder).rglob("*.md")):
            candidates[path.relative_to(repo).as_posix()] = group
    candidates.update(config["notes"])

    featured = {item["path"]: (position, item) for position, item in enumerate(features)}
    # Prefer the site's canonical reader when two source copies have the same body.
    paths = sorted(candidates, key=lambda path: (
        path not in routes, featured.get(path, (len(features),))[0], path.casefold()
    ))
    excluded = set(config["exclude"])
    seen, included = set(), set()
    sections = {group: [] for group in GROUPS}

    for name in paths:
        if name in excluded:
            continue
        path = repo / name
        text = path.read_text(encoding="utf-8-sig").strip()
        digest = sha256(text.encode()).digest()
        if not text or digest in seen:
            continue
        seen.add(digest)
        included.add(name)
        feature = featured[name][1] if name in featured else {}
        heading = re.search(r"(?m)^# +(.+)$", text)
        title = (feature.get("title") or config["titles"].get(name)
                 or (heading[1].strip() if heading else path.stem))
        parts = path.relative_to(repo).parts
        location = " · ".join(dict.fromkeys((parts[0], parts[-2]))) if len(parts) > 1 else ""
        href = "../" + routes[name] if name in routes else source_prefix + quote(name)
        sections[candidates[name]].append(dict(title=title, href=href, location=location,
                                              summary=feature.get("summary", "")))
    if missing := featured.keys() - included:
        raise ValueError(f"首页精选缺少实战归档条目：{', '.join(sorted(missing))}")
    return sections


def practice_page(sections, assets):
    count = sum(map(len, sections.values()))
    links, groups = [], []
    for group, entries in sections.items():
        if not entries:
            continue
        title = GROUPS[group]
        links.append(f'<a href="#{group}">{title} <span>{len(entries)}</span></a>')
        cards = []
        for item in entries:
            summary = f'<p class="lab-summary">{escape(item["summary"])}</p>' if item["summary"] else ""
            cards.append(f'<a class="lab-card" href="{escape(item["href"])}">'
                         f'<span class="practice-location">{escape(item["location"])}</span>'
                         f'<h3>{escape(item["title"])}</h3>{summary}</a>')
        groups.append(f'<section class="lab-group" aria-labelledby="{group}"><h2 id="{group}">'
                      f'{title}</h2><div class="lab-grid">{"".join(cards)}</div></section>')
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>全部工程实战 · 学习笔记</title>
  <link rel="icon" href="../favicon.png" type="image/png">
  <link rel="stylesheet" href="../shared/design-system.css">
  <link rel="stylesheet" href="../shared/labs.css">
  <script src="../shared/theme.js"></script>
  {assets}
</head>
<body class="practice-index">
  <div class="lab-layout">
    <header class="lab-nav">
      <strong><a href="../">学习笔记</a></strong>
      <nav class="actions" aria-label="全站导航">
        <a href="../#cases">首页精选</a>
        <button type="button" class="catalog-theme">切换主题</button>
      </nav>
    </header>
    <main>
      <div class="lab-hero">
        <h1>全部工程实战</h1>
        <p>{count} 篇笔记，按排障、部署、数据库和工程集成查阅。</p>
      </div>
      <nav class="practice-groups" aria-label="归档分类">{"".join(links)}</nav>
      {"".join(groups)}
    </main>
  </div>
</body>
</html>
"""
