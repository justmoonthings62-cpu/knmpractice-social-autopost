# Rule: Commercial-Safe & Free-Only ($0) Policy

Every piece of code, dependency, AI model, voice, font, SFX, image, and generated content used or implemented in `JMT_CONTENT_GENERATOR` MUST be **100% commercially safe and free (`$0`) to use**.

## 1. Code & Package Licenses
- **Allowed**: `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `MPL-2.0`, `Unlicense`, `CC0-1.0`.
- **Forbidden**: Copying code from `AGPL-3.0` (e.g. `locally-uncensored`), `GPL`, `SSPL`, or any non-commercial / source-available license. Study ideas and architecture only; implement cleanly from scratch.
- Check `package.json` / PyPI license metadata before adding any new dependency.

## 2. AI Models, Image/Video Weights & Voices
- **Verify `LICENSE` / `MODEL_CARD` before integrating any model.**
- **LLMs**:
  - Allowed: Gemini Free Tier (`$0`), or local engines (`Ollama`, `LM Studio`, `llama.cpp` — MIT) running **Apache-2.0 / MIT** weights (e.g. Qwen 2.5/3 Apache-2.0, Mistral Apache-2.0).
- **Image / Video / Music Generation (if added)**:
  - Allowed: **FLUX.1 schnell** (`Apache-2.0`), **Wan 2.1 / 2.2** (`Apache-2.0`), **LTX-Video** (`Apache-2.0`), **ACE-Step** (`Apache-2.0`).
  - Forbidden: Non-commercial / Research-only weights (e.g. `FLUX.1 dev`, `Qwen-Image 2.1`, any `CC-BY-NC` checkpoint or LoRA).
- **TTS Voices**:
  - **Commercial Production**: Azure Speech Free `F0` (500k chars/month, commercial rights included; block `MAI-Voice` / `DragonHD`) OR local `sherpa-onnx` (`Apache-2.0`) with verified `CC0` / `Unlicense` / `MIT` Piper voice models.
  - **Dev/Preview Only**: `edge-tts` (unofficial consumer endpoint — do not use for commercial/monetized production builds; use `azure` or `offline` `sherpa-onnx` instead).

## 3. Content & Media Assets
- All scripts, diagrams, SFX, and thumbnails must be original, procedurally generated (`ffmpeg` / SVG), or verified `CC0` / Public Domain.
- Never scrape or embed copyrighted third-party text, logos, photos, or audio.
- Never upgrade to paid cloud tiers (`S0`, Pay-as-you-go, paid API credits) for unattended runs.
