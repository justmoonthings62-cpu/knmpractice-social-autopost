---
name: content-debugging
description: "Systematic root-cause debugging playbook for TTS errors, local LLM discovery, Remotion rendering/bundling, or SVG QA failures in JMT_CONTENT_GENERATOR."
license: MIT
---

# Content Debugging

Follow root-cause investigation before changing code:
1. **Run `python3 engine/generate.py --doctor`** to inspect Gemini key, local LLM (`Ollama`/`LM Studio`/`llama.cpp`), and Azure F0 status.
2. **TTS issues:**
   - Azure HTTP 401/403 -> Free `F0` quota exhausted or key invalid. Switch to `--tts-mode offline` (commercial-safe `sherpa-onnx` CC0/Unlicense).
   - Missing Piper model -> Verify `engine/offline_tts.mjs` can reach GitHub Releases or check `models/tts/`.
3. **Remotion bundle/render issues:**
   - Run `npm run typecheck` first.
   - Rebuild the cached bundle: `npm run bundle` (or pass `--rebuild-bundle` to `engine/run_pipeline.py`).
   - Confirm `.cache/bundle/public` symlinks to `public/`.
4. **Quality Gate / SVG QA failures:**
   - Inspect exact findings in console output or `*_receipt.json` before loosening any threshold.
5. **Preserve last good output:** Atomic staging in `.cache/staging/` ensures failed runs never overwrite previous valid deliverables.
