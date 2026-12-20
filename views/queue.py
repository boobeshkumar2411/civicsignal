import csv
import io

import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES
from ui.components import filtered_reports, open_report, page_title, paged_rows, show_notice
from ui.text import t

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
    page_title(t("nav_queue"), t("queue_text"))
    export = st.container(width="content")
matching = filtered_reports(services.staff_reports(user), key="queue")
if user["role"] in ADMIN_ROLES:
    export.download_button(t("export_csv"), to_csv(matching), "civicsignal-complaint-report.csv", "text/csv",
                           icon=":material/download:", disabled=not matching, on_click="ignore")
paged_rows(matching, key="queue")
if reference := st.session_state.pop("open_report", None):
    open_report(reference)  # From a resident's /track link opened by staff
