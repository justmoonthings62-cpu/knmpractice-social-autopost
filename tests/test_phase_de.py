import tempfile
import unittest
import zipfile
from pathlib import Path

from engine.cloud_tools import deterministic_route_template
from engine.export_bundle import export_study_pack_zip
from engine.social_calendar import export_social_calendar_csv
from studio.server import _scan_series_catalog


class TestPhaseDE(unittest.TestCase):
    def test_deterministic_auto_router(self):
        self.assertEqual(deterministic_route_template("Instagram carousel for Dutch food"), "social_carousel")
        self.assertEqual(deterministic_route_template("DUO Lezen A2 mock exam"), "exam_drill")
        self.assertEqual(deterministic_route_template("First 30 days BSN checklist"), "checklist_guide")
        self.assertEqual(deterministic_route_template("Dutch phrases for beginners"), "language_course")
        self.assertEqual(deterministic_route_template("How DNS works"), "explainer")

    def test_studio_catalog_scan(self):
        cat = _scan_series_catalog()
        self.assertGreaterEqual(len(cat), 18)
        total_eps = sum(s["episodeCount"] for s in cat)
        self.assertGreaterEqual(total_eps, 533)

    def test_social_calendar_and_study_pack_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_out, count = export_social_calendar_csv(Path(tmp) / "cal.csv", days=30)
            self.assertTrue(csv_out.exists())
            self.assertGreaterEqual(count, 1)

        zip_path, guide_count = export_study_pack_zip("inburgering_lezen_a2")
        self.assertTrue(zip_path.exists())
        self.assertGreaterEqual(guide_count, 1)
        with zipfile.ZipFile(zip_path) as zf:
            self.assertIn("index.html", zf.namelist())


if __name__ == "__main__":
    unittest.main()
