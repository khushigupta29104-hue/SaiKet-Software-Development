"""Core game rules: configuration, hint engine and the ``Game`` state machine.

This module is pure Python (no Streamlit imports) so it can be unit-tested
directly. A ``Game`` object is created once when the player presses *Start*
and is stored in ``st.session_state``; the secret number is generated in the
constructor (or when a Challenge round begins) and never changes afterwards.
"""
from __future__ import annotations

import math
import random
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import scoring

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
DIFFICULTY_ORDER = ["Easy", "Medium", "Hard", "Expert"]

DIFFICULTIES: dict[str, dict] = {
    "Easy": {
        "icon": "🟢", "low": 1, "high": 50, "attempts": 10, "tokens": 3, "time_limit": 60,
        "closeness": "full", "temperature": True, "distance": True, "heat": True,
        "summary": "Generous hints: closeness, warmer/colder and distance bands.",
    },
    "Medium": {
        "icon": "🟡", "low": 1, "high": 100, "attempts": 7, "tokens": 2, "time_limit": 60,
        "closeness": "full", "temperature": True, "distance": False, "heat": False,
        "summary": "Closeness labels and warmer/colder feedback.",
    },
    "Hard": {
        "icon": "🟠", "low": 1, "high": 500, "attempts": 10, "tokens": 1, "time_limit": 90,
        "closeness": "close_only", "temperature": True, "distance": False, "heat": False,
        "summary": "Warmer/colder feedback and a 'very close' alert only.",
    },
    "Expert": {
        "icon": "🔴", "low": 1, "high": 1000, "attempts": 10, "tokens": 0, "time_limit": 120,
        "closeness": "none", "temperature": False, "distance": False, "heat": False,
        "summary": "Only too high / too low. No extra hints.",
    },
}

MODES: dict[str, dict] = {
    "Classic": {
        "icon": "🎯", "ranked": True,
        "tagline": "The standard game.",
        "description": "Pick a difficulty and guess within the attempt limit, using hints.",
    },
    "Timed": {
        "icon": "⏱️", "ranked": True,
        "tagline": "Beat the clock.",
        "description": "Guess before the countdown ends. Finishing faster earns a big speed bonus.",
    },
    "Survival": {
        "icon": "💀", "ranked": True,
        "tagline": "Fewer attempts, no hint tokens.",
        "description": "You get about 20% fewer attempts and no hint tokens, for a x1.5 score multiplier.",
    },
    "Challenge": {
        "icon": "🏆", "ranked": True,
        "tagline": "Four rounds, rising difficulty.",
        "description": "Clear Easy, Medium, Hard and Expert in a row. One failed round ends the run.",
    },
    "Practice": {
        "icon": "🧪", "ranked": False,
        "tagline": "No pressure, no score.",
        "description": "Unlimited attempts and free hints. Not counted in rankings, streaks or achievements.",
    },
}

CHALLENGE_ROUNDS = ["Easy", "Medium", "Hard", "Expert"]
HINT_KINDS = {
    "parity": "Even or odd?",
    "prime": "Prime or composite?",
    "half": "Higher or lower half?",
}
DISTANCE_LADDER = [2, 5, 10, 25, 50, 100, 250, 500]


def mode_attempts(mode: str, difficulty: str) -> Optional[int]:
    """Attempt limit for a mode/difficulty pair (``None`` = unlimited)."""
    base = DIFFICULTIES[difficulty]["attempts"]
    if mode == "Practice":
        return None
    if mode == "Survival":
        return max(4, round(base * 0.8))
    return base


def mode_tokens(mode: str, difficulty: str) -> Optional[int]:
    """Hint tokens for a mode/difficulty pair (``None`` = unlimited and free)."""
    if mode == "Practice":
        return None
    if mode == "Survival":
        return 0
    return DIFFICULTIES[difficulty]["tokens"]


