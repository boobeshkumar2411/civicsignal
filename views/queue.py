import csv
import io

import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES
from ui.components import filtered_reports, page_title, paged_rows, show_notice

COLUMNS = ["Reference", "Issue", "Description", "District", "Location", "Department", "Urgency", "Reported at", "Status", "Deadline", "Sample"]


def safe(value):
    """Stops spreadsheets from running resident-supplied text as a formula."""
    return f"'{value}" if str(value).startswith(("=", "+", "-", "@", "\t", "\r")) else value


def to_csv(reports):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(COLUMNS)
    for r in reports:
        writer.writerow([safe(value) for value in (
            r.id, r.type, r.description, r.district, r.place, r.department, r.urgency,
            services.to_text(r.created_at), r.status, services.to_text(r.due_at), r.sample)])
    return output.getvalue().encode("utf-8-sig")  # The mark makes Excel read it as UTF-8.


user = st.session_state.user
show_notice()
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="queue_head"):
    page_title("Work queue", "Escalated first, then by nearest deadline.")
    export = st.container(width="content")
matching = filtered_reports(services.staff_reports(user), key="queue")
if user["role"] in ADMIN_ROLES:
    export.download_button("Export CSV", to_csv(matching), "civicsignal-complaint-report.csv", "text/csv",
                           icon=":material/download:", disabled=not matching, on_click="ignore")
paged_rows(matching, key="queue")
