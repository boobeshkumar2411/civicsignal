"""Pieces shared by several pages."""
import html

import httpx

import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, DEPARTMENTS, DISTRICTS, ISSUES, REOPEN_DAYS, STAFF_ROLES, STATUS_COLORS, STATUS_LABELS
from civicsignal.services import ServiceError
from civicsignal.turso import TursoError
from ui.text import deadline_text, department_name, error_text, issue_name, moment, reported_text, status_name, t, urgency_name

PAGE_SIZE = 8
PUBLIC_CACHE_SECONDS = 15
# The extra characters matter inside map popups, which are built in JavaScript template strings.
_SCRIPT_CHARACTERS = str.maketrans({"`": "&#96;", "$": "&#36;", "\\": "&#92;"})


def esc(value):
    return html.escape(str(value)).translate(_SCRIPT_CHARACTERS)


def symbol(name):
    return f'<span class="symbol" aria-hidden="true">{name}</span>'


def status_badge(report):
    return f'<span class="status status-{report.status.lower()}">{esc(status_name(report.status))}</span>'


def sample_tag(report):
    return f'<span class="sample">{esc(t("sample"))}</span>' if report.sample else ""


def page_title(title, text=""):
    st.html(f'<header class="page-title"><h1>{esc(title)}</h1>{f"<p>{esc(text)}</p>" if text else ""}</header>')


def section_head(title, link, target, *, key):
    """A section title with a link to the full page on the right."""
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key=key):
        st.html(f'<h2 class="section-title">{esc(title)}</h2>', width="content")
        if st.button(link, type="tertiary", icon=":material/arrow_forward:", icon_position="right"):
            st.switch_page(target)


def figures(items):
    """items: (label, value, dot colour or None)"""
    def dot(color):
        return f'<i style="background:{color}"></i>' if color else ""
    st.html('<dl class="figures">' + "".join(
        f"<div><dt>{dot(color)}{esc(label)}</dt><dd>{esc(value)}</dd></div>" for label, value, color in items) + "</dl>")


def footer():
    link = '<a href="https://www.tn.gov.in/">tn.gov.in</a>'
    st.html(f"""<footer class="site-footer"><p><strong>{esc(t("footer_notice"))}</strong>
        {esc(t("footer_text", link="LINK")).replace("LINK", link)}</p><p>{esc(t("footer_credits"))}</p></footer>""")


# ---------- Data, kept for a few seconds so clicking around stays fast ----------

@st.cache_data(ttl=PUBLIC_CACHE_SECONDS, show_spinner=False)
def public_reports():
    return services.public_reports()


@st.cache_data(ttl=PUBLIC_CACHE_SECONDS, show_spinner=False)
def stats():
    return services.stats()


def refresh_public_data():
    """After any change, so everyone sees it on their next click."""
    public_reports.clear()
    stats.clear()


def show_error(error):
    st.error(error_text(error) if isinstance(error, ServiceError) else t("error_offline"))


# ---------- Report details ----------

EVENT_ICONS = {"created": "flag", "acknowledged": "engineering", "resolved": "check", "rejected": "block", "reopened": "replay",
               "confirmed": "thumb_up", "status_changed": "swap_horiz", "reassigned": "alt_route"}


def timeline(report, events):
    items = []
    for event in events:
        title = t(f"ev_{event['kind']}", status=status_name(event["status"] or "")) if f"ev_{event['kind']}" in _EVENT_KEYS else event["kind"]
        state = "late" if event["kind"] in ("rejected", "reopened") else "done"
        note = f'<q>{esc(event["note"])}</q>' if event["note"] else ""
        actor = f" · {esc(event['actor'])}" if event["actor"] else ""
        items.append(f'<li class="is-{state}"><b>{symbol(EVENT_ICONS.get(event["kind"], "circle"))}</b>'
                     f'<div><strong>{esc(title)}</strong><span>{moment(event["time"])}{actor}</span>{note}</div></li>')
    if report.is_open:
        late = report.status == "Escalated"
        text = t("overdue_since", date=moment(report.due_at)) if late else t("next_due", date=moment(report.due_at))
        items.append(f'<li class="is-{"late" if late else "next"}"><b>{symbol("schedule")}</b><div><strong>{esc(text)}</strong></div></li>')
    return f'<ol class="history">{"".join(items)}</ol>'


_EVENT_KEYS = {f"ev_{kind}" for kind in EVENT_ICONS}


