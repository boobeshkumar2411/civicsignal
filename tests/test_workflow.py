"""The three roles working on a report. Run with: python -m unittest"""
import sqlite3
import unittest
from datetime import timedelta
from unittest import mock

from tests.test_services import SPOT, picture  # Also points DATABASE_FILE at a temporary file.

from civicsignal import database, notify, services  # noqa: E402
from civicsignal.services import ServiceError  # noqa: E402

ROADS, WATER = "Roads & Transport Department", "Water & Drainage Department"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        database.DATABASE_FILE.unlink(missing_ok=True)
        services.set_up()
        sent = mock.patch.object(notify, "report_event")
        self.emails = sent.start()
        self.addCleanup(sent.stop)
        self.admin = services.authenticate("admin@civicsignal.local", "Admin@123")
        self.officer = services.authenticate("officer@civicsignal.local", "Officer@123")  # Roads & Transport
        self.resident = services.register("Resident Person", "resident@example.test", "password1", "ta")
        self.report = services.create_report(self.resident, **SPOT)  # A pothole: Roads & Transport

    def refuse(self, code, action, *args, **kwargs):
        with self.assertRaises(ServiceError) as caught:
            action(*args, **kwargs)
        self.assertEqual(caught.exception.code, code, str(caught.exception))

    def kinds(self, user=None):
        return [event["kind"] for event in services.history(self.report.id, user)]

    def resolved_report(self):
        services.acknowledge(self.officer, self.report.id, "Team visits tomorrow")
        return services.resolve(self.officer, self.report.id, "Pothole filled", services.prepare_photo(picture()))

    # ---------- Officer ----------

    def test_officer_acknowledges_and_resolves(self):
        working = services.acknowledge(self.officer, self.report.id, "Team visits tomorrow")
        self.assertEqual((working.status, working.deadline_label), ("Progress", "2d left"))
        done = services.resolve(self.officer, self.report.id, "Pothole filled", services.prepare_photo(picture()))
        self.assertEqual(done.status, "Resolved")
        self.assertTrue(done.has_after_photo)
        self.assertIsNotNone(services.get_after_photo(self.report.id))  # Public, like the status
        self.assertEqual(self.kinds(), ["created", "acknowledged", "resolved"])
        self.assertEqual([call.args[2] for call in self.emails.call_args_list], ["created", "acknowledged", "resolved"])
        self.assertEqual(self.emails.call_args.args[:2], ("resident@example.test", "ta"))
        self.assertEqual(self.emails.call_args.args[4], "Pothole filled")

    def test_resolving_and_rejecting_need_a_note(self):
        self.refuse("note_required", services.resolve, self.officer, self.report.id, " ")
        self.refuse("note_required", services.reject, self.officer, self.report.id, "")
        closed = services.reject(self.officer, self.report.id, "Duplicate of CS-1042")
        self.assertEqual((closed.status, closed.is_open, closed.can_respond), ("Rejected", False, False))
        self.refuse("wrong_status", services.acknowledge, self.officer, self.report.id)

    def test_officers_stay_in_their_department(self):
        water = services.create_report(self.resident, **{**SPOT, "type": "Water Supply"})
        for action, extra in ((services.acknowledge, ()), (services.resolve, ("Done",)), (services.reject, ("Not ours",))):
            self.refuse("no_access", action, self.officer, water.id, *extra)
        supervisor_id = services.create_staff(self.admin, name="Super Visor", email="sup@example.test", password="long password 1", role="supervisor")
        supervisor = services.authenticate("sup@example.test", "long password 1")
        self.assertEqual(supervisor["id"], supervisor_id)
        self.assertEqual(services.acknowledge(supervisor, water.id).status, "Progress")  # Supervisors handle every department

    def test_residents_cannot_act_as_officers(self):
        for action, extra in ((services.acknowledge, ()), (services.resolve, ("Done",)), (services.set_status, ("Resolved",)),
                              (services.reassign, (WATER,)), (services.list_staff, None)):
            args = (self.resident,) if extra is None else (self.resident, self.report.id, *extra)
            self.refuse("no_access", action, *args)
        self.refuse("no_access", services.set_status, self.officer, self.report.id, "Resolved")
        self.refuse("no_access", services.reassign, self.officer, self.report.id, WATER)

    # ---------- Resident ----------

    def test_resident_confirms_the_fix(self):
        self.resolved_report()
        self.assertTrue(services.get_report(self.report.id, self.resident).can_respond)
        self.refuse("no_access", services.confirm_fix, services.register("Other", "other@example.test", "password1"), self.report.id)
        confirmed = services.confirm_fix(self.resident, self.report.id)
        self.assertFalse(confirmed.can_respond)
        self.refuse("wrong_status", services.reopen, self.resident, self.report.id, "Still broken")

    def test_resident_reopens_within_seven_days(self):
        self.resolved_report()
        self.refuse("note_required", services.reopen, self.resident, self.report.id, "")
        again = services.reopen(self.resident, self.report.id, "Water is pooling again")
        self.assertEqual((again.status, again.has_after_photo), ("Attention", False))
        self.assertEqual(again.due_at - services.now() > timedelta(hours=23), True)
        self.assertEqual(self.kinds()[-1], "reopened")
        self.assertNotEqual(self.emails.call_args.args[2], "reopened")  # No email for the resident's own action

        self.resolved_report()
        with database.connect(write=True) as db:
            db.execute("UPDATE reports SET resolvedAt = ? WHERE number = ?",
                       [services.to_text(services.now() - timedelta(days=8)), int(self.report.id[3:])])
        self.refuse("wrong_status", services.reopen, self.resident, self.report.id, "Too late")

    def test_notes_and_names_are_private(self):
        self.resolved_report()
        public = services.history(self.report.id)
        self.assertTrue(all(event["note"] is None and event["actor"] is None for event in public))
        mine = services.history(self.report.id, self.resident)
        self.assertEqual([event["note"] for event in mine][1:], ["Team visits tomorrow", "Pothole filled"])
        self.assertTrue(all(event["actor"] is None for event in mine))  # Residents do not see staff names
        self.assertEqual(services.history(self.report.id, self.admin)[1]["actor"], "Demo Roads Officer")

    # ---------- Admin ----------

    def test_admin_overrides_and_reassigns(self):
        services.reject(self.officer, self.report.id, "Looks like a duplicate")
        reopened = services.set_status(self.admin, self.report.id, "Attention", "Not a duplicate after all")
        self.assertEqual(reopened.status, "Attention")
        moved = services.reassign(self.admin, self.report.id, WATER)
        self.assertEqual(moved.department, WATER)
        self.refuse("wrong_status", services.reassign, self.admin, self.report.id, WATER)
        self.refuse("no_access", services.acknowledge, self.officer, self.report.id)  # No longer Roads & Transport
        self.assertEqual(self.kinds()[-2:], ["status_changed", "reassigned"])
        self.assertIsNone(services.history(self.report.id, self.admin)[-1]["note"])  # No English-only note

    def test_sending_an_overdue_report_back_gives_a_fresh_deadline(self):
        with database.connect(write=True) as db:
            db.execute("UPDATE reports SET dueAt = '2020-01-01T00:00:00.000Z'")
        services.reject(self.officer, self.report.id, "Looks like a duplicate")
        self.assertEqual(services.set_status(self.admin, self.report.id, "Attention").status, "Attention")

    def test_staff_actions_use_the_saved_role_not_the_page_copy(self):
        staff_id = services.create_staff(self.admin, name="Old Copy", email="copy@example.test", password="long password 1",
                                         role="department_officer", department=ROADS)
        copy = services.authenticate("copy@example.test", "long password 1")  # What the page keeps for a minute
        services.update_staff(self.admin, staff_id, role="department_officer", department=WATER)
        self.refuse("no_access", services.acknowledge, copy, self.report.id)  # Moved away from Roads & Transport
        services.set_staff_active(self.admin, staff_id, False)
        self.refuse("account_disabled", services.acknowledge, copy, self.report.id)

    def test_admin_manages_staff(self):
        self.refuse("short_password", services.create_staff, self.admin, name="New Officer", email="new@example.test",
                    password="short", role="department_officer", department=ROADS)
        self.refuse("department_required", services.create_staff, self.admin, name="New Officer", email="new@example.test",
                    password="long password 1", role="department_officer")
        staff_id = services.create_staff(self.admin, name="New Officer", email="New@Example.test", password="long password 1",
                                         role="department_officer", department=ROADS)
        self.refuse("email_taken", services.create_staff, self.admin, name="Again", email="new@example.test",
                    password="long password 1", role="admin")
        officer = services.authenticate("new@example.test", "long password 1")
        token = services.start_session(officer)

        services.update_staff(self.admin, staff_id, role="department_officer", department=WATER)
        self.assertEqual(services.user_for_token(token)["department"], WATER)
        services.set_staff_active(self.admin, staff_id, False)
        self.assertIsNone(services.user_for_token(token))  # Signed out everywhere
        self.refuse("account_disabled", services.authenticate, "new@example.test", "long password 1")
        services.set_staff_active(self.admin, staff_id, True)
        services.reset_staff_password(self.admin, staff_id, "another long one")
        self.refuse("wrong_login", services.authenticate, "new@example.test", "long password 1")
        services.authenticate("new@example.test", "another long one")

        self.refuse("own_account", services.set_staff_active, self.admin, self.admin["id"], False)
        self.refuse("not_found", services.update_staff, self.admin, self.resident["id"], role="admin")  # Not staff
        self.assertIn("new@example.test", [person["email"] for person in services.list_staff(self.admin)])

    def test_everyone_changes_their_own_password(self):
        self.refuse("wrong_login", services.change_password, self.resident, "nope", "new password")
        services.change_password(self.resident, "password1", "new password")
        services.authenticate("resident@example.test", "new password")
        self.refuse("short_password", services.change_password, self.officer, "Officer@123", "only11chars")

    def test_language_is_remembered(self):
        services.set_language(self.resident, "kn")
        self.assertEqual(services.authenticate("resident@example.test", "password1")["language"], "kn")
        services.set_language(self.resident, "xx")
        self.assertEqual(services.authenticate("resident@example.test", "password1")["language"], "en")

    def test_statistics_leave_out_invalid_reports(self):
        before = services.stats()
        services.reject(self.officer, self.report.id, "Outside our area")
        after = services.stats()
        self.assertEqual(after["open"], before["open"] - 1)
        self.assertEqual(after["on_time_percent"], before["on_time_percent"])


