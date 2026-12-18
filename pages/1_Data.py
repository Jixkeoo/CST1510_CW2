"""
pages/1_Data.py - Week 11: look at the data, search it and sort it.
"""

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login

st.set_page_config(page_title="Data", layout="wide")
require_login()

st.title("Data")
conn = connect_database()
store = RecordStore(conn)

try:
    df = store.get_all()
except Exception:          # the records table does not exist yet
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

# search
left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", store.get_columns())
search_text = right.text_input("Contains")
if search_text:
    df = store.search(search_column, search_text)

# filter by a range of one number column
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]
if number_columns and not df.empty:
    range_column = st.selectbox("Filter by range of", number_columns)
    low, high = float(df[range_column].min()), float(df[range_column].max())
    if low < high:
        chosen = st.slider(f"{range_column} between", low, high, (low, high))
        df = df[df[range_column].between(*chosen)]

# sort
sort_column = st.selectbox("Sort by", df.columns)
largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)

st.caption(f"Showing {len(df)} of {store.count()} rows")
st.dataframe(df, hide_index=True)
st.download_button("Download these rows as CSV", df.to_csv(index=False), file_name="covid_data.csv", mime="text/csv")
conn.close()