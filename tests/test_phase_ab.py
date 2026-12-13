import tempfile
import unittest
from pathlib import Path

from engine.diagrams import render_choice_cards_svg, render_picture_story_svg, validate_svg_qa
from engine.shorts import episode_to_short_props


class TestPhaseAB(unittest.TestCase):
    def test_spreken_picture_story_and_choice_card_svgs_pass_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            p1 = render_picture_story_svg(
                [
                    {"cue": "1 · EERST", "scene": "Bij de huisarts", "detail": "Je belt voor een afspraak"},
                    {"cue": "2 · DAARNA", "scene": "In de wachtkamer", "detail": "De dokter roept je naam"},
                    {"cue": "3 · TOT SLOT", "scene": "Naar de apotheek", "detail": "Je haalt medicijnen op"},
                ],
                d / "story.svg",
                1,
            )
            p2 = render_choice_cards_svg(
                {"badge": "OPTIE A", "title": "Met de fiets", "pro": "Gratis en gezond", "con": "Nat bij regen"},
                {"badge": "OPTIE B", "title": "Met de trein", "pro": "Snel en droog", "con": "Kost geld"},
                d / "choice.svg",
                2,
            )
            for p in (p1, p2):
                self.assertTrue(p.exists())
                self.assertEqual(validate_svg_qa(p.read_text(encoding="utf-8")), [])

    def test_episode_to_short_props_for_exam_and_language(self):
        exam_ep = {
            "template": "exam_drill",
            "examMode": "lezen",
            "seriesTitle": "Inburgering A2 · Lezen",
            "episodeNumber": 1,
            "guideUrl": "knmpractice.nl",
            "drills": [
                {
                    "contextNl": "Gesloten vanaf 12.00 uur.",
                    "questionNl": "Wat kunt u om 14.00 uur doen?",
                    "options": ["Online boeken", "Langskomen", "Bellen"],
                    "correctIndex": 0,
                    "modelAnswerNl": "Online boeken.",
                    "trapWarning": "14.00 is after 12.00!",
                    "promptAudio": {"durationSec": 3.0, "frames": 90},
                    "answerAudio": {"durationSec": 2.0, "frames": 60},
                }
            ],
        }
        props = episode_to_short_props(exam_ep)
        self.assertEqual(props["template"], "short_9x16")
        self.assertEqual(props["correctIndex"], 0)
        self.assertEqual(len(props["options"]), 3)


if __name__ == "__main__":
    unittest.main()
