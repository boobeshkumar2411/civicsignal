"""Everything the app can do. Permissions are checked here, not in the pages.

Three kinds of people use CivicSignal:
- residents (role "citizen") report issues and follow their own reports,
- officers ("department_officer" for one department, "supervisor" for all) acknowledge,
  resolve or reject reports,
- admins manage staff accounts, oversee everything and correct mistakes.
"""
import base64
import hashlib
import hmac
import io
import json
import math
import re
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageOps, UnidentifiedImageError

from . import notify
from .database import TURSO, connect, create_tables, insert, setting
from .domain import (
    ADMIN_ROLES, CLOSED, DEFAULT_OFFICE, DEPARTMENTS, DISTRICTS, ISSUES, LANGUAGES, REOPEN_DAYS, STAFF_PASSWORD_LENGTH,
    STAFF_ROLE_LABELS, STAFF_ROLES, STATUS_LABELS, URGENCY_HOURS,
)

SESSION_DAYS = 7
NEAR_DEADLINE = timedelta(hours=8)
WORK_DAYS = 2  # Deadline given when work starts
DUPLICATE_RADIUS = 0.002  # degrees, roughly 200 m
MAX_AUDIT_LOGS = 5000
INDIA = timezone(timedelta(hours=5, minutes=30))


class ServiceError(Exception):
    """A problem to show to the visitor as written. The apps translate it by `code`."""

    def __init__(self, message, code="invalid", reference=None):
        super().__init__(message)
        self.code = code
        self.reference = reference


def now():
    return datetime.now(timezone.utc)


def to_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def to_moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


# ---------- Reports as the app sees them ----------

