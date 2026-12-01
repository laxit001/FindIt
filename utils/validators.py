"""Input validation helpers for FindIt forms."""

from datetime import date
import re
from database.models import CATEGORIES

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")


def validate_item_report(
    *,
    title: str,
    description: str,
    category: str,
    location: str,
    event_date: date | str,
    contact_name: str,
    contact_email: str,
    contact_phone: str = "",
) -> list[str]:
    """Validate lost/found report fields and return a list of error strings."""
    errors: list[str] = []

    if not title or len(title.strip()) < 3:
        errors.append("Item name must be at least 3 characters long.")
    elif len(title.strip()) > 120:
        errors.append("Item name must be 120 characters or fewer.")

    if not description or len(description.strip()) < 10:
        errors.append("Description must be at least 10 characters so AI matching has enough context.")

    if category not in CATEGORIES:
        errors.append("Please select a valid item category.")

    if not location or len(location.strip()) < 2:
        errors.append("Please enter a valid location.")

    if isinstance(event_date, date):
        if event_date > date.today():
            errors.append("Reported date cannot be in the future.")
    elif not event_date:
        errors.append("Please select a valid date.")

    if not contact_name or len(contact_name.strip()) < 2:
        errors.append("Contact name must be at least 2 characters long.")

    if not contact_email or not EMAIL_REGEX.match(contact_email.strip()):
        errors.append("Please enter a valid email address.")

    if contact_phone and not PHONE_REGEX.match(contact_phone.strip()):
        errors.append("Phone number format looks invalid (use 7-20 digits/symbols).")

    return errors
