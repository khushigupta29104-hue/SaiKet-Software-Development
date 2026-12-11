"""
Contact Book Management System
SaiKet Systems - Software Development Internship - Task 5

Run with:  streamlit run app.py
"""

from __future__ import annotations

import base64
import html
import zlib
from datetime import datetime
from pathlib import Path

import streamlit as st

from utils import contact_manager as cm
from utils.validators import CATEGORIES

# --------------------------------------------------------------------------- #
# Project information (edit the developer details before submitting)
# --------------------------------------------------------------------------- #
PROJECT_NAME = "Contact Book Management System"
ORGANIZATION = "SaiKet Systems"
TASK_NAME = "Task 5"
DEVELOPER_NAME = "Your Name"
DEVELOPER_ROLE = "Software Development Intern"
DEVELOPER_EMAIL = "your.email@example.com"
DEVELOPER_GITHUB = "github.com/your-username"

BASE_DIR = Path(__file__).resolve().parent
CSS_FILE = BASE_DIR / "style.css"
LOGO_FILE = BASE_DIR / "assets" / "logo.png"

st.set_page_config(
    page_title="Contact Book | SaiKet Systems",
    page_icon="📇",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar pages: (name, icon)
NAV_ITEMS = [
    ("Dashboard", "📊"),
    ("Add Contact", "➕"),
    ("View Contacts", "📇"),
    ("Search Contacts", "🔍"),
    ("Edit Contact", "✏️"),
    ("Delete Contact", "🗑️"),
    ("Export Contacts", "⬇️"),
    ("About Project", "ℹ️"),
]
NAV_LABELS = {name: f"{icon}  {name}" for name, icon in NAV_ITEMS}
LABEL_TO_NAME = {label: name for name, label in NAV_LABELS.items()}


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def esc(value: str) -> str:
    """Escape user text before placing it inside HTML."""
    return html.escape(value or "", quote=True)


@st.cache_data(show_spinner=False)
def load_css() -> str:
    """Read the custom stylesheet once."""
    try:
        return CSS_FILE.read_text(encoding="utf-8")
    except OSError:
        return ""


@st.cache_data(show_spinner=False)
def logo_data_uri() -> str:
    """Logo as a base64 data URI so it can sit inside custom HTML."""
    try:
        return "data:image/png;base64," + base64.b64encode(LOGO_FILE.read_bytes()).decode()
    except OSError:
        return ""


def flash(kind: str, message: str) -> None:
    """Remember a message to show after the next rerun (kind: success/error/warning/info)."""
    st.session_state["_flash"] = (kind, message)


def show_flash() -> None:
    """Display (once) any message queued with ``flash``."""
    queued = st.session_state.pop("_flash", None)
    if queued:
        kind, message = queued
        icons = {"success": "✅", "error": "🚫", "warning": "⚠️", "info": "ℹ️"}
        getattr(st, kind)(message, icon=icons.get(kind))
        st.toast(message.splitlines()[0], icon=icons.get(kind))


def go_to(page: str) -> None:
    """Switch the sidebar page on the next run."""
    st.session_state["goto"] = page
    st.rerun()


def page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-header"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def avatar_html(name: str) -> str:
    """Round-cornered initials badge; the colour is stable for each name."""
    index = zlib.crc32(name.encode("utf-8")) % 6
    return f'<div class="avatar av-{index}">{esc(initials(name))}</div>'


def role_line(contact: dict) -> str:
    job, company = contact["job_title"], contact["company"]
    if job and company:
        return f"{job} at {company}"
    return job or company or ""


def category_pill(category: str) -> str:
    return f'<span class="pill pill-{esc(category.lower())}">{esc(category)}</span>'


def contact_card_html(contact: dict) -> str:
    """One contact as a card. Built without line breaks so Markdown keeps it as HTML."""
    rows = []
    if contact["phone"]:
        rows.append(f'<div class="cc-row"><span class="cc-ico">📞</span><span>{esc(contact["phone"])}</span></div>')
    if contact["email"]:
        rows.append(f'<div class="cc-row"><span class="cc-ico">✉️</span><span>{esc(contact["email"])}</span></div>')
    if contact["company"]:
        rows.append(f'<div class="cc-row"><span class="cc-ico">🏢</span><span>{esc(contact["company"])}</span></div>')
    if contact["address"]:
        rows.append(f'<div class="cc-row"><span class="cc-ico">📍</span><span>{esc(contact["address"])}</span></div>')
    role = f'<div class="cc-role">{esc(role_line(contact))}</div>' if role_line(contact) else ""
    return (
        '<div class="contact-card"><div class="cc-top">'
        + avatar_html(contact["name"])
        + f'<div class="cc-id"><div class="cc-name">{esc(contact["name"])}</div>{role}</div>'
        + category_pill(contact["category"])
        + "</div>"
        + "".join(rows)
        + "</div>"
    )


def render_cards(contacts: list[dict]) -> None:
    st.markdown(
        '<div class="card-grid">' + "".join(contact_card_html(c) for c in contacts) + "</div>",
        unsafe_allow_html=True,
    )


def empty_state(title: str, hint: str, icon: str = "📭", button: bool = True) -> None:
    """Friendly message when there is nothing to show, with a shortcut to add a contact."""
    st.markdown(
        f'<div class="empty-state"><div class="es-icon">{icon}</div><h3>{esc(title)}</h3><p>{esc(hint)}</p></div>',
        unsafe_allow_html=True,
    )
    if button and st.button("Add your first contact", type="primary", key=f"empty_add_{title}"):
        go_to("Add Contact")


def contact_label(contact: dict) -> str:
    """Text shown for a contact inside select boxes."""
    detail = contact["phone"] or contact["email"] or "no phone or email"
    return f"{contact['name']}  ({detail})"


def contact_selector(contacts: list[dict], key: str) -> dict:
    """Select box listing every contact (A-Z); returns the chosen contact."""
    ordered = cm.sort_contacts(contacts, "Name (A-Z)")
    ids = [c["id"] for c in ordered]
    labels = {c["id"]: contact_label(c) for c in ordered}
    if st.session_state.get(key) not in ids:  # contact was deleted elsewhere
        st.session_state.pop(key, None)
    chosen = st.selectbox("Choose a contact", ids, format_func=labels.get, key=key)
    return cm.get_contact(ordered, chosen)


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #
def page_dashboard(contacts: list[dict]) -> None:
    stats = cm.get_statistics(contacts)
    st.markdown(
        '<div class="hero"><h1>Welcome back 👋</h1>'
        "<p>Everything about the people you work and live with, in one tidy place. "
        "Add, find, update and export your contacts in a few clicks.</p></div>",
        unsafe_allow_html=True,
    )

    cards = [
        ("g-indigo", "👥", stats["total"], "Total contacts"),
        ("g-teal", "🏢", stats["companies"], "Unique companies"),
        ("g-amber", "🆕", stats["recent_count"], f"Added in last {cm.RECENT_DAYS} days"),
        ("g-sky", "📞", stats["with_phone"], "With a phone number"),
        ("g-rose", "✉️", stats["with_email"], "With an email address"),
    ]
    st.markdown(
        '<div class="stat-grid">'
        + "".join(
            f'<div class="stat-card {cls}"><div class="stat-icon">{icon}</div>'
            f'<div class="stat-value">{value}</div><div class="stat-label">{label}</div></div>'
            for cls, icon, value, label in cards
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    if not contacts:
        empty_state("Your contact book is empty", "Add your first contact to see statistics here.")
        return

    left, right = st.columns([3, 2], gap="medium")
    with left:
        items = "".join(
            '<div class="recent-item">'
            + avatar_html(c["name"])
            + f'<div class="ri-main"><div class="ri-name">{esc(c["name"])}</div>'
            f'<div class="ri-sub">{esc(role_line(c) or c["phone"] or c["email"])}</div></div>'
            f'<div class="ri-date">{esc(c["created_at"][:10])}</div></div>'
            for c in stats["recent"]
        )
        st.markdown(f'<div class="panel"><h3>Recently added</h3>{items}</div>', unsafe_allow_html=True)
    with right:
        top = max(stats["by_category"].values()) or 1
        bars = "".join(
            f'<div class="bar-row"><div class="bar-head"><span>{esc(cat)}</span><span>{count}</span></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{count / top * 100:.0f}%"></div></div></div>'
            for cat, count in stats["by_category"].items()
        )
        st.markdown(f'<div class="panel"><h3>Contacts by category</h3>{bars}</div>', unsafe_allow_html=True)

    a, b, _ = st.columns([1, 1, 3])
    if a.button("Add a contact", type="primary", key="dash_add"):
        go_to("Add Contact")
    if b.button("Browse all", key="dash_view"):
        go_to("View Contacts")


def page_add() -> None:
    page_header("Add contact", "Save a new person to your contact book. Fields marked * are required.")
    nonce = st.session_state.setdefault("add_nonce", 0)  # changing it gives a fresh, empty form

    with st.form(f"add_form_{nonce}"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name *", key=f"add_name_{nonce}", max_chars=80, placeholder="e.g. Aarav Sharma")
        phone = c2.text_input("Phone number", key=f"add_phone_{nonce}", max_chars=20, placeholder="+91 98765 43210")
        c3, c4 = st.columns(2)
        email = c3.text_input("Email address", key=f"add_email_{nonce}", max_chars=120, placeholder="aarav@example.com")
        company = c4.text_input("Company name", key=f"add_company_{nonce}", max_chars=80)
        c5, c6 = st.columns(2)
        job_title = c5.text_input("Job title", key=f"add_job_{nonce}", max_chars=80)
        category = c6.selectbox("Category *", CATEGORIES, key=f"add_cat_{nonce}")
        address = st.text_input("Address", key=f"add_addr_{nonce}", max_chars=200)
        notes = st.text_area("Notes", key=f"add_notes_{nonce}", max_chars=500, height=100)
        st.caption("Enter a name and at least one of phone or email.")
        submitted = st.form_submit_button("Save contact", type="primary")

    if submitted:
        ok, message = cm.add_contact(
            dict(name=name, phone=phone, email=email, company=company,
                 job_title=job_title, address=address, category=category, notes=notes)
        )
        if ok:
            st.session_state["add_nonce"] = nonce + 1
            flash("success", message)
            st.rerun()
        else:
            st.error(message, icon="🚫")


def page_view(contacts: list[dict]) -> None:
    page_header("All contacts", "Browse everyone in your contact book.")
    if not contacts:
        empty_state("No contacts yet", "Contacts you add will appear here.")
        return

    f1, f2, f3 = st.columns([2, 2, 2])
    sort_by = f1.selectbox("Sort by", list(cm.SORT_OPTIONS), key="view_sort")
    category = f2.selectbox("Category", ["All"] + CATEGORIES, key="view_cat")
    mode = f3.radio("Display as", ["Cards", "Table"], horizontal=True, key="view_mode")

    shown = cm.sort_contacts(cm.search_contacts(contacts, category=category), sort_by)
    st.caption(f"Showing {len(shown)} of {len(contacts)} contacts")
    if not shown:
        empty_state("Nothing in this category", "Pick another category or add a contact.", "🗂️", button=False)
    elif mode == "Cards":
        render_cards(shown)
    else:
        table = cm.contacts_to_dataframe(shown)[["Full Name", "Phone", "Email", "Company", "Job Title", "Category"]]
        st.dataframe(table, hide_index=True)


def page_search(contacts: list[dict]) -> None:
    page_header("Search contacts", "Find people by name, phone number, email or company.")
    if not contacts:
        empty_state("Nothing to search yet", "Add a contact first, then search here.")
        return

    query = st.text_input("Search", key="search_query", placeholder="Type a name, number, email or company…")
    c1, c2 = st.columns(2)
    field = c1.selectbox("Search in", list(cm.SEARCH_FIELDS), key="search_field")
    category = c2.selectbox("Category", ["All"] + CATEGORIES, key="search_cat")

    if not query.strip() and category == "All":
        st.info("Type something above or choose a category to see matching contacts.", icon="🔍")
        return

    results = cm.sort_contacts(cm.search_contacts(contacts, query, field, category), "Name (A-Z)")
    st.caption(f"{len(results)} contact{'s' if len(results) != 1 else ''} found")
    if results:
        render_cards(results)
    else:
        empty_state("No matches", "Try a shorter search, another field or a different category.", "🔎", button=False)


def page_edit(contacts: list[dict]) -> None:
    page_header("Edit contact", "Choose a contact, change its details and save.")
    if not contacts:
        empty_state("No contacts to edit", "Add a contact first.")
        return

    contact = contact_selector(contacts, "edit_select")
    cid = contact["id"]
    st.caption(f"Added {contact['created_at']}  ·  Last updated {contact['updated_at']}")

    with st.form(f"edit_form_{cid}"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name *", value=contact["name"], key=f"e_name_{cid}", max_chars=80)
        phone = c2.text_input("Phone number", value=contact["phone"], key=f"e_phone_{cid}", max_chars=20)
        c3, c4 = st.columns(2)
        email = c3.text_input("Email address", value=contact["email"], key=f"e_email_{cid}", max_chars=120)
        company = c4.text_input("Company name", value=contact["company"], key=f"e_company_{cid}", max_chars=80)
        c5, c6 = st.columns(2)
        job_title = c5.text_input("Job title", value=contact["job_title"], key=f"e_job_{cid}", max_chars=80)
        category = c6.selectbox("Category *", CATEGORIES, index=CATEGORIES.index(contact["category"]), key=f"e_cat_{cid}")
        address = st.text_input("Address", value=contact["address"], key=f"e_addr_{cid}", max_chars=200)
        notes = st.text_area("Notes", value=contact["notes"], key=f"e_notes_{cid}", max_chars=500, height=100)
        submitted = st.form_submit_button("Save changes", type="primary")

    if submitted:
        ok, message = cm.update_contact(
            cid,
            dict(name=name, phone=phone, email=email, company=company,
                 job_title=job_title, address=address, category=category, notes=notes),
        )
        if ok:
            flash("success", message)
            st.rerun()
        else:
            st.error(message, icon="🚫")


def page_delete(contacts: list[dict]) -> None:
    page_header("Delete contact", "Remove a contact permanently. You will be asked to confirm.")
    if not contacts:
        empty_state("No contacts to delete", "Your contact book is already empty.", "✨", button=False)
        return

    contact = contact_selector(contacts, "delete_select")
    render_cards([contact])
    st.write("")

    if st.session_state.get("pending_delete") != contact["id"]:
        if st.button("Delete this contact", key="danger_ask"):
            st.session_state["pending_delete"] = contact["id"]
            st.rerun()
        return

    st.warning(f"Delete **{contact['name']}**? This cannot be undone.", icon="⚠️")
    yes, no, _ = st.columns([2, 1, 3])
    if yes.button("Yes, delete permanently", key="danger_confirm"):
        ok, message = cm.delete_contact(contact["id"])
        st.session_state.pop("pending_delete", None)
        flash("success" if ok else "error", message)
        st.rerun()
    if no.button("Cancel", key="delete_cancel"):
        st.session_state.pop("pending_delete", None)
        st.rerun()


def page_export(contacts: list[dict]) -> None:
    page_header("Export contacts", "Download your contacts as a CSV file for Excel or Google Sheets.")
    if not contacts:
        empty_state("Nothing to export", "Add some contacts, then come back to download them.")
        return

    chosen = st.multiselect("Categories to include", CATEGORIES, default=CATEGORIES, key="export_cats")
    selected = [c for c in contacts if c["category"] in chosen]
    m1, m2 = st.columns(2)
    m1.metric("Contacts in file", len(selected))
    m2.metric("Total saved", len(contacts))

    if not selected:
        st.info("Select at least one category to export.", icon="ℹ️")
        return

    st.markdown("**Preview**")
    st.dataframe(cm.contacts_to_dataframe(selected).drop(columns=["Address", "Notes"]), hide_index=True)
    filename = f"contacts_{datetime.now():%Y%m%d_%H%M%S}.csv"
    st.download_button(
        "Download CSV", data=cm.export_csv(selected), file_name=filename,
        mime="text/csv", type="primary", key="download_csv",
    )
    st.caption("The file is UTF-8 encoded, so names with accents or non-Latin letters stay intact in Excel.")


def page_about() -> None:
    page_header("About this project", "What it does, why it exists and how it was built.")
    st.markdown(
        '<div class="panel"><h3>Project introduction</h3>'
        f"<p><b>{PROJECT_NAME}</b> is a web application for storing and organising personal and professional "
        "contacts. It replaces a paper address book with a searchable, editable digital one that keeps your "
        "data safe between sessions.</p></div>"
        '<div class="panel"><h3>Project purpose</h3>'
        "<p>Give people a fast, friendly way to save, find, update, delete and export contact details "
        "without spreadsheets or manual notebooks.</p></div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2, gap="medium")
    features = [
        "Dashboard with live statistics", "Add contacts with validation", "Duplicate detection",
        "Card and table views with sorting", "Search by name, phone, email or company",
        "Edit and delete with confirmation", "CSV export (UTF-8)", "Safe JSON storage with recovery",
    ]
    objectives = [
        "Build a complete CRUD application in Python", "Practise input validation with regular expressions",
        "Persist data reliably in JSON", "Design a clean, professional user interface",
        "Write modular, documented and testable code",
    ]
    with c1:
        st.markdown(
            '<div class="panel"><h3>Key features</h3><ul>' + "".join(f"<li>{esc(f)}</li>" for f in features) + "</ul></div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="panel"><h3>Project objectives</h3><ul>' + "".join(f"<li>{esc(o)}</li>" for o in objectives) + "</ul></div>",
            unsafe_allow_html=True,
        )

    stack = ["Python", "Streamlit", "HTML / CSS", "JSON", "Pandas", "Regular expressions"]
    st.markdown(
        '<div class="panel"><h3>Technology stack</h3><div class="chip-row">'
        + "".join(f'<span class="chip">{esc(s)}</span>' for s in stack)
        + "</div></div>",
        unsafe_allow_html=True,
    )

    d1, d2 = st.columns(2, gap="medium")
    rows = lambda pairs: "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in pairs)
    with d1:
        st.markdown(
            '<div class="panel"><h3>Project details</h3><table class="info-table">'
            + rows([("Project", PROJECT_NAME), ("Internship Organization", ORGANIZATION), ("Task", TASK_NAME)])
            + "</table></div>",
            unsafe_allow_html=True,
        )
    with d2:
        st.markdown(
            '<div class="panel"><h3>Developer information</h3><table class="info-table">'
            + rows([("Name", DEVELOPER_NAME), ("Role", DEVELOPER_ROLE),
                    ("Email", DEVELOPER_EMAIL), ("GitHub", DEVELOPER_GITHUB)])
            + "</table></div>",
            unsafe_allow_html=True,
        )


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> None:
    st.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)

    # A button elsewhere may have asked to open another page (must happen before the radio is drawn).
    if "goto" in st.session_state:
        st.session_state["nav"] = NAV_LABELS[st.session_state.pop("goto")]

    contacts = cm.load_contacts()

    with st.sidebar:
        st.markdown(
            f'<div class="brand"><img src="{logo_data_uri()}" alt="Logo">'
            '<div><div class="brand-title">Contact Book</div><div class="brand-sub">SaiKet Systems</div></div></div>',
            unsafe_allow_html=True,
        )
        choice = st.radio("Navigation", list(NAV_LABELS.values()), key="nav", label_visibility="collapsed")
        st.markdown(
            f'<div class="sidebar-foot"><b>{len(contacts)}</b>contacts saved<br>Stored in contacts.json</div>',
            unsafe_allow_html=True,
        )
    page = LABEL_TO_NAME[choice]

    warning = cm.pop_warning()
    if warning:
        st.warning(warning, icon="⚠️")
    show_flash()

    if page == "Dashboard":
        page_dashboard(contacts)
    elif page == "Add Contact":
        page_add()
    elif page == "View Contacts":
        page_view(contacts)
    elif page == "Search Contacts":
        page_search(contacts)
    elif page == "Edit Contact":
        page_edit(contacts)
    elif page == "Delete Contact":
        page_delete(contacts)
    elif page == "Export Contacts":
        page_export(contacts)
    else:
        page_about()


main()
