"""Regression tests for vertical framing, supplied audio, source-only covers and playback."""

import json
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cover
import threads
import video
from common import R
from public_threads import SourceError

import score
import story


class StudioTest(unittest.TestCase):
    def test_visible_center(self):
        for h in (270, 372, 531, 790, 1090):
            for w in (904, 914):
                center = video.card_top(h, w) + (h + 46 * w / 828) / 2
                self.assertLessEqual(abs(960 - center), 0.5)
                self.assertGreater(video.card_top(h, w, 1), 60)
                self.assertLess(video.card_top(h, w, 1) + h + 25 + 442, 1920)

    def test_cli_rate_and_source(self):
        with patch.object(sys, "argv", ["threads.py", "make", "--tone", "warm"]):
            self.assertAlmostEqual(threads.parse().rate, 1.1)
        with patch.object(
            sys, "argv", ["threads.py", "make", "--tone", "fun", "--rate", "1.15"]
        ):
            self.assertAlmostEqual(threads.parse().rate, 1.15)

    def test_speed_and_word_intervals(self):
        # Use a packaged sound recording as the input fixture, never a generated voice.
        samples = score.track("warm")[: R * 3, 0]
        with tempfile.TemporaryDirectory() as temp:
            job = Path(temp)
            sf.write(job / "file.wav", samples, R)
            with patch.object(story.sp, "run", wraps=sp.run) as invoke:

                def dispatch(args, **kw):
                    if args[0] == "skip":
                        return
                    return original_run(args, **kw)

                invoke.side_effect = dispatch
                pages = [dict(text="A B C D E", file="file.wav")]
                timeline = story.audio(job, pages, "warm", "skip", {})
            d = pages[0]["end"] - pages[0]["start"]
            self.assertAlmostEqual(3 / d, 1.10, delta=0.022)
            self.assertLessEqual(
                timeline["events"][0]["phrases"][-1][-1], pages[0]["end"] + 0.001
            )
            self.assertAlmostEqual(
                sf.info(job / "sound.wav").duration, timeline["total"], places=4
            )

    def test_cover_existing_words(self):
        for text in [
            "Ă Ê A X?" * 12,
            "Một hai ba, bốn năm sáu bảy tám chín?",
            "Đỏ xanh vàng",
        ]:
            phrase = cover.excerpt(text)
            self.assertIn(phrase.removesuffix("…"), text)
            f, lines = cover.layout(phrase)
            self.assertLessEqual(len(lines), 4)
            self.assertLessEqual(max(f.getlength(i) for i in lines), 866)

    def test_cover_and_caption(self):
        with tempfile.TemporaryDirectory() as temp:
            job = Path(temp)
            row = dict(
                author="unit",
                text="ABC XYZ",
                url="https://www.threads.com/@unit/post/ROOT0",
            )
            with patch.object(
                cover, "still", return_value=np.full((1920, 1080, 3), 160, np.uint8)
            ):
                self.assertEqual(cover.create(job, None, row, "sky"), row["text"])
            with Image.open(job / "cover.jpg") as im:
                self.assertEqual(im.size, (1080, 1920))
            self.assertIn(row["url"], (job / "caption.txt").read_text(encoding="utf-8"))

    def test_video_requires_explicit_review(self):
        row = dict(id="ROOT0", attached=True, video=True, text="ABC " * 12)
        reply = dict(
            id="AAAAA",
            group="AAAAA",
            attached=False,
            text="TEST",
            url="https://www.threads.com/@unit/post/AAAAA",
        )
        data = dict(post=row, replies=[reply])
        with self.assertRaises(SourceError):
            story.select(data, [], 1)
        self.assertEqual(story.select(data, [], 1, discussion=True), [row, reply])
        row["video"] = False
        with self.assertRaises(SourceError):
            story.select(data, [], 1, discussion=True)

    def test_mixer_loops(self):
        with tempfile.TemporaryDirectory() as temp:
            job = Path(temp)
            sf.write(job / "clip_dialogue.wav", np.zeros(33 * R), R)
            (job / "clip.json").write_text(
                json.dumps(
                    dict(
                        events=[
                            dict(i=1, k="line", start=2),
                            dict(i=1, k="meme", start=3, end=4),
                        ]
                    )
                ),
                encoding="utf8",
            )
            for mood in ["fun", "warm"]:
                score.mix(job, mood)
                a, sr = sf.read(job / "sound.wav")
                self.assertEqual(a.shape, (33 * R, 2))
                self.assertEqual(sr, R)
                self.assertLess(np.max(abs(a)), 1)
                self.assertGreater(np.max(abs(a[-R:])), 0.001)


original_run = sp.run
