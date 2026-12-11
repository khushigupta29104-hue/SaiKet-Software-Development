"""Unit tests for validators and the data layer.  Run:  python -m unittest discover -s tests -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import contact_manager as cm  # noqa: E402
from utils import validators as v  # noqa: E402


def sample(**over):
    data = dict(name="Test User", phone="+91 98765 43210", email="test@example.com",
                company="Acme", job_title="Dev", address="Somewhere", category="Friends", notes="")
    data.update(over)
    return data


class ValidatorTests(unittest.TestCase):
    def test_email(self):
        for ok in ("a@b.co", "first.last+tag@sub.example.org"):
            self.assertTrue(v.is_valid_email(ok), ok)
        for bad in ("", "plain", "a@b", "a@@b.com", "a b@c.com", "a..b@c.com", "@c.com"):
            self.assertFalse(v.is_valid_email(bad), bad)

    def test_phone(self):
        for ok in ("+91 98765 43210", "(555) 123-4567", "9876543210", "020 7946 0958"):
            self.assertTrue(v.is_valid_phone(ok), ok)
        for bad in ("", "12345", "abcdefghij", "+1234567890123456789", "98765-abc-43"):
            self.assertFalse(v.is_valid_phone(bad), bad)

    def test_name_and_required(self):
        self.assertFalse(v.is_valid_name("1234"))
        self.assertTrue(v.validate_contact(sample(name="")))
        self.assertTrue(v.validate_contact(sample(phone="", email="")))
        self.assertFalse(v.validate_contact(sample(phone="", email="a@b.com")))
        self.assertTrue(v.validate_contact(sample(category="Nope")))


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "contacts.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_auto_create_and_persistence(self):
        self.assertEqual(cm.load_contacts(self.path), [])
        self.assertTrue(self.path.exists())
        ok, _ = cm.add_contact(sample(), self.path)
        self.assertTrue(ok)
        again = cm.load_contacts(self.path)  # simulates an application restart
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["name"], "Test User")
        self.assertEqual(len(again[0]["id"]), 32)

    def test_corrupted_file_is_recovered(self):
        self.path.write_text("{ not json", encoding="utf-8")
        self.assertEqual(cm.load_contacts(self.path), [])
        self.assertIsNotNone(cm.pop_warning())
        self.assertEqual(len(list(Path(self.tmp.name).glob("contacts.corrupted-*.json"))), 1)
        self.assertEqual(json.loads(self.path.read_text()), [])

    def test_wrong_json_shape_is_recovered(self):
        self.path.write_text('{"a": 1}', encoding="utf-8")
        self.assertEqual(cm.load_contacts(self.path), [])
        cm.pop_warning()

    def test_duplicates(self):
        cm.add_contact(sample(), self.path)
        ok, msg = cm.add_contact(sample(name="Other", email="x@y.com", phone="098765-43210"), self.path)
        self.assertFalse(ok)
        self.assertIn("phone", msg)
        ok, msg = cm.add_contact(sample(name="Other", phone="+1 555 000 1111", email="TEST@example.com"), self.path)
        self.assertFalse(ok)
        self.assertIn("email", msg)
        self.assertEqual(len(cm.load_contacts(self.path)), 1)

    def test_update_and_delete(self):
        cm.add_contact(sample(), self.path)
        cm.add_contact(sample(name="Second", phone="+1 555 000 1111", email="two@example.com"), self.path)
        first, second = cm.load_contacts(self.path)
        ok, msg = cm.update_contact(first["id"], sample(phone=second["phone"]), self.path)
        self.assertFalse(ok)  # clashes with the other contact
        ok, _ = cm.update_contact(first["id"], sample(name="Renamed", company="NewCo"), self.path)
        self.assertTrue(ok)  # keeping its own phone/email is not a duplicate
        self.assertEqual(cm.get_contact(cm.load_contacts(self.path), first["id"])["company"], "NewCo")
        ok, _ = cm.delete_contact(first["id"], self.path)
        self.assertTrue(ok)
        self.assertEqual([c["name"] for c in cm.load_contacts(self.path)], ["Second"])
        self.assertFalse(cm.delete_contact("missing", self.path)[0])

    def test_search_stats_export(self):
        cm.add_contact(sample(name="Alice Ray", company="Globex", category="Professional"), self.path)
        cm.add_contact(sample(name="Bob Lee", phone="+44 7700 900123", email="bob@mail.com",
                              company="globex", category="Family"), self.path)
        cm.add_contact(sample(name="Zoë Ünal", phone="", email="zoe@mail.com", company="", category="Friends"), self.path)
        contacts = cm.load_contacts(self.path)
        self.assertEqual(len(cm.search_contacts(contacts, "alice")), 1)
        self.assertEqual(len(cm.search_contacts(contacts, "98765 43210", "Phone")), 1)
        self.assertEqual(len(cm.search_contacts(contacts, "BOB@mail", "Email")), 1)
        self.assertEqual(len(cm.search_contacts(contacts, "globex", "Company")), 2)
        self.assertEqual(len(cm.search_contacts(contacts, "", category="Family")), 1)
        stats = cm.get_statistics(contacts)
        self.assertEqual((stats["total"], stats["companies"], stats["with_phone"], stats["with_email"]), (3, 1, 2, 3))
        self.assertEqual(stats["recent_count"], 3)
        data = cm.export_csv(contacts)
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn("Zoë Ünal", data.decode("utf-8-sig"))
        self.assertEqual(cm.sort_contacts(contacts, "Name (Z-A)")[0]["name"], "Zoë Ünal")


if __name__ == "__main__":
    unittest.main()
