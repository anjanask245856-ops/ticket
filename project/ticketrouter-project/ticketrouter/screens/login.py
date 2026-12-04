"""Sign-in page. Staff and customers sign in here; new customers create an account."""
import streamlit as st

from config import MIN_PASSWORD_LENGTH
from core.accounts import register_customer, sign_in


def show_login(con):
    st.title("TicketRouter helpdesk")
    sign_in_tab, new_account_tab = st.tabs(["Sign in", "Create customer account"])

    with sign_in_tab:
        with st.form("sign_in"):
            username = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_pw")
            if st.form_submit_button("Sign in", type="primary"):
                user = sign_in(con, username, password)
                if user:
                    st.session_state["user"] = user   # remembered until the person signs out
                    st.rerun()
                st.error("Wrong username or password.")

    with new_account_tab:
        with st.form("sign_up"):
            username = st.text_input("Choose a username", key="new_user")
            name = st.text_input("Your name", key="new_name")
            password = st.text_input(f"Choose a password ({MIN_PASSWORD_LENGTH} characters or more)",
                                     type="password", key="new_pw1")
            repeat = st.text_input("Repeat the password", type="password", key="new_pw2")
            if st.form_submit_button("Create account"):
                if password != repeat:
                    error = "The two passwords do not match."
                else:
                    error = register_customer(con, username, name, password)
                if error:
                    st.error(error)
                else:
                    st.session_state["user"] = sign_in(con, username, password)
                    st.rerun()
