#!/usr/bin/env python3
"""
Multilingual Visual Trigger & NER Extractor (MIT / Commercial-Safe).
Uses optional spaCy (nl_core_news_sm / en_core_web_sm) + multilingual keyword lexicons
to attach contextual icon badges [{label, category, icon}] to sentences in any content type.
"""

from __future__ import annotations

import re
from typing import Any

_NLP_CACHE: dict[str, Any] = {}

CATEGORY_LEXICON: dict[str, set[str]] = {
    "FOOD": {
        "koffie", "thee", "water", "melk", "brood", "broodje", "kaas", "ei", "appel",
        "stroopwafel", "ontbijt", "lunch", "coffee", "tea", "bread", "cheese", "food",
        "café", "pan", "queso", "agua", "desayuno", "comida",
    },
    "TRANSPORT": {
        "trein", "bus", "tram", "metro", "fiets", "auto", "station", "spoor",
        "ov-chipkaart", "kaartje", "schiphol", "train", "bike", "bicycle", "ticket",
        "tren", "bicicleta", "estación", "billete",
    },
    "HEALTH": {
        "huisarts", "dokter", "arts", "apotheek", "ziekenhuis", "koorts", "hoofdpijn",
        "doctor", "pharmacy", "hospital", "insurance", "health", "médico", "farmacia",
    },
    "TIME": {
        "vandaag", "morgen", "gisteren", "maandag", "dinsdag", "woensdag", "donderdag",
        "vrijdag", "zaterdag", "zondag", "uur", "minuut", "ochtend", "middag", "avond",
        "today", "tomorrow", "deadline", "days", "week", "hoy", "mañana", "hora",
    },
    "MONEY": {
        "euro", "cent", "prijs", "pinnen", "contant", "bonnetje", "kassa", "rekening",
        "bankpas", "geld", "iban", "bank", "tax", "budget", "price", "precio", "banco",
    },
    "ORG": {
        "ns", "albert heijn", "jumbo", "postnl", "gemeente", "digid", "belastingdienst",
        "ind", "bsn", "brp", "municipality", "government", "ayuntamiento",
    },
    "LOC": {
        "amsterdam", "rotterdam", "utrecht", "den haag", "eindhoven", "groningen",
        "nederland", "netherlands", "holland", "supermarkt", "bakker", "home", "city",
    },
    "TECH": {
        "api", "server", "cloud", "dns", "http", "ai", "llm", "model", "code", "data",
        "database", "network", "browser", "app", "software", "algorithm",
    },
}

ICON_MAP = {
    "LOC": "map-pin",
    "GPE": "map-pin",
    "ORG": "building",
    "PER": "user",
    "FOOD": "coffee",
    "TRANSPORT": "train",
    "HEALTH": "heart",
    "TIME": "clock",
    "MONEY": "coins",
    "TECH": "sparkles",
}


def _get_spacy_nlp(lang: str):
    if lang in _NLP_CACHE:
        return _NLP_CACHE[lang]
    candidates = {
        "nl": ("nl_core_news_lg", "nl_core_news_md", "nl_core_news_sm"),
        "en": ("en_core_web_sm",),
        "es": ("es_core_news_sm",),
    }.get(lang, ())
    try:
        import spacy  # type: ignore

        for model in candidates:
            try:
                _NLP_CACHE[lang] = spacy.load(model)
                return _NLP_CACHE[lang]
            except OSError:
                continue
    except ImportError:
        pass
    _NLP_CACHE[lang] = False
    return False


def extract_visual_triggers(text: str, lang: str = "nl", max_triggers: int = 3) -> list[dict[str, str]]:
    """Return deduplicated visual trigger badges [{label, category, icon}] for any text."""
    found: list[dict[str, str]] = []
    seen_categories: set[str] = set()
    lower = text.lower()
    tokens = set(re.findall(r"[a-zA-Záéíóúüñëïö\-]+", lower))

    for category, words in CATEGORY_LEXICON.items():
        if category in seen_categories:
            continue
        matched = next((w for w in words if (" " in w and w in lower) or (w in tokens)), None)
        if matched:
            seen_categories.add(category)
            found.append({
                "label": matched.title(),
                "category": category,
                "icon": ICON_MAP.get(category, "sparkles"),
            })
            if len(found) >= max_triggers:
                return found

    nlp = _get_spacy_nlp(lang)
    if nlp:
        doc = nlp(text)
        for ent in doc.ents:
            cat = ent.label_
            if cat in ICON_MAP and cat not in seen_categories:
                seen_categories.add(cat)
                found.append({
                    "label": ent.text,
                    "category": cat,
                    "icon": ICON_MAP[cat],
                })
                if len(found) >= max_triggers:
                    break

    return found