class EmailTests(unittest.TestCase):
    report = mock.Mock(id="CS-1043", type="Pothole", status="Resolved")

    def test_every_language_and_event_has_text(self):
        for language in notify.TEXTS:
            self.assertEqual(set(notify.TEXTS[language]), set(notify.TEXTS["en"]), language)
            for kind in notify.EVENTS:
                subject, body = notify.compose(language, kind, self.report, "Filled")
                self.assertIn("CS-1043", subject + body)
        self.assertIsNone(notify.compose("en", "confirmed", self.report))

    def test_email_content(self):
        with mock.patch.object(notify, "setting", lambda name: {"APP_URL": "https://civicsignal-tn.streamlit.app/"}.get(name)):
            subject, body = notify.compose("ta", "resolved", self.report, "Pothole filled")
        self.assertIn("சாலைச் சேதம்", body)
        self.assertIn("Pothole filled", body)
        self.assertIn("https://civicsignal-tn.streamlit.app/track?ref=CS-1043", body)
        self.assertIn("7", body)

    def test_nothing_is_sent_without_settings(self):
        with mock.patch.object(notify, "setting", lambda name: None), mock.patch.object(notify.threading, "Thread") as thread:
            notify.report_event("a@b.test", "en", "created", self.report)
        thread.assert_not_called()

    def test_failed_email_never_raises(self):
        settings = {"EMAIL_ADDRESS": "app@gmail.com", "EMAIL_APP_PASSWORD": "abcd efgh"}
        with mock.patch.object(notify, "setting", settings.get), \
                mock.patch.object(notify.smtplib, "SMTP_SSL", side_effect=OSError("no network")):
            notify._send("a@b.test", "Subject", "Body")


class UpgradeTests(unittest.TestCase):
    def test_an_existing_database_gains_the_new_columns_and_keeps_its_data(self):
        database.DATABASE_FILE.unlink(missing_ok=True)
        old = sqlite3.connect(database.DATABASE_FILE)
        old.executescript("""CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            passwordHash TEXT NOT NULL, role TEXT NOT NULL, department TEXT, office TEXT);
            INSERT INTO users VALUES ('u1', 'Old User', 'old@example.test', 'x:y', 'citizen', NULL, NULL);""")
        old.close()
        services.set_up()
        with database.connect() as db:
            row = db.execute("SELECT name, active, language FROM users WHERE id = 'u1'").fetchone()
        self.assertEqual(tuple(row), ("Old User", 1, "en"))


if __name__ == "__main__":
    unittest.main()
