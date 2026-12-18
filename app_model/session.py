"""
session.py - Week 11: remember who is logged in. (st.session_state survives page reruns.)
"""

import streamlit as st

from app_model.db import connect_database
from app_model.users import UserManager


def init_session():
    """Make sure the three login values exist."""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.session_state["role"] = ""


def log_in(username, role):
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role


def log_out():
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""


def refresh_role():
    """Read the role again from the database, so a change made by an admin applies at once.
    Returns False if the account no longer exists (it was deleted)."""
    conn = connect_database()
    try:
        user = UserManager(conn).get(st.session_state["username"])
    finally:
        conn.close()
    if user is None:
        return False
    st.session_state["role"] = user[3]
    return True


def require_login():
    """Put this at the top of every page that needs a login. Logged out? The page stops here."""
    init_session()
    if st.session_state["logged_in"] and not refresh_role():
        log_out()                      # the account was deleted by an admin
    if not st.session_state["logged_in"]:
        st.warning("Please log in first: go to the Home page.")
        st.page_link("main.py", label="Go to the Home page")
        st.stop()
    st.sidebar.write(f"Logged in as **{st.session_state['username']}** ({st.session_state['role']})")


def require_role(*roles):
    """Stop the page unless the logged-in user has one of these roles."""
    require_login()
    if st.session_state["role"] not in roles:
        st.error(f"This page is only for: {', '.join(roles)}.")
        st.stop()