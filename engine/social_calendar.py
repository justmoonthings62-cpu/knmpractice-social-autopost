#!/usr/bin/env python3
"""
30-Day Multi-Platform Social Posting Calendar Exporter (Phase E — $0, MIT-clean).
Scans output/*/social/* (IG/FB carousels) and output/*/shorts/* (9:16 Reels/Shorts/TikTok)
and exports a ready-to-schedule CSV (Meta Business Suite / Buffer / Metricool compatible).

Usage:
  python3 engine/social_calendar.py --days 30 --out output/social_calendar_30d.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import OUTPUT_DIR


def _read_caption_snippet(path: Path, max_len: int = 600) -> str:
    if not path.exists():
        return ""
    txt = path.read_text(encoding="utf-8", errors="replace").strip()
    return txt[:max_len]


def collect_social_assets(output_root: Path | None = None) -> list[dict[str, Any]]:
    root = output_root or OUTPUT_DIR
    rows: list[dict[str, Any]] = []
    if not root.exists():
        return rows

    # 1. Carousels (IG 4:5, IG 3:4, FB 1:1)
    for manifest_path in sorted(root.glob("*/social/*/social_manifest.json")):
        pack_dir = manifest_path.parent
        series_id = pack_dir.parent.parent.name
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        caption = _read_caption_snippet(pack_dir / manifest.get("captionFile", "caption_and_alt_text.txt"))
        for fmt, slides in (manifest.get("formats") or {}).items():
            platform = "Instagram Carousel" if fmt.startswith("ig") else "Facebook Carousel"
            media_paths = "; ".join(str((pack_dir / s["file"]).resolve()) for s in slides)
            rows.append({
                "platform": platform,
                "format": fmt,
                "series": series_id,
                "title": manifest.get("title", pack_dir.name),
                "slideCount": len(slides),
                "mediaFiles": media_paths,
                "caption": caption,
            })

    # 2. 9:16 Vertical Shorts / Reels / TikTok
    for mp4_path in sorted(root.glob("*/shorts/*_short_9x16.mp4")):
        series_id = mp4_path.parent.parent.name
        cap_path = mp4_path.with_name(f"{mp4_path.stem}_caption.txt")
        caption = _read_caption_snippet(cap_path)
        rows.append({
            "platform": "IG Reels / YT Shorts / TikTok",
            "format": "9x16_mp4",
            "series": series_id,
            "title": mp4_path.stem,
            "slideCount": 1,
            "mediaFiles": str(mp4_path.resolve()),
            "caption": caption,
        })

    return rows


def export_social_calendar_csv(
    out_csv: Path,
    *,
    days: int = 30,
    posts_per_day: int = 2,
    start_date: dt.date | None = None,
    output_root: Path | None = None,
) -> tuple[Path, int]:
    assets = collect_social_assets(output_root=output_root)
    base_day = start_date or dt.date.today()
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    slots = ["09:00", "18:00", "13:00"]
    scheduled: list[dict[str, Any]] = []
    max_posts = max(1, days * max(1, posts_per_day))

    for idx, asset in enumerate(assets[:max_posts]):
        day_offset = idx // max(1, posts_per_day)
        slot_time = slots[idx % len(slots)]
        post_date = (base_day + dt.timedelta(days=day_offset)).isoformat()
        scheduled.append({
            "scheduledDate": post_date,
            "scheduledTime": slot_time,
            **asset,
        })

    fieldnames = ["scheduledDate", "scheduledTime", "platform", "format", "series", "title", "slideCount", "mediaFiles", "caption"]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(scheduled)

    return out_csv, len(scheduled)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--posts-per-day", type=int, default=2)
    parser.add_argument("--out", type=str, default=str(OUTPUT_DIR / "social_calendar_30d.csv"))
    args = parser.parse_args()

    out_path, count = export_social_calendar_csv(Path(args.out), days=args.days, posts_per_day=args.posts_per_day)
    print(f"✅ Exported {count} scheduled social post(s) -> {out_path}")


if __name__ == "__main__":
    main()
