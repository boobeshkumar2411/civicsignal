import streamlit as st

from civicsignal import services
from ui.components import esc, page_title, symbol
from ui.text import TEXT, moment, status_name, t


def describe(event):
    key = f"act_{event['action']}"
    if event["action"].startswith("staff."):
        key = "act_staff"
    if key not in TEXT:
        return event["action"]
    status = event["metadata"].get("to") or ""
    return t(key, ref=event["entity"] or "", status=status_name(status)) if "{" in TEXT[key][0] else t(key)


def line(event):
    icon = "assignment" if event["action"].startswith("complaint") else "badge" if event["action"].startswith("staff") else "person"
    actor = event["actor"] if event["actor"] != "Unknown" else t("unknown_person")
    return (f'<li><span class="tile">{symbol(icon)}</span><p><strong>{esc(actor)}</strong> {esc(describe(event))}</p>'
            f'<time>{moment(event["time"])}</time></li>')


page_title(t("nav_activity"), t("activity_text"))
events = services.activity(st.session_state.user)
with st.container(key="panel_activity"):
    st.html(f'<ul class="activity">{"".join(line(event) for event in events)}</ul>' if events else f"<p>{esc(t('nothing_happened'))}</p>")
