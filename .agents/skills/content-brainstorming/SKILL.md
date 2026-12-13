---
name: content-brainstorming
description: "Use BEFORE creating a new video series or custom topic in JMT_CONTENT_GENERATOR. Clarifies audience, template (language_course, checklist_guide, explainer), language pair, style profile, and commercial-safe sources before spending LLM/TTS/render cycles."
license: MIT
---

# Content Brainstorming

Before running `engine/generate.py` for a new series or custom topic:
1. Clarify the **target audience** and **source/target languages**.
2. Select the best built-in template:
   - `language_course` (phonetic bridges, karaoke drills, grammar role blocks, chat dialogue, recall, culture tip)
   - `checklist_guide` (deadlines, requirements, chronological timeline SVG, key terms, quiz)
   - `explainer` (hook stat, concept cards, 4-stage flow SVG, examples, quiz, takeaway)
3. Choose a `styleProfile` (`no_slop_concise`, `warm_teacher`, `fast_explainer`, `strict_checklist`).
4. Confirm commercial-safe grounding sources (`--source-doc` or `--research-30d`) per `.agents/rules/commercial_safe_free_only.md`.
5. Hand off the approved spec to `content-planning`.
