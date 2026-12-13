#!/usr/bin/env python3
"""
Standalone Offline Interactive HTML Companion Study Guide Generator (5th Deliverable).
Inspired by Archify's one-page explainer pattern (100% original MIT-clean code):
  - Single self-contained HTML file (zero external CDNs, works completely offline)
  - Conclusion / Overview first, followed by structured visual panels
  - Interactive Light / Dark theme toggle
  - Embedded inline SVG diagram(s)
  - Interactive self-check Quiz / Active Recall reveal buttons
  - Print / Save-as-PDF support
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from .config import PUBLIC_DIR


def _e(val: Any) -> str:
    return html.escape(str(val or ""))


def _read_inline_svg(svg_rel_path: str) -> str:
    if not svg_rel_path:
        return ""
    full = PUBLIC_DIR / svg_rel_path
    if full.exists():
        return full.read_text(encoding="utf-8")
    return ""


def _build_language_panels(ep: dict[str, Any]) -> str:
    parts: list[str] = []

    if ep.get("soundBridges"):
        cards = "".join(
            f"""<div class="card">
              <div class="badge">{_e(sb['sourceAnchor'])} → {_e(sb['targetSound'])}</div>
              <h3>{_e(sb['exampleTarget'])}</h3>
              <p class="muted">{_e(sb['exampleSource'])}</p>
              <p>{_e(sb['bridgeTip'])}</p>
            </div>"""
            for sb in ep["soundBridges"]
        )
        parts.append(f'<section class="panel"><h2>1. Sound &amp; Pronunciation Bridges</h2><div class="grid">{cards}</div></section>')

    if ep.get("phrases"):
        rows = "".join(
            f"""<div class="card">
              <div class="badge">{_e(p['category'])}</div>
              <h3>{_e(p['targetText'])}</h3>
              <p><strong>{_e(p['sourceText'])}</strong></p>
              <p class="muted">Literal: {_e(p['literalGloss'])}</p>
              <div class="chips">{"".join(f'<span class="chip"><b>{_e(b["role"])}</b> {_e(b["target"])} ({_e(b["gloss"])})</span>' for b in p.get("blocks", []))}</div>
              <p class="tip">💡 {_e(p['grammarTip'])}</p>
            </div>"""
            for p in ep["phrases"]
        )
        parts.append(f'<section class="panel"><h2>2. Core Phrases &amp; Word Order</h2><div class="stack">{rows}</div></section>')

    if ep.get("visualMaps"):
        maps = "".join(
            f"""<div class="card">
              <div class="badge">{_e(vm['eyebrow'])}</div>
              <h3>{_e(vm['title'])}</h3>
              <div class="svg-wrap">{_read_inline_svg(vm.get('svgSrc', ''))}</div>
              <p class="muted">{_e(vm['caption'])}</p>
            </div>"""
            for vm in ep["visualMaps"]
        )
        parts.append(f'<section class="panel"><h2>3. Visual Reference Map</h2>{maps}</section>')

    if ep.get("dialogue"):
        turns = "".join(
            f"""<div class="bubble {'right' if t.get('side') == 'right' else 'left'}">
              <div class="badge">{_e(t['speaker'])} · {_e(t['roleLabel'])}</div>
              <div class="big">{_e(t['targetText'])}</div>
              <div class="muted">{_e(t['sourceText'])}</div>
            </div>"""
            for t in ep["dialogue"]
        )
        parts.append(f'<section class="panel"><h2>4. Dialogue: {_e(ep.get("dialogueTitle"))}</h2><p class="muted">{_e(ep.get("dialogueSetting"))}</p><div class="chat">{turns}</div></section>')

    if ep.get("challenges"):
        ch_html = "".join(
            f"""<div class="card">
              <p><strong>Prompt #{i}:</strong> {_e(ch['promptSource'])}</p>
              <p class="muted">Hint: {_e(ch['hint'])}</p>
              <button class="btn" onclick="this.nextElementSibling.classList.toggle('hidden')">Reveal Answer</button>
              <div class="answer hidden">✓ {_e(ch['answerTarget'])}</div>
            </div>"""
            for i, ch in enumerate(ep["challenges"], start=1)
        )
        parts.append(f'<section class="panel"><h2>5. Active Recall Practice</h2><div class="stack">{ch_html}</div></section>')

    tip = ep.get("culturalTip")
    if tip:
        parts.append(
            f"""<section class="panel highlight">
              <div class="badge">CULTURAL TIP · {_e(tip['keyword'])} ({_e(tip['meaning'])})</div>
              <h2>{_e(tip['title'])}</h2>
              <p>{_e(tip['body'])}</p>
            </section>"""
        )
    return "\n".join(parts)


def _build_checklist_panels(ep: dict[str, Any]) -> str:
    reqs = "".join(
        f"""<div class="card">
          <div class="badge">{_e(r['badge'])}</div>
          <h3>{_e(r['title'])}</h3>
          <p>{_e(r['detail'])}</p>
        </div>"""
        for r in ep.get("requirements", [])
    )
    terms = "".join(
        f"""<div class="card">
          <h3>{_e(t['term'])} <span class="muted">({_e(t['pronunciationTip'])})</span></h3>
          <p><strong>{_e(t['meaning'])}</strong> — {_e(t['context'])}</p>
        </div>"""
        for t in ep.get("keyTerms", [])
    )
    quiz_html = _build_quiz_panel(ep.get("quiz"))
    return f"""
    <section class="panel highlight"><div class="badge">DEADLINE: {_e(ep.get('deadline'))}</div><p>{_e(ep.get('subtitle'))}</p></section>
    <section class="panel"><h2>1. Requirements Checklist</h2><div class="grid">{reqs}</div></section>
    <section class="panel"><h2>2. {_e(ep.get('diagramTitle'))}</h2><div class="svg-wrap">{_read_inline_svg(ep.get('diagramSvg', ''))}</div><p class="muted">{_e(ep.get('diagramCaption'))}</p></section>
    <section class="panel"><h2>3. Key Official Terms</h2><div class="stack">{terms}</div></section>
    {quiz_html}
    """


def _build_explainer_panels(ep: dict[str, Any]) -> str:
    concepts = "".join(
        f"""<div class="card">
          <div class="badge">{_e(c['tag'])}</div>
          <h3>{_e(c['title'])}</h3>
          <p>{_e(c['summary'])}</p>
          <p class="tip"><strong>Key Idea:</strong> {_e(c['highlight'])}</p>
        </div>"""
        for c in ep.get("concepts", [])
    )
    examples = "".join(
        f"""<div class="card">
          <div class="badge">{_e(ex['label'])}</div>
          <h3>{_e(ex['scenario'])}</h3>
          <p>{_e(ex['outcome'])}</p>
        </div>"""
        for ex in ep.get("examples", [])
    )
    diag = ep.get("diagram") or {}
    takeaway = ep.get("takeaway") or {}
    quiz_html = _build_quiz_panel(ep.get("quiz"))
    return f"""
    <section class="panel highlight"><div class="badge">TL;DR · CONCLUSION FIRST</div><h2>{_e(ep.get('hookStat'))}</h2><p>{_e(takeaway.get('body'))}</p><p><strong>Action Item:</strong> {_e(takeaway.get('actionItem'))}</p></section>
    <section class="panel"><h2>1. Core Concepts</h2><div class="grid">{concepts}</div></section>
    <section class="panel"><h2>2. {_e(diag.get('title'))}</h2><div class="svg-wrap">{_read_inline_svg(diag.get('svgSrc', ''))}</div><p class="muted">{_e(diag.get('caption'))}</p></section>
    <section class="panel"><h2>3. Real-World Examples</h2><div class="grid">{examples}</div></section>
    {quiz_html}
    """


def _build_quiz_panel(quiz: dict[str, Any] | None) -> str:
    if not quiz:
        return ""
    correct = int(quiz.get("correctIndex", 0))
    opts = "".join(
        f'<button class="opt" data-correct="{str(i == correct).lower()}" onclick="checkOpt(this)">{chr(65+i)}. {_e(opt)}</button>'
        for i, opt in enumerate(quiz.get("options", []))
    )
    return f"""
    <section class="panel">
      <h2>Interactive Knowledge Check</h2>
      <p><strong>{_e(quiz.get('question'))}</strong></p>
      <div class="stack">{opts}</div>
      <div id="quiz-exp" class="answer hidden">✓ {_e(quiz.get('explanation'))}</div>
    </section>"""


def _build_exam_drill_panels(ep: dict[str, Any]) -> str:
    diag = ep.get("strategyDiagram") or {}
    drills_html = []
    for i, d in enumerate(ep.get("drills", []), start=1):
        opts = "".join(
            f'<button class="opt" data-correct="{str(idx == int(d.get("correctIndex", 0))).lower()}" onclick="this.classList.add(this.dataset.correct===\'true\'?\'correct\':\'wrong\'); this.parentElement.nextElementSibling.classList.remove(\'hidden\')">{chr(65+idx)}. {_e(o)}</button>'
            for idx, o in enumerate(d.get("options") or [])
        )
        opts_block = f'<div class="stack">{opts}</div>' if opts else '<button class="btn" onclick="this.nextElementSibling.classList.remove(\'hidden\')">Reveal Model Answer</button>'
        drills_html.append(
            f"""<div class="card">
              <div class="badge">{_e(d.get('label'))}</div>
              <p class="big">{_e(d.get('contextNl'))}</p>
              <p class="muted">{_e(d.get('contextEn'))}</p>
              <h3>{_e(d.get('questionNl'))} <span class="muted">({_e(d.get('questionEn'))})</span></h3>
              {opts_block}
              <div class="answer hidden">
                <div><strong>✓ Model Answer:</strong> {_e(d.get('modelAnswerNl'))}</div>
                <div><strong>Reusable Frame:</strong> {_e(d.get('reusableFrame'))}</div>
                <div><strong>⚠ DUO Trap:</strong> {_e(d.get('trapWarning'))}</div>
              </div>
            </div>"""
        )
    return f"""
    <section class="panel highlight"><div class="badge">DUO {_e(ep.get('examMode', 'A2')).upper()} PRO TIP</div><p>{_e(ep.get('examTip'))}</p></section>
    <section class="panel"><h2>1. {_e(diag.get('title', 'Exam Strategy'))}</h2><div class="svg-wrap">{_read_inline_svg(diag.get('svgSrc', ''))}</div><p class="muted">{_e(diag.get('caption'))}</p></section>
    <section class="panel"><h2>2. Interactive Practice Drills</h2><div class="stack">{''.join(drills_html)}</div></section>
    """


def write_interactive_html_guide(ep_data: dict[str, Any], out_html: Path) -> Path:
    """Write a standalone offline interactive HTML study/explainer page."""
    tmpl = ep_data.get("template", "explainer")
    if tmpl == "language_course":
        body = _build_language_panels(ep_data)
    elif tmpl == "checklist_guide":
        body = _build_checklist_panels(ep_data)
    elif tmpl == "exam_drill":
        body = _build_exam_drill_panels(ep_data)
    else:
        body = _build_explainer_panels(ep_data)

    default_theme = ep_data.get("theme", "light")
    doc = f"""<!doctype html>
