"""
main.py - Week 11: the home page. Register and log in here.

Run it:  streamlit run main.py
"""

from pathlib import Path

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_user_table
from app_model.session import init_session, log_in, log_out
from app_model.users import UserManager

st.set_page_config(page_title="CST1510 Data App", layout="wide")
init_session()

conn = connect_database()
create_user_table(conn)
users = UserManager(conn)

# On Streamlit Cloud there is no app.db (it is in .gitignore), so build the records table from raw.csv once.
store = RecordStore(conn)
if not store.table_exists():
    store.load_csv(Path(__file__).parent / "DATA" / "raw.csv")


def admin_name():
    """The username that becomes admin, set as ADMIN_USERNAME in the secrets ("" if none)."""
    try:
        return st.secrets.get("ADMIN_USERNAME", "")
    except Exception:          # no secrets file
        return ""


st.title("CST1510 Data App")

if st.session_state["logged_in"]:
    st.success(f"You are logged in as {st.session_state['username']}.")
    st.write("Use the menu on the left: **Data**, **Dashboard**, **Ask AI**, "
             "**Manage** (editors and admins) and **Users** (admins).")
    if st.button("Log out"):
        log_out()
        st.rerun()
else:
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in")
        if submitted:
            ok, message = users.login(username, password)
            if ok:
                user = users.get(username.strip())
                if user[1].lower() == admin_name().lower() and user[3] != "admin":
                    users.update_role(user[1], "admin")        # the admin named in the secrets
                    user = users.get(user[1])
                log_in(user[1], user[3])          # the username and role stored in the database
                st.rerun()
            else:
                st.error(message)

    with register_tab:
        with st.form("register_form"):
            new_name = st.text_input("Choose a username")
            new_password = st.text_input("Choose a password (8+ characters)", type="password")
            confirm = st.text_input("Confirm password", type="password")
            registered = st.form_submit_button("Register")
        if registered:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                ok, message = users.register(new_name, new_password)
                if ok:
                    st.success(message)
                else:
                    st.error(message)

conn.close()