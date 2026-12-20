import streamlit as st

from civicsignal import services
from ui.components import page_title, paged_rows, plural

reports = services.my_reports(st.session_state.user)
still_open = sum(report.status != "Resolved" for report in reports)
page_title("My complaints", f"{plural(len(reports), 'report')}, {still_open} still open" if reports else "")
paged_rows(reports, key="mine", empty="You have not reported anything yet.")
if st.button("Report an issue", type="primary"):
    st.switch_page("views/report.py")