@dataclass(frozen=True)
class Report:
    """description is None and has_photo is False unless the viewer may see them."""
    id: str
    type: str
    district: str
    place: str
    address: str
    department: str
    urgency: str
    latitude: float
    longitude: float
    status: str  # Escalated, Attention, Progress, Resolved or Rejected
    due_at: datetime
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    confirmed_at: datetime | None
    sample: bool
    description: str | None
    has_photo: bool
    has_after_photo: bool
    is_mine: bool  # The viewer sent it

    @property
    def issue(self):
        return ISSUES[self.type]

    @property
    def status_label(self):
        return STATUS_LABELS[self.status]

    @property
    def is_open(self):
        return self.status not in CLOSED

    @property
    def can_respond(self):
        """The sender can still confirm the fix or reopen the report."""
        return (self.is_mine and self.status == "Resolved" and not self.confirmed_at and self.resolved_at is not None
                and now() - self.resolved_at <= timedelta(days=REOPEN_DAYS))

    @property
    def deadline_label(self):
        if self.status == "Escalated":
            return "Past deadline"
        if not self.is_open:
            return f"Closed {self.updated_at.astimezone(INDIA):%d %b}".replace(" 0", " ")
        hours = max(1, math.ceil((self.due_at - now()).total_seconds() / 3600))
        return f"{hours}h left" if hours <= 24 else f"{math.ceil(hours / 24)}d left"

    @property
    def reported_label(self):
        minutes = int((now() - self.created_at).total_seconds() // 60)
        if minutes < 1:
            return "Just now"
        if minutes < 60:
            return f"{minutes} min ago"
        return f"{minutes // 60}h ago" if minutes < 1440 else f"{minutes // 1440}d ago"


# Photos are large, so lists only learn whether one exists.
SELECT_REPORT = """SELECT number, type, district, place, address, department, urgency, description, latitude, longitude,
    image IS NOT NULL AS hasPhoto, afterImage IS NOT NULL AS hasAfterPhoto, status, outcome, dueAt, createdAt, updatedAt,
    resolvedAt, confirmedAt, userId, sample FROM reports"""


def _display_status(row):
    if row["status"] == "Resolved":
        return "Rejected" if row["outcome"] == "invalid" else "Resolved"
    return "Escalated" if to_moment(row["dueAt"]) < now() else row["status"]


def _report(row, user=None):
    private = _may_see_private(user, row)
    moment = lambda name: to_moment(row[name]) if row[name] else None  # noqa: E731
    return Report(
        id=f"CS-{row['number']}", type=row["type"], district=row["district"], place=row["place"], address=row["address"],
        department=row["department"], urgency=row["urgency"], latitude=row["latitude"], longitude=row["longitude"],
        status=_display_status(row), due_at=to_moment(row["dueAt"]), created_at=to_moment(row["createdAt"]),
        updated_at=to_moment(row["updatedAt"]), resolved_at=moment("resolvedAt"), confirmed_at=moment("confirmedAt"),
        sample=bool(row["sample"]), description=row["description"] if private else None,
        has_photo=private and bool(row["hasPhoto"]), has_after_photo=bool(row["hasAfterPhoto"]),
        is_mine=bool(user and row["userId"] == user["id"]),
    )


def _number(reference):
    match = re.fullmatch(r"CS-(\d{1,12})", reference.strip().upper())
    if not match:
        raise ServiceError("Enter a reference number like CS-1042.", "bad_reference")
    return int(match[1])


def _may_see_private(user, row):
    if not user:
        return False
    if user["role"] == "department_officer":
        return row["department"] == user["department"]
    return user["role"] in STAFF_ROLES or row["userId"] == user["id"]


def _may_handle(user, row):
    """Officers act on their own department; supervisors and admins on all."""
    return user["role"] in STAFF_ROLES and (user["role"] != "department_officer" or row["department"] == user["department"])


def _require(user, roles=None):
    if not user:
        raise ServiceError("Please sign in to continue.", "sign_in")
    if roles and user["role"] not in roles:
        raise ServiceError("Your account does not have access to this.", "no_access")


def _staff(user, roles=STAFF_ROLES):
    """The page reuses the signed-in person's details for up to a minute. Staff actions read them
    again, so a disabled officer, or one moved to another department, cannot act on the old ones."""
    _require(user)
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE id = ? AND active = 1", [user["id"]]).fetchone()
    if not row:
        raise ServiceError("This account has been disabled.", "account_disabled")
    user = _safe_user(row)
    _require(user, roles)
    return user


def _audit(db, actor_id, action, entity_type, entity_id, **metadata):
    last = insert(db, "auditLogs", id=str(uuid.uuid4()), timestamp=to_text(now()), actorId=actor_id, action=action,
                  entityType=entity_type, entityId=entity_id, metadata=json.dumps(metadata))
    db.execute("DELETE FROM auditLogs WHERE sequence <= ?", [last - MAX_AUDIT_LOGS])


def _event(db, number, actor_id, kind, before, after, note=""):
    """One step in a report's history, shown on its timeline."""
    insert(db, "reportEvents", reportNumber=number, timestamp=to_text(now()), actorId=actor_id, kind=kind,
           fromStatus=before, toStatus=after, note=note or None)
    _audit(db, actor_id, f"complaint.{kind}", "complaint", f"CS-{number}", **{"from": before, "to": after})


def _note(note, required, what="a note"):
    note = (note or "").strip()[:1000]
    if required and len(note) < 3:
        raise ServiceError(f"Write {what}.", "note_required")
    return note


# ---------- Accounts ----------

def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return f"{salt}:{hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1, dklen=64).hex()}"


def _password_matches(password, stored):
    return hmac.compare_digest(_hash_password(password, stored.split(":")[0]), stored)


def _safe_user(row):
    return {key: row[key] for key in ("id", "name", "email", "role", "department", "language")}


def _clean_email(email):
    email = email.strip().lower()[:190]
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ServiceError("Enter a valid email address.", "bad_email")
    return email


def _clean_language(language):
    return language if language in LANGUAGES else "en"


def register(name, email, password, language="en"):
    name, email = name.strip()[:120], _clean_email(email)
    if len(name) < 2:
        raise ServiceError("Enter your full name.", "name_required")
    if len(password) < 8:
        raise ServiceError("Use a password of at least 8 characters.", "short_password")
    user_id, password_hash = str(uuid.uuid4()), _hash_password(password)
    with connect(write=True) as db:
        if db.execute("SELECT 1 FROM users WHERE email = ?", [email]).fetchone():
            raise ServiceError("An account with this email already exists.", "email_taken")
        insert(db, "users", id=user_id, name=name, email=email, passwordHash=password_hash, role="citizen",
               office=DEFAULT_OFFICE, language=_clean_language(language))
        _audit(db, user_id, "auth.register", "user", user_id)
        return _safe_user(db.execute("SELECT * FROM users WHERE id = ?", [user_id]).fetchone())


def authenticate(email, password):
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email = ?", [email.strip().lower()]).fetchone()
    if not row or not _password_matches(password, row["passwordHash"]):
        raise ServiceError("Email or password is incorrect.", "wrong_login")
    if not row["active"]:
        raise ServiceError("This account has been disabled. Contact the administrator.", "account_disabled")
    with connect(write=True) as db:
        _audit(db, row["id"], "auth.login", "user", row["id"], role=row["role"])
    return _safe_user(row)


def set_language(user, language):
    """Also the language of the emails this person receives."""
    _require(user)
    with connect(write=True) as db:
        db.execute("UPDATE users SET language = ? WHERE id = ?", [_clean_language(language), user["id"]])


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(user):
    token = secrets.token_urlsafe(32)
    with connect(write=True) as db:
        db.execute("DELETE FROM sessions WHERE expiresAt < ?", [to_text(now())])
        insert(db, "sessions", tokenHash=_token_hash(token), userId=user["id"], expiresAt=to_text(now() + timedelta(days=SESSION_DAYS)))
    return token


def user_for_token(token):
    if not token:
        return None
    with connect() as db:
        row = db.execute("""SELECT users.* FROM sessions JOIN users ON users.id = userId
            WHERE tokenHash = ? AND expiresAt > ? AND users.active = 1""", [_token_hash(token), to_text(now())]).fetchone()
    return _safe_user(row) if row else None


def end_session(token, user):
    with connect(write=True) as db:
        db.execute("DELETE FROM sessions WHERE tokenHash = ?", [_token_hash(token)])
        _audit(db, user["id"], "auth.logout", "user", user["id"])


# ---------- Reading reports ----------

def public_reports():
    with connect() as db:
        return [_report(row) for row in db.execute(f"{SELECT_REPORT} ORDER BY number DESC")]


def my_reports(user):
    _require(user)
    with connect() as db:
        return [_report(row, user) for row in db.execute(f"{SELECT_REPORT} WHERE userId = ? ORDER BY number DESC", [user["id"]])]


def staff_reports(user):
    """Escalated first, then by nearest deadline, then closed reports with the latest first."""
    _require(user, STAFF_ROLES)
    with connect() as db:
        reports = [_report(row, user) for row in db.execute(SELECT_REPORT) if _may_see_private(user, row)]
    closed = sorted((r for r in reports if not r.is_open), key=lambda r: r.updated_at, reverse=True)
    still_open = sorted((r for r in reports if r.is_open), key=lambda r: (r.status != "Escalated", r.due_at))
    return still_open + closed


def _row(db, reference):
    row = db.execute(f"{SELECT_REPORT} WHERE number = ?", [_number(reference)]).fetchone()
    if not row:
        raise ServiceError(f"No complaint found with reference {reference.strip().upper()}.", "not_found")
    return row


def get_report(reference, user=None):
    """Private fields are included only when this user may see them."""
    with connect() as db:
        return _report(_row(db, reference), user)


def history(reference, user=None):
    """The report's steps, oldest first. Notes and names are only for the sender and staff."""
    with connect() as db:
        row = _row(db, reference)
        events = db.execute("""SELECT timestamp, kind, toStatus, note, users.name AS actor, users.role AS actorRole
            FROM reportEvents LEFT JOIN users ON users.id = actorId WHERE reportNumber = ? ORDER BY sequence""",
                            [row["number"]]).fetchall()
    private, staff = _may_see_private(user, row), bool(user and user["role"] in STAFF_ROLES)
    return [{"time": to_moment(event["timestamp"]), "kind": event["kind"], "status": event["toStatus"],
             "note": event["note"] if private else None, "actor": event["actor"] if staff else None,
             "by_staff": event["actorRole"] in STAFF_ROLES} for event in events]


def _image(data_url):
    return base64.b64decode(data_url.split(",", 1)[1]) if data_url else None


def get_photo(reference, user):
    """The sender's photo: bytes, or None when there is none or this user may not see it."""
    with connect() as db:
        row = db.execute("SELECT image, department, userId FROM reports WHERE number = ?", [_number(reference)]).fetchone()
    return _image(row["image"]) if row and _may_see_private(user, row) else None


def get_after_photo(reference):
    """The officer's photo of the finished work. Public, like the status."""
    with connect() as db:
        row = db.execute("SELECT afterImage FROM reports WHERE number = ?", [_number(reference)]).fetchone()
    return _image(row["afterImage"]) if row else None


def stats():
    with connect() as db:
        rows = db.execute("SELECT status, outcome, createdAt, dueAt, initialDueAt, resolvedAt FROM reports").fetchall()
    fixed = [row for row in rows if row["status"] == "Resolved" and row["outcome"] != "invalid"]
    still_open = [row for row in rows if row["status"] != "Resolved"]
    days = [(to_moment(row["resolvedAt"]) - to_moment(row["createdAt"])).total_seconds() / 86400 for row in fixed]
    on_time = sum(row["resolvedAt"] <= row["initialDueAt"] for row in fixed)
    remaining = [to_moment(row["dueAt"]) - now() for row in still_open]
    return {
        "open": len(still_open),
        "near_deadline": sum(timedelta(0) <= left <= NEAR_DEADLINE for left in remaining),
        # None means there is nothing to measure yet.
        "average_days": round(sum(days) / len(days), 1) if days else None,
        "on_time_percent": round(100 * on_time / len(fixed)) if fixed else None,
    }


# ---------- Reporting ----------

def prepare_photo(data):
    """Re-encodes the photo: this proves it is an image, limits its size and drops
    hidden data such as the GPS position phones store in pictures."""
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((1600, 1600))
            output = io.BytesIO()
            image.save(output, "JPEG", quality=85)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ServiceError("That photo could not be read. Use a JPG, PNG or WebP image.", "bad_photo") from None
    return output.getvalue()


def _data_url(photo):
    return "data:image/jpeg;base64," + base64.b64encode(photo).decode() if photo else None


def create_report(user, *, type, district, latitude, longitude, description, urgency="Standard", place="", photo=None):
    """`photo` is the output of prepare_photo()."""
    _require(user)
    description, place = description.strip()[:1000], place.strip()[:200]
    if type not in ISSUES:
        raise ServiceError("Choose what needs fixing.")
    if district not in DISTRICTS:
        raise ServiceError("Choose a Tamil Nadu district.")
    if not all(isinstance(value, (int, float)) and math.isfinite(value) for value in (latitude, longitude)) \
            or abs(latitude) > 90 or abs(longitude) > 180:
        raise ServiceError("Mark the location on the map.", "location_required")
    if not description:
        raise ServiceError("Describe the issue.", "description_required")
    if urgency not in URGENCY_HOURS:
        raise ServiceError("Choose how urgent it is.")

    place = place or f"{latitude:.5f}, {longitude:.5f}"
    moment = now()
    created, due = to_text(moment), to_text(moment + timedelta(hours=URGENCY_HOURS[urgency]))
    with connect(write=True) as db:
        nearby = db.execute("SELECT number, latitude, longitude FROM reports WHERE status != 'Resolved' AND type = ? AND district = ?",
                            [type, district])
        for row in nearby:
            if math.hypot(row["latitude"] - latitude, row["longitude"] - longitude) < DUPLICATE_RADIUS:
                raise ServiceError(f"This issue is already reported nearby as CS-{row['number']}. You can follow it on the Track page.",
                                   "duplicate", f"CS-{row['number']}")
        number = insert(db, "reports", type=type, district=district, place=place, address=place, department=ISSUES[type].department,
                        office=DEFAULT_OFFICE, urgency=urgency, description=description, latitude=latitude, longitude=longitude,
                        image=_data_url(photo), status="Attention", initialDueAt=due, dueAt=due, createdAt=created,
                        updatedAt=created, userId=user["id"])
        _event(db, number, user["id"], "created", None, "Attention")
        report = _report(_row(db, f"CS-{number}"), user)
    notify.report_event(user["email"], user.get("language"), "created", report)
    return report


# ---------- Changing a report ----------

def _change(user, reference, kind, check, update, note="", email=True):
    """Runs one change to a report inside a transaction and records it.

    check(row, status) raises when the change is not allowed; update(row) returns the
    columns to set. The sender gets an email about the result, unless they made it.
    """
    with connect(write=True) as db:
        row = _row(db, reference)
        before = _display_status(row)
        check(row, before)
        changes = {**update(row), "updatedAt": to_text(now())}
        db.execute(f"UPDATE reports SET {', '.join(f'{column} = ?' for column in changes)} WHERE number = ?",
                   [*changes.values(), row["number"]])
        updated = _row(db, reference)
        after = _display_status(updated)
        _event(db, row["number"], user["id"], kind, before, after, note)
        sender = db.execute("SELECT email, language FROM users WHERE id = ?", [row["userId"]]).fetchone() if row["userId"] else None
    report = _report(updated, user)
    if email and sender and row["userId"] != user["id"]:
        notify.report_event(sender["email"], sender["language"], kind, report, note)
    return report


def _handler_check(user, allowed_from):
    def check(row, status):
        if not _may_handle(user, row):
            raise ServiceError("This report belongs to another department.", "no_access")
        if status not in allowed_from:
            raise ServiceError(f"This report is {STATUS_LABELS[status].lower()} already.", "wrong_status")
    return check


def acknowledge(user, reference, note=""):
    """An officer starts work: In progress, with a new deadline two days ahead.
    initialDueAt keeps the first deadline for the "resolved on time" figure."""
    user = _staff(user)
    return _change(user, reference, "acknowledged", _handler_check(user, {"Attention", "Escalated"}),
                   lambda row: {"status": "Progress", "dueAt": to_text(now() + timedelta(days=WORK_DAYS))}, _note(note, False))


def resolve(user, reference, note, photo=None):
    """An officer finishes the work. The note is required; the photo is the optional "after" picture."""
    user = _staff(user)
    note = _note(note, True, "what was done")
    return _change(user, reference, "resolved", _handler_check(user, {"Attention", "Escalated", "Progress"}),
                   lambda row: {"status": "Resolved", "outcome": "fixed", "resolvedAt": to_text(now()), "confirmedAt": None,
                                "afterImage": _data_url(photo)}, note)


def reject(user, reference, note):
    """An officer closes a report as not valid, such as a duplicate or outside their area."""
    user = _staff(user)
    note = _note(note, True, "the reason")
    return _change(user, reference, "rejected", _handler_check(user, {"Attention", "Escalated", "Progress"}),
                   lambda row: {"status": "Resolved", "outcome": "invalid", "resolvedAt": to_text(now()), "confirmedAt": None}, note)


def set_status(user, reference, status, note=""):
    """The admin's override, to correct a mistake. Any status, including reopening a closed report."""
    user = _staff(user, ADMIN_ROLES)
    if status not in STATUS_LABELS:
        raise ServiceError("Choose a valid status.")

    def update(row):
        if status in CLOSED:
            return {"status": "Resolved", "outcome": "invalid" if status == "Rejected" else "fixed",
                    "resolvedAt": row["resolvedAt"] if row["status"] == "Resolved" else to_text(now())}
        # A fresh deadline, as when reopening, so a report sent back does not show as overdue at once.
        due = {"Progress": to_text(now() + timedelta(days=WORK_DAYS)),
               "Attention": to_text(now() + timedelta(hours=URGENCY_HOURS[row["urgency"]]))}.get(status, row["dueAt"])
        return {"status": status, "outcome": None, "resolvedAt": None, "confirmedAt": None, "dueAt": due}

    return _change(user, reference, "status_changed", lambda row, before: None, update, _note(note, False))


def reassign(user, reference, department, note=""):
    """The admin sends a report to another department when it was routed wrongly."""
    user = _staff(user, ADMIN_ROLES)
    if department not in DEPARTMENTS:
        raise ServiceError("Choose a department.")

    def check(row, status):
        if row["department"] == department:
            raise ServiceError("The report is already with that department.", "wrong_status")

    return _change(user, reference, "reassigned", check, lambda row: {"department": department},
                   _note(note, False), email=False)


def _sender_check(user):
    def check(row, status):
        report = _report(row, user)
        if not report.is_mine:
            raise ServiceError("Only the person who reported this can do that.", "no_access")
        if not report.can_respond:
            raise ServiceError(f"This can only be done within {REOPEN_DAYS} days of the report being resolved.", "wrong_status")
    return check


def confirm_fix(user, reference):
    """The sender agrees the issue is fixed. After that it can no longer be reopened."""
    _require(user)
    return _change(user, reference, "confirmed", _sender_check(user), lambda row: {"confirmedAt": to_text(now())})


def reopen(user, reference, reason):
    """The sender says it is not really fixed. It returns to the officer with a fresh deadline."""
    _require(user)
    reason = _note(reason, True, "what is still wrong")
    return _change(user, reference, "reopened", _sender_check(user), lambda row: {
        "status": "Attention", "outcome": None, "resolvedAt": None, "afterImage": None,
        "dueAt": to_text(now() + timedelta(hours=URGENCY_HOURS[row["urgency"]]))}, reason)


# ---------- Administration ----------

def citizen_count(user):
    _require(user, ADMIN_ROLES)
    with connect() as db:
        return db.execute("SELECT COUNT(*) FROM users WHERE role = 'citizen'").fetchone()[0]


def activity(user, limit=200):
    _require(user, ADMIN_ROLES)
    with connect() as db:
        rows = db.execute("""SELECT timestamp, action, entityId, metadata, users.name AS actor FROM auditLogs
            LEFT JOIN users ON users.id = actorId ORDER BY sequence DESC LIMIT ?""", [limit]).fetchall()
    return [{"time": to_moment(row["timestamp"]), "actor": row["actor"] or "Unknown", "action": row["action"],
             "entity": row["entityId"], "metadata": json.loads(row["metadata"])} for row in rows]


def list_staff(user):
    _require(user, ADMIN_ROLES)
    with connect() as db:
        rows = db.execute("SELECT id, name, email, role, department, active FROM users WHERE role != 'citizen' ORDER BY active DESC, name").fetchall()
    return [{"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"],
             "department": row["department"], "active": bool(row["active"])} for row in rows]


