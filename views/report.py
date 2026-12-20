import streamlit as st

from civicsignal import services
from civicsignal.domain import DEFAULT_DISTRICT, DISTRICTS, ISSUES, URGENCY_HOURS
from civicsignal.services import ServiceError
from ui.components import esc, map_legend, page_title, symbol
from ui.issue_cards import issue_cards
from ui.maps import report_map

URGENCY_LABELS = {"Standard": "Standard, 24 hours", "High": "High, 12 hours", "Safety critical": "Danger, 4 hours"}

# Answers live here because Streamlit forgets inputs that are not on screen.
draft = st.session_state.setdefault("draft", {})
draft.setdefault("step", 1)


def go(step):
    draft["step"] = step


def stepper(step):
    items = []
    for number, name in enumerate(["Issue", "Location", "Details"], 1):
        state = "is-now" if number == step else "is-done" if number < step else ""
        items.append(f'<li class="{state}"><b>{symbol("check") if number < step else number}</b>{name}</li>')
    st.html(f'<ol class="stepper">{"".join(items)}</ol>')


def issue_step():
    page_title("Report an issue", "This is a demo. Reports are not forwarded to any government department.")
    stepper(1)
    st.html('<h2 class="section-title">What needs fixing?</h2>')
    if chosen := issue_cards(key="report", selected=draft.get("type")):
        draft.update(type=chosen, step=2)
        st.rerun()


def location_step():
    page_title("Where is it?", "Click the map to mark the exact spot. Zoom in for accuracy.")
    stepper(2)
    with st.container(key="panel_location"):
        map_side, form_side = st.columns([2, 1], gap="large")
        with form_side:
            names = list(DISTRICTS)
            district = st.selectbox("District", names, index=names.index(draft.get("district", DEFAULT_DISTRICT)))
            if district != draft.get("district", district):
                draft.pop("spot", None)  # The old pin belongs to another district.
            draft["district"] = district
            draft["place"] = st.text_input("Street or landmark", value=draft.get("place", ""), max_chars=200,
                                           placeholder="Near the bus stand", help="Optional. Shown on the public board.")
            message = st.empty()
            st.button("Continue", type="primary", width="stretch", disabled="spot" not in draft, on_click=go, args=[3], key="to_details")
            st.button("Back", width="stretch", on_click=go, args=[1], key="to_issue")
        with map_side:
            clicked = report_map(services.public_reports(), district, key="pick", picked=draft.get("spot"))
            map_legend()
        # The map keeps returning its last click, so compare it with the one already handled.
        if clicked and (district, clicked) != draft.get("handled"):
            draft.update(spot=clicked, handled=(district, clicked))
            st.rerun()
        spot = draft.get("spot")
        message.html(f'<p class="spot is-set">{symbol("location_on")}Spot marked at {spot[0]:.5f}, {spot[1]:.5f}</p>' if spot
                     else f'<p class="spot">{symbol("location_on")}No spot marked yet</p>')


def photo_input():
    if draft.get("photo"):
        st.image(draft["photo"], width=260)
        if st.button("Remove photo", icon=":material/delete:"):
            draft.pop("photo")
            st.rerun()
        return
    upload = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png", "webp"], key=f"photo_{draft.get('uploads', 0)}")
    if upload:
        try:
            # A new key empties the uploader, so a removed photo does not come back.
            draft.update(photo=services.prepare_photo(upload.getvalue()), uploads=draft.get("uploads", 0) + 1)
        except ServiceError as error:
            st.error(str(error))
        else:
            st.rerun()


def submit(user):
    if not draft["description"].strip():
        st.error("Describe the issue before submitting.")
        return
    if not user:
        st.session_state.return_to = "views/report.py"
        st.switch_page("views/sign_in.py")
    try:
        report = services.create_report(
            user, type=draft["type"], district=draft["district"], latitude=draft["spot"][0], longitude=draft["spot"][1],
            description=draft["description"], urgency=draft["urgency"] or "Standard", place=draft["place"], photo=draft.get("photo"))
    except ServiceError as error:
        st.error(str(error))
    else:
        st.session_state.draft = {"submitted": report.id}
        st.rerun()


def details_step():
    page_title("Add the details", "Only you and the responsible staff can see the description and photo.")
    stepper(3)
    issue, user, spot = ISSUES[draft["type"]], st.session_state.user, draft["spot"]
    with st.container(key="panel_details"):
        form_side, summary_side = st.columns([2, 1], gap="large")
        with form_side:
            draft["description"] = st.text_area("What is wrong?", value=draft.get("description", ""), max_chars=1000, height=150,
                                                placeholder="Describe the problem and how it affects people")
            draft["urgency"] = st.segmented_control("How urgent is it?", list(URGENCY_HOURS), format_func=URGENCY_LABELS.get,
                                                    default=draft.get("urgency") or "Standard")
            photo_input()
        with summary_side:
            place = draft["place"].strip() or f"{spot[0]:.5f}, {spot[1]:.5f}"
            st.html(f"""<div class="summary"><h2>Your report</h2><dl class="facts"><div><dt>Issue</dt><dd>{issue.label}</dd></div>
                <div><dt>Location</dt><dd>{esc(place)}, {esc(draft["district"])}</dd></div>
                <div><dt>Goes to</dt><dd>{esc(issue.department)}</dd></div></dl></div>""")
            if st.button("Submit report" if user else "Sign in to submit", type="primary", width="stretch", key="submit"):
                submit(user)
            st.button("Back", width="stretch", on_click=go, args=[2], key="to_location")


def done(reference):
    with st.container(key="panel_done"):
        st.html(f"""<div class="success"><b>{symbol("check")}</b><h1>Report submitted</h1><p>Your reference number</p>
            <strong>{reference}</strong><p>Keep it to follow the progress. It is also saved in My complaints.</p></div>""")
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button("View progress", type="primary"):
                st.session_state.draft = {}
                st.session_state.track = reference
                st.switch_page("views/track.py")
            if st.button("Report another issue"):
                st.session_state.draft = {}
                st.rerun()


if "submitted" in draft:
    done(draft["submitted"])
else:
    {1: issue_step, 2: location_step, 3: details_step}[draft["step"]]()
