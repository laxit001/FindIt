"""Unit tests for FindIt evaluation dataset and metrics."""

from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluation.dataset import build_evaluation_dataset
from evaluation.metrics import (
    compute_classification_metrics,
    compute_ranking_metrics,
)


class TestEvaluationMetrics(unittest.TestCase):
    """Test Precision@K, Recall@K, F1, FPR, and confusion matrix calculations."""

    def test_dataset_integrity(self) -> None:
        lost, found, gt = build_evaluation_dataset()
        self.assertEqual(len(lost), 10)
        self.assertEqual(len(found), 12)
        self.assertEqual(len(gt), 10)

    def test_ranking_and_classification_metrics(self) -> None:
        ranked = {
            1: [{"found_item": {"id": 101}}, {"found_item": {"id": 102}}],
            2: [{"found_item": {"id": 101}}, {"found_item": {"id": 102}}],
        }
        gt = {(1, 101), (2, 102)}
        ranking = compute_ranking_metrics(ranked, gt, k_values=(1, 2))
        self.assertEqual(ranking["precision_at_1"], 0.5)
        self.assertEqual(ranking["recall_at_1"], 0.5)
        self.assertEqual(ranking["recall_at_2"], 1.0)

        pair_scores = {
            (1, 101): 0.85,
            (1, 102): 0.60,
            (2, 101): 0.30,
            (2, 102): 0.75,
        }
        clf = compute_classification_metrics(pair_scores, gt, threshold=0.50)
        self.assertEqual(clf["confusion_matrix"], {"tp": 2, "fp": 1, "fn": 0, "tn": 1})
        self.assertAlmostEqual(clf["false_positive_rate"], 0.5)
        self.assertAlmostEqual(clf["f1_score"], 0.8)


if __name__ == "__main__":
    unittest.main()
