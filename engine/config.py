#!/usr/bin/env python3
"""Configuration loader, binary discovery, and series spec helpers."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
SERIES_DIR = ROOT_DIR / "series"
SEEDS_DIR = ROOT_DIR / "seeds"
PUBLIC_DIR = ROOT_DIR / "public"
OUTPUT_DIR = ROOT_DIR / "output"
CACHE_DIR = ROOT_DIR / ".cache"

MANIM_BIN = "/Users/diyawadhwani/miniforge3/envs/manim_env/bin"
FPS = 30
DEFAULT_THINK_FRAMES = 150  # 5.0 seconds


def resolve_bin(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    candidate = Path(MANIM_BIN) / name
    if candidate.exists():
        return str(candidate)
    return name


FFMPEG_BIN = resolve_bin("ffmpeg")
FFPROBE_BIN = resolve_bin("ffprobe")
NODE_BIN = resolve_bin("node")
EDGE_TTS_BIN = resolve_bin("edge-tts")
REMOTION_BIN = str(ROOT_DIR / "node_modules" / ".bin" / "remotion")


def build_subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{MANIM_BIN}:{env.get('PATH', '')}"
    return env


def load_env(env_path: Path | None = None) -> dict[str, str]:
    """Load key=value pairs from .env plus process environment."""
    out: dict[str, str] = {}
    path = env_path or (ROOT_DIR / ".env")
    if path.exists():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    for key in ("GEMINI_API_KEY", "AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION"):
        if os.environ.get(key) and not out.get(key):
            out[key] = os.environ[key]
    return out


def list_series_ids() -> list[str]:
    if not SERIES_DIR.exists():
        return []
    return sorted(p.stem for p in SERIES_DIR.glob("*.json"))


def load_series(series_ref: str) -> dict[str, Any]:
    """Load a series JSON config by series_id (from series/) or explicit path."""
    direct = Path(series_ref)
    if direct.exists() and direct.is_file():
        return json.loads(direct.read_text(encoding="utf-8"))
    candidate = SERIES_DIR / f"{series_ref}.json"
    if candidate.exists():
        return json.loads(candidate.read_text(encoding="utf-8"))
    available = ", ".join(list_series_ids()) or "(none)"
    raise FileNotFoundError(
        f"Series config '{series_ref}' not found. Available series: {available}"
    )


def get_episode_spec(series: dict[str, Any], episode_number: int) -> dict[str, Any]:
    for ep in series.get("episodes", []):
        if int(ep["episodeNumber"]) == int(episode_number):
            return ep
    raise KeyError(
        f"Episode {episode_number} not found in series '{series.get('seriesId')}'."
    )
