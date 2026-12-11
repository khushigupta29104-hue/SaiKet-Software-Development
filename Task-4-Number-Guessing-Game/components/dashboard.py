"""Home dashboard: welcome hero, personal stats, how-to-play, modes, recent games."""
from __future__ import annotations

import streamlit as st

import database as db
import game_logic as gl
from components import ui

INSTRUCTIONS = [
    "Pick a mode and a difficulty, then press <b>Start game</b>.",
    "The computer picks a secret number inside the range. It never changes during a game.",
    "Type a guess and press <b>Enter</b>. You will see <b>too high</b> or <b>too low</b>, plus extra clues that depend on the difficulty.",
    "Spend <b>hint tokens</b> for even/odd, prime/composite or which-half clues. Each paid hint costs points.",
    "Win with fewer attempts, less time and a longer winning streak to score more.",
]


def quick_start() -> None:
    """Start a Classic / Medium game and jump to the Play page."""
    player = db.get_player(st.session_state.player_id)
    streak = player["current_streak"] if player else 0
    st.session_state.game = gl.Game("Classic", "Medium", streak=streak)
    st.session_state.setup_mode, st.session_state.setup_difficulty = "Classic", "Medium"
    ui.go_to(ui.PLAY)


def render() -> None:
    name = st.session_state.get("username")
    greeting = f"Welcome back, {ui.esc(name)}." if name else "Guess the number."
    ui.render(
        f"""<div class="gx-hero"><div>
        <h1>{greeting}</h1>
        <div class="gx-hero-text">Advanced Number Guessing Game: five modes, four difficulty levels,
        smart hints, achievements, a leaderboard and live analytics. All saved in SQLite.</div>
        </div><div class="gx-tiles"><div class="gx-tile">?</div><div class="gx-tile">?</div><div class="gx-tile">?</div></div></div>"""
    )

    if not ui.has_player():
        ui.section("Pick a username to start", "Your scores, history and achievements are saved under this name.")
        left, _ = st.columns([2, 1])
        with left:
            ui.username_form("home", "Start playing")
        stats = db.get_player_stats(-1)
    else:
        stats = ui.db_call(db.get_player_stats, st.session_state.player_id, default=db.get_player_stats(-1))
        st.button("🚀  Quick start: Classic, Medium", type="primary", on_click=quick_start, key="quick_start")

    ui.stat_grid(
        [
            ui.stat_card("Games played", stats["games_played"], "Ranked games"),
            ui.stat_card("Games won", stats["wins"], f"{stats['losses']} lost"),
            ui.stat_card("Win rate", f"{stats['win_pct']:.0f}%"),
            ui.stat_card("Highest score", f"{stats['best_score']:,}", gold=True),
            ui.stat_card("Winning streak", stats["current_streak"], f"Best: {stats['best_streak']}"),
        ]
    )
    st.caption("Practice games are saved in your history but are not counted in these statistics.")

    left, right = st.columns([3, 2], gap="large")
    with left:
        ui.section("How to play")
        steps = "".join(f"<li>{s}</li>" for s in INSTRUCTIONS)
        ui.render(f'<div class="gx-card static"><ol class="gx-steps">{steps}</ol></div>')

        ui.section("Game modes")
        cards = "".join(
            f'<div class="gx-card"><div class="gx-mode-icon">{m["icon"]}</div>'
            f'<div class="gx-card-title">{ui.esc(n)}</div>'
            f'<div class="gx-muted gx-small">{ui.esc(m["description"])}</div></div>'
            for n, m in gl.MODES.items()
        )
        ui.render(f'<div class="gx-grid wide">{cards}</div>')

    with right:
        ui.section("Recent activity")
        if not ui.has_player():
            ui.empty_state("No player yet", "Choose a username to see your games here.")
        else:
            recent = ui.db_call(db.get_games, st.session_state.player_id, 6, default=None)
            if recent is None or recent.empty:
                ui.empty_state("No games yet", "Press Quick start to play your first game.")
            else:
                rows = [
                    [r.mode, r.difficulty, ui.result_cell(r.result), f"{r.score:,}"]
                    for r in recent.itertuples()
                ]
                ui.html_table(["Mode", "Level", "Result", "Score"], rows, num_cols={3})

        ui.section("Difficulty levels")
        rows = []
        for d in gl.DIFFICULTY_ORDER:
            c = gl.DIFFICULTIES[d]
            rows.append([f"{c['icon']} {d}", f"{c['low']}-{c['high']}", c["attempts"]])
        ui.html_table(["Level", "Range", "Attempts"], rows, num_cols={2})
