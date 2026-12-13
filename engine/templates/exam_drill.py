#!/usr/bin/env python3
"""
Universal DUO Inburgering A2 Exam Simulator Template ('exam_drill').
Supports all 4 authentic DUO A2 exam modes with 100% original commercial-safe content:
  - 'lezen'     : Reading passage -> 5s countdown MCQ -> highlighted clue + distractor trap analysis
  - 'luisteren' : Blind-listen nl-NL audio -> 5s countdown MCQ -> transcript reveal + clue highlight
  - 'schrijven' : DUO writing prompt + 3 required bullets -> reusable A2 frame -> passing model answer + 3 traps
  - 'spreken'   : Native nl-NL examiner prompt -> 10s live mic countdown -> A2 model spoken answer + frame
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import DEFAULT_THINK_FRAMES, PUBLIC_DIR, SEEDS_DIR
from ..diagrams import render_flow_svg
from ..llm import generate_with_quality_gate
from ..scorers import evaluate_script_quality
from ..sfx import generate_sfx_bundle
from ..tts import synthesize_clips

VIDEO_COMPOSITION = "ExamDrillVideo"
THUMBNAIL_COMPOSITION = "ExamDrillThumbnail"
SPEAK_THINK_FRAMES = 300  # 10.0s live speaking practice countdown


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "thumbnailBadge": {"type": "STRING"},
            "examTip": {"type": "STRING"},
            "introScript": {"type": "STRING"},
            "outroScript": {"type": "STRING"},
            "strategyDiagram": {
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
            "drills": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "label": {"type": "STRING"},
                        "contextNl": {"type": "STRING"},
                        "contextEn": {"type": "STRING"},
                        "questionNl": {"type": "STRING"},
                        "questionEn": {"type": "STRING"},
                        "options": {"type": "ARRAY", "items": {"type": "STRING"}},
                        "correctIndex": {"type": "INTEGER"},
                        "clueHighlight": {"type": "STRING"},
                        "modelAnswerNl": {"type": "STRING"},
                        "reusableFrame": {"type": "STRING"},
                        "trapWarning": {"type": "STRING"},
                        "explainScript": {"type": "STRING"},
                    },
                    "required": [
                        "label", "contextNl", "contextEn", "questionNl", "questionEn",
                        "options", "correctIndex", "clueHighlight", "modelAnswerNl",
                        "reusableFrame", "trapWarning", "explainScript",
                    ],
                },
            },
        },
        "required": ["subtitle", "thumbnailBadge", "examTip", "introScript", "outroScript", "strategyDiagram", "drills"],
    }


def generate_raw_content(
    series: dict[str, Any],
    episode: dict[str, Any],
    env_vars: dict[str, str],
    *,
    use_offline_seed: bool = False,
    source_doc_text: str = "",
    llm_mode: str = "auto",
    style_profile: str = "no_slop_concise",
) -> tuple[dict[str, Any], dict[str, Any]]:
    if use_offline_seed:
        seed_path = SEEDS_DIR / "exam_drill_pilot.json"
        if seed_path.exists():
            print(f"  🌱 Using offline exam drill seed: {seed_path.name}")
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            report = evaluate_script_quality(raw, style_profile_name=style_profile)
            print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100")
            return raw, report

    exam_mode = episode.get("examMode") or series.get("examMode", "lezen")
    lang_name = series.get("sourceLanguageName", "English")
    grounding = (
        f"\n\nSOURCE / RESEARCH CONTEXT:\n{source_doc_text}\n" if source_doc_text else ""
    )

    mode_rules = {
        "lezen": "Create 3 realistic, 100% ORIGINAL DUO Lezen A2 short Dutch reading passages (email, letter, or notice, 40-70 words each) in contextNl, each with a 3-option MCQ, exact clueHighlight quote from contextNl, and classic DUO distractor trapWarning.",
        "luisteren": "Create 3 realistic, 100% ORIGINAL DUO Luisteren A2 spoken Dutch mini-monologues/dialogues (30-55 words each) in contextNl (which will be played blind as nl-NL audio first!), each with a 3-option MCQ, clueHighlight, and trapWarning.",
        "schrijven": "Create 2 realistic, 100% ORIGINAL DUO Schrijven A2 writing tasks (form or short email with 3 required bullet points in contextEn/contextNl), a reusableFrame, a clean passing A2 modelAnswerNl, and a trapWarning (e.g. V2 word order or missing bullet).",
        "spreken": "Create 3 realistic, 100% ORIGINAL DUO Spreken A2 prompts (Part 1 personal question or Part 2 picture/choice/advice in questionNl + contextNl), a reusableFrame, a natural A2 modelAnswerNl (15-30 words), and a trapWarning.",
    }.get(exam_mode, "Create 3 original DUO A2 practice drills.")

    prompt = f"""You are a certified Dutch NT2 / Inburgering A2 exam coach creating Episode {episode['episodeNumber']} of "{series['title']}".
