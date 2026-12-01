"""Information retrieval and classification metrics for FindIt evaluation."""

from __future__ import annotations
from typing import Any


def compute_ranking_metrics(
    ranked_per_lost: dict[int, list[dict[str, Any]]],
    ground_truth: set[tuple[int, int]],
    k_values: tuple[int, ...] = (1, 3, 5),
) -> dict[str, float]:
    """Compute macro-averaged Precision@K and Recall@K across lost queries."""
    if not ranked_per_lost:
        return {}

    metrics: dict[str, float] = {}
    num_queries = len(ranked_per_lost)

    for k in k_values:
        p_sum = 0.0
        r_sum = 0.0
        for lost_id, candidates in ranked_per_lost.items():
            relevant_for_query = {f_id for (l_id, f_id) in ground_truth if l_id == lost_id}
            top_k_ids = [c["found_item"]["id"] for c in candidates[:k]]
            hits = sum(1 for fid in top_k_ids if fid in relevant_for_query)

            p_sum += hits / float(k)
            r_sum += (hits / float(len(relevant_for_query))) if relevant_for_query else 0.0

        metrics[f"precision_at_{k}"] = round(p_sum / num_queries, 4)
        metrics[f"recall_at_{k}"] = round(r_sum / num_queries, 4)

    return metrics


def compute_classification_metrics(
    pair_scores: dict[tuple[int, int], float],
    ground_truth: set[tuple[int, int]],
    threshold: float = 0.50,
) -> dict[str, Any]:
    """Compute TP, FP, FN, TN, Precision, Recall, F1, and False-Positive Rate."""
    tp = fp = fn = tn = 0

    for pair, score in pair_scores.items():
        predicted_pos = score >= threshold
        actual_pos = pair in ground_truth
        if predicted_pos and actual_pos:
            tp += 1
        elif predicted_pos and not actual_pos:
            fp += 1
        elif not predicted_pos and actual_pos:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        (2.0 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    return {
        "threshold": threshold,
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
    }
