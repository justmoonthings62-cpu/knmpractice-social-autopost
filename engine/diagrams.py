#!/usr/bin/env python3
"""
Universal Editorial SVG Diagram Generator + Automated QA Validator.
Supports 4 clean, mobile-readable 1190x460 layouts for any content type:
  - 'comparison' : 3-column source -> target transformation cards (Language Courses)
  - 'flow'       : 4-step connected process / architecture workflow (Explainers & Checklists)
  - 'timeline'   : Horizontal chronological milestone track (First 30 Days / History / Roadmaps)
  - 'tree'       : Root concept branching into 3 sub-pillars (Grammar / System Hierarchies)
"""

from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

PALETTES = [
    ("#4F46E5", "#EA580C"),
    ("#0284C7", "#0D9488"),
    ("#059669", "#4F46E5"),
    ("#7C3AED", "#DB2777"),
    ("#EA580C", "#2563EB"),
]


def _esc(text: str, max_len: int) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) > max_len:
        clean = clean[: max_len - 1].rstrip() + "…"
    return html.escape(clean)


def validate_svg_qa(svg_text: str) -> list[str]:
    """Automated structural & mobile-readability QA check on generated SVG."""
    issues: list[str] = []
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return [f"XML parse error: {exc}"]

    if not root.attrib.get("viewBox"):
        issues.append("Missing viewBox attribute.")

    texts = [el for el in root.iter() if el.tag.endswith("text")]
    if not texts:
        issues.append("SVG contains no <text> nodes.")
    for t in texts:
        fs = t.attrib.get("font-size", "20")
        try:
            if float(fs) < 14:
                issues.append(f"Font size too small for mobile readability: {fs}px")
        except ValueError:
            pass
    return issues


def _save_validated_svg(svg_doc: str, out_svg: Path) -> Path:
    issues = validate_svg_qa(svg_doc)
    if issues:
        raise RuntimeError(f"SVG QA failed for {out_svg}: {issues}")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(svg_doc, encoding="utf-8")
    return out_svg


def render_comparison_svg(
    cards: list[dict[str, Any]],
    out_svg: Path,
    ep_num: int,
    *,
    left_label: str = "SOURCE",
    right_label: str = "TARGET",
) -> Path:
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    items = list(cards[:3])
    while len(items) < 3:
        items.append({"badge": f"POINT {len(items)+1}", "fromText": "Input", "toText": "Output", "note": "Key takeaway"})

    boxes = []
    for i, c in enumerate(items):
        x = 40 + i * 380
        badge = _esc(c.get("badge", f"STEP {i+1}"), 18)
        from_t = _esc(c.get("fromText") or c.get("esSide") or "", 28)
        to_t = _esc(c.get("toText") or c.get("nlSide") or "", 26)
        note = _esc(c.get("note", ""), 34)
        boxes.append(f"""
  <g transform="translate({x}, 36)">
    <rect x="0" y="0" width="350" height="388" rx="22" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
    <rect x="24" y="24" width="156" height="34" rx="17" fill="{accent}" opacity="0.12"/>
    <text x="102" y="47" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="16" font-weight="800" fill="{accent}" letter-spacing="1">{badge}</text>

    <text x="26" y="94" font-family="system-ui, -apple-system, sans-serif" font-size="15" font-weight="800" fill="{sec}" letter-spacing="1">{_esc(left_label, 24)}</text>
    <rect x="24" y="106" width="302" height="64" rx="14" fill="#F1F5F9" stroke="#E2E8F0" stroke-width="1.5"/>
    <text x="40" y="145" font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700" fill="#334155">{from_t}</text>

    <circle cx="175" cy="198" r="16" fill="{accent}"/>
    <text x="175" y="204" text-anchor="middle" font-family="system-ui, sans-serif" font-size="18" font-weight="900" fill="#FFFFFF">↓</text>

    <text x="26" y="242" font-family="system-ui, -apple-system, sans-serif" font-size="15" font-weight="800" fill="{accent}" letter-spacing="1">{_esc(right_label, 24)}</text>
    <rect x="24" y="254" width="302" height="74" rx="14" fill="#0F172A"/>
    <text x="40" y="299" font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="800" fill="#F8FAFC">{to_t}</text>

    <text x="26" y="362" font-family="system-ui, -apple-system, sans-serif" font-size="17" font-weight="600" fill="#475569">{note}</text>
  </g>""")

    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(boxes)}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)


