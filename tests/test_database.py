"""Unit tests for FindIt database layer and validators."""

from datetime import date, timedelta
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.models import init_db
from database.operations import (
    authenticate_user,
    create_contact_request,
    create_item,
    create_user,
    delete_user_item,
    get_dashboard_stats,
    get_item_by_id,
    list_contact_requests_for_user,
    list_items,
    list_user_items,
    update_contact_request_status,
    update_item_status,
    update_user_item,
    upsert_match,
)
from utils.validators import validate_item_report


class TestDatabaseAndValidators(unittest.TestCase):
    """Test SQLite CRUD, filtering, privacy, and input validation."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_findit.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_create_list_filter_and_privacy(self) -> None:
        lost_id = create_item(
            report_type="lost",
            title="Dark Blue Backpack",
            description="Misplaced my dark blue backpack near the cafeteria.",
            category="Bags & Luggage",
            location="Main Cafeteria",
            event_date="2026-11-28",
            contact_name="Aarav",
            contact_email="aarav@example.com",
            db_path=self.db_path,
        )
        found_id = create_item(
            report_type="found",
            title="Navy School Bag",
            description="Found a navy school bag outside the canteen.",
            category="Bags & Luggage",
            location="Canteen",
            event_date="2026-11-29",
            contact_name="Priya",
            contact_email="priya@example.com",
            db_path=self.db_path,
        )

        self.assertGreater(lost_id, 0)
        self.assertGreater(found_id, lost_id)

        public_items = list_items(db_path=self.db_path)
        self.assertEqual(len(public_items), 2)
        for item in public_items:
            self.assertNotIn("contact_email", item)
            self.assertNotIn("contact_phone", item)

        lost_only = list_items(report_type="lost", db_path=self.db_path)
        self.assertEqual(len(lost_only), 1)
        self.assertEqual(lost_only[0]["id"], lost_id)

        loc_filtered = list_items(location_query="canteen", db_path=self.db_path)
        self.assertEqual(len(loc_filtered), 1)
        self.assertEqual(loc_filtered[0]["id"], found_id)

        full_item = get_item_by_id(lost_id, db_path=self.db_path)
        self.assertIsNotNone(full_item)
        self.assertEqual(full_item["contact_email"], "aarav@example.com")

    def test_status_update_and_stats(self) -> None:
        item_id = create_item(
            report_type="lost",
            title="Silver Watch",
            description="Analog silver wrist watch with leather strap.",
            category="Jewelry & Watches",
            location="Library",
            event_date="2026-11-30",
            contact_name="Rohan",
            contact_email="rohan@example.com",
            db_path=self.db_path,
        )
        self.assertTrue(update_item_status(item_id, "returned", db_path=self.db_path))

        stats = get_dashboard_stats(db_path=self.db_path)
        self.assertEqual(stats["total_lost"], 1)
        self.assertEqual(stats["total_found"], 0)
        self.assertEqual(stats["returned_items"], 1)

    def test_validator_rejects_bad_inputs_and_accepts_good(self) -> None:
        bad_errors = validate_item_report(
            title="AB",
            description="short",
            category="InvalidCategory",
            location="",
            event_date=date.today() + timedelta(days=2),
            contact_name="A",
            contact_email="not-an-email",
        )
        self.assertGreaterEqual(len(bad_errors), 6)

        good_errors = validate_item_report(
            title="Black Wireless Earbuds",
            description="Lost matte black wireless earbuds charging case in lab 3.",
            category="Electronics",
            location="CS Lab 3",
            event_date=date.today(),
            contact_name="Neha Verma",
            contact_email="neha@university.edu",
            contact_phone="+91 98765 43210",
        )
        self.assertEqual(good_errors, [])

    def test_auth_report_management_and_contact_requests(self) -> None:
        u1 = create_user(
            full_name="Aarav Sharma",
            email="aarav@university.edu",
            password="securepass123",
            db_path=self.db_path,
        )
        u2 = create_user(
            full_name="Priya Nair",
            email="priya@university.edu",
            password="anotherpass456",
            db_path=self.db_path,
        )
        with self.assertRaises(ValueError):
            create_user(
                full_name="Dup",
                email="aarav@university.edu",
                password="password123",
                db_path=self.db_path,
            )

        self.assertIsNotNone(authenticate_user("aarav@university.edu", "securepass123", db_path=self.db_path))
        self.assertIsNone(authenticate_user("aarav@university.edu", "wrongpass", db_path=self.db_path))

        lost_id = create_item(
            report_type="lost",
            title="Blue Backpack",
            description="Blue backpack lost in canteen.",
            category="Bags & Luggage",
            location="Canteen",
            event_date="2026-11-30",
            contact_name="Aarav Sharma",
            contact_email="aarav@university.edu",
            user_id=u1,
            db_path=self.db_path,
        )
        found_id = create_item(
            report_type="found",
            title="Navy Bag",
            description="Found navy bag near canteen.",
            category="Bags & Luggage",
            location="Canteen",
            event_date="2026-11-30",
            contact_name="Priya Nair",
            contact_email="priya@university.edu",
            user_id=u2,
            db_path=self.db_path,
        )

        # Ownership enforcement
        self.assertFalse(
            update_user_item(
                item_id=lost_id,
                user_id=u2,
                title="Hijacked",
                description="Should not update",
                category="Bags & Luggage",
                location="Canteen",
                status="closed",
                db_path=self.db_path,
            )
        )
        self.assertTrue(
            update_user_item(
                item_id=lost_id,
                user_id=u1,
                title="Dark Blue Backpack",
                description="Updated description with keychain detail.",
                category="Bags & Luggage",
                location="Canteen",
                status="open",
                db_path=self.db_path,
            )
        )
        self.assertEqual(len(list_user_items(u1, db_path=self.db_path)), 1)

        match_id = upsert_match(
            lost_item_id=lost_id,
            found_item_id=found_id,
            text_score=0.82,
            image_score=0.0,
            category_score=1.0,
            location_score=1.0,
            date_score=1.0,
            final_score=0.88,
            explanation="High text and metadata match",
            db_path=self.db_path,
        )
        req_id = create_contact_request(
            match_id=match_id,
            requester_name="Aarav Sharma",
            requester_email="aarav@university.edu",
            message="It has a red astronomy keychain inside the front pocket.",
            db_path=self.db_path,
        )
        reqs_for_u2 = list_contact_requests_for_user(u2, db_path=self.db_path)
        self.assertEqual(len(reqs_for_u2), 1)
        self.assertEqual(reqs_for_u2[0]["request_id"], req_id)
        self.assertTrue(update_contact_request_status(req_id, "approved", db_path=self.db_path))

        self.assertTrue(delete_user_item(lost_id, u1, db_path=self.db_path))
        self.assertEqual(len(list_user_items(u1, db_path=self.db_path)), 0)


if __name__ == "__main__":
    unittest.main()