def _staff_password(password):
    if len(password) < STAFF_PASSWORD_LENGTH:
        raise ServiceError(f"Staff passwords need at least {STAFF_PASSWORD_LENGTH} characters.", "short_password")
    return _hash_password(password)


def _staff_role(role, department):
    if role not in STAFF_ROLE_LABELS:
        raise ServiceError("Choose a role.")
    if role == "department_officer" and department not in DEPARTMENTS:
        raise ServiceError("Choose the officer's department.", "department_required")
    return department if role == "department_officer" else None


def create_staff(user, *, name, email, password, role, department=None):
    """Staff cannot sign up themselves: the admin creates their accounts here."""
    user = _staff(user, ADMIN_ROLES)
    name, email = name.strip()[:120], _clean_email(email)
    if len(name) < 2:
        raise ServiceError("Enter the person's full name.", "name_required")
    department = _staff_role(role, department)
    password_hash, user_id = _staff_password(password), str(uuid.uuid4())
    with connect(write=True) as db:
        if db.execute("SELECT 1 FROM users WHERE email = ?", [email]).fetchone():
            raise ServiceError("An account with this email already exists.", "email_taken")
        insert(db, "users", id=user_id, name=name, email=email, passwordHash=password_hash, role=role,
               department=department, office=DEFAULT_OFFICE)
        _audit(db, user["id"], "staff.created", "user", user_id, role=role, department=department)
    return user_id


