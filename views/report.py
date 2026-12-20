import streamlit as st

from civicsignal import notify, services
from civicsignal.domain import DEFAULT_DISTRICT, DISTRICTS, ISSUES, URGENCY_HOURS
from civicsignal.services import ServiceError
from ui.components import esc, map_legend, page_title, public_reports, refresh_public_data, show_error, symbol
from ui.issue_cards import issue_cards
from ui.maps import report_map
from ui.text import department_name, issue_name, t, urgency_name

# Answers live here because Streamlit forgets inputs that are not on screen.
draft = st.session_state.setdefault("draft", {})
draft.setdefault("step", 1)


def go(step):
    draft["step"] = step


def stepper(step):
    items = []
    for number, key in enumerate(["step_issue", "step_location", "step_details"], 1):
        state = "is-now" if number == step else "is-done" if number < step else ""
        items.append(f'<li class="{state}"><b>{symbol("check") if number < step else number}</b>{esc(t(key))}</li>')
    st.html(f'<ol class="stepper">{"".join(items)}</ol>')


def issue_step():
    page_title(t("nav_report"), t("demo_note"))
    stepper(1)
    st.html(f'<h2 class="section-title">{esc(t("what_needs_fixing"))}</h2>')
    if chosen := issue_cards(key="report", selected=draft.get("type")):
        draft.update(type=chosen, step=2)
        st.rerun()


def location_step():
    page_title(t("where_title"), t("where_text"))
    stepper(2)
    with st.container(key="panel_location"):
        map_side, form_side = st.columns([2, 1], gap="large")
        with form_side:
            names = list(DISTRICTS)
            district = st.selectbox(t("district"), names, index=names.index(draft.get("district", DEFAULT_DISTRICT)))
            if district != draft.get("district", district):
                draft.pop("spot", None)  # The old pin belongs to another district.
            draft["district"] = district
            draft["place"] = st.text_input(t("landmark"), value=draft.get("place", ""), max_chars=200,
                                           placeholder=t("landmark_placeholder"), help=t("landmark_help"))
            message = st.empty()
            st.button(t("continue"), type="primary", width="stretch", disabled="spot" not in draft, on_click=go, args=[3], key="to_details")
            st.button(t("back"), width="stretch", on_click=go, args=[1], key="to_issue")
        with map_side:
            clicked = report_map(public_reports(), district, key="pick", picked=draft.get("spot"))
            map_legend()
        # The map keeps returning its last click, so compare it with the one already handled.
        if clicked and (district, clicked) != draft.get("handled"):
            draft.update(spot=clicked, handled=(district, clicked))
            st.rerun()
        spot = draft.get("spot")
        message.html(f'<p class="spot is-set">{symbol("location_on")}{esc(t("spot_marked", lat=f"{spot[0]:.5f}", lng=f"{spot[1]:.5f}"))}</p>'
                     if spot else f'<p class="spot">{symbol("location_on")}{esc(t("no_spot"))}</p>')


def photo_input():
    if draft.get("photo"):
        st.image(draft["photo"], width=260)
        if st.button(t("remove_photo"), icon=":material/delete:"):
            draft.pop("photo")
            st.rerun()
        return
    upload = st.file_uploader(t("photo_optional"), type=["jpg", "jpeg", "png", "webp"], key=f"photo_{draft.get('uploads', 0)}")
    if upload:
        try:
            # A new key empties the uploader, so a removed photo does not come back.
            draft.update(photo=services.prepare_photo(upload.getvalue()), uploads=draft.get("uploads", 0) + 1)
        except ServiceError as error:
            show_error(error)
        else:
            st.rerun()


def submit(user):
    if not draft["description"].strip():
        st.error(t("describe_first"))
        return
    if not user:
        st.session_state.return_to = "views/report.py"
        st.switch_page("views/sign_in.py")
    try:
        report = services.create_report(
            user, type=draft["type"], district=draft["district"], latitude=draft["spot"][0], longitude=draft["spot"][1],
            description=draft["description"], urgency=draft["urgency"] or "Standard", place=draft["place"], photo=draft.get("photo"))
    except ServiceError as error:
        show_error(error)
    else:
        refresh_public_data()
        st.session_state.draft = {"submitted": report.id}
        st.rerun()


def details_step():
    page_title(t("details_title"), t("details_text"))
    stepper(3)
    issue, user, spot = ISSUES[draft["type"]], st.session_state.user, draft["spot"]
    with st.container(key="panel_details"):
        form_side, summary_side = st.columns([2, 1], gap="large")
        with form_side:
            draft["description"] = st.text_area(t("what_wrong"), value=draft.get("description", ""), max_chars=1000, height=150,
                                                placeholder=t("what_wrong_placeholder"))
            draft["urgency"] = st.segmented_control(
                t("how_urgent"), list(URGENCY_HOURS), default=draft.get("urgency") or "Standard",
                format_func=lambda value: t("urgency_option", name=urgency_name(value), hours=URGENCY_HOURS[value]))
            photo_input()
        with summary_side:
            place = draft["place"].strip() or f"{spot[0]:.5f}, {spot[1]:.5f}"
            st.html(f"""<div class="summary"><h2>{esc(t("your_report"))}</h2><dl class="facts">
                <div><dt>{esc(t("issue"))}</dt><dd>{esc(issue_name(draft["type"]))}</dd></div>
                <div><dt>{esc(t("location"))}</dt><dd>{esc(place)}, {esc(draft["district"])}</dd></div>
                <div><dt>{esc(t("goes_to"))}</dt><dd>{esc(department_name(issue.department))}</dd></div></dl></div>""")
            if st.button(t("submit_report") if user else t("sign_in_to_submit"), type="primary", width="stretch", key="submit"):
                submit(user)
            st.button(t("back"), width="stretch", on_click=go, args=[2], key="to_location")


def done(reference):
    user = st.session_state.user
    emailed = f"<p>{esc(t('email_sent', email=user['email']))}</p>" if user and notify.configured() else ""
    with st.container(key="panel_done"):
        st.html(f"""<div class="success"><b>{symbol("check")}</b><h1>{esc(t("submitted_title"))}</h1><p>{esc(t("your_reference"))}</p>
            <strong>{reference}</strong><p>{esc(t("keep_reference"))}</p>{emailed}</div>""")
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button(t("view_progress"), type="primary"):
                st.session_state.draft = {}
                st.session_state.track = reference
                st.switch_page("views/track.py")
            if st.button(t("report_another")):
                st.session_state.draft = {}
                st.rerun()


if "submitted" in draft:
    done(draft["submitted"])
else:
    {1: issue_step, 2: location_step, 3: details_step}[draft["step"]]()
