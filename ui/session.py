"""Who is signed in. A cookie keeps people signed in when the page is reloaded."""
import streamlit as st

from civicsignal import services

COOKIE = "civicsignal_session"


def _token():
    if "token" not in st.session_state:
        st.session_state.token = st.context.cookies.get(COOKIE)
    return st.session_state.token


def current_user():
    return services.user_for_token(_token())


def sign_in(user):
    st.session_state.token = services.start_session(user)
    st.session_state.cookie = f"{COOKIE}={st.session_state.token}; path=/; max-age={services.SESSION_DAYS * 86400}; SameSite=Lax"


def sign_out(user):
    services.end_session(_token(), user)
    st.session_state.clear()
    st.session_state.token = None
    st.session_state.cookie = f"{COOKIE}=; path=/; max-age=0; SameSite=Lax"


def write_cookie():
    """Streamlit cannot set cookies itself. The value is a random token, safe inside a script."""
    if cookie := st.session_state.pop("cookie", None):
        st.html(f"<script>document.cookie = '{cookie}' + (location.protocol === 'https:' ? '; Secure' : '')</script>",
                unsafe_allow_javascript=True)
