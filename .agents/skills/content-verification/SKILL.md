---
name: content-verification
description: "Mandatory Verification-Before-Completion gate for JMT_CONTENT_GENERATOR. Run engine/verify.py and unit tests before claiming any episode, template change, or batch is publish-ready."
license: MIT
---

# Content Verification (Evidence Before Assertions)

Never claim an episode or code change is complete without running deterministic verification:

1. **Verify episode deliverables, SHA-256 checksums, dimensions, SRT sync, offline HTML, and commercial-safe policy:**
   ```bash
   python3 engine/verify.py --series <series_id> --episode <N>
   # Add --require-mp4 after full video render:
   python3 engine/verify.py --series <series_id> --episode <N> --require-mp4
   ```
2. **After any code edit in `engine/` or `src/`:**
   ```bash
   python3 -m unittest discover -s tests -v
   npm run typecheck
   ```
3. Only report success when every command exits `0` with `VERIFICATION PASSED`.
