---
name: jmt-content-generator
description: "Turn any topic, document, or curriculum into a commercial-safe ($0) 1080p educational video, 1080p YouTube thumbnail, 1200x630 social share card, standalone offline interactive HTML study guide, frame-locked .srt captions, and YouTube SEO + Reddit/Shorts traffic kit. Supports Language Courses (any language pair), Step-by-Step Checklist Guides, and General Explainers."
license: MIT
metadata:
  version: "2.0"
  commercial_safe: true
---

# JMT Content Generator Skill

Use this skill whenever the user asks to turn a topic, document (`.md`, `.txt`, `.pdf`), or structured curriculum into an educational 1080p video + interactive study guide + social share assets.

## Strict Commercial-Safe & `$0` Guardrails
- Follow `.agents/rules/commercial_safe_free_only.md` at all times.
- Allowed LLM tiers: Gemini Free Tier (`GEMINI_API_KEY`) or local OpenAI-compatible engines (`Ollama`, `LM Studio`, `llama.cpp`) running commercially safe (`Apache-2.0`/`MIT`) weights.
- Allowed commercial TTS tiers: Azure Speech Free `F0` or local `sherpa-onnx` (`CC0`/`Unlicense`). Treat `edge-tts` as dev/preview only.
- Never copy `AGPL`/`GPL` code or download non-commercial/research-only weights.

## Choose the Right Template
1. `language_course` — Any source → target language pair (pronunciation bridges, karaoke drills, color-coded grammar blocks, comparison SVG map, chat dialogue, active recall, cultural tip).
2. `checklist_guide` — Actionable step-by-step guides with deadlines, requirements, chronological timeline SVG, key terms, and quiz.
3. `explainer` — Any general educational topic (hook stat, concept cards, 4-stage architecture/process SVG, real-world examples, quiz, takeaway).
4. `social_carousel` — Standalone Instagram & Facebook photo posts/carousels (`ig_4x5` `1080×1350`, `ig_3x4` `1080×1440`, `fb_1x1` `1080×1080`) with zero TTS/MP4 overhead — or repurpose any existing episode via `--patch-section social`.

## Standard Workflow Commands
Run all commands from `/Users/diyawadhwani/Documents/JMT_PROJECTS/JMT_CONTENT_GENERATOR`:

```bash
export PATH="/Users/diyawadhwani/miniforge3/envs/manim_env/bin:$PATH"

# 1. Check commercial-safe local/cloud readiness
python3 engine/generate.py --doctor

# 2. Discover trending topics from the last 30 days (Reddit/HN/GitHub/YT) & save a new series JSON
python3 engine/generate.py --discover-topics "moving to netherlands" --subreddits "Netherlands,learndutch" --save-series

# 3. Generate from any configured series (with optional live 30-day research & Anti-Slop style profile)
python3 engine/generate.py --series <series_id> --episode <N> --research-30d --style-profile no_slop_concise

# 4. Generate an ad-hoc video + interactive HTML guide on ANY topic (optionally grounded in a local doc)
python3 engine/generate.py --template explainer --topic "<Topic Title>" --lang en --source-doc /path/to/notes.md --research-30d

# 5. Fast-patch a single deliverable without re-running LLM or TTS
python3 engine/generate.py --series <series_id> --episode <N> --patch-section html
python3 engine/generate.py --series <series_id> --episode <N> --patch-section sharecard --bundle .cache/bundle

# 6. Hardware-auto-tuned fault-tolerant parallel batch
python3 engine/run_pipeline.py --series <series_id> --start 1 --end 10 --skip-existing
```

## Verified Deliverables (`output/<series_id>/`)
Every finalized episode writes atomically (preserving the last good artifact on error) and records SHA-256 hashes in `*_receipt.json`:
1. `*.mp4` — 1080p H.264 30fps video with synchronized diagram spotlight
2. `*_thumbnail.png` — 1920x1080 YouTube thumbnail
3. `*_share_card.png` — 1200x630 social media share card
4. `*_study_guide.html` — Standalone offline interactive HTML study/explainer page (light/dark toggle, inline SVG, interactive quiz, print-to-PDF)
5. `*.srt` — Frame-locked captions
6. `*_youtube.txt` — SEO title, description, chapters, tags, and External Traffic Kit
