"""Pieces shared by several pages."""
import html

import streamlit as st

from civicsignal import services
from civicsignal.domain import ADMIN_ROLES, DISTRICTS, ISSUES, STATUS_COLORS, STATUS_LABELS
from civicsignal.services import INDIA, ServiceError

PAGE_SIZE = 8
# The extra characters matter inside map popups, which are built in JavaScript template strings.
_SCRIPT_CHARACTERS = str.maketrans({"`": "&#96;", "$": "&#36;", "\\": "&#92;"})


def esc(value):
    return html.escape(str(value)).translate(_SCRIPT_CHARACTERS)


def symbol(name):
    return f'<span class="symbol" aria-hidden="true">{name}</span>'


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def moment(value):
    local = value.astimezone(INDIA)
    return f"{local.day} {local:%b}, {local.hour % 12 or 12}:{local:%M} {'am' if local.hour < 12 else 'pm'}"


def status_badge(report):
    return f'<span class="status status-{report.status.lower()}">{report.status_label}</span>'


def sample_tag(report):
    return '<span class="sample">Sample</span>' if report.sample else ""


def page_title(title, text=""):
    st.html(f'<header class="page-title"><h1>{esc(title)}</h1>{f"<p>{esc(text)}</p>" if text else ""}</header>')


def section_head(title, link, target, *, key):
    """A section title with a link to the full page on the right."""
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key=key):
        st.html(f'<h2 class="section-title">{title}</h2>', width="content")
        if st.button(link, type="tertiary", icon=":material/arrow_forward:", icon_position="right"):
            st.switch_page(target)


def figures(items):
    """items: (label, value, dot colour or None)"""
    def dot(color):
        return f'<i style="background:{color}"></i>' if color else ""
    st.html('<dl class="figures">' + "".join(
        f"<div><dt>{dot(color)}{esc(label)}</dt><dd>{esc(value)}</dd></div>" for label, value, color in items) + "</dl>")


def footer():
    st.html("""<footer class="site-footer"><p><strong>This is not an official government portal.</strong>
        CivicSignal is an independent demo. It is not operated or endorsed by the Government of Tamil Nadu, and reports made here
        are not sent to any department. For official services, visit <a href="https://www.tn.gov.in/">tn.gov.in</a>.</p>
        <p>State emblem: Government of Tamil Nadu, shown for reference only.<br>Map data: © OpenStreetMap contributors.</p></footer>""")


# ---------- Report details ----------

def timeline(report):
    late, done = report.status == "Escalated", report.status == "Resolved"
    working = report.status == "Progress"
    steps = [("Reported", moment(report.created_at), "done")]
    if late:
        steps.append(("Escalated", f"Was due {moment(report.due_at)}", "late"))
    else:
        steps.append(("In progress", f"Since {moment(report.updated_at)}" if working else "", "done" if working or done else "next"))
    steps.append(("Resolved", moment(report.updated_at) if done else "" if late else f"Due {moment(report.due_at)}", "done" if done else "next"))
    marks = {"done": symbol("check"), "late": symbol("priority_high"), "next": ""}
    return '<ol class="timeline">' + "".join(
        f'<li class="is-{state}"><b>{marks[state]}</b><strong>{label}</strong><span>{note}</span></li>' for label, note, state in steps) + "</ol>"


def report_details(report):
    """Everything this visitor may see. `report` must come from a service call made for them."""
    st.html(f"""<div class="details-head"><span class="tile">{symbol(report.issue.icon)}</span>
        <div><h2>{report.issue.label}</h2><p>{report.id} {sample_tag(report)}</p></div>{status_badge(report)}</div>{timeline(report)}""")
    if report.description:
        st.html(f'<p class="description">{esc(report.description)}</p>')
    if report.has_photo:
        st.image(services.get_photo(report.id, st.session_state.user), width="stretch")
    facts = [("Location", report.address), ("District", report.district), ("Department", report.department), ("Urgency", report.urgency)]
    st.html('<dl class="facts">' + "".join(f"<div><dt>{term}</dt><dd>{esc(value)}</dd></div>" for term, value in facts) + "</dl>")


