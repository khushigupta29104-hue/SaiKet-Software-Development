"""
Data layer for the Contact Book.

Responsibilities
----------------
* Persist contacts in ``contacts.json`` (created automatically, written atomically).
* Recover safely from missing or corrupted JSON files.
* Add / update / delete contacts with validation and duplicate detection.
* Search, statistics and CSV export helpers used by the Streamlit UI.
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from .validators import CATEGORIES, phone_key, validate_contact

# --------------------------------------------------------------------------- #
# Paths and constants (relative to the project folder - no absolute paths)
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent.parent
# The CONTACT_BOOK_DATA_FILE environment variable lets the automated tests use a
# temporary file instead of the real data file.
DATA_FILE = Path(os.environ.get("CONTACT_BOOK_DATA_FILE", BASE_DIR / "contacts.json"))

TEXT_FIELDS = ["name", "phone", "email", "company", "job_title", "address", "category", "notes"]
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
RECENT_DAYS = 7

# Holds a message when the data file had to be repaired; the UI shows it once.
_state: dict[str, str | None] = {"warning": None}


def _path(path: Path | str | None) -> Path:
    return Path(path) if path else DATA_FILE


def _now() -> str:
    return datetime.now().strftime(TIME_FORMAT)


# --------------------------------------------------------------------------- #
# Loading and saving
# --------------------------------------------------------------------------- #
def _normalise_record(record: dict) -> dict:
    """Make sure a stored record has every expected field."""
    clean = {field: str(record.get(field, "") or "").strip() for field in TEXT_FIELDS}
    if clean["category"] not in CATEGORIES:
        clean["category"] = "Other"
    clean["id"] = str(record.get("id") or uuid.uuid4().hex)
    clean["created_at"] = str(record.get("created_at") or _now())
    clean["updated_at"] = str(record.get("updated_at") or clean["created_at"])
    return clean


def save_contacts(contacts: list[dict], path: Path | str | None = None) -> None:
    """Write contacts to disk atomically (temp file + replace) to avoid half-written files."""
    target = _path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".contacts-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(contacts, handle, indent=2, ensure_ascii=False)
        os.replace(tmp_name, target)
    except OSError:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def load_contacts(path: Path | str | None = None) -> list[dict]:
    """
    Read all contacts. Never raises for data problems:

    * missing file    -> a new empty file is created
    * corrupted file  -> renamed to ``contacts.corrupted-<time>.json`` and replaced by an empty list
    """
    target = _path(path)
    if not target.exists():
        save_contacts([], target)
        return []

    try:
        with open(target, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
        if not isinstance(raw, list):
            raise ValueError("contacts.json must contain a JSON list")
        return [_normalise_record(item) for item in raw if isinstance(item, dict)]
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError, OSError):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target.with_name(f"{target.stem}.corrupted-{stamp}{target.suffix}")
        try:
            os.replace(target, backup)
            _state["warning"] = (
                f"The data file could not be read, so a fresh one was started. "
                f"The damaged file was kept as {backup.name}."
            )
        except OSError:
            _state["warning"] = "The data file could not be read and could not be backed up."
        save_contacts([], target)
        return []


def pop_warning() -> str | None:
    """Return (and clear) the pending data-file warning, if any."""
    warning, _state["warning"] = _state["warning"], None
    return warning


# --------------------------------------------------------------------------- #
# Create / read / update / delete
# --------------------------------------------------------------------------- #
def clean_input(data: dict) -> dict:
    """Trim every text field and lower-case the email."""
    cleaned = {field: str(data.get(field, "") or "").strip() for field in TEXT_FIELDS}
    cleaned["email"] = cleaned["email"].lower()
    cleaned["phone"] = " ".join(cleaned["phone"].split())
    return cleaned


def find_duplicate(contacts: list[dict], data: dict, exclude_id: str | None = None):
    """
    Look for an existing contact with the same phone number or email.

    Returns ``(contact, reason)`` or ``(None, "")``.
    """
    new_phone = phone_key(data.get("phone", ""))
    new_email = data.get("email", "").strip().lower()
    for contact in contacts:
        if exclude_id and contact["id"] == exclude_id:
            continue
        if new_phone and phone_key(contact["phone"]) == new_phone:
            return contact, "phone number"
        if new_email and contact["email"].lower() == new_email:
            return contact, "email address"
    return None, ""


def _problems(contacts: list[dict], data: dict, exclude_id: str | None = None) -> str | None:
    """Validation + duplicate check. Returns an error message or None."""
    errors = validate_contact(data)
    if errors:
        return "Please fix the following:\n" + "\n".join(f"- {err}" for err in errors)
    duplicate, reason = find_duplicate(contacts, data, exclude_id)
    if duplicate:
        return f"Duplicate contact: **{duplicate['name']}** already uses this {reason}."
    return None


def get_contact(contacts: list[dict], contact_id: str) -> dict | None:
    """Find a contact by its unique ID."""
    return next((c for c in contacts if c["id"] == contact_id), None)


def add_contact(data: dict, path: Path | str | None = None) -> tuple[bool, str]:
    """Validate and store a new contact. Returns ``(success, message)``."""
    try:
        contacts = load_contacts(path)
        cleaned = clean_input(data)
        problem = _problems(contacts, cleaned)
        if problem:
            return False, problem
        now = _now()
        cleaned.update(id=uuid.uuid4().hex, created_at=now, updated_at=now)
        contacts.append(cleaned)
        save_contacts(contacts, path)
        return True, f"{cleaned['name']} was added to your contact book."
    except OSError as exc:
        return False, f"Could not save the contact: {exc}"


def update_contact(contact_id: str, data: dict, path: Path | str | None = None) -> tuple[bool, str]:
    """Validate and overwrite an existing contact. Returns ``(success, message)``."""
    try:
        contacts = load_contacts(path)
        existing = get_contact(contacts, contact_id)
        if existing is None:
            return False, "That contact no longer exists."
        cleaned = clean_input(data)
        problem = _problems(contacts, cleaned, exclude_id=contact_id)
        if problem:
            return False, problem
        existing.update(cleaned)
        existing["updated_at"] = _now()
        save_contacts(contacts, path)
        return True, f"{existing['name']} was updated."
    except OSError as exc:
        return False, f"Could not save the changes: {exc}"


def delete_contact(contact_id: str, path: Path | str | None = None) -> tuple[bool, str]:
    """Remove a contact permanently. Returns ``(success, message)``."""
    try:
        contacts = load_contacts(path)
        existing = get_contact(contacts, contact_id)
        if existing is None:
            return False, "That contact no longer exists."
        save_contacts([c for c in contacts if c["id"] != contact_id], path)
        return True, f"{existing['name']} was deleted."
    except OSError as exc:
        return False, f"Could not delete the contact: {exc}"


# --------------------------------------------------------------------------- #
# Searching, sorting and statistics
# --------------------------------------------------------------------------- #
SEARCH_FIELDS = {
    "All fields": ["name", "phone", "email", "company"],
    "Name": ["name"],
    "Phone": ["phone"],
    "Email": ["email"],
    "Company": ["company"],
}


def search_contacts(
    contacts: list[dict], query: str = "", field: str = "All fields", category: str = "All"
) -> list[dict]:
    """Filter by a text query (case-insensitive) and/or a category."""
    query = (query or "").strip().lower()
    query_digits = "".join(ch for ch in query if ch.isdigit())
    fields = SEARCH_FIELDS.get(field, SEARCH_FIELDS["All fields"])

    def matches(contact: dict) -> bool:
        if category != "All" and contact["category"] != category:
            return False
        if not query:
            return True
        for name in fields:
            value = contact[name].lower()
            if query in value:
                return True
            # Let "98765 43210" find "+91-98765-43210".
            if name == "phone" and len(query_digits) >= 3:
                if query_digits in "".join(ch for ch in value if ch.isdigit()):
                    return True
        return False

    return [c for c in contacts if matches(c)]


SORT_OPTIONS = {
    "Name (A-Z)": (lambda c: c["name"].lower(), False),
    "Name (Z-A)": (lambda c: c["name"].lower(), True),
    "Newest first": (lambda c: c["created_at"], True),
    "Oldest first": (lambda c: c["created_at"], False),
    "Company (A-Z)": (lambda c: (c["company"] == "", c["company"].lower()), False),
    "Category": (lambda c: (c["category"], c["name"].lower()), False),
}


def sort_contacts(contacts: list[dict], option: str = "Name (A-Z)") -> list[dict]:
    """Return a sorted copy using one of ``SORT_OPTIONS``."""
    key, reverse = SORT_OPTIONS.get(option, SORT_OPTIONS["Name (A-Z)"])
    return sorted(contacts, key=key, reverse=reverse)


def get_statistics(contacts: list[dict]) -> dict:
    """Numbers shown on the dashboard."""
    cutoff = (datetime.now() - timedelta(days=RECENT_DAYS)).strftime(TIME_FORMAT)
    companies = {c["company"].lower() for c in contacts if c["company"]}
    by_category = {cat: 0 for cat in CATEGORIES}
    for contact in contacts:
        by_category[contact["category"]] = by_category.get(contact["category"], 0) + 1
    return {
        "total": len(contacts),
        "companies": len(companies),
        "with_phone": sum(1 for c in contacts if c["phone"]),
        "with_email": sum(1 for c in contacts if c["email"]),
        "recent_count": sum(1 for c in contacts if c["created_at"] >= cutoff),
        "recent": sort_contacts(contacts, "Newest first")[:5],
        "by_category": by_category,
    }


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
EXPORT_COLUMNS = {
    "name": "Full Name",
    "phone": "Phone",
    "email": "Email",
    "company": "Company",
    "job_title": "Job Title",
    "address": "Address",
    "category": "Category",
    "notes": "Notes",
    "created_at": "Added On",
    "updated_at": "Last Updated",
}


def contacts_to_dataframe(contacts: list[dict]) -> pd.DataFrame:
    """Contacts as a tidy DataFrame with readable column names."""
    frame = pd.DataFrame(contacts, columns=list(EXPORT_COLUMNS))
    return frame.rename(columns=EXPORT_COLUMNS)


def _neutralise_formula(value):
    """Stop spreadsheet apps from running text such as '=SUM(...)' as a formula."""
    if isinstance(value, str) and value[:1] in ("=", "@"):
        return "'" + value
    return value


def export_csv(contacts: list[dict]) -> bytes:
    """
    CSV as UTF-8 bytes. A byte-order mark (utf-8-sig) is added so Excel on Windows
    shows accented and non-Latin characters correctly.
    """
    frame = contacts_to_dataframe(contacts).map(_neutralise_formula)
    return frame.to_csv(index=False).encode("utf-8-sig")
