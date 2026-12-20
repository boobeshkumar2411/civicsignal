import streamlit as st

from ui import session

session.sign_out(st.session_state.user)
st.rerun()
