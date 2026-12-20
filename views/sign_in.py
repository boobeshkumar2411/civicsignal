"""The first page: everyone signs in or creates an account before seeing anything else."""
import streamlit as st

from civicsignal import services
from civicsignal.domain import STAFF_ROLES
from civicsignal.services import ServiceError
from ui import session
from ui.components import esc, show_error
from ui.text import t


def enter(action, *details):
    try:
        user = action(*details)
    except ServiceError as error:
        show_error(error)
        return
    session.sign_in(user)
    # A resident who came from an email link goes to that report; everyone else to their first page.
    target = st.session_state.pop("return_to", None)
    st.session_state.after_sign_in = None if user["role"] in STAFF_ROLES else target
    st.rerun()


with st.container(key="login"):
    scene, form = st.columns([1.2, 1], gap="large", vertical_alignment="center")
    with scene, st.container(key="hero_login"):
        st.html(f"""<div class="hero-text"><p class="kicker">{esc(t("hero_kicker"))}</p>
            <h1>{esc(t("hero_title"))}</h1><p>{esc(t("hero_text"))}</p></div>""")
    with form, st.container(key="panel_account"):
        st.html(f'<header class="page-title"><h1>{esc(t("welcome_title"))}</h1><p>{esc(t("welcome_text"))}</p></header>')
        sign_in, create = st.tabs([t("sign_in"), t("create_account")])
        with sign_in, st.form("sign_in_form", border=False):
            email = st.text_input(t("email"), autocomplete="email")
            password = st.text_input(t("password"), type="password", autocomplete="current-password")
            if st.form_submit_button(t("sign_in"), type="primary", width="stretch"):
                enter(services.authenticate, email, password)
            st.caption(t("staff_login_hint"))
        with create, st.form("create_form", border=False):
            name = st.text_input(t("full_name"), autocomplete="name")
            new_email = st.text_input(t("email"), autocomplete="email", key="new_email")
            new_password = st.text_input(t("password_hint"), type="password", autocomplete="new-password")
            if st.form_submit_button(t("create_account"), type="primary", width="stretch"):
                enter(services.register, name, new_email, new_password, st.session_state.language)
