#!/usr/bin/env python3
"""Frame-locked .srt caption writer and YouTube metadata + chapters exporter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import FPS


def fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1_000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def fmt_chapter_time(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def write_exact_srt(segments: list[tuple[int, int, str]], out_srt: Path) -> None:
    """Write frame-locked SRT subtitles from (start_frame, end_frame, text) tuples."""
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    idx = 1
    for sf, ef, text in segments:
        clean = " ".join(str(text or "").split())
        if not clean or ef <= sf:
            continue
        lines.append(
            f"{idx}\n"
            f"{fmt_srt_time(sf / FPS)} --> {fmt_srt_time(ef / FPS)}\n"
            f"{clean}\n"
        )
        idx += 1
    out_srt.write_text("\n".join(lines), encoding="utf-8")


def write_youtube_metadata(
    out_txt: Path,
    *,
    title: str,
    description: str,
    chapters: list[tuple[int, str]],
    seo: dict[str, Any],
    traffic_kit: dict[str, str],
) -> None:
    """Write upload-ready YouTube title, description, chapters, tags, and external traffic kit."""
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    chapters_block = "\n".join(f"{fmt_chapter_time(f / FPS)} {label}" for f, label in chapters)
    hashtags_line = " ".join(seo.get("hashtags") or [])
    tags_line = ", ".join(seo.get("tags") or [])

    content = f"""=== YOUTUBE TITLE ===
{title}

=== YOUTUBE DESCRIPTION ===
{description}

CHAPTERS:
{chapters_block}

{hashtags_line}

=== YOUTUBE TAGS ===
{tags_line}

=== PINNED COMMENT ===
{traffic_kit.get('pinned_comment', '')}

=== REDDIT / COMMUNITY SHARE ===
{traffic_kit.get('reddit_post', '')}

=== SHORTS / REELS HOOK ===
{traffic_kit.get('short_hook', '')}
"""
    out_txt.write_text(content.strip() + "\n", encoding="utf-8")