Exam Mode: {exam_mode.upper()} (DUO Inburgering A2)
Module: {episode.get('moduleName', 'Inburgering A2')}
Episode Title: {episode['title']}
Focus: {episode.get('focus', episode['title'])}{grounding}

CRITICAL ORIGINALITY RULE: Write 100% original everyday Dutch examples modeled on DUO A2 difficulty—NEVER copy official DUO exam questions.
Write all explanations, subtitles, tips, and translations in clear {lang_name}.
{mode_rules}
Also produce 1 4-step strategyDiagram showing how to ace this exact DUO A2 task under exam time pressure.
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
    exam_mode = episode.get("examMode") or series.get("examMode", "lezen")
    voices = series.get("voices", {})
    host_voice = voices.get("source", "en-US-AvaMultilingualNeural")
    host_locale = voices.get("sourceLocale", "en-US")
    nl_female = voices.get("targetFemale", "nl-NL-FennaNeural")
    nl_male = voices.get("targetMale", "nl-NL-MaartenNeural")
    active_profile = style_profile or series.get("styleProfile", "no_slop_concise")

    raw, quality_report = generate_raw_content(
        series,
        episode,
        env_vars,
        use_offline_seed=use_offline_seed,
        source_doc_text=source_doc_text,
        llm_mode=llm_mode,
        style_profile=active_profile,
    )

    svg_path = PUBLIC_DIR / series_id / "diagrams" / f"ep{ep_num:03d}_strategy.svg"
    render_flow_svg(raw["strategyDiagram"]["steps"], svg_path, ep_num)
    sfx = generate_sfx_bundle(series_id, ep_num, profile=series.get("sfxProfile", "editorial"))

    clip_specs: list[dict[str, Any]] = [
        {"id": "intro", "text": raw["introScript"], "voice": host_voice, "locale": host_locale},
        {"id": "strat", "text": raw["strategyDiagram"]["explainScript"], "voice": host_voice, "locale": host_locale},
        {"id": "outro", "text": raw["outroScript"], "voice": host_voice, "locale": host_locale},
    ]

    for i, dr in enumerate(raw["drills"], start=1):
        nl_voice = nl_male if i % 2 == 0 else nl_female
        # Context / Prompt audio: Dutch for luisteren/spreken, English/Dutch for lezen/schrijven
        prompt_text = dr["contextNl"] if exam_mode == "luisteren" else (
            f"{dr['contextNl']} {dr['questionNl']}" if exam_mode == "spreken" else dr["questionEn"]
        )
        prompt_voice = nl_voice if exam_mode in ("luisteren", "spreken") else host_voice
        prompt_locale = "nl-NL" if exam_mode in ("luisteren", "spreken") else host_locale
        clip_specs.append({"id": f"d_{i}_prompt", "text": prompt_text, "voice": prompt_voice, "locale": prompt_locale})
        clip_specs.append({"id": f"d_{i}_answer", "text": dr["modelAnswerNl"], "voice": nl_female, "locale": "nl-NL"})
        clip_specs.append({"id": f"d_{i}_explain", "text": dr["explainScript"], "voice": host_voice, "locale": host_locale})

    audio_dir = PUBLIC_DIR / series_id / "audio" / f"ep{ep_num:03d}"
    clips = synthesize_clips(clip_specs, tmp_dir / "tts_raw", audio_dir, env_vars, tts_mode=tts_mode)

    think_frames = SPEAK_THINK_FRAMES if exam_mode == "spreken" else DEFAULT_THINK_FRAMES
    drills_out = []
    for i, dr in enumerate(raw["drills"], start=1):
        opts = (dr.get("options") or [])[:3]
        drills_out.append({
            "id": f"drill_{i}",
            "label": dr["label"],
            "contextNl": dr["contextNl"],
            "contextEn": dr["contextEn"],
            "questionNl": dr["questionNl"],
            "questionEn": dr["questionEn"],
            "options": opts,
            "correctIndex": max(0, min(max(0, len(opts) - 1), int(dr.get("correctIndex", 0)))),
            "clueHighlight": dr["clueHighlight"],
            "modelAnswerNl": dr["modelAnswerNl"],
            "reusableFrame": dr["reusableFrame"],
            "trapWarning": dr["trapWarning"],
            "promptAudio": clips[f"d_{i}_prompt"],
            "thinkFrames": think_frames,
            "answerAudio": clips[f"d_{i}_answer"],
            "explainAudio": clips[f"d_{i}_explain"],
        })

    ep_data: dict[str, Any] = {
        "template": "exam_drill",
        "examMode": exam_mode,
        "seriesId": series_id,
        "seriesTitle": series["title"],
        "episodeNumber": ep_num,
        "slug": episode["slug"],
        "moduleName": episode.get("moduleName", f"Inburgering A2 · {exam_mode.title()}"),
        "title": episode["title"],
        "subtitle": raw["subtitle"],
        "thumbnailBadge": raw["thumbnailBadge"],
        "examTip": raw["examTip"],
        "guideUrl": series.get("websiteUrl", "https://knmpractice.nl"),
        "theme": series.get("theme", "light"),
        "introAudio": clips["intro"],
        "outroAudio": clips["outro"],
        "strategyDiagram": {
            "eyebrow": raw["strategyDiagram"]["eyebrow"],
            "title": raw["strategyDiagram"]["title"],
            "caption": raw["strategyDiagram"]["caption"],
            "svgSrc": svg_path.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix(),
            "audio": clips["strat"],
        },
        "drills": drills_out,
        "sfx": sfx,
        "qualityReport": quality_report,
    }

    srt_segments: list[tuple[int, int, str]] = []
    chapters: list[tuple[int, str]] = []
    cursor = 0

    chapters.append((cursor, "Exam Overview"))
    srt_segments.append((cursor, cursor + clips["intro"]["frames"], raw["introScript"]))
    cursor += clips["intro"]["frames"]

    chapters.append((cursor, "4-Step Exam Strategy"))
    srt_segments.append((cursor, cursor + clips["strat"]["frames"], raw["strategyDiagram"]["explainScript"]))
    cursor += clips["strat"]["frames"]

    for i, dr in enumerate(raw["drills"], start=1):
        chapters.append((cursor, f"Practice Drill #{i}"))
        fp = clips[f"d_{i}_prompt"]["frames"]
        srt_segments.append((cursor, cursor + fp, dr["contextNl"] if exam_mode == "luisteren" else dr["questionEn"]))
        cursor += fp + think_frames
        fa = clips[f"d_{i}_answer"]["frames"]
        srt_segments.append((cursor, cursor + fa, dr["modelAnswerNl"]))
        cursor += fa
        fe = clips[f"d_{i}_explain"]["frames"]
        srt_segments.append((cursor, cursor + fe, dr["explainScript"]))
        cursor += fe

    chapters.append((cursor, "Exam Checklist & Next Lesson"))
    srt_segments.append((cursor, cursor + clips["outro"]["frames"], raw["outroScript"]))

    bullets = [f"**{d['label']}**: {d['reusableFrame']}" for d in drills_out[:3]]
    return ep_data, srt_segments, chapters, bullets
