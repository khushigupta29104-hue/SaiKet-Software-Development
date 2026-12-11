"""Leaderboard page: five SQLite-backed boards."""
from __future__ import annotations

import streamlit as st

import database as db
from components import ui

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

# tab title -> (board key, extra column header, value getter, number formatter)
BOARDS = [
    ("Top players", "total", "Total score", "total_score", lambda v: f"{int(v):,}"),
    ("Highest scores", "score", "Best game", "best_score", lambda v: f"{int(v):,}"),
    ("Fastest wins", "fastest", "Fastest win", "fastest_win", ui.fmt_time),
    ("Most wins", "wins", "Wins", "total_wins", lambda v: f"{int(v):,}"),
    ("Best streak", "streak", "Best streak", "best_streak", lambda v: f"{int(v)}"),
]


def render() -> None:
    ui.section("Leaderboard", "Ranked games only. Practice games never count.")
    me = st.session_state.get("username", "")
    if ui.has_player():
        rank = ui.db_call(db.get_player_rank, st.session_state.player_id)
        if rank:
            st.caption(f"Your overall rank: **#{rank}**")

    tabs = st.tabs([b[0] for b in BOARDS])
    for tab, (_, key, header, column, fmt) in zip(tabs, BOARDS):
        with tab:
            df = ui.db_call(db.get_leaderboard, key, 10)
            if df is None:
                continue
            if df.empty:
                ui.empty_state("No ranked games yet", "Finish a ranked game to appear here.")
                continue
            rows, highlight = [], None
            for i, r in enumerate(df.itertuples(index=False), start=1):
                if r.username.lower() == me.lower():
                    highlight = i - 1
                rows.append(
                    [MEDALS.get(i, f"#{i}"), r.username, fmt(getattr(r, column)), r.total_wins, r.games_played]
                )
            ui.html_table(["Rank", "Player", header, "Wins", "Games"], rows, num_cols={2, 3, 4}, highlight=highlight)
