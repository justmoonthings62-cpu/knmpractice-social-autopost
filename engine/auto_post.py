#!/usr/bin/env python3
"""
$0 Commercial-Safe (MIT) Instagram & Facebook Auto-Poster via Official Meta Graph API.

Supports:
  - Single-photo posts (1 slide) & Multi-slide carousels (2-10 slides) in unified 4:5 (1080x1350)
  - Instagram Graph API (child containers -> CAROUSEL container -> media_publish)
  - Facebook Pages API (unpublished photos -> attached_media feed post -> automatic First Comment with link)
  - Zero external Python dependencies (pure stdlib urllib)
  - Designed to run unattended via GitHub Actions cron while your laptop is off
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    from .config import OUTPUT_DIR, ROOT_DIR
except ImportError:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = ROOT_DIR / "output"

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
DEFAULT_QUEUE_PATH = ROOT_DIR / "social_queue.json"
SOCIAL_POSTS_DIR = ROOT_DIR / "social_posts"


def parse_caption_file(caption_path: Path) -> tuple[str, str]:
    """
    Extract (main_caption_without_urls, pinned_first_comment) from caption_and_alt_text.txt.
    """
    raw = caption_path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^===\s*(.+?)\s*===\s*$", raw)
    # sections: [pre, header1, body1, header2, body2, ...]
    main_caption = ""
    first_comment = ""
    for i in range(1, len(sections) - 1, 2):
        hdr = sections[i].upper()
        body = sections[i + 1].strip()
        if ("INSTAGRAM" in hdr or "FACEBOOK POST" in hdr) and not main_caption:
            main_caption = body
        elif "FIRST COMMENT" in hdr and not first_comment:
            first_comment = body

    if not main_caption:
        main_caption = raw.strip()
    if not first_comment:
        first_comment = "Practice free KNM & Inburgering A2 mock questions here: https://knmpractice.nl"
    return main_caption, first_comment


def build_public_media_url(rel_path: str, *, base_url: str = "", repo: str = "", branch: str = "main") -> str:
    """Build a public HTTPS URL for a slide PNG (required by Meta Graph API)."""
    clean_rel = rel_path.lstrip("/")
    encoded_rel = "/".join(urllib.parse.quote(part) for part in clean_rel.split("/"))
    if base_url:
        return f"{base_url.rstrip('/')}/{encoded_rel}"
    if repo:
        return f"https://raw.githubusercontent.com/{repo}/{branch}/{encoded_rel}"
    return f"https://raw.githubusercontent.com/OWNER/REPO/{branch}/{encoded_rel}"


def init_or_sync_queue(
    queue_path: Path = DEFAULT_QUEUE_PATH,
    *,
    only_dir: Path | None = None,
    reset: bool = False,
) -> dict[str, Any]:
    """Scan output/*/social/* packs and add any new packs to social_queue.json without duplicating."""
    existing: dict[str, Any] = {"version": 1, "items": []}
    if queue_path.exists() and not reset:
        existing = json.loads(queue_path.read_text(encoding="utf-8"))

    by_id = {item["id"]: item for item in existing.get("items", [])}
    pack_dirs: list[Path] = []
    if only_dir:
        pack_dirs = [only_dir.resolve()]
    else:
        for manifest_file in sorted(OUTPUT_DIR.glob("*/social/*/social_manifest.json")):
            pack_dirs.append(manifest_file.parent.resolve())

    added = 0
    for pdir in pack_dirs:
        ig_dir = pdir / "ig_4x5"
        cap_file = pdir / "caption_and_alt_text.txt"
        if not ig_dir.exists() or not cap_file.exists():
            continue
        slide_pngs = sorted(ig_dir.glob("slide_*.png"))
        if not slide_pngs:
            continue
        post_id = pdir.name
        if post_id in by_id:
            continue
        caption, first_comment = parse_caption_file(cap_file)
        # Copy only queued 4:5 PNGs into tracked social_posts/<post_id>/ (keeps output/ gitignored)
        dest_dir = SOCIAL_POSTS_DIR / post_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        rel_slides: list[str] = []
        for p in slide_pngs[:10]:
            dst_png = dest_dir / p.name
            shutil.copy2(p, dst_png)
            rel_slides.append(dst_png.resolve().relative_to(ROOT_DIR.resolve()).as_posix())
        rel_pack = dest_dir.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
        by_id[post_id] = {
            "id": post_id,
            "packDir": rel_pack,
            "slideCount": len(rel_slides),
            "slides": rel_slides,
            "caption": caption,
            "firstComment": first_comment,
            "scheduledDate": None,
            "status": "pending",
            "postedAt": None,
            "igMediaId": None,
            "fbPostId": None,
            "fbCommentId": None,
        }
        added += 1

    queue_data = {
        "version": 1,
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "items": list(by_id.values()),
    }
    queue_path.write_text(json.dumps(queue_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"queuePath": str(queue_path), "total": len(queue_data["items"]), "added": added}


def _is_transient_meta_error(http_code: int, body: str) -> bool:
    """Return True when a Meta Graph API HTTP failure is transient and safe to retry."""
    if http_code >= 500 or http_code == 429:
        return True
    try:
        err = json.loads(body).get("error", {})
        if isinstance(err, dict):
            if err.get("is_transient") is True:
                return True
            if err.get("code") in (1, 2, 4, 17):
                return True
            if "unexpected error" in str(err.get("message", "")).lower():
                return True
    except Exception:
        pass
    return False


def _graph_request(
    method: str,
    endpoint: str,
    params: dict[str, Any],
    *,
    max_attempts: int = 4,
    base_delay_s: float = 2.0,
) -> dict[str, Any]:
    """Execute a Meta Graph API HTTP request using stdlib urllib with transient retry backoff."""
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    encoded = urllib.parse.urlencode(params).encode("utf-8")
    for attempt in range(1, max_attempts + 1):
        if method.upper() == "GET":
            req = urllib.request.Request(f"{url}?{encoded.decode('utf-8')}", method="GET")
        else:
            req = urllib.request.Request(url, data=encoded, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if attempt < max_attempts and _is_transient_meta_error(exc.code, body):
                delay = base_delay_s * (2 ** (attempt - 1))
                print(f"  ⏳ Transient Meta API error ({exc.code}) on {endpoint} (attempt {attempt}/{max_attempts}); retrying in {delay:.1f}s...")
                time.sleep(delay)
                continue
            raise RuntimeError(f"Meta Graph API error ({exc.code}) on {endpoint}: {body}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt < max_attempts:
                delay = base_delay_s * (2 ** (attempt - 1))
                print(f"  ⏳ Network timeout/error on {endpoint} (attempt {attempt}/{max_attempts}); retrying in {delay:.1f}s...")
                time.sleep(delay)
                continue
            raise RuntimeError(f"Meta Graph API network error on {endpoint}: {exc}") from exc
    raise RuntimeError(f"Meta Graph API failed after {max_attempts} attempts on {endpoint}")


def _wait_ig_container(container_id: str, token: str, timeout_s: int = 60) -> None:
    """Poll Instagram media container until status_code == FINISHED."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        res = _graph_request("GET", container_id, {"fields": "status_code", "access_token": token})
        status = res.get("status_code", "")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container {container_id} failed with status={status}: {res}")
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for Instagram container {container_id} to finish processing.")


def publish_to_instagram(
    ig_user_id: str,
    token: str,
    image_urls: list[str],
    caption: str,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Publish a 1-slide photo or 2-10 slide carousel to Instagram via Graph API."""
    if not image_urls:
        raise ValueError("image_urls cannot be empty")

    if len(image_urls) == 1:
        plan = {
            "platform": "instagram",
            "mode": "single_photo",
            "steps": [
                {"endpoint": f"{ig_user_id}/media", "image_url": image_urls[0], "caption": caption},
                {"endpoint": f"{ig_user_id}/media_publish"},
            ],
        }
        if dry_run:
            return {**plan, "dryRun": True, "id": "DRY_RUN_IG_SINGLE"}
        c = _graph_request("POST", f"{ig_user_id}/media", {
            "image_url": image_urls[0],
            "caption": caption,
            "access_token": token,
        })
        cid = c["id"]
        _wait_ig_container(cid, token)
        pub = _graph_request("POST", f"{ig_user_id}/media_publish", {
            "creation_id": cid,
            "access_token": token,
        })
        return {"platform": "instagram", "mode": "single_photo", "id": pub["id"]}

    # Multi-slide carousel (2-10 slides)
    plan = {
        "platform": "instagram",
        "mode": "carousel",
        "slideCount": len(image_urls),
        "steps": [
            {"endpoint": f"{ig_user_id}/media", "is_carousel_item": True, "image_urls": image_urls},
            {"endpoint": f"{ig_user_id}/media", "media_type": "CAROUSEL", "caption": caption},
            {"endpoint": f"{ig_user_id}/media_publish"},
        ],
    }
    if dry_run:
        return {**plan, "dryRun": True, "id": "DRY_RUN_IG_CAROUSEL"}

    child_ids: list[str] = []
    for u in image_urls[:10]:
        child = _graph_request("POST", f"{ig_user_id}/media", {
            "image_url": u,
            "is_carousel_item": "true",
            "access_token": token,
        })
        _wait_ig_container(child["id"], token)
        child_ids.append(child["id"])

    parent = _graph_request("POST", f"{ig_user_id}/media", {
        "media_type": "CAROUSEL",
        "children": ",".join(child_ids),
        "caption": caption,
        "access_token": token,
    })
    _wait_ig_container(parent["id"], token)
    pub = _graph_request("POST", f"{ig_user_id}/media_publish", {
        "creation_id": parent["id"],
        "access_token": token,
    })
    permalink = ""
    username = ""
    try:
        info = _graph_request("GET", pub["id"], {"fields": "permalink,username", "access_token": token})
        permalink = info.get("permalink", "")
        username = info.get("username", "")
    except Exception:
        pass
    print(f"  ✅ Instagram carousel live: id={pub['id']} user=@{username or 'unknown'} url={permalink or 'n/a'}")
    return {"platform": "instagram", "mode": "carousel", "id": pub["id"], "username": username, "permalink": permalink, "children": child_ids}


def publish_to_facebook(
    fb_page_id: str,
    token: str,
    image_urls: list[str],
    caption: str,
    first_comment: str = "",
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Publish a 1-slide photo or 2-10 slide multi-photo post to a Facebook Page,
    then automatically drop `first_comment` (with https://knmpractice.nl) as the first comment.
    """
    if not image_urls:
        raise ValueError("image_urls cannot be empty")

    if len(image_urls) == 1:
        if dry_run:
            return {
                "platform": "facebook",
                "mode": "single_photo",
                "dryRun": True,
                "postId": "DRY_RUN_FB_SINGLE",
                "commentId": "DRY_RUN_FB_COMMENT" if first_comment else None,
                "caption": caption,
                "firstComment": first_comment,
                "imageUrl": image_urls[0],
            }
        res = _graph_request("POST", f"{fb_page_id}/photos", {
            "url": image_urls[0],
            "message": caption,
            "published": "true",
            "access_token": token,
        })
        post_id = res.get("post_id") or res["id"]
    else:
        if dry_run:
            return {
                "platform": "facebook",
                "mode": "multi_photo",
                "slideCount": len(image_urls),
                "dryRun": True,
                "postId": "DRY_RUN_FB_MULTI",
                "commentId": "DRY_RUN_FB_COMMENT" if first_comment else None,
                "caption": caption,
                "firstComment": first_comment,
                "imageUrls": image_urls,
            }
        media_ids: list[str] = []
        for u in image_urls[:10]:
            up = _graph_request("POST", f"{fb_page_id}/photos", {
                "url": u,
                "published": "false",
                "access_token": token,
            })
            media_ids.append(up["id"])
        feed_params: dict[str, Any] = {
            "message": caption,
            "access_token": token,
        }
        for idx, mid in enumerate(media_ids):
            feed_params[f"attached_media[{idx}]"] = json.dumps({"media_fbid": mid})
        res = _graph_request("POST", f"{fb_page_id}/feed", feed_params)
        post_id = res["id"]

    comment_id: str | None = None
    if first_comment:
        try:
            c_res = _graph_request("POST", f"{post_id}/comments", {
                "message": first_comment,
                "access_token": token,
            })
            comment_id = c_res.get("id")
        except Exception as exc:
            print(f"  ⚠ Facebook post published ({post_id}), but first comment skipped (add pages_manage_engagement to enable): {exc}")

    return {
        "platform": "facebook",
        "mode": "single_photo" if len(image_urls) == 1 else "multi_photo",
        "postId": post_id,
        "commentId": comment_id,
    }


def pick_next_due_item(
    queue_data: dict[str, Any],
    today_iso: str | None = None,
    posted_ids: set[str] | None = None,
) -> dict[str, Any] | None:
    """Return the first pending item whose scheduledDate is None or <= today (YYYY-MM-DD) and not in posted_ids."""
    today = today_iso or dt.date.today().isoformat()
    done = posted_ids or set()
    for item in queue_data.get("items", []):
        if item.get("status") != "pending" or item.get("id") in done:
            continue
        sched = item.get("scheduledDate")
        if not sched or str(sched) <= today:
            return item
    return None


def publish_next(
    queue_path: Path = DEFAULT_QUEUE_PATH,
    *,
    dry_run: bool = False,
    platforms: list[str] | None = None,
    state_file: Path | None = None,
) -> dict[str, Any]:
    """Publish the next due pending post in social_queue.json to Instagram & Facebook."""
    if not queue_path.exists():
        raise FileNotFoundError(f"Queue file not found: {queue_path}. Run with --init-queue first.")

    queue_data = json.loads(queue_path.read_text(encoding="utf-8"))
    state_data: dict[str, Any] = {"posted": {}}
    if state_file and state_file.exists():
        state_data = json.loads(state_file.read_text(encoding="utf-8"))
    posted_ids = set(state_data.get("posted", {}).keys())

    item = pick_next_due_item(queue_data, posted_ids=posted_ids)
    if not item:
        print("ℹ️ No pending posts due in social_queue.json.")
        return {"status": "idle", "published": False}

    target_platforms = platforms or ["instagram", "facebook"]
    fallback_token = os.environ.get("META_ACCESS_TOKEN", "").strip()
    ig_token = os.environ.get("IG_ACCESS_TOKEN", "").strip() or fallback_token
    fb_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip() or fallback_token
    ig_user_id = os.environ.get("IG_ACCOUNT_ID", "").strip() or os.environ.get("IG_USER_ID", "").strip()
    fb_page_id = os.environ.get("FB_PAGE_ID", "").strip()
    base_url = os.environ.get("PUBLIC_MEDIA_BASE_URL", "").strip()
    repo = os.environ.get("MEDIA_REPO", "").strip() or os.environ.get("GITHUB_REPOSITORY", "").strip()
    branch = os.environ.get("MEDIA_BRANCH", "").strip() or os.environ.get("GITHUB_REF_NAME", "main").strip() or "main"

    image_urls = [
        build_public_media_url(s, base_url=base_url, repo=repo, branch=branch)
        for s in item["slides"]
    ]
    print(f"🚀 Publishing [{item['id']}] ({len(image_urls)} slide(s), dry_run={dry_run})...")

    result: dict[str, Any] = {"id": item["id"], "dryRun": dry_run, "imageUrls": image_urls}
    if "instagram" in target_platforms:
        if not dry_run and (not ig_token or not ig_user_id):
            raise RuntimeError("Missing IG_ACCESS_TOKEN/META_ACCESS_TOKEN or IG_ACCOUNT_ID/IG_USER_ID.")
        ig_res = publish_to_instagram(
            ig_user_id or "IG_ACCOUNT_ID",
            ig_token,
            image_urls,
            item["caption"],
            dry_run=dry_run,
        )
        result["instagram"] = ig_res

    if "facebook" in target_platforms:
        if not dry_run and (not fb_token or not fb_page_id):
            raise RuntimeError("Missing FB_PAGE_ACCESS_TOKEN/META_ACCESS_TOKEN or FB_PAGE_ID.")
        fb_res = publish_to_facebook(
            fb_page_id or "FB_PAGE_ID",
            fb_token,
            image_urls,
            item["caption"],
            first_comment=item.get("firstComment", ""),
            dry_run=dry_run,
        )
        result["facebook"] = fb_res

    if not dry_run:
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        record = {
            "postedAt": now_iso,
            "igMediaId": result.get("instagram", {}).get("id"),
            "fbPostId": result.get("facebook", {}).get("postId"),
            "fbCommentId": result.get("facebook", {}).get("commentId"),
        }
        if state_file:
            state_data.setdefault("posted", {})[item["id"]] = record
            state_data["updatedAt"] = now_iso
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(state_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            item["status"] = "posted"
            item.update(record)
            queue_data["updatedAt"] = now_iso
            queue_path.write_text(json.dumps(queue_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✅ Posted [{item['id']}] -> IG={record['igMediaId']} | FB={record['fbPostId']} (comment={record['fbCommentId']})")
    else:
        print(f"🧪 DRY RUN complete for [{item['id']}] ({len(image_urls)} slides). No live API calls made.")

    return result


def check_accounts() -> None:
    """Read-only diagnostic: print connected Instagram @username + last 3 post permalinks, and Facebook Page name."""
    fallback = os.environ.get("META_ACCESS_TOKEN", "").strip()
    ig_tok = os.environ.get("IG_ACCESS_TOKEN", "").strip() or fallback
    fb_tok = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip() or fallback
    ig_id = os.environ.get("IG_ACCOUNT_ID", "").strip() or os.environ.get("IG_USER_ID", "").strip()
    fb_id = os.environ.get("FB_PAGE_ID", "").strip()

    if ig_tok and ig_id:
        ig_info = _graph_request("GET", ig_id, {"fields": "username,name,media_count", "access_token": ig_tok})
        print(f"Instagram account: @{ig_info.get('username')} ({ig_info.get('name')}) | media_count={ig_info.get('media_count')}")
        media = _graph_request("GET", f"{ig_id}/media", {"fields": "id,media_type,timestamp,permalink,caption", "limit": "3", "access_token": ig_tok})
        for m in media.get("data", []):
            cap_preview = str(m.get("caption", "")).splitlines()[0][:60] if m.get("caption") else ""
            print(f"  - [{m.get('media_type')}] {m.get('timestamp')} | {m.get('permalink')} | {cap_preview}")
    if fb_tok and fb_id:
        fb_info = _graph_request("GET", fb_id, {"fields": "name,link", "access_token": fb_tok})
        print(f"Facebook Page: {fb_info.get('name')} ({fb_info.get('link')})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Meta Graph API Auto-Poster for Instagram & Facebook ($0)")
    parser.add_argument("--init-queue", action="store_true", help="Scan output/*/social/* and populate social_queue.json")
    parser.add_argument("--only-dir", type=str, default="", help="Only enqueue a specific social pack directory")
    parser.add_argument("--reset-queue", action="store_true", help="Rebuild social_queue.json from scratch")
    parser.add_argument("--publish-next", action="store_true", help="Publish the next pending post to IG & FB")
    parser.add_argument("--check-accounts", action="store_true", help="Read-only: print connected IG @username, recent permalinks, and FB Page")
    parser.add_argument("--dry-run", action="store_true", help="Validate payloads & URLs without calling Meta API")
    parser.add_argument("--queue", type=str, default=str(DEFAULT_QUEUE_PATH), help="Path to social_queue.json")
    parser.add_argument("--state-file", type=str, default="", help="Optional external posted-state JSON (for cross-repo workflows)")
    args = parser.parse_args()

    if args.check_accounts:
        check_accounts()
        return

    qpath = Path(args.queue)
    if args.init_queue:
        res = init_or_sync_queue(
            qpath,
            only_dir=Path(args.only_dir) if args.only_dir else None,
            reset=args.reset_queue,
        )
        print(f"✅ Queue synced: {res['total']} total item(s) ({res['added']} added) -> {res['queuePath']}")
        return

    if args.publish_next:
        res = publish_next(
            qpath,
            dry_run=args.dry_run,
            state_file=Path(args.state_file) if args.state_file else None,
        )
        if args.dry_run:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