def report_details(report, events):
    """Everything this visitor may see. `report` and `events` must come from service calls made for them."""
    st.html(f"""<div class="details-head"><span class="tile">{symbol(report.issue.icon)}</span>
        <div><h2>{esc(issue_name(report.type))}</h2><p>{report.id} {sample_tag(report)}</p></div>{status_badge(report)}</div>
        {timeline(report, events)}""")
    if report.description:
        st.html(f'<p class="description"><span>{esc(t("description"))}</span>{esc(report.description)}</p>')
    photos = []
    if report.has_photo:
        photos.append((t("photo_resident"), services.get_photo(report.id, st.session_state.user)))
    if report.has_after_photo:
        photos.append((t("photo_after"), services.get_after_photo(report.id)))
    if photos:
        for column, (caption, image) in zip(st.columns(len(photos)), photos):
            column.image(image, caption=caption, width="stretch")
    facts = [(t("location"), report.address), (t("district"), report.district), (t("department"), department_name(report.department)),
             (t("urgency"), urgency_name(report.urgency))]
    st.html('<dl class="facts">' + "".join(f"<div><dt>{esc(term)}</dt><dd>{esc(value)}</dd></div>" for term, value in facts) + "</dl>")


def _done(message):
    st.session_state.notice = message
    refresh_public_data()
    st.rerun()


def _officer_actions(report):
    st.html(f'<h3 class="action-title">{esc(t("take_action"))}</h3>')
    options = (["acknowledge"] if report.status in ("Attention", "Escalated") else []) + ["resolve", "reject"]
    labels = {"acknowledge": t("act_acknowledge"), "resolve": t("act_resolve"), "reject": t("act_reject")}
    choice = st.segmented_control(t("take_action"), options, format_func=labels.get, default=options[0],
                                  label_visibility="collapsed", key=f"action_{report.id}") or options[0]
    with st.form(f"form_{choice}_{report.id}", border=False, clear_on_submit=True):
        if choice == "acknowledge":
            note = st.text_area(t("note_optional"), max_chars=1000, height=80)
            if st.form_submit_button(t("btn_acknowledge"), type="primary"):
                services.acknowledge(st.session_state.user, report.id, note)
                _done(t("done_acknowledged", id=report.id))
        elif choice == "resolve":
            note = st.text_area(t("note_done"), max_chars=1000, height=80)
            upload = st.file_uploader(t("after_photo"), type=["jpg", "jpeg", "png", "webp"])
            if st.form_submit_button(t("btn_resolve"), type="primary"):
                photo = services.prepare_photo(upload.getvalue()) if upload else None
                services.resolve(st.session_state.user, report.id, note, photo)
                _done(t("done_resolved", id=report.id))
        else:
            note = st.text_area(t("note_reason"), max_chars=1000, height=80)
            if st.form_submit_button(t("btn_reject"), type="primary"):
                services.reject(st.session_state.user, report.id, note)
                _done(t("done_rejected", id=report.id))


def _admin_tools(report):
    with st.expander(t("admin_tools"), icon=":material/admin_panel_settings:"):
        with st.form(f"override_{report.id}", border=False):
            choices = list(STATUS_LABELS)
            status = st.selectbox(t("change_status"), choices, index=choices.index(report.status), format_func=status_name)
            note = st.text_input(t("note_plain"), max_chars=1000)
            if st.form_submit_button(t("save")) and status != report.status:
                updated = services.set_status(st.session_state.user, report.id, status, note)
                _done(t("done_status", id=report.id, status=status_name(updated.status)))
        with st.form(f"move_{report.id}", border=False):
            others = [name for name in DEPARTMENTS if name != report.department]
            department = st.selectbox(t("move_department"), others, format_func=department_name)
            if st.form_submit_button(t("btn_move")):
                services.reassign(st.session_state.user, report.id, department)
                _done(t("done_moved", id=report.id, department=department_name(department)))


def _resident_response(report):
    st.html(f'<h3 class="action-title">{esc(t("respond_title"))}</h3><p class="action-text">{esc(t("respond_text", days=REOPEN_DAYS))}</p>')
    if st.button(t("btn_confirm"), type="primary", icon=":material/thumb_up:", key=f"confirm_{report.id}"):
        services.confirm_fix(st.session_state.user, report.id)
        _done(t("done_confirmed"))
    with st.form(f"reopen_{report.id}", border=False):
        reason = st.text_area(t("reopen_reason"), max_chars=1000, height=80)
        if st.form_submit_button(t("btn_reopen"), icon=":material/replay:"):
            services.reopen(st.session_state.user, report.id, reason)
            _done(t("done_reopened", id=report.id))


