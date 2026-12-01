"""CRUD and query operations for FindIt items, matches, and dashboard stats."""

from pathlib import Path
import sqlite3
from typing import Any
from database.connection import db_session
from database.models import ITEM_STATUSES, ITEM_TYPES
from utils.auth import hash_password, verify_password


def create_item(
    *,
    report_type: str,
    title: str,
    description: str,
    category: str,
    location: str,
    event_date: str,
    contact_name: str,
    contact_email: str,
    contact_phone: str = "",
    image_path: str = "",
    user_id: int | None = None,
    db_path: Path | str | None = None,
) -> int:
    """Insert a new lost or found item report and return its ID."""
    if report_type not in ITEM_TYPES:
        raise ValueError(f"Invalid report_type: {report_type}")

    query = """
        INSERT INTO items (
            user_id, report_type, title, description, category,
            location, event_date, image_path, contact_name,
            contact_email, contact_phone, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
    """
    with db_session(db_path) as conn:
        cursor = conn.execute(
            query,
            (
                user_id,
                report_type,
                title.strip(),
                description.strip(),
                category.strip(),
                location.strip(),
                event_date.strip(),
                image_path.strip(),
                contact_name.strip(),
                contact_email.strip(),
                contact_phone.strip(),
            ),
        )
        return int(cursor.lastrowid)


