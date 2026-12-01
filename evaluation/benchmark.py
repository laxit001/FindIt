"""Benchmark runner comparing TF-IDF, Sentence Transformer, and Multimodal FindIt."""

from __future__ import annotations
import json
from pathlib import Path
import sys
import time
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.image_matcher import ImageMatcher
from ai_engine.matching_engine import MatchWeights, MatchingEngine
from ai_engine.text_matcher import TextMatcher
from evaluation.dataset import build_evaluation_dataset
from evaluation.metrics import (
    compute_classification_metrics,
    compute_ranking_metrics,
)

RESULTS_JSON = Path(__file__).resolve().parent / "results.json"
RESULTS_MD = Path(__file__).resolve().parent / "results.md"


def _evaluate_engine(
    name: str,
    engine: MatchingEngine,
    lost_items: list[dict[str, Any]],
    found_items: list[dict[str, Any]],
    ground_truth: set[tuple[int, int]],
    threshold: float = 0.50,
) -> dict[str, Any]:
    """Run one experiment and collect ranking, classification, and latency metrics."""
    start = time.perf_counter()
    all_pairs = engine.rank_matches(
        lost_items,
        found_items,
        min_score=0.0,
        top_k=len(lost_items) * len(found_items),
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    ranked_per_lost: dict[int, list[dict[str, Any]]] = {item["id"]: [] for item in lost_items}
    pair_scores: dict[tuple[int, int], float] = {}

    for cand in all_pairs:
        l_id = cand["lost_item"]["id"]
        f_id = cand["found_item"]["id"]
        ranked_per_lost[l_id].append(cand)
        pair_scores[(l_id, f_id)] = cand["final_score"]

    for l_id in ranked_per_lost:
        ranked_per_lost[l_id].sort(key=lambda c: c["final_score"], reverse=True)

    ranking = compute_ranking_metrics(ranked_per_lost, ground_truth, k_values=(1, 3, 5))
    classification = compute_classification_metrics(
        pair_scores, ground_truth, threshold=threshold
    )

    return {
        "experiment": name,
        "num_lost": len(lost_items),
        "num_found": len(found_items),
        "num_pairs": len(all_pairs),
        "latency_ms": round(elapsed_ms, 2),
        **ranking,
        **classification,
    }


def run_all_experiments() -> list[dict[str, Any]]:
    """Execute Experiments 1, 2, and 3 and save actual measured results."""
    lost_items, found_items, ground_truth = build_evaluation_dataset()

    # Preload neural models so latency reflects inference rather than weight download
    sbert_matcher = TextMatcher(method="sbert")
    sbert_matcher._load_sbert()

    clip_matcher = ImageMatcher()
    clip_matcher._load_clip()

    text_only_weights = MatchWeights(
        text=1.0, image=0.0, category=0.0, location=0.0, date=0.0
    )
    multimodal_weights = MatchWeights(
        text=0.40, image=0.35, category=0.15, location=0.05, date=0.05
    )

    exp1 = _evaluate_engine(
        "Experiment 1: TF-IDF Text Matching",
        MatchingEngine(
            text_matcher=TextMatcher(method="tfidf"),
            weights=text_only_weights,
            use_images=False,
        ),
        lost_items,
        found_items,
        ground_truth,
        threshold=0.35,
    )

    exp2 = _evaluate_engine(
        "Experiment 2: Sentence Transformer (all-MiniLM-L6-v2)",
        MatchingEngine(
            text_matcher=sbert_matcher,
            weights=text_only_weights,
            use_images=False,
        ),
        lost_items,
        found_items,
        ground_truth,
        threshold=0.50,
    )

    exp3 = _evaluate_engine(
        "Experiment 3: Multimodal (SBERT + CLIP + Metadata)",
        MatchingEngine(
            text_matcher=sbert_matcher,
            image_matcher=clip_matcher,
            weights=multimodal_weights,
            use_images=True,
        ),
        lost_items,
        found_items,
        ground_truth,
        threshold=0.50,
    )

    results = [exp1, exp2, exp3]
    RESULTS_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    md_lines = [
        "# FindIt AI Evaluation Results (Measured)",
        "",
        f"Dataset: {len(lost_items)} lost items x {len(found_items)} found items = {len(lost_items) * len(found_items)} pairs ({len(ground_truth)} true matches).",
        "",
        "| Experiment | P@1 | R@1 | R@3 | F1 | FPR | TP/FP/FN/TN | Latency (ms) |",
        "|---|---:|---:|---:|---:|---:|---|---:|",
    ]
    for r in results:
        cm = r["confusion_matrix"]
        cm_str = f"{cm['tp']}/{cm['fp']}/{cm['fn']}/{cm['tn']}"
        md_lines.append(
            f"| {r['experiment']} | {r['precision_at_1']:.2f} | {r['recall_at_1']:.2f} | "
            f"{r['recall_at_3']:.2f} | {r['f1_score']:.2f} | {r['false_positive_rate']:.4f} | "
            f"{cm_str} | {r['latency_ms']:.1f} |"
        )
    RESULTS_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    all_results = run_all_experiments()
    print(RESULTS_MD.read_text(encoding="utf-8"))
