import streamlit as st

from civicsignal import services
from civicsignal.domain import DEPARTMENTS, STAFF_ROLE_LABELS
from civicsignal.services import ServiceError
from ui.components import esc, page_title, show_error, show_notice, symbol
from ui.text import department_name, role_name, t

user = st.session_state.user
ROLES = list(STAFF_ROLE_LABELS)


def run(action, message):
    """Runs a change, then shows the message, or the error in the visitor's language."""
    try:
        action()
    except ServiceError as error:
        show_error(error)
    else:
        st.session_state.notice = message
        st.rerun()


def role_fields(prefix, role="department_officer", department=None):
    """Role, and a department for department officers. Supervisors and admins cover all departments."""
    role = st.selectbox(t("role"), ROLES, index=ROLES.index(role), format_func=lambda value: t(f"role_{value}"), key=f"{prefix}_role")
    if role == "department_officer":
        department = st.selectbox(t("department"), DEPARTMENTS, format_func=department_name, key=f"{prefix}_department",
                                  index=DEPARTMENTS.index(department) if department in DEPARTMENTS else 0)
    else:
        department = None
        st.caption(t("department_none"))
    return role, department


show_notice()
page_title(t("nav_staff"), t("staff_text"))

with st.expander(t("add_staff"), icon=":material/person_add:"):
    name = st.text_input(t("full_name"), key="new_name", max_chars=120)
    email = st.text_input(t("email"), key="new_email", max_chars=190)
    password = st.text_input(t("staff_password"), type="password", key="new_password", help=t("staff_password_help"))
    role, department = role_fields("new")
    if st.button(t("create"), type="primary", icon=":material/check:"):
        run(lambda: services.create_staff(user, name=name, email=email, password=password, role=role, department=department),
            t("staff_created", name=name.strip()))

for person in services.list_staff(user):
    me = person["id"] == user["id"]
    role_text = role_name(person["role"]) + (f" · {department_name(person['department'])}" if person["department"] else "")
    badge = f'<span class="sample">{esc(t("you"))}</span>' if me else "" if person["active"] else f'<span class="status status-rejected">{esc(t("account_disabled"))}</span>'
    with st.container(key=f"staff_{person['id']}"):
        st.html(f"""<div class="staff-row"><span class="tile">{symbol("badge")}</span>
            <div><h3>{esc(person["name"])} {badge}</h3><p>{esc(person["email"])}</p></div><p class="staff-role">{esc(role_text)}</p></div>""")
        if me or person["role"] not in ROLES:
            continue  # Roles from older data are left alone here.
        with st.popover(t("edit"), icon=":material/edit:"):
            new_role, new_department = role_fields(f"edit_{person['id']}", person["role"], person["department"])
            if st.button(t("save"), key=f"save_{person['id']}", type="primary"):
                run(lambda: services.update_staff(user, person["id"], role=new_role, department=new_department), t("changes_saved"))
            st.divider()
            new_password = st.text_input(t("staff_password"), type="password", key=f"password_{person['id']}", help=t("staff_password_help"))
            if st.button(t("reset_password"), key=f"reset_{person['id']}"):
                run(lambda: services.reset_staff_password(user, person["id"], new_password), t("changes_saved"))
            st.divider()
            toggle = t("disable_account") if person["active"] else t("enable_account")
            if st.button(toggle, key=f"toggle_{person['id']}", icon=":material/block:" if person["active"] else ":material/check_circle:"):
                run(lambda: services.set_staff_active(user, person["id"], not person["active"]), t("changes_saved"))
