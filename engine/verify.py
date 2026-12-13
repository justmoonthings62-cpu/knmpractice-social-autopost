#!/usr/bin/env python3
"""
Deterministic Verification-Before-Completion Gate (inspired by obra/superpowers, MIT-clean).
Proves an episode's deliverables are intact, properly formatted, and commercially safe
BEFORE marking any episode or batch complete.

Usage:
  python3 engine/verify.py --series spanish_dutch_a0 --episode 1
  python3 engine/verify.py --series spanish_dutch_a0 --episode 1 --require-mp4
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import FFPROBE_BIN, OUTPUT_DIR, get_episode_spec, load_series


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_png_dimensions(path: Path) -> tuple[int, int]:
    """Read (width, height) directly from PNG IHDR header (zero external dependencies)."""
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG file: {path.name}")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def verify_srt(path: Path) -> list[str]:
    issues: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return [f"{path.name}: SRT file is empty"]

    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s+-->\s+(\d{2}):(\d{2}):(\d{2}),(\d{3})")
    matches = ts_re.findall(text)
    if not matches:
        return [f"{path.name}: No valid SRT timestamp ranges found"]

    prev_start = -1
    for idx, m in enumerate(matches, start=1):
        sh, sm, ss, sms, eh, em, es, ems = map(int, m)
        start_ms = ((sh * 60 + sm) * 60 + ss) * 1000 + sms
        end_ms = ((eh * 60 + em) * 60 + es) * 1000 + ems
        if end_ms <= start_ms:
            issues.append(f"{path.name} cue #{idx}: end <= start ({end_ms} <= {start_ms})")
        if start_ms < prev_start:
            issues.append(f"{path.name} cue #{idx}: non-monotonic timestamp")
        prev_start = start_ms
    return issues


def verify_html_guide(path: Path) -> list[str]:
    issues: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    if "<!doctype html>" not in text.lower():
        issues.append(f"{path.name}: missing <!doctype html>")
    if re.search(r"<(?:script|link)[^>]+https?://", text, flags=re.IGNORECASE):
        issues.append(f"{path.name}: contains external CDN dependency (must be 100% offline)")
    if len(text) < 500:
        issues.append(f"{path.name}: unexpectedly tiny HTML ({len(text)} bytes)")
    return issues


def verify_mp4(path: Path) -> list[str]:
    issues: list[str] = []
    try:
        raw = subprocess.check_output(
            [FFPROBE_BIN, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
            text=True,
        )
        info = json.loads(raw)
    except Exception as exc:
        return [f"{path.name}: ffprobe failed ({exc})"]

    streams = info.get("streams") or []
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if not v_streams:
        issues.append(f"{path.name}: missing video stream")
    else:
        vs = v_streams[0]
        if vs.get("width") != 1920 or vs.get("height") != 1080:
            issues.append(f"{path.name}: expected 1920x1080, got {vs.get('width')}x{vs.get('height')}")
        if vs.get("codec_name") != "h264":
            issues.append(f"{path.name}: expected h264 video codec, got {vs.get('codec_name')}")
    if not a_streams:
        issues.append(f"{path.name}: missing audio stream")
    dur = float((info.get("format") or {}).get("duration") or 0.0)
    if dur < 5.0:
        issues.append(f"{path.name}: duration too short ({dur:.1f}s)")
    return issues


def verify_episode(
    series_id: str,
    episode_number: int,
    *,
    require_mp4: bool = False,
    allow_dev_tts: bool = False,
) -> dict[str, Any]:
    series = load_series(series_id)
    ep = get_episode_spec(series, episode_number)
    prefix = series.get("filePrefix", series_id.upper())
    base_name = f"{prefix}_EP{int(episode_number):03d}_{ep['slug']}"
    out_dir = OUTPUT_DIR / series_id

    receipt_path = out_dir / f"{base_name}_receipt.json"
    mp4_path = out_dir / f"{base_name}.mp4"
    thumb_path = out_dir / f"{base_name}_thumbnail.png"
    share_path = out_dir / f"{base_name}_share_card.png"
    srt_path = out_dir / f"{base_name}.srt"
    yt_path = out_dir / f"{base_name}_youtube.txt"
    html_path = out_dir / f"{base_name}_study_guide.html"

    errors: list[str] = []
    checks: list[str] = []

    # 1. Receipt + SHA-256 verification
    if not receipt_path.exists():
        errors.append(f"Missing atomic delivery receipt: {receipt_path.name}")
        receipt = {}
    else:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        checks.append("receipt.json valid")
        for fname, meta in (receipt.get("artifacts") or {}).items():
            fpath = out_dir / fname
            if not fpath.exists():
                errors.append(f"Receipt artifact missing on disk: {fname}")
            elif sha256_file(fpath) != meta.get("sha256"):
                errors.append(f"SHA-256 checksum mismatch for {fname}")
        if not errors:
            checks.append(f"SHA-256 verified ({len(receipt.get('artifacts') or {})} artifacts)")

    # 2. Core text/HTML deliverables
    if srt_path.exists():
        srt_issues = verify_srt(srt_path)
        errors.extend(srt_issues)
        if not srt_issues:
            checks.append("SRT timestamps monotonic")
    else:
        errors.append(f"Missing SRT: {srt_path.name}")

    if html_path.exists():
        html_issues = verify_html_guide(html_path)
        errors.extend(html_issues)
        if not html_issues:
            checks.append("HTML study guide self-contained offline")
    else:
        errors.append(f"Missing HTML guide: {html_path.name}")

    if not yt_path.exists() or yt_path.stat().st_size < 100:
        errors.append(f"Missing or empty YouTube SEO metadata: {yt_path.name}")
    else:
        checks.append("YouTube SEO & traffic kit present")

    # 3. Image dimensions (if rendered)
    if thumb_path.exists():
        try:
            w, h = read_png_dimensions(thumb_path)
            if (w, h) != (1920, 1080):
                errors.append(f"Thumbnail expected 1920x1080, got {w}x{h}")
            else:
                checks.append("Thumbnail 1920x1080 PNG")
        except Exception as exc:
            errors.append(str(exc))

    if share_path.exists():
        try:
            w, h = read_png_dimensions(share_path)
            if (w, h) != (1200, 630):
                errors.append(f"ShareCard expected 1200x630, got {w}x{h}")
            else:
                checks.append("ShareCard 1200x630 PNG")
        except Exception as exc:
            errors.append(str(exc))

    # 4. MP4 verification (when rendered or required)
    if mp4_path.exists():
        mp4_issues = verify_mp4(mp4_path)
        errors.extend(mp4_issues)
        if not mp4_issues:
            checks.append("MP4 1080p H.264 + audio verified")
    elif require_mp4:
        errors.append(f"Missing required MP4: {mp4_path.name}")

    # 5. Stage 2: Commercial Safety + Quality Gate
    if receipt:
        if not receipt.get("commercialSafePolicy"):
            errors.append("Receipt missing commercialSafePolicy stamp")
        if receipt.get("ttsMode") == "edge" and not allow_dev_tts:
            errors.append("Commercial policy violation: ttsMode='edge' is dev/preview only")
        qg = receipt.get("qualityGate")
        if qg and not qg.get("passed"):
            errors.append(f"Quality gate failed (score={qg.get('overallScore')}/100)")
        elif qg:
            checks.append(f"QualityGate PASS ({qg.get('overallScore')}/100)")

    return {
        "seriesId": series_id,
        "episodeNumber": episode_number,
        "passed": len(errors) == 0,
        "checks": checks,
        "errors": errors,
    }


def verify_social_pack(pack_dir: str | Path) -> dict[str, Any]:
    """Verify an Instagram/Facebook photo carousel pack: manifest, SHA-256, exact PNG dimensions, uniformity, and captions."""
    pdir = Path(pack_dir).expanduser().resolve()
    manifest_path = pdir / "social_manifest.json"
    errors: list[str] = []
    checks: list[str] = []

    if not manifest_path.exists():
        return {"packDir": str(pdir), "passed": False, "checks": [], "errors": [f"Missing social_manifest.json in {pdir}"]}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checks.append("social_manifest.json valid")

    cap_path = pdir / manifest.get("captionFile", "caption_and_alt_text.txt")
    if not cap_path.exists() or cap_path.stat().st_size < 100:
        errors.append("Missing or empty caption_and_alt_text.txt")
    else:
        checks.append("Captions & per-slide Alt-Text present")

    total_slides = 0
    for fmt, slides in (manifest.get("formats") or {}).items():
        if not slides:
            errors.append(f"Format '{fmt}' has 0 slides")
            continue
        dims_seen = set()
        for item in slides:
            fpath = pdir / item["file"]
            if not fpath.exists():
                errors.append(f"Missing slide PNG: {item['file']}")
                continue
            if sha256_file(fpath) != item.get("sha256"):
                errors.append(f"SHA-256 mismatch: {item['file']}")
            try:
                w, h = read_png_dimensions(fpath)
                dims_seen.add((w, h))
                if (w, h) != (item["expectedWidth"], item["expectedHeight"]):
                    errors.append(f"{item['file']}: expected {item['expectedWidth']}x{item['expectedHeight']}, got {w}x{h}")
            except Exception as exc:
                errors.append(str(exc))
            total_slides += 1
        if len(dims_seen) == 1:
            w, h = next(iter(dims_seen))
            checks.append(f"{fmt}: {len(slides)} uniform {w}x{h} PNG slides verified")
        elif len(dims_seen) > 1:
            errors.append(f"{fmt}: non-uniform slide dimensions detected ({dims_seen})")

    if not manifest.get("commercialSafePolicy"):
        errors.append("social_manifest.json missing commercialSafePolicy")

    return {
        "packDir": str(pdir),
        "slideCount": total_slides,
        "passed": len(errors) == 0,
        "checks": checks,
        "errors": errors,
    }


def verify_short_mp4(path: str | Path) -> dict[str, Any]:
    """Verify a 9:16 vertical Short/Reel MP4: 1080x1920, H.264, audio stream, duration 5-65s."""
    p = Path(path).expanduser().resolve()
    errors: list[str] = []
    checks: list[str] = []
    if not p.exists():
        return {"path": str(p), "passed": False, "checks": [], "errors": [f"Missing Short MP4: {p}"]}
    try:
        raw = subprocess.check_output(
            [FFPROBE_BIN, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(p)],
            text=True,
        )
        info = json.loads(raw)
    except Exception as exc:
        return {"path": str(p), "passed": False, "checks": [], "errors": [f"ffprobe failed: {exc}"]}

    streams = info.get("streams") or []
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not vs:
        errors.append("Missing video stream")
    else:
        if (vs.get("width"), vs.get("height")) != (1080, 1920):
            errors.append(f"Expected 1080x1920, got {vs.get('width')}x{vs.get('height')}")
        else:
            checks.append("Video 1080x1920 (9:16 vertical)")
        if vs.get("codec_name") != "h264":
            errors.append(f"Expected h264 codec, got {vs.get('codec_name')}")
        else:
            checks.append("H.264 codec verified")
    if not aus:
        errors.append("Missing audio stream")
    else:
        checks.append("Audio stream present")
    dur = float((info.get("format") or {}).get("duration") or 0.0)
    if dur < 5.0 or dur > 65.0:
        errors.append(f"Short duration out of 5s..65s range ({dur:.1f}s)")
    else:
        checks.append(f"Duration {dur:.1f}s (Shorts/Reels ready)")
    return {"path": str(p), "passed": len(errors) == 0, "checks": checks, "errors": errors}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series")
    parser.add_argument("--episode", type=int, default=1)
    parser.add_argument("--social-dir", type=str, help="Verify an Instagram/Facebook social carousel output directory")
    parser.add_argument("--short-mp4", type=str, help="Verify a 9:16 vertical Short/Reel MP4")
    parser.add_argument("--require-mp4", action="store_true")
    parser.add_argument("--allow-dev-tts", action="store_true")
    args = parser.parse_args()

    if args.short_mp4:
        result = verify_short_mp4(args.short_mp4)
        print(f"=== 9:16 Short/Reel Verification: {args.short_mp4} ===")
    elif args.social_dir:
        result = verify_social_pack(args.social_dir)
        print(f"=== Social Pack Verification: {args.social_dir} ===")
    elif args.series:
        result = verify_episode(
            args.series,
            args.episode,
            require_mp4=args.require_mp4,
            allow_dev_tts=args.allow_dev_tts,
        )
        print(f"=== Verification Gate: [{args.series}] EP{args.episode:03d} ===")
    else:
        parser.error("Provide --series <id>, --social-dir <path>, or --short-mp4 <path>.")

    for c in result["checks"]:
        print(f"  ✓ {c}")
    for e in result["errors"]:
        print(f"  ✗ {e}")
    if not result["passed"]:
        print("❌ VERIFICATION FAILED")
        sys.exit(1)
    print("✅ VERIFICATION PASSED")


if __name__ == "__main__":
    main()
