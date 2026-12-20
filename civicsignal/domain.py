"""Fixed facts about the service: issues, departments, deadlines, roles and districts."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    label: str
    hint: str
    department: str
    icon: str  # Material Symbols name
    art: str   # assets/issue-<art>.svg


ISSUES = {
    "Pothole": Issue("Road damage", "Potholes and broken surfaces", "Roads & Transport Department", "edit_road", "pothole"),
    "Streetlight": Issue("Streetlight", "Broken or not working", "Electrical Services Department", "lightbulb", "streetlight"),
    "Water Supply": Issue("Water supply", "Pipe leaks or no water", "Water & Drainage Department", "water_drop", "water"),
    "Waste": Issue("Garbage", "Overflowing or not collected", "Sanitation & Waste Department", "delete", "waste"),
    "Drainage": Issue("Drainage", "Blocked drains and flooding", "Water & Drainage Department", "flood", "drainage"),
}
DEPARTMENTS = list(dict.fromkeys(issue.department for issue in ISSUES.values()))

URGENCY_HOURS = {"Standard": 24, "High": 12, "Safety critical": 4}

# "Rejected" is shown for a report closed as not valid. The database stores it as
# status Resolved with outcome "invalid", because the status column only allows four values.
STATUS_LABELS = {
    "Escalated": "Escalated",
    "Attention": "Needs attention",
    "Progress": "In progress",
    "Resolved": "Resolved",
    "Rejected": "Not valid",
}
STATUS_COLORS = {"Escalated": "#c93a2b", "Attention": "#d98e14", "Progress": "#2673b8", "Resolved": "#23855a", "Rejected": "#6b7b7d"}
CLOSED = {"Resolved", "Rejected"}

ADMIN_ROLES = {"admin", "super_admin"}
STAFF_ROLES = ADMIN_ROLES | {"supervisor", "department_officer"}
# Roles the admin can give on the Staff page. A supervisor handles reports in every department.
STAFF_ROLE_LABELS = {"department_officer": "Department officer", "supervisor": "Supervisor", "admin": "Admin"}

REOPEN_DAYS = 7  # How long a resident can reopen a resolved report
STAFF_PASSWORD_LENGTH = 12

LANGUAGES = {"en": "English", "ta": "தமிழ்", "hi": "हिन्दी", "te": "తెలుగు", "ml": "മലയാളം", "kn": "ಕನ್ನಡ"}

DEFAULT_OFFICE = "Namakkal Panchayat Office"
DEFAULT_DISTRICT = "Namakkal"

# Approximate position of each district headquarters, used only to centre the map.
DISTRICTS = {
    "Ariyalur": (11.14, 79.08), "Chengalpattu": (12.69, 79.98), "Chennai": (13.08, 80.27), "Coimbatore": (11.01, 76.96),
    "Cuddalore": (11.75, 79.76), "Dharmapuri": (12.13, 78.16), "Dindigul": (10.37, 77.98), "Erode": (11.34, 77.72),
    "Kallakurichi": (11.74, 78.96), "Kancheepuram": (12.83, 79.70), "Kanniyakumari": (8.18, 77.41), "Karur": (10.96, 78.08),
    "Krishnagiri": (12.52, 78.21), "Madurai": (9.92, 78.12), "Mayiladuthurai": (11.10, 79.65), "Nagapattinam": (10.77, 79.84),
    "Namakkal": (11.22, 78.17), "Perambalur": (11.23, 78.88), "Pudukkottai": (10.38, 78.82), "Ramanathapuram": (9.37, 78.83),
    "Ranipet": (12.93, 79.33), "Salem": (11.66, 78.15), "Sivaganga": (9.85, 78.48), "Tenkasi": (8.96, 77.32),
    "Thanjavur": (10.79, 79.14), "The Nilgiris": (11.41, 76.70), "Theni": (10.01, 77.48), "Thoothukudi": (8.76, 78.13),
    "Tiruchirappalli": (10.79, 78.70), "Tirunelveli": (8.71, 77.76), "Tirupathur": (12.50, 78.57), "Tiruppur": (11.11, 77.34),
    "Tiruvallur": (13.14, 79.91), "Tiruvannamalai": (12.23, 79.07), "Tiruvarur": (10.77, 79.64), "Vellore": (12.92, 79.13),
    "Viluppuram": (11.94, 79.49), "Virudhunagar": (9.58, 77.95),
}
