"""A small client for Turso, the hosted SQLite service, over its HTTP API.

It offers the parts of Python's sqlite3 that this project uses, so database.py
can hand it to the services unchanged. Statements in one connection share a
Turso "stream", which keeps BEGIN ... COMMIT transactions together.

Every request is a trip over the internet, so statements whose answer is not needed
(the opening PRAGMA and BEGIN) wait and travel with the next statement, and COMMIT
travels with the request that closes the stream.
"""
import base64

import httpx

_client = httpx.Client(timeout=30)  # Shared, so connections to Turso are reused.


class TursoError(Exception):
    pass


def _encode(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": str(int(value))}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    if isinstance(value, bytes):
        return {"type": "blob", "base64": base64.b64encode(value).decode()}
    return {"type": "text", "value": str(value)}


def _decode(cell):
    kind = cell["type"]
    if kind == "null":
        return None
    if kind == "integer":
        return int(cell["value"])
    if kind == "float":
        return float(cell["value"])
    if kind == "blob":
        return base64.b64decode(cell["base64"])
    return cell["value"]


class Row(tuple):
    """Readable by position or by column name, like sqlite3.Row."""

    def __new__(cls, values, names):
        row = super().__new__(cls, values)
        row._index = {name: position for position, name in enumerate(names)}
        return row

    def __getitem__(self, key):
        return super().__getitem__(self._index[key] if isinstance(key, str) else key)

    def keys(self):
        return list(self._index)


# Sent with the next statement instead of on their own.
DEFERRED = {"PRAGMA FOREIGN_KEYS = ON", "BEGIN", "BEGIN IMMEDIATE"}
ENDING = {"COMMIT", "ROLLBACK", "END"}
EMPTY_RESULT = {"cols": [], "rows": []}


class Cursor:
    def __init__(self, result):
        names = [column["name"] for column in result["cols"]]
        self._rows = [Row([_decode(cell) for cell in row], names) for row in result["rows"]]
        rowid = result.get("last_insert_rowid")
        self.lastrowid = int(rowid) if rowid is not None else None
        self.rowcount = result.get("affected_row_count", -1)

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows

    def __iter__(self):
        return iter(self.fetchall())


class Connection:
    def __init__(self, url, token):
        self._url = url.replace("libsql://", "https://", 1).rstrip("/") + "/v2/pipeline"
        self._headers = {"Authorization": f"Bearer {token}"}
        self._baton = None
        self._pending = []  # Deferred statements not sent yet
        self.in_transaction = False

    def _send(self, requests):
        answer = _client.post(self._url, headers=self._headers, json={"baton": self._baton, "requests": requests})
        if answer.status_code != 200:
            raise TursoError(f"Turso answered {answer.status_code}: {answer.text[:300]}")
        data = answer.json()
        self._baton = data.get("baton")
        return data["results"]

    def execute(self, sql, parameters=()):
        statement = {"type": "execute", "stmt": {"sql": sql, "args": [_encode(value) for value in parameters]}}
        normalized = " ".join(sql.split()).upper()
        command = normalized.split(" ", 1)[0]
        if normalized in DEFERRED:
            self._pending.append(statement)
            self.in_transaction = self.in_transaction or command == "BEGIN"
            return Cursor(EMPTY_RESULT)

        ending = command in ENDING
        if ending and self.in_transaction is False and not self._baton:
            return Cursor(EMPTY_RESULT)  # Nothing was ever sent, so there is nothing to end.
        requests = [*self._pending, statement, *([{"type": "close"}] if ending else [])]
        self._pending = []
        if ending:
            self.in_transaction = False
        results = self._send(requests)
        if ending:
            self._baton = None
        for result in results:
            if result["type"] == "error":
                raise TursoError(result["error"]["message"])
        return Cursor(results[len(requests) - (2 if ending else 1)]["response"]["result"])

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def close(self):
        self._pending = []
        if self._baton:
            try:
                self._send([{"type": "close"}])
            except (TursoError, httpx.HTTPError):
                pass  # The stream expires on its own.
            self._baton = None
