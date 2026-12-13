#!/usr/bin/env python3
"""
Free-Tier Cloud Utilities (Phase D — $0, Commercial-Safe, MIT-clean):
  1. transcribe_audio_memo() : Uses Gemini Transcribe 1 (300 RPD) / Flash Lite to turn any
                               .mp3/.m4a/.wav voice memo into grounded text (--source-audio).
  2. auto_route_template()   : Uses Gemini Decision 1 (10,000 RPD) + deterministic offline
                               fallback to pick the best template for any raw --topic.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import urllib.request
from pathlib import Path

TRANSCRIBE_MODELS = [
    "gemini-transcribe-1",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]

VALID_TEMPLATES = ("language_course", "checklist_guide", "exam_drill", "social_carousel", "explainer")


def transcribe_audio_memo(audio_path: str | Path, api_key: str) -> str:
    """Transcribe a local voice memo (.mp3/.m4a/.wav/.ogg) via Gemini Free Tier."""
    p = Path(audio_path).expanduser().resolve()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Audio memo not found: {p}")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required to transcribe --source-audio.")

    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "audio/mp4"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": "Transcribe this voice memo accurately into clean, structured paragraphs."},
                    {"inlineData": {"mimeType": mime, "data": b64}},
                ]
            }
        ]
    }
    last_err: Exception | None = None
    for model_name in TRANSCRIBE_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return body["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"Voice memo transcription failed across free models: {last_err}")


def deterministic_route_template(topic: str) -> str:
    """Zero-key deterministic template router fallback."""
    low = topic.lower()
    if any(k in low for k in ("carousel", "instagram", "facebook", "slides", "photo post")):
        return "social_carousel"
    if any(k in low for k in ("lezen", "luisteren", "schrijven", "spreken", "duo exam", "mock exam")):
        return "exam_drill"
    if any(k in low for k in ("checklist", "first 30 days", "ona", "register", "bsn", "digid", "step-by-step")):
        return "checklist_guide"
    if any(k in low for k in ("dutch phrase", "pronounce", "pronunciation", "grammar", "vocabulary", "neerlandés", "words in dutch")):
        return "language_course"
    return "explainer"


def auto_route_template(topic: str, api_key: str = "") -> str:
    """Pick the optimal content template using deterministic rules or Gemini Decision 1 (10K RPD)."""
    fast_guess = deterministic_route_template(topic)
    if not api_key:
        return fast_guess

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            f"Choose the single best template for this topic: '{topic}'. "
                            f"Reply with ONLY one word from: {', '.join(VALID_TEMPLATES)}."
                        )
                    }
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0},
    }
    for model_name in ("gemini-decision-1", "gemini-3.5-flash-lite"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            ans = body["candidates"][0]["content"]["parts"][0]["text"].strip().lower()
            for valid in VALID_TEMPLATES:
                if valid in ans:
                    return valid
        except Exception:
            continue
    return fast_guess