<html lang="en" data-theme="{_e(default_theme)}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{_e(ep_data.get('title'))} — Interactive Study Guide</title>
<style>
  :root {{
    --bg: #FAF7F2; --card: #FFFFFF; --subtle: #F1F5F9; --ink: #0F172A; --muted: #475569;
    --border: #CBD5E1; --accent: #4F46E5; --accent-soft: rgba(79,70,229,0.12); --ok: #059669;
  }}
  [data-theme="dark"] {{
    --bg: #0F172A; --card: #1E293B; --subtle: #172033; --ink: #F8FAFC; --muted: #94A3B8;
    --border: rgba(226,232,240,0.16); --accent: #38BDF8; --accent-soft: rgba(56,189,248,0.16); --ok: #34D399;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.55; }}
  .wrap {{ max-width: 1020px; margin: 0 auto; padding: 28px 20px 64px; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; padding-bottom: 20px; border-bottom: 2px solid var(--border); }}
  .actions {{ display: flex; gap: 10px; }}
  .btn {{ cursor: pointer; border: 1.5px solid var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 700; padding: 8px 16px; border-radius: 10px; font-size: 14px; }}
  h1 {{ font-size: clamp(26px, 4vw, 38px); margin: 12px 0 6px; line-height: 1.15; }}
  h2 {{ font-size: 22px; margin: 0 0 14px; }}
  h3 {{ font-size: 18px; margin: 6px 0; }}
  .panel {{ margin-top: 24px; padding: 24px; background: var(--card); border: 1.5px solid var(--border); border-radius: 18px; }}
  .panel.highlight {{ border-color: var(--accent); background: var(--accent-soft); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }}
  .stack {{ display: flex; flex-direction: column; gap: 14px; }}
  .card {{ padding: 18px; border-radius: 14px; background: var(--subtle); border: 1px solid var(--border); }}
  .badge {{ display: inline-block; font-size: 12px; font-weight: 800; letter-spacing: 0.06em; color: var(--accent); background: var(--accent-soft); padding: 4px 10px; border-radius: 999px; margin-bottom: 6px; }}
  .muted {{ color: var(--muted); }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }}
  .chip {{ font-size: 13px; padding: 5px 10px; border-radius: 8px; background: var(--card); border: 1px solid var(--border); }}
  .tip {{ margin-top: 10px; font-size: 14px; }}
  .svg-wrap svg {{ width: 100%; height: auto; border-radius: 14px; display: block; }}
  .chat {{ display: flex; flex-direction: column; gap: 12px; }}
  .bubble {{ max-width: 82%; padding: 14px 18px; border-radius: 16px; background: var(--subtle); border: 1.5px solid var(--border); }}
  .bubble.right {{ align-self: flex-end; border-color: var(--accent); }}
  .big {{ font-size: 19px; font-weight: 800; }}
  .opt {{ text-align: left; cursor: pointer; padding: 14px 18px; border-radius: 12px; background: var(--subtle); color: var(--ink); border: 1.5px solid var(--border); font-size: 16px; font-weight: 600; }}
  .opt.correct {{ border-color: var(--ok); background: rgba(5,150,105,0.16); }}
  .opt.wrong {{ border-color: #EF4444; background: rgba(239,68,68,0.14); }}
  .answer {{ margin-top: 12px; padding: 14px 16px; border-radius: 12px; border: 1.5px solid var(--ok); background: rgba(5,150,105,0.14); font-weight: 700; }}
  .hidden {{ display: none; }}
  @media print {{ .actions {{ display: none; }} .hidden {{ display: block !important; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="badge">{_e(ep_data.get('seriesTitle'))} · EP {int(ep_data.get('episodeNumber', 1)):02d}</div>
      <h1>{_e(ep_data.get('title'))}</h1>
      <div class="muted">{_e(ep_data.get('subtitle'))}</div>
    </div>
    <div class="actions">
      <button class="btn" onclick="toggleTheme()">Toggle Light / Dark</button>
      <button class="btn" onclick="window.print()">Print / Save PDF</button>
    </div>
  </header>
  {body}
</div>
<script>
  function toggleTheme() {{
    const el = document.documentElement;
    el.setAttribute('data-theme', el.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  }}
  function checkOpt(btn) {{
    const isOk = btn.dataset.correct === 'true';
    btn.classList.add(isOk ? 'correct' : 'wrong');
    document.getElementById('quiz-exp')?.classList.remove('hidden');
  }}
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html
