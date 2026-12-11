"""Play page: setup screen, live game screen and result screen."""
from __future__ import annotations

import streamlit as st

import database as db
import game_logic as gl
import sounds
from components import ui


# --------------------------------------------------------------------------- #
# Callbacks and state helpers
# --------------------------------------------------------------------------- #
def start_game(mode: str, difficulty: str) -> None:
    """Create a brand-new game (the secret number is generated here, once)."""
    player = db.get_player(st.session_state.player_id)
    streak = player["current_streak"] if player else 0
    st.session_state.game = gl.Game(mode, difficulty, streak=streak)
    st.session_state.last_setup = (mode, difficulty)
    st.session_state.pop("hint_error", None)


def change_setup() -> None:
    st.session_state.pop("game", None)


def use_hint(kind: str) -> None:
    game = st.session_state.get("game")
    if game is None:
        return
    ok, message = game.request_hint(kind)
    if ok:
        st.session_state.pop("hint_error", None)
        queue_sfx("hint")
    else:
        st.session_state.hint_error = message


def give_up() -> None:
    game = st.session_state.get("game")
    if game is not None and not game.is_over:
        game.give_up()
        queue_sfx("lose")


def queue_sfx(name: str) -> None:
    if st.session_state.get("sound", True):
        st.session_state.sfx = name


def play_sfx() -> None:
    """Play and clear the queued sound effect (so it never repeats)."""
    name = st.session_state.pop("sfx", None)
    if name and st.session_state.get("sound", True):
        try:
            st.audio(sounds.effect_wav(name), format="audio/wav", autoplay=True)
        except TypeError:  # very old Streamlit without autoplay
            pass


def finalize(game: gl.Game) -> None:
    """Save a finished game exactly once (the DB also guards by unique id)."""
    if game.saved or not game.is_over:
        return
    try:
        result = db.save_game(st.session_state.player_id, game.to_record())
    except db.DatabaseError as exc:
        game.save_error = str(exc)
        return
    game.saved = True
    game.save_error = None
    game.new_achievements = result.new_achievements if result.inserted else []


def retry_save() -> None:
    game = st.session_state.get("game")
    if game is not None:
        finalize(game)


# --------------------------------------------------------------------------- #
# Page entry point
# --------------------------------------------------------------------------- #
def render() -> None:
    ui.section("Play", "Choose a mode, beat the secret number, climb the leaderboard.")
    if not ui.has_player():
        ui.empty_state("Pick a username first", "Scores are saved under your username.")
        left, _ = st.columns([2, 1])
        with left:
            ui.username_form("play", "Continue")
        return

    play_sfx()
    game: gl.Game | None = st.session_state.get("game")
    if game is None:
        setup_view()
        return

    game.check_timeout()
    if game.is_over:
        finalize(game)
        result_view(game)
    else:
        active_view(game)


# --------------------------------------------------------------------------- #
# Setup screen
# --------------------------------------------------------------------------- #
def setup_view() -> None:
    st.session_state.setdefault("setup_difficulty", "Medium")
    mode = st.radio(
        "Game mode", list(gl.MODES), key="setup_mode", horizontal=True,
        format_func=lambda m: f"{gl.MODES[m]['icon']} {m}",
    )
    st.caption(f"**{gl.MODES[mode]['tagline']}** {gl.MODES[mode]['description']}")
    challenge = mode == "Challenge"
    difficulty = st.radio(
        "Difficulty", gl.DIFFICULTY_ORDER, key="setup_difficulty", horizontal=True, disabled=challenge,
        format_func=lambda d: f"{gl.DIFFICULTIES[d]['icon']} {d}",
    )
    if challenge:
        st.caption("Challenge Mode uses all four difficulty levels, one per round.")
    else:
        st.caption(gl.DIFFICULTIES[difficulty]["summary"])

    info = gl.describe_setup(mode, difficulty)
    ui.stat_grid(
        [
            ui.stat_card("Number range", info["range"]),
            ui.stat_card("Attempts", info["attempts"]),
            ui.stat_card("Hint tokens", info["tokens"]),
            ui.stat_card("Time limit", info["time"]),
            ui.stat_card("Score multiplier", info["multiplier"]),
        ],
        wide=True,
    )
    st.button("Start game", type="primary", key="start_btn", on_click=start_game, args=(mode, difficulty))


