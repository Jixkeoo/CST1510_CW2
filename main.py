"""
main.py - the entry point. It builds the menu: Manage and Users only appear for the roles allowed to use them.

Run it:  streamlit run main.py
"""

from pathlib import Path

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_user_table
from app_model.session import init_session, log_out, refresh_role

st.set_page_config(page_title="CST1510 Data App", layout="wide")
init_session()

# ---- the database --------------------------------------------------------------
conn = connect_database()
create_user_table(conn)
# On Streamlit Cloud there is no app.db (it is in .gitignore), so build the records table from raw.csv once.
store = RecordStore(conn)
if not store.table_exists():
    store.load_csv(Path(__file__).parent / "DATA" / "raw.csv")
conn.close()

# ---- who is logged in, with which role (read again from the database every time) ----
if st.session_state["logged_in"] and not refresh_role():
    log_out()                          # the account was deleted by an admin

role = st.session_state["role"]

# ---- the menu ------------------------------------------------------------------
home = st.Page("home.py", title="Home", icon=":material/home:", default=True)
data = st.Page("pages/1_Data.py", title="Data", icon=":material/table:", url_path="data")
dashboard = st.Page("pages/2_Dashboard.py", title="Dashboard", icon=":material/bar_chart:", url_path="dashboard")
manage = st.Page("pages/3_Manage.py", title="Manage", icon=":material/edit:", url_path="manage")
ask_ai = st.Page("pages/4_Ask_AI.py", title="Ask AI", icon=":material/chat:", url_path="ask-ai")
users_page = st.Page("pages/5_Users.py", title="Users", icon=":material/group:", url_path="users")

pages = [home, data, dashboard, ask_ai]          # always in the menu (they still ask you to log in)
if role in ("editor", "admin"):
    pages.append(manage)                         # only editors and admins see Manage
if role == "admin":
    pages.append(users_page)                     # only admins see Users

st.navigation(pages).run()             # a page that is not in the list cannot be opened, even by its URL