"""End-to-end smoke tests that drive the real Streamlit app with AppTest.

Run from the project root:  python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

_TMP = tempfile.TemporaryDirectory()
os.environ["GAME_DB_PATH"] = os.path.join(_TMP.name, "ui_test.db")

from streamlit.testing.v1 import AppTest  # noqa: E402

import database as db  # noqa: E402
from components import ui  # noqa: E402


def new_app() -> AppTest:
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)
    at.run()
    return at


def button(at, label=None, key=None):
    for b in at.button:
        if (key and b.key == key) or (label and b.label == label):
            return b
    raise AssertionError(f"button not found: {label or key}")


def sign_in(at, name="Tester1"):
    at.text_input[0].input(name)
    button(at, "Start playing").click()
    at.run()
    return at


def go(at, page):
    at.radio(key="nav").set_value(page)
    at.run()


class AppFlowTests(unittest.TestCase):
    def test_full_flow(self):
        at = new_app()
        self.assertFalse(at.exception, at.exception)

        # invalid username is rejected, valid one signs in
        at.text_input[0].input("x!")
        button(at, "Start playing").click()
        at.run()
        self.assertIsNone(at.session_state["player_id"] if "player_id" in at.session_state else None)
        sign_in(at, "Tester1")
        self.assertEqual(at.session_state["username"], "Tester1")

        # every page renders without errors
        for page in ui.PAGES:
            go(at, page)
            self.assertFalse(at.exception, f"{page}: {at.exception}")

        # play a classic game and win
        go(at, ui.PLAY)
        button(at, key="start_btn").click()
        at.run()
        game = at.session_state["game"]
        game.secret = 42
        at.text_input[0].input("abc")
        button(at, "Guess").click()
        at.run()
        self.assertEqual(at.session_state["game"].attempts_used, 0)  # invalid input is free
        at.text_input[0].input("10")
        button(at, "Guess").click()
        at.run()
        self.assertEqual(at.session_state["game"].attempts_used, 1)
        at.text_input[0].input("42")
        button(at, "Guess").click()
        at.run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(at.session_state["game"].won)
        self.assertTrue(at.session_state["game"].saved)

        # saved to SQLite, visible on every page
        player = db.find_player("tester1")
        self.assertEqual(len(db.get_games(player["id"])), 1)
        self.assertEqual(db.get_player_stats(player["id"])["wins"], 1)
        for page in (ui.LEADERBOARD, ui.ANALYTICS, ui.HISTORY, ui.ACHIEVEMENTS, ui.HOME):
            go(at, page)
            self.assertFalse(at.exception, f"{page}: {at.exception}")

        # restart (play again) gives a fresh game and does not duplicate the record
        go(at, ui.PLAY)
        button(at, key="again_btn").click()
        at.run()
        self.assertFalse(at.session_state["game"].is_over)
        self.assertEqual(len(db.get_games(player["id"])), 1)

    def test_modes_and_hints(self):
        at = sign_in(new_app(), "Modes1")
        go(at, ui.PLAY)
        for mode in ("Timed", "Survival", "Challenge", "Practice", "Classic"):
            at.radio(key="setup_mode").set_value(mode)
            at.run()
            button(at, key="start_btn").click()
            at.run()
            self.assertFalse(at.exception, f"{mode}: {at.exception}")
            self.assertEqual(at.session_state["game"].mode, mode)
            if mode == "Practice":
                button(at, key="hint_parity_1").click()
                at.run()
                self.assertEqual(len(at.session_state["game"].hints_given), 1)
            button(at, key="give_up_btn").click()
            at.run()
            self.assertTrue(at.session_state["game"].is_over)
            button(at, key="setup_btn").click()
            at.run()

    def test_settings_actions(self):
        at = sign_in(new_app(), "Settings1")
        go(at, ui.SETTINGS)
        button(at, key="theme_light").click()
        at.run()
        self.assertEqual(at.session_state["theme"], "light")
        self.assertTrue(button(at, key="clear_btn").disabled)
        at.checkbox(key="confirm_clear").check()
        at.run()
        self.assertFalse(button(at, key="clear_btn").disabled)
        button(at, key="clear_btn").click()
        at.run()
        self.assertFalse(at.exception, at.exception)
        at.text_input(key="w_rename").input("Renamed1")
        button(at, key="rename_btn").click()
        at.run()
        self.assertEqual(at.session_state["username"], "Renamed1")


if __name__ == "__main__":
    unittest.main()
