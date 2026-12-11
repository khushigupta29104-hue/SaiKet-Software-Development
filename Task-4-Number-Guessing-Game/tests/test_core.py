"""Unit tests for scoring, game logic, achievements, database and analytics.

Run from the project root:  python -m unittest discover -s tests -v
"""
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import achievements
import analytics
import database as db
import game_logic as gl
import scoring
from theme import THEMES


class ScoringTests(unittest.TestCase):
    def test_never_negative_and_floor(self):
        bd = scoring.calculate_score("Classic", "Easy", 10, 10, 9999, hints_paid=50)
        self.assertGreaterEqual(bd.total, round(100 * scoring.MIN_WIN_RATIO))

    def test_practice_scores_zero(self):
        self.assertEqual(scoring.calculate_score("Practice", "Expert", 1, None, 1).total, 0)

    def test_difficulty_increases_score(self):
        totals = [scoring.calculate_score("Classic", d, 3, 10, 30).total for d in gl.DIFFICULTY_ORDER]
        self.assertEqual(totals, sorted(totals))

    def test_timed_speed_bonus(self):
        fast = scoring.calculate_score("Timed", "Medium", 4, 7, 5, 60)
        slow = scoring.calculate_score("Timed", "Medium", 4, 7, 55, 60)
        self.assertGreater(fast.total, slow.total)

    def test_streak_and_cap(self):
        a = scoring.calculate_score("Classic", "Hard", 5, 10, 40, streak=0).total
        b = scoring.calculate_score("Classic", "Hard", 5, 10, 40, streak=5).total
        c = scoring.calculate_score("Classic", "Hard", 5, 10, 40, streak=50).total
        self.assertGreater(b, a)
        self.assertEqual(b, c)

    def test_hint_penalty_reduces(self):
        a = scoring.calculate_score("Classic", "Medium", 3, 7, 30).total
        b = scoring.calculate_score("Classic", "Medium", 3, 7, 30, hints_paid=2).total
        self.assertLess(b, a)

    def test_unknown_input(self):
        with self.assertRaises(ValueError):
            scoring.calculate_score("Nope", "Easy", 1, 5, 1)
        with self.assertRaises(ValueError):
            scoring.calculate_score("Classic", "Nope", 1, 5, 1)


class HintTests(unittest.TestCase):
    def test_prime(self):
        primes = [n for n in range(1, 30) if gl.is_prime(n)]
        self.assertEqual(primes, [2, 3, 5, 7, 11, 13, 17, 19, 23, 29])

    def test_hints_always_truthful(self):
        rng = random.Random(7)
        for difficulty, cfg in gl.DIFFICULTIES.items():
            for _ in range(300):
                secret = rng.randint(cfg["low"], cfg["high"])
                guess = rng.randint(cfg["low"], cfg["high"])
                prev = rng.choice([None, rng.randint(cfg["low"], cfg["high"])])
                if guess == secret:
                    continue
                fb = gl.build_feedback(secret, guess, prev, difficulty, cfg["low"], cfg["high"])
                self.assertEqual(fb["direction"], "high" if guess > secret else "low")
                texts = " ".join(l["text"] for l in fb["lines"])
                if fb["temperature"] == "warmer":
                    self.assertLess(abs(guess - secret), abs(prev - secret))
                if fb["temperature"] == "colder":
                    self.assertGreater(abs(guess - secret), abs(prev - secret))
                if cfg["distance"]:
                    import re
                    m = re.search(r"within (\d+)", texts)
                    if m:
                        self.assertLessEqual(abs(guess - secret), int(m.group(1)))
        # expert gets only direction
        fb = gl.build_feedback(500, 100, 200, "Expert", 1, 1000)
        self.assertEqual(len(fb["lines"]), 1)