def describe_setup(mode: str, difficulty: str) -> dict:
    """Human-readable summary of a setup, used on the start screen."""
    if mode == "Challenge":
        rounds = [DIFFICULTIES[d] for d in CHALLENGE_ROUNDS]
        return {
            "range": f"{rounds[0]['low']}-{rounds[0]['high']} up to {rounds[-1]['low']}-{rounds[-1]['high']}",
            "attempts": "Per round: " + ", ".join(str(mode_attempts(mode, d)) for d in CHALLENGE_ROUNDS),
            "tokens": "Per round: " + ", ".join(str(mode_tokens(mode, d)) for d in CHALLENGE_ROUNDS),
            "time": "None",
            "multiplier": f"x{scoring.MODE_MULTIPLIER[mode]:g} + round bonus",
        }
    cfg = DIFFICULTIES[difficulty]
    attempts = mode_attempts(mode, difficulty)
    tokens = mode_tokens(mode, difficulty)
    return {
        "range": f"{cfg['low']}-{cfg['high']}",
        "attempts": "Unlimited" if attempts is None else str(attempts),
        "tokens": "Unlimited (free)" if tokens is None else str(tokens),
        "time": f"{cfg['time_limit']} s" if mode == "Timed" else "None",
        "multiplier": "No score" if mode == "Practice" else f"x{scoring.MODE_MULTIPLIER[mode]:g}",
    }


# --------------------------------------------------------------------------- #
# Hint engine
# --------------------------------------------------------------------------- #
def is_prime(n: int) -> bool:
    """Return True if ``n`` is a prime number."""
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0:
        return False
    for i in range(3, math.isqrt(n) + 1, 2):
        if n % i == 0:
            return False
    return True


def closeness_label(distance: int, size: int) -> str:
    """Bucket a distance relative to the size of the range."""
    very_close = max(2, math.ceil(0.03 * size))
    close = max(5, math.ceil(0.10 * size))
    far = math.ceil(0.40 * size)
    if distance <= very_close:
        return "Very close"
    if distance <= close:
        return "Close"
    if distance <= far:
        return "Far"
    return "Very far"


def distance_band(distance: int) -> str:
    """A *true* upper bound on the distance, e.g. 'within 10'."""
    for bound in DISTANCE_LADDER:
        if distance <= bound:
            return f"The secret is within {bound} of your guess."
    return f"The secret is more than {DISTANCE_LADDER[-1]} away from your guess."


def build_feedback(
    secret: int, guess: int, previous: Optional[int], difficulty: str, low: int, high: int
) -> dict:
    """Build the (always truthful) feedback for a wrong guess.

    Every line is derived from ``secret`` and ``guess`` only, and the set of
    lines shown depends on the difficulty, so hints can never contradict each
    other.
    """
    cfg = DIFFICULTIES[difficulty]
    size = high - low + 1
    distance = abs(guess - secret)
    direction = "high" if guess > secret else "low"
    lines: list[dict] = []

    if direction == "high":
        lines.append({"icon": "⬇️", "text": "Too high", "tone": "danger"})
    else:
        lines.append({"icon": "⬆️", "text": "Too low", "tone": "info"})

    closeness = closeness_label(distance, size)
    if cfg["closeness"] == "full":
        lines.append({"icon": "📍", "text": closeness, "tone": "accent" if distance <= max(5, math.ceil(0.10 * size)) else "muted"})
    elif cfg["closeness"] == "close_only" and closeness == "Very close":
        lines.append({"icon": "📍", "text": "Very close!", "tone": "accent"})

    temperature = None
    if cfg["temperature"] and previous is not None:
        previous_distance = abs(previous - secret)
        if distance < previous_distance:
            temperature = "warmer"
            lines.append({"icon": "🔥", "text": "Getting warmer", "tone": "danger"})
        elif distance > previous_distance:
            temperature = "colder"
            lines.append({"icon": "🧊", "text": "Getting colder", "tone": "info"})
        else:
            temperature = "same"
            lines.append({"icon": "↔️", "text": "Same distance as your last guess", "tone": "muted"})

    if cfg["distance"]:
        lines.append({"icon": "📏", "text": distance_band(distance), "tone": "muted"})

    proximity = max(0.0, 1.0 - distance / max(size - 1, 1)) if cfg["heat"] else None
    return {
        "guess": guess,
        "direction": direction,
        "closeness": closeness,
        "temperature": temperature,
        "proximity": proximity,
        "lines": lines,
    }


# --------------------------------------------------------------------------- #
# Game state machine
# --------------------------------------------------------------------------- #
@dataclass
class GuessResult:
    ok: bool
    error: Optional[str] = None
    correct: bool = False
    entry: Optional[dict] = None
    over: bool = False
    round_cleared: bool = False


