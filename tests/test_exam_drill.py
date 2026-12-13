import json
import tempfile
import unittest
from pathlib import Path

from engine.config import load_series
from engine.html_guide import write_interactive_html_guide
from engine.social import episode_to_social_slides
from engine.verify import verify_html_guide


class TestInburgeringSuite(unittest.TestCase):
    def test_all_seven_inburgering_a2_series_and_160_episodes(self):
        expected = {
            "inburgering_a1_a2_bridge": (20, "language_course"),
            "inburgering_lezen_a2": (25, "exam_drill"),
            "inburgering_luisteren_a2": (25, "exam_drill"),
            "inburgering_schrijven_a2": (20, "exam_drill"),
            "inburgering_spreken_a2": (25, "exam_drill"),
            "inburgering_knm_a2": (30, "explainer"),
            "inburgering_ona_map": (15, "checklist_guide"),
        }
        total = 0
        for sid, (exp_count, exp_tmpl) in expected.items():
            cfg = load_series(sid)
            self.assertEqual(cfg["template"], exp_tmpl)
            eps = cfg["episodes"]
            self.assertEqual(len(eps), exp_count, f"{sid} episode count mismatch")
            slugs = {e["slug"] for e in eps}
            self.assertEqual(len(slugs), exp_count, f"{sid} has duplicate slugs")
            total += len(eps)
        self.assertEqual(total, 160)

    def test_exam_drill_html_guide_and_social_repurpose(self):
        seed = json.loads(Path("seeds/exam_drill_pilot.json").read_text(encoding="utf-8"))
        ep = {
            "template": "exam_drill",
            "examMode": "lezen",
            "seriesTitle": "Inburgering A2 · Lezen",
            "episodeNumber": 1,
            "title": "DUO Lezen A2 Notices",
            "guideUrl": "knmpractice.nl",
            **seed,
        }
        with tempfile.TemporaryDirectory() as tmp:
            html_out = write_interactive_html_guide(ep, Path(tmp) / "lezen.html")
            self.assertEqual(verify_html_guide(html_out), [])

        slides = episode_to_social_slides(ep)
        self.assertGreaterEqual(len(slides), 4)
        self.assertEqual(slides[0]["kind"], "cover")
        self.assertEqual(slides[-1]["kind"], "cta")


if __name__ == "__main__":
    unittest.main()
