"""Storage. Every query in the app goes through connect().

With Turso settings (online), data lives in Turso's hosted SQLite. Without them,
it lives in the local file database.db.
"""
import os
import sqlite3
import tomllib
from contextlib import contextmanager
from pathlib import Path

from . import turso

ROOT = Path(__file__).parent.parent
DATABASE_FILE = Path(os.environ.get("DATABASE_FILE", ROOT / "database.db"))


def setting(name):
    """From the environment, or from .streamlit/secrets.toml when running locally."""
    if value := os.environ.get(name):
        return value
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if secrets.exists():
        value = tomllib.loads(secrets.read_text(encoding="utf-8")).get(name)
        return str(value) if value else None
    return None


# DATABASE_FILE wins, so tests always use their own temporary file.
TURSO = None if "DATABASE_FILE" in os.environ else (setting("TURSO_DATABASE_URL"), setting("TURSO_AUTH_TOKEN"))
if TURSO and not all(TURSO):
    TURSO = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    passwordHash TEXT NOT NULL,
    role TEXT NOT NULL,
    department TEXT,
    office TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    tokenHash TEXT PRIMARY KEY,
    userId TEXT NOT NULL REFERENCES users (id),
    expiresAt TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reports (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    district TEXT NOT NULL,
    place TEXT NOT NULL,
    address TEXT NOT NULL,
    department TEXT NOT NULL,
    office TEXT NOT NULL,
    urgency TEXT NOT NULL,
    description TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    image TEXT,
    status TEXT NOT NULL CHECK (status IN ('Attention', 'Progress', 'Escalated', 'Resolved')),
    initialDueAt TEXT NOT NULL,
    dueAt TEXT NOT NULL,
    resolvedAt TEXT,
    createdAt TEXT NOT NULL,
    updatedAt TEXT NOT NULL,
    userId TEXT REFERENCES users (id),
    sample INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS reports_user ON reports (userId);

CREATE TABLE IF NOT EXISTS auditLogs (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    timestamp TEXT NOT NULL,
    actorId TEXT,
    action TEXT NOT NULL,
    entityType TEXT NOT NULL,
    entityId TEXT,
    metadata TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reportEvents (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    reportNumber INTEGER NOT NULL REFERENCES reports (number),
    timestamp TEXT NOT NULL,
    actorId TEXT REFERENCES users (id),
    kind TEXT NOT NULL,
    fromStatus TEXT,
    toStatus TEXT,
    note TEXT
);
CREATE INDEX IF NOT EXISTS reportEvents_report ON reportEvents (reportNumber, sequence)
"""

# Columns added after the first release. upgrade() adds any that an existing database lacks,
# so data already in Turso or database.db is kept.
ADDED_COLUMNS = {
    "users": {"active": "INTEGER NOT NULL DEFAULT 1", "language": "TEXT NOT NULL DEFAULT 'en'"},
    "reports": {"outcome": "TEXT", "afterImage": "TEXT", "confirmedAt": "TEXT"},
}
# Notes on the tables: reports.image holds a data URL; the public reference is CS-<number>;
# sessions keep only a hash of each sign-in token. (No semicolons in comments: the Turso
# client splits the schema on them.)


def _open():
    if TURSO:
        return turso.Connection(*TURSO)
    db = sqlite3.connect(DATABASE_FILE, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def connect(write=False):
    """Commits when the block succeeds and rolls back when it raises.

    write=True takes the write lock first, so a check and the insert that
    depends on it cannot interleave with another visitor's.
    """
    db = _open()
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()


def insert(db, table, **values):
    """Table and column names come from this codebase, never from visitors."""
    marks = ", ".join("?" * len(values))
    return db.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", list(values.values())).lastrowid


def create_tables():
    """Creates missing tables and columns. Safe to run on every start."""
    db = _open()
    try:
        db.executescript(SCHEMA)
        for table, columns in ADDED_COLUMNS.items():
            existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
            for name, definition in columns.items():
                if name not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
    finally:
        db.close()
