import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from engine.auto_post import (
    _graph_request,
    build_public_media_url,
    parse_caption_file,
    pick_next_due_item,
    publish_next,
    publish_to_facebook,
    publish_to_instagram,
)


class TestAutoPost(unittest.TestCase):
    def test_parse_caption_file_separates_link_free_caption_and_first_comment(self):
        sample = (
            "=== INSTAGRAM & FACEBOOK POST (4:5 · 1080x1350 · LINK-FREE FOR MAX REACH) ===\n"
            "3 Dutch Healthcare Rules 👇\n\n#InburgeringA2 #KNMExam\n\n"
            "=== PINNED FIRST COMMENT (FACEBOOK) / LINK IN BIO (INSTAGRAM) ===\n"
            "Practice free here: https://knmpractice.nl\n\n"
            "=== ACCESSIBILITY & SEO ALT-TEXT (PER SLIDE) ===\nSlide 01: Cover\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "caption_and_alt_text.txt"
            p.write_text(sample, encoding="utf-8")
            cap, comment = parse_caption_file(p)
            self.assertIn("3 Dutch Healthcare Rules", cap)
            self.assertNotIn("https://", cap)
            self.assertIn("https://knmpractice.nl", comment)

    def test_public_media_url_builder_supports_github_raw_and_custom_base(self):
        gh = build_public_media_url("social_posts/ep1/slide_01.png", repo="user/repo", branch="main")
        self.assertEqual(gh, "https://raw.githubusercontent.com/user/repo/main/social_posts/ep1/slide_01.png")
        r2 = build_public_media_url("social_posts/ep1/slide_01.png", base_url="https://media.knmpractice.nl")
        self.assertEqual(r2, "https://media.knmpractice.nl/social_posts/ep1/slide_01.png")

    def test_dry_run_single_and_carousel_publish_and_schedule_picker(self):
        ig_single = publish_to_instagram("123", "tok", ["https://example.com/1.png"], "Hi", dry_run=True)
        self.assertEqual(ig_single["mode"], "single_photo")

        ig_car = publish_to_instagram("123", "tok", [f"https://example.com/{i}.png" for i in range(1, 7)], "Hi", dry_run=True)
        self.assertEqual(ig_car["mode"], "carousel")
        self.assertEqual(ig_car["slideCount"], 6)

        fb_car = publish_to_facebook(
            "456",
            "tok",
            [f"https://example.com/{i}.png" for i in range(1, 7)],
            "Hi",
            first_comment="https://knmpractice.nl",
            dry_run=True,
        )
        self.assertEqual(fb_car["mode"], "multi_photo")
        self.assertEqual(fb_car["commentId"], "DRY_RUN_FB_COMMENT")

        q = {
            "version": 1,
            "items": [
                {"id": "done1", "status": "posted", "scheduledDate": "2026-01-01"},
                {"id": "future1", "status": "pending", "scheduledDate": "2099-01-01"},
                {"id": "due1", "status": "pending", "scheduledDate": None, "slides": ["social_posts/a/slide_01.png"], "caption": "Test", "firstComment": "https://knmpractice.nl"},
            ],
        }
        picked = pick_next_due_item(q, today_iso="2026-12-13")
        self.assertIsNotNone(picked)
        self.assertEqual(picked["id"], "due1")

        with tempfile.TemporaryDirectory() as tmp:
            qfile = Path(tmp) / "social_queue.json"
            qfile.write_text(json.dumps(q), encoding="utf-8")
            res = publish_next(qfile, dry_run=True)
            self.assertEqual(res["id"], "due1")
            self.assertTrue(res["dryRun"])

    def test_graph_request_retries_transient_meta_errors_and_succeeds(self):
        attempts = 0
        transient_body = json.dumps({
            "error": {
                "message": "An unexpected error has occurred. Please retry your request later.",
                "type": "OAuthException",
                "is_transient": True,
                "code": 2,
            }
        }).encode("utf-8")

        class FakeOkResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"id": "17900001"}'

        def fake_urlopen(req, timeout=30):
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise urllib.error.HTTPError(
                    req.full_url,
                    500 if attempts == 1 else 400,
                    "Transient Meta Error",
                    hdrs=None,
                    fp=io.BytesIO(transient_body),
                )
            return FakeOkResp()

        with patch("engine.auto_post.urllib.request.urlopen", side_effect=fake_urlopen), patch("engine.auto_post.time.sleep"):
            res = _graph_request("POST", "12345/media", {"access_token": "tok"})

        self.assertEqual(res, {"id": "17900001"})
        self.assertEqual(attempts, 3)

    def test_graph_request_does_not_retry_permanent_client_errors(self):
        attempts = 0
        perm_body = json.dumps({
            "error": {
                "message": "Invalid OAuth access token.",
                "type": "OAuthException",
                "is_transient": False,
                "code": 190,
            }
        }).encode("utf-8")

        def fake_urlopen(req, timeout=30):
            nonlocal attempts
            attempts += 1
            raise urllib.error.HTTPError(
                req.full_url,
                400,
                "Bad Request",
                hdrs=None,
                fp=io.BytesIO(perm_body),
            )

        with patch("engine.auto_post.urllib.request.urlopen", side_effect=fake_urlopen), patch("engine.auto_post.time.sleep"):
            with self.assertRaises(RuntimeError):
                _graph_request("POST", "12345/media", {"access_token": "tok"})

        self.assertEqual(attempts, 1)


if __name__ == "__main__":
    unittest.main()
