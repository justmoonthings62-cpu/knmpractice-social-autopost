import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from engine.social import _pick_sticker
from engine.stickers import (
    FLUENT_3D_CATALOG,
    STICKERS_DIR,
    generate_procedural_raw,
    make_diecut_sticker,
)


class TestStickerGenerator(unittest.TestCase):
    def test_procedural_and_diecut_pipeline_produces_transparent_512_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = generate_procedural_raw("cross", Path(tmp) / "raw.png")
            out = make_diecut_sticker(raw, Path(tmp) / "diecut.png", remove_white_bg=False)
            self.assertTrue(out.exists())
            im = Image.open(out)
            self.assertEqual(im.mode, "RGBA")
            self.assertEqual(im.size, (512, 512))
            # Corner pixel must be fully transparent
            self.assertEqual(im.getpixel((0, 0))[3], 0)

    def test_curriculum_pack_manifest_and_all_16_pngs_exist(self):
        manifest_path = STICKERS_DIR / "pack_manifest.json"
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(manifest["stickerCount"], len(FLUENT_3D_CATALOG))
        self.assertIn("Commercial-Safe", manifest["commercialSafePolicy"])
        for slug in FLUENT_3D_CATALOG:
            self.assertTrue((STICKERS_DIR / f"{slug}.png").exists(), f"Missing sticker: {slug}.png")

    def test_social_sticker_router_maps_curriculum_topics(self):
        self.assertEqual(_pick_sticker("Master Dutch Waste Bins"), "stickers/recycling.png")
        self.assertEqual(_pick_sticker("NS Train OV-chipkaart Guide"), "stickers/train_ns.png")
        self.assertEqual(_pick_sticker("Eigen Risico Deductible"), "stickers/money_tax.png")
        self.assertEqual(_pick_sticker("Luisteren A2 Audio Tips"), "stickers/headphones_listen.png")
        self.assertEqual(_pick_sticker("Schrijven A2 Formal Email"), "stickers/mail_duo.png")
        self.assertEqual(_pick_sticker("Any Topic", "cta"), "stickers/exam_pass.png")


if __name__ == "__main__":
    unittest.main()
