"""SQLite persistence layer.

* All SQL uses parameterised queries (``?`` placeholders).
* Every public function raises ``DatabaseError`` on failure, so the UI can show
  a friendly message instead of a traceback.
* ``save_game`` is idempotent: a unique ``game_uid`` stops duplicate score
  submissions even if a button is pressed twice.
* Only a username is stored, nothing else personal.

Tables: players, games (history), leaderboard (aggregates), achievements.
"""
from __future__ import annotations

import functools
import logging
import os
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import achievements as ach

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("GAME_DB_PATH", BASE_DIR / "database" / "game_data.db"))

USERNAME_RE = re.compile(r"[A-Za-z0-9_-]+")
RESERVED_NAMES = {"admin", "administrator", "system", "root", "computer", "null", "none"}


class DatabaseError(Exception):
    """Raised when a database operation fails."""


class UsernameError(ValueError):
    """Raised for an invalid or already-taken username."""


def set_db_path(path: str | os.PathLike) -> None:
    """Point the module at another database file (used by the tests)."""
    global DB_PATH
    DB_PATH = Path(path)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def _transaction():
    """Explicit write transaction (rolled back automatically on error)."""
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise


def _guard(fn):
    """Convert low-level sqlite3 errors into ``DatabaseError``."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except sqlite3.Error as exc:
            logger.exception("Database error in %s", fn.__name__)
            raise DatabaseError("The database could not complete that request. Please try again.") from exc

    return wrapper


SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at     TEXT NOT NULL,
    current_streak INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS games (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    game_uid         TEXT NOT NULL UNIQUE,
    player_id        INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    username         TEXT NOT NULL,
    mode             TEXT NOT NULL,
    difficulty       TEXT NOT NULL,
    range_min        INTEGER NOT NULL,
    range_max        INTEGER NOT NULL,
    attempts_used    INTEGER NOT NULL,
    max_attempts     INTEGER,
    score            INTEGER NOT NULL CHECK (score >= 0),
    time_taken       REAL NOT NULL CHECK (time_taken >= 0),
    result           TEXT NOT NULL CHECK (result IN ('Win', 'Loss', 'Quit')),
    rounds_completed INTEGER NOT NULL DEFAULT 0,
    hints_used       INTEGER NOT NULL DEFAULT 0,
    secret_number    INTEGER,
    played_at        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id, id DESC);
CREATE TABLE IF NOT EXISTS leaderboard (
    player_id             INTEGER PRIMARY KEY REFERENCES players(id) ON DELETE CASCADE,
    games_played          INTEGER NOT NULL DEFAULT 0,
    total_wins            INTEGER NOT NULL DEFAULT 0,
    total_score           INTEGER NOT NULL DEFAULT 0,
    best_score            INTEGER NOT NULL DEFAULT 0,
    best_streak           INTEGER NOT NULL DEFAULT 0,
    fastest_win           REAL,
    min_attempts_win      INTEGER,
    expert_wins           INTEGER NOT NULL DEFAULT 0,
    challenge_completions INTEGER NOT NULL DEFAULT 0,
    updated_at            TEXT
);
CREATE TABLE IF NOT EXISTS achievements (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id   INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    achievement TEXT NOT NULL,
    unlocked_at TEXT NOT NULL,
    UNIQUE (player_id, achievement)
);
"""


@_guard
def init_db() -> None:
    """Create the tables if they do not exist (safe to call repeatedly)."""
    with _connect() as conn:
        conn.executescript(SCHEMA)


# --------------------------------------------------------------------------- #
# Players
# --------------------------------------------------------------------------- #
def validate_username(raw: str) -> tuple[bool, str]:
    """Return ``(True, cleaned_name)`` or ``(False, error_message)``."""
    name = (raw or "").strip()
    if len(name) < 3 or len(name) > 16:
        return False, "Username must be 3 to 16 characters long."
    if not USERNAME_RE.fullmatch(name):
        return False, "Use only letters, numbers, underscores and hyphens."
    if name.lower() in RESERVED_NAMES:
        return False, "That username is reserved. Please choose another."
    return True, name


@_guard
def get_or_create_player(raw_name: str) -> dict:
    """Return the player row for ``raw_name`` (case-insensitive), creating it once."""
    ok, name = validate_username(raw_name)
    if not ok:
        raise UsernameError(name)
    with _transaction() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO players (username, created_at) VALUES (?, ?)", (name, _now())
        )
        row = conn.execute("SELECT * FROM players WHERE username = ?", (name,)).fetchone()
        conn.execute("INSERT OR IGNORE INTO leaderboard (player_id) VALUES (?)", (row["id"],))
        return dict(row)


@_guard
def get_player(player_id: int) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
        return dict(row) if row else None


@_guard
def find_player(raw_name: str) -> dict | None:
    """Look up an existing player without creating one."""
    with _connect() as conn:
        row = conn.execute("SELECT * FROM players WHERE username = ?", ((raw_name or "").strip(),)).fetchone()
        return dict(row) if row else None


