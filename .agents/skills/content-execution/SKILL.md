---
name: content-execution
description: "Execute single episodes, ad-hoc topics, fast section patches, or hardware-auto-tuned parallel batches in JMT_CONTENT_GENERATOR."
license: MIT
---

# Content Execution

1. Run readiness check first if keys or local engines changed:
   ```bash
   python3 engine/generate.py --doctor
   ```
2. Single episode (with optional live 30-day research & document grounding):
   ```bash
   python3 engine/generate.py --series <series_id> --episode <N> --research-30d
   ```
3. Ad-hoc topic (zero series config needed):
   ```bash
   python3 engine/generate.py --template explainer --topic "<Title>" --source-doc <file.md>
   ```
4. Parallel batch (hardware-auto-tuned, fault-tolerant):
   ```bash
   python3 engine/run_pipeline.py --series <series_id> --start 1 --end 10 --skip-existing
   ```
5. Fast single-deliverable patch (zero LLM/TTS cost):
   ```bash
   python3 engine/generate.py --series <series_id> --episode <N> --patch-section html
   ```
6. Always run `content-verification` before declaring any episode complete.