def _staff_row(db, user, staff_id):
    row = db.execute("SELECT * FROM users WHERE id = ? AND role != 'citizen'", [staff_id]).fetchone()
    if not row:
        raise ServiceError("That staff account no longer exists.", "not_found")
    if row["id"] == user["id"]:
        raise ServiceError("You cannot change your own account here.", "own_account")
    return row


def update_staff(user, staff_id, *, role, department=None):
    user = _staff(user, ADMIN_ROLES)
    department = _staff_role(role, department)
    with connect(write=True) as db:
        _staff_row(db, user, staff_id)
        db.execute("UPDATE users SET role = ?, department = ? WHERE id = ?", [role, department, staff_id])
        _audit(db, user["id"], "staff.updated", "user", staff_id, role=role, department=department)


def set_staff_active(user, staff_id, active):
    """Disabling also signs the person out everywhere."""
    user = _staff(user, ADMIN_ROLES)
    with connect(write=True) as db:
        _staff_row(db, user, staff_id)
        db.execute("UPDATE users SET active = ? WHERE id = ?", [int(bool(active)), staff_id])
        if not active:
            db.execute("DELETE FROM sessions WHERE userId = ?", [staff_id])
        _audit(db, user["id"], "staff.enabled" if active else "staff.disabled", "user", staff_id)


