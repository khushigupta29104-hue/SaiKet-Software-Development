"""Analytics dashboard (Pandas + Plotly)."""
from __future__ import annotations

import streamlit as st

import analytics
import database as db
import theme
from components import ui

PLOT_CONFIG = {"displayModeBar": False}


def chart(fig) -> None:
    st.plotly_chart(fig, theme=None, config=PLOT_CONFIG)


def render() -> None:
    ui.section("Analytics", "Interactive charts built from your saved games.")
    if not ui.has_player():
        ui.empty_state("Pick a username first", "Analytics are calculated per player.")
        ui.username_form("analytics", "Continue")
        return

    raw = ui.db_call(db.get_games, st.session_state.player_id)
    if raw is None:
        return
    include_practice = st.toggle("Include practice games", value=False, key="an_practice")
    df = analytics.prepare(raw, include_practice)
    if df.empty:
        ui.empty_state("Nothing to chart yet", "Finish a ranked game (or include practice games) to see analytics.")
        return

    pal = theme.get_theme(st.session_state.get("theme", "dark"))
    k = analytics.kpis(df)
    ui.stat_grid(
        [
            ui.stat_card("Games", k["games"]),
            ui.stat_card("Win rate", f"{k['win_rate']:.0f}%", f"{k['wins']} wins"),
            ui.stat_card("Average score", f"{k['avg_score']:.0f}", gold=True),
            ui.stat_card("Average attempts", "-" if k["avg_attempts"] is None else f"{k['avg_attempts']:.1f}", "Winning single-round games"),
            ui.stat_card("Average win time", ui.fmt_time(k["avg_time"])),
        ]
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        chart(analytics.games_vs_won(df, pal))
    with c2:
        chart(analytics.win_loss_distribution(df, pal))
    chart(analytics.score_progression(df, pal))
    c3, c4 = st.columns(2, gap="large")
    with c3:
        chart(analytics.performance_by_difficulty(df, pal))
    with c4:
        attempts_fig = analytics.average_attempts(df, pal)
        if attempts_fig is not None:
            chart(attempts_fig)
        else:
            ui.empty_state("Average attempts", "Win a single-round game to see this chart.")
    chart(analytics.mode_performance(df, pal))
    st.caption("Challenge runs are left out of the attempts chart because they span four rounds.")

    ui.section("Performance insights")
    items = "".join(f"<li>{ui.esc(t)}</li>" for t in analytics.insights(df))
    ui.render(f'<div class="gx-card static"><ul class="gx-steps">{items}</ul></div>')

    ui.section("Recent game history")
    rows = [
        [ui.fmt_date(r.played_at), r.mode, r.difficulty, r.attempts_used, f"{r.score:,}", ui.fmt_time(r.time_taken), ui.result_cell(r.result)]
        for r in df.sort_values("id", ascending=False).head(10).itertuples()
    ]
    ui.html_table(["Played (UTC)", "Mode", "Level", "Attempts", "Score", "Time", "Result"], rows, num_cols={3, 4, 5})
