#!/usr/bin/env python3
"""
Universal General Explainer / Educational Video Template.
Works for ANY topic: Tech/AI, Finance, Science, History, Productivity, Business, etc.
Stages: Hook -> Key Concepts -> Architecture/Process Diagram -> Real-World Examples -> Quiz -> Key Takeaway.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import DEFAULT_THINK_FRAMES, PUBLIC_DIR, SEEDS_DIR
from ..diagrams import render_flow_svg
from ..llm import generate_with_quality_gate
from ..ner import extract_visual_triggers
from ..scorers import evaluate_script_quality
from ..sfx import generate_sfx_bundle
from ..tts import synthesize_clips

VIDEO_COMPOSITION = "ExplainerVideo"
THUMBNAIL_COMPOSITION = "ExplainerThumbnail"


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "thumbnailBadge": {"type": "STRING"},
            "hookStat": {"type": "STRING"},
            "hookScript": {"type": "STRING"},
            "outroScript": {"type": "STRING"},
            "concepts": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "tag": {"type": "STRING"},
                        "title": {"type": "STRING"},
                        "summary": {"type": "STRING"},
                        "highlight": {"type": "STRING"},
                        "icon": {"type": "STRING"},
                        "script": {"type": "STRING"},
                    },
                    "required": ["tag", "title", "summary", "highlight", "icon", "script"],
                },
            },
            "diagram": {
                "type": "OBJECT",
                "properties": {
                    "eyebrow": {"type": "STRING"},
                    "title": {"type": "STRING"},
                    "caption": {"type": "STRING"},
                    "explainScript": {"type": "STRING"},
                    "steps": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "badge": {"type": "STRING"},
                                "title": {"type": "STRING"},
                                "detail": {"type": "STRING"},
                                "subdetail": {"type": "STRING"},
                            },
                            "required": ["badge", "title", "detail", "subdetail"],
                        },
                    },
                },
                "required": ["eyebrow", "title", "caption", "explainScript", "steps"],
            },
            "examples": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "label": {"type": "STRING"},
                        "scenario": {"type": "STRING"},
                        "outcome": {"type": "STRING"},
                        "script": {"type": "STRING"},
                    },
                    "required": ["label", "scenario", "outcome", "script"],
                },
            },
            "quiz": {
                "type": "OBJECT",
                "properties": {
                    "question": {"type": "STRING"},
                    "options": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "correctIndex": {"type": "INTEGER"},
                    "explanation": {"type": "STRING"},
                },
                "required": ["question", "options", "correctIndex", "explanation"],
            },
            "takeaway": {
                "type": "OBJECT",
                "properties": {
                    "headline": {"type": "STRING"},
                    "body": {"type": "STRING"},
                    "actionItem": {"type": "STRING"},
                    "script": {"type": "STRING"},
                },
                "required": ["headline", "body", "actionItem", "script"],
            },
        },
        "required": [
            "subtitle", "thumbnailBadge", "hookStat", "hookScript", "outroScript",
            "concepts", "diagram", "examples", "quiz", "takeaway",
        ],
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
        seed_path = SEEDS_DIR / "explainer_pilot.json"
        if seed_path.exists():
            print(f"  🌱 Using offline explainer seed: {seed_path.name}")
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            report = evaluate_script_quality(raw, style_profile_name=style_profile)
            print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100")
            return raw, report

    lang_name = series.get("sourceLanguageName", "English")
    grounding = f"\n\nSOURCE / RESEARCH CONTEXT (ground all explanations, steps, and quiz facts in this material):\n{source_doc_text}\n" if source_doc_text else ""
    prompt = f"""You are a world-class educational video scriptwriter creating an engaging 1080p YouTube explainer in {lang_name}.
Series: {series['title']}
Topic: {episode['title']}
Focus: {episode.get('focus', episode['title'])}{grounding}