@_guard
def rename_player(player_id: int, raw_name: str) -> str:
    """Rename a player. Raises ``UsernameError`` if invalid or taken."""
    ok, name = validate_username(raw_name)
    if not ok:
        raise UsernameError(name)
    with _transaction() as conn:
        taken = conn.execute(
            "SELECT id FROM players WHERE username = ? AND id != ?", (name, player_id)
        ).fetchone()
        if taken:
            raise UsernameError("That username is already taken.")
        conn.execute("UPDATE players SET username = ? WHERE id = ?", (name, player_id))
        conn.execute("UPDATE games SET username = ? WHERE player_id = ?", (name, player_id))
    return name


# --------------------------------------------------------------------------- #
# Saving games
# --------------------------------------------------------------------------- #
@dataclass
class SaveResult:
    inserted: bool
    new_achievements: list = field(default_factory=list)


@_guard
def save_game(player_id: int, rec: dict) -> SaveResult:
    """Store a finished game and update streak, leaderboard and achievements.

    Everything happens in one transaction. If ``rec['game_uid']`` was already
    stored the call does nothing and returns ``inserted=False``.
    """
    with _transaction() as conn:
        player = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
        if player is None:
            raise DatabaseError("Player not found.")
        if rec["result"] not in ("Win", "Loss", "Quit"):
            raise DatabaseError("Invalid game result.")
        if conn.execute("SELECT 1 FROM games WHERE game_uid = ?", (rec["game_uid"],)).fetchone():
            return SaveResult(False)  # already saved: ignore duplicate submission
        cur = conn.execute(
            """INSERT INTO games
               (game_uid, player_id, username, mode, difficulty, range_min, range_max,
                attempts_used, max_attempts, score, time_taken, result, rounds_completed,
                hints_used, secret_number, played_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                rec["game_uid"], player_id, player["username"], rec["mode"], rec["difficulty"],
                rec["range_min"], rec["range_max"], int(rec["attempts_used"]), rec["max_attempts"],
                max(int(rec["score"]), 0), max(float(rec["time_taken"]), 0.0), rec["result"],
                int(rec["rounds_completed"]), int(rec["hints_used"]), rec["secret_number"], _now(),
            ),
        )
        if rec["mode"] == "Practice":
            return SaveResult(True)  # practice is never ranked

        conn.execute("INSERT OR IGNORE INTO leaderboard (player_id) VALUES (?)", (player_id,))
        lb = dict(conn.execute("SELECT * FROM leaderboard WHERE player_id = ?", (player_id,)).fetchone())
        won = rec["result"] == "Win"

        streak = player["current_streak"] + 1 if won else 0
        lb["games_played"] += 1
        lb["total_wins"] += int(won)
        lb["total_score"] += max(int(rec["score"]), 0)
        lb["best_score"] = max(lb["best_score"], int(rec["score"]))
        lb["best_streak"] = max(lb["best_streak"], streak)
        if won:
            t = float(rec["time_taken"])
            lb["fastest_win"] = t if lb["fastest_win"] is None else min(lb["fastest_win"], t)
            if rec["mode"] != "Challenge":
                a = int(rec["attempts_used"])
                lb["min_attempts_win"] = a if lb["min_attempts_win"] is None else min(lb["min_attempts_win"], a)
            if rec["difficulty"] == "Expert":
                lb["expert_wins"] += 1
            if rec["mode"] == "Challenge":
                lb["challenge_completions"] += 1
        lb["updated_at"] = _now()

        conn.execute("UPDATE players SET current_streak = ? WHERE id = ?", (streak, player_id))
        conn.execute(
            """UPDATE leaderboard SET games_played=?, total_wins=?, total_score=?, best_score=?,
               best_streak=?, fastest_win=?, min_attempts_win=?, expert_wins=?,
               challenge_completions=?, updated_at=? WHERE player_id=?""",
            (
                lb["games_played"], lb["total_wins"], lb["total_score"], lb["best_score"],
                lb["best_streak"], lb["fastest_win"], lb["min_attempts_win"], lb["expert_wins"],
                lb["challenge_completions"], lb["updated_at"], player_id,
            ),
        )

        have = {r["achievement"] for r in conn.execute(
            "SELECT achievement FROM achievements WHERE player_id = ?", (player_id,))}
        stats = _stats_from_row(lb, streak)
        unlocked = ach.newly_unlocked(stats, have)
        for item in unlocked:
            conn.execute(
                "INSERT OR IGNORE INTO achievements (player_id, achievement, unlocked_at) VALUES (?, ?, ?)",
                (player_id, item.key, _now()),
            )
        return SaveResult(True, unlocked)


# --------------------------------------------------------------------------- #
# Reading statistics
# --------------------------------------------------------------------------- #
def _stats_from_row(lb: dict, current_streak: int) -> dict:
    played = lb["games_played"]
    wins = lb["total_wins"]
    return {
        "games_played": played,
        "wins": wins,
        "losses": played - wins,
        "win_pct": round(100 * wins / played, 1) if played else 0.0,
        "total_score": lb["total_score"],
        "best_score": lb["best_score"],
        "current_streak": current_streak,
        "best_streak": lb["best_streak"],
        "fastest_win": lb["fastest_win"],
        "min_attempts_win": lb["min_attempts_win"],
        "expert_wins": lb["expert_wins"],
        "challenge_completions": lb["challenge_completions"],
    }


@_guard
def get_player_stats(player_id: int) -> dict:
    """Aggregate statistics (ranked games only) for one player."""
    with _connect() as conn:
        row = conn.execute(
            """SELECT l.*, p.current_streak FROM players p
               LEFT JOIN leaderboard l ON l.player_id = p.id WHERE p.id = ?""",
            (player_id,),
        ).fetchone()
    if row is None:
        row_dict = {
            "games_played": 0, "total_wins": 0, "total_score": 0, "best_score": 0, "best_streak": 0,
            "fastest_win": None, "min_attempts_win": None, "expert_wins": 0,
            "challenge_completions": 0, "current_streak": 0,
        }
    else:
        row_dict = dict(row)
        for key in ("games_played", "total_wins", "total_score", "best_score", "best_streak",
                    "expert_wins", "challenge_completions"):
            row_dict[key] = row_dict[key] or 0
    return _stats_from_row(row_dict, row_dict["current_streak"])


@_guard
def get_unlocked_achievements(player_id: int) -> dict[str, str]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT achievement, unlocked_at FROM achievements WHERE player_id = ?", (player_id,)
        ).fetchall()
    return {r["achievement"]: r["unlocked_at"] for r in rows}


@_guard
def get_games(player_id: int, limit: int | None = None) -> pd.DataFrame:
    """A player's game history as a DataFrame, newest first."""
    sql = "SELECT * FROM games WHERE player_id = ? ORDER BY id DESC"
    params: tuple = (player_id,)
    if limit is not None:
        sql += " LIMIT ?"
        params = (player_id, int(limit))
    with _connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)


