#!/usr/bin/env python3
"""
Unified $0 Triple-Tier Hybrid TTS Engine:
  1. Azure Speech Free F0 (parallelized, strict free-tier guard)
  2. edge-tts (free Microsoft neural voices for any language, zero API keys)
  3. sherpa-onnx offline VITS (100% local public-domain fallback)

Every synthesized clip is mastered via ffmpeg (highpass + loudnorm) and frame-measured via ffprobe.
"""

from __future__ import annotations

import base64
import html
import http.client
import json
import math
import subprocess
import time
import urllib.error
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .config import EDGE_TTS_BIN, FFMPEG_BIN, FFPROBE_BIN, FPS, NODE_BIN, PUBLIC_DIR, ROOT_DIR

OFFLINE_WORKER = ROOT_DIR / "engine" / "offline_tts.mjs"

# Free-tier Gemini TTS models (10 RPD each = 40 RPD combined, 3 RPM each)
GEMINI_TTS_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts",
    "gemini-2.5-flash-tts",
]


def probe_duration_sec(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


def master_to_mp3(in_audio: Path, out_mp3: Path, pad_frames: int = 16) -> dict[str, Any]:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    af = "highpass=f=75,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(
        [
            FFMPEG_BIN,
            "-y",
            "-i",
            str(in_audio),
            "-af",
            af,
            "-ar",
            "48000",
            "-ac",
            "1",
            "-b:a",
            "192k",
            str(out_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    dur = probe_duration_sec(out_mp3)
    frames = max(36, int(math.ceil(dur * FPS)) + pad_frames)
    rel = out_mp3.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix()
    return {"src": rel, "durationSec": round(dur, 2), "frames": frames}


def _synth_azure_wav(text: str, voice: str, rate: str, locale: str, out_wav: Path, env_vars: dict[str, str]) -> None:
    if "MAI-Voice" in voice or "DragonHD" in voice:
        raise RuntimeError(f"Blocked paid voice '{voice}' (Free F0 guard).")
    key = env_vars["AZURE_SPEECH_KEY"]
    region = env_vars.get("AZURE_SPEECH_REGION") or "westeurope"
    ssml = (
        f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{locale}'>"
        f"<voice name='{voice}'><prosody rate='{rate}'>{html.escape(text)}</prosody></voice>"
        f"</speak>"
    )
    for attempt in range(3):
        req = urllib.request.Request(
            f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
            data=ssml.encode("utf-8"),
            headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm",
                "User-Agent": "JMTContentGenerator",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                out_wav.write_bytes(resp.read())
            time.sleep(0.25)
            return
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise RuntimeError(f"Azure Speech HTTP {exc.code} (F0 quota/key error)") from exc
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
        except (http.client.IncompleteRead, TimeoutError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))


def _synth_gemini_tts_wav(text: str, voice_hint: str, slow: bool, out_wav: Path, api_key: str, model_idx: int = 0) -> None:
    """Synthesize a clip via Gemini Free-Tier Cloud TTS (rotates across all 4 free TTS models)."""
    prebuilt = "Kore" if any(k in voice_hint.lower() for k in ("ava", "dalia", "fenna", "colette", "female")) else "Puck"
    prompt_text = f"Speak slowly and clearly: {text}" if slow else text
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": prebuilt}},
            },
        },
    }
    last_err: Exception | None = None
    for offset in range(len(GEMINI_TTS_MODELS)):
        model_name = GEMINI_TTS_MODELS[(model_idx + offset) % len(GEMINI_TTS_MODELS)]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            inline = body["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm_bytes = base64.b64decode(inline["data"])
            out_wav.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(out_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm_bytes)
            time.sleep(0.35)
            return
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"All Gemini Free TTS models unavailable: {last_err}")


def _synth_edge_tts(text: str, voice: str, rate: str, out_raw_mp3: Path) -> None:
    cmd = [EDGE_TTS_BIN, "--voice", voice, "--text", text, "--write-media", str(out_raw_mp3)]
    if rate and rate != "0%":
        cmd.extend(["--rate", rate])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _offline_voice_key(voice_name: str, locale: str) -> str:
    low = f"{voice_name} {locale}".lower()
    if low.startswith("es") or "es-mx" in low or "es-es" in low:
        return "es_mx"
    if "nl-" in low or "dutch" in low:
        if "maarten" in low or "male" in low or "pim" in low:
            return "nl_male"
        return "nl_female"
    return "en_us"


