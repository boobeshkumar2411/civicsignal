"""Everything the app can do. Permissions are checked here, not in the pages."""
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

from .database import TURSO, connect, create_tables, insert, setting
from .domain import (
    ADMIN_ROLES, DEFAULT_OFFICE, DISTRICTS, ISSUES, STAFF_ROLES, STATUS_LABELS, URGENCY_HOURS,
)

SESSION_DAYS = 7
NEAR_DEADLINE = timedelta(hours=8)
DUPLICATE_RADIUS = 0.002  # degrees, roughly 200 m
MAX_AUDIT_LOGS = 5000
INDIA = timezone(timedelta(hours=5, minutes=30))


class ServiceError(Exception):
    """A problem to show to the visitor as written. The mobile app translates it by `code`."""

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
    status: str
    due_at: datetime
    created_at: datetime
    updated_at: datetime
    sample: bool
    description: str | None
    has_photo: bool

    @property
    def issue(self):
        return ISSUES[self.type]

    @property
    def status_label(self):
        return STATUS_LABELS[self.status]

    @property
    def deadline_label(self):
        if self.status == "Escalated":
            return "Past deadline"
        if self.status == "Resolved":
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
    image IS NOT NULL AS hasPhoto, status, dueAt, createdAt, updatedAt, userId, sample FROM reports"""


def _report(row, private=False):
    due_at = to_moment(row["dueAt"])
    overdue = row["status"] != "Resolved" and due_at < now()
    return Report(
        id=f"CS-{row['number']}", type=row["type"], district=row["district"], place=row["place"], address=row["address"],
        department=row["department"], urgency=row["urgency"], latitude=row["latitude"], longitude=row["longitude"],
        status="Escalated" if overdue else row["status"], due_at=due_at, created_at=to_moment(row["createdAt"]),
        updated_at=to_moment(row["updatedAt"]), sample=bool(row["sample"]),
        description=row["description"] if private else None, has_photo=private and bool(row["hasPhoto"]),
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


def _require(user, roles=None):
    if not user:
        raise ServiceError("Please sign in to continue.", "sign_in")
    if roles and user["role"] not in roles:
        raise ServiceError("Your account does not have access to this.", "no_access")


def _audit(db, actor_id, action, entity_type, entity_id, **metadata):
    last = insert(db, "auditLogs", id=str(uuid.uuid4()), timestamp=to_text(now()), actorId=actor_id, action=action,
                  entityType=entity_type, entityId=entity_id, metadata=json.dumps(metadata))
    db.execute("DELETE FROM auditLogs WHERE sequence <= ?", [last - MAX_AUDIT_LOGS])


# ---------- Accounts ----------

def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return f"{salt}:{hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1, dklen=64).hex()}"


def _password_matches(password, stored):
    return hmac.compare_digest(_hash_password(password, stored.split(":")[0]), stored)


def _safe_user(row):
    return {key: row[key] for key in ("id", "name", "email", "role", "department")}


def register(name, email, password):
    name, email = name.strip()[:120], email.strip().lower()[:190]
    if len(name) < 2:
        raise ServiceError("Enter your full name.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", email):
        raise ServiceError("Enter a valid email address.", "bad_email")
    if len(password) < 8:
        raise ServiceError("Use a password of at least 8 characters.")
    user_id, password_hash = str(uuid.uuid4()), _hash_password(password)
    with connect(write=True) as db:
        if db.execute("SELECT 1 FROM users WHERE email = ?", [email]).fetchone():
            raise ServiceError("An account with this email already exists.", "email_taken")
        insert(db, "users", id=user_id, name=name, email=email, passwordHash=password_hash, role="citizen", office=DEFAULT_OFFICE)
        _audit(db, user_id, "auth.register", "user", user_id)
        return _safe_user(db.execute("SELECT * FROM users WHERE id = ?", [user_id]).fetchone())


def authenticate(email, password):
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email = ?", [email.strip().lower()]).fetchone()
    if not row or not _password_matches(password, row["passwordHash"]):
        raise ServiceError("Email or password is incorrect.", "wrong_login")
    with connect(write=True) as db:
        _audit(db, row["id"], "auth.login", "user", row["id"], role=row["role"])
    return _safe_user(row)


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
        row = db.execute("SELECT users.* FROM sessions JOIN users ON users.id = userId WHERE tokenHash = ? AND expiresAt > ?",
                         [_token_hash(token), to_text(now())]).fetchone()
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
        return [_report(row, private=True) for row in db.execute(f"{SELECT_REPORT} WHERE userId = ? ORDER BY number DESC", [user["id"]])]


def staff_reports(user):
    """Escalated first, then by nearest deadline, then closed reports with the latest first."""
    _require(user, STAFF_ROLES)
    with connect() as db:
        reports = [_report(row, private=True) for row in db.execute(SELECT_REPORT) if _may_see_private(user, row)]
    closed = sorted((r for r in reports if r.status == "Resolved"), key=lambda r: r.updated_at, reverse=True)
    still_open = sorted((r for r in reports if r.status != "Resolved"), key=lambda r: (r.status != "Escalated", r.due_at))
    return still_open + closed


def get_report(reference, user=None):
    """Private fields are included only when this user may see them."""
    with connect() as db:
        row = db.execute(f"{SELECT_REPORT} WHERE number = ?", [_number(reference)]).fetchone()
    if not row:
        raise ServiceError(f"No complaint found with reference {reference.strip().upper()}.", "not_found")
    return _report(row, private=_may_see_private(user, row))


def get_photo(reference, user):
    """Image bytes, or None when there is no photo or this user may not see it."""
    with connect() as db:
        row = db.execute("SELECT image, department, userId FROM reports WHERE number = ?", [_number(reference)]).fetchone()
    if not row or not row["image"] or not _may_see_private(user, row):
        return None
    return base64.b64decode(row["image"].split(",", 1)[1])


def stats():
    with connect() as db:
        rows = db.execute("SELECT status, createdAt, dueAt, initialDueAt, resolvedAt FROM reports").fetchall()
    closed = [row for row in rows if row["status"] == "Resolved"]
    days = [(to_moment(row["resolvedAt"]) - to_moment(row["createdAt"])).total_seconds() / 86400 for row in closed]
    on_time = sum(row["resolvedAt"] <= row["initialDueAt"] for row in closed)
    remaining = [to_moment(row["dueAt"]) - now() for row in rows if row["status"] not in ("Resolved", "Escalated")]
    return {
        "open": len(rows) - len(closed),
        "near_deadline": sum(timedelta(0) <= left <= NEAR_DEADLINE for left in remaining),
        # None means there is nothing to measure yet.
        "average_days": round(sum(days) / len(days), 1) if days else None,
        "on_time_percent": round(100 * on_time / len(closed)) if closed else None,
    }


# ---------- Changing reports ----------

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
        raise ServiceError("Mark the location on the map.")
    if not description:
        raise ServiceError("Describe the issue.")
    if urgency not in URGENCY_HOURS:
        raise ServiceError("Choose how urgent it is.")

    place = place or f"{latitude:.5f}, {longitude:.5f}"
    moment = now()
    created, due = to_text(moment), to_text(moment + timedelta(hours=URGENCY_HOURS[urgency]))
    image = "data:image/jpeg;base64," + base64.b64encode(photo).decode() if photo else None
    with connect(write=True) as db:
        nearby = db.execute("SELECT number, latitude, longitude FROM reports WHERE status != 'Resolved' AND type = ? AND district = ?",
                            [type, district])
        for row in nearby:
            if math.hypot(row["latitude"] - latitude, row["longitude"] - longitude) < DUPLICATE_RADIUS:
                raise ServiceError(f"This issue is already reported nearby as CS-{row['number']}. You can follow it on the Track page.",
                                   "duplicate", f"CS-{row['number']}")
        number = insert(db, "reports", type=type, district=district, place=place, address=place, department=ISSUES[type].department,
                        office=DEFAULT_OFFICE, urgency=urgency, description=description, latitude=latitude, longitude=longitude,
                        image=image, status="Attention", initialDueAt=due, dueAt=due, createdAt=created, updatedAt=created, userId=user["id"])
        _audit(db, user["id"], "complaint.created", "complaint", f"CS-{number}", type=type, district=district, urgency=urgency)
    return get_report(f"CS-{number}", user)


def set_status(user, reference, status):
    _require(user, ADMIN_ROLES)
    if status not in STATUS_LABELS:
        raise ServiceError("Choose a valid status.")
    number, moment = _number(reference), now()
    with connect(write=True) as db:
        row = db.execute("SELECT status, dueAt, resolvedAt FROM reports WHERE number = ?", [number]).fetchone()
        if not row:
            raise ServiceError("That complaint no longer exists.")
        # Starting work gives a new two-day deadline; otherwise an overdue report would
        # return to Escalated at once. initialDueAt keeps the first one for the statistics.
        due = to_text(moment + timedelta(days=2)) if status == "Progress" else row["dueAt"]
        resolved = (row["resolvedAt"] or to_text(moment)) if status == "Resolved" else None
        db.execute("UPDATE reports SET status = ?, dueAt = ?, resolvedAt = ?, updatedAt = ? WHERE number = ?",
                   [status, due, resolved, to_text(moment), number])
        _audit(db, user["id"], "complaint.status_changed", "complaint", f"CS-{number}", **{"from": row["status"], "to": status})
    return get_report(reference, user)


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
            if len(password) < 12:
                raise RuntimeError(f"{prefix}_PASSWORD must be at least 12 characters.")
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
               latitude=position[0], longitude=position[1], status=status, initialDueAt=at(created + 24), dueAt=at(due),
               resolvedAt=at(resolved) if resolved else None, createdAt=at(created), updatedAt=at(resolved or created), sample=1)
