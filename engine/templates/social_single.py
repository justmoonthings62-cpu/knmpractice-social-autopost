#!/usr/bin/env python3
"""
Standalone Single-Photo Instagram & Facebook Post Template ('social_single').
Generates scroll-stopping 1-image Cheat Sheets ('cheatsheet') and 'Did You Know?' KNM /
Dutch Word Spotlight cards ('didyouknow') across IG 4:5 (1080x1350), IG 3:4 (1080x1440),
and FB 1:1 (1080x1080) with ZERO TTS/video overhead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..llm import generate_with_quality_gate
from ..scorers import evaluate_script_quality

VIDEO_COMPOSITION = "SocialSlideIG4x5"
THUMBNAIL_COMPOSITION = "SocialSlideIG4x5"


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "badge": {"type": "STRING"},
            "headline": {"type": "STRING"},
            "subheadline": {"type": "STRING"},
            "heroFact": {"type": "STRING"},
            "mythText": {"type": "STRING"},
            "realityText": {"type": "STRING"},
            "body": {"type": "STRING"},
            "highlightBox": {"type": "STRING"},
            "icon": {"type": "STRING"},
            "altText": {"type": "STRING"},
            "rows": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "left": {"type": "STRING"},
                        "right": {"type": "STRING"},
                    },
                    "required": ["left", "right"],
                },
            },
        },
        "required": ["subtitle", "badge", "headline", "subheadline", "heroFact", "mythText", "realityText", "body", "highlightBox", "icon", "altText", "rows"],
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
    card_kind = episode.get("cardKind") or ("cheatsheet" if "cheat" in episode["title"].lower() or "vs" in episode["title"].lower() else "didyouknow")

    if use_offline_seed:
        raw = {
            "subtitle": "Quick visual reference you can save before your DUO KNM or A2 exam.",
            "badge": "KNM CHEAT SHEET" if card_kind == "cheatsheet" else "DID YOU KNOW? · NL",
            "headline": episode["title"],
            "subheadline": "Save this card for your Dutch Inburgering prep.",
            "heroFact": "Huisarts = Always Your First Call" if card_kind == "didyouknow" else "",
            "body": "" if card_kind == "cheatsheet" else "In the Netherlands, you cannot walk straight into a hospital specialist. Always call your GP (huisarts) first unless it is life-threatening (112).",
            "highlightBox": "Exam Tip: Life-threatening = 112 · Evening/Weekend urgent = Huisartsenpost",
            "icon": "heart",
            "altText": f"Visual card: {episode['title']}",
            "rows": [
                {"left": "112", "right": "Life-threatening emergency only"},
                {"left": "Huisarts", "right": "First stop for all non-urgent care"},
                {"left": "Huisartsenpost", "right": "Urgent care evenings & weekends"},
                {"left": "Apotheek", "right": "Prescription medicines (recept)"},
                {"left": "Eigen risico", "right": "Annual deductible (€385+)"},
            ] if card_kind == "cheatsheet" else [],
        }
        report = evaluate_script_quality(raw, style_profile_name=style_profile)
        return raw, report

    lang_name = series.get("sourceLanguageName", "English")
    grounding = f"\n\nSOURCE / RESEARCH CONTEXT:\n{source_doc_text}\n" if source_doc_text else ""

    if card_kind == "cheatsheet":
        kind_instructions = (
            "Design a crisp 1-image CHEAT SHEET card:\n"
            "- headline: <= 52 chars, punchy & save-worthy\n"
            "- subheadline: 1 short line (<= 65 chars)\n"
            "- rows: EXACTLY 5 scannable pairs (left: short Dutch word/term <= 22 chars; right: clear concise meaning/rule <= 38 chars)\n"
            "- body: empty string '' (keep the card clean so the 5 rows shine!)\n"
            "- heroFact: empty string ''\n"
            "- highlightBox: 1 practical DUO exam or real-life tip (<= 80 chars)"
        )
    else:
        kind_instructions = (
            "Design a scroll-stopping 1-image 'MYTH VS REALITY' / 'DID YOU KNOW?' Dutch card:\n"
            "- headline: <= 52 chars, curiosity-driven hook\n"
            "- subheadline: 1 short line (<= 60 chars)\n"
            "- mythText: The common mistake expats make (<= 55 chars, e.g. 'Half drie = 3:30 (half past three)')\n"
            "- realityText: The true Dutch rule (<= 55 chars, e.g. 'Half drie = 2:30 (halfway to three!)')\n"
            "- heroFact: empty string ''\n"
            "- body: 1-2 crisp sentences explaining why it trips people up on the DUO exam (<= 145 chars)\n"
            "- highlightBox: 1 instant memory trick (<= 80 chars)\n"
            "- rows: empty array []"
        )

    prompt = f"""You are a top Instagram & Facebook educational designer creating a high-saving single-photo post in {lang_name}.
Topic: {episode['title']}
Focus: {episode.get('focus', episode['title'])}{grounding}

{kind_instructions}
Also include a concise accessibility altText describing the card.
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
    card_kind = episode.get("cardKind") or ("cheatsheet" if "cheat" in episode["title"].lower() or "vs" in episode["title"].lower() else "didyouknow")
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

    slide = {
        "kind": card_kind,
        "badge": raw["badge"],
        "headline": raw["headline"],
        "subheadline": raw.get("subheadline", ""),
        "heroFact": raw.get("heroFact", ""),
        "mythText": raw.get("mythText", ""),
        "realityText": raw.get("realityText", ""),
        "body": raw.get("body", ""),
        "highlightBox": raw.get("highlightBox", ""),
        "footerCta": "Save & Share ★",
        "icon": raw.get("icon", "sparkles"),
        "rows": raw.get("rows") or [],
        "altText": raw.get("altText", ""),
    }

    ep_data: dict[str, Any] = {
        "template": "social_single",
        "seriesId": series["seriesId"],
        "seriesTitle": series["title"],
        "sourceLang": series.get("sourceLang", "en"),
        "episodeNumber": int(episode["episodeNumber"]),
        "slug": episode["slug"],
        "title": raw["headline"],
        "subtitle": raw.get("subtitle", ""),
        "theme": episode.get("theme") or series.get("theme", "light"),
        "guideUrl": series.get("websiteUrl", "https://knmpractice.nl"),
        "slides": [slide],
        "qualityReport": quality_report,
    }
    return ep_data, [], [], [f"**{raw['headline']}**: {raw.get('highlightBox', '')}"]