def render_flow_svg(
    steps: list[dict[str, Any]],
    out_svg: Path,
    ep_num: int,
) -> Path:
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    items = list(steps[:4])
    while len(items) < 4:
        idx = len(items) + 1
        items.append({"badge": f"STEP {idx}", "title": f"Phase {idx}", "detail": "Complete action"})

    nodes = []
    for i, st in enumerate(items):
        x = 34 + i * 286
        badge = _esc(st.get("badge", f"STEP {i+1}"), 14)
        title = _esc(st.get("title", ""), 20)
        detail = _esc(st.get("detail", ""), 28)
        sub = _esc(st.get("subdetail", ""), 28)
        connector = (
            f'<path d="M {x + 258} 230 L {x + 284} 230" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>'
            f'<polygon points="{x + 286},230 {x + 274},222 {x + 274},238" fill="{accent}"/>'
            if i < len(items) - 1
            else ""
        )
        nodes.append(f"""
  <g transform="translate({x}, 54)">
    <rect x="0" y="0" width="256" height="352" rx="22" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
    <circle cx="48" cy="48" r="24" fill="{accent if i % 2 == 0 else sec}"/>
    <text x="48" y="56" text-anchor="middle" font-family="system-ui, sans-serif" font-size="22" font-weight="900" fill="#FFFFFF">{i + 1}</text>
    <text x="86" y="55" font-family="system-ui, sans-serif" font-size="16" font-weight="800" fill="{accent}" letter-spacing="1">{badge}</text>
    <line x1="24" y1="92" x2="232" y2="92" stroke="#E2E8F0" stroke-width="2"/>
    <text x="24" y="146" font-family="system-ui, sans-serif" font-size="23" font-weight="800" fill="#0F172A">{title}</text>
    <rect x="20" y="176" width="216" height="146" rx="14" fill="#F8FAFC" stroke="#E2E8F0" stroke-width="1.5"/>
    <text x="34" y="220" font-family="system-ui, sans-serif" font-size="17" font-weight="600" fill="#334155">{detail}</text>
    <text x="34" y="256" font-family="system-ui, sans-serif" font-size="16" font-weight="500" fill="#64748B">{sub}</text>
  </g>
  {connector}""")

    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(nodes)}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)


def render_timeline_svg(
    steps: list[dict[str, Any]],
    out_svg: Path,
    ep_num: int,
) -> Path:
    """Horizontal chronological milestone track (ideal for checklists, deadlines, histories)."""
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    items = list(steps[:4])
    while len(items) < 4:
        idx = len(items) + 1
        items.append({"badge": f"DAY {idx}", "title": f"Milestone {idx}", "detail": "Key action", "subdetail": ""})

    nodes = [
        f'<line x1="120" y1="110" x2="1070" y2="110" stroke="{accent}" stroke-width="6" stroke-linecap="round" opacity="0.35"/>'
    ]
    for i, st in enumerate(items):
        cx = 160 + i * 290
        badge = _esc(st.get("badge", f"T+{i+1}"), 14)
        title = _esc(st.get("title", ""), 20)
        detail = _esc(st.get("detail", ""), 26)
        sub = _esc(st.get("subdetail", ""), 26)
        col = accent if i % 2 == 0 else sec
        nodes.append(f"""
  <g>
    <rect x="{cx - 64}" y="34" width="128" height="34" rx="17" fill="{col}"/>
    <text x="{cx}" y="57" text-anchor="middle" font-family="system-ui, sans-serif" font-size="16" font-weight="800" fill="#FFFFFF">{badge}</text>
    <circle cx="{cx}" cy="110" r="18" fill="#FFFFFF" stroke="{col}" stroke-width="6"/>
    <line x1="{cx}" y1="128" x2="{cx}" y2="162" stroke="{col}" stroke-width="3"/>
    <rect x="{cx - 124}" y="162" width="248" height="252" rx="20" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
    <text x="{cx}" y="216" text-anchor="middle" font-family="system-ui, sans-serif" font-size="22" font-weight="800" fill="#0F172A">{title}</text>
    <line x1="{cx - 96}" y1="240" x2="{cx + 96}" y2="240" stroke="#E2E8F0" stroke-width="2"/>
    <text x="{cx}" y="290" text-anchor="middle" font-family="system-ui, sans-serif" font-size="18" font-weight="600" fill="#334155">{detail}</text>
    <text x="{cx}" y="330" text-anchor="middle" font-family="system-ui, sans-serif" font-size="16" font-weight="500" fill="#64748B">{sub}</text>
  </g>""")

    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(nodes)}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)


