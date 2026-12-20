"""CivicSignal. Start with: python -m streamlit run app.py"""
import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, STAFF_ROLES
from ui import session, theme
from ui.components import footer

st.set_page_config(page_title="CivicSignal", page_icon=str(theme.ASSETS / "icon.png"), layout="wide", initial_sidebar_state="collapsed")


@st.cache_resource
def set_up():
    services.set_up()


def page(file, title, **options):
    return st.Page(f"views/{file}.py", title=title, **options)


set_up()
theme.apply()
session.write_cookie()
st.logo(str(theme.ASSETS / "logo.png"), size="large")

user = st.session_state.user = session.current_user()
role = user["role"] if user else None
if role in STAFF_ROLES:
    pages = [page("overview", "Overview", default=True), page("queue", "Work queue"), page("staff_map", "Map")]
    if role in ADMIN_ROLES:
        pages.append(page("activity", "Activity"))
else:
    pages = [page("home", "Home", default=True), page("report", "Report an issue"), page("board", "Public board"), page("track", "Track")]
    if user:
        pages.append(page("mine", "My complaints"))
pages.append(page("sign_out", "Sign out") if user else page("sign_in", "Sign in"))

current = st.navigation(pages, position="top")
if target := st.session_state.pop("after_sign_in", None):
    st.switch_page(target)
current.run()
footer()