@st.dialog("Report details", width="medium")
def open_report(reference):
    user = st.session_state.user
    try:
        report = services.get_report(reference, user)
    except ServiceError as error:
        st.error(str(error))
        return
    report_details(report)
    if user and user["role"] in ADMIN_ROLES:
        with st.container(key="status_form", horizontal=True, vertical_alignment="bottom"):
            choices = list(STATUS_LABELS)
            status = st.selectbox("Change status", choices, index=choices.index(report.status), format_func=STATUS_LABELS.get)
            if st.button("Save", type="primary", disabled=status == report.status):
                updated = services.set_status(user, report.id, status)
                st.session_state.notice = (f"{report.id} is now {updated.status_label.lower()}." if updated.status == status
                                           else f"{report.id} stays escalated because its deadline has passed.")
                st.rerun()


def show_notice():
    if notice := st.session_state.pop("notice", None):
        st.toast(notice, icon=":material/check_circle:")


# ---------- Report lists ----------

def report_rows(reports, *, key):
    for report in reports:
        note = f'<p class="note">{esc(report.description)}</p>' if report.description else ""
        photo = f'<span class="has-photo" title="Photo attached">{symbol("photo_camera")}</span>' if report.has_photo else ""
        with st.container(key=f"row_{key}_{report.id}"):
            st.html(f"""<div class="row"><span class="tile">{symbol(report.issue.icon)}</span>
                <div class="row-main"><h3>{report.issue.label}{photo}</h3><p>{esc(report.place)}, {esc(report.district)}</p>{note}</div>
                <div class="row-reference"><b>{report.id}</b> {sample_tag(report)}<p>{report.reported_label}</p></div>
                <div class="row-department">{esc(report.department.removesuffix(" Department"))}</div>
                <div class="row-status">{status_badge(report)}<p>{report.deadline_label}</p></div></div>""")
            if st.button(f"Open {report.id}", key=f"open_{key}_{report.id}", icon=":material/chevron_right:"):
                open_report(report.id)


def filtered_reports(reports, *, key):
    """Draws the filter bar and returns the matching reports."""
    with st.container(key=f"filters_{key}"):
        search, district, issue = st.columns([2, 1, 1])
        text = search.text_input("Search", placeholder="Search by reference or place", label_visibility="collapsed",
                                 icon=":material/search:", key=f"{key}_search").strip().lower()
        chosen_district = district.selectbox("District", ["All districts", *DISTRICTS], label_visibility="collapsed", key=f"{key}_district")
        chosen_issue = issue.selectbox("Issue", ["All issues", *ISSUES], label_visibility="collapsed", key=f"{key}_issue",
                                       format_func=lambda value: ISSUES[value].label if value in ISSUES else value)
        matching = [report for report in reports
                    if text in f"{report.id} {report.place} {report.district}".lower()
                    and chosen_district in ("All districts", report.district) and chosen_issue in ("All issues", report.type)]
        counts = {"All": len(matching)} | {status: sum(r.status == status for r in matching) for status in STATUS_LABELS}
        status = st.pills("Status", list(counts), default="All", label_visibility="collapsed", key=f"{key}_status",
                          format_func=lambda value: f"{STATUS_LABELS.get(value, value)} ({counts[value]})") or "All"
    return [report for report in matching if status in ("All", report.status)]


def paged_rows(reports, *, key, empty="No reports match these filters."):
    if not reports:
        st.html(f'<p class="empty">{esc(empty)}</p>')
        return
    pages = -(-len(reports) // PAGE_SIZE)
    number = min(st.session_state.get(f"{key}_page", 1), pages)

    def go(step):
        st.session_state[f"{key}_page"] = number + step

    report_rows(reports[(number - 1) * PAGE_SIZE:number * PAGE_SIZE], key=key)
    if pages > 1:
        with st.container(key=f"pager_{key}", horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
            st.button("Previous", key=f"{key}_previous", disabled=number == 1, on_click=go, args=[-1])
            st.html(f"<p>Page {number} of {pages}</p>", width="content")
            st.button("Next", key=f"{key}_next", disabled=number == pages, on_click=go, args=[1])


def map_legend():
    st.html('<ul class="legend">' + "".join(f'<li><i style="background:{STATUS_COLORS[key]}"></i>{label}</li>'
                                            for key, label in STATUS_LABELS.items()) + "</ul>")
