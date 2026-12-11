"""
End-to-end UI test using Streamlit's AppTest. Run:  python -m unittest discover -s tests -v
Uses a temporary data file, so your real contacts.json is never touched.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_TMP = tempfile.TemporaryDirectory()
DATA = Path(_TMP.name) / "contacts.json"
os.environ["CONTACT_BOOK_DATA_FILE"] = str(DATA)  # must be set before the app imports the manager

from streamlit.testing.v1 import AppTest  # noqa: E402


def nav(at, page_label):
    at.radio(key="nav").set_value(page_label).run()
    assert not at.exception, [e.value for e in at.exception]


def fill_add_form(at, **values):
    # NOTE: form values are only sent together with the submit click, so no run() here.
    n = at.session_state["add_nonce"]
    mapping = dict(name="add_name", phone="add_phone", email="add_email", company="add_company",
                   job_title="add_job", address="add_addr", notes="add_notes")
    for field, value in values.items():
        key = f"{mapping[field]}_{n}"
        (at.text_area if field == "notes" else at.text_input)(key=key).set_value(value)
    return at


class AppFlow(unittest.TestCase):
    def test_full_flow(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(at.exception)

        # every page renders without errors
        for label in list(at.radio(key="nav").options):
            nav(at, label)

        # empty export / view show empty states, not errors
        nav(at, "📇  View Contacts")
        self.assertIn("No contacts yet", " ".join(m.value for m in at.markdown))

        # add: validation failure
        nav(at, "➕  Add Contact")
        fill_add_form(at, name="", phone="abc")
        at.button[0].click().run()
        self.assertTrue(at.error)

        # add: success
        fill_add_form(at, name="Asha Rao", phone="+91 90000 11111", email="asha@example.com",
                      company="Initech")
        at.button[0].click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.success, "success message expected")
        self.assertEqual(json.loads(DATA.read_text(encoding="utf-8"))[0]["name"], "Asha Rao")

        # add: duplicate rejected
        nav(at, "➕  Add Contact")
        fill_add_form(at, name="Someone Else", phone="090000-11111")
        at.button[0].click().run()
        self.assertTrue(any("Duplicate" in e.value for e in at.error))

        # view (cards + table), search
        nav(at, "📇  View Contacts")
        self.assertIn("Asha Rao", " ".join(m.value for m in at.markdown))
        at.radio(key="view_mode").set_value("Table").run()
        self.assertTrue(at.dataframe)
        nav(at, "🔍  Search Contacts")
        at.text_input(key="search_query").set_value("initech").run()
        self.assertIn("Asha Rao", " ".join(m.value for m in at.markdown))
        at.text_input(key="search_query").set_value("zzzz").run()
        self.assertIn("No matches", " ".join(m.value for m in at.markdown))

        # edit
        nav(at, "✏️  Edit Contact")
        cid = json.loads(DATA.read_text(encoding="utf-8"))[0]["id"]
        at.text_input(key=f"e_company_{cid}").set_value("Umbrella Corp")
        at.button[0].click().run()
        self.assertEqual(json.loads(DATA.read_text(encoding="utf-8"))[0]["company"], "Umbrella Corp")

        # export page offers a download button
        nav(at, "⬇️  Export Contacts")
        self.assertTrue(at.get("download_button"))

        # delete with confirmation
        nav(at, "🗑️  Delete Contact")
        at.button(key="danger_ask").click().run()
        self.assertTrue(at.warning)
        self.assertEqual(len(json.loads(DATA.read_text(encoding="utf-8"))), 1)  # nothing deleted yet
        at.button(key="danger_confirm").click().run()
        self.assertEqual(json.loads(DATA.read_text(encoding="utf-8")), [])
        self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
