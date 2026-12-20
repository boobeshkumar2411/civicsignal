import streamlit as st

from civicsignal import services
from civicsignal.domain import STAFF_ROLES
from civicsignal.services import ServiceError
from ui import session
from ui.components import page_title, show_error
from ui.text import t


def enter(action, *details):
    try:
        user = action(*details)
    except ServiceError as error:
        show_error(error)
        return
    session.sign_in(user)
    # Residents return to the report they were writing; app.py opens the right first page otherwise.
    target = st.session_state.pop("return_to", None)
    st.session_state.after_sign_in = None if user["role"] in STAFF_ROLES else target
    st.rerun()


with st.container(key="account"):
    page_title(t("welcome_title"), t("welcome_resume") if "return_to" in st.session_state else t("welcome_text"))
    with st.container(key="panel_account"):
        sign_in, create = st.tabs([t("sign_in"), t("create_account")])
        with sign_in, st.form("sign_in_form", border=False):
            email = st.text_input(t("email"), autocomplete="email")
            password = st.text_input(t("password"), type="password", autocomplete="current-password")
            if st.form_submit_button(t("sign_in"), type="primary", width="stretch"):
                enter(services.authenticate, email, password)
        with create, st.form("create_form", border=False):
            name = st.text_input(t("full_name"), autocomplete="name")
            new_email = st.text_input(t("email"), autocomplete="email", key="new_email")
            new_password = st.text_input(t("password_hint"), type="password", autocomplete="new-password")
            if st.form_submit_button(t("create_account"), type="primary", width="stretch"):
                enter(services.register, name, new_email, new_password, st.session_state.language)
