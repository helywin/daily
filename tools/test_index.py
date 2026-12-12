"""Run with python tools/test_index.py. No network or site checkout changes."""
from datetime import date, timedelta
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import json
import os
import sqlite3
from contextlib import redirect_stdout
from unittest import TestCase, main, mock

import build_index as ix


class IndexTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name) / "output"
        self.cache = Path(temp.name) / "private"
        self.out = self.site / "lookup"
        self.first = date(2024, 1, 5)
        self.latest = self.first + timedelta(days=2 * ix.PERIOD)
        self.diff = []
        self.head = "base"

        def git(*args):
            if args[0] == "rev-parse":
                return self.head
            if args[0] == "diff" and args[2] == "--name-only":
                return "\n".join(self.diff)
            raise AssertionError(args)

        self.enter(mock.patch.dict(os.environ, GITHUB_ACTIONS="true"))
        self.enter(mock.patch.object(ix, "git", git))
        self.enter(mock.patch.object(ix, "BUCKETS", 8))

    def enter(self, context):
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def report(self, when, name, related=None, extra=""):
        folder = self.site / "reports" / when.strftime("%Y/%m/%d")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "index.html"
        self.diff.append(f"_posts/{when}-robotics-brief.md")
        self.head += "x"
        if not name:
            path.unlink()
            return
        meta = {"date": str(when), "tags": "SLAM", "url": "/" + folder.relative_to(self.site).as_posix() + "/",
                "title": "测试日报", "description": "短摘要", "related": related}
        path.write_text(f'<article data-entry="{escape(ix.dump(meta))}"><div id="article-content">'
                        f'<blockquote>日界 Asia/Shanghai</blockquote>'
                        f'<h2 id="summary">摘要</h2><p>测试日报</p>'
                        f'<h2 id="work">1. {name}：回环纠正后修正地图</h2>'
                        f'<p>重复回环后地图和语义对象的坐标也要跟着更新，避免继续使用错误的位置。</p>'
                        f'{extra}</div></article>', encoding="utf-8")

    def build(self, dates=None):
        with redirect_stdout(io.StringIO()):
            status = ix.build(self.site, self.cache, dates)
        self.diff = []
        return status

    def read(self, name):
        raw = (self.out / (name + ".js")).read_text("utf-8")
        self.assertTrue(raw.startswith(ix.PREFIX))
        return json.loads(raw[len(ix.PREFIX):-2])

    def chain(self, term):
        bucket = ix.keyhash(term) % ix.BUCKETS
        period = self.read("h/" + str(bucket)).get(term)
        result = []
        while period is not None:
            self.assertNotIn(period, result)
            result.append(period)
            period = self.read(f"p/{period}/{bucket}")[term][0]
        return result

    def test_backfill_edit_remove_and_noop(self):
        middle = self.first + timedelta(days=ix.PERIOD)
        oldest = (self.first - ix.EPOCH).days // ix.PERIOD
        self.report(self.first, "First")
        self.report(self.latest, "Newest")
        self.assertTrue(self.build()["full"])
        self.assertEqual(self.chain("asia"), [oldest + 2, oldest])
        self.assertEqual(self.chain("回环"), [oldest + 2, oldest])
        untouched = self.out / "s" / str((self.first - ix.EPOCH).days) / "2.js"
        start = untouched.stat().st_mtime_ns
        self.report(middle, "Added")
        with mock.patch.object(ix, "Report", wraps=ix.Report) as parse:
            status = self.build()
            self.assertEqual(parse.call_count, 1)
        self.assertEqual((status["examined"], status["changed"], status["periods"]), (1, 1, 1))
        self.assertEqual(self.chain("回环"), [oldest + 2, oldest + 1, oldest])
        self.assertEqual(self.read(f"g/rewrite-{oldest+2}")["older"], oldest + 1)
        self.assertEqual(self.chain("adde"), [oldest + 1])
        self.report(middle, "Revised")
        self.build()
        self.assertEqual(self.chain("adde"), [])
        self.assertEqual(self.chain("revi"), [oldest + 1])
        self.report(middle, None)
        self.build()
        self.assertEqual(self.chain("回环"), [oldest + 2, oldest])
        self.assertEqual(self.read(f"g/rewrite-{oldest+2}")["older"], oldest)
        self.assertFalse((self.out / "r" / f"{middle}.js").exists())
        self.assertEqual(start, untouched.stat().st_mtime_ns)
        self.assertEqual(self.build()["examined"], 0)
        self.assertEqual(self.build()["pagesWritten"], 0)
        self.report(self.latest, None)
        self.build()
        self.assertEqual(self.chain("回环"), [oldest])
        self.assertEqual([x["label"] for x in self.read("g/rewrite")["nodes"]], ["First"])

    def test_hint_needs_one_verifiable_peer_and_is_repaired(self):
        target = self.first
        later = target + timedelta(days=25)
        hint = {"work": "Today", "date": str(target), "peer": "Past", "note": "两项工作比较坐标更新。"}
        self.report(target, "Past")
        self.report(later, "Today", related=hint)
        self.build()
        def today():
            return next(x for x in self.read("g/rewrite")["nodes"] if x["label"] == "Today")
        self.assertEqual(today()["related"][0], "Past")
        self.report(target, "Other")
        self.build()
        self.assertNotIn("related", today())
        self.report(target, "Past")
        self.build()
        self.assertEqual(today()["related"][2], hint["note"])
        self.report(later, "Today", related=dict(hint, date="bad date"))
        self.build()
        self.assertNotIn("related", today())

    def test_split_and_recovery(self):
        self.report(self.first, "Example")
        self.build()
        with sqlite3.connect(self.cache / "data.sqlite") as db:
            store = ix.Inverted(db, self.out)
            keys = {str(i): i for i in range(800)}
            store.directory("probe", keys)
            self.assertEqual(self.read("h/probe"), ["split"])
            self.assertEqual({k: v for s in range(16) for k, v in self.read(f"h/probe-{s}").items()}, keys)
        (self.out / "build.js").unlink()
        self.assertTrue(self.build()["full"])
        self.assertEqual(self.read("g/rewrite")["nodes"][0]["label"], "Example")

    def test_unicode_positions_and_old_ai_subheadings(self):
        index = ix.postings(["Ａgent++🔧", "图图图"])
        self.assertEqual(index["agen"], [0])
        self.assertEqual(index["++"], [5])
        self.assertEqual(index["+🔧"], [6])
        self.assertEqual(index["图图"], [ix.STRIDE, 1])
        self.report(self.first, "Old", extra=(
            '<h2 id="ai">AI / LLM 附属框架与开源工程组件</h2>'
            '<h3 id="alpha">Alpha：长期 Agent 记忆</h3><p><a href="https://example.org/a">仓库</a></p>'
            '<h3 id="tips">最低接入</h3><p>接入看这里。</p>'
            '<h3 id="beta">Beta：Agent 测试</h3><p><a href="https://example.org/b">论文</a></p>'))
        self.build()
        day = (self.first - ix.EPOCH).days
        self.assertEqual(self.read(f"s/{day}/4")[6][1], "https://example.org/a")
        self.assertEqual(self.read(f"s/{day}/5")[1].split("#")[1], "beta")
        self.assertEqual(self.read(f"s/{day}/5")[6][1], "https://example.org/b")


if __name__ == "__main__":
    main()