def get_item_by_id(item_id: int, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Fetch a single item report by ID."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return dict(row) if row else None


def list_items(
    *,
    report_type: str | None = None,
    category: str | None = None,
    location_query: str | None = None,
    status: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search_query: str | None = None,
    limit: int = 100,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Query item reports with optional filters, ordered newest first."""
    clauses: list[str] = []
    params: list[Any] = []

    if report_type and report_type in ITEM_TYPES:
        clauses.append("report_type = ?")
        params.append(report_type)

    if category and category != "All":
        clauses.append("category = ?")
        params.append(category)

    if status and status != "All":
        clauses.append("status = ?")
        params.append(status)

    if location_query and location_query.strip():
        clauses.append("LOWER(location) LIKE ?")
        params.append(f"%{location_query.strip().lower()}%")

    if date_from:
        clauses.append("event_date >= ?")
        params.append(date_from)

    if date_to:
        clauses.append("event_date <= ?")
        params.append(date_to)

    if search_query and search_query.strip():
        q = f"%{search_query.strip().lower()}%"
        clauses.append("(LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(location) LIKE ?)")
        params.extend([q, q, q])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT id, user_id, report_type, title, description, category,
               location, event_date, image_path, status, created_at, updated_at
        FROM items
        {where_sql}
        ORDER BY datetime(created_at) DESC, id DESC
        LIMIT ?
    """
    params.append(limit)

    with db_session(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def update_item_status(
    item_id: int, status: str, db_path: Path | str | None = None
) -> bool:
    """Update the status of an item report."""
    if status not in ITEM_STATUSES:
        raise ValueError(f"Invalid status: {status}")

    with db_session(db_path) as conn:
        cursor = conn.execute(
            "UPDATE items SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status, item_id),
        )
        return cursor.rowcount > 0


def get_dashboard_stats(db_path: Path | str | None = None) -> dict[str, int]:
    """Return aggregate counts for the user dashboard."""
    with db_session(db_path) as conn:
        lost_count = conn.execute(
            "SELECT COUNT(*) FROM items WHERE report_type = 'lost'"
        ).fetchone()[0]
        found_count = conn.execute(
            "SELECT COUNT(*) FROM items WHERE report_type = 'found'"
        ).fetchone()[0]
        returned_count = conn.execute(
            "SELECT COUNT(*) FROM items WHERE status = 'returned'"
        ).fetchone()[0]
        matches_count = conn.execute(
            "SELECT COUNT(*) FROM matches WHERE status != 'rejected'"
        ).fetchone()[0]
        open_count = conn.execute(
            "SELECT COUNT(*) FROM items WHERE status = 'open'"
        ).fetchone()[0]

    return {
        "total_lost": int(lost_count),
        "total_found": int(found_count),
        "potential_matches": int(matches_count),
        "returned_items": int(returned_count),
        "open_reports": int(open_count),
    }


def get_recent_items(limit: int = 6, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return the most recently submitted public item summaries."""
    return list_items(limit=limit, db_path=db_path)


def get_category_breakdown(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return item counts grouped by category and report type."""
    sql = """
        SELECT category,
               SUM(CASE WHEN report_type = 'lost' THEN 1 ELSE 0 END) AS lost_count,
               SUM(CASE WHEN report_type = 'found' THEN 1 ELSE 0 END) AS found_count
        FROM items
        GROUP BY category
        ORDER BY (lost_count + found_count) DESC
    """
    with db_session(db_path) as conn:
        rows = conn.execute(sql).fetchall()
        return [dict(row) for row in rows]


def upsert_match(
    *,
    lost_item_id: int,
    found_item_id: int,
    text_score: float,
    image_score: float,
    category_score: float,
    location_score: float,
    date_score: float,
    final_score: float,
    explanation: str,
    db_path: Path | str | None = None,
) -> int:
    """Insert or update a candidate match pair, preserving manual review status."""
    sql = """
        INSERT INTO matches (
            lost_item_id, found_item_id, text_score, image_score,
            category_score, location_score, date_score, final_score, explanation
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(lost_item_id, found_item_id) DO UPDATE SET
            text_score = excluded.text_score,
            image_score = excluded.image_score,
            category_score = excluded.category_score,
            location_score = excluded.location_score,
            date_score = excluded.date_score,
            final_score = excluded.final_score,
            explanation = excluded.explanation
    """
    with db_session(db_path) as conn:
        conn.execute(
            sql,
            (
                lost_item_id,
                found_item_id,
                text_score,
                image_score,
                category_score,
                location_score,
                date_score,
                final_score,
                explanation,
            ),
        )
        row = conn.execute(
            "SELECT id FROM matches WHERE lost_item_id = ? AND found_item_id = ?",
            (lost_item_id, found_item_id),
        ).fetchone()
        return int(row["id"])


def list_matches_with_items(
    status: str | None = None, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Return candidate matches joined with public lost and found item details."""
    where_sql = "WHERE m.status = ?" if status and status != "All" else ""
    params: list[Any] = [status] if status and status != "All" else []

    sql = f"""
        SELECT
            m.id AS match_id,
            m.text_score,
            m.image_score,
            m.category_score,
            m.location_score,
            m.date_score,
            m.final_score,
            m.explanation,
            m.status AS match_status,
            m.created_at AS match_created_at,
            l.id AS lost_id,
            l.title AS lost_title,
            l.description AS lost_description,
            l.category AS lost_category,
            l.location AS lost_location,
            l.event_date AS lost_date,
            l.image_path AS lost_image_path,
            l.status AS lost_status,
            f.id AS found_id,
            f.title AS found_title,
            f.description AS found_description,
            f.category AS found_category,
            f.location AS found_location,
            f.event_date AS found_date,
            f.image_path AS found_image_path,
            f.status AS found_status
        FROM matches m
        JOIN items l ON m.lost_item_id = l.id
        JOIN items f ON m.found_item_id = f.id
        {where_sql}
        ORDER BY m.final_score DESC, m.id DESC
    """
    with db_session(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def update_match_status(
    match_id: int, status: str, db_path: Path | str | None = None
) -> bool:
    """Update match review status ('pending', 'confirmed', 'rejected')."""
    if status not in ("pending", "confirmed", "rejected"):
        raise ValueError(f"Invalid match status: {status}")

    with db_session(db_path) as conn:
        cursor = conn.execute(
            "UPDATE matches SET status = ? WHERE id = ?",
            (status, match_id),
        )
        if cursor.rowcount == 0:
            return False
        if status == "confirmed":
            row = conn.execute(
                "SELECT lost_item_id, found_item_id FROM matches WHERE id = ?",
                (match_id,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE items SET status = 'matched', updated_at = datetime('now') WHERE id IN (?, ?)",
                    (row["lost_item_id"], row["found_item_id"]),
                )
        return True


def create_user(
    *,
    full_name: str,
    email: str,
    password: str,
    phone: str = "",
    db_path: Path | str | None = None,
) -> int:
    """Register a new user account and return its user ID."""
    clean_email = email.strip().lower()
    pw_hash = hash_password(password)
    try:
        with db_session(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (full_name, email, password_hash, phone)
                VALUES (?, ?, ?, ?)
                """,
                (full_name.strip(), clean_email, pw_hash, phone.strip()),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ValueError("An account with this email already exists.") from exc


def authenticate_user(
    email: str, password: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Verify credentials and return public user profile dict, or None."""
    clean_email = email.strip().lower()
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash, phone, created_at FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()
    if row is None or not verify_password(password, row["password_hash"]):
        return None
    return {
        "id": int(row["id"]),
        "full_name": row["full_name"],
        "email": row["email"],
        "phone": row["phone"],
        "created_at": row["created_at"],
    }


def list_user_items(
    user_id: int, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Return all reports created by a specific user."""
    sql = """
        SELECT id, user_id, report_type, title, description, category,
               location, event_date, image_path, status, created_at, updated_at
        FROM items
        WHERE user_id = ?
        ORDER BY datetime(created_at) DESC, id DESC
    """
    with db_session(db_path) as conn:
        rows = conn.execute(sql, (user_id,)).fetchall()
        return [dict(row) for row in rows]


def update_user_item(
    *,
    item_id: int,
    user_id: int,
    title: str,
    description: str,
    category: str,
    location: str,
    status: str,
    db_path: Path | str | None = None,
) -> bool:
    """Update an item report owned by user_id."""
    if status not in ITEM_STATUSES:
        raise ValueError(f"Invalid status: {status}")
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE items
            SET title = ?, description = ?, category = ?, location = ?,
                status = ?, updated_at = datetime('now')
            WHERE id = ? AND user_id = ?
            """,
            (
                title.strip(),
                description.strip(),
                category.strip(),
                location.strip(),
                status,
                item_id,
                user_id,
            ),
        )
        return cursor.rowcount > 0


def delete_user_item(
    item_id: int, user_id: int, db_path: Path | str | None = None
) -> bool:
    """Delete an item report owned by user_id."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM items WHERE id = ? AND user_id = ?",
            (item_id, user_id),
        )
        return cursor.rowcount > 0


def create_contact_request(
    *,
    match_id: int,
    requester_name: str,
    requester_email: str,
    message: str,
    db_path: Path | str | None = None,
) -> int:
    """Create a protected contact request for a candidate match."""
    if not message.strip():
        raise ValueError("Please include a short verification message.")
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO contact_requests (match_id, requester_name, requester_email, message)
            VALUES (?, ?, ?, ?)
            """,
            (
                match_id,
                requester_name.strip(),
                requester_email.strip().lower(),
                message.strip(),
            ),
        )
        return int(cursor.lastrowid)


def list_contact_requests_for_user(
    user_id: int, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """List contact requests linked to matches involving the user's items."""
    sql = """
        SELECT
            cr.id AS request_id,
            cr.match_id,
            cr.requester_name,
            cr.requester_email,
            cr.message,
            cr.status AS request_status,
            cr.created_at,
            l.id AS lost_id,
            l.title AS lost_title,
            l.user_id AS lost_user_id,
            f.id AS found_id,
            f.title AS found_title,
            f.user_id AS found_user_id
        FROM contact_requests cr
        JOIN matches m ON cr.match_id = m.id
        JOIN items l ON m.lost_item_id = l.id
        JOIN items f ON m.found_item_id = f.id
        WHERE l.user_id = ? OR f.user_id = ?
        ORDER BY datetime(cr.created_at) DESC, cr.id DESC
    """
    with db_session(db_path) as conn:
        rows = conn.execute(sql, (user_id, user_id)).fetchall()
        return [dict(row) for row in rows]


def update_contact_request_status(
    request_id: int, status: str, db_path: Path | str | None = None
) -> bool:
    """Update a contact request status ('pending', 'approved', 'declined')."""
    if status not in ("pending", "approved", "declined"):
        raise ValueError(f"Invalid request status: {status}")
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "UPDATE contact_requests SET status = ? WHERE id = ?",
            (status, request_id),
        )
        return cursor.rowcount > 0