# --------------------------------------------------------------------------- #
# Live game
# --------------------------------------------------------------------------- #
@st.fragment(run_every=1)
def timer_panel() -> None:
    """Live clock. Only this fragment reruns each second, so typing is never interrupted."""
    game: gl.Game | None = st.session_state.get("game")
    if game is None or game.is_over:
        return
    left = game.time_left()
    if left is not None:
        if left <= 0:
            st.rerun()  # full rerun: the main flow ends the game as a loss
        low = " low" if left <= 10 else ""
        tone = "warn" if left <= 10 else ""
        ui.render(
            f'<div class="gx-card static"><div class="gx-stat-label">Time left</div>'
            f'<div class="gx-timer{low}">{int(left) + (1 if left % 1 else 0)} s</div>'
            f'{ui.progress_bar(left / game.time_limit, tone)}</div>'
        )
    else:
        ui.render(
            f'<div class="gx-card static"><div class="gx-stat-label">Time elapsed</div>'
            f'<div class="gx-timer">{ui.fmt_time(game.elapsed())}</div></div>'
        )


def active_view(game: gl.Game) -> None:
    top = st.container()

    # ---- guess form (processed before the rest of the page is drawn) ----
    error = None
    lo_full, hi_full = game.low, game.high
    with st.form("guess_form", clear_on_submit=True):
        c1, c2 = st.columns([4, 1])
        raw = c1.text_input(
            "Your guess", placeholder=f"Enter a number from {lo_full} to {hi_full}",
            label_visibility="collapsed", max_chars=7,
        )
        submitted = c2.form_submit_button("Guess", type="primary")
    if submitted:
        result = game.submit_guess(raw)
        if not result.ok:
            error = result.error
        elif result.correct:
            queue_sfx("win" if result.over else "round")
        elif result.over:
            queue_sfx("lose")
        else:
            near = result.entry["closeness"] in ("Very close", "Close")
            queue_sfx("near" if near else "miss")
        if game.is_over:
            finalize(game)
            st.rerun()

    with top:
        header_strip(game)
    if error:
        ui.render(f'<div class="gx-error">{ui.esc(error)}</div>')
    if game.banner:
        ui.render(f'<div class="gx-banner">{ui.esc(game.banner)}</div>')
        game.banner = None

    left, right = st.columns([3, 2], gap="large")
    with left:
        feedback_panel(game)
    with right:
        side_panel(game)


def header_strip(game: gl.Game) -> None:
    badges = [
        ui.badge(f"{gl.MODES[game.mode]['icon']} {game.mode}", "primary"),
        ui.badge(f"{gl.DIFFICULTIES[game.difficulty]['icon']} {game.difficulty}", ""),
        ui.badge(f"Range {game.low}-{game.high}", "info"),
    ]
    if game.mode == "Challenge":
        badges.append(ui.badge(f"Round {game.round_no} of {game.rounds_total}", "accent"))
    if game.streak:
        badges.append(ui.badge(f"🔥 Streak {game.streak}", "accent"))
    ui.render("<div>" + "".join(badges) + "</div>")