@dataclass
class Game:
    """A single play session (one round, or a whole Challenge run)."""

    mode: str
    difficulty: str
    streak: int = 0
    rng: random.Random = field(default_factory=random.Random)
    now: Optional[float] = None

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"Unknown game mode: {self.mode!r}")
        if self.difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {self.difficulty!r}")
        start = time.time() if self.now is None else self.now
        self.uid = uuid.uuid4().hex
        self.streak = max(int(self.streak), 0)
        self.start_time = start
        self.end_time: Optional[float] = None
        self.status = "active"          # active | won | lost | quit
        self.end_reason = ""
        self.round_no = 1
        self.rounds_total = len(CHALLENGE_ROUNDS) if self.mode == "Challenge" else 1
        self.rounds_completed = 0
        self.round_log: list[dict] = []
        self.total_score = 0
        self.total_attempts = 0
        self.total_hints = 0
        self.breakdown: Optional[scoring.ScoreBreakdown] = None
        self.banner: Optional[str] = None
        self.saved = False
        self.save_error: Optional[str] = None
        self.new_achievements: list = []
        first = CHALLENGE_ROUNDS[0] if self.mode == "Challenge" else self.difficulty
        self._begin_round(first, start)

    # ---- round management -------------------------------------------------
    def _begin_round(self, difficulty: str, now: float) -> None:
        cfg = DIFFICULTIES[difficulty]
        self.difficulty = difficulty
        self.low, self.high = cfg["low"], cfg["high"]
        self.secret = self.rng.randint(self.low, self.high)
        self.max_attempts = mode_attempts(self.mode, difficulty)
        self.tokens_left = mode_tokens(self.mode, difficulty)
        self.time_limit = cfg["time_limit"] if self.mode == "Timed" else None
        self.guesses: list[dict] = []
        self.hints_given: list[dict] = []
        self.hints_paid = 0
        self.round_start = now

    def _bank_round(self) -> None:
        """Add the current round's attempts/hints to the run totals."""
        self.total_attempts += len(self.guesses)
        self.total_hints += len(self.hints_given)

    # ---- read-only helpers ------------------------------------------------
    @property
    def ranked(self) -> bool:
        return MODES[self.mode]["ranked"]

    @property
    def is_over(self) -> bool:
        return self.status != "active"

    @property
    def won(self) -> bool:
        return self.status == "won"

    @property
    def result(self) -> str:
        return {"won": "Win", "lost": "Loss", "quit": "Quit"}.get(self.status, "Loss")

    @property
    def attempts_used(self) -> int:
        return len(self.guesses)

    @property
    def attempts_left(self) -> Optional[int]:
        if self.max_attempts is None:
            return None
        return max(self.max_attempts - len(self.guesses), 0)

    def elapsed(self, now: Optional[float] = None) -> float:
        """Seconds since the run started (frozen once the game is over)."""
        end = self.end_time if self.end_time is not None else (time.time() if now is None else now)
        return max(end - self.start_time, 0.0)

    def time_left(self, now: Optional[float] = None) -> Optional[float]:
        """Seconds left in Timed mode, otherwise ``None``."""
        if self.time_limit is None:
            return None
        now = time.time() if now is None else now
        return max(self.time_limit - (now - self.round_start), 0.0)

    def known_range(self) -> tuple[int, int]:
        """Smallest interval still consistent with the high/low feedback."""
        lo, hi = self.low, self.high
        for g in self.guesses:
            if g["direction"] == "low":
                lo = max(lo, g["guess"] + 1)
            elif g["direction"] == "high":
                hi = min(hi, g["guess"] - 1)
        return lo, hi

    # ---- actions ----------------------------------------------------------
    def parse_guess(self, raw: object) -> tuple[Optional[int], Optional[str]]:
        """Validate raw input. Returns ``(value, None)`` or ``(None, error)``."""
        text = "" if raw is None else str(raw).strip()
        if not text:
            return None, "Type a number and press Guess."
        if not re.fullmatch(r"[+-]?\d{1,6}", text):
            return None, "Use whole numbers only (no letters, decimals or symbols)."
        value = int(text)
        if value < self.low or value > self.high:
            return None, f"Pick a number between {self.low} and {self.high}."
        if any(g["guess"] == value for g in self.guesses):
            return None, f"You already tried {value}. Pick a different number."
        return value, None

    def check_timeout(self, now: Optional[float] = None) -> bool:
        """End the game as a loss if the Timed countdown has expired."""
        if self.status != "active" or self.time_limit is None:
            return False
        now = time.time() if now is None else now
        if self.time_left(now) <= 0:
            self._lose("Time's up!", self.round_start + self.time_limit)
            return True
        return False

    def submit_guess(self, raw: object, now: Optional[float] = None) -> GuessResult:
        """Process one guess. Invalid input never consumes an attempt."""
        now = time.time() if now is None else now
        if self.status != "active":
            return GuessResult(False, "This game is already finished.", over=True)
        if self.check_timeout(now):
            return GuessResult(False, "Time's up!", over=True)

        value, error = self.parse_guess(raw)
        if error:
            return GuessResult(False, error)

        previous = self.guesses[-1]["guess"] if self.guesses else None
        if value == self.secret:
            entry = {
                "n": len(self.guesses) + 1, "guess": value, "direction": "correct",
                "closeness": None, "temperature": None, "proximity": 1.0,
                "lines": [{"icon": "✅", "text": "Correct!", "tone": "success"}],
            }
            self.guesses.append(entry)
            cleared = self._win_round(now)
            return GuessResult(True, correct=True, entry=entry, over=self.is_over, round_cleared=cleared)

        entry = build_feedback(self.secret, value, previous, self.difficulty, self.low, self.high)
        entry["n"] = len(self.guesses) + 1
        self.guesses.append(entry)
        if self.max_attempts is not None and len(self.guesses) >= self.max_attempts:
            self._lose("Out of attempts", now)
        return GuessResult(True, entry=entry, over=self.is_over)

    def request_hint(self, kind: str) -> tuple[bool, str]:
        """Spend a hint token. Returns ``(ok, text_or_error)``."""
        if self.status != "active":
            return False, "The game is over."
        if kind not in HINT_KINDS:
            return False, "Unknown hint."
        if any(h["kind"] == kind for h in self.hints_given):
            return False, "You already used that hint this round."
        if self.tokens_left is not None and self.tokens_left <= 0:
            return False, "No hint tokens left."

        if kind == "parity":
            text = f"The secret number is {'even' if self.secret % 2 == 0 else 'odd'}."
        elif kind == "prime":
            text = f"The secret number is {'prime' if is_prime(self.secret) else 'not prime'}."
        else:
            lo, hi = self.known_range()
            if hi - lo + 1 < 4:
                return False, "Too few numbers remain for this hint. You are very close!"
            mid = (lo + hi) // 2
            if self.secret <= mid:
                text = f"The secret is in the lower half of what is left: between {lo} and {mid}."
            else:
                text = f"The secret is in the upper half of what is left: between {mid + 1} and {hi}."

        if self.tokens_left is not None:
            self.tokens_left -= 1
            self.hints_paid += 1
        self.hints_given.append({"kind": kind, "text": text})
        return True, text

    def give_up(self, now: Optional[float] = None) -> None:
        """End the game early. Practice sessions end as 'Quit', others as a loss."""
        if self.status != "active":
            return
        now = time.time() if now is None else now
        if self.mode == "Practice":
            self._bank_round()
            self.status, self.end_time, self.end_reason = "quit", now, "Practice session ended"
        else:
            self._lose("You gave up", now)

    # ---- internal transitions --------------------------------------------
    def _win_round(self, now: float) -> bool:
        """Score the round. Returns True when a Challenge round was cleared."""
        round_time = max(now - self.round_start, 0.0)
        bd = scoring.calculate_score(
            self.mode, self.difficulty, len(self.guesses), self.max_attempts,
            round_time, self.time_limit, self.streak, self.hints_paid, self.round_no,
        )
        self.breakdown = bd
        self.total_score += bd.total
        self.rounds_completed += 1
        self.round_log.append(
            {
                "round": self.round_no, "difficulty": self.difficulty,
                "attempts": len(self.guesses), "time": round(round_time, 1),
                "score": bd.total, "breakdown": bd,
            }
        )
        self._bank_round()
        if self.mode == "Challenge" and self.rounds_completed < self.rounds_total:
            self.banner = f"Round {self.round_no} cleared for {bd.total:,} points. Difficulty goes up!"
            self.round_no += 1
            self._begin_round(CHALLENGE_ROUNDS[self.round_no - 1], now)
            return True
        self.status, self.end_time, self.end_reason = "won", now, "You guessed it!"
        return False

    def _lose(self, reason: str, now: float) -> None:
        self._bank_round()
        self.status, self.end_time, self.end_reason = "lost", now, reason

    # ---- persistence ------------------------------------------------------
    def to_record(self) -> dict:
        """Flat dictionary ready to be stored by ``database.save_game``."""
        return {
            "game_uid": self.uid,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "range_min": self.low,
            "range_max": self.high,
            "attempts_used": self.total_attempts,
            "max_attempts": self.max_attempts,
            "score": self.total_score if self.ranked else 0,
            "time_taken": round(self.elapsed(), 1),
            "result": self.result,
            "rounds_completed": self.rounds_completed,
            "hints_used": self.total_hints,
            "secret_number": self.secret,
        }
