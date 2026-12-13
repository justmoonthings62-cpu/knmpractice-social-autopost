import tempfile
import unittest
from pathlib import Path

from engine.diagrams import (
    render_comparison_svg,
    render_flow_svg,
    render_timeline_svg,
    render_tree_svg,
    validate_svg_qa,
)


class TestDiagrams(unittest.TestCase):
    def test_all_four_svg_layouts_pass_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            p1 = render_comparison_svg(
                [{"badge": "A", "fromText": "Hello", "toText": "Hallo", "note": "Greeting"}],
                d / "cmp.svg",
                1,
            )
            p2 = render_flow_svg(
                [{"badge": "STEP 1", "title": "Start", "detail": "Do X", "subdetail": "Quickly"}],
                d / "flow.svg",
                2,
            )
            p3 = render_timeline_svg(
                [{"badge": "DAY 1", "title": "Arrive", "detail": "Register", "subdetail": "Gemeente"}],
                d / "timeline.svg",
                3,
            )
            p4 = render_tree_svg(
                "Dutch Word Order",
                [{"badge": "RULE 1", "title": "V2 Rule", "detail": "Verb in position 2"}],
                d / "tree.svg",
                4,
            )
            for path in (p1, p2, p3, p4):
                self.assertTrue(path.exists())
                self.assertEqual(validate_svg_qa(path.read_text(encoding="utf-8")), [])

    def test_qa_rejects_tiny_font_and_broken_xml(self):
        tiny_svg = '<svg viewBox="0 0 100 100"><text font-size="8">Tiny</text></svg>'
        issues = validate_svg_qa(tiny_svg)
        self.assertTrue(any("Font size too small" in i for i in issues))
        self.assertTrue(any("XML parse error" in i for i in validate_svg_qa("<svg><broken>")))


if __name__ == "__main__":
    unittest.main()