# Whitelisted leaderboard orderings (never interpolate user input into SQL).
_BOARDS = {
    "total": ("l.total_score DESC, l.total_wins DESC", "l.games_played > 0"),
    "score": ("l.best_score DESC, l.total_score DESC", "l.best_score > 0"),
    "fastest": ("l.fastest_win ASC, l.total_wins DESC", "l.fastest_win IS NOT NULL"),
    "wins": ("l.total_wins DESC, l.total_score DESC", "l.total_wins > 0"),
    "streak": ("l.best_streak DESC, l.total_wins DESC", "l.best_streak > 0"),
}


@_guard
def get_leaderboard(board: str = "total", limit: int = 10) -> pd.DataFrame:
    """Top players for one of: total, score, fastest, wins, streak."""
    if board not in _BOARDS:
        raise DatabaseError("Unknown leaderboard.")
    order, where = _BOARDS[board]
    sql = f"""SELECT p.username, l.games_played, l.total_wins, l.total_score, l.best_score,
                     l.best_streak, l.fastest_win
              FROM leaderboard l JOIN players p ON p.id = l.player_id
              WHERE {where}
              ORDER BY {order}, p.username COLLATE NOCASE ASC LIMIT ?"""  # noqa: S608 - fixed whitelist
    with _connect() as conn:
        return pd.read_sql_query(sql, conn, params=(int(limit),))


@_guard
def get_player_rank(player_id: int) -> int | None:
    """Rank by total score (None if the player has no ranked games)."""
    with _connect() as conn:
        me = conn.execute(
            "SELECT total_score, games_played FROM leaderboard WHERE player_id = ?", (player_id,)
        ).fetchone()
        if not me or me["games_played"] == 0:
            return None
        better = conn.execute(
            "SELECT COUNT(*) AS n FROM leaderboard WHERE games_played > 0 AND total_score > ?",
            (me["total_score"],),
        ).fetchone()
        return better["n"] + 1


# --------------------------------------------------------------------------- #
# Data management
# --------------------------------------------------------------------------- #
@_guard
def clear_history(player_id: int) -> int:
    """Delete a player's saved games only. Returns the number deleted."""
    with _transaction() as conn:
        return conn.execute("DELETE FROM games WHERE player_id = ?", (player_id,)).rowcount


@_guard
def reset_player_stats(player_id: int) -> None:
    """Wipe history, leaderboard entry, streak and achievements for a player."""
    with _transaction() as conn:
        conn.execute("DELETE FROM games WHERE player_id = ?", (player_id,))
        conn.execute("DELETE FROM achievements WHERE player_id = ?", (player_id,))
        conn.execute("DELETE FROM leaderboard WHERE player_id = ?", (player_id,))
        conn.execute("INSERT INTO leaderboard (player_id) VALUES (?)", (player_id,))
        conn.execute("UPDATE players SET current_streak = 0 WHERE id = ?", (player_id,))
