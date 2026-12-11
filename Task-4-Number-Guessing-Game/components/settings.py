"""Settings page: theme, sound, username, data management and instructions."""
from __future__ import annotations

import streamlit as st

import database as db
from components import dashboard, ui


# ---- callbacks -------------------------------------------------------------
def set_theme(name: str) -> None:
    st.session_state.theme = name


def set_sound() -> None:
    st.session_state.sound = st.session_state.w_sound


def do_rename() -> None:
    new = st.session_state.get("w_rename", "")
    try:
        name = db.rename_player(st.session_state.player_id, new)
    except db.UsernameError as exc:
        st.session_state.settings_msg = ("error", str(exc))
    except db.DatabaseError as exc:
        st.session_state.settings_msg = ("error", str(exc))
    else:
        st.session_state.username = name
        st.query_params["player"] = name
        st.session_state.settings_msg = ("ok", f"Username changed to {name}.")


def do_clear_history() -> None:
    try:
        count = db.clear_history(st.session_state.player_id)
        st.session_state.pop("game", None)
        st.session_state.settings_msg = ("ok", f"Deleted {count} saved game{'s' if count != 1 else ''}.")
    except db.DatabaseError as exc:
        st.session_state.settings_msg = ("error", str(exc))
    st.session_state.confirm_clear = False


def do_reset_stats() -> None:
    try:
        db.reset_player_stats(st.session_state.player_id)
        st.session_state.pop("game", None)
        st.session_state.settings_msg = ("ok", "All statistics, history and achievements were reset.")
    except db.DatabaseError as exc:
        st.session_state.settings_msg = ("error", str(exc))
    st.session_state.confirm_reset = False


def render() -> None:
    ui.section("Settings")
    msg = st.session_state.pop("settings_msg", None)
    if msg:
        (st.success if msg[0] == "ok" else st.error)(msg[1])

    # ---- appearance & sound ----
    ui.section("Appearance and sound")
    current = st.session_state.get("theme", "dark")
    c1, c2, _ = st.columns([1, 1, 3])
    c1.button("🌙  Dark", key="theme_dark", type="primary" if current == "dark" else "secondary",
              on_click=set_theme, args=("dark",))
    c2.button("☀️  Light", key="theme_light", type="primary" if current == "light" else "secondary",
              on_click=set_theme, args=("light",))
    st.toggle("Sound effects", value=st.session_state.get("sound", True), key="w_sound", on_change=set_sound,
              help="Short tones for guesses, hints, wins and losses. Your browser may ask you to allow audio.")

    # ---- player ----
    ui.section("Player")
    if ui.has_player():
        st.write(f"Playing as **{st.session_state.username}**.")
        c1, c2 = st.columns([3, 1], gap="medium")
        c1.text_input("New username", key="w_rename", max_chars=16, placeholder="3-16 letters, numbers, _ or -")
        c2.write("")
        c2.write("")
        c2.button("Rename", on_click=do_rename, key="rename_btn")
        st.button("Switch player", on_click=ui.sign_out, key="switch_btn")
    else:
        st.caption("Choose a username to save your scores.")
        left, _ = st.columns([2, 1])
        with left:
            ui.username_form("settings", "Continue")

    # ---- data ----
    if ui.has_player():
        ui.section("Your data", "Both actions only affect your own player record.")
        with st.container(border=True):
            st.markdown("**Clear game history**")
            st.caption("Deletes your saved games, history table and charts. Your rank and achievements stay.")
            st.checkbox("I understand that this cannot be undone.", key="confirm_clear")
            st.button("Clear game history", on_click=do_clear_history, key="clear_btn",
                      disabled=not st.session_state.get("confirm_clear", False))
        with st.container(border=True):
            st.markdown("**Reset game statistics**")
            st.caption("Deletes history, leaderboard entry, winning streak and achievements.")
            st.checkbox("I understand that this cannot be undone.", key="confirm_reset")
            st.button("Reset all statistics", on_click=do_reset_stats, key="reset_btn",
                      disabled=not st.session_state.get("confirm_reset", False))

    # ---- instructions ----
    ui.section("Game instructions")
    steps = "".join(f"<li>{s}</li>" for s in dashboard.INSTRUCTIONS)
    ui.render(f'<div class="gx-card static"><ol class="gx-steps">{steps}</ol></div>')
    with st.expander("Scoring details"):
        st.markdown(
            "- **Base points:** Easy 100, Medium 200, Hard 400, Expert 700.\n"
            "- **Attempts bonus:** points for every unused attempt.\n"
            "- **Speed bonus:** up to 50% of base in Timed mode, 25% elsewhere.\n"
            "- **Hint penalty:** 10% of base per paid hint (a win always scores at least 10% of base).\n"
            "- **Mode multiplier:** Classic x1, Timed x1.25, Survival x1.5, Challenge x1.25.\n"
            "- **Winning streak:** +10% per previous consecutive win, up to +50%.\n"
            "- **Practice:** no score, no streak, no achievements."
        )
