"""CivicSignal. Start with: python -m streamlit run app.py --server.address localhost"""
import httpx
import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, LANGUAGES, STAFF_ROLES
from civicsignal.turso import TursoError
from ui import session, theme
from ui.components import footer
from ui.text import t

st.set_page_config(page_title="CivicSignal", page_icon=str(theme.ASSETS / "icon.png"), layout="wide", initial_sidebar_state="collapsed")


@st.cache_resource(show_spinner=False)
def set_up():
    services.set_up()


def page(file, key, **options):
    return st.Page(f"views/{file}.py", title=t(key), url_path=file, **options)


def language_menu(user):
    """Visitors choose here; signed-in people keep their choice, which emails also use."""
    with st.container(key="language_bar", horizontal=True, horizontal_alignment="right"):
        chosen = st.selectbox(t("language"), list(LANGUAGES), index=list(LANGUAGES).index(st.session_state.language),
                              format_func=LANGUAGES.get, label_visibility="collapsed", key="language_choice", width=150)
    if chosen != st.session_state.language:
        st.session_state.language = chosen
        if user:
            services.set_language(user, chosen)
            session.forget_check()
        st.rerun()


def problem_screen():
    """Shown instead of a crash when the database cannot be reached."""
    st.error(t("error_offline"), icon=":material/cloud_off:")
    if st.button("↻"):
        st.rerun()


theme.apply()
session.write_cookie()
st.logo(str(theme.ASSETS / "logo.png"), size="large")
try:
    set_up()
    user = st.session_state.user = session.current_user()
except (TursoError, httpx.HTTPError):
    st.session_state.setdefault("language", "en")
    problem_screen()
    st.stop()

if "language" not in st.session_state:
    st.session_state.language = user["language"] if user else "en"
role = user["role"] if user else None

if role in STAFF_ROLES:
    pages = [page("overview", "nav_overview", default=True), page("queue", "nav_queue"), page("staff_map", "nav_map")]
    if role in ADMIN_ROLES:
        pages += [page("staff", "nav_staff"), page("activity", "nav_activity")]
else:
    pages = [page("home", "nav_home", default=True), page("report", "nav_report"), page("board", "nav_board"), page("track", "nav_track")]
    if user:
        pages.append(page("mine", "nav_mine"))
pages.append(page("account", "nav_account") if user else page("sign_in", "nav_sign_in"))

current = st.navigation(pages, position="top")
language_menu(user)
if target := st.session_state.pop("after_sign_in", None):
    st.switch_page(target)
try:
    current.run()
except (TursoError, httpx.HTTPError):
    problem_screen()
footer()
