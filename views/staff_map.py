import streamlit as st

from civicsignal import services
from civicsignal.domain import DEFAULT_DISTRICT, DISTRICTS
from ui.components import map_legend, page_title
from ui.maps import report_map
from ui.text import t

page_title(t("nav_map"), t("map_text"))
with st.container(key="panel_map"):
    district = st.selectbox(t("district"), list(DISTRICTS), index=list(DISTRICTS).index(DEFAULT_DISTRICT), width=280)
    report_map(services.staff_reports(st.session_state.user), district, key="staff_map", height=560)
    map_legend()
