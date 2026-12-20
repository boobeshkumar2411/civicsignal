import streamlit as st

from ui.components import esc, figures, public_reports, report_rows, section_head, show_notice, stats
from ui.issue_cards import issue_cards
from ui.text import t

show_notice()
with st.container(key="hero"):
    st.html(f"""<div class="hero-text"><p class="kicker">{esc(t("hero_kicker"))}</p>
        <h1>{esc(t("hero_title"))}</h1><p>{esc(t("hero_text"))}</p></div>""")
    with st.container(horizontal=True, key="hero_buttons"):
        if st.button(t("report_issue"), type="primary"):
            st.switch_page("views/report.py")
        if st.button(t("track_complaint")):
            st.switch_page("views/track.py")

numbers = stats()
figures([
    (t("stat_open"), numbers["open"], None),
    (t("stat_near"), numbers["near_deadline"], None),
    (t("stat_days"), "–" if numbers["average_days"] is None else t("days_value", n=numbers["average_days"]), None),
    (t("stat_on_time"), "–" if numbers["on_time_percent"] is None else f"{numbers['on_time_percent']}%", None),
])

st.html(f'<h2 class="section-title">{esc(t("what_needs_fixing"))}</h2>')
if chosen := issue_cards(key="home"):
    draft = st.session_state.setdefault("draft", {})
    draft.pop("submitted", None)
    draft.update(type=chosen, step=2)
    st.switch_page("views/report.py")

section_head(t("latest_reports"), t("see_all_reports"), "views/board.py", key="latest_head")
report_rows(public_reports()[:4], key="latest")
