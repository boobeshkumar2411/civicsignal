"""Who is signed in. A cookie keeps people signed in when the page is reloaded."""
import time

import streamlit as st

from civicsignal import services

COOKIE = "civicsignal_session"
RECHECK_SECONDS = 60  # How long a sign-in check is reused; a disabled account stops working within this time.


def _token():
    if "token" not in st.session_state:
        st.session_state.token = st.context.cookies.get(COOKIE)
    return st.session_state.token


def current_user():
    """Checks the database at most once a minute, instead of on every click."""
    token, cached = _token(), st.session_state.get("checked_user")
    if cached and cached[0] == token and time.monotonic() - cached[1] < RECHECK_SECONDS:
        return cached[2]
    user = services.user_for_token(token)
    st.session_state.checked_user = (token, time.monotonic(), user)
    return user


def forget_check():
    """After the person's own details change, such as their language."""
    st.session_state.pop("checked_user", None)


def sign_in(user):
    st.session_state.token = services.start_session(user)
    st.session_state.language = user["language"]
    forget_check()
    st.session_state.cookie = f"{COOKIE}={st.session_state.token}; path=/; max-age={services.SESSION_DAYS * 86400}; SameSite=Lax"


def sign_out(user):
    language = st.session_state.get("language")
    services.end_session(_token(), user)
    st.session_state.clear()
    st.session_state.token = None
    if language:
        st.session_state.language = language
    st.session_state.cookie = f"{COOKIE}=; path=/; max-age=0; SameSite=Lax"


def write_cookie():
    """Streamlit cannot set cookies itself. The value is a random token, safe inside a script."""
    if cookie := st.session_state.pop("cookie", None):
        st.html(f"<script>document.cookie = '{cookie}' + (location.protocol === 'https:' ? '; Secure' : '')</script>",
                unsafe_allow_javascript=True)
