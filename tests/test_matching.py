"""Unit tests for FindIt AI matching engine and feature extractors."""

from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.feature_extractor import (
    category_similarity,
    date_similarity,
    location_similarity,
)
from ai_engine.matching_engine import MatchWeights, MatchingEngine
from ai_engine.text_matcher import TextMatcher


class TestMatchingEngine(unittest.TestCase):
    """Test feature extractors, missing-image handling, and ranking."""

    def test_metadata_similarities(self) -> None:
        self.assertEqual(category_similarity("Bags & Luggage", "bags & luggage"), 1.0)
        self.assertEqual(category_similarity("Electronics", "Keys"), 0.0)

        self.assertEqual(location_similarity("Main Library", "Main Library"), 1.0)
        self.assertGreater(location_similarity("Cafeteria", "Main Cafeteria"), 0.7)
        self.assertLess(location_similarity("Hostel A", "Sports Complex"), 0.5)

        same_day, diff0 = date_similarity("2026-11-30", "2026-11-30")
        self.assertEqual(same_day, 1.0)
        self.assertEqual(diff0, 0)

        far_apart, diff40 = date_similarity("2026-10-01", "2026-11-10")
        self.assertEqual(far_apart, 0.0)
        self.assertEqual(diff40, 40)

    def test_tfidf_ranking_and_missing_image_renormalization(self) -> None:
        lost = [
            {
                "id": 1,
                "title": "Black Leather Wallet",
                "description": "Lost my black leather wallet with student ID near library.",
                "category": "Wallets & IDs",
                "location": "Central Library",
                "event_date": "2026-11-29",
                "image_path": "",
            }
        ]
        found = [
            {
                "id": 2,
                "title": "Leather Wallet Found",
                "description": "Black leather wallet with ID card found at Central Library.",
                "category": "Wallets & IDs",
                "location": "Central Library",
                "event_date": "2026-11-30",
                "image_path": "",
            },
            {
                "id": 3,
                "title": "Red Water Bottle",
                "description": "Found a stainless steel red water bottle in gym.",
                "category": "Sports & Gear",
                "location": "Gymnasium",
                "event_date": "2026-11-10",
                "image_path": "",
            },
        ]

        engine = MatchingEngine(
            text_matcher=TextMatcher(method="tfidf"),
            weights=MatchWeights(),
            use_images=False,
        )
        results = engine.rank_matches(lost, found, min_score=0.10)
        self.assertGreaterEqual(len(results), 1)
        top = results[0]
        self.assertEqual(top["found_item"]["id"], 2)
        self.assertFalse(top["has_both_images"])
        self.assertGreater(top["final_score"], 0.60)
        self.assertIn("Same category", top["explanation"])


if __name__ == "__main__":
    unittest.main()
