# Workspace Rules — JMT_CONTENT_GENERATOR

## 1. Strict Commercial-Safe & $0 Free-Tier Policy
See `.agents/rules/commercial_safe_free_only.md` for full enforcement rules:
- **All code, models, voices, and assets MUST be commercially safe and free (`$0`).**
- **Allowed code licenses**: MIT, Apache-2.0, BSD, ISC, Unlicense, CC0. Never copy code from AGPL/GPL or non-commercial repos (study ideas only, re-implement cleanly).
- **LLM**: Keep Gemini on the Free Tier (`gemini-2.5-flash` with automatic fallbacks) or local MIT/Apache-2.0 engines (`Ollama` / `LM Studio` / `llama.cpp`) with commercially safe weights.
- **TTS**: Use Azure Speech Free `F0` (never paid `MAI-Voice` or `DragonHD`) or 100% local public-domain `sherpa-onnx` VITS voices (`CC0` / `Unlicense` / `MIT`) for commercial production. Treat `edge-tts` as dev/preview-only.
- **Image/Video/Music Models**: Only Apache-2.0 / MIT / OpenRAIL++ commercial-safe weights (e.g., FLUX.1 schnell, Wan 2.1/2.2, ACE-Step); never non-commercial/research-only weights.

## 2. Mobile-First Readability (1080p Landscape on Smartphones)
- Never use `fontSize` below `24px` for essential text on the `1920x1080` canvas.
- Target `28px–34px+` for body text and `46px–68px+` for primary headings and focal phrases.
- Keep critical text clear of the bottom `140px` (YouTube mobile scrubber/captions) and `48px` side safe margins.
- Maintain WCAG AA+ contrast on both light and dark editorial themes.

## 3. Universal Content Design
- Keep all templates (`language_course`, `checklist_guide`, `explainer`) strictly data-driven via JSON props so any new series or language pair requires zero React code changes.
