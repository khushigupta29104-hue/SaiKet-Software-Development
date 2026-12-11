"""Scoring algorithm.

Score = (base + attempt bonus + time bonus - hint penalty) x mode multiplier
        + streak bonus + round bonus

* Every value is clamped, so a score can never be negative.
* A win always earns at least ``MIN_WIN_RATIO`` of the base points.
* A loss earns nothing (Challenge keeps the points of rounds already cleared).
* Practice mode is non-competitive and always scores zero.
"""
from __future__ import annotations

from dataclasses import dataclass

# difficulty -> (base points, bonus per unused attempt)
DIFFICULTY_SCORING: dict[str, tuple[int, int]] = {
    "Easy": (100, 10),
    "Medium": (200, 15),
    "Hard": (400, 25),
    "Expert": (700, 40),
}

MODE_MULTIPLIER: dict[str, float] = {
    "Classic": 1.0,
    "Timed": 1.25,
    "Survival": 1.5,
    "Challenge": 1.25,
    "Practice": 0.0,
}

PAR_TIME = 180            # seconds used for the speed bonus outside Timed mode
TIMED_BONUS_WEIGHT = 0.50  # share of base points available as speed bonus (Timed)
SPEED_BONUS_WEIGHT = 0.25  # same, for the other modes
HINT_PENALTY_RATE = 0.10   # each paid hint costs 10% of the base points
MIN_WIN_RATIO = 0.10       # a win never scores less than 10% of base
STREAK_STEP = 0.10         # +10% per previous consecutive win ...
STREAK_CAP = 5             # ... up to +50%
ROUND_BONUS = 50           # Challenge: bonus per round number


@dataclass(frozen=True)
class ScoreBreakdown:
    """Itemised result of :func:`calculate_score`."""

    base: int = 0
    attempt_bonus: int = 0
    time_bonus: int = 0
    hint_penalty: int = 0
    mode_multiplier: float = 0.0
    mode_bonus: int = 0
    streak_bonus: int = 0
    round_bonus: int = 0
    total: int = 0

    @property
    def bonus_points(self) -> int:
        """Everything earned on top of the base points."""
        return (
            self.attempt_bonus + self.time_bonus + self.mode_bonus
            + self.streak_bonus + self.round_bonus
        )

    def as_rows(self) -> list[tuple[str, str]]:
        """Rows for a breakdown table: (label, formatted value)."""
        rows = [
            ("Base points", f"{self.base:,}"),
            ("Attempts left bonus", f"+{self.attempt_bonus:,}"),
            ("Speed bonus", f"+{self.time_bonus:,}"),
        ]
        if self.hint_penalty:
            rows.append(("Hint penalty", f"-{self.hint_penalty:,}"))
        if self.mode_bonus:
            rows.append((f"Mode multiplier (x{self.mode_multiplier:g})", f"+{self.mode_bonus:,}"))
        if self.streak_bonus:
            rows.append(("Winning streak bonus", f"+{self.streak_bonus:,}"))
        if self.round_bonus:
            rows.append(("Round bonus", f"+{self.round_bonus:,}"))
        rows.append(("Round total", f"{self.total:,}"))
        return rows


def streak_multiplier(streak: int) -> float:
    """Streak bonus rate (0.0 - 0.5) for ``streak`` previous consecutive wins."""
    return min(max(int(streak), 0), STREAK_CAP) * STREAK_STEP


def calculate_score(
    mode: str,
    difficulty: str,
    attempts_used: int,
    max_attempts: int | None,
    time_taken: float,
    time_limit: float | None = None,
    streak: int = 0,
    hints_paid: int = 0,
    round_no: int = 1,
) -> ScoreBreakdown:
    """Score a *won* round. Raises ``ValueError`` for unknown mode/difficulty."""
    if mode not in MODE_MULTIPLIER:
        raise ValueError(f"Unknown game mode: {mode!r}")
    if difficulty not in DIFFICULTY_SCORING:
        raise ValueError(f"Unknown difficulty: {difficulty!r}")
    if mode == "Practice":
        return ScoreBreakdown()

    base, per_attempt = DIFFICULTY_SCORING[difficulty]
    attempts_used = max(int(attempts_used), 1)
    time_taken = max(float(time_taken), 0.0)

    attempts_left = max(0, int(max_attempts) - attempts_used) if max_attempts else 0
    attempt_bonus = attempts_left * per_attempt

    timed = mode == "Timed" and bool(time_limit)
    limit = float(time_limit) if timed else float(PAR_TIME)
    speed_ratio = min(1.0, max(0.0, 1.0 - time_taken / limit))
    weight = TIMED_BONUS_WEIGHT if timed else SPEED_BONUS_WEIGHT
    time_bonus = round(base * weight * speed_ratio)

    hint_penalty = max(int(hints_paid), 0) * round(base * HINT_PENALTY_RATE)
    subtotal = max(round(base * MIN_WIN_RATIO), base + attempt_bonus + time_bonus - hint_penalty)

    multiplier = MODE_MULTIPLIER[mode]
    scaled = round(subtotal * multiplier)
    mode_bonus = max(scaled - subtotal, 0)
    streak_bonus = round(scaled * streak_multiplier(streak))
    round_bonus = ROUND_BONUS * max(int(round_no), 1) if mode == "Challenge" else 0

    total = max(0, scaled + streak_bonus + round_bonus)
    return ScoreBreakdown(
        base=base,
        attempt_bonus=attempt_bonus,
        time_bonus=time_bonus,
        hint_penalty=hint_penalty,
        mode_multiplier=multiplier,
        mode_bonus=mode_bonus,
        streak_bonus=streak_bonus,
        round_bonus=round_bonus,
        total=total,
    )
