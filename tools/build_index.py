"""Build incremental, browser-readable search pages from the rendered reports.

The cache is disposable. A page holds at most 64 issue dates. A term points at
only the periods that contain it. No full archive or database ships to the client
as part of an individual search. The SQLite file stays outside the public tree.
"""
import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import os
import shutil
import sqlite3
import subprocess
import unicodedata

from topics import RULES, classify, publish_topics

ROOT = Path(__file__).resolve().parents[1]
EPOCH = date(1970, 1, 1)
PERIOD = 64
BUCKETS = 512
STRIDE = 1 << 24
VERSION = 3
PREFIX = "document.currentScript.data="
SOURCE = re.compile(r"^_posts/(\d{4}-\d\d-\d\d)-.+\.md$")
ASCII = re.compile(r"[a-z0-9]{4}")


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def keyhash(term):
    h = 2166136261
    for ch in term:
        h = ((h ^ ord(ch)) * 16777619) & 0xffffffff
    return h


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(PREFIX + dump(value) + ";\n", encoding="utf-8", newline="\n")


def tidy(value):
    return " ".join(value.split())


def norm(s):
    return unicodedata.normalize("NFKC", tidy(s)).lower()


class Report(HTMLParser):
    """Use Jekyll's actual heading IDs. Never try to reproduce its slug rules."""
    def __init__(self, path):
        super().__init__()
        self.meta = None
        self.opened = 0
        self.heading = None
        self.works = ""
        self.parts = []
        self.preamble = []
        self.paragraph = None
        self.prose = defaultdict(list)
        self.sources = defaultdict(list)
        self.link = None
        self.feed(path.read_text("utf-8"))
        if self.opened or not self.meta or not self.parts:
            raise ValueError(f"Missing report data in {path}. Rebuild Jekyll first.")
        self.close()

    def handle_starttag(self, tag, attributes):
        attr = dict(attributes)
        if tag == "article" and "data-entry" in attr:
            self.meta = json.loads(attr["data-entry"])
        if tag == "div":
            if attr.get("id") == "article-content":
                self.opened = 1
            elif self.opened:
                self.opened += 1
        if not self.opened:
            return
        if tag == "p":
            self.paragraph = []
        if tag == "a" and attr.get("href", "").startswith("https://"):
            self.link = (attr["href"], [])
        if tag == "h2" or (tag == "h3" and self.works):
            self.heading = [attr.get("id", ""), []]
        elif tag in ("pre", "li", "p", "br", "th", "td", "h3", "h4") and self.parts:
            self.parts[-1][2].append(" ")

    def handle_data(self, data):
        if self.paragraph is not None:
            self.paragraph.append(data)
        if self.link:
            self.link[1].append(data)
        if self.heading:
            self.heading[1].append(data)
        elif self.opened and self.parts:
            self.parts[-1][2].append(data)
        elif self.opened:
            self.preamble.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.paragraph is not None:
            self.prose[len(self.parts)].append(tidy("".join(self.paragraph)))
            self.paragraph = None
        if tag == "a" and self.link:
            href, text = self.link
            self.sources[len(self.parts)].append((tidy("".join(text)), href))
            self.link = None
        if self.opened and tag == "div":
            self.opened -= 1
        if self.heading and tag in ("h2", "h3"):
            anchor, chunks = self.heading
            name = tidy("".join(chunks))
            if tag == "h2":
                self.works = {"AI 作品与实践": "all", "AI / LLM 附属框架与开源工程组件": "first"}.get(name, "")
            if tag == "h2" or self.works in ("all", "first") or "组件 " in name or "：" in name:
                self.parts.append((anchor, name, []))
            else:
                self.parts[-1][2].extend([" ", name, " "])
            if tag == "h3" and self.works == "first":
                self.works = "later"
            self.heading = None

    def evidence(self, idx):
        # Keep complete prose in reading order. Table cells, code blocks and
        # publication notes are searchable, but make poor standalone excerpts.
        for paragraph in self.prose[idx]:
            if re.match(r"^(?:时间[：回]|(?:工程)?补充回顾|最新(?:公开|批次| \d)|论文[和 ·｜]|"
                        r"v1 |arXiv|原文[： ·]|公开时间|官方更新|首次公开|发布信息)", paragraph, re.I):
                continue
            if re.search(r"[↓├│└]|https?://|\bUTC\b", paragraph):
                continue
            sentences = re.findall(r"[^。！？]+[。！？]", paragraph)
            for i, first in enumerate(sentences):
                if len(first) < 16 or first.startswith(("那么 ", "如下", "例如：")) or first.count("→") > 2:
                    continue
                text = first
                if len(first) < 55 and i + 1 < len(sentences) and len(first + sentences[i+1]) <= 154:
                    text += sentences[i+1]
                if len(text) >= 30:
                    return text if len(text) <= 175 else text[:172] + "…"
        return ""

    def primary_link(self, idx, label):
        # Prefer the cited paper or author's post. In imported issues the
        # bibliography may be the only place that names the work and its URL.
        for name, link in self.sources[idx]:
            if re.fullmatch(r"论文|原论文|作者原帖|原帖|项目主页|项目页|arXiv|仓库|官方仓库|官方源码|官方模型卡", name, re.I):
                return [name, link]
        for i, (_, heading, _) in enumerate(self.parts, start=1):
            if not heading.startswith(("参考资料", "参考文献")):
                continue
            for name, link in self.sources[i]:
                if re.match(re.escape(label) + r"($|[：: ｜])", name, re.I):
                    return ["出处", link]
        return None


