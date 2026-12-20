import altair as alt
import pandas as pd
import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, DEPARTMENTS, STATUS_COLORS, STATUS_LABELS
from ui.components import figures, page_title, plural, report_rows, section_head, show_notice


def workload_chart(waiting):
    data = pd.DataFrame([{
        "Department": name.removesuffix(" Department"),
        "Open": sum(report.department == name for report in waiting),
        "Escalated": sum(report.department == name and report.status == "Escalated" for report in waiting),
    } for name in DEPARTMENTS])
    base = alt.Chart(data, height=190).encode(
        y=alt.Y("Department", sort="-x", title=None,
                axis=alt.Axis(labelFontSize=14, labelLimit=220, labelPadding=12, labelColor="#14282b", ticks=False, domain=False)),
        x=alt.X("Open", title=None, axis=None, scale=alt.Scale(domain=[0, max(1, int(data["Open"].max())) * 1.08])),
        tooltip=["Department", "Open", "Escalated"])
    bars = base.mark_bar(color="#0b655d", size=20, cornerRadiusEnd=4)
    values = base.mark_text(align="left", dx=8, fontSize=14, fontWeight=600, color="#14282b").encode(text="Open")
    st.altair_chart((bars + values).configure(background="transparent").configure_view(stroke=None), width="stretch")


user = st.session_state.user
officer = user["role"] == "department_officer"
reports = services.staff_reports(user)
waiting = [report for report in reports if report.status != "Resolved"]
show_notice()

with st.container(key="staff_banner"):
    text = plural(len(waiting), "open report")
    if user["role"] in ADMIN_ROLES:
        text += f", {plural(services.citizen_count(user), 'registered citizen')}"
    page_title(user["department"] if officer else "Overview", text)

figures([(label, sum(report.status == key for report in reports), STATUS_COLORS[key]) for key, label in STATUS_LABELS.items()])
if not officer:
    with st.container(key="panel_chart"):
        st.html('<h2 class="section-title">Open reports by department</h2>')
        workload_chart(waiting)

section_head("Needs action first", "Open work queue", "views/queue.py", key="next_head")
if waiting:
    report_rows(waiting[:5], key="next")
else:
    st.html('<p class="empty">Nothing is waiting. Every report is resolved.</p>')
