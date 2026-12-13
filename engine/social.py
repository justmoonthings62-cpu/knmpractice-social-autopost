#!/usr/bin/env python3
"""
Optimal Instagram & Facebook Photo Post + Carousel Engine ($0, Commercial-Safe, MIT-clean).

Supports all 3 platform-optimal PNG sRGB formats (capped at 1080px width):
  - ig_4x5 : 1080x1350 (Instagram feed/carousel gold standard & Facebook mobile vertical)
  - ig_3x4 : 1080x1440 (Instagram profile-grid-matched portrait, zero surprise crop)
  - fb_1x1 : 1080x1080 (Facebook multi-card carousel & cross-platform square)

Works in two modes:
  1. Zero-cost repurposing from ANY existing episode JSON (language_course, checklist_guide, explainer)
  2. Standalone photo-only carousels via template='social_carousel' (zero TTS/video overhead)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .config import CACHE_DIR, PUBLIC_DIR, REMOTION_BIN, ROOT_DIR, build_subprocess_env

SOCIAL_FORMATS: dict[str, tuple[str, int, int]] = {
    "ig_4x5": ("SocialSlideIG4x5", 1080, 1350),
    "ig_3x4": ("SocialSlideIG3x4", 1080, 1440),
    "fb_1x1": ("SocialSlideFB1x1", 1080, 1080),
}


def stage_bg_image(bg_image_path: str | Path | None) -> str | None:
    """Copy a local CC0/personal photo into public/social_bg/ and return its relative staticFile path."""
    if not bg_image_path:
        return None
    src = Path(bg_image_path).expanduser().resolve()
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"Background image not found: {src}")
    dest_dir = PUBLIC_DIR / "social_bg"
    dest_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:10]
    dest = dest_dir / f"{src.stem}_{digest}{src.suffix.lower()}"
    if not dest.exists():
        shutil.copy2(src, dest)
    return dest.resolve().relative_to(PUBLIC_DIR.resolve()).as_posix()


def _pick_sticker(text: str, slide_kind: str = "") -> str:
    """Map any Dutch Inburgering A2 / KNM curriculum topic to its matching 3D die-cut PNG sticker."""
    if slide_kind == "cta":
        return "stickers/exam_pass.png"
    low = text.lower()
    rules: list[tuple[tuple[str, ...], str]] = [
        (("112", "emergency", "spoed", "ambulance", "huisartsenpost"), "stickers/hospital_112.png"),
        (("waste", "bin", "afval", "gft", "pmd", "recycle", "trash"), "stickers/recycling.png"),
        (("train", "ns ", "ov-chipkaart", "ov ", "station", "uitchecken"), "stickers/train_ns.png"),
        (("eigen risico", "tax", "belasting", "salary", "toeslag", "euro", "money", "pay"), "stickers/money_tax.png"),
        (("luisteren", "listening", "audio", "podcast", "dialogue"), "stickers/headphones_listen.png"),
        (("schrijven", "email", "letter", "brief", "digid", "mail"), "stickers/mail_duo.png"),
        (("lezen", "reading", "book", "study", "vocabulary"), "stickers/books_study.png"),
        (("deadline", "30 days", "4 months", "calendar", "afspraak"), "stickers/calendar_deadline.png"),
        (("health", "huisarts", "doctor", "apotheek", "zorg", "medical", "hospital", "insurance", "specialist"), "stickers/healthcare.png"),
        (("time", "clock", "half", "uur", "laat", "drie", "schedule"), "stickers/time_clock.png"),
        (("bike", "fiets", "cycle", "transport", "commute", "bus"), "stickers/transport.png"),
        (("work", "ona", "job", "contract", "cv", "interview", "office", "career", "employer"), "stickers/work_ona.png"),
        (("house", "housing", "rent", "huur", "gemeente", "bsn", "canal", "neighbor", "move"), "stickers/housing.png"),
        (("want", "omdat", "word order", "grammar", "spreken", "phrase", "verb", "speak", "pronoun", "greeting", "dutch"), "stickers/grammar_chat.png"),
        (("history", "king", "koningsdag", "holiday", "politics", "vote", "democracy", "culture", "windmill", "netherlands"), "stickers/culture_nl.png"),
    ]
    for keywords, rel_path in rules:
        if any(k in low for k in keywords) and (PUBLIC_DIR / rel_path).exists():
            return rel_path
    return "stickers/exam_pass.png"


def _pick_artwork(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("time", "clock", "half", "uur", "laat", "drie")):
        return "clock"
    if any(k in low for k in ("health", "huisarts", "doctor", "112", "apotheek", "zorg")):
        return "health"
    if any(k in low for k in ("train", "ns", "ov", "bus", "station", "uitchecken", "lezen")):
        return "train"
    if any(k in low for k in ("bike", "fiets", "cycle")):
        return "bike"
    return "canal"


def _pick_visual_style(ep: dict[str, Any]) -> str:
    if ep.get("visualStyle"):
        return str(ep["visualStyle"])
    if ep.get("theme") == "dark":
        return "editorial_dark"
    if ep.get("template") == "exam_drill":
        return "street_sign"
    styles = ["dutch_poster", "editorial_dark", "street_sign", "warm_magazine"]
    return styles[(int(ep.get("episodeNumber", 1)) - 1) % len(styles)]


def episode_to_social_slides(
    ep: dict[str, Any],
    *,
    brand_handle: str = "knmpractice.nl",
    bg_image_rel: str | None = None,
    max_slides: int = 10,
) -> list[dict[str, Any]]:
    """
    Convert any episode JSON (language_course, checklist_guide, explainer, or social_carousel)
    into a uniform, mobile-safe carousel slide deck (Slide 1 Cover -> Core Value -> Quiz -> Save CTA).
    """
    tmpl = ep.get("template", "explainer")
    theme = ep.get("theme", "light")
    ep_num = int(ep.get("episodeNumber", 1))
    raw_series = str(ep.get("seriesTitle", "knmpractice.nl")).split("(")[0].strip()
    series_label = f"{raw_series.upper()[:30].rstrip()} · EP {ep_num:02d}"
    clean_site = "knmpractice.nl"
    vis_style = _pick_visual_style(ep)
    art_kind = _pick_artwork(f"{ep.get('title', '')} {ep.get('subtitle', '')}")

    # Standalone social_carousel or social_single already carries authored slides
    if tmpl in ("social_carousel", "social_single") and ep.get("slides"):
        raw_slides = ep["slides"][:max_slides]
        total = len(raw_slides)
        out: list[dict[str, Any]] = []
        for idx, s in enumerate(raw_slides, start=1):
            s_kind = s.get("kind", "point")
            sticker_src = s.get("stickerSrc")
            if not sticker_src and s_kind in ("cover", "cta", "cheatsheet", "didyouknow"):
                sticker_src = _pick_sticker(f"{ep.get('title', '')} {s.get('headline', '')} {s.get('badge', '')}", s_kind)
            out.append({
                "slideIndex": idx,
                "totalSlides": total,
                "kind": s_kind,
                "theme": theme,
                "visualStyle": s.get("visualStyle") or vis_style,
                "artwork": s.get("artwork") or (art_kind if idx == 1 else "canal"),
                "episodeNumber": ep_num,
                "brandHandle": brand_handle,
                "websiteUrl": clean_site,
                "seriesLabel": series_label,
                "badge": s.get("badge", f"POINT {idx}"),
                "headline": s.get("headline", ""),
                "subheadline": s.get("subheadline", ""),
                "body": s.get("body", ""),
                "heroFact": s.get("heroFact", ""),
                "mythText": s.get("mythText", ""),
                "realityText": s.get("realityText", ""),
                "highlightBox": s.get("highlightBox", ""),
                "footerCta": s.get("footerCta", ""),
                "icon": s.get("icon", "sparkles"),
                "svgSrc": s.get("svgSrc", ""),
                "stickerSrc": sticker_src or "",
                "bgImageSrc": bg_image_rel if idx == 1 else s.get("bgImageSrc", ""),
                "blocks": s.get("blocks") or [],
                "options": [re.sub(r"^[A-Ca-c][).:\-]\s*", "", str(o)).strip() for o in (s.get("options") or [])],
                "rows": s.get("rows") or [],
                "altText": s.get("altText", ""),
            })
        return out

    slides: list[dict[str, Any]] = []

    # Slide 1: High-CTR Cover Hook
    slides.append({
        "kind": "cover",
        "badge": ep.get("thumbnailBadge") or ep.get("deadline") or "SAVE THIS GUIDE",
        "headline": ep.get("title", "Visual Guide"),
        "subheadline": ep.get("subtitle", ""),
        "highlightBox": ep.get("hookStat", ""),
        "footerCta": "Swipe to learn →",
        "icon": "sparkles",
        "bgImageSrc": bg_image_rel or "",
    })

    if tmpl == "language_course":
        for idx, ph in enumerate(ep.get("phrases", [])[:4], start=1):
            slides.append({
                "kind": "phrase",
                "badge": f"PHRASE {idx} · {ph.get('category', 'CORE')}",
                "headline": ph.get("targetText", ""),
                "subheadline": ph.get("sourceText", ""),
                "blocks": ph.get("blocks", [])[:5],
                "highlightBox": f"💡 {ph.get('grammarTip', '')}",
                "icon": ph.get("icon", "chat"),
            })
        for vm in ep.get("visualMaps", [])[:1]:
            if vm.get("svgSrc"):
                slides.append({
                    "kind": "diagram",
                    "badge": vm.get("eyebrow", "VISUAL MAP"),
                    "headline": vm.get("title", ""),
                    "subheadline": vm.get("caption", ""),
                    "svgSrc": vm["svgSrc"],
                    "icon": "sparkles",
                })
        if ep.get("challenges"):
            ch = ep["challenges"][0]
            slides.append({
                "kind": "quiz",
                "badge": "QUICK CHALLENGE · COMMENT BELOW",
                "headline": ch.get("promptSource", ""),
                "highlightBox": f"Hint: {ch.get('hint', '')} — Drop your answer in the comments!",
                "icon": "chat",
            })
        tip = ep.get("culturalTip") or {}
        slides.append({
            "kind": "cta",
            "badge": f"CULTURAL TIP · {tip.get('keyword', 'SAVE')}",
            "headline": tip.get("title", "Save This Lesson!"),
            "body": tip.get("body", "Bookmark this carousel to review before your next conversation."),
            "highlightBox": f"Full 1080p lesson + interactive study guide at {ep.get('guideUrl') or 'knmpractice.nl'}",
            "footerCta": "Save & Share ★",
            "icon": "check",
        })

    elif tmpl == "checklist_guide":
        for idx, req in enumerate(ep.get("requirements", [])[:4], start=1):
            slides.append({
                "kind": "point",
                "badge": f"CHECKLIST #{idx} · {req.get('badge', 'REQUIRED')}",
                "headline": req.get("title", ""),
                "body": req.get("detail", ""),
                "highlightBox": f"Deadline: {ep.get('deadline', 'First 30 days')}",
                "icon": req.get("icon", "check"),
            })
        if ep.get("diagramSvg"):
            slides.append({
                "kind": "diagram",
                "badge": ep.get("diagramEyebrow", "TIMELINE"),
                "headline": ep.get("diagramTitle", "Step-by-Step Timeline"),
                "subheadline": ep.get("diagramCaption", ""),
                "svgSrc": ep["diagramSvg"],
                "icon": "clock",
            })
        quiz = ep.get("quiz")
        if quiz:
            slides.append({
                "kind": "quiz",
                "badge": "COMMENT A, B, OR C!",
                "headline": quiz.get("question", ""),
                "options": quiz.get("options", [])[:3],
                "icon": "check",
            })
        slides.append({
            "kind": "cta",
            "badge": "SAVE FOR YOUR MOVE",
            "headline": "Don't Miss a Single Deadline",
            "body": f"Save this checklist and share it with someone moving to the Netherlands.",
            "highlightBox": f"Free interactive checklist: {ep.get('guideUrl', 'knmpractice.nl')}",
            "footerCta": "Save & Share ★",
            "icon": "check",
        })

    elif tmpl == "exam_drill":
        mode = str(ep.get("examMode", "A2")).upper()
        strat = ep.get("strategyDiagram") or {}
        if strat.get("svgSrc"):
            slides.append({
                "kind": "diagram",
                "badge": strat.get("eyebrow", f"DUO {mode} STRATEGY"),
                "headline": strat.get("title", "4-Step Exam Method"),
                "subheadline": strat.get("caption", ""),
                "svgSrc": strat["svgSrc"],
                "icon": "sparkles",
            })
        for idx, d in enumerate(ep.get("drills", [])[:3], start=1):
            has_opts = bool(d.get("options")) and mode not in ("SCHRIJVEN", "SPREKEN")
            slides.append({
                "kind": "quiz" if has_opts else "point",
                "badge": f"MOCK DRILL #{idx} · {mode} A2",
                "headline": d.get("questionNl") or d.get("label", ""),
                "subheadline": d.get("contextNl", "")[:160],
                "body": "" if has_opts else f"Model Answer: {d.get('modelAnswerNl', '')}",
                "options": d.get("options", [])[:3] if has_opts else [],
                "highlightBox": f"⚠ {d.get('trapWarning', '')}",
                "icon": "check",
            })
        slides.append({
            "kind": "cta",
            "badge": f"PASS DUO {mode} A2",
            "headline": "Save This Practice Drill!",
            "body": ep.get("examTip", "Practice 10 minutes daily to pass on your first try."),
            "highlightBox": f"Full mock exams & free guides at {ep.get('guideUrl') or 'knmpractice.nl'}",
            "footerCta": "Save & Share ★",
            "icon": "check",
        })

    else:  # explainer
        for idx, c in enumerate(ep.get("concepts", [])[:3], start=1):
            slides.append({
                "kind": "point",
                "badge": c.get("tag", f"CONCEPT {idx}"),
                "headline": c.get("title", ""),
                "body": c.get("summary", ""),
                "highlightBox": f"Key Idea: {c.get('highlight', '')}",
                "icon": c.get("icon", "sparkles"),
            })
        diag = ep.get("diagram") or {}
        if diag.get("svgSrc"):
            slides.append({
                "kind": "diagram",
                "badge": diag.get("eyebrow", "HOW IT WORKS"),
                "headline": diag.get("title", ""),
                "subheadline": diag.get("caption", ""),
                "svgSrc": diag["svgSrc"],
                "icon": "sparkles",
            })
        quiz = ep.get("quiz")
        if quiz:
            slides.append({
                "kind": "quiz",
                "badge": "TEST YOURSELF · COMMENT BELOW",
                "headline": quiz.get("question", ""),
                "options": quiz.get("options", [])[:3],
                "icon": "sparkles",
            })
        tk = ep.get("takeaway") or {}
        slides.append({
            "kind": "cta",
            "badge": "KEY TAKEAWAY",
            "headline": tk.get("headline", "Save This Breakdown"),
            "body": tk.get("body", ""),
            "highlightBox": f"Next Action: {tk.get('actionItem', 'Save and share with your team.')}",
            "footerCta": "Save & Share ★",
            "icon": "check",
        })

    slides = slides[:max_slides]
    total = len(slides)
    final_slides: list[dict[str, Any]] = []
    for idx, s in enumerate(slides, start=1):
        s_kind = s.get("kind", "point")
        sticker_src = s.get("stickerSrc")
        if not sticker_src and s_kind in ("cover", "cta", "cheatsheet", "didyouknow"):
            sticker_src = _pick_sticker(f"{ep.get('title', '')} {s.get('headline', '')} {s.get('badge', '')}", s_kind)
        final_slides.append({
            "slideIndex": idx,
            "totalSlides": total,
            "theme": theme,
            "visualStyle": vis_style,
            "artwork": art_kind if idx == 1 else "canal",
            "episodeNumber": ep_num,
            "brandHandle": brand_handle,
            "websiteUrl": clean_site,
            "seriesLabel": series_label,
            "stickerSrc": sticker_src or "",
            **s,
        })
    return final_slides


def build_alt_text(slide: dict[str, Any]) -> str:
    if slide.get("altText"):
        return str(slide["altText"])
    parts = [f"Slide {slide['slideIndex']} of {slide['totalSlides']} ({slide.get('badge', '')}): {slide.get('headline', '')}"]
    if slide.get("subheadline"):
        parts.append(str(slide["subheadline"]))
    if slide.get("body"):
        parts.append(str(slide["body"]))
    return " — ".join(p.strip() for p in parts if p and p.strip())[:280]


def _pick_topic_hashtags(text: str, lang_code: str = "en", custom_hashtags: list[str] | None = None) -> str:
    """Return 4-5 tight, high-intent, commercial-safe hashtags matched to the post topic."""
    if custom_hashtags:
        cleaned = [h for h in custom_hashtags if "jmt" not in h.lower() and "educationalvideo" not in h.lower()]
        if len(cleaned) >= 3:
            return " ".join(cleaned[:5])

    low = text.lower()
    if lang_code == "es":
        tags = ["#InburgeringA2", "#KNMExam", "#AprenderNeerlandés"]
        if any(k in low for k in ("health", "huisarts", "zorg", "112", "eigen risico", "salud")):
            tags.append("#SaludEnHolanda")
        elif any(k in low for k in ("work", "ona", "trabajo", "tax", "belasting")):
            tags.append("#TrabajarEnHolanda")
        elif any(k in low for k in ("grammar", "want", "omdat", "spreken", "schrijven")):
            tags.append("#GramáticaNeerlandesa")
        else:
            tags.append("#VivirEnPaísesBajos")
        return " ".join(tags[:5])

    tags = ["#InburgeringA2", "#KNMExam"]
    if any(k in low for k in ("health", "huisarts", "zorg", "112", "eigen risico", "medical", "insurance", "specialist")):
        tags.extend(["#DutchHealthcare", "#Huisarts"])
    elif any(k in low for k in ("waste", "bin", "afval", "gft", "pmd", "housing", "gemeente", "bsn")):
        tags.extend(["#LivingInTheNetherlands", "#DutchLife"])
    elif any(k in low for k in ("time", "half drie", "clock", "want", "omdat", "grammar", "word order", "phrase")):
        tags.extend(["#LearnDutch", "#DutchGrammar"])
    elif any(k in low for k in ("train", "ns ", "ov", "bike", "fiets")):
        tags.extend(["#DutchLife", "#PublicTransportNL"])
    elif any(k in low for k in ("work", "ona", "job", "tax", "belasting")):
        tags.extend(["#WorkingInTheNetherlands", "#DutchCulture"])
    else:
        tags.append("#LearnDutch")
    tags.append("#ExpatsInNetherlands")
    # Deduplicate preserving order, cap at 5
    seen: set[str] = set()
    uniq = [t for t in tags if not (t in seen or seen.add(t))]
    return " ".join(uniq[:5])


def _strip_urls(text: str) -> str:
    """Remove raw URLs from main caption body so Facebook does not throttle outbound-link reach."""
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\bknmpractice\.nl\b", "", text, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", text).strip()


def write_social_captions(
    slides: list[dict[str, Any]],
    ep: dict[str, Any],
    out_txt: Path,
    *,
    hashtags: list[str] | None = None,
    lang: str | None = None,
) -> Path:
    """
    Write link-free main IG & FB caption (protects Facebook reach),
    separate Pinned First Comment with https://knmpractice.nl, 4-5 topic hashtags, and per-slide Alt-Text.
    """
    title = _strip_urls(str(ep.get("title", "Visual Guide")))
    subtitle = _strip_urls(str(ep.get("subtitle", "")))
    lang_code = (lang or ep.get("sourceLang") or ("es" if "_es" in str(ep.get("seriesId", "")) or "spanish" in str(ep.get("seriesId", "")) else "en")).lower()[:2]
    topic_blob = f"{title} {subtitle} " + " ".join(str(s.get("headline", "")) for s in slides)
    tags = _pick_topic_hashtags(topic_blob, lang_code=lang_code, custom_hashtags=hashtags)

    is_single = len(slides) <= 1
    has_quiz = any(s.get("kind") == "quiz" for s in slides)
    bullet_lines = "\n".join(
        f"• {_strip_urls(str(s['headline']))}" for s in slides[1:-1] if s.get("headline") and s.get("kind") != "quiz"
    )
    alt_lines = "\n".join(f"Slide {s['slideIndex']:02d}: {build_alt_text(s)}" for s in slides)
    guide_url = ep.get("guideUrl") or "https://knmpractice.nl"
    if not str(guide_url).startswith("http"):
        guide_url = f"https://{guide_url}"

    if lang_code == "es":
        body_block = (
            f"{subtitle}\n"
            if is_single
            else f"{subtitle}\n\nLo que aprenderás al deslizar:\n{bullet_lines}\n"
        )
        engage_line = (
            "💬 ¿Cuál es tu respuesta (A, B o C)? Escríbela abajo 👇"
            if has_quiz
            else "💬 ¿Cuál de estas reglas te sorprendió más al llegar a Países Bajos? Cuéntanos abajo 👇"
        )
        content = f"""=== INSTAGRAM & FACEBOOK POST (4:5 · 1080x1350 · SIN ENLACE EN EL TEXTO · ESPAÑOL) ===
{title} 👇

