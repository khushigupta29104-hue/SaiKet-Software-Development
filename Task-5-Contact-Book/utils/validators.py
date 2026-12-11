"""
Input validation helpers for the Contact Book.

Email and phone numbers are validated with regular expressions.
Every public function is pure (no I/O), which keeps it easy to unit test.
"""

from __future__ import annotations

import re

# Allowed contact categories (shown in the UI and validated on save).
CATEGORIES = ["Personal", "Professional", "Family", "Friends", "Other"]

# Email: local part @ one or more domain labels . TLD (2+ letters).
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+\-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}$"
)

# Phone: optional leading +, then digits, spaces, dots, dashes and brackets.
PHONE_PATTERN = re.compile(r"^\+?[0-9\s().\-]{7,20}$")
MIN_PHONE_DIGITS = 7
MAX_PHONE_DIGITS = 15  # E.164 maximum


def digits_only(value: str) -> str:
    """Return only the digit characters of ``value``."""
    return re.sub(r"\D", "", value or "")


def phone_key(phone: str) -> str:
    """
    Normalise a phone number for duplicate comparison.

    Only the last 10 digits are kept, so "+91 98765 43210" and
    "098765-43210" are treated as the same number.
    """
    digits = digits_only(phone)
    return digits[-10:] if len(digits) > 10 else digits


def is_valid_email(email: str) -> bool:
    """True when ``email`` looks like a valid address."""
    email = (email or "").strip()
    return bool(EMAIL_PATTERN.match(email)) and len(email) <= 254 and ".." not in email


def is_valid_phone(phone: str) -> bool:
    """True when ``phone`` matches the allowed format and digit count."""
    phone = (phone or "").strip()
    if not PHONE_PATTERN.match(phone):
        return False
    return MIN_PHONE_DIGITS <= len(digits_only(phone)) <= MAX_PHONE_DIGITS


def is_valid_name(name: str) -> bool:
    """A name needs 2-80 characters and at least one letter."""
    name = (name or "").strip()
    return 2 <= len(name) <= 80 and any(ch.isalpha() for ch in name)


def validate_contact(data: dict) -> list[str]:
    """
    Validate a (already trimmed) contact dictionary.

    Returns a list of human-readable error messages; an empty list means valid.
    """
    errors: list[str] = []
    name = data.get("name", "").strip()
    phone = data.get("phone", "").strip()
    email = data.get("email", "").strip()

    if not name:
        errors.append("Full name is required.")
    elif not is_valid_name(name):
        errors.append("Full name must be 2-80 characters and contain at least one letter.")

    if not phone and not email:
        errors.append("Enter at least a phone number or an email address.")

    if phone and not is_valid_phone(phone):
        errors.append(
            "Phone number is not valid. Use 7-15 digits; +, spaces, dashes and brackets are allowed "
            "(for example +91 98765 43210)."
        )

    if email and not is_valid_email(email):
        errors.append("Email address is not valid. Use the format name@example.com.")

    if data.get("category") not in CATEGORIES:
        errors.append("Choose a category from the list.")

    return errors
