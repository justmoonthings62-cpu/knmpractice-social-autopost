import tempfile
import unittest
from pathlib import Path

from engine.config import load_series
from engine.localize_series import INBURGERING_SERIES_IDS, localize_series_config
from engine.social import write_social_captions


class TestPhaseC(unittest.TestCase):
    def test_all_seven_spanish_inburgering_series_load_cleanly(self):
        total = 0
        for sid in INBURGERING_SERIES_IDS:
            cfg = load_series(f"{sid}_es")
            self.assertEqual(cfg["sourceLang"], "es")
            self.assertEqual(cfg["sourceLanguageName"], "Spanish")
            self.assertEqual(cfg["voices"]["source"], "es-MX-DaliaNeural")
            self.assertIn("es", cfg["seo"]["regions"])
            total += len(cfg["episodes"])
        self.assertEqual(total, 160)

    def test_localize_to_turkish_and_french_in_memory(self):
        base = load_series("inburgering_lezen_a2")
        tr = localize_series_config(base, "tr")
        self.assertEqual(tr["seriesId"], "inburgering_lezen_a2_tr")
        self.assertEqual(tr["voices"]["source"], "tr-TR-EmelNeural")
        fr = localize_series_config(base, "fr")
        self.assertEqual(fr["seriesId"], "inburgering_lezen_a2_fr")
        self.assertEqual(fr["voices"]["source"], "fr-FR-DeniseNeural")

    def test_spanish_social_caption_generation(self):
        slides = [
            {"slideIndex": 1, "totalSlides": 2, "badge": "INICIO", "headline": "Guía Lezen A2"},
            {"slideIndex": 2, "totalSlides": 2, "badge": "FINAL", "headline": "Guarda esta guía"},
        ]
        ep = {"seriesId": "inburgering_lezen_a2_es", "title": "DUO Lezen A2", "subtitle": "Consejos clave"}
        with tempfile.TemporaryDirectory() as tmp:
            out = write_social_captions(slides, ep, Path(tmp) / "cap_es.txt")
            txt = out.read_text(encoding="utf-8")
            self.assertIn("ESPAÑOL", txt)
            self.assertIn("Guarda esta publicación", txt)


if __name__ == "__main__":
    unittest.main()
