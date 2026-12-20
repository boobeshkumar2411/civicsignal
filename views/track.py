import streamlit as st

from civicsignal import services
from civicsignal.services import ServiceError
from ui.components import page_title, report_details

# A link such as /track?ref=CS-1042 opens that report.
if "track" not in st.session_state:
    st.session_state.track = st.query_params.get("ref", "")

with st.container(key="narrow"):
    page_title("Track a complaint", "Enter the reference number you received when you reported the issue.")
    with st.form("track_form", border=False):
        with st.container(horizontal=True, vertical_alignment="bottom"):
            reference = st.text_input("Reference number", value=st.session_state.track, placeholder="CS-1042", max_chars=20)
            if st.form_submit_button("Check status", type="primary"):
                st.session_state.track = reference
    if st.session_state.track:
        try:
            report = services.get_report(st.session_state.track, st.session_state.user)
        except ServiceError as error:
            st.error(str(error))
        else:
            st.query_params["ref"] = report.id
            with st.container(key="panel_track"):
                report_details(report)
