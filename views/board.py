import streamlit as st

from civicsignal.domain import DEFAULT_DISTRICT, DISTRICTS
from ui.components import filtered_reports, map_legend, page_title, paged_rows, public_reports, show_notice
from ui.maps import report_map
from ui.text import t

show_notice()
page_title(t("nav_board"), t("board_text"))
view = st.segmented_control(t("view_list"), ["list", "map"], default="list", label_visibility="collapsed", key="board_view",
                            format_func=lambda value: t(f"view_{value}")) or "list"
reports = public_reports()
if view == "list":
    paged_rows(filtered_reports(reports, key="board"), key="board")
else:
    with st.container(key="panel_map"):
        district = st.selectbox(t("district"), list(DISTRICTS), index=list(DISTRICTS).index(DEFAULT_DISTRICT), width=280)
        report_map(reports, district, key="board_map", height=520)
        map_legend()
