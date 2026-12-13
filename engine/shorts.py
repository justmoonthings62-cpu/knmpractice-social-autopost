#!/usr/bin/env python3
"""
Zero-Cost 9:16 Vertical Reels / YouTube Shorts / TikTok Repurposer ($0 extra LLM/TTS).
Converts any existing episode JSON (exam_drill, language_course, checklist_guide, explainer)
into a crisp 1080x1920 vertical video using the already-synthesized .mp3 clips.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from .config import CACHE_DIR, REMOTION_BIN, ROOT_DIR, build_subprocess_env


def episode_to_short_props(
    ep: dict[str, Any],
    *,
    brand_handle: str = "knmpractice.nl",
) -> dict[str, Any]:
    tmpl = ep.get("template", "explainer")
    cta_url = ep.get("guideUrl") or "knmpractice.nl"
    ep_num = int(ep.get("episodeNumber", 1))
    sfx = ep.get("sfx") or {}

    if tmpl == "exam_drill" and ep.get("drills"):
        d = ep["drills"][0]
        mode = str(ep.get("examMode", "A2")).upper()
        return {
            "template": "short_9x16",
            "seriesTitle": ep.get("seriesTitle", "Inburgering A2"),
            "episodeNumber": ep_num,
            "theme": "dark",
            "brandHandle": brand_handle,
            "ctaUrl": cta_url,
            "badge": f"DUO {mode} A2 QUIZ",
            "hookHeadline": f"Can You Pass This DUO {mode} A2 Question?",
            "promptHeadline": d.get("questionNl") or d.get("contextNl", ""),
            "promptSubtext": d.get("contextNl", "")[:140] if mode != "LUISTEREN" else "🎧 Listen carefully!",
            "options": (d.get("options") or [])[:3] if mode in ("LEZEN", "LUISTEREN") else [],
            "correctIndex": int(d.get("correctIndex", 0)),
            "answerText": d.get("modelAnswerNl", ""),
            "tipText": d.get("trapWarning") or d.get("reusableFrame", ""),
            "hookFrames": 60,
            "promptAudio": d.get("promptAudio", {"durationSec": 3, "frames": 90}),
            "thinkFrames": 150,
            "answerAudio": d.get("answerAudio", {"durationSec": 3, "frames": 90}),
            "sfx": sfx,
        }

    if tmpl == "language_course" and ep.get("challenges"):
        ch = ep["challenges"][0]
        tip = ep.get("culturalTip") or {}
        return {
            "template": "short_9x16",
            "seriesTitle": ep.get("seriesTitle", "Dutch A0"),
            "episodeNumber": ep_num,
            "theme": "dark",
            "brandHandle": brand_handle,
            "ctaUrl": cta_url,
            "badge": "5-SECOND DUTCH TEST",
            "hookHeadline": "Can You Say This in Natural Dutch?",
            "promptHeadline": ch.get("promptSource", ""),
            "promptSubtext": f"Hint: {ch.get('hint', '')}",
            "options": [],
            "answerText": ch.get("answerTarget", ""),
            "tipText": tip.get("body") or "Practice saying it out loud twice!",
            "hookFrames": 60,
            "promptAudio": ch.get("promptAudio", {"durationSec": 3, "frames": 90}),
            "thinkFrames": 150,
            "answerAudio": ch.get("answerAudio", {"durationSec": 3, "frames": 90}),
            "sfx": sfx,
        }

    quiz = ep.get("quiz") or {}
    return {
        "template": "short_9x16",
        "seriesTitle": ep.get("seriesTitle", "Visual Guide"),
        "episodeNumber": ep_num,
        "theme": "dark",
        "brandHandle": brand_handle,
        "ctaUrl": cta_url,
        "badge": "60-SECOND QUIZ",
        "hookHeadline": ep.get("title", "Quick Knowledge Check"),
        "promptHeadline": quiz.get("question", ep.get("title", "")),
        "promptSubtext": ep.get("subtitle", ""),
        "options": (quiz.get("options") or [])[:3],
        "correctIndex": int(quiz.get("correctIndex", 0)),
        "answerText": (quiz.get("options") or ["See explanation"])[int(quiz.get("correctIndex", 0))],
        "tipText": quiz.get("explanation", "Save this for later!"),
        "hookFrames": 60,
        "promptAudio": quiz.get("promptAudio", {"durationSec": 3, "frames": 90}),
        "thinkFrames": 150,
        "answerAudio": quiz.get("answerAudio", {"durationSec": 3, "frames": 90}),
        "sfx": sfx,
    }


def render_short_video(
    ep: dict[str, Any],
    out_mp4: Path,
    *,
    bundle: str = ".cache/bundle",
    brand_handle: str = "@knmpractice",
    concurrency: int = 4,
) -> tuple[Path, Path]:
    """Render a 1080x1920 9:16 vertical Short/Reel MP4 + caption file atomically."""
    props = episode_to_short_props(ep, brand_handle=brand_handle)
    bundle_arg = bundle if Path(bundle).exists() else "src/index.ts"
    stage_dir = CACHE_DIR / "staging" / "shorts"
    stage_dir.mkdir(parents=True, exist_ok=True)
    props_path = stage_dir / f"{out_mp4.stem}_props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    staged_mp4 = stage_dir / out_mp4.name
    sub_env = build_subprocess_env()
    print(f"📱 Rendering 9:16 Vertical Short/Reel (1080x1920) -> {out_mp4.name}")
    subprocess.run(
        [
            REMOTION_BIN, "render", bundle_arg, "ShortVideo9x16", str(staged_mp4),
            f"--props={props_path}", f"--concurrency={concurrency}", "--timeout=300000",
        ],
        check=True,
        env=sub_env,
        cwd=str(ROOT_DIR),
    )
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    os.replace(staged_mp4, out_mp4)

    cap_path = out_mp4.with_name(f"{out_mp4.stem}_caption.txt")
    is_es = "_es" in str(ep.get("seriesId", "")) or "spanish" in str(ep.get("seriesId", ""))
    if is_es:
        cap_txt = (
            f"{props['hookHeadline']} 👇\n\n"
            f"¡Escribe tu respuesta en los comentarios antes de que termine el contador!\n"
            f"💾 Guarda este Reel para repasar.\n"
            f"📚 Lección completa en 1080p y guía gratis: {props['ctaUrl']}\n\n"
            f"#InburgeringA2 #AprenderNeerlandés #VivirEnPaísesBajos #Shorts #Reels\n"
        )
    else:
        cap_txt = (
            f"{props['hookHeadline']} 👇\n\n"
            f"Drop your answer in the comments before the timer hits 0!\n"
            f"💾 Save this Reel to practice later.\n"
            f"📚 Full 1080p lesson & free study guide: {props['ctaUrl']}\n\n"
            f"#InburgeringA2 #LearnDutch #DutchExam #Shorts #Reels\n"
        )
    cap_path.write_text(cap_txt, encoding="utf-8")
    return out_mp4, cap_path