{body_block}
{engage_line}
💾 Guarda esta publicación para repasar antes de tu examen y encuentra más práctica gratis en el primer comentario (o enlace en bio).

{tags}

=== PINNED FIRST COMMENT (FACEBOOK) / LINK IN BIO (INSTAGRAM) ===
Practica gratis para tu examen KNM e Inburgering A2 aquí: {guide_url}

=== ACCESSIBILITY & SEO ALT-TEXT (PER SLIDE) ===
{alt_lines}
"""
    else:
        body_block = (
            f"{subtitle}\n"
            if is_single
            else f"{subtitle}\n\nWhat's inside this quick guide:\n{bullet_lines}\n"
        )
        engage_line = (
            "💬 Drop your answer (A, B, or C) to the quiz slide in the comments 👇"
            if has_quiz
            else "💬 Which Dutch rule surprised you most when you moved here? Tell us below 👇"
        )
        content = f"""=== INSTAGRAM & FACEBOOK POST (4:5 · 1080x1350 · LINK-FREE FOR MAX REACH) ===
{title} 👇

{body_block}
{engage_line}
💾 Save this for your exam review — link to free KNM & Inburgering A2 practice tests is in the first comment (or link in bio).

{tags}

=== PINNED FIRST COMMENT (FACEBOOK) / LINK IN BIO (INSTAGRAM) ===
Practice free KNM & Inburgering A2 mock questions here: {guide_url}