def feedback_panel(game: gl.Game) -> None:
    cfg = gl.DIFFICULTIES[game.difficulty]
    last = game.guesses[-1] if game.guesses else None
    if last is None:
        ui.render(
            '<div class="gx-feedback idle"><div class="big">Make your first guess</div>'
            f'<div class="gx-muted">The secret number is between {game.low} and {game.high}.</div></div>'
        )
    else:
        first = last["lines"][0]
        rest = "".join(
            f'<span class="gx-line {ui.esc(l["tone"])}">{l["icon"]} {ui.esc(l["text"])}</span>'
            for l in last["lines"][1:]
        )
        ui.render(
            f'<div class="gx-feedback {ui.esc(last["direction"])}">'
            f'<div class="gx-muted gx-small">Guess #{last["n"]}: {last["guess"]}</div>'
            f'<div class="big">{first["icon"]} {ui.esc(first["text"])}</div>{rest}</div>'
        )

    if last is not None and cfg["heat"] and last.get("proximity") is not None:
        ui.render(
            f'<div style="margin:1.1rem 0 .2rem" class="gx-small gx-muted">Heat meter (how close your last guess was)</div>'
            f'<div class="gx-heat"><i style="left:calc({last["proximity"] * 100:.1f}% - 3px)"></i></div>'
            '<div class="gx-heat-scale"><span>Cold</span><span>Hot</span></div>'
        )

    lo, hi = game.known_range()
    size = game.high - game.low + 1
    start = (lo - game.low) / size * 100
    width = max((hi - lo + 1) / size * 100, 1.5)
    ui.render(
        f'<div style="margin-top:1.1rem" class="gx-small gx-muted">Still possible: {lo} to {hi} '
        f'({hi - lo + 1:,} numbers)</div>'
        f'<div class="gx-range"><span style="left:{start:.1f}%;width:{width:.1f}%"></span></div>'
        f'<div class="gx-heat-scale"><span>{game.low}</span><span>{game.high}</span></div>'
    )

    if game.guesses:
        ui.section("Your guesses")
        rows = []
        for g in reversed(game.guesses):
            chip = guess_chip(g)
            clues = " · ".join(l["text"] for l in g["lines"][1:]) or "-"
            rows.append([g["n"], chip, clues])
        ui.html_table(["#", "Guess", "Clues"], rows, num_cols={0})


def guess_chip(entry: dict) -> ui.Raw:
    label = {"high": "Too high", "low": "Too low", "correct": "Correct"}[entry["direction"]]
    return ui.Raw(
        f'<span class="gx-chip {ui.esc(entry["direction"])}">{entry["guess"]}</span> '
        f'<span class="gx-muted gx-small">{label}</span>'
    )


def side_panel(game: gl.Game) -> None:
    timer_panel()

    if game.max_attempts is None:
        ui.render(
            f'<div class="gx-card static" style="margin-top:.8rem"><div class="gx-stat-label">Attempts used</div>'
            f'<div class="gx-stat-value">{game.attempts_used}</div>'
            '<div class="gx-stat-sub">Unlimited in Practice mode</div></div>'
        )
    else:
        left = game.attempts_left
        frac = left / game.max_attempts
        tone = "warn" if left <= 2 else "good"
        ui.render(
            f'<div class="gx-card static" style="margin-top:.8rem"><div class="gx-stat-label">Attempts left</div>'
            f'<div class="gx-stat-value">{left} <span class="gx-muted gx-small">of {game.max_attempts}</span></div>'
            f'{ui.progress_bar(frac, tone)}</div>'
        )

    tokens = "Unlimited" if game.tokens_left is None else str(game.tokens_left)
    ui.section("Hints", f"Hint tokens left: {tokens}" + (" (free in Practice)" if game.tokens_left is None else ""))
    used = {h["kind"] for h in game.hints_given}
    no_tokens = game.tokens_left is not None and game.tokens_left <= 0
    for kind, label in gl.HINT_KINDS.items():
        st.button(
            label, key=f"hint_{kind}_{game.round_no}", on_click=use_hint, args=(kind,),
            disabled=no_tokens or kind in used,
        )
    if game.tokens_left == 0 and not game.hints_given:
        mode_note = "Survival mode has no hint tokens." if game.mode == "Survival" else "This level has no hint tokens."
        st.caption(mode_note)
    elif game.tokens_left is not None and game.tokens_left > 0:
        st.caption("Each paid hint reduces your round score by 10% of the base points.")
    if "hint_error" in st.session_state:
        ui.render(f'<div class="gx-error">{ui.esc(st.session_state.hint_error)}</div>')
    for h in game.hints_given:
        ui.render(f'<div class="gx-hintbox">💡 {ui.esc(h["text"])}</div>')

    st.write("")
    st.button("End practice" if game.mode == "Practice" else "Give up", key="give_up_btn", on_click=give_up)


