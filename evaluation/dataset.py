"""Labelled Lost & Found evaluation dataset with synthetic test images."""

from __future__ import annotations
from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw

EVAL_IMG_DIR = Path(__file__).resolve().parent / "sample_images"


def _create_synthetic_image(
    filename: str,
    bg_color: tuple[int, int, int],
    shape_color: tuple[int, int, int],
    shape: str,
    offset: int = 0,
) -> str:
    """Create a deterministic synthetic RGB image for visual similarity testing."""
    EVAL_IMG_DIR.mkdir(parents=True, exist_ok=True)
    path = EVAL_IMG_DIR / filename
    img = Image.new("RGB", (224, 224), bg_color)
    draw = ImageDraw.Draw(img)

    if shape == "rect":
        draw.rectangle(
            [45 + offset, 40 + offset, 175 + offset, 185 + offset],
            fill=shape_color,
            outline=(20, 20, 20),
            width=3,
        )
    elif shape == "circle":
        draw.ellipse(
            [50 + offset, 50 + offset, 174 + offset, 174 + offset],
            fill=shape_color,
            outline=(20, 20, 20),
            width=3,
        )
    elif shape == "band":
        draw.rectangle(
            [35 + offset, 85 + offset, 189 + offset, 135 + offset],
            fill=shape_color,
            outline=(20, 20, 20),
            width=3,
        )
    else:
        draw.polygon(
            [(112 + offset, 40), (45, 180), (180, 180)],
            fill=shape_color,
            outline=(20, 20, 20),
        )

    img.save(path, format="JPEG", quality=90)
    return str(path)


