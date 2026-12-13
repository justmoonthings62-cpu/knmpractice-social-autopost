#!/usr/bin/env python3
"""
Universal $0 Commercial-Safe LLM Client with Smart Free-Tier Quota Waterfall:
  1. High-Throughput Free Tier (1,000 RPD): gemini-3.5-flash-lite (500) -> gemini-3.1-flash-lite (500)
  2. Flagship Free Tier (100 RPD): gemini-3.8-flash -> gemini-3.6-flash -> gemini-3-flash -> gemini-2.5-flash-lite
  3. Massive Overflow Free Tier (28,800 RPD): gemma-4-31b-it (14.4K) -> gemma-4-26b-it (14.4K)
  4. Automatic Local Fallback: Ollama / LM Studio / llama.cpp (unlimited offline)

Skips 0/0 models (e.g. gemini-2.0-flash, gemini-3.1-pro) automatically.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

# Ordered by active AI Studio Free-Tier RPD & speed (total ~29,900+ RPD)
HIGH_VOLUME_MODELS = [
    "gemini-3.5-flash-lite",   # 15 RPM, 250K TPM, 500 RPD
    "gemini-3.1-flash-lite",   # 15 RPM, 250K TPM, 500 RPD
    "gemma-4-31b-it",          # 30 RPM, 16K TPM, 14.4K RPD
    "gemma-4-26b-it",          # 30 RPM, 16K TPM, 14.4K RPD
]

FLAGSHIP_MODELS = [
    "gemini-3.8-flash",        # 5 RPM, 250K TPM, 20 RPD
    "gemini-3.6-flash",        # 5 RPM, 250K TPM, 20 RPD
    "gemini-3-flash",          # 5 RPM, 250K TPM, 20 RPD
    "gemini-2.5-flash-lite",   # 10 RPM, 250K TPM, 20 RPD
    "gemini-2.5-flash",
]

DEFAULT_GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemma-4-31b-it",
    "gemma-4-26b-it",
]

LOCAL_ENGINE_ENDPOINTS = [
    ("Ollama", "http://127.0.0.1:11434/v1"),
    ("LM Studio", "http://127.0.0.1:1234/v1"),
    ("llama.cpp", "http://127.0.0.1:8080/v1"),
]

PREFERRED_LOCAL_PREFIXES = ("qwen", "mistral", "phi", "gemma", "llama", "deepseek")


def select_model_waterfall(tier: str = "auto") -> list[str]:
    if tier == "high_volume":
        return [*HIGH_VOLUME_MODELS, *FLAGSHIP_MODELS]
    if tier == "flagship":
        return [*FLAGSHIP_MODELS, *HIGH_VOLUME_MODELS]
    return list(DEFAULT_GEMINI_MODELS)


def discover_local_llm(env_vars: dict[str, str] | None = None) -> tuple[str, str, str] | None:
    """Probe local OpenAI-compatible engines (Ollama, LM Studio, llama.cpp)."""
    env_vars = env_vars or {}
    custom_url = (env_vars.get("LOCAL_LLM_BASE_URL") or os.environ.get("LOCAL_LLM_BASE_URL") or "").strip().rstrip("/")
    custom_model = (env_vars.get("LOCAL_LLM_MODEL") or os.environ.get("LOCAL_LLM_MODEL") or "").strip()

    candidates = []
    if custom_url:
        candidates.append(("Custom Local", custom_url))
    candidates.extend(LOCAL_ENGINE_ENDPOINTS)

    for name, base_url in candidates:
        try:
            req = urllib.request.Request(f"{base_url}/models", method="GET")
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]
            if not models:
                continue
            if custom_model and custom_model in models:
                return name, base_url, custom_model
            for pref in PREFERRED_LOCAL_PREFIXES:
                hit = next((m for m in models if pref in m.lower()), None)
                if hit:
                    return name, base_url, hit
            return name, base_url, models[0]
        except Exception:
            continue
    return None


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def call_local_openai_json(
    prompt: str,
    schema: dict[str, Any],
    base_url: str,
    model_id: str,
    *,
    temperature: float = 0.5,
    timeout_sec: int = 240,
) -> dict[str, Any]:
    system_msg = (
        "You are a structured educational content generator. "
        "Return ONLY valid JSON matching the exact schema below with no markdown fences or extra prose.\n"
        f"JSON_SCHEMA:\n{json.dumps(schema)}"
    )
    payload = {
        "model": model_id,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    return _extract_json_object(content)


def _build_ai_studio_payload(model_name: str, prompt: str, schema: dict[str, Any], temperature: float) -> dict[str, Any]:
    """Gemma models on AI Studio use prompt-embedded JSON instructions; Gemini models use responseSchema."""
    if model_name.startswith("gemma"):
        gemma_prompt = (
            f"{prompt}\n\nReturn ONLY raw valid JSON matching this schema (no markdown fences):\n"
            f"{json.dumps(schema)}"
        )
        return {
            "contents": [{"parts": [{"text": gemma_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
    return {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": schema,
            "temperature": temperature,
        },
    }


def call_gemini_json(
    prompt: str,
    schema: dict[str, Any],
    api_key: str,
    *,
    models: list[str] | None = None,
    tier: str = "auto",
    temperature: float = 0.65,
    max_rounds: int = 2,
    timeout_sec: int = 180,
    llm_mode: str = "auto",
    env_vars: dict[str, str] | None = None,
) -> dict[str, Any]:
    if llm_mode == "local":
        found = discover_local_llm(env_vars)
        if not found:
            raise RuntimeError(
                "No local LLM engine detected (checked Ollama :11434, LM Studio :1234, llama.cpp :8080)."
            )
        name, base_url, model_id = found
        print(f"  🧠 Using local engine {name} ({model_id})...")
        return call_local_openai_json(prompt, schema, base_url, model_id, temperature=temperature)

    last_err: Exception | None = None
    if api_key:
        model_list = models or select_model_waterfall(tier)
        for round_idx in range(max_rounds):
            for model_name in model_list:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                payload = _build_ai_studio_payload(model_name, prompt, schema, temperature)
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": api_key,
                    },
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                        body = json.loads(resp.read().decode("utf-8"))
                    text = body["candidates"][0]["content"]["parts"][0]["text"]
                    return _extract_json_object(text)
                except Exception as exc:
                    last_err = exc
                    print(f"  ⚠ AI Studio {model_name} unavailable ({exc}), rotating waterfall...")
                    time.sleep(1.5)
            if round_idx < max_rounds - 1:
                print("  ⏳ All AI Studio models busy (503/429), waiting 10s before retry...")
                time.sleep(10)

    if llm_mode == "auto":
        found = discover_local_llm(env_vars)
        if found:
            name, base_url, model_id = found
            print(f"  🧠 Cloud LLM unavailable -> automatically falling back to local {name} ({model_id})...")
            return call_local_openai_json(prompt, schema, base_url, model_id, temperature=temperature)

    raise RuntimeError(
        f"LLM generation failed (AI Studio: {last_err or 'missing GEMINI_API_KEY'}; no local Ollama/LM Studio server running). "
        "Set GEMINI_API_KEY in .env, start Ollama/LM Studio, or pass --offline-seed."
    )


def generate_with_quality_gate(
    prompt: str,
    schema: dict[str, Any],
    api_key: str,
    *,
    style_profile: str = "no_slop_concise",
    tier: str = "auto",
    llm_mode: str = "auto",
    env_vars: dict[str, str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    from .scorers import evaluate_script_quality, format_rewrite_feedback, get_style_profile

    profile = get_style_profile(style_profile)
    enriched_prompt = f"{prompt}\n\n{profile['promptDirective']}\n"

    raw = call_gemini_json(
        enriched_prompt, schema, api_key, tier=tier, llm_mode=llm_mode, env_vars=env_vars
    )
    report = evaluate_script_quality(raw, style_profile_name=style_profile)
    print(f"  🧪 Quality Gate ({style_profile}): {report['overallScore']}/100 ({'PASS' if report['passed'] else 'REWRITE'})")

    if not report["passed"]:
        print(f"  ✍️  Auto-rewriting script to fix {len(report['issues'])} issue(s)...")
        retry_prompt = enriched_prompt + format_rewrite_feedback(report)
        raw_v2 = call_gemini_json(
            retry_prompt, schema, api_key, tier="high_volume", llm_mode=llm_mode, env_vars=env_vars
        )
        report_v2 = evaluate_script_quality(raw_v2, style_profile_name=style_profile)
        print(f"  🧪 Quality Gate (after rewrite): {report_v2['overallScore']}/100")
        if report_v2["overallScore"] >= report["overallScore"]:
            return raw_v2, report_v2

    return raw, report
