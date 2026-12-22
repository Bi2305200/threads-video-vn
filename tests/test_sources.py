"""Offline checks. Labels are isolated parser inputs, never accepted by the render CLI."""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import media
import threads
from common import save
from public_threads import (
    HOST,
    JS,
    SourceError,
    launch,
    permalink,
    potential,
    sync_playwright,
    verified,
)

import story


def row(key, group=None, kind="reply"):
    return dict(
        kind=kind,
        id=key,
        group=group or key,
        author="unit",
        text=key,
        attached=False,
        url=HOST + "/@unit/post/" + key,
    )


class Sources(unittest.TestCase):
    def setUp(self):
        self.root = row("ROOT0", kind="post")
        self.a, self.b, self.c, self.d = [
            row(x, "AAAAA") for x in ["AAAAA", "BBBBB", "CCCCC"]
        ] + [row("DDDDD")]
        self.data = verified(
            self.root["url"], [self.root, self.a, self.b, self.c, self.d]
        )

    def test_permalinks(self):
        url = self.a["url"]
        self.assertEqual(permalink(url.replace(".com", ".net") + "/?a=1#x"), url)
        for other in [
            url.replace("https:", "http:"),
            url.replace(".com", ".com.invalid"),
            HOST + "/search?q=1",
            HOST + "@example.org/@unit/post/AAAAA",
        ]:
            with self.assertRaises(SourceError):
                permalink(other)

    def test_source_and_author(self):
        for rows in [
            [self.a],
            [self.root],
            [self.root, dict(self.a, author="wrong")],
            [self.root, self.root, self.a],
            [self.root, dict(self.d, text=" ")],
        ]:
            with self.assertRaises(SourceError):
                verified(self.root["url"], rows)

    def test_missing_foreign_duplicate_no_fallback(self):
        for links in [
            [row("ZZZZZ")["url"]],
            [self.root["url"]],
            [self.a["url"]] * 2,
            [self.a["url"].replace("@unit", "@else")],
        ]:
            with self.assertRaises(SourceError):
                story.select(self.data, links)
        self.a["attached"] = True
        with self.assertRaises(SourceError):
            story.select(self.data, [self.a["url"]])

    def test_requested_count(self):
        with self.assertRaises(SourceError):
            story.select(self.data, [], 5)
        with self.assertRaises(SourceError):
            story.select(self.data, [self.a["url"]], 2)
        self.assertEqual(
            story.select(self.data, []), [self.root, self.a, self.b, self.c]
        )
        self.assertEqual(story.select(self.data, [self.d["url"]]), [self.root, self.d])

    def test_branch_order(self):
        for order in [(self.b,), (self.a, self.c, self.b), (self.a, self.d, self.b)]:
            with self.assertRaises(SourceError):
                story.select(self.data, [r["url"] for r in order])
        self.assertEqual(
            story.select(self.data, [r["url"] for r in [self.a, self.b, self.d]]),
            [self.root, self.a, self.b, self.d],
        )

    def test_review_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "review.json"
            save(f, self.data)
            rows = [self.root, self.a]
            story.check_review(f, rows)
            self.a["text"] = "CHANGED"
            with self.assertRaises(SourceError):
                story.check_review(f, rows)
            with self.assertRaises(SourceError):
                story.check_review(f, [row("ZZZZZ")])

    def test_chunks_preserve_exact_text(self):
        text = "ă â ê ô ơ ư đ.\n" * 80
        self.root["text"] = text
        pages = story.plan([self.root, self.a], "warm", {})
        self.assertEqual(
            "".join(p["text"] for p in pages if p["source"] == self.root["id"]), text
        )
        self.assertEqual(len({p["voice"] for p in pages}), 1)
        self.assertGreater(len(pages), 3)

    def test_ranking(self):
        now = datetime.now(timezone.utc)
        candidate = dict(
            self.root,
            text="ệ" * 55,
            counts=["1,2K", "12", None, "1"],
            time=now.isoformat(),
        )
        self.assertGreater(potential(candidate, 7, now), 0)
        for change in [
            dict(time=(now - timedelta(days=8)).isoformat()),
            dict(attached=True),
            dict(counts=["2K", None, None, None]),
        ]:
            self.assertEqual(potential(dict(candidate, **change), 7, now), 0)

    def test_rotation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for key, scene in zip(["A", "B", "C", "D"], ["sky", "room", "eat", "sky"]):
                self.assertEqual(media.choose(media.log(path), key), scene)
                media.done(path, key, scene)
            media.done(path, "B", "room")
            self.assertEqual(media.choose(media.log(path), "B"), "room")
            self.assertEqual(len(media.log(path)), 4)

    def test_file_pair(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "sample.mp4"
            f.write_bytes(b"unit test")
            rows = [self.root, self.a]
            info = dict(
                rows=rows,
                source=self.root["url"],
                sha256=threads.checksum(f),
                cues=story.plan(rows, "warm", {}),
            )
            save(f.with_suffix(".sources.json"), info)
            threads.verify_report(f)
            f.write_bytes(b"mismatch")
            with self.assertRaises(SourceError):
                threads.verify_report(f)
            info["sha256"] = threads.checksum(f)
            info["cues"][0]["text"] = "CHANGED"
            save(f.with_suffix(".sources.json"), info)
            with self.assertRaises(SourceError):
                threads.verify_report(f)

    def test_dom_excludes_recommendations(self):
        def box(key):
            return f"""<div data-pressable-container="true"><header>
            <a href="/@unit">unit</a><a href="/@unit/post/{key}"><time datetime="2025-01-01T00:00:00Z">1</time></a></header>
            <p><span dir="auto">{key}</span></p>
            <div role="button"><svg aria-label="Thích"></svg>12</div><div role="button"><svg aria-label="Bình luận"></svg>1</div></div>"""

        with sync_playwright() as pw:
            browser = launch(pw)
            try:
                page = browser.new_page()
                page.set_content(f"""<base href="{HOST}/"><div data-pagelet="threads_post_target_1">{box("ROOT0")}</div>
                <div data-pagelet="threads_post_page_1"><div data-virtualized>{box("AAAAA")}{box("BBBBB")}</div>
                <h2>More threads</h2><div data-virtualized>{box("CCCCC")}</div></div>""")
                rows = page.evaluate(JS, "post")
                self.assertEqual(
                    [(r["kind"], r["id"], r["group"]) for r in rows],
                    [
                        ("post", "ROOT0", "ROOT0"),
                        ("reply", "AAAAA", "AAAAA"),
                        ("reply", "BBBBB", "AAAAA"),
                    ],
                )
            finally:
                browser.close()
