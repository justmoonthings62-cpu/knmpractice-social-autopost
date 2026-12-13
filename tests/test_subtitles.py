import tempfile
import unittest
from pathlib import Path

from engine.subtitles import fmt_chapter_time, fmt_srt_time, write_exact_srt, write_youtube_metadata
from engine.verify import verify_srt


class TestSubtitles(unittest.TestCase):
    def test_time_formatting(self):
        self.assertEqual(fmt_srt_time(0.0), "00:00:00,000")
        self.assertEqual(fmt_srt_time(65.25), "00:01:05,250")
        self.assertEqual(fmt_chapter_time(125.9), "02:05")

    def test_write_and_verify_srt_and_youtube_meta(self):
        with tempfile.TemporaryDirectory() as tmp:
            srt = Path(tmp) / "ep001.srt"
            write_exact_srt([(0, 90, "Hello world"), (90, 180, "Second line")], srt)
            self.assertEqual(verify_srt(srt), [])

            yt = Path(tmp) / "ep001_youtube.txt"
            write_youtube_metadata(
                yt,
                title="Test Episode",
                description="Test desc",
                chapters=[(0, "Intro"), (90, "Main")],
                seo={"tags": ["dutch", "a0"], "hashtags": ["#LearnDutch"]},
                traffic_kit={"pinned_comment": "Comment!", "reddit_post": "Post!", "short_hook": "Hook!"},
            )
            txt = yt.read_text(encoding="utf-8")
            self.assertIn("00:00 Intro", txt)
            self.assertIn("00:03 Main", txt)
            self.assertIn("#LearnDutch", txt)


if __name__ == "__main__":
    unittest.main()
