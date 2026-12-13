#!/usr/bin/env python3
"""
Interactive Study-Pack ZIP Exporter for knmpractice.nl & Gumroad (Phase E — $0, MIT-clean).
Packages all offline *_study_guide.html files for a series + an auto-generated master
offline index.html hub into output/bundles/<series_id>_study_pack.zip.

Usage:
  python3 engine/export_bundle.py --series inburgering_lezen_a2
  python3 engine/export_bundle.py --series spanish_dutch_a0
"""

from __future__ import annotations

import argparse
import html
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import OUTPUT_DIR, load_series


def build_bundle_index_html(series_title: str, guide_files: list[Path]) -> str:
    items = "\n".join(
        f'<li><a href="{html.escape(f.name)}">{html.escape(f.stem.replace("_study_guide", "").replace("_", " "))}</a></li>'
        for f in guide_files
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(series_title)} — Offline Study Pack</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; background: #FAF7F2; color: #0F172A; margin: 0; padding: 36px 20px; }}
  .wrap {{ max-width: 860px; margin: 0 auto; background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 20px; padding: 32px; }}
  h1 {{ margin-top: 0; font-size: 32px; }}
  ul {{ list-style: none; padding: 0; display: grid; gap: 12px; }}
  a {{ display: block; padding: 14px 18px; border-radius: 12px; background: #F1F5F9; color: #3730A3; font-weight: 700; text-decoration: none; border: 1.5px solid #CBD5E1; }}
  a:hover {{ background: #EEF2FF; border-color: #4F46E5; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{html.escape(series_title)} — Interactive Study Pack</h1>
  <p>100% offline-ready interactive study guides ({len(guide_files)} lesson(s)). Click any lesson to open.</p>
  <ul>
    {items}
  </ul>
</div>
</body>
</html>
"""


def export_study_pack_zip(series_id: str, *, output_root: Path | None = None) -> tuple[Path, int]:
    root = output_root or OUTPUT_DIR
    series = load_series(series_id)
    series_out = root / series_id
    guides = sorted(series_out.glob("*_study_guide.html"))
    if not guides:
        raise FileNotFoundError(f"No *_study_guide.html files found in {series_out}")

    bundle_dir = root / "bundles"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    zip_path = bundle_dir / f"{series_id}_study_pack.zip"
    index_html = build_bundle_index_html(series["title"], guides)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", index_html.encode("utf-8"))
        for g in guides:
            zf.write(g, arcname=g.name)
    return zip_path, len(guides)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", required=True, help="Series ID to bundle into a downloadable ZIP")
    args = parser.parse_args()

    zip_path, count = export_study_pack_zip(args.series)
    print(f"✅ Exported {count} interactive study guide(s) + index.html -> {zip_path}")


if __name__ == "__main__":
    main()
