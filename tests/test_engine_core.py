import tempfile
import time
import unittest
from pathlib import Path

from engine.config import get_episode_spec, list_series_ids, load_series
from engine.llm import select_model_waterfall
from engine.ner import extract_visual_triggers
from engine.research import _normalize_search_query, format_research_brief, score_signal
from engine.run_pipeline import detect_hardware_profile
from engine.source_loader import chunk_text, cosine_similarity, load_source_document
from engine.verify import verify_html_guide, verify_srt


class TestEngineCore(unittest.TestCase):
    def test_all_ported_series_configs_load_cleanly(self):
        ids = list_series_ids()
        for expected in ("dutch_a0_en", "spanish_dutch_a0", "first_30_days_nl", "general_explainer_demo"):
            self.assertIn(expected, ids)
            cfg = load_series(expected)
            ep1 = get_episode_spec(cfg, 1)
            self.assertEqual(ep1["episodeNumber"], 1)
            self.assertTrue(ep1["title"])

    def test_source_document_loader(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "notes.md"
            doc.write_text("# My Notes\nKey point one.\n", encoding="utf-8")
            loaded = load_source_document(doc)
            self.assertIn("Key point one.", loaded)

    def test_research_query_normalization_and_scoring(self):
        q = _normalize_search_query("Tus Primeros Sonidos en Neerlandés (G, H, V, W y UI)")
        self.assertNotIn("(", q)
        self.assertLessEqual(len(q.split()), 5)

        now = time.time()
        recent_high = score_signal({"engagement": 500, "createdUtc": now - 86400}, now)
        old_low = score_signal({"engagement": 5, "createdUtc": now - 28 * 86400}, now)
        self.assertGreater(recent_high, old_low)

        brief = format_research_brief({
            "topic": "dutch",
            "sources": ["reddit/r/learndutch"],
            "signals": [{"source": "reddit/r/learndutch", "title": "How to practice Dutch?", "score": 88.5, "upvotes": 42}],
        })
        self.assertIn("COMMERCIAL-SAFE RULE", brief)

    def test_ner_triggers_and_hardware_profile(self):
        triggers = extract_visual_triggers("Ik neem de trein naar Amsterdam en drink koffie.", lang="nl")
        cats = {t["category"] for t in triggers}
        self.assertTrue({"TRANSPORT", "FOOD", "LOC"} & cats)

        ncpu, ram_gb, prep_w, rend_w, conc = detect_hardware_profile()
        self.assertGreaterEqual(ncpu, 1)
        self.assertGreater(ram_gb, 0)
        self.assertGreaterEqual(prep_w, 1)
        self.assertGreaterEqual(rend_w, 1)
        self.assertGreaterEqual(conc, 2)

    def test_verify_catches_invalid_html_and_srt(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_html = Path(tmp) / "bad.html"
            bad_html.write_text('<script src="https://cdn.example.com/app.js"></script>', encoding="utf-8")
            issues = verify_html_guide(bad_html)
            self.assertTrue(any("CDN" in i for i in issues))

            bad_srt = Path(tmp) / "bad.srt"
            bad_srt.write_text("1\n00:00:05,000 --> 00:00:02,000\nOops\n", encoding="utf-8")
            self.assertTrue(len(verify_srt(bad_srt)) > 0)

    def test_free_tier_waterfall_and_rag_math(self):
        hv = select_model_waterfall("high_volume")
        self.assertEqual(hv[0], "gemini-3.5-flash-lite")
        self.assertIn("gemma-4-31b-it", hv)
        self.assertNotIn("gemini-2.0-flash", hv)

        chunks = chunk_text("Para one.\n\n" * 150, chunk_size=300, overlap=50)
        self.assertGreater(len(chunks), 3)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0)


if __name__ == "__main__":
    unittest.main()
