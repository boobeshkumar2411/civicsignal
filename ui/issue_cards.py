import streamlit as st

from civicsignal.domain import ISSUES
from ui.theme import data_uri


def issue_cards(*, key, selected=None):
    """Five illustrated cards. Returns the issue that was just clicked, if any."""
    chosen = None
    with st.container(key=f"issues_{key}", horizontal=True):
        for kind, issue in ISSUES.items():
            state = "chosen" if kind == selected else "card"
            with st.container(key=f"issue_{state}_{key}_{issue.art}"):
                st.html(f'<img src="{data_uri(f"issue-{issue.art}.svg")}" alt="">')
                if st.button(issue.label, key=f"pick_{key}_{issue.art}", type="tertiary"):
                    chosen = kind
                st.html(f'<p class="hint">{issue.hint}</p>')
    return chosen
