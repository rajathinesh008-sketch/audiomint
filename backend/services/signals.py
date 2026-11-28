"""Shared distress-language signals used by context and risk services."""

from __future__ import annotations

import re
from typing import Any

DISTRESS_KEYWORDS: list[tuple[str, int, str]] = [
    ("can't breathe", 30, "Medical"),
    ("cannot breathe", 30, "Medical"),
    ("not breathing", 30, "Medical"),
    ("heart attack", 30, "Medical"),
    ("unconscious", 26, "Medical"),
    ("overdose", 26, "Medical"),
    ("chest pain", 24, "Medical"),
    ("severe bleeding", 24, "Medical"),
    ("bleeding", 16, "Medical"),
    ("call an ambulance", 25, "Medical"),
    ("call 911", 25, "Medical"),
    ("save me", 24, "Police"),
    ("i'm trapped", 28, "Fire/Rescue"),
    ("im trapped", 28, "Fire/Rescue"),
    ("please help", 20, "General"),
    ("help me", 16, "General"),
    ("help", 8, "General"),
    ("emergency", 12, "General"),
    ("fire", 12, "Fire/Rescue"),
    ("smoke", 14, "Fire/Rescue"),
    ("gun", 18, "Police"),
    ("knife", 16, "Police"),
    ("weapon", 16, "Police"),
    ("attack", 10, "Police"),
    ("accident", 14, "General"),
    ("danger", 10, "General"),
    ("hurry", 8, "General"),
    ("suicide", 28, "Medical"),
    ("scream", 8, "General"),
    ("stop", 6, "General"),
    ("pain", 5, "Medical"),
    ("fall", 8, "Medical"),
]


def find_keywords(text: str) -> list[dict[str, Any]]:
    """Return distinct distress cues found in a transcript."""

    if not text:
        return []
    lowered = text.lower()
    found: list[dict[str, Any]] = []
    for keyword, weight, category in DISTRESS_KEYWORDS:
        if " " in keyword:
            count = lowered.count(keyword)
        else:
            count = len(re.findall(rf"\b{re.escape(keyword)}\b", lowered))
        if count:
            found.append(
                {
                    "keyword": keyword,
                    "count": count,
                    "weight": weight,
                    "category": category,
                }
            )
    found.sort(key=lambda item: (-item["weight"], item["keyword"]))
    return found
