#!/usr/bin/env python3
"""
Live 30-Day Community Research & Topic Discovery Engine ($0, zero API keys, MIT-clean).
Inspired by last30days-skill's multi-platform engagement-scored research approach:
  - Queries free public APIs in parallel:
      1. Reddit public JSON search (last 30 days, top upvoted discussions)
      2. Hacker News Algolia public API (last 30 days, points & comments)
      3. GitHub public repository search (live star counts & active repos)
      4. YouTube & Google Autocomplete (live viewer search intent)
  - Scores items by engagement x recency
  - Outputs a synthesized, commercial-safe research brief (never copies verbatim posts)
  - Supports --discover-topics to auto-generate a ready-to-run series/<niche>.json
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from .config import SERIES_DIR
from .seo import fetch_autocomplete

USER_AGENT = "JMTContentGenerator/2.0 (Educational Research; +https://knmpractice.nl)"


def _http_json(url: str, timeout: int = 10) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _fetch_reddit(query: str, subreddits: list[str] | None = None, limit: int = 10) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    targets = subreddits or [None]
    for sub in targets[:3]:
        q_enc = urllib.parse.quote(query)
        if sub:
            url = f"https://www.reddit.com/r/{urllib.parse.quote(sub)}/search.json?q={q_enc}&restrict_sr=1&t=month&sort=top&limit={limit}"
        else:
            url = f"https://www.reddit.com/search.json?q={q_enc}&t=month&sort=top&limit={limit}"
        try:
            data = _http_json(url)
            for child in (data.get("data") or {}).get("children") or []:
                post = child.get("data") or {}
                title = (post.get("title") or "").strip()
                if not title:
                    continue
                ups = int(post.get("ups") or 0)
                comments = int(post.get("num_comments") or 0)
                created = float(post.get("created_utc") or time.time())
                items.append({
                    "source": f"reddit/r/{post.get('subreddit', 'all')}",
                    "title": title,
                    "engagement": ups + comments * 2,
                    "upvotes": ups,
                    "comments": comments,
                    "createdUtc": created,
                    "url": f"https://reddit.com{post.get('permalink', '')}",
                })
        except Exception:
            continue
    return items


def _fetch_hackernews(query: str, limit: int = 8) -> list[dict[str, Any]]:
    cutoff = int(time.time()) - 30 * 86400
    params = urllib.parse.urlencode({
        "query": query,
        "tags": "story",
        "numericFilters": f"created_at_i>{cutoff}",
        "hitsPerPage": limit,
    })
    url = f"https://hn.algolia.com/api/v1/search?{params}"
    items: list[dict[str, Any]] = []
    try:
        data = _http_json(url)
        for hit in data.get("hits") or []:
            title = (hit.get("title") or "").strip()
            if not title:
                continue
            pts = int(hit.get("points") or 0)
            comments = int(hit.get("num_comments") or 0)
            items.append({
                "source": "hackernews",
                "title": title,
                "engagement": pts + comments * 2,
                "upvotes": pts,
                "comments": comments,
                "createdUtc": float(hit.get("created_at_i") or time.time()),
                "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
            })
    except Exception:
        pass
    return items


def _fetch_github(query: str, limit: int = 5) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": limit})
    url = f"https://api.github.com/search/repositories?{params}"
    items: list[dict[str, Any]] = []
    try:
        data = _http_json(url)
        for repo in data.get("items") or []:
            full_name = repo.get("full_name", "")
            desc = (repo.get("description") or "").strip()
            stars = int(repo.get("stargazers_count") or 0)
            lic = (repo.get("license") or {}).get("spdx_id") or "Unknown"
            items.append({
                "source": "github",
                "title": f"{full_name}: {desc}" if desc else full_name,
                "engagement": int(math.log1p(stars) * 40),
                "upvotes": stars,
                "comments": int(repo.get("open_issues_count") or 0),
                "license": lic,
                "createdUtc": time.time(),
                "url": repo.get("html_url", ""),
            })
    except Exception:
        pass
    return items


def _fetch_yt_questions(query: str, hl: str = "en") -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for prefix in ("", "how to ", "why "):
        try:
            hits = fetch_autocomplete(f"{prefix}{query}".strip(), youtube=True, hl=hl)
            for idx, h in enumerate(hits[:5]):
                items.append({
                    "source": "youtube_autocomplete",
                    "title": h,
                    "engagement": max(10, 60 - idx * 8),
                    "upvotes": 0,
                    "comments": 0,
                    "createdUtc": time.time(),
                    "url": "",
                })
        except Exception:
            continue
    return items


def score_signal(item: dict[str, Any], now: float) -> float:
    """Rank signals by log-scaled engagement x recency decay over the last 30 days."""
    age_days = max(0.0, (now - float(item.get("createdUtc") or now)) / 86400.0)
    recency_weight = max(0.35, 1.0 - (age_days / 45.0))
    eng = max(1, int(item.get("engagement") or 1))
    return round(math.log1p(eng) * 20.0 * recency_weight, 2)


def _normalize_search_query(raw_topic: str) -> str:
    """Distill long episode titles into crisp 4-5 word search queries for public APIs."""
    no_parens = re.sub(r"\([^)]*\)", " ", raw_topic)
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿ0-9]+", no_parens) if len(w) > 2]
    return " ".join(words[:5]) if words else raw_topic[:40]


def research_last_30_days(
    topic: str,
    *,
    subreddits: list[str] | None = None,
    hl: str = "en",
    max_items: int = 15,
) -> dict[str, Any]:
    """Run parallel 30-day community research across Reddit, HN, GitHub, and YouTube."""
    now = time.time()
    search_q = _normalize_search_query(topic)
    all_items: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(_fetch_reddit, search_q, subreddits),
            pool.submit(_fetch_hackernews, search_q),
            pool.submit(_fetch_github, search_q),
            pool.submit(_fetch_yt_questions, search_q, hl),
        ]
        for fut in as_completed(futures):
            try:
                all_items.extend(fut.result())
            except Exception:
                continue

    # Deduplicate by normalized title and score
    dedup: dict[str, dict[str, Any]] = {}
    for item in all_items:
        key = re.sub(r"[^a-z0-9]+", " ", item["title"].lower()).strip()
        if not key:
            continue
        item["score"] = score_signal(item, now)
        if key not in dedup or item["score"] > dedup[key]["score"]:
            dedup[key] = item

    ranked = sorted(dedup.values(), key=lambda x: x["score"], reverse=True)[:max_items]
    sources_used = sorted({x["source"] for x in ranked})

    return {
        "topic": topic,
        "windowDays": 30,
        "signalCount": len(ranked),
        "sources": sources_used,
        "signals": ranked,
    }


def format_research_brief(research: dict[str, Any]) -> str:
    """Format ranked 30-day signals into a clean, commercial-safe LLM grounding brief."""
    signals = research.get("signals") or []
    if not signals:
        return ""

    lines = [
        f"LIVE 30-DAY COMMUNITY SIGNALS for '{research['topic']}' ({len(signals)} ranked signals across {', '.join(research['sources'])}):",
        "IMPORTANT COMMERCIAL-SAFE RULE: Use these signals ONLY to understand what real people are asking and debating this month. "
        "Synthesize and paraphrase into 100% original educational explanations—never copy titles or posts verbatim.",
        "",
    ]
    for i, s in enumerate(signals[:12], start=1):
        meta = f"[{s['source']} | score={s['score']}"
        if s.get("upvotes"):
            meta += f" | upvotes/stars={s['upvotes']}"
        meta += "]"
        lines.append(f"{i}. {s['title']} {meta}")
    return "\n".join(lines)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:56] or "topic"


def discover_topics_for_niche(
    niche: str,
    *,
    template: str = "explainer",
    subreddits: list[str] | None = None,
    hl: str = "en",
    count: int = 10,
    save_series: bool = False,
) -> tuple[list[dict[str, Any]], Path | None]:
    """Discover top high-demand episode topics from the last 30 days and optionally save a series JSON."""
    res = research_last_30_days(niche, subreddits=subreddits, hl=hl, max_items=max(20, count * 2))
    episodes: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()

    for sig in res["signals"]:
        raw_title = sig["title"].strip()
        if len(raw_title) < 8:
            continue
        clean_title = raw_title[:92].rstrip(" .:-")
        slug = _slugify(clean_title)
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        ep_num = len(episodes) + 1
        episodes.append({
            "episodeNumber": ep_num,
            "slug": slug,
            "moduleName": f"Trending · {niche.title()}",
            "title": clean_title,
            "focus": f"Address community interest from {sig['source']} (30-day score {sig['score']})",
            "signalSource": sig["source"],
            "signalScore": sig["score"],
        })
        if len(episodes) >= count:
            break

    saved_path: Path | None = None
    if save_series and episodes:
        series_id = f"trending_{_slugify(niche)[:24]}"
        series_cfg = {
            "seriesId": series_id,
            "filePrefix": _slugify(niche)[:16].title().replace("_", ""),
            "title": f"{niche.title()} — Last 30 Days Series",
            "template": template,
            "styleProfile": "no_slop_concise",
            "sourceLang": hl,
            "sourceLanguageName": "Spanish" if hl == "es" else "English",
            "theme": "dark" if template == "explainer" else "light",
            "sfxProfile": "editorial",
            "websiteUrl": "https://knmpractice.nl",
            "voices": {
                "source": "es-MX-DaliaNeural" if hl == "es" else "en-US-AvaMultilingualNeural",
                "sourceLocale": "es-MX" if hl == "es" else "en-US",
            },
            "seo": {
                "hl": hl,
                "regions": ["nl", "us"],
                "seedQueries": [niche],
                "defaultTags": [niche, "explained", "last 30 days"],
                "hashtags": [f"#{_slugify(niche).replace('_', '')}", "#VisualExplainer"],
                "includeTrendsRss": True,
            },
            "episodes": episodes,
        }
        SERIES_DIR.mkdir(parents=True, exist_ok=True)
        saved_path = SERIES_DIR / f"{series_id}.json"
        saved_path.write_text(json.dumps(series_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    return episodes, saved_path
