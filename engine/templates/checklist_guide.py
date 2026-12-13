#!/usr/bin/env python3
"""
Universal Step-by-Step Checklist Guide Template (e.g. First 30 Days in NL, Visa Checklists, Onboarding).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import DEFAULT_THINK_FRAMES, PUBLIC_DIR, SEEDS_DIR
from ..diagrams import render_timeline_svg
from ..llm import generate_with_quality_gate
from ..scorers import evaluate_script_quality
from ..sfx import generate_sfx_bundle
from ..tts import synthesize_clips

VIDEO_COMPOSITION = "ChecklistVideo"
THUMBNAIL_COMPOSITION = "ChecklistThumbnail"


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "deadline": {"type": "STRING"},
            "introScript": {"type": "STRING"},
            "checklistScript": {"type": "STRING"},
            "diagramScript": {"type": "STRING"},
            "termsScript": {"type": "STRING"},
            "outroScript": {"type": "STRING"},
            "requirements": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "badge": {"type": "STRING"},
                        "icon": {"type": "STRING"},
                        "title": {"type": "STRING"},
                        "detail": {"type": "STRING"},
                    },
                    "required": ["badge", "icon", "title", "detail"],
                },
            },
            "workflowDiagram": {
                "type": "OBJECT",
                "properties": {
                    "eyebrow": {"type": "STRING"},
                    "title": {"type": "STRING"},
                    "caption": {"type": "STRING"},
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
                "required": ["eyebrow", "title", "caption", "steps"],
            },
            "keyTerms": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "term": {"type": "STRING"},
                        "pronunciationTip": {"type": "STRING"},
                        "meaning": {"type": "STRING"},
                        "context": {"type": "STRING"},
                    },
                    "required": ["term", "pronunciationTip", "meaning", "context"],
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
        },
        "required": [
            "subtitle", "deadline", "introScript", "checklistScript", "diagramScript",
            "termsScript", "outroScript", "requirements", "workflowDiagram", "keyTerms", "quiz",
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
    style_profile: str = "strict_checklist",
) -> tuple[dict[str, Any], dict[str, Any]]:
    if use_offline_seed:
        seed_path = SEEDS_DIR / "checklist_pilot.json"
        if seed_path.exists():
            print(f"  🌱 Using offline checklist seed: {seed_path.name}")
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            report = evaluate_script_quality(raw, style_profile_name=style_profile)
            print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100")
            return raw, report

    lang_name = series.get("sourceLanguageName", "English")
    grounding = f"\n\nSOURCE / RESEARCH CONTEXT (ground all steps, deadlines, and facts in this material):\n{source_doc_text}\n" if source_doc_text else ""
    prompt = f"""Create a practical, accurate Step-by-Step Checklist video script in {lang_name} for:
Series: {series['title']}
Step {episode['episodeNumber']} of {len(series.get('episodes', [])) or 10}: {episode['title']}
Focus / Context: {episode.get('focus', episode['title'])}
Deadline: {episode.get('deadline', 'First 30 days')}{grounding}

