import json
import tempfile
import unittest
from pathlib import Path

from engine.social import SOCIAL_FORMATS, build_alt_text, episode_to_social_slides, write_social_captions


class TestSocialEngine(unittest.TestCase):
    def test_formats_match_platform_specs(self):
        self.assertEqual(SOCIAL_FORMATS["ig_4x5"][1:], (1080, 1350))
        self.assertEqual(SOCIAL_FORMATS["ig_3x4"][1:], (1080, 1440))
        self.assertEqual(SOCIAL_FORMATS["fb_1x1"][1:], (1080, 1080))

    def test_repurpose_all_episode_types_into_uniform_carousels(self):
        lang_ep = {
            "template": "language_course",
            "seriesTitle": "Dutch A0",
            "episodeNumber": 1,
            "title": "Basic Greetings",
            "subtitle": "Everyday Dutch phrases",
            "phrases": [
                {"category": "GREETING", "targetText": "Goedemorgen!", "sourceText": "Good morning!", "grammarTip": "Before noon", "blocks": []},
            ],
            "challenges": [{"promptSource": "Say Good morning", "hint": "Goede..."}],
            "culturalTip": {"keyword": "graag", "title": "Use graag", "body": "Polite requests."},
        }
        slides = episode_to_social_slides(lang_ep, brand_handle="@knmpractice")
        self.assertGreaterEqual(len(slides), 4)
        self.assertEqual(slides[0]["kind"], "cover")
        self.assertEqual(slides[-1]["kind"], "cta")
        self.assertTrue(all(s["totalSlides"] == len(slides) for s in slides))
        self.assertTrue(all(build_alt_text(s) for s in slides))

        with tempfile.TemporaryDirectory() as tmp:
            cap = write_social_captions(slides, lang_ep, Path(tmp) / "caption.txt", hashtags=["#LearnDutch"])
            txt = cap.read_text(encoding="utf-8")
            self.assertIn("INSTAGRAM & FACEBOOK POST", txt)
            self.assertIn("4:5 · 1080x1350", txt)
            self.assertIn("ALT-TEXT", txt)
            self.assertIn("#LearnDutch", txt)

    def test_standalone_social_pilot_seed_converts_cleanly(self):
        seed = json.loads(Path("seeds/social_pilot.json").read_text(encoding="utf-8"))
        ep = {"template": "social_carousel", "seriesTitle": "Dutch Survival", "episodeNumber": 1, "title": "Albert Heijn", **seed}
        slides = episode_to_social_slides(ep)
        self.assertEqual(len(slides), 7)
        self.assertEqual(slides[0]["kind"], "cover")
        self.assertEqual(slides[5]["kind"], "quiz")
        self.assertEqual(slides[6]["kind"], "cta")


if __name__ == "__main__":
    unittest.main()
