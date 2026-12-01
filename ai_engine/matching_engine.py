"""Multimodal weighted matching engine for FindIt."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from ai_engine.feature_extractor import (
    build_item_text,
    category_similarity,
    date_similarity,
    location_similarity,
)
from ai_engine.image_matcher import ImageMatcher
from ai_engine.text_matcher import TextMatcher


@dataclass(frozen=True)
class MatchWeights:
    """Configurable weights for multimodal match ranking."""

    text: float = 0.40
    image: float = 0.35
    category: float = 0.15
    location: float = 0.05
    date: float = 0.05


def _generate_explanation(
    *,
    text_score: float,
    image_score: float,
    has_both_images: bool,
    category_score: float,
    location_score: float,
    date_score: float,
    day_diff: int | None,
    lost_item: dict[str, Any],
    found_item: dict[str, Any],
) -> tuple[str, list[str]]:
    """Create a human-readable explanation and shared-attribute list."""
    reasons: list[str] = []
    shared: list[str] = []

    if text_score >= 0.70:
        reasons.append(f"Strong semantic text match ({text_score:.0%})")
    elif text_score >= 0.45:
        reasons.append(f"Moderate semantic text overlap ({text_score:.0%})")
    else:
        reasons.append(f"Low text overlap ({text_score:.0%})")

    if has_both_images:
        if image_score >= 0.75:
            reasons.append(f"High visual similarity ({image_score:.0%})")
            shared.append("Visually similar photos")
        elif image_score >= 0.55:
            reasons.append(f"Moderate visual similarity ({image_score:.0%})")
        else:
            reasons.append(f"Low visual similarity ({image_score:.0%})")
    else:
        reasons.append("No photo comparison (one or both reports lack an image)")

    if category_score >= 1.0:
        cat = lost_item.get("category", "")
        reasons.append(f"Same category ({cat})")
        shared.append(f"Category: {cat}")

    if location_score >= 0.60:
        reasons.append(
            f"Similar location ({lost_item.get('location')} vs {found_item.get('location')})"
        )
        shared.append("Location proximity")

    if day_diff is not None and date_score >= 0.70:
        label = "Same day" if day_diff == 0 else f"{day_diff} day(s) apart"
        reasons.append(f"Reported {label}")
        shared.append(f"Dates: {label}")

    return " • ".join(reasons), shared


class MatchingEngine:
    """Ranks candidate lost-found pairs using multimodal similarity."""

    def __init__(
        self,
        text_matcher: TextMatcher | None = None,
        image_matcher: ImageMatcher | None = None,
        weights: MatchWeights | None = None,
        use_images: bool = True,
    ) -> None:
        self.text_matcher = text_matcher or TextMatcher(method="sbert")
        self.image_matcher = image_matcher or (ImageMatcher() if use_images else None)
        self.weights = weights or MatchWeights()
        self.use_images = use_images

    def _compute_weighted_score(
        self,
        *,
        text_score: float,
        image_score: float,
        has_both_images: bool,
        category_score: float,
        location_score: float,
        date_score: float,
    ) -> float:
        """Compute weighted score, re-normalizing when photos are absent."""
        w = self.weights
        if has_both_images:
            raw = (
                w.text * text_score
                + w.image * image_score
                + w.category * category_score
                + w.location * location_score
                + w.date * date_score
            )
            total_w = w.text + w.image + w.category + w.location + w.date
        else:
            raw = (
                w.text * text_score
                + w.category * category_score
                + w.location * location_score
                + w.date * date_score
            )
            total_w = w.text + w.category + w.location + w.date

        if total_w <= 0:
            return 0.0
        return max(0.0, min(1.0, raw / total_w))

    def rank_matches(
        self,
        lost_items: list[dict[str, Any]],
        found_items: list[dict[str, Any]],
        *,
        min_score: float = 0.25,
        top_k: int = 25,
    ) -> list[dict[str, Any]]:
        """Compute and rank candidate matches between lost and found items."""
        if not lost_items or not found_items:
            return []

        lost_texts = [build_item_text(item) for item in lost_items]
        found_texts = [build_item_text(item) for item in found_items]
        text_sim_matrix = self.text_matcher.similarity_matrix(lost_texts, found_texts)

        image_cache: dict[str, Any] = {}
        if self.use_images and self.image_matcher is not None:
            for item in lost_items + found_items:
                img_path = item.get("image_path") or ""
                if img_path and img_path not in image_cache:
                    image_cache[img_path] = self.image_matcher.encode_image(img_path)

        candidates: list[dict[str, Any]] = []
        for i, lost_item in enumerate(lost_items):
            for j, found_item in enumerate(found_items):
                text_score = float(text_sim_matrix[i, j])

                has_both_images = False
                image_score = 0.0
                if self.use_images and self.image_matcher is not None:
                    emb_l = image_cache.get(lost_item.get("image_path") or "")
                    emb_f = image_cache.get(found_item.get("image_path") or "")
                    image_score, has_both_images = (
                        self.image_matcher.similarity_from_embeddings(emb_l, emb_f)
                    )

                cat_score = category_similarity(
                    lost_item.get("category", ""), found_item.get("category", "")
                )
                loc_score = location_similarity(
                    lost_item.get("location", ""), found_item.get("location", "")
                )
                dt_score, day_diff = date_similarity(
                    lost_item.get("event_date", ""), found_item.get("event_date", "")
                )

                final_score = self._compute_weighted_score(
                    text_score=text_score,
                    image_score=image_score,
                    has_both_images=has_both_images,
                    category_score=cat_score,
                    location_score=loc_score,
                    date_score=dt_score,
                )

                if final_score < min_score:
                    continue

                explanation, shared_attrs = _generate_explanation(
                    text_score=text_score,
                    image_score=image_score,
                    has_both_images=has_both_images,
                    category_score=cat_score,
                    location_score=loc_score,
                    date_score=dt_score,
                    day_diff=day_diff,
                    lost_item=lost_item,
                    found_item=found_item,
                )

                candidates.append(
                    {
                        "lost_item": lost_item,
                        "found_item": found_item,
                        "text_score": round(text_score, 4),
                        "image_score": round(image_score, 4),
                        "has_both_images": has_both_images,
                        "category_score": round(cat_score, 4),
                        "location_score": round(loc_score, 4),
                        "date_score": round(dt_score, 4),
                        "final_score": round(final_score, 4),
                        "explanation": explanation,
                        "shared_attributes": shared_attrs,
                    }
                )

        candidates.sort(key=lambda c: c["final_score"], reverse=True)
        return candidates[:top_k]
