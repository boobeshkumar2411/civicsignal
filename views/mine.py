import streamlit as st

from civicsignal import services
from ui.components import page_title, paged_rows, show_notice
from ui.text import t

show_notice()
reports = services.my_reports(st.session_state.user)
still_open = sum(report.is_open for report in reports)
page_title(t("nav_mine"), t("mine_summary", count=len(reports), open=still_open) if reports else "")
paged_rows(reports, key="mine", empty=t("mine_empty"))
if st.button(t("report_issue"), type="primary"):
    st.switch_page("views/report.py")
