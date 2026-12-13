import tempfile
import unittest
from pathlib import Path

from engine.html_guide import write_interactive_html_guide
from engine.verify import verify_html_guide


class TestHtmlGuide(unittest.TestCase):
    def test_generates_offline_self_contained_html_for_all_templates(self):
        samples = [
            {
                "template": "language_course",
                "seriesTitle": "Dutch A0",
                "episodeNumber": 1,
                "title": "Basic Greetings",
                "subtitle": "Learn everyday Dutch.",
                "soundBridges": [{"sourceAnchor": "J", "targetSound": "G", "exampleTarget": "Goedemorgen", "exampleSource": "Good morning", "bridgeTip": "Soft throat sound"}],
                "phrases": [{"category": "GREETING", "targetText": "Goedemorgen", "sourceText": "Good morning", "literalGloss": "Good-morning", "grammarTip": "Used before noon", "blocks": [{"role": "TIME", "target": "Goedemorgen", "gloss": "Good morning"}]}],
                "challenges": [{"promptSource": "Say Good morning", "hint": "Goede...", "answerTarget": "Goedemorgen"}],
                "culturalTip": {"keyword": "graag", "meaning": "gladly", "title": "Use graag", "body": "Makes requests polite."},
            },
            {
                "template": "checklist_guide",
                "seriesTitle": "First 30 Days",
                "episodeNumber": 1,
                "title": "Register at Gemeente",
                "subtitle": "Within 5 days.",
                "deadline": "Within 5 days",
                "requirements": [{"badge": "ID", "title": "Passport", "detail": "Bring original."}],
                "keyTerms": [{"term": "BSN", "pronunciationTip": "Bay-Ess-En", "meaning": "Citizen ID", "context": "Required for banking."}],
                "quiz": {"question": "Deadline?", "options": ["5 days", "30 days", "90 days"], "correctIndex": 0, "explanation": "Within 5 days."},
            },
            {
                "template": "explainer",
                "seriesTitle": "Visual Explainers",
                "episodeNumber": 1,
                "title": "How AI Agents Work",
                "subtitle": "Perceive, plan, act, verify.",
                "hookStat": "LLM + Tools = Agent",
                "concepts": [{"tag": "PILLAR 1", "title": "Planning", "summary": "Break tasks down.", "highlight": "Step by step"}],
                "examples": [{"label": "EX 1", "scenario": "Video Factory", "outcome": "Renders 1080p automatically."}],
                "takeaway": {"headline": "Verify everything", "body": "Add deterministic checks.", "actionItem": "Run unit tests."},
                "quiz": {"question": "What enables self-correction?", "options": ["Verification Loop", "Font", "Static text"], "correctIndex": 0, "explanation": "Real tool outputs."},
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for idx, ep in enumerate(samples):
                out = Path(tmp) / f"guide_{idx}.html"
                write_interactive_html_guide(ep, out)
                self.assertEqual(verify_html_guide(out), [])


if __name__ == "__main__":
    unittest.main()