Produce:
- 4 concrete requirement/document cards
- 1 4-step workflowDiagram showing the exact action sequence
- 3 keyTerms (official/local terms viewers will encounter, with pronunciation tip & plain meaning)
- 1 multiple-choice quiz question with exactly 3 options (correctIndex 0, 1, or 2) and a crisp explanation
Keep narration scripts concise, reassuring, and easy to follow.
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
    voices = series.get("voices", {})
    host_voice = voices.get("source", "en-US-AvaMultilingualNeural")
    host_locale = voices.get("sourceLocale", "en-US")
    active_profile = style_profile or series.get("styleProfile", "strict_checklist")

    raw, quality_report = generate_raw_content(
        series,
        episode,
        env_vars,
        use_offline_seed=use_offline_seed,
        source_doc_text=source_doc_text,
        llm_mode=llm_mode,
        style_profile=active_profile,
    )

    svg_path = PUBLIC_DIR / series_id / "diagrams" / f"ep{ep_num:03d}_timeline.svg"
    render_timeline_svg(raw["workflowDiagram"]["steps"], svg_path, ep_num)
    sfx = generate_sfx_bundle(series_id, ep_num, profile=series.get("sfxProfile", "editorial"))

    quiz = raw["quiz"]
    opts = (quiz.get("options") or ["Option A", "Option B", "Option C"])[:3]
    while len(opts) < 3:
        opts.append(f"Option {len(opts) + 1}")
    correct_idx = max(0, min(2, int(quiz.get("correctIndex", 0))))

    clip_specs = [
        {"id": "intro", "text": raw["introScript"], "voice": host_voice, "locale": host_locale},
        {"id": "checklist", "text": raw["checklistScript"], "voice": host_voice, "locale": host_locale},
        {"id": "diagram", "text": raw["diagramScript"], "voice": host_voice, "locale": host_locale},
        {"id": "terms", "text": raw["termsScript"], "voice": host_voice, "locale": host_locale},
        {"id": "quiz_q", "text": quiz["question"], "voice": host_voice, "locale": host_locale},
        {"id": "quiz_a", "text": quiz["explanation"], "voice": host_voice, "locale": host_locale},
        {"id": "outro", "text": raw["outroScript"], "voice": host_voice, "locale": host_locale},
    ]
    audio_dir = PUBLIC_DIR / series_id / "audio" / f"ep{ep_num:03d}"
    clips = synthesize_clips(clip_specs, tmp_dir / "tts_raw", audio_dir, env_vars, tts_mode=tts_mode)

    ep_data: dict[str, Any] = {
        "template": "checklist_guide",
        "seriesId": series_id,
        "seriesTitle": series["title"],
        "episodeNumber": ep_num,
        "totalSteps": len(series.get("episodes", [])) or 10,
        "slug": episode["slug"],
        "phaseTitle": episode.get("moduleName", "Action Phase"),
        "title": episode["title"],
        "subtitle": raw["subtitle"],
        "deadline": episode.get("deadline") or raw["deadline"],
        "guideUrl": episode.get("guideUrl") or series.get("websiteUrl", "knmpractice.nl"),
        "theme": series.get("theme", "light"),
        "diagramSvg": svg_path.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix(),
        "diagramEyebrow": raw["workflowDiagram"]["eyebrow"],
        "diagramTitle": raw["workflowDiagram"]["title"],
        "diagramCaption": raw["workflowDiagram"]["caption"],
        "introAudio": clips["intro"],
        "checklistAudio": clips["checklist"],
        "diagramAudio": clips["diagram"],
        "termsAudio": clips["terms"],
        "outroAudio": clips["outro"],
        "requirements": [
            {
                "id": f"req_{i}",
                "badge": r["badge"],
                "icon": r.get("icon", "check"),
                "title": r["title"],
                "detail": r["detail"],
            }
            for i, r in enumerate(raw["requirements"][:4], start=1)
        ],
        "keyTerms": raw["keyTerms"][:3],
        "quiz": {
            "question": quiz["question"],
            "options": opts,
            "correctIndex": correct_idx,
            "explanation": quiz["explanation"],
            "thinkFrames": DEFAULT_THINK_FRAMES,
            "promptAudio": clips["quiz_q"],
            "answerAudio": clips["quiz_a"],
        },
        "sfx": sfx,
        "qualityReport": quality_report,
    }

    srt_segments: list[tuple[int, int, str]] = []
    chapters: list[tuple[int, str]] = []
    cursor = 0
    for cid, ch_label, txt in [
        ("intro", "Overview & Deadline", raw["introScript"]),
        ("checklist", "What You Need", raw["checklistScript"]),
        ("diagram", "Step-by-Step Process", raw["diagramScript"]),
        ("terms", "Key Official Terms", raw["termsScript"]),
    ]:
        chapters.append((cursor, ch_label))
        f = clips[cid]["frames"]
        srt_segments.append((cursor, cursor + f, txt))
        cursor += f

    chapters.append((cursor, "Quick Knowledge Check"))
    srt_segments.append((cursor, cursor + clips["quiz_q"]["frames"], quiz["question"]))
    cursor += clips["quiz_q"]["frames"] + DEFAULT_THINK_FRAMES
    srt_segments.append((cursor, cursor + clips["quiz_a"]["frames"], quiz["explanation"]))
    cursor += clips["quiz_a"]["frames"]

    chapters.append((cursor, "Next Steps"))
    srt_segments.append((cursor, cursor + clips["outro"]["frames"], raw["outroScript"]))

    bullets = [f"**{r['title']}**: {r['detail']}" for r in ep_data["requirements"][:4]]
    return ep_data, srt_segments, chapters, bullets
