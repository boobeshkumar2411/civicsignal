import streamlit as st

from civicsignal import services
from civicsignal.domain import ISSUES, STATUS_LABELS
from ui.components import esc, moment, page_title, symbol


def describe(event):
    data = event["metadata"]
    if event["action"] == "complaint.created":
        return f"reported {ISSUES[data['type']].label.lower()} in {data['district']} as {event['entity']}"
    if event["action"] == "complaint.status_changed":
        return f"moved {event['entity']} from {STATUS_LABELS[data['from']].lower()} to {STATUS_LABELS[data['to']].lower()}"
    return {"auth.register": "created an account", "auth.logout": "signed out"}.get(event["action"], "signed in")


def line(event):
    icon = "assignment" if event["action"].startswith("complaint") else "person"
    return (f'<li><span class="tile">{symbol(icon)}</span><p><strong>{esc(event["actor"])}</strong> {esc(describe(event))}</p>'
            f'<time>{moment(event["time"])}</time></li>')


page_title("Activity", "The latest 200 sign-ins, reports and status changes.")
events = services.activity(st.session_state.user)
with st.container(key="panel_activity"):
    st.html(f'<ul class="activity">{"".join(line(event) for event in events)}</ul>' if events else "<p>Nothing has happened yet.</p>")
