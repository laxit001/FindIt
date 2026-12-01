"""Structured metadata feature extraction and similarity helpers."""

from __future__ import annotations
from datetime import date
from difflib import SequenceMatcher
import re

TOKEN_RE = re.compile(r"[a-z0-9]+")


def build_item_text(item: dict) -> str:
    """Combine item title and description into a clean semantic text string."""
    title = (item.get("title") or "").strip()
    description = (item.get("description") or "").strip()
    if title and description:
        return f"{title}. {description}"
    return title or description


def category_similarity(cat_a: str, cat_b: str) -> float:
    """Return 1.0 if categories match (case-insensitive), else 0.0."""
    if not cat_a or not cat_b:
        return 0.0
    return 1.0 if cat_a.strip().lower() == cat_b.strip().lower() else 0.0


def location_similarity(loc_a: str, loc_b: str) -> float:
    """Compute textual location proximity in [0.0, 1.0].

    Combines exact/substring containment, token Jaccard overlap, and
    fuzzy sequence matching.
    """
    a = (loc_a or "").strip().lower()
    b = (loc_b or "").strip().lower()
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if (len(a) >= 4 and a in b) or (len(b) >= 4 and b in a):
        return 0.85

    tokens_a = set(TOKEN_RE.findall(a))
    tokens_b = set(TOKEN_RE.findall(b))
    jaccard = (
        len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
        if (tokens_a or tokens_b)
        else 0.0
    )
    seq_ratio = SequenceMatcher(None, a, b).ratio()
    return max(0.0, min(1.0, 0.5 * jaccard + 0.5 * seq_ratio))


def date_similarity(
    date_a: str | date, date_b: str | date, max_days: int = 30
) -> tuple[float, int | None]:
    """Compute temporal proximity in [0.0, 1.0] and day difference."""
    try:
        parsed_a = (
            date_a if isinstance(date_a, date) else date.fromisoformat(str(date_a)[:10])
        )
        parsed_b = (
            date_b if isinstance(date_b, date) else date.fromisoformat(str(date_b)[:10])
        )
    except ValueError:
        return 0.0, None

    delta_days = abs((parsed_a - parsed_b).days)
    score = max(0.0, 1.0 - (delta_days / float(max_days)))
    return score, delta_days
