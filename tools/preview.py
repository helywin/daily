"""Turn a Jekyll build into a folder that also works from a file: URL."""

import base64
import json
import os
import re
from pathlib import Path
from shutil import copy2
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "_site"
OUTPUT = ROOT / "preview"
LINK = re.compile(r'((?:href|src|action)="|content="0; url=)(/(?!/)[^"]*)"')


def relative(url, page):
    parts = urlsplit(url)
    target = BUILD / parts.path.lstrip("/")
    if parts.path.endswith("/"):
        target /= "index.html"
    ref = Path(os.path.relpath(target, page.parent)).as_posix()
    return parts._replace(path=ref).geturl()


def export():
    if not (BUILD / "index.html").exists():
        raise SystemExit("请先运行 bundle exec jekyll build。")
    pages = sorted(BUILD.rglob("*.html"))
    for page in pages:
        dest = OUTPUT / page.relative_to(BUILD)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = LINK.sub(lambda m: m[1] + relative(m[2], page) + '"', page.read_text("utf-8"))
        text = re.sub(r'<link rel="preload" [^>]+as="font"[^>]*>', "", text)
        # Browsers block fetch() between local files. Only the search page needs the data.
        if page == BUILD / "search/index.html":
            records = json.loads((BUILD / "search.json").read_text("utf-8"))
            for issue in records:
                issue["url"] = relative(issue["url"], page)
            data = json.dumps(records, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
            text = text.replace("</body>", f'<script id="offline-index" type="application/json">{data}</script></body>')
        dest.write_text(text, encoding="utf-8")
    for source in [BUILD / "feed.xml", *(BUILD / "assets").rglob("*")]:
        if source.is_file():
            dest = OUTPUT / source.relative_to(BUILD)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source == BUILD / "assets/css/style.css":
                # A file: origin cannot reliably load a font from another file: URL.
                font = (BUILD / "assets/fonts/serif.woff2").read_bytes()
                data = "data:font/woff2;base64," + base64.b64encode(font).decode("ascii")
                css = source.read_text("utf-8").replace("../fonts/serif.woff2", data)
                dest.write_text(css, encoding="utf-8")
            else:
                copy2(source, dest)
    print(f"{len(pages)} 页  {(OUTPUT / 'index.html').as_uri()}")


if __name__ == "__main__":
    export()
