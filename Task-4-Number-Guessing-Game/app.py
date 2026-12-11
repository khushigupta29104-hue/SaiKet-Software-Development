"""Advanced Number Guessing Game: Streamlit entry point.

Run locally:   streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Advanced Number Guessing Game",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

import database as db  # noqa: E402  (must come after set_page_config)
from components import (  # noqa: E402
    achievements_page, analytics_page, dashboard, game, history, leaderboard, settings, ui,
)


@st.cache_resource(show_spinner=False)
def init_database() -> bool:
    """Create the SQLite tables once per server process."""
    db.init_db()
    return True


def init_session() -> None:
    """Set defaults the first time a browser session loads."""
    if st.session_state.get("_initialised"):
        return
    params = st.query_params
    st.session_state.theme = "light" if params.get("theme") == "light" else "dark"
    st.session_state.sound = True
    st.session_state.setdefault("nav", ui.HOME)
    name = params.get("player")
    if name:
        player = db.find_player(name)  # only restores an existing player
        if player:
            st.session_state.player_id = player["id"]
            st.session_state.username = player["username"]
    st.session_state._initialised = True


def toggle_theme() -> None:
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"


def sidebar() -> None:
    with st.sidebar:
        ui.render(
            '<div class="gx-brand"><div class="gx-brand-mark">?</div><div>'
            '<div class="gx-brand-name">Number Guessing</div>'
            '<div class="gx-brand-sub">Advanced edition</div></div></div>'
        )
        name = st.session_state.get("username")
        if name:
            ui.render(
                f'<div class="gx-player"><div class="gx-avatar">{ui.esc(name[0].upper())}</div><div>'
                f'<div class="gx-player-name">{ui.esc(name)}</div>'
                '<div class="gx-player-meta">Signed in</div></div></div>'
            )
        else:
            ui.render(
                '<div class="gx-player"><div class="gx-avatar">?</div><div>'
                '<div class="gx-player-name">No player</div>'
                '<div class="gx-player-meta">Choose a username on Home</div></div></div>'
            )
        st.radio("Navigation", ui.PAGES, key="nav", label_visibility="collapsed")
        st.write("")
        dark = st.session_state.theme == "dark"
        st.button("☀️  Switch to light" if dark else "🌙  Switch to dark", on_click=toggle_theme, key="sidebar_theme")


PAGE_RENDERERS = {
    ui.HOME: dashboard.render,
    ui.PLAY: game.render,
    ui.LEADERBOARD: leaderboard.render,
    ui.ANALYTICS: analytics_page.render,
    ui.HISTORY: history.render,
    ui.ACHIEVEMENTS: achievements_page.render,
    ui.SETTINGS: settings.render,
}


def main() -> None:
    try:
        init_database()
    except db.DatabaseError as exc:
        st.error(f"The database could not be opened: {exc}")
        st.stop()
    init_session()
    ui.inject_css(st.session_state.theme)
    st.query_params["theme"] = st.session_state.theme
    sidebar()
    PAGE_RENDERERS.get(st.session_state.nav, dashboard.render)()


main()
