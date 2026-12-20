"""Run with: python -m unittest"""
import io
import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from PIL import Image

_folder = tempfile.TemporaryDirectory()
os.environ["DATABASE_FILE"] = str(Path(_folder.name) / "test.db")

from civicsignal import database, services  # noqa: E402  (needs DATABASE_FILE first)
from civicsignal.domain import DEPARTMENTS, DISTRICTS, ISSUES  # noqa: E402
from civicsignal.services import ServiceError  # noqa: E402

SPOT = {"type": "Pothole", "district": "Salem", "latitude": 11.66, "longitude": 78.14, "description": "Deep hole"}


def picture(kind="PNG", size=(40, 30)):
    data = io.BytesIO()
    Image.new("RGB", size, "red").save(data, kind)
    return data.getvalue()


class ServiceTests(unittest.TestCase):
    def setUp(self):
        database.DATABASE_FILE.unlink(missing_ok=True)
        services.set_up()
        self.admin = services.authenticate("admin@civicsignal.local", "Admin@123")
        self.officer = services.authenticate("officer@civicsignal.local", "Officer@123")
        self.citizen = services.register("Test Person", "Person@Example.test", "password1")

    def refuse(self, message, action, *args, **kwargs):
        with self.assertRaisesRegex(ServiceError, message):
            action(*args, **kwargs)

    def test_setup_is_repeatable_and_shows_every_status(self):
        services.set_up()
        self.assertEqual({r.status for r in services.public_reports()}, {"Escalated", "Attention", "Progress", "Resolved"})
        self.assertEqual(len(services.public_reports()), 5)
        self.assertEqual(len(DISTRICTS), 38)

    def test_accounts(self):
        self.assertEqual(self.citizen["role"], "citizen")
        self.assertNotIn("passwordHash", self.citizen)
        self.refuse("already exists", services.register, "Someone", "person@example.test", "password1")
        self.refuse("at least 8", services.register, "Someone", "a@b.test", "short")
        self.refuse("incorrect", services.authenticate, "person@example.test", "wrong")
        self.refuse("incorrect", services.authenticate, "nobody@example.test", "password1")

    def test_sessions(self):
        token = services.start_session(self.citizen)
        self.assertEqual(services.user_for_token(token), self.citizen)
        self.assertIsNone(services.user_for_token("made-up"))
        with database.connect(write=True) as db:
            self.assertNotEqual(db.execute("SELECT tokenHash FROM sessions").fetchone()[0], token)
            db.execute("UPDATE sessions SET expiresAt = '2020-01-01T00:00:00.000Z'")
        self.assertIsNone(services.user_for_token(token))
        token = services.start_session(self.citizen)
        services.end_session(token, self.citizen)
        self.assertIsNone(services.user_for_token(token))

    def test_every_issue_is_routed_with_its_deadline(self):
        for (kind, issue), (urgency, hours) in zip(ISSUES.items(), [("Standard", 24), ("High", 12), ("Safety critical", 4), ("High", 12), ("Standard", 24)]):
            report = services.create_report(self.citizen, **{**SPOT, "type": kind}, urgency=urgency)
            self.assertEqual(report.department, issue.department)
            self.assertEqual(report.due_at - report.created_at, timedelta(hours=hours))
        self.assertEqual(report.id, "CS-1047")
        self.assertEqual(len(DEPARTMENTS), 4)

    def test_invalid_reports_are_refused(self):
        self.refuse("sign in", services.create_report, None, **SPOT)
        for field, value, message in (("type", "Other", "fixing"), ("district", "Paris", "district"), ("latitude", None, "location"),
                                      ("latitude", float("nan"), "location"), ("longitude", 500, "location"), ("description", "  ", "Describe")):
            self.refuse(message, services.create_report, self.citizen, **{**SPOT, field: value})

    def test_duplicates(self):
        first = services.create_report(self.citizen, **SPOT)
        near = {**SPOT, "latitude": 11.661}
        self.refuse(first.id, services.create_report, self.citizen, **near)
        services.create_report(self.citizen, **{**near, "type": "Waste"})
        services.set_status(self.admin, first.id, "Resolved")
        services.create_report(self.citizen, **near)

    def test_private_fields_and_photos(self):
        photo = services.prepare_photo(picture())
        report = services.create_report(self.citizen, **{**SPOT, "type": "Waste"}, photo=photo)
        stranger = services.register("Other Person", "other@example.test", "password1")
        for viewer in (None, stranger, self.officer):  # The officer works for another department.
            self.assertIsNone(services.get_report(report.id, viewer).description)
            self.assertFalse(services.get_report(report.id, viewer).has_photo)
            self.assertIsNone(services.get_photo(report.id, viewer))
        for viewer in (self.citizen, self.admin):
            self.assertEqual(services.get_report(report.id, viewer).description, "Deep hole")
            self.assertEqual(services.get_photo(report.id, viewer), photo)
        self.assertTrue(all(r.description is None for r in services.public_reports()))

    def test_photos_are_checked_shrunk_and_stripped(self):
        self.refuse("could not be read", services.prepare_photo, b"<svg onload=alert(1)>")
        source, exif = io.BytesIO(), Image.Exif()
        exif[0x010F] = "PhoneMaker"
        Image.new("RGB", (3000, 1500)).save(source, "JPEG", exif=exif)
        with Image.open(io.BytesIO(services.prepare_photo(source.getvalue()))) as result:
            self.assertEqual(result.size, (1600, 800))
            self.assertFalse(result.getexif())

    def test_status_changes(self):
        self.assertEqual(services.get_report("CS-1040").status, "Escalated")
        self.assertEqual(services.set_status(self.admin, "CS-1040", "Progress").deadline_label, "2d left")
        self.assertEqual(services.set_status(self.admin, "CS-1040", "Resolved").status, "Resolved")
        for user in (None, self.citizen, self.officer):
            self.refuse("sign in|access", services.set_status, user, "CS-1040", "Progress")
        self.refuse("valid status", services.set_status, self.admin, "CS-1040", "Nonsense")
        self.assertEqual(services.activity(self.admin)[0]["metadata"], {"from": "Progress", "to": "Resolved"})

    def test_staff_views(self):
        self.assertEqual([r.status for r in services.staff_reports(self.admin)], ["Escalated", "Attention", "Progress", "Resolved", "Resolved"])
        self.assertEqual({r.department for r in services.staff_reports(self.officer)}, {self.officer["department"]})
        self.assertEqual(services.staff_reports({**self.admin, "role": "super_admin"})[0].id, "CS-1040")
        self.refuse("access", services.staff_reports, self.citizen)
        self.refuse("access", services.activity, self.officer)

    def test_statistics(self):
        self.assertEqual(services.stats(), {"open": 3, "near_deadline": 0, "average_days": 1.4, "on_time_percent": 50})
        with database.connect(write=True) as db:
            db.execute("DELETE FROM reportEvents")
            db.execute("DELETE FROM reports")
        self.assertIsNone(services.stats()["average_days"])

    def test_tracking_messages(self):
        self.assertEqual(services.get_report(" cs-1042 ").id, "CS-1042")
        self.refuse("like CS-1042", services.get_report, "1042; DROP TABLE reports")
        self.refuse("No complaint found", services.get_report, "CS-9")


if __name__ == "__main__":
    unittest.main()