def reset_staff_password(user, staff_id, password):
    """Also signs the person out everywhere, so only the new password works."""
    user = _staff(user, ADMIN_ROLES)
    password_hash = _staff_password(password)
    with connect(write=True) as db:
        _staff_row(db, user, staff_id)
        db.execute("UPDATE users SET passwordHash = ? WHERE id = ?", [password_hash, staff_id])
        db.execute("DELETE FROM sessions WHERE userId = ?", [staff_id])
        _audit(db, user["id"], "staff.password_reset", "user", staff_id)


def change_password(user, current, new):
    """Anyone can change their own password. Staff need the longer staff length."""
    _require(user)
    minimum = STAFF_PASSWORD_LENGTH if user["role"] in STAFF_ROLES else 8
    if len(new) < minimum:
        raise ServiceError(f"Use a password of at least {minimum} characters.", "short_password")
    with connect(write=True) as db:
        row = db.execute("SELECT passwordHash FROM users WHERE id = ?", [user["id"]]).fetchone()
        if not _password_matches(current, row["passwordHash"]):
            raise ServiceError("Your current password is incorrect.", "wrong_login")
        db.execute("UPDATE users SET passwordHash = ? WHERE id = ?", [_hash_password(new), user["id"]])
        _audit(db, user["id"], "auth.password_changed", "user", user["id"])