def synthesize_clips(
    clip_specs: list[dict[str, Any]],
    tmp_dir: Path,
    audio_dir: Path,
    env_vars: dict[str, str],
    *,
    tts_mode: str = "auto",
) -> dict[str, dict[str, Any]]:
    """
    clip_specs item format:
      {
        "id": str,
        "text": str,
        "voice": str,        # e.g. "en-US-AvaMultilingualNeural"
        "locale": str,       # e.g. "en-US"
        "slow": bool,        # optional
        "rate": str,         # optional override, e.g. "-24%"
        "padFrames": int,    # optional
      }
    tts_mode: "auto" (azure -> edge -> offline), "azure", "edge", "offline"
    """
    tmp_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)

    azure_key = (env_vars.get("AZURE_SPEECH_KEY") or "").strip()
    gemini_key = (env_vars.get("GEMINI_API_KEY") or "").strip()
    order: list[str]
    if tts_mode == "offline":
        order = ["offline"]
    elif tts_mode == "edge":
        print("  ℹ Using edge-tts (dev/preview mode; use 'azure', 'gemini', or 'offline' for commercial production).")
        order = ["edge", "offline"]
    elif tts_mode == "azure":
        order = ["azure"]
    elif tts_mode == "gemini":
        order = ["gemini", "offline"]
    else:
        # Commercial-safe cloud-first waterfall: Azure Free F0 -> Gemini Free TTS (if <= 10 clips) -> local sherpa-onnx
        order = []
        if azure_key:
            order.append("azure")
        if gemini_key and len(clip_specs) <= 10:
            order.append("gemini")
        order.append("offline")

    raw_outputs: dict[str, Path] = {}
    last_err: Exception | None = None

    for engine_name in order:
        try:
            if engine_name == "azure":
                print(f"  🎙️ Synthesizing {len(clip_specs)} clips in parallel via Azure Speech Free F0...")

                def _run_azure(spec: dict[str, Any]) -> tuple[str, Path]:
                    out_wav = tmp_dir / f"{spec['id']}.wav"
                    rate = spec.get("rate") or ("-24%" if spec.get("slow") else "0%")
                    _synth_azure_wav(
                        spec["text"],
                        spec["voice"],
                        rate,
                        spec.get("locale", "en-US"),
                        out_wav,
                        env_vars,
                    )
                    return spec["id"], out_wav

                with ThreadPoolExecutor(max_workers=4) as pool:
                    for cid, path in pool.map(_run_azure, clip_specs):
                        raw_outputs[cid] = path
                break

            if engine_name == "gemini":
                print(f"  🎙️ Synthesizing {len(clip_specs)} clips via Gemini Free-Tier Cloud TTS (4-model rotation)...")
                for idx, spec in enumerate(clip_specs):
                    out_wav = tmp_dir / f"{spec['id']}.wav"
                    _synth_gemini_tts_wav(
                        spec["text"], spec["voice"], bool(spec.get("slow")), out_wav, gemini_key, model_idx=idx
                    )
                    raw_outputs[spec["id"]] = out_wav
                break

            if engine_name == "edge":
                print(f"  🎙️ Synthesizing {len(clip_specs)} clips in parallel via free edge-tts...")

                def _run_edge(spec: dict[str, Any]) -> tuple[str, Path]:
                    out_raw = tmp_dir / f"{spec['id']}_raw.mp3"
                    rate = spec.get("rate") or ("-24%" if spec.get("slow") else "0%")
                    _synth_edge_tts(spec["text"], spec["voice"], rate, out_raw)
                    return spec["id"], out_raw

                with ThreadPoolExecutor(max_workers=4) as pool:
                    for cid, path in pool.map(_run_edge, clip_specs):
                        raw_outputs[cid] = path
                break

            if engine_name == "offline":
                print(f"  🎙️ Synthesizing {len(clip_specs)} clips locally via sherpa-onnx VITS (100% offline)...")
                jobs = []
                for spec in clip_specs:
                    out_wav = tmp_dir / f"{spec['id']}.wav"
                    jobs.append({
                        "voice": _offline_voice_key(spec["voice"], spec.get("locale", "en-US")),
                        "speed": 0.78 if spec.get("slow") else 1.0,
                        "text": spec["text"],
                        "outWav": str(out_wav),
                    })
                    raw_outputs[spec["id"]] = out_wav
                jobs_path = tmp_dir / "offline_tts_jobs.json"
                jobs_path.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
                subprocess.run([NODE_BIN, str(OFFLINE_WORKER), str(jobs_path)], check=True)
                break
        except Exception as exc:
            last_err = exc
            raw_outputs.clear()
            print(f"  ⚠ TTS tier '{engine_name}' unavailable ({exc}); falling back...")
    else:
        raise RuntimeError(f"All TTS tiers failed: {last_err}")

    results: dict[str, dict[str, Any]] = {}
    for spec in clip_specs:
        cid = spec["id"]
        out_mp3 = audio_dir / f"{cid}.mp3"
        results[cid] = master_to_mp3(
            raw_outputs[cid],
            out_mp3,
            pad_frames=int(spec.get("padFrames", 16)),
        )
    return results
