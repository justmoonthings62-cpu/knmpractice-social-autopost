"""Registry of built-in content templates for JMT_CONTENT_GENERATOR."""

from __future__ import annotations

from . import checklist_guide, exam_drill, explainer, language_course, social_carousel, social_single

TEMPLATES = {
    "language_course": language_course,
    "checklist_guide": checklist_guide,
    "explainer": explainer,
    "social_carousel": social_carousel,
    "social_single": social_single,
    "exam_drill": exam_drill,
}


def get_template(name: str):
    if name not in TEMPLATES:
        valid = ", ".join(sorted(TEMPLATES))
        raise ValueError(f"Unknown template '{name}'. Valid templates: {valid}")
    return TEMPLATES[name]
