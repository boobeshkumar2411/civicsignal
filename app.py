"""CivicSignal. Start with: python -m streamlit run app.py --server.address localhost"""
import runpy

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


PAGE_FILES = ["home", "report", "board", "track", "mine", "account", "overview", "queue", "staff_map", "staff", "activity"]


def page(file, key, **options):
    return st.Page(f"views/{file}.py", title=t(key), url_path=file, **options)


def sign_in_at(url_path):
    """The sign-in page under another page's address, so a saved or emailed link to that page
    shows the sign-in page instead of Streamlit's "Page not found" message."""
    def show():
        runpy.run_path(str(theme.ROOT / "views" / "sign_in.py"), run_name="__main__")
    show.__name__ = f"sign_in_{url_path}"
    return st.Page(show, title=t("nav_sign_in"), url_path=url_path)


def redirect_at(url_path, target):
    """Another role's page address, such as a resident's /track link opened by an officer, goes to this
    person's own page instead of Streamlit's "Page not found" message. Staff get the report opened."""
    def go():
        if url_path == "track" and (reference := st.query_params.get("ref")):
            st.session_state.open_report = reference
        st.switch_page(target)
    go.__name__ = f"redirect_{url_path}"
    return st.Page(go, title=url_path, url_path=url_path)


def hide_from_menu(url_paths):
    """Streamlit lists every page in the menu, so the redirect pages are hidden with CSS."""
    links = ", ".join(f'[data-testid=stNavigation] a[href$="/{path}"], header a[href$="/{path}"]' for path in url_paths)
    st.html(f"<style>{links} {{ display: none !important; }}</style>")


def language_menu(user):
    """Visitors choose here; signed-in people keep their choice, which emails also use."""
    # The picker remembers its own value, so after signing in it is set to the account's language.
    # Otherwise its old value would look like a new choice and overwrite the saved one.
    if st.session_state.pop("sync_language", False) or "language_choice" not in st.session_state:
        st.session_state.language_choice = st.session_state.language
    with st.container(key="language_bar", horizontal=True, horizontal_alignment="right"):
        chosen = st.selectbox(t("language"), list(LANGUAGES), format_func=LANGUAGES.get, label_visibility="collapsed",
                              key="language_choice", width=150)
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

if not user:
    # Signed out, the sign-in page is the only page. A link from an email such as
    # /track?ref=CS-1043 opens that report once the person has signed in.
    if reference := st.query_params.get("ref"):
        st.session_state.track = reference
        st.session_state.return_to = "views/track.py"
    current = st.navigation([page("sign_in", "nav_sign_in", default=True), *map(sign_in_at, PAGE_FILES)], position="hidden")
else:
    if role in STAFF_ROLES:
        pages = [page("overview", "nav_overview", default=True), page("queue", "nav_queue"), page("staff_map", "nav_map")]
        if role in ADMIN_ROLES:
            pages += [page("staff", "nav_staff"), page("activity", "nav_activity")]
    else:
        pages = [page("home", "nav_home", default=True), page("report", "nav_report"), page("board", "nav_board"),
                 page("track", "nav_track"), page("mine", "nav_mine")]
    pages.append(page("account", "nav_account"))
    shown = {p.url_path or ("overview" if role in STAFF_ROLES else "home") for p in pages}  # The first page's is ""
    first = "views/queue.py" if role in STAFF_ROLES else pages[0]
    others = [path for path in ["sign_in", *PAGE_FILES] if path not in shown]
    current = st.navigation([*pages, *(redirect_at(path, first if path == "track" else pages[0]) for path in others)],
                            position="top")
    hide_from_menu(others)
language_menu(user)
if target := st.session_state.pop("after_sign_in", None):
    st.switch_page(target)
try:
    current.run()
except (TursoError, httpx.HTTPError):
    problem_screen()
footer()