def render_tree_svg(
    root_title: str,
    branches: list[dict[str, Any]],
    out_svg: Path,
    ep_num: int,
) -> Path:
    """Root concept branching into 3 sub-pillars (ideal for grammar rules & system hierarchies)."""
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    items = list(branches[:3])
    while len(items) < 3:
        idx = len(items) + 1
        items.append({"badge": f"BRANCH {idx}", "title": f"Concept {idx}", "detail": "Summary"})

    parts = [
        f'<rect x="375" y="28" width="440" height="82" rx="20" fill="#0F172A"/>',
        f'<text x="595" y="78" text-anchor="middle" font-family="system-ui, sans-serif" font-size="26" font-weight="900" fill="#F8FAFC">{_esc(root_title, 32)}</text>',
        f'<line x1="595" y1="110" x2="595" y2="155" stroke="{accent}" stroke-width="4"/>',
        f'<line x1="215" y1="155" x2="975" y2="155" stroke="{accent}" stroke-width="4"/>',
    ]
    for i, br in enumerate(items):
        cx = 215 + i * 380
        col = accent if i != 1 else sec
        parts.append(f"""
  <g>
    <line x1="{cx}" y1="155" x2="{cx}" y2="192" stroke="{col}" stroke-width="4"/>
    <rect x="{cx - 165}" y="192" width="330" height="232" rx="22" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
    <rect x="{cx - 140}" y="216" width="160" height="32" rx="16" fill="{col}" opacity="0.14"/>
    <text x="{cx - 60}" y="238" text-anchor="middle" font-family="system-ui, sans-serif" font-size="15" font-weight="800" fill="{col}">{_esc(br.get('badge', f'PILLAR {i+1}'), 16)}</text>
    <text x="{cx - 140}" y="294" font-family="system-ui, sans-serif" font-size="24" font-weight="800" fill="#0F172A">{_esc(br.get('title', ''), 24)}</text>
    <text x="{cx - 140}" y="342" font-family="system-ui, sans-serif" font-size="18" font-weight="600" fill="#475569">{_esc(br.get('detail', ''), 32)}</text>
  </g>""")

    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(parts)}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)