class GameTests(unittest.TestCase):
    def make(self, mode="Classic", diff="Medium", secret=42, **kw):
        g = gl.Game(mode, diff, rng=random.Random(1), now=1000.0, **kw)
        g.secret = secret
        return g

    def test_secret_fixed_and_in_range(self):
        for diff, cfg in gl.DIFFICULTIES.items():
            for _ in range(50):
                g = gl.Game("Classic", diff)
                self.assertTrue(cfg["low"] <= g.secret <= cfg["high"])
        g = self.make()
        s = g.secret
        g.submit_guess("1", 1001)
        g.submit_guess("99", 1002)
        self.assertEqual(g.secret, s)

    def test_attempt_limits(self):
        expected = {"Easy": 10, "Medium": 7, "Hard": 10, "Expert": 10}
        for d, n in expected.items():
            self.assertEqual(gl.mode_attempts("Classic", d), n)
        self.assertIsNone(gl.mode_attempts("Practice", "Easy"))
        self.assertLess(gl.mode_attempts("Survival", "Medium"), 7)

    def test_validation_does_not_consume_attempts(self):
        g = self.make()
        for bad in ["", "abc", "4.5", "0", "101", "-3", "  "]:
            r = g.submit_guess(bad, 1001)
            self.assertFalse(r.ok, bad)
        self.assertEqual(g.attempts_used, 0)
        g.submit_guess("10", 1002)
        r = g.submit_guess("10", 1003)
        self.assertFalse(r.ok)
        self.assertEqual(g.attempts_used, 1)

    def test_win_flow_and_score(self):
        g = self.make(streak=2)
        g.submit_guess("50", 1005)
        r = g.submit_guess(" 42 ", 1010)
        self.assertTrue(r.correct and g.won)
        self.assertEqual(g.attempts_used, 2)
        self.assertGreater(g.total_score, 0)
        rec = g.to_record()
        self.assertEqual(rec["result"], "Win")
        self.assertEqual(rec["time_taken"], 10.0)
        self.assertFalse(g.submit_guess("42", 1011).ok)

    def test_loss_when_attempts_exhausted(self):
        g = self.make()
        for n in [1, 2, 3, 4, 5, 6, 7]:
            g.submit_guess(str(n), 1000 + n)
        self.assertEqual(g.status, "lost")
        self.assertEqual(g.to_record()["score"], 0)

    def test_timed_timeout(self):
        g = self.make("Timed", "Medium")
        self.assertEqual(g.time_limit, 60)
        self.assertAlmostEqual(g.time_left(1030), 30)
        r = g.submit_guess("42", 1061)
        self.assertFalse(r.ok)
        self.assertEqual(g.status, "lost")
        self.assertEqual(g.to_record()["time_taken"], 60.0)

    def test_practice_unlimited_and_unscored(self):
        g = self.make("Practice", "Easy", secret=25)
        for n in range(1, 21):
            if n != 25:
                g.submit_guess(str(n), 1000 + n)
        self.assertEqual(g.status, "active")
        ok, _ = g.request_hint("parity")
        self.assertTrue(ok)
        g.submit_guess("25", 1030)
        self.assertEqual(g.total_score, 0)
        g2 = self.make("Practice", "Easy")
        g2.give_up(1005)
        self.assertEqual(g2.result, "Quit")

    def test_challenge_progression(self):
        g = self.make("Challenge", "Easy")
        seen = []
        for i, d in enumerate(gl.CHALLENGE_ROUNDS):
            self.assertEqual(g.difficulty, d)
            seen.append(g.high)
            r = g.submit_guess(str(g.secret), 1000 + i)
            self.assertTrue(r.correct)
        self.assertEqual(seen, sorted(seen))
        self.assertTrue(g.won)
        self.assertEqual(g.rounds_completed, 4)
        self.assertEqual(g.to_record()["difficulty"], "Expert")

    def test_challenge_failure_keeps_partial_points(self):
        g = self.make("Challenge", "Easy")
        g.submit_guess(str(g.secret), 1002)
        partial = g.total_score
        while not g.is_over:
            wrong = 1 if g.secret != 1 else 2
            g.guesses  # noqa
            g.submit_guess(str(next(n for n in range(1, 101) if n != g.secret and all(x["guess"] != n for x in g.guesses))), 1010)
        self.assertEqual(g.status, "lost")
        self.assertEqual(g.total_score, partial)
        self.assertEqual(g.rounds_completed, 1)

    def test_hints_tokens(self):
        g = self.make("Classic", "Medium", secret=42)  # 2 tokens
        ok, text = g.request_hint("parity")
        self.assertTrue(ok)
        self.assertIn("even", text)
        self.assertFalse(g.request_hint("parity")[0])
        ok, text = g.request_hint("prime")
        self.assertIn("not prime", text)
        self.assertFalse(g.request_hint("half")[0])  # no tokens left
        g.submit_guess("42", 1010)
        self.assertEqual(g.breakdown.hint_penalty, 2 * round(200 * 0.1))
        e = self.make("Classic", "Expert")
        self.assertFalse(e.request_hint("parity")[0])
        s = self.make("Survival", "Easy")
        self.assertFalse(s.request_hint("parity")[0])

    def test_half_hint_is_consistent(self):
        for secret in (3, 40, 77, 100):
            g = self.make("Practice", "Medium", secret=secret)
            g.submit_guess("50" if secret != 50 else "49", 1001)
            ok, text = g.request_hint("half")
            self.assertTrue(ok)
            import re
            lo, hi = map(int, re.findall(r"between (\d+) and (\d+)", text)[0])
            self.assertTrue(lo <= secret <= hi)

    def test_give_up_ranked_is_loss(self):
        g = self.make()
        g.give_up(1005)
        self.assertEqual(g.result, "Loss")


