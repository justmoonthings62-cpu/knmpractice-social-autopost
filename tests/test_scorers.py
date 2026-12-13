import unittest

from engine.scorers import (
    STYLE_PROFILES,
    evaluate_script_quality,
    format_rewrite_feedback,
)


class TestScorers(unittest.TestCase):
    def test_clean_script_passes_all_profiles(self):
        clean = {
            "title": "Basic Dutch Greetings",
            "introScript": "Welcome! Today you will learn three practical Dutch greetings in under four minutes.",
            "outroScript": "Great work. Practice saying Goedemorgen tomorrow morning.",
        }
        for profile_name in STYLE_PROFILES:
            report = evaluate_script_quality(clean, style_profile_name=profile_name)
            self.assertTrue(report["passed"], f"Expected clean script to pass {profile_name}")
            self.assertEqual(report["overallScore"], 100)

    def test_sloppy_and_overflowing_script_fails(self):
        sloppy = {
            "title": "X" * 100,
            "introScript": (
                "In today's fast-paced world, let's delve into this game-changer "
                "and unlock the secrets of a seamless tapestry without further ado! "
                + "word " * 55
            ),
        }
        report = evaluate_script_quality(sloppy, style_profile_name="no_slop_concise")
        self.assertFalse(report["passed"])
        self.assertLess(report["overallScore"], 80)
        self.assertGreaterEqual(len(report["issues"]), 4)
        fb = format_rewrite_feedback(report)
        self.assertIn("QUALITY GATE REVISION REQUIRED", fb)


if __name__ == "__main__":
    unittest.main()
