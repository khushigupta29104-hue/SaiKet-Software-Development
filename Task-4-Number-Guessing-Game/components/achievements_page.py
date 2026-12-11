"""Achievements page: badge cards with progress bars."""
from __future__ import annotations

import streamlit as st

import achievements as ach
import database as db
from components import ui


def render() -> None:
    ui.section("Achievements", "Unlock badges by playing ranked games.")
    if not ui.has_player():
        ui.empty_state("Pick a username first", "Achievements are saved per player.")
        ui.username_form("achievements", "Continue")
        return

    pid = st.session_state.player_id
    stats = ui.db_call(db.get_player_stats, pid)
    unlocked = ui.db_call(db.get_unlocked_achievements, pid, default={})
    if stats is None:
        return
    rows = ach.evaluate(stats)
    done = sum(1 for r in rows if r["key"] in unlocked or r["complete"])
    ui.stat_grid([ui.stat_card("Unlocked", f"{done} / {len(rows)}", gold=True)])

    cards = []
    for r in rows:
        is_done = r["key"] in unlocked or r["complete"]
        when = f"Unlocked {ui.fmt_date(unlocked[r['key']])}" if r["key"] in unlocked else "Locked"
        progress = "Complete" if is_done else f"{r['current']} / {r['target']}"
        cards.append(
            f'<div class="gx-card gx-ach {"unlocked" if is_done else "locked"}">'
            f'<div class="gx-ach-icon">{r["icon"]}</div><div class="gx-ach-body">'
            f'<div class="gx-ach-name">{ui.esc(r["name"])}</div>'
            f'<div class="gx-muted gx-small" style="margin-bottom:.5rem">{ui.esc(r["description"])}</div>'
            f'{ui.progress_bar(1.0 if is_done else r["pct"], "good" if is_done else "")}'
            f'<div class="gx-muted gx-small" style="margin-top:.35rem">{ui.esc(progress)} · {ui.esc(when)}</div>'
            "</div></div>"
        )
    ui.render(f'<div class="gx-grid wide">{"".join(cards)}</div>')