def postings(sections):
    # Even slots are headings, odd slots are bodies. Positions are Unicode
    # code points inside a slot. All terms work without language segmentation.
    index = defaultdict(list)
    for slot, field in enumerate(sections):
        s = norm(field)
        if len(s) >= STRIDE:
            raise ValueError("An individual section exceeds the position encoding")
        seen = set()
        for i, ch in enumerate(s):
            if ch.isspace():
                continue
            pos = slot * STRIDE + i
            if ch not in seen:
                seen.add(ch)
                index[ch].append(pos)
            if i + 1 < len(s) and not s[i + 1].isspace():
                index[s[i:i + 2]].append(pos)
            if ASCII.match(s, i):
                index[s[i:i + 4]].append(pos)
    for key, positions in index.items():
        for i in range(len(positions) - 1, 0, -1):
            positions[i] -= positions[i - 1]
    return index


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8",
                                   errors="replace", stderr=subprocess.DEVNULL).strip()


def changes(db, revision, head):
    """Normal CI path only looks at the commits since the previous successful build."""
    if revision and head:
        try:
            changed = git("diff", "--no-renames", "--name-only", revision, "HEAD", "--", "_posts").splitlines()
            dirty = set()
            if not os.getenv("GITHUB_ACTIONS"):
                dirty.update(git("diff", "--no-renames", "--name-only", "HEAD", "--", "_posts").splitlines())
                dirty.update(git("ls-files", "--others", "--exclude-standard", "--", "_posts").splitlines())
            pending = json.loads(state(db, "dirty") or "[]")
            db.execute("INSERT OR REPLACE INTO state VALUES ('dirty', ?)", (dump(sorted(dirty)),))
            names = set(changed) | dirty | set(pending)
            return {m[1] for name in names if (m := SOURCE.match(name))}
        except subprocess.CalledProcessError:
            pass  # A shallow checkout sometimes no longer contains the cached SHA.
    return None


