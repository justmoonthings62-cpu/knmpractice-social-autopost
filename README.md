# JMT_CONTENT_GENERATOR

Universal **$0 Commercial-Safe Automated 1080p Content Factory** combining the full capabilities of `Dutch_AO_Content`, `Spanish_Dutch_A0`, local-first LLM resilience, and standalone interactive HTML study guides.

> **Commercial-Safe & Free-Only Policy**: All code, dependencies, models, voices, and outputs follow [.agents/rules/commercial_safe_free_only.md](.agents/rules/commercial_safe_free_only.md) (`MIT` / `Apache-2.0` / `CC0` / `$0` Free Tier).

## Built-In Content Templates
1. **`language_course`** — Any source → target language pair (EN→NL, ES→NL, DE→EN, etc.): phonetic bridges, karaoke word-by-word drills (0.76x & 1.0x), color-coded grammar role blocks, comparison SVG maps, chat-style dialogue, circular-timer active recall, cultural tip, and optional `spaCy` visual triggers.
2. **`checklist_guide`** — Step-by-step expat / onboarding / how-to checklists: deadline badges, requirement cards, chronological timeline SVG, official key terms, and knowledge-check quiz.
3. **`explainer`** — General educational explainers on **any topic** (AI, finance, science, coding, etc.): hook stat, core concept cards, 4-stage flow SVG with synchronized spotlight, real-world examples, interactive quiz, and key takeaway.
4. **`social_carousel`** — Optimal **Instagram & Facebook Photo Posts & Carousels** (`1080×1350` IG `4:5`, `1080×1440` IG `3:4` grid-matched, `1080×1080` FB `1:1`) with safe zones, optional `--bg-image` CC0 photo backgrounds, ready-to-post IG/FB captions, and per-slide Alt-Text — works both standalone (zero TTS/MP4 overhead) and as a `$0` repurposer (`--patch-section social`) from any existing video episode!

## Ready-to-Run Series Configs (`series/`)
- `dutch_a0_en.json` — 100 episodes (`language_course`, English → Dutch A0)
- `spanish_dutch_a0.json` — 100 episodes (`language_course`, Spanish → Dutch A0)
- `first_30_days_nl.json` — 10 episodes (`checklist_guide`, Expat NL Checklist)
- `general_explainer_demo.json` — 3 episodes (`explainer`, Tech & Finance)

## Key Capabilities (Phase 1 + Phase 2 + Phase 3)
- **Live 30-Day Community Research & Topic Discovery (`engine/research.py`)**: Queries Reddit, Hacker News, GitHub, and YouTube Autocomplete in parallel (`$0`, zero API keys), scores by engagement × recency, grounds episodes with `--research-30d`, and auto-builds new series configs via `--discover-topics "<niche>" --save-series`.
- **Pluggable Anti-Slop, Pacing & Readability Quality Gate (`engine/scorers.py`)**: Scores every generated script before TTS/render against AI clichés, spoken word pacing, and mobile card overflow, with automatic rewrite on low scores and 4 style profiles (`no_slop_concise`, `warm_teacher`, `fast_explainer`, `strict_checklist`).
- **Hardware-Auto-Tuned Parallel Batch Runner (`engine/run_pipeline.py`)**: Probes CPU cores and RAM at startup to pick optimal prep/render worker counts automatically.
- **Hybrid `$0` LLM Engine (`engine/llm.py`)**: Gemini Free Tier with automatic local fallback to `Ollama`, `LM Studio`, or `llama.cpp` (`--llm-mode auto|gemini|local`).
- **Document-to-Video Grounding (`--source-doc`)**: Ground any episode in your own `.md`, `.txt`, `.json`, or `.pdf` notes (`engine/source_loader.py`).
- **Commercial-Safe Hybrid TTS (`engine/tts.py`)**: Parallel Azure Speech Free `F0` → local `sherpa-onnx` VITS (`CC0`/`Unlicense`, auto-reuses existing local models). (`edge-tts` available explicitly for dev previews.)
- **4 Validated SVG Layouts + Animated Spotlight (`engine/diagrams.py`)**: `comparison`, `flow`, `timeline`, and `tree` with automated mobile readability QA and synchronized step spotlight in Remotion.
- **Standalone Interactive HTML Companion (`engine/html_guide.py`)**: Offline single-file `*_study_guide.html` with light/dark toggle, inline SVG, interactive quiz, and Print/PDF export.
- **1200×630 Social Share Card (`SocialShareCard`)**: Ready-to-post LinkedIn/X/Reddit visual card.
- **Atomic Staged Delivery + `--patch-section` + Delivery Receipts**: Preserves last good files on failure, logs SHA-256 hashes in `*_receipt.json`, and allows patching `html`, `sharecard`, or `thumbnail` without re-running LLM/TTS.
- **Portable Agent Skill (`SKILL.md`)**: Ready for Antigravity, Claude Code, Codex, and Cursor.

## Quick Start

```bash
export PATH="/Users/diyawadhwani/miniforge3/envs/manim_env/bin:$PATH"

# 1. Check local/cloud commercial-safe readiness
python3 engine/generate.py --doctor

# 2. List all configured series
python3 engine/generate.py --list-series

# 3. Run a zero-key offline pilot (6 deliverables + receipt)
python3 engine/generate.py --series spanish_dutch_a0 --episode 1 --offline-seed --tts-mode offline

# 4. Generate ANY ad-hoc topic grounded in your own notes
python3 engine/generate.py --template explainer --topic "How DNS Works" --lang en --source-doc ./notes.md

# 5. Fast-patch just the interactive HTML guide or 1200x630 share card
python3 engine/generate.py --series spanish_dutch_a0 --episode 1 --patch-section html
python3 engine/generate.py --series spanish_dutch_a0 --episode 1 --patch-section sharecard --bundle .cache/bundle

# 6. Run a fault-tolerant parallel batch
python3 engine/run_pipeline.py --series dutch_a0_en --start 1 --end 10 --skip-existing --prep-workers 2
```

## Outputs Per Episode (`output/<series_id>/`)
1. `<PREFIX>_EP<NNN>_<slug>.mp4` — `1920x1080`, `H.264`, `yuv420p`, `30 fps`, `AAC`
2. `<PREFIX>_EP<NNN>_<slug>_thumbnail.png` — `1920x1080` YouTube thumbnail
3. `<PREFIX>_EP<NNN>_<slug>_share_card.png` — `1200x630` Social Share Card
4. `<PREFIX>_EP<NNN>_<slug>_study_guide.html` — Standalone offline interactive HTML study guide
5. `<PREFIX>_EP<NNN>_<slug>.srt` — Frame-locked YouTube captions
6. `<PREFIX>_EP<NNN>_<slug>_youtube.txt` — Title, description, chapters, tags, and External Traffic Kit
7. `<PREFIX>_EP<NNN>_<slug>_receipt.json` — Atomic delivery receipt with SHA-256 checksums