class AchievementTests(unittest.TestCase):
    def test_progress(self):
        stats = {"wins": 1, "min_attempts_win": 1, "fastest_win": 12.0, "expert_wins": 2,
                 "best_streak": 5, "challenge_completions": 0, "games_played": 3}
        done = {r["key"] for r in achievements.evaluate(stats) if r["complete"]}
        self.assertEqual(done, {"first_win", "lucky_guess", "perfect_guess", "speed_master", "winning_streak"})
        self.assertEqual(len(achievements.ACHIEVEMENTS), 8)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db.set_db_path(os.path.join(self.tmp.name, "t.db"))
        db.init_db()

    def tearDown(self):
        self.tmp.cleanup()

    def rec(self, **kw):
        base = dict(game_uid=os.urandom(6).hex(), mode="Classic", difficulty="Easy", range_min=1, range_max=50,
                    attempts_used=1, max_attempts=10, score=300, time_taken=9.5, result="Win",
                    rounds_completed=1, hints_used=0, secret_number=7)
        base.update(kw)
        return base

    def test_username_validation_and_dedupe(self):
        for bad in ["", "ab", "a" * 17, "bad name", "x;DROP", "admin"]:
            self.assertFalse(db.validate_username(bad)[0], bad)
        a = db.get_or_create_player("Neo_1")
        b = db.get_or_create_player("neo_1")
        self.assertEqual(a["id"], b["id"])
        self.assertEqual(b["username"], "Neo_1")
        with self.assertRaises(db.UsernameError):
            db.get_or_create_player("!!")

    def test_save_updates_everything_once(self):
        p = db.get_or_create_player("Trinity")
        r = self.rec()
        res = db.save_game(p["id"], r)
        self.assertTrue(res.inserted)
        keys = {a.key for a in res.new_achievements}
        self.assertTrue({"first_win", "perfect_guess", "lucky_guess", "speed_master"} <= keys)
        self.assertFalse(db.save_game(p["id"], r).inserted)  # duplicate submission
        s = db.get_player_stats(p["id"])
        self.assertEqual((s["games_played"], s["wins"], s["best_score"], s["current_streak"]), (1, 1, 300, 1))
        self.assertEqual(len(db.get_games(p["id"])), 1)
        db.save_game(p["id"], self.rec(result="Loss", score=0))
        s = db.get_player_stats(p["id"])
        self.assertEqual((s["games_played"], s["current_streak"], s["best_streak"]), (2, 0, 1))

    def test_practice_not_ranked(self):
        p = db.get_or_create_player("Morpheus")
        db.save_game(p["id"], self.rec(mode="Practice", score=0))
        self.assertEqual(db.get_player_stats(p["id"])["games_played"], 0)
        self.assertEqual(len(db.get_games(p["id"])), 1)

    def test_leaderboards(self):
        for i, name in enumerate(["Anna", "Bobby", "Cyrus"]):
            p = db.get_or_create_player(name)
            db.save_game(p["id"], self.rec(score=100 * (i + 1), time_taken=30 - i * 5))
        top = db.get_leaderboard("total")
        self.assertEqual(list(top["username"]), ["Cyrus", "Bobby", "Anna"])
        self.assertEqual(list(db.get_leaderboard("fastest")["username"])[0], "Cyrus")
        for board in ("score", "wins", "streak"):
            self.assertEqual(len(db.get_leaderboard(board)), 3)
        with self.assertRaises(db.DatabaseError):
            db.get_leaderboard("x; DROP TABLE players")
        self.assertEqual(db.get_player_rank(db.get_or_create_player("Anna")["id"]), 3)

    def test_clear_reset_rename(self):
        p = db.get_or_create_player("Dana")
        db.save_game(p["id"], self.rec())
        db.clear_history(p["id"])
        self.assertEqual(len(db.get_games(p["id"])), 0)
        self.assertEqual(db.get_player_stats(p["id"])["games_played"], 1)
        db.reset_player_stats(p["id"])
        self.assertEqual(db.get_player_stats(p["id"])["games_played"], 0)
        self.assertEqual(db.get_unlocked_achievements(p["id"]), {})
        db.get_or_create_player("Eve")
        with self.assertRaises(db.UsernameError):
            db.rename_player(p["id"], "eve")
        self.assertEqual(db.rename_player(p["id"], "Dana2"), "Dana2")

    def test_persistence_across_connections(self):
        p = db.get_or_create_player("Persist")
        db.save_game(p["id"], self.rec())
        db.init_db()  # simulates an app restart
        self.assertEqual(len(db.get_games(db.get_or_create_player("persist")["id"])), 1)

    def test_check_constraints(self):
        p = db.get_or_create_player("Guard")
        with self.assertRaises(db.DatabaseError):
            db.save_game(p["id"], self.rec(result="Draw"))
        self.assertEqual(len(db.get_games(p["id"])), 0)


