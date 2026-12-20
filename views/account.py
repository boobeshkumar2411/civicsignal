import streamlit as st

from civicsignal import services
from civicsignal.services import ServiceError
from ui import session
from ui.components import esc, page_title, show_error, show_notice
from ui.text import department_name, role_name, t

user = st.session_state.user
show_notice()
with st.container(key="account"):
    page_title(t("nav_account"))
    with st.container(key="panel_profile"):
        role = role_name(user["role"]) + (f" · {department_name(user['department'])}" if user["department"] else "")
        st.html(f"""<div class="profile"><span>{esc(t("signed_in_as"))}</span><strong>{esc(user["name"])}</strong>
            <p>{esc(user["email"])}</p><p>{esc(role)}</p><p class="hint-text">{esc(t("language_note"))}</p></div>""")
        if st.button(t("sign_out"), icon=":material/logout:", width="stretch"):
            session.sign_out(user)
            st.rerun()

    with st.container(key="panel_password"):
        with st.form("password_form", border=False, clear_on_submit=True):
            st.html(f'<h2 class="section-title">{esc(t("change_password"))}</h2>')
            current = st.text_input(t("current_password"), type="password", autocomplete="current-password")
            new = st.text_input(t("new_password"), type="password", autocomplete="new-password")
            if st.form_submit_button(t("change_password"), type="primary"):
                try:
                    services.change_password(user, current, new)
                except ServiceError as error:
                    show_error(error)
                else:
                    st.session_state.notice = t("password_changed")
                    st.rerun()