# ---------- First start ----------

def _staff_accounts():
    """Demo staff for the local database. Online (Turso) or in production, the demo
    passwords would be public knowledge, so staff come from private settings instead."""
    roads = ISSUES["Pothole"].department
    if not TURSO and setting("CIVICSIGNAL_ENV") != "production":
        return [("Demo Admin", "admin@civicsignal.local", "Admin@123", "admin", None),
                ("Demo Roads Officer", "officer@civicsignal.local", "Officer@123", "department_officer", roads)]
    accounts = []
    for prefix, name, role, department in (("ADMIN", "Admin", "admin", None), ("OFFICER", "Roads Officer", "department_officer", roads)):
        email, password = setting(f"{prefix}_EMAIL"), setting(f"{prefix}_PASSWORD")
        if email and password:
            if len(password) < STAFF_PASSWORD_LENGTH:
                raise RuntimeError(f"{prefix}_PASSWORD must be at least {STAFF_PASSWORD_LENGTH} characters.")
            accounts.append((name, email.strip().lower(), password, role, department))
    return accounts


def set_up():
    """Creates the tables, fictional sample reports and staff accounts that do not exist yet.
    An existing account is never changed, so a password set later in the app is kept."""
    create_tables()
    staff = _staff_accounts()
    with connect(write=True) as db:
        if not db.execute("SELECT 1 FROM reports").fetchone():
            _insert_samples(db)
        for name, email, password, role, department in staff:
            if not db.execute("SELECT 1 FROM users WHERE email = ?", [email]).fetchone():
                insert(db, "users", id=str(uuid.uuid4()), name=name, email=email, passwordHash=_hash_password(password),
                       role=role, department=department, office=DEFAULT_OFFICE)