def build_evaluation_dataset() -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[tuple[int, int]]]:
    """Return (lost_items, found_items, ground_truth_pairs).

    Includes semantic paraphrases (zero/low keyword overlap) and hard negatives
    (same category or location, different item attributes) to stress-test models.
    """
    # Positive pair images (same object appearance, slightly varied lighting/angle)
    img_l1 = _create_synthetic_image("l1_blue_bag.jpg", (235, 240, 245), (25, 55, 130), "rect", 0)
    img_f1 = _create_synthetic_image("f1_navy_bag.jpg", (215, 220, 225), (30, 62, 140), "rect", 8)

    img_l2 = _create_synthetic_image("l2_black_wallet.jpg", (240, 235, 230), (30, 30, 35), "band", 0)
    img_f2 = _create_synthetic_image("f2_dark_wallet.jpg", (220, 215, 210), (40, 40, 45), "band", 6)

    img_l3 = _create_synthetic_image("l3_silver_watch.jpg", (245, 245, 245), (180, 185, 195), "circle", 0)
    img_f3 = _create_synthetic_image("f3_metal_watch.jpg", (225, 228, 232), (170, 175, 185), "circle", -6)

    img_l4 = _create_synthetic_image("l4_red_bottle.jpg", (240, 245, 240), (200, 35, 45), "rect", -4)
    img_f4 = _create_synthetic_image("f4_crimson_flask.jpg", (225, 230, 225), (190, 40, 50), "rect", 5)

    img_l5 = _create_synthetic_image("l5_green_umbrella.jpg", (245, 245, 235), (30, 130, 65), "tri", 0)
    img_f5 = _create_synthetic_image("f5_emerald_brolly.jpg", (225, 225, 215), (35, 140, 70), "tri", 5)

    # Hard negative images
    img_fn1 = _create_synthetic_image("fn1_red_bag.jpg", (235, 235, 235), (185, 30, 35), "rect", 0)
    img_fn2 = _create_synthetic_image("fn2_tan_wallet.jpg", (235, 235, 235), (175, 125, 70), "band", 0)

    lost_items = [
        {
            "id": 1,
            "title": "Dark Blue Backpack",
            "description": "I misplaced my dark blue backpack near the cafeteria.",
            "category": "Bags & Luggage",
            "location": "Main Cafeteria",
            "event_date": "2026-11-28",
            "image_path": img_l1,
        },
        {
            "id": 2,
            "title": "Black Leather Wallet",
            "description": "Lost a slim black leather bi-fold billfold containing campus ID.",
            "category": "Wallets & IDs",
            "location": "Central Library",
            "event_date": "2026-11-27",
            "image_path": img_l2,
        },
        {
            "id": 3,
            "title": "Silver Analog Wristwatch",
            "description": "Dropped my stainless steel timepiece outside the auditorium.",
            "category": "Jewelry & Watches",
            "location": "Main Auditorium",
            "event_date": "2026-11-26",
            "image_path": img_l3,
        },
        {
            "id": 4,
            "title": "Red Insulated Water Bottle",
            "description": "Left a crimson metallic drinking flask on the gym bench.",
            "category": "Sports & Gear",
            "location": "Sports Complex",
            "event_date": "2026-11-25",
            "image_path": img_l4,
        },
        {
            "id": 5,
            "title": "Compact Green Umbrella",
            "description": "Forgot my foldable emerald rain shelter near the bus stop.",
            "category": "Other",
            "location": "North Gate Bus Stop",
            "event_date": "2026-11-24",
            "image_path": img_l5,
        },
        {
            "id": 6,
            "title": "Wireless Earbuds Charging Case",
            "description": "Missing white Bluetooth earphones pod from Computer Lab 2.",
            "category": "Electronics",
            "location": "CS Lab 2",
            "event_date": "2026-11-28",
            "image_path": "",
        },
        {
            "id": 7,
            "title": "Hostel Room Keychain",
            "description": "Lost brass door keys with a yellow smiley tag at the parking lot.",
            "category": "Keys",
            "location": "Student Parking",
            "event_date": "2026-11-27",
            "image_path": "",
        },
        {
            "id": 8,
            "title": "Data Structures Textbook",
            "description": "Left my hardcover algorithms reference book on the reading table.",
            "category": "Books & Stationery",
            "location": "Central Library",
            "event_date": "2026-11-23",
            "image_path": "",
        },
        {
            "id": 9,
            "title": "Grey Zip-Up Hoodie",
            "description": "Misplaced a charcoal cotton sweatshirt in Lecture Hall B.",
            "category": "Clothing & Accessories",
            "location": "Lecture Hall B",
            "event_date": "2026-11-22",
            "image_path": "",
        },
        {
            "id": 10,
            "title": "Scientific Calculator",
            "description": "Left my Casio FX-991ES graphing math device after the exam.",
            "category": "Electronics",
            "location": "Exam Hall 1",
            "event_date": "2026-11-21",
            "image_path": "",
        },
    ]

    found_items = [
        {
            "id": 101,
            "title": "Navy School Bag",
            "description": "A navy school bag was discovered outside the canteen.",
            "category": "Bags & Luggage",
            "location": "Canteen",
            "event_date": "2026-11-29",
            "image_path": img_f1,
        },
        {
            "id": 102,
            "title": "Dark Pocket Purse",
            "description": "Found a dark leather cardholder with university ID inside.",
            "category": "Wallets & IDs",
            "location": "Library Desk",
            "event_date": "2026-11-28",
            "image_path": img_f2,
        },
        {
            "id": 103,
            "title": "Metallic Wrist Watch",
            "description": "Picked up a silver analog watch on the auditorium steps.",
            "category": "Jewelry & Watches",
            "location": "Auditorium Entrance",
            "event_date": "2026-11-26",
            "image_path": img_f3,
        },
        {
            "id": 104,
            "title": "Red Thermo Flask",
            "description": "Found a red steel hydration bottle near the basketball court.",
            "category": "Sports & Gear",
            "location": "Sports Complex",
            "event_date": "2026-11-25",
            "image_path": img_f4,
        },
        {
            "id": 105,
            "title": "Foldable Green Parasol",
            "description": "Green rain umbrella left behind at the north bus stand.",
            "category": "Other",
            "location": "North Bus Stand",
            "event_date": "2026-11-24",
            "image_path": img_f5,
        },
        {
            "id": 106,
            "title": "White TWS Audio Pod",
            "description": "Found white wireless earbuds case under a monitor in Lab 2.",
            "category": "Electronics",
            "location": "Computer Lab 2",
            "event_date": "2026-11-28",
            "image_path": "",
        },
        {
            "id": 107,
            "title": "Room Keys with Yellow Charm",
            "description": "Set of two metal keys attached to a yellow smiley fob.",
            "category": "Keys",
            "location": "Parking Area",
            "event_date": "2026-11-27",
            "image_path": "",
        },
        {
            "id": 108,
            "title": "Algorithms Course Book",
            "description": "Found a thick computer science algorithms book in the reading room.",
            "category": "Books & Stationery",
            "location": "Library Reading Room",
            "event_date": "2026-11-24",
            "image_path": "",
        },
        {
            "id": 109,
            "title": "Charcoal Pullover Jacket",
            "description": "Grey hooded sweatshirt left on the back row of Hall B.",
            "category": "Clothing & Accessories",
            "location": "Lecture Hall B",
            "event_date": "2026-11-22",
            "image_path": "",
        },
        {
            "id": 110,
            "title": "Casio Engineering Calculator",
            "description": "Found a grey scientific calculator on desk 14 after midterms.",
            "category": "Electronics",
            "location": "Exam Hall 1",
            "event_date": "2026-11-21",
            "image_path": "",
        },
        # Hard negatives
        {
            "id": 111,
            "title": "Bright Red Backpack",
            "description": "Red canvas rucksack found near the cafeteria.",
            "category": "Bags & Luggage",
            "location": "Main Cafeteria",
            "event_date": "2026-11-28",
            "image_path": img_fn1,
        },
        {
            "id": 112,
            "title": "Tan Leather Wallet",
            "description": "Brown leather wallet found in the central library.",
            "category": "Wallets & IDs",
            "location": "Central Library",
            "event_date": "2026-11-27",
            "image_path": img_fn2,
        },
    ]

    ground_truth = {
        (1, 101),
        (2, 102),
        (3, 103),
        (4, 104),
        (5, 105),
        (6, 106),
        (7, 107),
        (8, 108),
        (9, 109),
        (10, 110),
    }
    return lost_items, found_items, ground_truth
