import streamlit as st

from ui.components import page_title, report_panel, show_notice
from ui.text import t

show_notice()
# A link such as /track?ref=CS-1042 opens that report; the emails use it.
if "track" not in st.session_state:
    st.session_state.track = st.query_params.get("ref", "")

with st.container(key="narrow"):
    page_title(t("track_complaint"), t("track_text"))
    with st.form("track_form", border=False):
        with st.container(horizontal=True, vertical_alignment="bottom"):
            reference = st.text_input(t("reference_number"), value=st.session_state.track, placeholder="CS-1042", max_chars=20)
            if st.form_submit_button(t("check_status"), type="primary"):
                st.session_state.track = reference
    if reference := st.session_state.track.strip():
        if reference.isdigit():
            reference = f"CS-{reference}"  # "1042" is enough
        st.query_params["ref"] = reference.upper()
        with st.container(key="panel_track"):
            report_panel(reference)
