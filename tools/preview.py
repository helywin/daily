"""Turn a Jekyll build into a folder that also works from a file: URL."""

import base64
import os
import re
from pathlib import Path
from shutil import copy2
from urllib.parse import urlsplit

from build_index import build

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
    build(BUILD, ROOT / ".daily-cache")
    pages = sorted(BUILD.rglob("*.html"))
    for page in pages:
        dest = OUTPUT / page.relative_to(BUILD)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = LINK.sub(lambda m: m[1] + relative(m[2], page) + '"', page.read_text("utf-8"))
        text = re.sub(r'<link rel="preload" [^>]+as="font"[^>]*>', "", text)
        if page == BUILD / "search/index.html":
            text = text.replace('data-index="/lookup/"', 'data-index="../lookup/"')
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
    # Local browsers can load scripts from sibling folders even when fetch()
    # is denied. Keep unchanged pages in place on subsequent exports.
    for source in (BUILD / "lookup").rglob("*.js"):
        dest = OUTPUT / source.relative_to(BUILD)
        if not dest.exists() or dest.stat().st_mtime_ns != source.stat().st_mtime_ns:
            dest.parent.mkdir(parents=True, exist_ok=True)
            copy2(source, dest)
    for stale in (OUTPUT / "lookup").rglob("*.js"):
        if not (BUILD / stale.relative_to(OUTPUT)).exists():
            stale.unlink()
    print(f"{len(pages)} 页  {(OUTPUT / 'index.html').as_uri()}")


if __name__ == "__main__":
    export()
