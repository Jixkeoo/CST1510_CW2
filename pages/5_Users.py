"""
pages/5_Users.py - manage the registered accounts (admins only).

An admin can change a role (user / editor / admin) or delete an account.
An admin cannot change or delete their own account, so the app can never be left without an admin by mistake.
"""

import sqlite3

import streamlit as st

from app_model.db import connect_database
from app_model.session import require_role
from app_model.users import UserManager

st.set_page_config(page_title="Users", layout="wide")
require_role("admin")

st.title("Manage the accounts")
st.caption("user: can look at the data  ·  editor: can also change the data  ·  admin: can also manage accounts")

conn = connect_database()
users = UserManager(conn)
me = st.session_state["username"]

accounts = users.list_accounts()             # no password hashes are read or shown
st.dataframe(accounts, hide_index=True)

others = [name for name in accounts["username"] if name.lower() != me.lower()]
if not others:
    st.info("There are no other accounts yet.")
    conn.close()
    st.stop()

role_tab, delete_tab = st.tabs(["Change a role", "Delete an account"])

with role_tab:
    with st.form("role_form"):
        name = st.selectbox("Account", others, key="role_user")
        new_role = st.selectbox("New role", UserManager.ROLES)
        if st.form_submit_button("Save role"):
            try:
                if users.update_role(name, new_role):
                    st.success(f"{name} is now {new_role}.")
                    st.rerun()
                else:
                    st.error("That account no longer exists.")
            except (ValueError, sqlite3.Error) as error:
                st.error(f"Could not change the role: {error}")

with delete_tab:
    name = st.selectbox("Account to delete", others, key="delete_user")
    sure = st.checkbox(f"Yes, delete {name} for good")
    if st.button("Delete account", disabled=not sure):
        try:
            if users.delete(name):
                st.success(f"{name} was deleted.")
                st.rerun()
            else:
                st.error("That account no longer exists.")
        except sqlite3.Error as error:
            st.error(f"Could not delete the account: {error}")

conn.close()