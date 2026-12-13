#!/usr/bin/env python3
"""
JMT_CONTENT_GENERATOR — Universal Single-Episode & Ad-Hoc Topic Generator.
Outputs 6 commercial-safe deliverables per episode with atomic staged delivery & receipt:
  1. <PREFIX>_EP<NNN>_<slug>.mp4              (1920x1080 H.264 30fps video)
  2. <PREFIX>_EP<NNN>_<slug>_thumbnail.png    (1920x1080 YouTube thumbnail)
  3. <PREFIX>_EP<NNN>_<slug>.srt              (Frame-locked captions)
  4. <PREFIX>_EP<NNN>_<slug>_youtube.txt      (SEO title, chapters, tags, External Traffic Kit)
  5. <PREFIX>_EP<NNN>_<slug>_study_guide.html (Standalone offline interactive HTML companion)
  6. <PREFIX>_EP<NNN>_<slug>_share_card.png   (1200x630 social share card)
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.cloud_tools import auto_route_template, transcribe_audio_memo
from engine.config import (
    CACHE_DIR,
    FFPROBE_BIN,
    OUTPUT_DIR,
    REMOTION_BIN,
    build_subprocess_env,
    get_episode_spec,
    list_series_ids,
    load_env,
    load_series,
)
from engine.html_guide import write_interactive_html_guide
from engine.llm import discover_local_llm
from engine.research import discover_topics_for_niche, format_research_brief, research_last_30_days
from engine.scorers import STYLE_PROFILES
from engine.seo import build_external_traffic_kit, harvest_seo
from engine.shorts import render_short_video
from engine.social import episode_to_social_slides, render_social_pack, stage_bg_image
from engine.source_loader import load_source_document
from engine.subtitles import write_exact_srt, write_youtube_metadata
from engine.templates import get_template


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s[:64] or "custom_episode"


def _atomic_replace(staged_path: Path, final_path: Path) -> None:
    final_path.parent.mkdir(parents=True, exist_ok=True)
    os.replace(staged_path, final_path)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_receipt(
    receipt_path: Path,
    series_id: str,
    ep_num: int,
    template: str,
    files: list[Path],
    tts_mode: str,
    llm_mode: str,
    *,
    quality_report: dict[str, Any] | None = None,
    research_meta: dict[str, Any] | None = None,
) -> None:
    artifacts = {}
    for p in files:
        if p.exists():
            artifacts[p.name] = {
                "bytes": p.stat().st_size,
                "sha256": _sha256(p),
            }
    payload: dict[str, Any] = {
        "seriesId": series_id,
        "episodeNumber": ep_num,
        "template": template,
        "generatedAtUtc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "commercialSafePolicy": "MIT/Apache-2.0/CC0/$0-Free-Tier",
        "ttsMode": tts_mode,
        "llmMode": llm_mode,
        "artifacts": artifacts,
    }
    if quality_report:
        payload["qualityGate"] = {
            "styleProfile": quality_report.get("styleProfile"),
            "overallScore": quality_report.get("overallScore"),
            "passed": quality_report.get("passed"),
            "issuesCount": len(quality_report.get("issues") or []),
        }
    if research_meta:
        payload["research30d"] = {
            "signalCount": research_meta.get("signalCount"),
            "sources": research_meta.get("sources"),
        }
    tmp = receipt_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _atomic_replace(tmp, receipt_path)


def _build_adhoc_series(template: str, topic: str, lang: str, target_lang: str | None) -> tuple[dict[str, Any], dict[str, Any]]:
    slug = _slugify(topic)
    voice_map = {
        "en": ("English", "en-US-AvaMultilingualNeural", "en-US"),
        "es": ("Spanish", "es-MX-DaliaNeural", "es-MX"),
        "nl": ("Dutch", "nl-NL-FennaNeural", "nl-NL"),
        "fr": ("French", "fr-FR-DeniseNeural", "fr-FR"),
        "de": ("German", "de-DE-KatjaNeural", "de-DE"),
    }
    src_name, src_voice, src_locale = voice_map.get(lang[:2].lower(), voice_map["en"])
    tgt_code = (target_lang or "nl")[:2].lower()
    tgt_name, tgt_voice, tgt_locale = voice_map.get(tgt_code, voice_map["nl"])

    series = {
        "seriesId": f"adhoc_{template}",
        "title": f"JMT {template.replace('_', ' ').title()}",
        "template": template,
        "sourceLang": lang[:2].lower(),
        "sourceLanguageName": src_name,
        "targetLang": tgt_code,
        "targetLanguageName": tgt_name,
        "theme": "dark" if template == "explainer" else "light",
        "sfxProfile": "marimba" if template == "language_course" else "editorial",
        "websiteUrl": "https://knmpractice.nl",
        "voices": {
            "source": src_voice,
            "sourceLocale": src_locale,
            "targetFemale": tgt_voice,
            "targetMale": "nl-NL-MaartenNeural" if tgt_code == "nl" else tgt_voice,
            "targetLocale": tgt_locale,
        },
        "seo": {
            "hl": lang[:2].lower(),
            "regions": ["nl", "us"] if lang[:2].lower() == "en" else [lang[:2].lower(), "nl"],
            "defaultTags": [topic, "JMT Content Generator"],
            "hashtags": ["#InburgeringA2", "#KNMExam", "#LearnDutch", "#ExpatsInNetherlands"],
            "includeTrendsRss": False,
        },
        "episodes": [],
    }
    episode = {
        "episodeNumber": 1,
        "slug": slug,
        "level": "A0",
        "moduleName": "Custom Topic",
        "title": topic,
        "focus": topic,
    }
    return series, episode


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list-series", action="store_true", help="List available series configs in series/")
    parser.add_argument("--doctor", action="store_true", help="Check local LLM engines, TTS tiers, and commercial-safe readiness")
    parser.add_argument("--discover-topics", type=str, help="Research the last 30 days for a niche and rank top video topics")
    parser.add_argument("--save-series", action="store_true", help="With --discover-topics, save results as a ready-to-run series JSON")
    parser.add_argument("--research-30d", action="store_true", help="Run live 30-day community research (Reddit/HN/GitHub/YT) to ground the episode")
    parser.add_argument("--subreddits", type=str, default="", help="Comma-separated subreddits to focus on (e.g. learndutch,Netherlands)")
    parser.add_argument("--style-profile", type=str, choices=sorted(STYLE_PROFILES.keys()), help="Script quality & tone preset")
    parser.add_argument("--series", type=str, help="Series ID (e.g. dutch_a0_en) or path to series JSON")
    parser.add_argument("--episode", type=int, default=1, help="Episode number in the series")
    parser.add_argument("--template", type=str, choices=["language_course", "checklist_guide", "explainer", "social_carousel", "social_single", "exam_drill"])
    parser.add_argument("--topic", type=str, help="Ad-hoc topic title (no series JSON required)")
    parser.add_argument("--source-doc", type=str, help="Local .md/.txt/.pdf document to ground the generated content")
    parser.add_argument("--source-audio", type=str, help="Local .mp3/.m4a/.wav voice memo transcribed via Gemini Transcribe 1")
    parser.add_argument("--social-formats", type=str, default="ig_4x5", help="Comma-separated formats: ig_4x5 (default for IG+FB), ig_3x4, fb_1x1")
    parser.add_argument("--brand-handle", type=str, default="knmpractice.nl", help="Website brand shown in slide footer")
    parser.add_argument("--bg-image", type=str, help="Optional local CC0/personal photo for Slide 1 cover background")
    parser.add_argument("--lang", type=str, default="en", help="Source language code for ad-hoc --topic")
    parser.add_argument("--target-lang", type=str, default="nl", help="Target language code for ad-hoc language_course")
    parser.add_argument("--prep-only", action="store_true", help="Generate JSON, SVG, audio, SRT, HTML & SEO without video render")
    parser.add_argument("--render-only", action="store_true", help="Render Remotion video, thumbnail & share card from existing JSON")
    parser.add_argument(
        "--patch-section",
        type=str,
        choices=["html", "sharecard", "thumbnail", "social", "short"],
        help="Fast-rebuild a single deliverable (or repurpose into IG/FB carousel or 9:16 Short/Reel) without re-running LLM or TTS",
    )
    parser.add_argument("--skip-existing", action="store_true", help="Skip if final MP4 already exists")
    parser.add_argument("--bundle", type=str, default="src/index.ts", help="Remotion entry or pre-built bundle directory")
    parser.add_argument("--concurrency", type=int, default=4, help="Remotion render concurrency")
    parser.add_argument("--tts-mode", type=str, default="auto", choices=["auto", "azure", "gemini", "edge", "offline"])
    parser.add_argument("--llm-mode", type=str, default="auto", choices=["auto", "gemini", "local"])
    parser.add_argument("--offline-seed", action="store_true", help="Use local pilot seed JSON instead of calling an LLM")
    args = parser.parse_args()

    env_vars = load_env()

    if args.doctor:
        print("=== JMT_CONTENT_GENERATOR Readiness Check (Commercial-Safe & $0) ===")
        print(f"  GEMINI_API_KEY   : {'configured' if env_vars.get('GEMINI_API_KEY') else 'not set (will try local LLM or --offline-seed)'}")
        local_llm = discover_local_llm(env_vars)
        print(f"  Local LLM Engine : {f'{local_llm[0]} ({local_llm[2]}) @ {local_llm[1]}' if local_llm else 'none detected (Ollama/LM Studio/llama.cpp offline)'}")
        print(f"  AZURE_SPEECH_KEY : {'configured (Free F0)' if env_vars.get('AZURE_SPEECH_KEY') else 'not set (will use local sherpa-onnx CC0/Unlicense)'}")
        print(f"  Series available : {len(list_series_ids())} ({', '.join(list_series_ids())})")
        return

    if args.discover_topics:
        subs = [s.strip() for s in args.subreddits.split(",") if s.strip()] or None
        tmpl_choice = args.template or "explainer"
        print(f"🔎 Researching last 30 days of community signals for '{args.discover_topics}'...")
        topics, saved = discover_topics_for_niche(
            args.discover_topics,
            template=tmpl_choice,
            subreddits=subs,
            hl=args.lang[:2].lower(),
            count=10,
            save_series=args.save_series,
        )
        print(f"\nTop {len(topics)} high-demand topics (last 30 days):")
        for ep in topics:
            print(f"  {ep['episodeNumber']:2d}. [{ep['signalSource']} | score={ep['signalScore']}] {ep['title']}")
        if saved:
            print(f"\n✅ Saved ready-to-run series config -> {saved}")
        return

    if args.list_series:
        print("Available series configs:")
        for sid in list_series_ids():
            cfg = load_series(sid)
            print(f"  - {sid:26s} | template={cfg['template']:16s} | episodes={len(cfg.get('episodes', [])):3d} | {cfg['title']}")
        return

    if args.topic:
        tmpl_name = args.template or auto_route_template(args.topic, env_vars.get("GEMINI_API_KEY", ""))
        if not args.template:
            print(f"  🧭 Auto-Router selected template='{tmpl_name}' for topic '{args.topic}'")
        series, episode = _build_adhoc_series(tmpl_name, args.topic, args.lang, args.target_lang)
    elif args.series:
        series = load_series(args.series)
        episode = get_episode_spec(series, args.episode)
    else:
        parser.error("Provide --series <id>, --topic '<title>', --list-series, or --doctor.")

    series_id = series["seriesId"]
    ep_num = int(episode["episodeNumber"])
    slug = episode["slug"]
    tmpl = get_template(series["template"])

    out_series_dir = OUTPUT_DIR / series_id
    out_series_dir.mkdir(parents=True, exist_ok=True)
    ep_json_dir = CACHE_DIR / "episodes_json" / series_id
    ep_json_dir.mkdir(parents=True, exist_ok=True)
    stage_dir = CACHE_DIR / "staging" / series_id / f"ep{ep_num:03d}"
    stage_dir.mkdir(parents=True, exist_ok=True)

    prefix = series.get("filePrefix", series_id.upper())
    base_name = f"{prefix}_EP{ep_num:03d}_{slug}"
    ep_json_path = ep_json_dir / f"ep{ep_num:03d}.json"
    out_mp4 = out_series_dir / f"{base_name}.mp4"
    thumb_png = out_series_dir / f"{base_name}_thumbnail.png"
    share_png = out_series_dir / f"{base_name}_share_card.png"
    out_srt = out_series_dir / f"{base_name}.srt"
    yt_txt = out_series_dir / f"{base_name}_youtube.txt"
    out_html = out_series_dir / f"{base_name}_study_guide.html"
    receipt_json = out_series_dir / f"{base_name}_receipt.json"

    sub_env = build_subprocess_env()

    # Fast single-deliverable patch mode (zero LLM/TTS cost)
    if args.patch_section:
        if not ep_json_path.exists():
            raise FileNotFoundError(f"Cannot patch without existing props JSON: {ep_json_path}")
        ep_data = json.loads(ep_json_path.read_text(encoding="utf-8"))
        if args.patch_section == "html":
            staged_html = stage_dir / out_html.name
            write_interactive_html_guide(ep_data, staged_html)
            _atomic_replace(staged_html, out_html)
            print(f"✅ Patched interactive HTML study guide -> {out_html}")
        elif args.patch_section == "sharecard":
            staged_share = stage_dir / share_png.name
            subprocess.run(
                [REMOTION_BIN, "still", args.bundle, "SocialShareCard", str(staged_share), f"--props={ep_json_path}"],
                check=True, env=sub_env, cwd=str(ROOT_DIR),
            )
            _atomic_replace(staged_share, share_png)
            print(f"✅ Patched 1200x630 social share card -> {share_png}")
        elif args.patch_section == "thumbnail":
            staged_thumb = stage_dir / thumb_png.name
            subprocess.run(
                [REMOTION_BIN, "still", args.bundle, tmpl.THUMBNAIL_COMPOSITION, str(staged_thumb), f"--props={ep_json_path}"],
                check=True, env=sub_env, cwd=str(ROOT_DIR),
            )
            _atomic_replace(staged_thumb, thumb_png)
            print(f"✅ Patched 1080p thumbnail -> {thumb_png}")
        elif args.patch_section == "social":
            bg_rel = stage_bg_image(args.bg_image)
            slides = episode_to_social_slides(ep_data, brand_handle=args.brand_handle, bg_image_rel=bg_rel)
            social_dir = out_series_dir / "social" / base_name
            fmts = [f.strip() for f in args.social_formats.split(",") if f.strip()]
            seo_tags = (series.get("seo") or {}).get("hashtags")
            manifest = render_social_pack(
                slides, ep_data, social_dir, bundle=args.bundle, formats=fmts, hashtags=seo_tags
            )
            print(f"✅ Repurposed into {manifest['slideCount']}-slide IG/FB pack ({', '.join(fmts)}) -> {social_dir}")
            return
        elif args.patch_section == "short":
            short_mp4 = out_series_dir / "shorts" / f"{base_name}_short_9x16.mp4"
            mp4_out, cap_out = render_short_video(
                ep_data, short_mp4, bundle=args.bundle, brand_handle=args.brand_handle, concurrency=args.concurrency
            )
            print(f"✅ Repurposed into 9:16 Vertical Short/Reel -> {mp4_out} (+ {cap_out.name})")
            return
        _write_receipt(
            receipt_json, series_id, ep_num, series["template"],
            [out_mp4, thumb_png, share_png, out_srt, yt_txt, out_html],
            args.tts_mode, args.llm_mode,
            quality_report=ep_data.get("qualityReport"),
        )
        return

    if args.skip_existing and out_mp4.exists() and out_mp4.stat().st_size > 100_000:
        print(f"⏭️  Skipping {base_name} (already rendered at {out_mp4})")
        return

    source_chunks: list[str] = []
    if args.source_doc:
        doc_text = load_source_document(
            args.source_doc,
            query=episode["title"],
            api_key=env_vars.get("GEMINI_API_KEY", ""),
        )
        source_chunks.append(doc_text)
        print(f"  📄 Grounding episode in source document: {args.source_doc} ({len(doc_text)} chars)")

    if args.source_audio and not args.render_only:
        memo_text = transcribe_audio_memo(args.source_audio, env_vars.get("GEMINI_API_KEY", ""))
        source_chunks.append(f"VOICE MEMO TRANSCRIPT:\n{memo_text}")
        print(f"  🎤 Transcribed voice memo ({len(memo_text)} chars) via Gemini Transcribe")

    research_meta: dict[str, Any] | None = None
    if args.research_30d and not args.render_only:
        subs = [s.strip() for s in args.subreddits.split(",") if s.strip()] or None
        print(f"  🔎 Running live 30-day community research for '{episode['title']}'...")
        research_meta = research_last_30_days(
            episode["title"], subreddits=subs, hl=series.get("sourceLang", "en")
        )
        brief = format_research_brief(research_meta)
        if brief:
            source_chunks.append(brief)
            print(f"  ✓ Collected {research_meta['signalCount']} ranked 30-day signals ({', '.join(research_meta['sources'])})")

    source_doc_text = "\n\n".join(source_chunks)

    quality_report: dict[str, Any] | None = None
    if not args.render_only:
        print(f"🚀 Preparing [{series_id}] EP{ep_num:03d}: {episode['title']} (template={series['template']})")
        tmp_dir = CACHE_DIR / "tmp" / series_id / f"ep{ep_num:03d}"
        ep_data, srt_segments, chapters, bullets = tmpl.prepare_episode(
            series,
            episode,
            env_vars,
            tmp_dir,
            tts_mode=args.tts_mode,
            use_offline_seed=args.offline_seed,
            source_doc_text=source_doc_text,
            llm_mode=args.llm_mode,
            style_profile=args.style_profile,
        )
        quality_report = ep_data.get("qualityReport")

        # Photo-only standalone social post / carousel fast path (zero TTS / MP4 overhead)
        if series["template"] in ("social_carousel", "social_single"):
            staged_json = stage_dir / ep_json_path.name
            staged_json.write_text(json.dumps(ep_data, ensure_ascii=False, indent=2), encoding="utf-8")
            _atomic_replace(staged_json, ep_json_path)
            if args.prep_only:
                print(f"✅ Social carousel props saved -> {ep_json_path}")
                return
            bg_rel = stage_bg_image(args.bg_image)
            slides = episode_to_social_slides(ep_data, brand_handle=args.brand_handle, bg_image_rel=bg_rel)
            social_dir = out_series_dir / "social" / base_name
            fmts = [f.strip() for f in args.social_formats.split(",") if f.strip()]
            seo_tags = (series.get("seo") or {}).get("hashtags")
            manifest = render_social_pack(
                slides, ep_data, social_dir, bundle=args.bundle, formats=fmts, hashtags=seo_tags
            )
            print(f"✅ Standalone {manifest['slideCount']}-slide IG/FB carousel complete ({', '.join(fmts)}) -> {social_dir}")
            return

        # Stage all prep files and swap atomically so last good artifacts are never corrupted
        staged_json = stage_dir / ep_json_path.name
        staged_srt = stage_dir / out_srt.name
        staged_yt = stage_dir / yt_txt.name
        staged_html = stage_dir / out_html.name

        staged_json.write_text(json.dumps(ep_data, ensure_ascii=False, indent=2), encoding="utf-8")
        write_exact_srt(srt_segments, staged_srt)
        write_interactive_html_guide(ep_data, staged_html)

        seo_cfg = series.get("seo", {})
        seo = harvest_seo(
            [episode["title"], *(seo_cfg.get("seedQueries") or [])],
            hl=seo_cfg.get("hl", series.get("sourceLang", "en")),
            regions=seo_cfg.get("regions"),
            default_tags=seo_cfg.get("defaultTags"),
            hashtags=seo_cfg.get("hashtags"),
            include_trends_rss=bool(seo_cfg.get("includeTrendsRss", False)),
            offline=args.offline_seed,
        )
        yt_title = f"{episode['title']} | {series['title']} EP{ep_num:02d}"
        traffic_kit = build_external_traffic_kit(
            ep_num=ep_num,
            title=yt_title,
            summary=ep_data.get("subtitle", episode["title"]),
            bullet_points=bullets,
            lang=series.get("sourceLang", "en"),
            website_url=series.get("websiteUrl", "https://knmpractice.nl"),
        )
        write_youtube_metadata(
            staged_yt,
            title=yt_title,
            description=f"{ep_data.get('subtitle', '')}\n\nLearn more: {series.get('websiteUrl', 'https://knmpractice.nl')}",
            chapters=chapters,
            seo=seo,
            traffic_kit=traffic_kit,
        )

        _atomic_replace(staged_json, ep_json_path)
        _atomic_replace(staged_srt, out_srt)
        _atomic_replace(staged_yt, yt_txt)
        _atomic_replace(staged_html, out_html)
        _write_receipt(
            receipt_json, series_id, ep_num, series["template"],
            [out_mp4, thumb_png, share_png, out_srt, yt_txt, out_html],
            args.tts_mode, args.llm_mode,
            quality_report=quality_report, research_meta=research_meta,
        )
        print(f"  ✓ Atomically finalized JSON, .srt, SEO kit, and interactive HTML guide -> {out_series_dir}")

    if args.prep_only:
        print(f"✅ Prep complete for {base_name} ({ep_json_path})")
        return

    if not ep_json_path.exists():
        raise FileNotFoundError(f"Episode props JSON missing: {ep_json_path}. Run without --render-only first.")

    staged_thumb = stage_dir / thumb_png.name
    staged_share = stage_dir / share_png.name
    staged_mp4 = stage_dir / out_mp4.name

    print(f"🖼️  Rendering 1080p thumbnail ({tmpl.THUMBNAIL_COMPOSITION}) -> {thumb_png.name}")
    subprocess.run(
        [REMOTION_BIN, "still", args.bundle, tmpl.THUMBNAIL_COMPOSITION, str(staged_thumb), f"--props={ep_json_path}"],
        check=True, env=sub_env, cwd=str(ROOT_DIR),
    )
    _atomic_replace(staged_thumb, thumb_png)

    print(f"📣 Rendering 1200x630 social share card (SocialShareCard) -> {share_png.name}")
    subprocess.run(
        [REMOTION_BIN, "still", args.bundle, "SocialShareCard", str(staged_share), f"--props={ep_json_path}"],
        check=True, env=sub_env, cwd=str(ROOT_DIR),
    )
    _atomic_replace(staged_share, share_png)

    print(f"🎬 Rendering 1080p video ({tmpl.VIDEO_COMPOSITION}) -> {out_mp4.name}")
    subprocess.run(
        [
            REMOTION_BIN, "render", args.bundle, tmpl.VIDEO_COMPOSITION, str(staged_mp4),
            f"--props={ep_json_path}", f"--concurrency={args.concurrency}", "--timeout=300000",
        ],
        check=True, env=sub_env, cwd=str(ROOT_DIR),
    )
    _atomic_replace(staged_mp4, out_mp4)
    ep_saved = json.loads(ep_json_path.read_text(encoding="utf-8"))
    _write_receipt(
        receipt_json, series_id, ep_num, series["template"],
        [out_mp4, thumb_png, share_png, out_srt, yt_txt, out_html],
        args.tts_mode, args.llm_mode,
        quality_report=quality_report or ep_saved.get("qualityReport"),
        research_meta=research_meta,
    )

    probe = subprocess.check_output(
        [
            FFPROBE_BIN, "-v", "error",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1",
            str(out_mp4),
        ],
        text=True,
    )
    print(f"✅ Episode {base_name} complete (6 deliverables + receipt)!\n{probe}")


if __name__ == "__main__":
    main()