=== ACCESSIBILITY & SEO ALT-TEXT (PER SLIDE) ===
{alt_lines}
"""
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    out_txt.write_text(content.strip() + "\n", encoding="utf-8")
    return out_txt


def render_social_pack(
    slides: list[dict[str, Any]],
    ep: dict[str, Any],
    out_pack_dir: Path,
    *,
    bundle: str = ".cache/bundle",
    formats: list[str] | None = None,
    hashtags: list[str] | None = None,
    workers: int = 3,
) -> dict[str, Any]:
    """
    Render all carousel slides in parallel for each requested format (ig_4x5, ig_3x4, fb_1x1)
    using atomic staging, and write caption_and_alt_text.txt + social_manifest.json.
    """
    fmt_list = [f.strip() for f in (formats or ["ig_4x5"]) if f.strip() in SOCIAL_FORMATS]
    if not fmt_list:
        fmt_list = ["ig_4x5"]

    bundle_arg = bundle if Path(bundle).exists() else "src/index.ts"
    sub_env = build_subprocess_env()
    out_pack_dir.mkdir(parents=True, exist_ok=True)
    stage_root = CACHE_DIR / "staging" / "social" / out_pack_dir.name
    stage_root.mkdir(parents=True, exist_ok=True)

    # Write per-slide props JSONs
    slide_prop_files: list[tuple[int, Path]] = []
    for s in slides:
        idx = int(s["slideIndex"])
        pfile = stage_root / f"slide_{idx:02d}_props.json"
        pfile.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
        slide_prop_files.append((idx, pfile))

    jobs: list[tuple[str, str, int, int, int, Path, Path, Path]] = []
    for fmt in fmt_list:
        comp_id, exp_w, exp_h = SOCIAL_FORMATS[fmt]
        fmt_dir = out_pack_dir / fmt
        fmt_dir.mkdir(parents=True, exist_ok=True)
        for idx, pfile in slide_prop_files:
            staged_png = stage_root / f"{fmt}_slide_{idx:02d}.png"
            final_png = fmt_dir / f"slide_{idx:02d}.png"
            jobs.append((fmt, comp_id, exp_w, exp_h, idx, pfile, staged_png, final_png))

    def _render_one(job: tuple[str, str, int, int, int, Path, Path, Path]) -> tuple[str, int, Path, int, int]:
        fmt, comp_id, exp_w, exp_h, idx, pfile, staged_png, final_png = job
        subprocess.run(
            [REMOTION_BIN, "still", bundle_arg, comp_id, str(staged_png), f"--props={pfile}"],
            check=True,
            env=sub_env,
            cwd=str(ROOT_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        os.replace(staged_png, final_png)
        return fmt, idx, final_png, exp_w, exp_h

    print(f"📸 Rendering {len(jobs)} social slide PNG(s) across {', '.join(fmt_list)} (workers={workers})...")
    rendered_by_fmt: dict[str, list[dict[str, Any]]] = {f: [] for f in fmt_list}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for fmt, idx, final_png, exp_w, exp_h in pool.map(_render_one, jobs):
            h = hashlib.sha256(final_png.read_bytes()).hexdigest()
            rendered_by_fmt[fmt].append({
                "slideIndex": idx,
                "file": f"{fmt}/{final_png.name}",
                "expectedWidth": exp_w,
                "expectedHeight": exp_h,
                "bytes": final_png.stat().st_size,
                "sha256": h,
            })

    for fmt in rendered_by_fmt:
        rendered_by_fmt[fmt].sort(key=lambda x: x["slideIndex"])

    caption_path = out_pack_dir / "caption_and_alt_text.txt"
    staged_cap = stage_root / "caption_and_alt_text.txt"
    write_social_captions(slides, ep, staged_cap, hashtags=hashtags)
    os.replace(staged_cap, caption_path)

    manifest = {
        "title": ep.get("title", ""),
        "template": ep.get("template", ""),
        "slideCount": len(slides),
        "formats": rendered_by_fmt,
        "captionFile": caption_path.name,
        "commercialSafePolicy": "MIT/Apache-2.0/CC0/$0-Free-Tier",
    }
    manifest_path = out_pack_dir / "social_manifest.json"
    staged_m = stage_root / "social_manifest.json"
    staged_m.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(staged_m, manifest_path)
    return manifest
