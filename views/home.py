import streamlit as st

from civicsignal import services
from ui.components import figures, report_rows, section_head
from ui.issue_cards import issue_cards

with st.container(key="hero"):
    st.html("""<div class="hero-text"><p lang="ta">உங்கள் பகுதியின் பிரச்சினைகளைப் புகாரளியுங்கள்</p>
        <h1>Report a street problem. Follow it until it is fixed.</h1>
        <p>Mark the spot, add a photo and get a reference number. Anyone can check the status.</p></div>""")
    with st.container(horizontal=True, key="hero_buttons"):
        if st.button("Report an issue", type="primary"):
            st.switch_page("views/report.py")
        if st.button("Track a complaint"):
            st.switch_page("views/track.py")

stats = services.stats()
figures([
    ("Open reports", stats["open"], None),
    ("Due within 8 hours", stats["near_deadline"], None),
    ("Average time to resolve", "–" if stats["average_days"] is None else f"{stats['average_days']} days", None),
    ("Resolved on time", "–" if stats["on_time_percent"] is None else f"{stats['on_time_percent']}%", None),
])

st.html('<h2 class="section-title">What needs fixing?</h2>')
if chosen := issue_cards(key="home"):
    draft = st.session_state.setdefault("draft", {})
    draft.pop("submitted", None)
    draft.update(type=chosen, step=2)
    st.switch_page("views/report.py")

section_head("Latest reports", "See all reports", "views/board.py", key="latest_head")
report_rows(services.public_reports()[:4], key="latest")
