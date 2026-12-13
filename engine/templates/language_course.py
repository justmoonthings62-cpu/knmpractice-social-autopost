#!/usr/bin/env python3
"""
Universal Language Course Template (any source -> target language pair).
Unifies Dutch_AO_Content (EN->NL) and Spanish_Dutch_A0 (ES->NL) into a single data-driven plugin.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import DEFAULT_THINK_FRAMES, PUBLIC_DIR, SEEDS_DIR
from ..diagrams import render_comparison_svg
from ..llm import generate_with_quality_gate
from ..ner import extract_visual_triggers
from ..scorers import evaluate_script_quality
from ..sfx import generate_sfx_bundle
from ..tts import synthesize_clips

VIDEO_COMPOSITION = "LanguageVideo"
THUMBNAIL_COMPOSITION = "LanguageThumbnail"

ALLOWED_ROLES = {"SUBJECT", "VERB", "MODE", "OBJECT", "TIME", "PLACE", "QUESTION"}

DEFAULT_UI_LABELS = {
    "en": {
        "stageIntro": "Intro",
        "stageSounds": "Sounds",
        "stagePhrases": "Phrases",
        "stageMap": "Visual Map",
        "stageDialogue": "Dialogue",
        "stageChallenge": "Recall",
        "stageTip": "Culture Tip",
        "slowLabel": "Slow 0.76x",
        "normalLabel": "Natural 1.0x",
        "literalPrefix": "Literal:",
        "fromLabel": "FROM ENGLISH",
        "toLabel": "IN TARGET LANGUAGE",
        "thinkPrompt": "Say it out loud...",
    },
    "es": {
        "stageIntro": "Inicio",
        "stageSounds": "Puente",
        "stagePhrases": "Frases",
        "stageMap": "Mapa",
        "stageDialogue": "Escena",
        "stageChallenge": "Reto",
        "stageTip": "Tip",
        "slowLabel": "Lento 0.76x",
        "normalLabel": "Natural 1.0x",
        "literalPrefix": "Orden literal:",
        "fromLabel": "DESDE TU ESPAÑOL",
        "toLabel": "EN NEERLANDÉS",
        "thinkPrompt": "¡Dilo en voz alta!",
    },
}


def _build_schema() -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "subtitle": {"type": "STRING"},
            "thumbnailBadge": {"type": "STRING"},
            "thumbnailPreviewTarget": {"type": "ARRAY", "items": {"type": "STRING"}},
            "introScript": {"type": "STRING"},
            "outroScript": {"type": "STRING"},
            "soundBridges": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "sourceAnchor": {"type": "STRING"},
                        "sourceExample": {"type": "STRING"},
                        "targetSound": {"type": "STRING"},
                        "bridgeTip": {"type": "STRING"},
                        "exampleTarget": {"type": "STRING"},
                        "exampleSource": {"type": "STRING"},
                        "explainScript": {"type": "STRING"},
                    },
                    "required": [
                        "sourceAnchor", "sourceExample", "targetSound", "bridgeTip",
                        "exampleTarget", "exampleSource", "explainScript",
                    ],
                },
            },
            "phrases": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "category": {"type": "STRING"},
                        "sourceText": {"type": "STRING"},
                        "targetText": {"type": "STRING"},
                        "literalGloss": {"type": "STRING"},
                        "grammarTip": {"type": "STRING"},
                        "icon": {"type": "STRING"},
                        "introScript": {"type": "STRING"},
                        "blocks": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "target": {"type": "STRING"},
                                    "gloss": {"type": "STRING"},
                                    "role": {"type": "STRING"},
                                    "focal": {"type": "BOOLEAN"},
                                },
                                "required": ["target", "gloss", "role", "focal"],
                            },
                        },
                    },
                    "required": [
                        "category", "sourceText", "targetText", "literalGloss",
                        "grammarTip", "icon", "introScript", "blocks",
                    ],
                },
            },
            "visualMaps": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "eyebrow": {"type": "STRING"},
                        "title": {"type": "STRING"},
                        "caption": {"type": "STRING"},
                        "explainScript": {"type": "STRING"},
                        "cards": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "badge": {"type": "STRING"},
                                    "fromText": {"type": "STRING"},
                                    "toText": {"type": "STRING"},
                                    "note": {"type": "STRING"},
                                },
                                "required": ["badge", "fromText", "toText", "note"],
                            },
                        },
                    },
                    "required": ["eyebrow", "title", "caption", "explainScript", "cards"],
                },
            },
            "dialogueTitle": {"type": "STRING"},
            "dialogueSetting": {"type": "STRING"},
            "dialogue": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "speaker": {"type": "STRING"},
                        "roleLabel": {"type": "STRING"},
                        "targetText": {"type": "STRING"},
                        "sourceText": {"type": "STRING"},
                        "icon": {"type": "STRING"},
                    },
                    "required": ["speaker", "roleLabel", "targetText", "sourceText", "icon"],
                },
            },
            "challenges": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "promptSource": {"type": "STRING"},
                        "hint": {"type": "STRING"},
                        "answerTarget": {"type": "STRING"},
                    },
                    "required": ["promptSource", "hint", "answerTarget"],
                },
            },
            "culturalTip": {
                "type": "OBJECT",
                "properties": {
                    "title": {"type": "STRING"},
                    "body": {"type": "STRING"},
                    "keyword": {"type": "STRING"},
                    "meaning": {"type": "STRING"},
                    "tipScript": {"type": "STRING"},
                },
                "required": ["title", "body", "keyword", "meaning", "tipScript"],
            },
        },
        "required": [
            "subtitle", "thumbnailBadge", "thumbnailPreviewTarget", "introScript",
            "outroScript", "soundBridges", "phrases", "visualMaps", "dialogueTitle",
            "dialogueSetting", "dialogue", "challenges", "culturalTip",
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
    style_profile: str = "no_slop_concise",
) -> tuple[dict[str, Any], dict[str, Any]]:
    if use_offline_seed:
        seed_path = SEEDS_DIR / "language_pilot.json"
        if seed_path.exists():
            print(f"  🌱 Using offline pilot seed: {seed_path.name}")
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            report = evaluate_script_quality(raw, style_profile_name=style_profile)
            print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100")
            return raw, report

    src_lang = series.get("sourceLanguageName", "English")
    tgt_lang = series.get("targetLanguageName", "Dutch")
    sp_a, sp_b = series.get("dialogueSpeakers", ["Speaker A", "Speaker B"])
    grounding = f"\n\nSOURCE / RESEARCH CONTEXT (ground all facts/examples in this material):\n{source_doc_text}\n" if source_doc_text else ""

    prompt = f"""You are an expert {src_lang}-to-{tgt_lang} language teacher creating Episode {episode['episodeNumber']} of "{series['title']}".
