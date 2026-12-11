"""Game history page with filters and CSV export."""
from __future__ import annotations

import streamlit as st

import database as db
import game_logic as gl
from components import ui


def render() -> None:
    ui.section("Game history", "Every completed game, newest first.")
    if not ui.has_player():
        ui.empty_state("Pick a username first", "History is saved per player.")
        ui.username_form("history", "Continue")
        return

    df = ui.db_call(db.get_games, st.session_state.player_id)
    if df is None:
        return
    if df.empty:
        ui.empty_state("No games yet", "Play a game and it will show up here.")
        return

    c1, c2, c3 = st.columns(3)
    modes = c1.multiselect("Mode", list(gl.MODES), placeholder="All modes")
    levels = c2.multiselect("Difficulty", gl.DIFFICULTY_ORDER, placeholder="All levels")
    results = c3.multiselect("Result", ["Win", "Loss", "Quit"], placeholder="All results")
    if modes:
        df = df[df["mode"].isin(modes)]
    if levels:
        df = df[df["difficulty"].isin(levels)]
    if results:
        df = df[df["result"].isin(results)]

    st.caption(f"Showing {len(df)} game{'s' if len(df) != 1 else ''}.")
    if df.empty:
        ui.empty_state("No matching games", "Try removing a filter.")
        return

    rows = [
        [
            ui.fmt_date(r.played_at), r.mode, r.difficulty, f"{r.range_min}-{r.range_max}",
            r.attempts_used, f"{r.score:,}", ui.fmt_time(r.time_taken), ui.result_cell(r.result),
        ]
        for r in df.head(200).itertuples()
    ]
    ui.html_table(
        ["Played (UTC)", "Mode", "Level", "Range", "Attempts", "Score", "Time", "Result"], rows, num_cols={4, 5, 6}
    )
    if len(df) > 200:
        st.caption("Showing the latest 200 games. Download the CSV for everything.")

    export = df.drop(columns=["id", "game_uid", "player_id"]).to_csv(index=False).encode("utf-8")
    st.download_button("Download as CSV", export, file_name="my_game_history.csv", mime="text/csv")
