"""Runs the service tests through the Turso client, against a stand-in for Turso's
HTTP API that stores data in a local SQLite file. Run with: python -m unittest"""
import base64
import itertools
import json
import sqlite3
import unittest
from unittest import mock

import httpx

from tests.test_services import ServiceTests  # Also points DATABASE_FILE at a temporary file.

from civicsignal import database, services, turso  # noqa: E402


def to_value(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    if isinstance(value, bytes):
        return {"type": "blob", "base64": base64.b64encode(value).decode()}
    return {"type": "text", "value": value}


def from_value(cell):
    kind = cell["type"]
    if kind == "null":
        return None
    if kind == "integer":
        return int(cell["value"])
    if kind == "blob":
        return base64.b64decode(cell["base64"])
    return cell["value"]


class FakeTurso:
    """Each baton is a stream with its own SQLite connection, as in Turso."""

    def __init__(self):
        self.streams = {}
        self.batons = (f"baton-{n}" for n in itertools.count())

    def __call__(self, request):
        assert request.headers["Authorization"] == "Bearer secret-token"
        assert str(request.url) == "https://civicsignal-test.turso.io/v2/pipeline"
        body = json.loads(request.content)
        stream = self.streams.pop(body["baton"], None) if body["baton"] else None
        stream = stream or sqlite3.connect(database.DATABASE_FILE, timeout=10, isolation_level=None)
        results = []
        for item in body["requests"]:
            if item["type"] == "close":
                stream.close()
                stream = None
                results.append({"type": "ok", "response": {"type": "close"}})
                continue
            try:
                cursor = stream.execute(item["stmt"]["sql"], [from_value(cell) for cell in item["stmt"]["args"]])
                rows = cursor.fetchall()
                results.append({"type": "ok", "response": {"type": "execute", "result": {
                    "cols": [{"name": column[0]} for column in cursor.description or []],
                    "rows": [[to_value(value) for value in row] for row in rows],
                    "affected_row_count": max(cursor.rowcount, 0),
                    "last_insert_rowid": str(cursor.lastrowid) if cursor.lastrowid is not None else None}}})
            except sqlite3.Error as error:
                results.append({"type": "error", "error": {"message": str(error)}})
        baton = None
        if stream:
            baton = next(self.batons)
            self.streams[baton] = stream
        return httpx.Response(200, json={"baton": baton, "results": results})


class TursoServiceTests(ServiceTests):
    def setUp(self):
        fake = FakeTurso()
        self.addCleanup(lambda: [stream.close() for stream in fake.streams.values()])
        patches = [
            mock.patch.object(turso, "_client", httpx.Client(transport=httpx.MockTransport(fake))),
            mock.patch.object(database, "TURSO", ("libsql://civicsignal-test.turso.io", "secret-token")),
            mock.patch.object(services, "TURSO", None),  # Keep the demo staff that the shared tests sign in with.
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        super().setUp()

    def test_errors_and_values_come_back_intact(self):
        connection = database._open()
        self.assertIsInstance(connection, turso.Connection)
        try:
            row = connection.execute("SELECT ? AS n, ? AS f, ? AS t, ? AS b, ? AS z", [7, 1.5, "தமிழ்", b"\x00\x01", None]).fetchone()
            self.assertEqual((row["n"], row["f"], row["t"], row["b"], row[4]), (7, 1.5, "தமிழ்", b"\x00\x01", None))
            with self.assertRaises(turso.TursoError):
                connection.execute("SELECT * FROM missing_table")
        finally:
            connection.close()


class OnlineStaffTests(unittest.TestCase):
    def accounts(self, settings, online=True):
        with mock.patch.object(services, "TURSO", ("url", "token") if online else None), \
                mock.patch.object(services, "setting", lambda name: settings.get(name)):
            return services._staff_accounts()

    def test_demo_passwords_never_go_online(self):
        self.assertEqual(self.accounts({}), [])
        self.assertEqual(self.accounts({"CIVICSIGNAL_ENV": "production"}, online=False), [])
        self.assertEqual(len(self.accounts({}, online=False)), 2)

    def test_admin_comes_from_private_settings(self):
        [admin] = self.accounts({"ADMIN_EMAIL": " Boss@Example.test ", "ADMIN_PASSWORD": "long enough pass"})
        self.assertEqual(admin[1:4], ("boss@example.test", "long enough pass", "admin"))
        with self.assertRaisesRegex(RuntimeError, "12 characters"):
            self.accounts({"ADMIN_EMAIL": "a@b.test", "ADMIN_PASSWORD": "short"})


if __name__ == "__main__":
    unittest.main()
