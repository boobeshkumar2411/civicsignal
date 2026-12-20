"""Run with: python -m unittest"""
import base64
import unittest

from fastapi.testclient import TestClient

from tests.test_services import SPOT, picture  # Also points DATABASE_FILE at a temporary file.

import api  # noqa: E402
from civicsignal import database  # noqa: E402


class ApiTests(unittest.TestCase):
    def setUp(self):
        database.DATABASE_FILE.unlink(missing_ok=True)
        api.failed_logins.clear()
        self.client = TestClient(api.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.person = self.join("person@example.test")

    def join(self, email):
        answer = self.client.post("/api/register", json={"name": "Test Person", "email": email, "password": "password1"})
        self.assertEqual(answer.status_code, 201)
        return {"Authorization": f"Bearer {answer.json()['token']}"}

    def expect(self, status, code, answer):
        self.assertEqual((answer.status_code, answer.json()["code"]), (status, code))

    def test_public_reading(self):
        reports = self.client.get("/api/reports").json()["reports"]
        self.assertEqual(len(reports), 5)
        self.assertTrue(all(report["description"] is None and not report["hasPhoto"] for report in reports))
        self.assertEqual(self.client.get("/api/reports/cs-1042").json()["report"]["type"], "Pothole")
        self.expect(404, "not_found", self.client.get("/api/reports/CS-9"))
        self.expect(400, "bad_reference", self.client.get("/api/reports/nonsense"))
        self.assertIn("leaflet", self.client.get("/map/").text)

    def test_reporting_with_a_photo(self):
        body = {**SPOT, "urgency": "High", "photo": base64.b64encode(picture()).decode()}
        self.expect(401, "sign_in", self.client.post("/api/reports", json=body))
        created = self.client.post("/api/reports", json=body, headers=self.person)
        self.assertEqual(created.status_code, 201)
        report = created.json()["report"]
        self.assertEqual((report["id"], report["hasPhoto"], report["description"]), ("CS-1043", True, "Deep hole"))
        duplicate = self.client.post("/api/reports", json=body, headers=self.person)
        self.expect(409, "duplicate", duplicate)
        self.assertEqual(duplicate.json()["reference"], "CS-1043")
        self.assertEqual(len(self.client.get("/api/my-reports", headers=self.person).json()["reports"]), 1)

        photo = "/api/reports/CS-1043/photo"
        self.assertTrue(self.client.get(photo, headers=self.person).json()["photo"].startswith("data:image/jpeg"))
        self.expect(401, "sign_in", self.client.get(photo))
        self.expect(404, "not_found", self.client.get(photo, headers=self.join("other@example.test")))

    def test_bad_requests(self):
        for change in ({"latitude": None}, {"description": "x" * 1001}, {"type": "Other"}):
            self.expect(400, "invalid", self.client.post("/api/reports", json={**SPOT, **change}, headers=self.person))
        self.expect(400, "location_required", self.client.post("/api/reports", json={**SPOT, "latitude": 900}, headers=self.person))
        for photo in ("not base64!", base64.b64encode(b"<svg>").decode()):
            self.expect(400, "bad_photo", self.client.post("/api/reports", json={**SPOT, "photo": photo}, headers=self.person))
        self.expect(413, "bad_photo", self.client.post("/api/reports", content=b"x" * (api.MAX_BODY + 1), headers=self.person))

    def test_signing_in_and_out(self):
        def login(email, password):
            return self.client.post("/api/login", json={"email": email, "password": password})
        answer = login("Person@example.test", "password1")
        self.assertEqual(answer.json()["user"], {"name": "Test Person", "email": "person@example.test"})
        headers = {"Authorization": f"Bearer {answer.json()['token']}"}
        self.assertEqual(self.client.get("/api/me", headers=headers).status_code, 200)
        self.client.post("/api/logout", headers=headers)
        self.expect(401, "sign_in", self.client.get("/api/me", headers=headers))
        self.expect(403, "staff_account", login("admin@civicsignal.local", "Admin@123"))
        for _ in range(api.MAX_FAILED_LOGINS):
            self.expect(401, "wrong_login", login("person@example.test", "wrong"))
        self.expect(429, "too_many", login("person@example.test", "password1"))


if __name__ == "__main__":
    unittest.main()