def render_picture_story_svg(
    panels: list[dict[str, Any]],
    out_svg: Path,
    ep_num: int,
) -> Path:
    """3-panel DUO Spreken A2 Part 2 picture-story sequence (Eerst -> Daarna -> Tot slot)."""
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    defaults = [
        {"cue": "1 · EERST", "scene": "Situatie start", "detail": "Wat zie je eerst?"},
        {"cue": "2 · DAARNA", "scene": "Actie / Probleem", "detail": "Wat gebeurt er daarna?"},
        {"cue": "3 · TOT SLOT", "scene": "Oplossing", "detail": "Hoe eindigt het?"},
    ]
    items = [panels[i] if i < len(panels) else defaults[i] for i in range(3)]
    cards = []
    for i, p in enumerate(items):
        x = 38 + i * 384
        col = accent if i != 1 else sec
        cue = _esc(p.get("cue", defaults[i]["cue"]), 18)
        scene = _esc(p.get("scene", ""), 24)
        detail = _esc(p.get("detail", ""), 32)
        arrow = (
            f'<polygon points="{x + 372},230 {x + 356},218 {x + 356},242" fill="{accent}"/>'
            if i < 2
            else ""
        )
        cards.append(f"""
  <g transform="translate({x}, 36)">
    <rect x="0" y="0" width="346" height="388" rx="22" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
    <rect x="22" y="22" width="160" height="36" rx="18" fill="{col}"/>
    <text x="102" y="46" text-anchor="middle" font-family="system-ui, sans-serif" font-size="16" font-weight="900" fill="#FFFFFF">{cue}</text>
    <rect x="22" y="78" width="302" height="176" rx="16" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5"/>
    <circle cx="173" cy="144" r="36" fill="{col}" opacity="0.16"/>
    <text x="173" y="156" text-anchor="middle" font-family="system-ui, sans-serif" font-size="32" font-weight="900" fill="{col}">0{i + 1}</text>
    <text x="173" y="224" text-anchor="middle" font-family="system-ui, sans-serif" font-size="22" font-weight="800" fill="#0F172A">{scene}</text>
    <text x="24" y="302" font-family="system-ui, sans-serif" font-size="18" font-weight="600" fill="#334155">{detail}</text>
    <text x="24" y="352" font-family="system-ui, sans-serif" font-size="16" font-weight="700" fill="{col}">DUO Spreken A2 · Part 2</text>
  </g>
  {arrow}""")

    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(cards)}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)


def render_choice_cards_svg(
    option_a: dict[str, Any],
    option_b: dict[str, Any],
    out_svg: Path,
    ep_num: int,
) -> Path:
    """2-option DUO Spreken A2 Part 2 comparison card (Optie A vs Optie B)."""
    accent, sec = PALETTES[((ep_num - 1) // 10) % len(PALETTES)]
    cards = []
    for idx, (opt, col, x) in enumerate([(option_a, accent, 44), (option_b, sec, 636)]):
        label = _esc(opt.get("badge", f"OPTIE {'A' if idx == 0 else 'B'}"), 16)
        title = _esc(opt.get("title", ""), 26)
        pro = _esc(opt.get("pro", ""), 34)
        con = _esc(opt.get("con", ""), 34)
        cards.append(f"""
  <g transform="translate({x}, 42)">
    <rect x="0" y="0" width="510" height="376" rx="24" fill="#FFFFFF" stroke="{col}" stroke-width="3"/>
    <rect x="28" y="28" width="150" height="38" rx="19" fill="{col}"/>
    <text x="103" y="53" text-anchor="middle" font-family="system-ui, sans-serif" font-size="17" font-weight="900" fill="#FFFFFF">{label}</text>
    <text x="28" y="122" font-family="system-ui, sans-serif" font-size="30" font-weight="900" fill="#0F172A">{title}</text>
    <rect x="28" y="156" width="454" height="82" rx="14" fill="#ECFDF5" stroke="#6EE7B7" stroke-width="1.5"/>
    <text x="46" y="205" font-family="system-ui, sans-serif" font-size="20" font-weight="700" fill="#065F46">+ {pro}</text>
    <rect x="28" y="256" width="454" height="82" rx="14" fill="#FFF7ED" stroke="#FDBA74" stroke-width="1.5"/>
    <text x="46" y="305" font-family="system-ui, sans-serif" font-size="20" font-weight="700" fill="#9A3412">- {con}</text>
  </g>""")

    vs_badge = (
        f'<circle cx="595" cy="230" r="32" fill="#0F172A"/>'
        f'<text x="595" y="239" text-anchor="middle" font-family="system-ui, sans-serif" font-size="22" font-weight="900" fill="#FFFFFF">VS</text>'
    )
    svg_doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 460" width="1190" height="460">\n'
        '  <rect width="1190" height="460" rx="24" fill="#F8FAFC"/>\n'
        f"  {''.join(cards)}\n  {vs_badge}\n"
        "</svg>\n"
    )
    return _save_validated_svg(svg_doc, out_svg)
