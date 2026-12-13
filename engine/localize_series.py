#!/usr/bin/env python3
"""
Multi-Language Series Localizer (Phase C — $0 Free-Tier, Commercial-Safe, MIT-clean).

Clones & localizes any series JSON (e.g. all 7 Inburgering A2 exam tracks) into any learner
language (es, tr, ar, fr, pt, uk, hi, etc.) with localized voices, SEO regions, hashtags,
and UI labels.

Modes:
  - --scaffold : Instant, zero-API-key localization of series metadata, voices, SEO & UI labels
                 (LLM automatically writes scripts, slides & captions in the new learner language!)
  - --llm      : Also translates all episode titles, module names & focus lines in batches using
                 your 29,800 RPD high-volume Free-Tier pool (Gemini 3.5/3.1 Flash Lite + Gemma 4).

Examples:
  python3 engine/localize_series.py --series inburgering_lezen_a2 --lang es --scaffold
  python3 engine/localize_series.py --all-inburgering --lang es --scaffold
  python3 engine/localize_series.py --series inburgering_knm_a2 --lang tr --llm
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import SERIES_DIR, load_env, load_series
from engine.llm import call_gemini_json

LANGUAGE_PROFILES: dict[str, dict[str, Any]] = {
    "es": {
        "name": "Spanish",
        "voice": "es-MX-DaliaNeural",
        "locale": "es-MX",
        "regions": ["es", "nl", "mx", "co", "ar"],
        "hashtags": ["#InburgeringA2", "#NeerlandésA2", "#VivirEnPaísesBajos", "#KNMPractice"],
        "seedPrefix": "examen inburgering a2 en español",
        "titleSuffix": "(En Español)",
        "sfxProfile": "marimba",
    },
    "tr": {
        "name": "Turkish",
        "voice": "tr-TR-EmelNeural",
        "locale": "tr-TR",
        "regions": ["tr", "nl"],
        "hashtags": ["#InburgeringA2", "#HollandacaA2", "#HollandaYaşam", "#KNMPractice"],
        "seedPrefix": "hollanda inburgering a2 sınavı",
        "titleSuffix": "(Türkçe)",
        "sfxProfile": "editorial",
    },
    "ar": {
        "name": "Arabic",
        "voice": "ar-SA-ZariyahNeural",
        "locale": "ar-SA",
        "regions": ["nl", "eg", "ma", "sa"],
        "hashtags": ["#InburgeringA2", "#تعلم_الهولندية", "#هولندا", "#KNMPractice"],
        "seedPrefix": "امتحان الاندماج الهولندي A2",
        "titleSuffix": "(بالعربية)",
        "sfxProfile": "editorial",
    },
    "fr": {
        "name": "French",
        "voice": "fr-FR-DeniseNeural",
        "locale": "fr-FR",
        "regions": ["fr", "be", "nl"],
        "hashtags": ["#InburgeringA2", "#NéerlandaisA2", "#VivreAuxPaysBas", "#KNMPractice"],
        "seedPrefix": "examen inburgering a2 néerlandais",
        "titleSuffix": "(En Français)",
        "sfxProfile": "editorial",
    },
    "pt": {
        "name": "Portuguese",
        "voice": "pt-BR-FranciscaNeural",
        "locale": "pt-BR",
        "regions": ["br", "pt", "nl"],
        "hashtags": ["#InburgeringA2", "#HolandêsA2", "#MorarNaHolanda", "#KNMPractice"],
        "seedPrefix": "exame inburgering a2 holandês",
        "titleSuffix": "(Em Português)",
        "sfxProfile": "marimba",
    },
    "uk": {
        "name": "Ukrainian",
        "voice": "uk-UA-PolinaNeural",
        "locale": "uk-UA",
        "regions": ["ua", "nl"],
        "hashtags": ["#InburgeringA2", "#НідерландськаA2", "#Нідерланди", "#KNMPractice"],
        "seedPrefix": "іспит inburgering a2 нідерландська",
        "titleSuffix": "(Українською)",
        "sfxProfile": "editorial",
    },
}

INBURGERING_SERIES_IDS = [
    "inburgering_a1_a2_bridge",
    "inburgering_lezen_a2",
    "inburgering_luisteren_a2",
    "inburgering_schrijven_a2",
    "inburgering_spreken_a2",
    "inburgering_knm_a2",
    "inburgering_ona_map",
]


def _translate_episodes_batch(
    episodes: list[dict[str, Any]],
    target_lang_name: str,
    api_key: str,
    env_vars: dict[str, str],
) -> list[dict[str, Any]]:
    schema = {
        "type": "OBJECT",
        "properties": {
            "items": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "episodeNumber": {"type": "INTEGER"},
                        "moduleName": {"type": "STRING"},
                        "title": {"type": "STRING"},
                        "focus": {"type": "STRING"},
                    },
                    "required": ["episodeNumber", "moduleName", "title", "focus"],
                },
            }
        },
        "required": ["items"],
    }
    translated = copy.deepcopy(episodes)
    by_num = {int(e["episodeNumber"]): e for e in translated}

    for i in range(0, len(episodes), 15):
        batch = [
            {
                "episodeNumber": e["episodeNumber"],
                "moduleName": e.get("moduleName", ""),
                "title": e["title"],
                "focus": e.get("focus", ""),
            }
            for e in episodes[i : i + 15]
        ]
        prompt = (
            f"Translate these Dutch Inburgering A2 curriculum entries cleanly into natural {target_lang_name}. "
            f"Keep official Dutch exam terms (DUO, KNM, ONA, Lezen, Luisteren, Schrijven, Spreken, Gemeente, BSN, DigiD) intact.\n"
            f"ENTRIES:\n{json.dumps(batch, ensure_ascii=False)}"
        )
        res = call_gemini_json(prompt, schema, api_key, tier="high_volume", env_vars=env_vars)
        for item in res.get("items") or []:
            num = int(item["episodeNumber"])
            if num in by_num:
                by_num[num]["moduleName"] = item["moduleName"]
                by_num[num]["title"] = item["title"]
                by_num[num]["focus"] = item["focus"]
    return translated


def localize_series_config(
    series: dict[str, Any],
    lang_code: str,
    *,
    translate_with_llm: bool = False,
    env_vars: dict[str, str] | None = None,
) -> dict[str, Any]:
    code = lang_code.lower()[:2]
    if code not in LANGUAGE_PROFILES:
        valid = ", ".join(sorted(LANGUAGE_PROFILES))
        raise ValueError(f"Unsupported language code '{lang_code}'. Supported: {valid}")

    prof = LANGUAGE_PROFILES[code]
    localized = copy.deepcopy(series)
    base_id = series["seriesId"]
    localized["seriesId"] = f"{base_id}_{code}"
    localized["filePrefix"] = f"{series.get('filePrefix', base_id)}_{code.upper()}"
    localized["title"] = f"{series['title']} {prof['titleSuffix']}"
    localized["sourceLang"] = code
    localized["sourceLanguageName"] = prof["name"]
    localized["sfxProfile"] = prof["sfxProfile"]

    voices = localized.setdefault("voices", {})
    voices["source"] = prof["voice"]
    voices["sourceLocale"] = prof["locale"]

    seo = localized.setdefault("seo", {})
    seo["hl"] = code
    seo["regions"] = prof["regions"]
    seo["hashtags"] = prof["hashtags"]
    seo["seedQueries"] = [prof["seedPrefix"], *(seo.get("seedQueries") or [])[:1]]

    if translate_with_llm:
        ev = env_vars or load_env()
        localized["episodes"] = _translate_episodes_batch(
            localized.get("episodes", []),
            prof["name"],
            ev.get("GEMINI_API_KEY", ""),
            ev,
        )

    return localized


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", type=str, help="Single series ID to localize")
    parser.add_argument("--all-inburgering", action="store_true", help="Localize all 7 Inburgering A2 series")
    parser.add_argument("--lang", type=str, required=True, choices=sorted(LANGUAGE_PROFILES.keys()))
    parser.add_argument("--llm", action="store_true", help="Translate episode titles & focus via Free-Tier LLM")
    parser.add_argument("--scaffold", action="store_true", help="Fast zero-key metadata/voice/SEO localization")
    args = parser.parse_args()

    targets = INBURGERING_SERIES_IDS if args.all_inburgering else ([args.series] if args.series else [])
    if not targets:
        parser.error("Provide --series <id> or --all-inburgering.")

    env_vars = load_env()
    total_eps = 0
    for sid in targets:
        src_cfg = load_series(sid)
        loc_cfg = localize_series_config(
            src_cfg,
            args.lang,
            translate_with_llm=bool(args.llm and not args.scaffold),
            env_vars=env_vars,
        )
        out_path = SERIES_DIR / f"{loc_cfg['seriesId']}.json"
        out_path.write_text(json.dumps(loc_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        total_eps += len(loc_cfg.get("episodes", []))
        print(f"  ✓ Localized {sid} -> {out_path.name} ({len(loc_cfg.get('episodes', []))} episodes)")

    print(f"✅ Localized {len(targets)} series ({total_eps} episodes) into '{args.lang}'!")


if __name__ == "__main__":
    main()
