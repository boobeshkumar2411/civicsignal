import altair as alt
import pandas as pd
import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, DEPARTMENTS, STATUS_COLORS, STATUS_LABELS
from ui.components import esc, figures, page_title, report_rows, section_head, show_notice
from ui.text import department_name, status_name, t


def workload_chart(waiting):
    data = pd.DataFrame([{
        "Department": department_name(name),
        "Open": sum(report.department == name for report in waiting),
        "Escalated": sum(report.department == name and report.status == "Escalated" for report in waiting),
    } for name in DEPARTMENTS])
    base = alt.Chart(data, height=190).encode(
        y=alt.Y("Department", sort="-x", title=None,
                axis=alt.Axis(labelFontSize=14, labelLimit=260, labelPadding=12, labelColor="#14282b", ticks=False, domain=False)),
        x=alt.X("Open", title=None, axis=None, scale=alt.Scale(domain=[0, max(1, int(data["Open"].max())) * 1.08])),
        tooltip=[alt.Tooltip("Department", title=t("department")), alt.Tooltip("Open", title=t("chart_open")),
                 alt.Tooltip("Escalated", title=status_name("Escalated"))])
    bars = base.mark_bar(color="#0b655d", size=20, cornerRadiusEnd=4)
    values = base.mark_text(align="left", dx=8, fontSize=14, fontWeight=600, color="#14282b").encode(text="Open")
    st.altair_chart((bars + values).configure(background="transparent").configure_view(stroke=None), width="stretch")


user = st.session_state.user
officer = user["role"] == "department_officer"
reports = services.staff_reports(user)
waiting = [report for report in reports if report.is_open]
show_notice()

with st.container(key="staff_banner"):
    text = t("open_count", n=len(waiting))
    if user["role"] in ADMIN_ROLES:
        text += f", {t('citizen_count', n=services.citizen_count(user))}"
    page_title(department_name(user["department"]) if officer else t("nav_overview"), text)

figures([(status_name(key), sum(report.status == key for report in reports), STATUS_COLORS[key]) for key in STATUS_LABELS])
if not officer:
    with st.container(key="panel_chart"):
        st.html(f'<h2 class="section-title">{esc(t("chart_title"))}</h2>')
        workload_chart(waiting)

section_head(t("needs_action"), t("open_queue"), "views/queue.py", key="next_head")
if waiting:
    report_rows(waiting[:5], key="next")
else:
    st.html(f'<p class="empty">{esc(t("nothing_waiting"))}</p>')
