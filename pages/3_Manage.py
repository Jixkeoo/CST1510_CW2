"""
pages/3_Manage.py - Week 11: add, edit and delete rows.
"""

import sqlite3

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login

st.set_page_config(page_title="Manage", layout="wide")
require_login()

if st.session_state["role"] != "admin":
    st.error("Only an admin can change the data. You can still look at it on the Data page.")
    st.stop()

st.title("Manage the data")
conn = connect_database()
store = RecordStore(conn)

try:
    df = store.get_all()
except Exception:          # the records table does not exist yet
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

columns = store.get_columns()
is_number = {c: pd.api.types.is_numeric_dtype(df[c]) for c in columns}


def check_row(values):
    """Return a list of problems with a new or changed row (an empty list means it is fine)."""
    problems = []
    for column, value in values.items():
        if is_number[column] and value < 0:
            problems.append(f"{column} cannot be negative.")
        if not is_number[column] and str(value).strip() == "":
            problems.append(f"{column} cannot be empty.")
    # a rule that only makes sense for this data set
    if "cases" in values and "deaths" in values and values["deaths"] > values["cases"]:
        problems.append("deaths cannot be higher than cases.")
    return problems


add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

with add_tab:
    with st.form("add_form"):
        values = {}
        for column in columns:
            if is_number[column]:
                values[column] = st.number_input(column, value=0.0, min_value=0.0)
            else:
                values[column] = st.text_input(column)
        if st.form_submit_button("Add row"):
            values = {c: v.strip() if isinstance(v, str) else v for c, v in values.items()}
            problems = check_row(values)
            if problems:
                for problem in problems:
                    st.error(problem)
            else:
                try:
                    store.add(values)
                    st.success("Row added.")
                except sqlite3.Error as error:
                    st.error(f"Could not add the row: {error}")

with edit_tab:
    row_id = st.number_input("row_id (shown on the Data page)", min_value=1, step=1, key="edit_id")
    column = st.selectbox("Column to change", columns, key="edit_col")
    if is_number[column]:
        new_value = st.number_input("New value", value=0.0, min_value=0.0, key="edit_number")
    else:
        new_value = st.text_input("New value", key="edit_text").strip()
    if st.button("Save change"):
        problems = check_row({column: new_value})
        if problems:
            for problem in problems:
                st.error(problem)
        else:
            try:
                if store.update(int(row_id), column, new_value):
                    st.success("Updated.")
                else:
                    st.error("No row has that id.")
            except sqlite3.Error as error:
                st.error(f"Could not update the row: {error}")

with delete_tab:
    delete_id = st.number_input("row_id of the row to delete", min_value=1, step=1, key="delete_id")
    sure = st.checkbox("Yes, delete it for good")
    if st.button("Delete row", disabled=not sure):
        try:
            if store.delete(int(delete_id)):
                st.success("Deleted.")
            else:
                st.error("No row has that id.")
        except sqlite3.Error as error:
            st.error(f"Could not delete the row: {error}")

conn.close()