Produce:
- A compelling hookStat (short punchy phrase/stat) + hookScript
- 3 crisp core concepts (each with a short highlight + 1-2 sentence spoken script)
- 1 4-step process/architecture diagram explaining how it works end-to-end
- 2 concrete real-world examples
- 1 multiple-choice quiz question with exactly 3 options (correctIndex 0, 1, or 2) and explanation
- 1 memorable takeaway with a concrete actionItem
"""
    return generate_with_quality_gate(
        prompt,
        _build_schema(),
        env_vars.get("GEMINI_API_KEY", ""),
        style_profile=style_profile,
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
    ep_num = int(episode["episodeNumber"])
    series_id = series["seriesId"]
    src_code = series.get("sourceLang", "en")
    voices = series.get("voices", {})
    host_voice = voices.get("source", "en-US-AvaMultilingualNeural")
    host_locale = voices.get("sourceLocale", "en-US")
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

    svg_path = PUBLIC_DIR / series_id / "diagrams" / f"ep{ep_num:03d}_explainer.svg"
    render_flow_svg(raw["diagram"]["steps"], svg_path, ep_num)
    sfx = generate_sfx_bundle(series_id, ep_num, profile=series.get("sfxProfile", "editorial"))

    quiz = raw["quiz"]
    opts = (quiz.get("options") or ["Option A", "Option B", "Option C"])[:3]
    while len(opts) < 3:
        opts.append(f"Option {len(opts) + 1}")
    correct_idx = max(0, min(2, int(quiz.get("correctIndex", 0))))

    clip_specs = [
        {"id": "hook", "text": raw["hookScript"], "voice": host_voice, "locale": host_locale},
        {"id": "diag", "text": raw["diagram"]["explainScript"], "voice": host_voice, "locale": host_locale},
        {"id": "quiz_q", "text": quiz["question"], "voice": host_voice, "locale": host_locale},
        {"id": "quiz_a", "text": quiz["explanation"], "voice": host_voice, "locale": host_locale},
        {"id": "takeaway", "text": raw["takeaway"]["script"], "voice": host_voice, "locale": host_locale},
        {"id": "outro", "text": raw["outroScript"], "voice": host_voice, "locale": host_locale},
    ]
    for i, c in enumerate(raw["concepts"], start=1):
        clip_specs.append({"id": f"concept_{i}", "text": c["script"], "voice": host_voice, "locale": host_locale})
    for i, ex in enumerate(raw["examples"], start=1):
        clip_specs.append({"id": f"ex_{i}", "text": ex["script"], "voice": host_voice, "locale": host_locale})

    audio_dir = PUBLIC_DIR / series_id / "audio" / f"ep{ep_num:03d}"
    clips = synthesize_clips(clip_specs, tmp_dir / "tts_raw", audio_dir, env_vars, tts_mode=tts_mode)

    ep_data: dict[str, Any] = {
        "template": "explainer",
        "seriesId": series_id,
        "seriesTitle": series["title"],
        "episodeNumber": ep_num,
        "slug": episode["slug"],
        "moduleName": episode.get("moduleName", series.get("defaultModuleName", "Deep Dive")),
        "title": episode["title"],
        "subtitle": raw["subtitle"],
        "thumbnailBadge": raw["thumbnailBadge"],
        "hookStat": raw["hookStat"],
        "theme": series.get("theme", "dark"),
        "hookAudio": clips["hook"],
        "outroAudio": clips["outro"],
        "concepts": [
            {
                "id": f"c_{i}",
                "tag": c["tag"],
                "title": c["title"],
                "summary": c["summary"],
                "highlight": c["highlight"],
                "icon": c.get("icon", "sparkles"),
                "triggers": extract_visual_triggers(f"{c['title']} {c['summary']}", lang=src_code, max_triggers=2),
                "audio": clips[f"concept_{i}"],
            }
            for i, c in enumerate(raw["concepts"], start=1)
        ],
        "diagram": {
            "eyebrow": raw["diagram"]["eyebrow"],
            "title": raw["diagram"]["title"],
            "caption": raw["diagram"]["caption"],
            "svgSrc": svg_path.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix(),
            "audio": clips["diag"],
        },
        "examples": [
            {
                "id": f"ex_{i}",
                "label": ex["label"],
                "scenario": ex["scenario"],
                "outcome": ex["outcome"],
                "audio": clips[f"ex_{i}"],
            }
            for i, ex in enumerate(raw["examples"], start=1)
        ],
        "quiz": {
            "question": quiz["question"],
            "options": opts,
            "correctIndex": correct_idx,
            "explanation": quiz["explanation"],
            "thinkFrames": DEFAULT_THINK_FRAMES,
            "promptAudio": clips["quiz_q"],
            "answerAudio": clips["quiz_a"],
        },
        "takeaway": {
            "headline": raw["takeaway"]["headline"],
            "body": raw["takeaway"]["body"],
            "actionItem": raw["takeaway"]["actionItem"],
            "audio": clips["takeaway"],
        },
        "sfx": sfx,
        "qualityReport": quality_report,
    }

    srt_segments: list[tuple[int, int, str]] = []
    chapters: list[tuple[int, str]] = []
    cursor = 0

    chapters.append((cursor, "Hook & Overview"))
    srt_segments.append((cursor, cursor + clips["hook"]["frames"], raw["hookScript"]))
    cursor += clips["hook"]["frames"]

    chapters.append((cursor, "Core Concepts"))
    for i, c in enumerate(raw["concepts"], start=1):
        f = clips[f"concept_{i}"]["frames"]
        srt_segments.append((cursor, cursor + f, c["script"]))
        cursor += f

    chapters.append((cursor, "How It Works (Diagram)"))
    srt_segments.append((cursor, cursor + clips["diag"]["frames"], raw["diagram"]["explainScript"]))
    cursor += clips["diag"]["frames"]

    chapters.append((cursor, "Real-World Examples"))
    for i, ex in enumerate(raw["examples"], start=1):
        f = clips[f"ex_{i}"]["frames"]
        srt_segments.append((cursor, cursor + f, ex["script"]))
        cursor += f

    chapters.append((cursor, "Quick Quiz"))
    srt_segments.append((cursor, cursor + clips["quiz_q"]["frames"], quiz["question"]))
    cursor += clips["quiz_q"]["frames"] + DEFAULT_THINK_FRAMES
    srt_segments.append((cursor, cursor + clips["quiz_a"]["frames"], quiz["explanation"]))
    cursor += clips["quiz_a"]["frames"]

    chapters.append((cursor, "Key Takeaway"))
    srt_segments.append((cursor, cursor + clips["takeaway"]["frames"], raw["takeaway"]["script"]))
    cursor += clips["takeaway"]["frames"]
    srt_segments.append((cursor, cursor + clips["outro"]["frames"], raw["outroScript"]))

    bullets = [f"**{c['title']}**: {c['highlight']}" for c in ep_data["concepts"][:3]]
    return ep_data, srt_segments, chapters, bullets