class AnalyticsTests(unittest.TestCase):
    def test_charts_build(self):
        tmp = tempfile.TemporaryDirectory()
        db.set_db_path(os.path.join(tmp.name, "a.db"))
        db.init_db()
        p = db.get_or_create_player("Chart")
        rng = random.Random(3)
        for i in range(14):
            db.save_game(p["id"], dict(
                game_uid=f"u{i}", mode=rng.choice(["Classic", "Timed", "Survival", "Challenge"]),
                difficulty=rng.choice(gl.DIFFICULTY_ORDER), range_min=1, range_max=100,
                attempts_used=rng.randint(1, 8), max_attempts=10, score=rng.randint(0, 500),
                time_taken=rng.uniform(5, 90), result=rng.choice(["Win", "Loss"]),
                rounds_completed=1, hints_used=0, secret_number=5))
        df = analytics.prepare(db.get_games(p["id"]))
        pal = THEMES["dark"]
        for fn in (analytics.games_vs_won, analytics.win_loss_distribution, analytics.score_progression,
                   analytics.performance_by_difficulty, analytics.mode_performance):
            self.assertIsNotNone(fn(df, pal).to_dict())
        analytics.average_attempts(df, pal)
        self.assertTrue(analytics.insights(df))
        self.assertTrue(analytics.prepare(db.get_games(p["id"]).head(0)).empty)
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