def state(db, key):
    row = db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
    return row[0] if row else None


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS days(day INTEGER PRIMARY KEY, fingerprint TEXT, count INTEGER);
        CREATE TABLE IF NOT EXISTS terms(term TEXT, period INTEGER, PRIMARY KEY(term,period)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, day INTEGER, name TEXT, hint TEXT, payload TEXT);
        CREATE INDEX IF NOT EXISTS by_day ON items(day);
        CREATE INDEX IF NOT EXISTS by_hint ON items(hint);
        CREATE TABLE IF NOT EXISTS membership(topic TEXT, id TEXT, day INTEGER, score INTEGER,
                                              PRIMARY KEY(topic,id)) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS recent ON membership(topic, day DESC, id);
        CREATE INDEX IF NOT EXISTS showcase ON membership(topic, score DESC, day DESC, id);
        CREATE INDEX IF NOT EXISTS issue_topics ON membership(day);
    """)


class Inverted:
    """Read and rewrite just the affected time slices, with sparse links to older slices."""
    def __init__(self, db, out):
        self.db = db
        self.out = out
        self.written = 0

    def read(self, name):
        path = self.out / (name + ".js")
        if not path.exists():
            return {}
        content = path.read_text("utf-8")
        return json.loads(content[len(PREFIX):-2])

    def write(self, name, data):
        self.written += 1
        save(self.out / (name + ".js"), data)

    def directory(self, shard, changes, shift=9):
        # Split a growing vocabulary by hash prefix. A reader follows only its key.
        name = "h/" + shard
        node = self.read(name)
        splitting = isinstance(node, dict)
        if splitting:
            for word, value in changes.items():
                if value is None:
                    node.pop(word, None)
                else:
                    node[word] = value
            if len(node) <= 768 or shift >= 32:
                self.write(name, node)
                return
            changes = node
            self.write(name, ["split"])
        parts = defaultdict(dict)
        for word, value in changes.items():
            parts[(keyhash(word) >> shift) & 15][word] = value
        if splitting:
            for suffix in range(16):
                parts.setdefault(suffix, {})
        for suffix, updates in parts.items():
            self.directory(f"{shard}-{suffix}", updates, shift + 4)

    def replace(self, period, days, fresh=False):
        # Both insertion and deletion repair at most the immediate successor of
        # a key. A backfill must not redirect newer hits to an outdated head.
        buckets = defaultdict(dict)
        for day, index in days.items():
            for word, deltas in index.items():
                buckets[keyhash(word) % BUCKETS].setdefault(word, {})[str(day)] = deltas
        for bucket in range(BUCKETS):
            name = f"p/{period}/{bucket}"
            old = {} if fresh else self.read(name)
            patch = buckets.pop(bucket, {})
            heads = {}
            later = defaultdict(dict)
            for word, record in list(old.items()):
                for day in days:
                    record[1].pop(str(day), None)
                if word in patch:
                    record[1].update(patch.pop(word))
                if record[1]:
                    continue
                newer = self.db.execute("SELECT min(period) FROM terms WHERE term=? AND period>?",
                                        (word, period)).fetchone()[0]
                self.db.execute("DELETE FROM terms WHERE term=? AND period=?", (word, period))
                if newer is None:
                    heads[word] = record[0]
                else:
                    later[newer][word] = record[0]
                del old[word]
            for word, values in patch.items():
                previous = self.db.execute("SELECT max(period) FROM terms WHERE term=? AND period<?",
                                           (word, period)).fetchone()[0]
                newer = None if fresh else self.db.execute(
                    "SELECT min(period) FROM terms WHERE term=? AND period>?", (word, period)).fetchone()[0]
                self.db.execute("INSERT INTO terms VALUES (?,?)", (word, period))
                old[word] = [previous, values]
                if newer is None:
                    heads[word] = period
                else:
                    later[newer][word] = period
            self.write(name, old)
            if heads or (fresh and not (self.out / "h" / f"{bucket}.js").exists()):
                self.directory(str(bucket), heads)
            for successor, updates in later.items():
                page = f"p/{successor}/{bucket}"
                data = self.read(page)
                for word, prev in updates.items():
                    data[word][0] = prev
                self.write(page, data)


def replace_issue(day, report, out, db, affected):
    old = db.execute("SELECT count FROM days WHERE day=?", (day,)).fetchone()
    affected.update(k for (k,) in db.execute("SELECT topic FROM membership WHERE day=?", (day,)))
    db.execute("DELETE FROM items WHERE day=?", (day,))
    db.execute("DELETE FROM membership WHERE day=?", (day,))
    db.execute("DELETE FROM days WHERE day=?", (day,))
    count = 1 + len(report.parts) if report else 0
    folder = out / "s" / str(day)
    routes = out / "r" / (date.fromordinal(day + EPOCH.toordinal()).isoformat() + ".js")
    related = []
    for idx in range(count, old[0] if old else 0):
        (folder / f"{idx}.js").unlink(missing_ok=True)
    if report is None:
        routes.unlink(missing_ok=True)
        return {}
    meta = report.meta
    assert (date.fromisoformat(meta["date"]) - EPOCH).days == day
    url = meta["url"]
    intro = tidy("".join(report.preamble))
    fields = [meta["title"], " ".join((meta["date"], meta["tags"], meta["description"] or "", intro))]
    save(folder / "0.js", [meta["date"], url, fields[0], fields[1], None])
    for idx, (anchor, heading, chunks) in enumerate(report.parts, start=1):
        body = tidy("".join(chunks))
        fields.extend([heading, body])
        link = url + "#" + anchor
        item_id = f"{day}-{idx}"
        tags, item = classify(item_id, meta, heading, body, link)
        section = [meta["date"], link, heading, body, None]
        if tags:
            first = next(iter(tags))
            until = report.parts[idx][0] if idx < len(report.parts) else ""
            related.append([anchor, until, first, item_id, RULES[first][1]])
            section[4] = [first, item_id, RULES[first][1]]
            section.extend([report.evidence(idx), report.primary_link(idx, item["label"])])
        save(folder / f"{idx}.js", section)
        if not tags:
            continue
        db.execute("INSERT INTO items VALUES(?,?,?,?,?)",
                   (item_id, day, heading, item.get("hint", {}).get("date"), dump(item)))
        for tag, score in tags.items():
            db.execute("INSERT INTO membership VALUES(?,?,?,?)", (tag, item_id, day, score))
            affected.add(tag)
    save(routes, related)
    return postings(fields)


def build(site, cache, dates=None):
    cache.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(cache / "data.sqlite")
    try:
        with db:
            return update(db, site, dates)
    finally:
        db.close()


def update(db, site, dates):
    requested = dates is not None
    out = site / "lookup"
    if not (site / "reports").is_dir():
        raise RuntimeError("Build the reports with Jekyll before generating the index")
    if out.is_symlink() or out.resolve().parent != site.resolve():
        raise RuntimeError("Unsafe index path")
    setup(db)
    marker = out / "build.js"
    rules = sha256(Path(__file__).with_name("topics.py").read_bytes()).hexdigest()
    schema = f"{VERSION}-{rules}"
    fresh = not (marker.exists() and state(db, "schema") == schema and
                 state(db, "generation") == marker.read_text("utf-8"))
    try:
        head = git("rev-parse", "HEAD")
    except (subprocess.CalledProcessError, FileNotFoundError):
        head = ""
    if fresh:
        if out.exists():
            stamp = out / "daily-index.txt"
            if any(out.iterdir()) and (not stamp.is_file() or
                                       stamp.read_text("utf-8") != "Generated by daily/tools/build_index.py\n"):
                raise RuntimeError(f"Unknown output directory: {out}")
            shutil.rmtree(out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "daily-index.txt").write_text("Generated by daily/tools/build_index.py\n", "utf-8")
        for table in ("terms", "days", "items", "membership", "state"):
            db.execute(f"DELETE FROM {table}")
        dates = None
    elif dates is None:
        dates = changes(db, state(db, "revision"), head)
    group = defaultdict(dict)
    if dates is None:
        files = {date.fromisoformat("-".join(p.parts[-4:-1])): p
                 for p in (site / "reports").glob("*/*/*/index.html")}
        if not files:
            raise RuntimeError("Build the reports with Jekyll before generating the index")
        candidates = {(d - EPOCH).days: p for d, p in files.items()}
        for (day,) in db.execute("SELECT day FROM days"):
            candidates.setdefault(day, None)
        if fresh and not os.getenv("GITHUB_ACTIONS") and head:
            dirty = git("diff", "--no-renames", "--name-only", "HEAD", "--", "_posts").splitlines()
            dirty += git("ls-files", "--others", "--exclude-standard", "--", "_posts").splitlines()
            db.execute("INSERT OR REPLACE INTO state VALUES ('dirty', ?)", (dump(dirty),))
    else:
        candidates = {}
        for iso in dates:
            d = date.fromisoformat(iso)
            p = site / "reports" / d.strftime("%Y/%m/%d") / "index.html"
            candidates[(d - EPOCH).days] = p if p.exists() else None

    for day, path in candidates.items():
        fp = sha256(path.read_bytes()).hexdigest() if path else None
        old = db.execute("SELECT fingerprint FROM days WHERE day=?", (day,)).fetchone()
        if fp != (old[0] if old else None):
            group[day // PERIOD][day] = (path, fp)
    store = Inverted(db, out)
    affected = set()
    changed = sum(map(len, group.values()))
    if changed or fresh:
        # An interrupted run must never leave an apparently valid cache.
        marker.unlink(missing_ok=True)
        for period, data in sorted(group.items()):
            patches = {}
            for day, (path, fp) in sorted(data.items()):
                report = Report(path) if path else None
                patches[day] = replace_issue(day, report, out, db, affected)
                if report:
                    db.execute("INSERT INTO days VALUES(?,?,?)", (day, fp, 1 + len(report.parts)))
            store.replace(period, patches, fresh)
        periods = set(group)
        for days in group.values():
            for day in days:
                iso = date.fromordinal(EPOCH.toordinal() + day).isoformat()
                for later, payload in db.execute("SELECT day,payload FROM items WHERE hint=?", (iso,)):
                    affected.update(json.loads(payload)["cues"])
                    periods.add(later // PERIOD)
        publish_topics(db, affected, periods, out, save, PERIOD, EPOCH)
        save(marker, {"schema": VERSION, "generation": os.urandom(8).hex()})
        db.execute("INSERT OR REPLACE INTO state VALUES('generation',?)", (marker.read_text("utf-8"),))
    db.execute("INSERT OR REPLACE INTO state VALUES('schema',?)", (schema,))
    if not requested or fresh:
        db.execute("INSERT OR REPLACE INTO state VALUES('revision',?)", (head,))
    status = {"full": fresh, "examined": len(candidates), "changed": changed,
              "periods": len(group), "pagesWritten": store.written, "topicsUpdated": len(affected)}
    print(json.dumps(status))
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "_site")
    parser.add_argument("--cache", type=Path, default=ROOT / ".daily-cache")
    parser.add_argument("--dates", nargs="+", help="Limit to changed or removed ISO dates")
    args = parser.parse_args()
    status = build(args.site, args.cache, args.dates)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write("updated=" + str(bool(status["changed"] or status["full"])).lower() + "\n")