Level: {episode.get('level', 'A0')}
Module: {episode.get('moduleName', 'Module 1')}
Lesson Title: {episode['title']}
Focus: {episode.get('focus', episode['title'])}{grounding}

Write ALL explanations, scripts, tips, subtitles, and translations in natural {src_lang}.
Write ALL target examples, dialogue lines, and recall answers in natural, everyday {tgt_lang}.
Produce:
- 2 concise soundBridges connecting {src_lang} pronunciation anchors to {tgt_lang} sounds
- 4 practical phrases with color-coded blocks (role MUST be one of SUBJECT, VERB, MODE, OBJECT, TIME, PLACE, QUESTION)
- 1 visualMap with 3 comparison cards
- 4-turn realistic dialogue alternating between {sp_a} and {sp_b}
- 3 active-recall challenges
- 1 practical culturalTip relevant to daily life where {tgt_lang} is spoken
Keep spoken scripts crisp and friendly (1-2 sentences each) so the full lesson stays engaging (~4-6 minutes).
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
    tgt_code = series.get("targetLang", "nl")
    voices = series.get("voices", {})
    src_voice = voices.get("source", "en-US-AvaMultilingualNeural")
    tgt_female = voices.get("targetFemale", "nl-NL-FennaNeural")
    tgt_male = voices.get("targetMale", "nl-NL-MaartenNeural")
    src_locale = voices.get("sourceLocale", "en-US")
    tgt_locale = voices.get("targetLocale", "nl-NL")
    sp_a, sp_b = series.get("dialogueSpeakers", ["Colette", "Maarten"])
    active_profile = style_profile or series.get("styleProfile", "warm_teacher")

    raw, quality_report = generate_raw_content(
        series,
        episode,
        env_vars,
        use_offline_seed=use_offline_seed,
        source_doc_text=source_doc_text,
        llm_mode=llm_mode,
        style_profile=active_profile,
    )
    ui_labels = {**DEFAULT_UI_LABELS.get(src_code[:2], DEFAULT_UI_LABELS["en"]), **series.get("uiLabels", {})}

    # 1. Generate SVG visual maps with automated QA
    diagrams_dir = PUBLIC_DIR / series_id / "diagrams"
    visual_maps_meta: list[dict[str, Any]] = []
    for i, vm in enumerate(raw["visualMaps"], start=1):
        svg_path = diagrams_dir / f"ep{ep_num:03d}_map_{i}.svg"
        render_comparison_svg(
            vm.get("cards", []),
            svg_path,
            ep_num,
            left_label=ui_labels["fromLabel"],
            right_label=ui_labels["toLabel"],
        )
        visual_maps_meta.append({
            "id": f"vm_{i}",
            "eyebrow": vm["eyebrow"],
            "title": vm["title"],
            "caption": vm["caption"],
            "svgSrc": svg_path.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix(),
        })

    # 2. Generate SFX
    sfx = generate_sfx_bundle(series_id, ep_num, profile=series.get("sfxProfile", "marimba"))

    # 3. Synthesize all TTS clips
    clip_specs: list[dict[str, Any]] = [
        {"id": "intro", "text": raw["introScript"], "voice": src_voice, "locale": src_locale},
        {"id": "outro", "text": raw["outroScript"], "voice": src_voice, "locale": src_locale},
        {"id": "tip", "text": raw["culturalTip"]["tipScript"], "voice": src_voice, "locale": src_locale},
    ]
    for i, sb in enumerate(raw["soundBridges"], start=1):
        clip_specs.append({"id": f"sb_{i}_exp", "text": sb["explainScript"], "voice": src_voice, "locale": src_locale})
        clip_specs.append({"id": f"sb_{i}_slow", "text": sb["exampleTarget"], "voice": tgt_female, "locale": tgt_locale, "slow": True})
        clip_specs.append({"id": f"sb_{i}_norm", "text": sb["exampleTarget"], "voice": tgt_female, "locale": tgt_locale, "slow": False})
    for i, ph in enumerate(raw["phrases"], start=1):
        clip_specs.append({"id": f"ph_{i}_intro", "text": ph["introScript"], "voice": src_voice, "locale": src_locale})
        clip_specs.append({"id": f"ph_{i}_slow", "text": ph["targetText"], "voice": tgt_female, "locale": tgt_locale, "slow": True})
        clip_specs.append({"id": f"ph_{i}_norm", "text": ph["targetText"], "voice": tgt_female, "locale": tgt_locale, "slow": False})
    for i, vm in enumerate(raw["visualMaps"], start=1):
        clip_specs.append({"id": f"vm_{i}_exp", "text": vm["explainScript"], "voice": src_voice, "locale": src_locale})
    for i, turn in enumerate(raw["dialogue"], start=1):
        is_male = sp_b.lower() in turn["speaker"].lower() or i % 2 == 0
        clip_specs.append({
            "id": f"dlg_{i}",
            "text": turn["targetText"],
            "voice": tgt_male if is_male else tgt_female,
            "locale": tgt_locale,
        })
    for i, ch in enumerate(raw["challenges"], start=1):
        clip_specs.append({"id": f"ch_{i}_p", "text": ch["promptSource"], "voice": src_voice, "locale": src_locale})
        clip_specs.append({"id": f"ch_{i}_a", "text": ch["answerTarget"], "voice": tgt_female, "locale": tgt_locale})

    audio_dir = PUBLIC_DIR / series_id / "audio" / f"ep{ep_num:03d}"
    clips = synthesize_clips(clip_specs, tmp_dir / "tts_raw", audio_dir, env_vars, tts_mode=tts_mode)

    # 4. Assemble Remotion props + SRT segments + YouTube chapters
    ep_data: dict[str, Any] = {
        "template": "language_course",
        "seriesId": series_id,
        "seriesTitle": series["title"],
        "episodeNumber": ep_num,
        "slug": episode["slug"],
        "level": episode.get("level", "A0"),
        "moduleName": episode.get("moduleName", series.get("defaultModuleName", "Module 1")),
        "title": episode["title"],
        "subtitle": raw["subtitle"],
        "thumbnailBadge": raw["thumbnailBadge"],
        "thumbnailPreviewTarget": raw["thumbnailPreviewTarget"][:2],
        "theme": series.get("theme", "light"),
        "uiLabels": ui_labels,
        "introAudio": clips["intro"],
        "outroAudio": clips["outro"],
        "soundBridges": [
            {
                "sourceAnchor": sb["sourceAnchor"],
                "sourceExample": sb["sourceExample"],
                "targetSound": sb["targetSound"],
                "bridgeTip": sb["bridgeTip"],
                "exampleTarget": sb["exampleTarget"],
                "exampleSource": sb["exampleSource"],
                "explainAudio": clips[f"sb_{i}_exp"],
                "slowAudio": clips[f"sb_{i}_slow"],
                "normalAudio": clips[f"sb_{i}_norm"],
            }
            for i, sb in enumerate(raw["soundBridges"], start=1)
        ],
        "phrases": [
            {
                "id": f"p_{i}",
                "category": ph["category"],
                "sourceText": ph["sourceText"],
                "targetText": ph["targetText"],
                "literalGloss": ph["literalGloss"],
                "grammarTip": ph["grammarTip"],
                "icon": ph.get("icon", "chat"),
                "triggers": extract_visual_triggers(ph["targetText"], lang=tgt_code),
                "blocks": [
                    {
                        "target": b["target"],
                        "gloss": b["gloss"],
                        "role": b["role"] if b["role"] in ALLOWED_ROLES else "OBJECT",
                        "focal": bool(b.get("focal", False)),
                    }
                    for b in ph["blocks"]
                ],
                "introAudio": clips[f"ph_{i}_intro"],
                "slowAudio": clips[f"ph_{i}_slow"],
                "normalAudio": clips[f"ph_{i}_norm"],
            }
            for i, ph in enumerate(raw["phrases"], start=1)
        ],
        "visualMaps": [
            {**vm_meta, "explainAudio": clips[f"vm_{i}_exp"]}
            for i, vm_meta in enumerate(visual_maps_meta, start=1)
        ],
        "dialogueTitle": raw["dialogueTitle"],
        "dialogueSetting": raw["dialogueSetting"],
        "dialogue": [
            {
                "speaker": turn["speaker"],
                "side": "right" if (sp_b.lower() in turn["speaker"].lower() or i % 2 == 0) else "left",
                "roleLabel": turn["roleLabel"],
                "targetText": turn["targetText"],
                "sourceText": turn["sourceText"],
                "icon": turn.get("icon", "chat"),
                "triggers": extract_visual_triggers(turn["targetText"], lang=tgt_code, max_triggers=2),
                "audio": clips[f"dlg_{i}"],
            }
            for i, turn in enumerate(raw["dialogue"], start=1)
        ],
        "challenges": [
            {
                "promptSource": ch["promptSource"],
                "hint": ch["hint"],
                "answerTarget": ch["answerTarget"],
                "promptAudio": clips[f"ch_{i}_p"],
                "thinkFrames": DEFAULT_THINK_FRAMES,
                "answerAudio": clips[f"ch_{i}_a"],
            }
            for i, ch in enumerate(raw["challenges"], start=1)
        ],
        "culturalTip": {
            "title": raw["culturalTip"]["title"],
            "body": raw["culturalTip"]["body"],
            "keyword": raw["culturalTip"]["keyword"],
            "meaning": raw["culturalTip"]["meaning"],
            "tipAudio": clips["tip"],
        },
        "sfx": sfx,
        "qualityReport": quality_report,
    }

    # Build frame-exact SRT + chapters
    srt_segments: list[tuple[int, int, str]] = []
    chapters: list[tuple[int, str]] = []
    cursor = 0

    chapters.append((cursor, ui_labels["stageIntro"]))
    srt_segments.append((cursor, cursor + clips["intro"]["frames"], raw["introScript"]))
    cursor += clips["intro"]["frames"]

    chapters.append((cursor, ui_labels["stageSounds"]))
    for i, sb in enumerate(raw["soundBridges"], start=1):
        for cid, txt in [
            (f"sb_{i}_exp", sb["explainScript"]),
            (f"sb_{i}_slow", f"{sb['exampleTarget']} ({sb['exampleSource']})"),
            (f"sb_{i}_norm", sb["exampleTarget"]),
        ]:
            f = clips[cid]["frames"]
            srt_segments.append((cursor, cursor + f, txt))
            cursor += f

    chapters.append((cursor, ui_labels["stagePhrases"]))
    for i, ph in enumerate(raw["phrases"], start=1):
        for cid, txt in [
            (f"ph_{i}_intro", ph["introScript"]),
            (f"ph_{i}_slow", f"{ph['targetText']} — {ph['sourceText']}"),
            (f"ph_{i}_norm", ph["targetText"]),
        ]:
            f = clips[cid]["frames"]
            srt_segments.append((cursor, cursor + f, txt))
            cursor += f

    chapters.append((cursor, ui_labels["stageMap"]))
    for i, vm in enumerate(raw["visualMaps"], start=1):
        f = clips[f"vm_{i}_exp"]["frames"]
        srt_segments.append((cursor, cursor + f, vm["explainScript"]))
        cursor += f

    chapters.append((cursor, ui_labels["stageDialogue"]))
    for i, turn in enumerate(raw["dialogue"], start=1):
        f = clips[f"dlg_{i}"]["frames"]
        srt_segments.append((cursor, cursor + f, f"{turn['speaker']}: {turn['targetText']} ({turn['sourceText']})"))
        cursor += f

    chapters.append((cursor, ui_labels["stageChallenge"]))
    for i, ch in enumerate(raw["challenges"], start=1):
        fp = clips[f"ch_{i}_p"]["frames"]
        srt_segments.append((cursor, cursor + fp, ch["promptSource"]))
        cursor += fp + DEFAULT_THINK_FRAMES
        fa = clips[f"ch_{i}_a"]["frames"]
        srt_segments.append((cursor, cursor + fa, ch["answerTarget"]))
        cursor += fa

    chapters.append((cursor, ui_labels["stageTip"]))
    srt_segments.append((cursor, cursor + clips["tip"]["frames"], raw["culturalTip"]["tipScript"]))
    cursor += clips["tip"]["frames"]

    srt_segments.append((cursor, cursor + clips["outro"]["frames"], raw["outroScript"]))

    bullets = [f"**{p['targetText']}** → {p['sourceText']}" for p in ep_data["phrases"][:4]]
    return ep_data, srt_segments, chapters, bullets
