"""The sidebar: who is signed in, which page to open, sign out, change password."""
import streamlit as st

from config import VIEWS
from core.accounts import change_password
from core.database import get_threshold, set_threshold


def show_sidebar(con, user):
    """Draw the sidebar and return the page the user picked (None for customers, who have one page)."""
    page = None
    role_label = {"customer": "Customer", "agent": f"{user['department']} department", "manager": "Manager"}
    with st.sidebar:
        st.header("TicketRouter")
        st.write(f"Signed in as **{user['name']}**")
        st.caption(role_label[user["role"]])
        if VIEWS[user["role"]]:
            page = st.radio("View", VIEWS[user["role"]])
        if user["role"] == "manager":
            _threshold_slider(con)
        st.divider()
        if st.button("Sign out"):
            st.session_state.clear()   # forget everything about this person
            st.rerun()
        _change_password_form(con, user)
    return page


def _threshold_slider(con):
    """The manager's setting. It is saved, so it applies to every new ticket from any customer."""
    current = get_threshold(con)
    chosen = round(st.slider("Confidence threshold", 0.20, 0.80, current, 0.05,
                             help="Below this, a new ticket goes to manual triage instead of a department."), 2)
    if chosen != current:
        set_threshold(con, chosen)


def _change_password_form(con, user):
    with st.expander("Change password"):
        with st.form("change_password", clear_on_submit=True):
            old = st.text_input("Current password", type="password", key="old_pw")
            new = st.text_input("New password", type="password", key="pw1")
            repeat = st.text_input("Repeat new password", type="password", key="pw2")
            if st.form_submit_button("Change password"):
                error = change_password(con, user, old, new, repeat)
                if error:
                    st.error(error)
                else:
                    st.success("Password changed.")