# --------------------------------------------------------------------------- #
# Result screen
# --------------------------------------------------------------------------- #
def result_view(game: gl.Game) -> None:
    if game.won:
        kind, title = "win", "You won!"
    elif game.status == "quit":
        kind, title = "lose", "Practice finished"
    else:
        kind, title = "lose", "Game over"
    points = f'<div class="points">+{game.total_score:,} points</div>' if game.ranked else (
        '<div class="gx-muted">Practice sessions are not scored.</div>'
    )
    reveal = "" if game.won else f'<div class="gx-muted">The secret number was <b>{game.secret}</b>.</div>'
    ui.render(
        f'<div class="gx-result {kind}"><div class="title">{"🎉 " if game.won else ""}{ui.esc(title)}</div>'
        f'<div class="gx-muted" style="margin-bottom:.4rem">{ui.esc(game.end_reason)}</div>{points}{reveal}</div>'
    )

    cards = [
        ui.stat_card("Attempts used", game.total_attempts),
        ui.stat_card("Time taken", ui.fmt_time(game.elapsed())),
        ui.stat_card("Hints used", game.total_hints),
        ui.stat_card("Mode", f"{gl.MODES[game.mode]['icon']} {game.mode}", game.difficulty),
    ]
    if game.ranked and game.saved:
        player = ui.db_call(db.get_player, st.session_state.player_id)
        if player:
            cards.append(ui.stat_card("Winning streak", player["current_streak"], "Ranked wins in a row", gold=True))
    ui.stat_grid(cards)

    if game.round_log and game.ranked:
        left, right = st.columns(2, gap="large")
        with left:
            ui.section("Score breakdown")
            if game.mode == "Challenge":
                rows = [[f"Round {r['round']}", r["difficulty"], r["attempts"], f"{r['score']:,}"] for r in game.round_log]
                rows.append([ui.Raw("<b>Total</b>"), "", "", ui.Raw(f"<b>{game.total_score:,}</b>")])
                ui.html_table(["Round", "Level", "Attempts", "Score"], rows, num_cols={2, 3})
            else:
                ui.html_table(["Item", "Points"], [list(r) for r in game.round_log[-1]["breakdown"].as_rows()], num_cols={1})
        with right:
            if game.new_achievements:
                ui.section("Achievements unlocked")
                ui.render("".join(
                    f'<div class="gx-card gx-ach unlocked" style="margin-bottom:.6rem"><div class="gx-ach-icon">{a.icon}</div>'
                    f'<div class="gx-ach-body"><div class="gx-ach-name">{ui.esc(a.name)}</div>'
                    f'<div class="gx-muted gx-small">{ui.esc(a.description)}</div></div></div>'
                    for a in game.new_achievements
                ))

    if game.save_error:
        ui.render(f'<div class="gx-error">Could not save this game: {ui.esc(game.save_error)}</div>')
        st.button("Retry saving", on_click=retry_save, key="retry_save")
    elif game.saved:
        st.caption("Saved to your history.")

    c1, c2, _ = st.columns([1, 1, 2])
    mode, difficulty = st.session_state.get("last_setup", (game.mode, game.difficulty))
    with c1:
        st.button("Play again", type="primary", key="again_btn", on_click=start_game, args=(mode, difficulty))
    with c2:
        st.button("Change setup", key="setup_btn", on_click=change_setup)
