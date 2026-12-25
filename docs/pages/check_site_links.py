"""Check static Pages destinations, client-side note anchors and indexed URLs."""
import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        key = "href" if tag in ("a", "link") else "src" if tag in ("script", "img", "iframe", "source") else None
        if key and attrs.get(key):
            self.links.add(attrs[key])


def record_ids(data, ids):
    if isinstance(data, list):
        for value in data:
            record_ids(value, ids)
    elif isinstance(data, dict):
        if isinstance(data.get("id"), str):
            ids.add(data["id"])
        for child in data.values():
            if isinstance(child, (list, dict)):
                record_ids(child, ids)


def check(site, repo, repository, branch):
    site = site.resolve()
    documents = {}
    for page in site.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        doc = documents[page] = Document()
        doc.feed(text)
        for name, payload in re.findall(r'<script type="application/json" id="([\w-]+)">(.*?)</script>', text, re.S):
            data = json.loads(payload)
            record_ids(data, doc.ids)
            if name == "language-data" and isinstance(data, dict):
                doc.links.update(data[k] for k in ("articleSearchUrl", "mathScript", "mermaidScript") if data.get(k))
            if name == "chapter-data":
                doc.ids.add("overview")
                for entry in data:
                    for field in ("full", "summary", "labPanel", "projectPanel"):
                        doc.feed(entry.get(field, ""))
                    if body_url := entry.get("bodyUrl"):
                        doc.links.add(body_url)
                        body_file = (page.parent / unquote(body_url)).resolve()
                        if body_file.is_relative_to(site) and body_file.is_file():
                            raw = body_file.read_text(encoding="utf-8")
                            body_html = json.loads(raw.removeprefix("document.currentScript.articleData=").removesuffix(";\n"))
                            doc.feed(body_html)
                    doc.links.update(entry[k] for k in ("pdf", "embed", "download", "source") if entry.get(k))
    home = site / "index.html"
    index = json.loads((site / "shared/search-index.json").read_text(encoding="utf-8"))
    documents[home].links.update(record["url"] for record in index)
    errors = defaultdict(list)
    count = 0
    for page, doc in documents.items():
        for url in sorted(doc.links):
            ref = urlsplit(url)
            if ref.netloc or ref.scheme:
                own = re.match(rf"^/{re.escape(repository)}/(?:tree|blob)/{re.escape(quote(branch, safe=''))}/(.+)$", ref.path)
                if ref.hostname == "github.com" and own and not (repo / unquote(own[1])).exists():
                    errors[page].append(unquote(url))
                continue
            count += 1
            target = (page.parent / unquote(ref.path)).resolve() if ref.path else page
            if target.is_dir():
                target = target / "index.html"
            if not target.is_relative_to(site) or not target.is_file():
                errors[page].append(url)
            elif ref.fragment and target in documents and unquote(ref.fragment) not in documents[target].ids:
                errors[page].append(url)
    if errors:
        for page, urls in errors.items():
            for url in urls:
                print(f"{page.relative_to(site)}: {url}")
        raise SystemExit(f"{sum(map(len, errors.values()))} broken links")
    total_bytes = 0
    oversized = []
    warnings = []
    for artifact in site.rglob("*"):
        if not artifact.is_file():
            continue
        size = artifact.stat().st_size
        total_bytes += size
        rel = artifact.relative_to(site).as_posix()
        if size >= 98 * 1024 * 1024:
            oversized.append(f"{rel} ({size / 1048576:.1f} MiB)")
        elif size >= 50 * 1024 * 1024:
            warnings.append(f"{rel} ({size / 1048576:.1f} MiB)")
    if warnings:
        print("WARN large site files (>50 MiB): " + ", ".join(warnings))
    if oversized or total_bytes >= 980 * 1024 * 1024:
        raise SystemExit(
            f"Site size limit exceeded: total={total_bytes / 1048576:.1f} MiB, oversized={oversized}"
        )
    print(f"OK: {len(documents)} HTML files, {count} internal targets, {len(index)} indexed routes, "
          f"total {total_bytes / 1048576:.1f} MiB.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", "scpcddk/Learning-Notes"))
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    check(args.site, Path(__file__).resolve().parents[2], args.repository, args.branch)
