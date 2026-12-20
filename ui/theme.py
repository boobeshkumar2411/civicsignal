"""Loads the stylesheet and images."""
import base64
from functools import cache
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent.parent
ASSETS = ROOT / "assets"


@cache
def data_uri(name):
    kind = "svg+xml" if name.endswith(".svg") else "png"
    return f"data:image/{kind};base64,{base64.b64encode((ASSETS / name).read_bytes()).decode()}"


def apply():
    css = (ROOT / "ui" / "style.css").read_text(encoding="utf-8")
    st.html(f"<style>{css.replace('__STREET__', data_uri('bg-tamil-nadu-street.svg'))}</style>")
