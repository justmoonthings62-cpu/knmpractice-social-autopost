#!/usr/bin/env python3
"""
Unified $0 SEO & External Traffic Kit Harvester.
Combines:
  - Parallel multi-region Google & YouTube Autocomplete
  - Optional Google Trends Daily RSS (geo=NL / US / etc.)
  - Automated External Traffic Kit (Reddit post, pinned comment, Shorts/Reels hook, community share)
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any


def fetch_autocomplete(query: str, *, youtube: bool = True, hl: str = "en", gl: str = "nl") -> list[str]:
    params = {
        "client": "youtube" if youtube else "firefox",
        "hl": hl,
        "gl": gl,
        "q": query,
    }
    if youtube:
        params["ds"] = "yt"
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read().decode("utf-8", errors="replace")

    if raw.startswith("window."):
        data = json.loads(raw[raw.find("(") + 1 : raw.rfind(")")])
        return [item[0] for item in data[1] if isinstance(item, list) and item]
    data = json.loads(raw)
    return [str(x) for x in data[1]] if len(data) > 1 else []


def fetch_daily_trending_rss(geo: str = "NL", limit: int = 8) -> list[dict[str, str]]:
    try:
        url = f"https://trends.google.com/trending/rss?geo={urllib.parse.quote(geo.upper())}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        items = []
        for item in root.findall("./channel/item")[:limit]:
            title = (item.findtext("title") or "").strip()
            if title:
                items.append({"topic": title})
        return items
    except Exception:
        return []


def harvest_seo(
    seeds: list[str],
    *,
    hl: str = "en",
    regions: list[str] | None = None,
    default_tags: list[str] | None = None,
    hashtags: list[str] | None = None,
    include_trends_rss: bool = False,
    max_tags: int = 18,
    offline: bool = False,
) -> dict[str, Any]:
    gl_list = regions or ["nl", "us"]
    yt_hits: list[str] = []
    gg_hits: list[str] = []
    both: list[str] = []
    seen_y, seen_g, seen_b = set(), set(), set()

    if not offline:
        pairs = [(q, gl) for q in seeds[:4] for gl in gl_list[:4]]

        def _fetch(pair: tuple[str, str]) -> tuple[list[str], list[str]]:
            q, gl = pair
            try:
                return (
                    fetch_autocomplete(q, youtube=True, hl=hl, gl=gl),
                    fetch_autocomplete(q, youtube=False, hl=hl, gl=gl),
                )
            except Exception:
                return [], []

        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(_fetch, p) for p in pairs]
            for fut in as_completed(futs):
                yt, gg = fut.result()
                gg_set = {x.lower() for x in gg}
                for item in yt:
                    low = item.lower()
                    if low in gg_set and low not in seen_b:
                        seen_b.add(low)
                        both.append(item)
                    if low not in seen_y:
                        seen_y.add(low)
                        yt_hits.append(item)
                for item in gg:
                    low = item.lower()
                    if low not in seen_g:
                        seen_g.add(low)
                        gg_hits.append(item)

    tags: list[str] = []
    seen_t: set[str] = set()
    for item in [*both, *yt_hits, *gg_hits, *(default_tags or [])]:
        low = item.lower()
        if low not in seen_t:
            seen_t.add(low)
            tags.append(item)

    trends = fetch_daily_trending_rss(gl_list[0]) if (include_trends_rss and not offline) else []

    return {
        "high_intent_both": both[:8],
        "youtube_top": yt_hits[:10],
        "tags": tags[:max_tags],
        "hashtags": hashtags or ["#InburgeringA2", "#KNMExam", "#LearnDutch"],
        "trending_topics": trends,
    }


def build_external_traffic_kit(
    *,
    ep_num: int,
    title: str,
    summary: str,
    bullet_points: list[str],
    lang: str = "en",
    website_url: str = "https://knmpractice.nl",
) -> dict[str, str]:
    """Generate ban-safe Reddit, pinned comment, Shorts/Reels hook, and community share copy."""
    bullets_md = "\n".join(f"- {b}" for b in bullet_points[:4])

    if lang.startswith("es"):
        return {
            "reddit_post": (
                f"Mini-guía práctica (Lección {ep_num:02d}) — {title}\n\n"
                f"{summary}\n\n{bullets_md}\n\n"
                f"Video completo paso a paso en YouTube: \"{title}\""
            ),
            "pinned_comment": (
                f"🎯 ¿Qué parte de la Lección {ep_num:02d} te resultó más útil? Escríbela abajo.\n"
                f"📚 Más recursos gratis en: {website_url}"
            ),
            "short_hook": f"Lo esencial de la Lección {ep_num:02d} en 30 segundos: {title}",
            "community_share": f"Nuevo video gratuito (EP{ep_num:02d}): {title}. ¡Míralo en YouTube!",
        }

    return {
        "reddit_post": (
            f"Quick visual guide (Episode {ep_num:02d}) — {title}\n\n"
            f"{summary}\n\n{bullets_md}\n\n"
            f"Full step-by-step video on YouTube: \"{title}\""
        ),
        "pinned_comment": (
            f"🎯 Which takeaway from Episode {ep_num:02d} helped you most? Drop it in the comments!\n"
            f"📚 Free guides & practice tools: {website_url}"
        ),
        "short_hook": f"Master {title} in 60 seconds — full breakdown now live on the channel!",
        "community_share": f"New free video (EP{ep_num:02d}): {title}. Watch the full walkthrough on YouTube!",
    }