def _insert_samples(db):
    def at(hours):
        return to_text(now() + timedelta(hours=hours))

    for number, type, place, position, description, status, created, due, resolved in (
        (1038, "Drainage", "Sendamangalam Road", (11.2301, 78.1762), "Blocked drain floods the junction when it rains.", "Resolved", -144, -120, -96),
        (1039, "Waste", "Paramathi Road", (11.2168, 78.1553), "Garbage has not been collected from the corner bin.", "Resolved", -96, -72, -77),
        (1040, "Water Supply", "Trichy Road", (11.2163, 78.1792), "Supply pipe leaking onto the footpath since yesterday.", "Attention", -30, -6, None),
        (1041, "Streetlight", "Mohanur Road", (11.2105, 78.1641), "Three streetlights in a row are out after dark.", "Progress", -20, 40, None),
        (1042, "Pothole", "Salem Road", (11.2312, 78.1655), "Deep pothole in the left lane; two-wheelers are swerving around it.", "Attention", -2, 22, None),
    ):
        insert(db, "reports", number=number, type=type, district="Namakkal", place=place, address=f"{place}, Namakkal, Tamil Nadu",
               department=ISSUES[type].department, office=DEFAULT_OFFICE, urgency="Standard", description=description,
               latitude=position[0], longitude=position[1], status=status, outcome="fixed" if resolved else None,
               initialDueAt=at(created + 24), dueAt=at(due), resolvedAt=at(resolved) if resolved else None,
               createdAt=at(created), updatedAt=at(resolved or created), sample=1)
        insert(db, "reportEvents", reportNumber=number, timestamp=at(created), actorId=None, kind="created", toStatus="Attention")
