#!/usr/bin/env python3
"""
Standalone Instagram & Facebook Photo Post / Carousel Template ('social_carousel').
Generates high-retention 6-10 slide visual carousels on ANY topic with ZERO TTS/video overhead.
Supports --research-30d, --source-doc, --style-profile, --bg-image, and --offline-seed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import SEEDS_DIR
from ..llm import generate_with_quality_gate
from ..scorers import evaluate_script_quality

VIDEO_COMPOSITION = "SocialSlideIG4x5"
THUMBNAIL_COMPOSITION = "SocialSlideIG4x5"


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "slides": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "kind": {"type": "STRING"},
                        "badge": {"type": "STRING"},
                        "headline": {"type": "STRING"},
                        "subheadline": {"type": "STRING"},
                        "body": {"type": "STRING"},
                        "highlightBox": {"type": "STRING"},
                        "footerCta": {"type": "STRING"},
                        "icon": {"type": "STRING"},
                        "options": {"type": "ARRAY", "items": {"type": "STRING"}},
                        "altText": {"type": "STRING"},
                    },
                    "required": ["kind", "badge", "headline", "body", "highlightBox", "icon", "altText"],
                },
            },
        },
        "required": ["subtitle", "slides"],
    }


def generate_raw_content(
    series: dict[str, Any],
    episode: dict[str, Any],
    env_vars: dict[str, str],
    *,
    use_offline_seed: bool = False,
    source_doc_text: str = "",
    llm_mode: str = "auto",
    style_profile: str = "fast_explainer",
) -> tuple[dict[str, Any], dict[str, Any]]:
    if use_offline_seed:
        seed_path = SEEDS_DIR / "social_pilot.json"
        if seed_path.exists():
            print(f"  🌱 Using offline social carousel seed: {seed_path.name}")
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            report = evaluate_script_quality(raw, style_profile_name=style_profile)
            print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100")
            return raw, report

    lang_name = series.get("sourceLanguageName", "English")
    grounding = (
        f"\n\nSOURCE / RESEARCH CONTEXT (ground all facts in this material; paraphrase originally):\n{source_doc_text}\n"
        if source_doc_text
        else ""
    )
    prompt = f"""Create a high-saving, mobile-readable Instagram & Facebook photo carousel in {lang_name} for knmpractice.nl (Dutch Inburgering A2 & KNM exam prep — KNM stands for 'Kennis van de Nederlandse Maatschappij', the official Dutch civic integration exam in the Netherlands).
Topic: {episode['title']}
Focus: {episode.get('focus', episode['title'])}{grounding}

CRITICAL ACCURACY RULES:
- Every fact must be 100% accurate for the Netherlands & the official DUO Inburgering / KNM exam (e.g., huisarts = GP/gatekeeper, zorgverzekering = mandatory health insurance within 4 months of registration, eigen risico = annual deductible, 112 = life-threatening emergency, huisartsenpost = after-hours GP). Never invent terms like 'KNM practitioner'.
- Keep text punchy, crisp, and scannable for a minimalist slide layout.

Produce exactly 6 slides:
- Slide 1 (kind='cover'): Scroll-stopping headline (<= 55 chars), 1 short punchy subheadline (<= 75 chars), empty body, footerCta='Swipe →'
- Slides 2..4 (kind='point'): 1 concrete, accurate Dutch/KNM rule per slide (short headline <= 36 chars, 1-2 crisp sentences in body <= 130 chars, short highlightBox <= 80 chars)
- Slide 5 (kind='quiz'): Interactive KNM-style multiple-choice question with exactly 3 short options (DO NOT include 'A)', 'B)', 'C)' prefixes — the UI adds letters automatically)
- Slide 6 (kind='cta'): Short memorable takeaway headline + 1-2 sentence save/practice CTA mentioning knmpractice.nl
Include a clear accessibility altText for every slide.
"""
    return generate_with_quality_gate(
        prompt,
        _build_schema(),
        env_vars.get("GEMINI_API_KEY", ""),
        style_profile=style_profile,
        tier="high_volume",
        llm_mode=llm_mode,
        env_vars=env_vars,
    )


def prepare_episode(
    series: dict[str, Any],
    episode: dict[str, Any],
    env_vars: dict[str, str],
    tmp_dir: Path,
    *,
    tts_mode: str = "auto",
    use_offline_seed: bool = False,
    source_doc_text: str = "",
    llm_mode: str = "auto",
    style_profile: str | None = None,
) -> tuple[dict[str, Any], list[tuple[int, int, str]], list[tuple[int, str]], list[str]]:
    active_profile = style_profile or series.get("styleProfile", "fast_explainer")
    raw, quality_report = generate_raw_content(
        series,
        episode,
        env_vars,
        use_offline_seed=use_offline_seed,
        source_doc_text=source_doc_text,
        llm_mode=llm_mode,
        style_profile=active_profile,
    )
    ep_data: dict[str, Any] = {
        "template": "social_carousel",
        "seriesId": series["seriesId"],
        "seriesTitle": series["title"],
        "episodeNumber": int(episode["episodeNumber"]),
        "slug": episode["slug"],
        "title": episode["title"],
        "subtitle": raw.get("subtitle", ""),
        "theme": series.get("theme", "light"),
        "guideUrl": series.get("websiteUrl", "https://knmpractice.nl"),
        "slides": raw.get("slides", []),
        "qualityReport": quality_report,
    }
    bullets = [f"**{s['headline']}**" for s in raw.get("slides", [])[1:5]]
    return ep_data, [], [], bullets
