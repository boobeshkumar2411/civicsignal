import streamlit as st

from civicsignal import services
from civicsignal.domain import DEFAULT_DISTRICT, DISTRICTS
from ui.components import filtered_reports, map_legend, page_title, paged_rows
from ui.maps import report_map

page_title("Public board", "Every report and its current status. Photos and descriptions stay private.")
view = st.segmented_control("View", ["List", "Map"], default="List", label_visibility="collapsed", key="board_view") or "List"
reports = services.public_reports()
if view == "List":
    paged_rows(filtered_reports(reports, key="board"), key="board")
else:
    with st.container(key="panel_map"):
        district = st.selectbox("District", list(DISTRICTS), index=list(DISTRICTS).index(DEFAULT_DISTRICT), width=280)
        report_map(reports, district, key="board_map", height=520)
        map_legend()
