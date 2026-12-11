"""Achievement definitions and progress evaluation.

Progress is computed from the aggregate player statistics stored in SQLite, so
the same function powers the unlock check after a game and the progress bars
on the Achievements page.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

SPEED_MASTER_SECONDS = 20
LUCKY_ATTEMPTS = 3


@dataclass(frozen=True)
class Achievement:
    key: str
    name: str
    icon: str
    description: str
    target: int
    progress: Callable[[dict], float]


def _flag(condition: bool) -> int:
    return 1 if condition else 0


ACHIEVEMENTS: list[Achievement] = [
    Achievement(
        "first_win", "First Win", "🥇", "Win your first ranked game.", 1,
        lambda s: s.get("wins", 0),
    ),
    Achievement(
        "lucky_guess", "Lucky Guess", "🍀",
        f"Win a game in {LUCKY_ATTEMPTS} attempts or fewer.", 1,
        lambda s: _flag(s.get("min_attempts_win") is not None and s["min_attempts_win"] <= LUCKY_ATTEMPTS),
    ),
    Achievement(
        "perfect_guess", "Perfect Guess", "🎯", "Guess the number on your very first try.", 1,
        lambda s: _flag(s.get("min_attempts_win") == 1),
    ),
    Achievement(
        "speed_master", "Speed Master", "⚡",
        f"Win a game in under {SPEED_MASTER_SECONDS} seconds.", 1,
        lambda s: _flag(s.get("fastest_win") is not None and s["fastest_win"] < SPEED_MASTER_SECONDS),
    ),
    Achievement(
        "expert_player", "Expert Player", "🧠", "Win 3 games on Expert difficulty.", 3,
        lambda s: s.get("expert_wins", 0),
    ),
    Achievement(
        "winning_streak", "Winning Streak", "🔥", "Win 5 ranked games in a row.", 5,
        lambda s: s.get("best_streak", 0),
    ),
    Achievement(
        "challenge_champion", "Challenge Champion", "🏆", "Clear every round of Challenge Mode.", 1,
        lambda s: s.get("challenge_completions", 0),
    ),
    Achievement(
        "dedicated_player", "Dedicated Player", "🎮", "Play 25 ranked games.", 25,
        lambda s: s.get("games_played", 0),
    ),
]

BY_KEY: dict[str, Achievement] = {a.key: a for a in ACHIEVEMENTS}


def evaluate(stats: dict) -> list[dict]:
    """Return progress for every achievement given a player's stats."""
    rows = []
    for ach in ACHIEVEMENTS:
        current = min(float(ach.progress(stats)), ach.target)
        rows.append(
            {
                "key": ach.key,
                "name": ach.name,
                "icon": ach.icon,
                "description": ach.description,
                "current": int(current),
                "target": ach.target,
                "pct": current / ach.target if ach.target else 1.0,
                "complete": current >= ach.target,
            }
        )
    return rows


def newly_unlocked(stats: dict, already_unlocked: set[str]) -> list[Achievement]:
    """Achievements that are complete in ``stats`` but not yet stored."""
    return [
        BY_KEY[row["key"]]
        for row in evaluate(stats)
        if row["complete"] and row["key"] not in already_unlocked
    ]
