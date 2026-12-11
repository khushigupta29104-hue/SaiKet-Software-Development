"""Shared UI helpers: CSS injection, HTML snippets, tables and small widgets."""
from __future__ import annotations

import html as _html
from datetime import datetime
from pathlib import Path

import streamlit as st

import database as db
import theme

HOME = "🏠  Home"
PLAY = "🎮  Play"
LEADERBOARD = "🏆  Leaderboard"
ANALYTICS = "📊  Analytics"
HISTORY = "📜  History"
ACHIEVEMENTS = "🎖️  Achievements"
SETTINGS = "⚙️  Settings"
PAGES = [HOME, PLAY, LEADERBOARD, ANALYTICS, HISTORY, ACHIEVEMENTS, SETTINGS]

CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "style.css"


# --------------------------------------------------------------------------- #
# Rendering primitives
# --------------------------------------------------------------------------- #
class Raw(str):
    """Marks a string as trusted HTML so tables do not escape it."""


def esc(value: object) -> str:
    return _html.escape(str(value), quote=True)


def render(markup: str) -> None:
    """Render an HTML snippet. Lines are stripped and blank lines removed so
    Markdown never mistakes indented HTML for a code block."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def inject_css(theme_name: str) -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}\n{theme.css_variables(theme_name)}</style>", unsafe_allow_html=True)


def section(title: str, subtitle: str = "") -> None:
    sub = f'<div class="gx-section-sub">{esc(subtitle)}</div>' if subtitle else ""
    render(f'<div class="gx-section">{esc(title)}</div>{sub}')


def stat_card(label: str, value: object, sub: str = "", gold: bool = False) -> str:
    sub_html = f'<div class="gx-stat-sub">{esc(sub)}</div>' if sub else ""
    cls = "gx-card gx-stat gold" if gold else "gx-card gx-stat"
    return (
        f'<div class="{cls}"><div class="gx-stat-label">{esc(label)}</div>'
        f'<div class="gx-stat-value">{esc(value)}</div>{sub_html}</div>'
    )


def stat_grid(cards: list[str], wide: bool = False) -> None:
    render(f'<div class="gx-grid{" wide" if wide else ""}">{"".join(cards)}</div>')


def badge(text: str, tone: str = "") -> str:
    return f'<span class="gx-badge {tone}">{esc(text)}</span>'


def progress_bar(fraction: float, tone: str = "") -> str:
    pct = max(0.0, min(1.0, fraction)) * 100
    return f'<div class="gx-bar {tone}"><span style="width:{pct:.1f}%"></span></div>'


def empty_state(title: str, text: str) -> None:
    render(
        f'<div class="gx-card static" style="text-align:center;padding:2rem">'
        f'<div class="gx-card-title">{esc(title)}</div><div class="gx-muted">{esc(text)}</div></div>'
    )


def html_table(headers: list[str], rows: list[list], num_cols: set[int] | None = None,
               highlight: int | None = None) -> None:
    """Render a themed table. Cell values are escaped unless wrapped in ``Raw``."""
    num_cols = num_cols or set()
    head = "".join(
        f'<th class="{"num" if i in num_cols else ""}">{esc(h)}</th>' for i, h in enumerate(headers)
    )
    body = []
    for r_idx, row in enumerate(rows):
        cells = "".join(
            f'<td class="{"num" if i in num_cols else ""}">{c if isinstance(c, Raw) else esc(c)}</td>'
            for i, c in enumerate(row)
        )
        body.append(f'<tr class="{"me" if r_idx == highlight else ""}">{cells}</tr>')
    render(
        f'<div class="gx-table-wrap"><table class="gx-table"><thead><tr>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>'
    )


def result_cell(result: str) -> Raw:
    css = {"Win": "gx-win", "Loss": "gx-loss"}.get(result, "gx-quit")
    return Raw(f'<span class="{css}">{esc(result)}</span>')


# --------------------------------------------------------------------------- #
# Formatting
# --------------------------------------------------------------------------- #
def fmt_time(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    seconds = max(float(seconds), 0.0)
    if seconds < 60:
        return f"{seconds:.1f} s"
    return f"{int(seconds // 60)}m {int(seconds % 60):02d}s"


def fmt_date(value: object) -> str:
    try:
        return datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y, %H:%M")
    except ValueError:
        return str(value)


# --------------------------------------------------------------------------- #
# Session helpers
# --------------------------------------------------------------------------- #
def db_call(fn, *args, default=None, **kwargs):
    """Run a database function; show a friendly error instead of crashing."""
    try:
        return fn(*args, **kwargs)
    except db.DatabaseError as exc:
        st.error(f"Database problem: {exc}")
        return default


def has_player() -> bool:
    return bool(st.session_state.get("player_id"))


def set_player(player: dict) -> None:
    st.session_state.player_id = player["id"]
    st.session_state.username = player["username"]
    st.query_params["player"] = player["username"]


def sign_out() -> None:
    for key in ("player_id", "username", "game"):
        st.session_state.pop(key, None)
    st.query_params.pop("player", None)


def go_to(page: str) -> None:
    """Callback helper: switch the sidebar page."""
    st.session_state.nav = page


def username_form(key: str, button_label: str = "Save username") -> None:
    """Form that validates a username and signs the player in."""
    with st.form(f"username_form_{key}", clear_on_submit=False):
        name = st.text_input(
            "Choose a username",
            max_chars=16,
            placeholder="3-16 letters, numbers, _ or -",
            help="Existing names are matched ignoring upper/lower case, so there is only one record per player.",
        )
        submitted = st.form_submit_button(button_label, type="primary")
    if submitted:
        ok, result = db.validate_username(name)
        if not ok:
            st.markdown(f'<div class="gx-error">{esc(result)}</div>', unsafe_allow_html=True)
            return
        player = db_call(db.get_or_create_player, result)
        if player:
            set_player(player)
            st.rerun()