def report_panel(reference):
    """Details plus whatever this visitor may do with the report. Used by the dialog and the Track page."""
    user = st.session_state.user
    try:
        report, events = services.get_report(reference, user), services.history(reference, user)
        report_details(report, events)
        if user and user["role"] in STAFF_ROLES and report.is_open and report.description is not None:
            _officer_actions(report)  # description is only visible to staff who may handle this report
        if user and user["role"] in ADMIN_ROLES:
            _admin_tools(report)
        if report.can_respond:
            _resident_response(report)
    except ServiceError as error:
        show_error(error)
    except (TursoError, httpx.HTTPError):
        # The window can rerun by itself, outside the page's own catch.
        st.error(t("error_offline"), icon=":material/cloud_off:")


def open_report(reference):
    # Made on each call so the title is in the visitor's current language.
    st.dialog(t("details_dialog"), width="medium")(report_panel)(reference)


def show_notice():
    if notice := st.session_state.pop("notice", None):
        st.toast(notice, icon=":material/check_circle:")


# ---------- Report lists ----------

def report_rows(reports, *, key):
    for report in reports:
        note = f'<p class="note">{esc(report.description)}</p>' if report.description else ""
        photo = f'<span class="has-photo" title="{esc(t("photo_attached"))}">{symbol("photo_camera")}</span>' if report.has_photo else ""
        with st.container(key=f"row_{key}_{report.id}"):
            st.html(f"""<div class="row"><span class="tile">{symbol(report.issue.icon)}</span>
                <div class="row-main"><h3>{esc(issue_name(report.type))}{photo}</h3><p>{esc(report.place)}, {esc(report.district)}</p>{note}</div>
                <div class="row-reference"><b>{report.id}</b> {sample_tag(report)}<p>{esc(reported_text(report))}</p></div>
                <div class="row-department">{esc(department_name(report.department))}</div>
                <div class="row-status">{status_badge(report)}<p>{esc(deadline_text(report))}</p></div></div>""")
            if st.button(t("open_report", id=report.id), key=f"open_{key}_{report.id}", icon=":material/chevron_right:"):
                open_report(report.id)


def filtered_reports(reports, *, key):
    """Draws the filter bar and returns the matching reports."""
    with st.container(key=f"filters_{key}"):
        search, district, issue = st.columns([2, 1, 1])
        text = search.text_input(t("search_placeholder"), placeholder=t("search_placeholder"), label_visibility="collapsed",
                                 icon=":material/search:", key=f"{key}_search").strip().lower()
        chosen_district = district.selectbox(t("district"), ["All", *DISTRICTS], label_visibility="collapsed", key=f"{key}_district",
                                             format_func=lambda value: t("all_districts") if value == "All" else value)
        chosen_issue = issue.selectbox(t("issue"), ["All", *ISSUES], label_visibility="collapsed", key=f"{key}_issue",
                                       format_func=lambda value: t("all_issues") if value == "All" else issue_name(value))
        matching = [report for report in reports
                    if text in f"{report.id} {report.place} {report.district}".lower()
                    and chosen_district in ("All", report.district) and chosen_issue in ("All", report.type)]
        counts = {"All": len(matching)} | {status: sum(r.status == status for r in matching) for status in STATUS_LABELS}
        status = st.pills(t("status_all"), list(counts), default="All", label_visibility="collapsed", key=f"{key}_status",
                          format_func=lambda value: f"{t('status_all') if value == 'All' else status_name(value)} ({counts[value]})") or "All"
    return [report for report in matching if status in ("All", report.status)]


def paged_rows(reports, *, key, empty=None):
    if not reports:
        st.html(f'<p class="empty">{esc(empty or t("no_matches"))}</p>')
        return
    pages = -(-len(reports) // PAGE_SIZE)
    number = min(st.session_state.get(f"{key}_page", 1), pages)

    def go(step):
        st.session_state[f"{key}_page"] = number + step

    report_rows(reports[(number - 1) * PAGE_SIZE:number * PAGE_SIZE], key=key)
    if pages > 1:
        with st.container(key=f"pager_{key}", horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
            st.button(t("previous"), key=f"{key}_previous", disabled=number == 1, on_click=go, args=[-1])
            st.html(f"<p>{esc(t('page_of', n=number, total=pages))}</p>", width="content")
            st.button(t("next"), key=f"{key}_next", disabled=number == pages, on_click=go, args=[1])


def map_legend():
    st.html('<ul class="legend">' + "".join(f'<li><i style="background:{STATUS_COLORS[key]}"></i>{esc(status_name(key))}</li>'
                                            for key in STATUS_LABELS) + "</ul>")

