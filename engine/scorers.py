#!/usr/bin/env python3
"""
Pluggable Deterministic Script Quality Scorers & Style Profiles (MIT-clean, $0).
Inspired by Heretic's pluggable Scorer + config-profile architecture, applied to
educational video scripts BEFORE spending TTS or Remotion render time:
  - AntiSlopScorer    : Detects cliché AI filler & sycophantic phrasing (EN + ES)
  - PacingScorer      : Validates spoken word budget & per-slide conciseness
  - ReadabilityScorer : Validates mobile-first card text length & sentence simplicity
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

SLOP_PATTERNS = [
    r"\bdelve into\b",
    r"\btapestry\b",
    r"\bgame[- ]changer\b",
    r"\bunlock the secrets?\b",
    r"\bin today'?s fast[- ]paced world\b",
    r"\bembark on a journey\b",
    r"\blet'?s dive (?:right )?in\b",
    r"\bdive deep into\b",
    r"\bit'?s important to note\b",
    r"\bwithout further ado\b",
    r"\brevolutioniz(?:e|ing)\b",
    r"\bseamless(?:ly)?\b",
    r"\bcutting[- ]edge\b",
    r"\bharness the power\b",
    r"\ben el mundo actual\b",
    r"\bsin más preámbulos\b",
    r"\bsumergirnos en\b",
]

STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "no_slop_concise": {
        "promptDirective": (
            "STYLE PROFILE (no_slop_concise): Write crisp, direct, human-sounding scripts. "
            "Never use AI clichés ('delve into', 'game-changer', 'dive right in', 'fast-paced world', 'unlock the secrets'). "
            "Keep every spoken segment under 45 words and every on-screen card concise for mobile screens."
        ),
        "maxWordsPerSegment": 50,
        "maxCardTitleChars": 78,
        "minPassScore": 80,
    },
    "warm_teacher": {
        "promptDirective": (
            "STYLE PROFILE (warm_teacher): Speak like a calm, encouraging human tutor. "
            "Use short, clear sentences with zero jargon and zero AI clichés. Keep spoken segments under 55 words."
        ),
        "maxWordsPerSegment": 60,
        "maxCardTitleChars": 82,
        "minPassScore": 78,
    },
    "fast_explainer": {
        "promptDirective": (
            "STYLE PROFILE (fast_explainer): High-signal, punchy, conclusion-first narration. "
            "Every sentence must deliver a concrete fact, example, or takeaway. Zero filler words. Max 40 words per segment."
        ),
        "maxWordsPerSegment": 45,
        "maxCardTitleChars": 72,
        "minPassScore": 82,
    },
    "strict_checklist": {
        "promptDirective": (
            "STYLE PROFILE (strict_checklist): Imperative, action-first instructions with exact deadlines and document names. "
            "Zero fluff, zero clichés. Keep every step crystal clear."
        ),
        "maxWordsPerSegment": 52,
        "maxCardTitleChars": 76,
        "minPassScore": 80,
    },
}


@dataclass
class ScorerResult:
    name: str
    score: int  # 0..100
    issues: list[str] = field(default_factory=list)


class BaseScorer(ABC):
    name: str = "base"

    @abstractmethod
    def score(self, raw_content: dict[str, Any], profile: dict[str, Any]) -> ScorerResult:
        raise NotImplementedError


def _collect_scripts(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    """Recursively extract all spoken narration fields (*Script, script, body, explanation)."""
    found: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}.{k}" if prefix else k
            if isinstance(v, str) and (
                k.lower().endswith("script") or k in ("explanation", "subtitle", "body")
            ):
                found.append((path, v))
            elif isinstance(v, (dict, list)):
                found.extend(_collect_scripts(v, path))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_collect_scripts(item, f"{prefix}[{idx}]"))
    return found


def _collect_titles(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}.{k}" if prefix else k
            if isinstance(v, str) and k in ("title", "headline", "hookStat", "scenario"):
                found.append((path, v))
            elif isinstance(v, (dict, list)):
                found.extend(_collect_titles(v, path))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_collect_titles(item, f"{prefix}[{idx}]"))
    return found


class AntiSlopScorer(BaseScorer):
    name = "anti_slop"

    def score(self, raw_content: dict[str, Any], profile: dict[str, Any]) -> ScorerResult:
        scripts = _collect_scripts(raw_content)
        issues: list[str] = []
        hits = 0
        for path, text in scripts:
            for pat in SLOP_PATTERNS:
                m = re.search(pat, text, flags=re.IGNORECASE)
                if m:
                    hits += 1
                    issues.append(f"AI cliché '{m.group(0)}' in {path}")
        score = max(0, 100 - hits * 20)
        return ScorerResult(name=self.name, score=score, issues=issues)


class PacingScorer(BaseScorer):
    name = "pacing"

    def score(self, raw_content: dict[str, Any], profile: dict[str, Any]) -> ScorerResult:
        max_words = int(profile.get("maxWordsPerSegment", 55))
        scripts = _collect_scripts(raw_content)
        issues: list[str] = []
        penalty = 0
        for path, text in scripts:
            wc = len(text.split())
            if wc > max_words:
                penalty += 12
                issues.append(f"{path} is too long ({wc} words > max {max_words})")
        return ScorerResult(name=self.name, score=max(0, 100 - penalty), issues=issues)


class ReadabilityScorer(BaseScorer):
    name = "readability"

    def score(self, raw_content: dict[str, Any], profile: dict[str, Any]) -> ScorerResult:
        max_chars = int(profile.get("maxCardTitleChars", 80))
        titles = _collect_titles(raw_content)
        issues: list[str] = []
        penalty = 0
        for path, text in titles:
            if len(text) > max_chars:
                penalty += 10
                issues.append(f"Mobile overflow risk: {path} is {len(text)} chars (> {max_chars})")
        return ScorerResult(name=self.name, score=max(0, 100 - penalty), issues=issues)


DEFAULT_SCORERS: list[BaseScorer] = [
    AntiSlopScorer(),
    PacingScorer(),
    ReadabilityScorer(),
]


def get_style_profile(name: str | None) -> dict[str, Any]:
    key = (name or "no_slop_concise").strip()
    return STYLE_PROFILES.get(key, STYLE_PROFILES["no_slop_concise"])


def evaluate_script_quality(
    raw_content: dict[str, Any],
    style_profile_name: str = "no_slop_concise",
    scorers: list[BaseScorer] | None = None,
) -> dict[str, Any]:
    """Run all pluggable scorers and return a structured quality report."""
    profile = get_style_profile(style_profile_name)
    active_scorers = scorers or DEFAULT_SCORERS
    results = [s.score(raw_content, profile) for s in active_scorers]
    overall = round(sum(r.score for r in results) / max(1, len(results)))
    all_issues = [iss for r in results for iss in r.issues]
    passed = overall >= int(profile.get("minPassScore", 80)) and all(r.score >= 60 for r in results)

    return {
        "styleProfile": style_profile_name,
        "overallScore": overall,
        "passed": passed,
        "breakdown": {r.name: {"score": r.score, "issues": r.issues} for r in results},
        "issues": all_issues,
    }


def format_rewrite_feedback(report: dict[str, Any]) -> str:
    """Build crisp correction instructions for a single auto-rewrite pass."""
    issues_block = "\n".join(f"- {i}" for i in report.get("issues", [])[:8])
    return (
        f"\nQUALITY GATE REVISION REQUIRED (previous score {report['overallScore']}/100):\n"
        f"Fix every issue below while keeping the exact same JSON schema:\n{issues_block}\n"
    )
