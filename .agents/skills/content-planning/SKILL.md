---
name: content-planning
description: "Use after brainstorming a new content series to build and validate a concrete series/<id>.json curriculum plan (optionally seeded by live 30-day community research) before rendering."
license: MIT
---

# Content Planning

1. Optionally discover high-demand topics from the last 30 days:
   ```bash
   python3 engine/generate.py --discover-topics "<niche>" --subreddits "<subs>" --save-series
   ```
2. Review or refine the generated `series/<series_id>.json`:
   - Confirm `template`, `styleProfile`, `voices`, `theme`, `sfxProfile`, and `seo` regions.
   - Verify every episode has a unique `episodeNumber`, URL-safe `slug`, concise `title` (<= 78 chars for mobile readability), and clear `focus`.
3. Validate that `python3 engine/generate.py --list-series` lists the new series cleanly.
4. Hand off to `content-execution`.
