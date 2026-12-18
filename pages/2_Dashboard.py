"""
pages/2_Dashboard.py - Week 11: numbers and charts about the data.
"""

import streamlit as st

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.session import require_login

require_login()

st.title("Dashboard")
conn = connect_database()
try:
    df = RecordStore(conn).get_all()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
finally:
    conn.close()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]

group_columns = [c for c in text_columns if df[c].nunique() < len(df)] or text_columns
category = st.sidebar.selectbox("Group by (text column)", group_columns)
value = st.sidebar.selectbox("Measure (number column)", number_columns)

choices = sorted(df[category].dropna().unique())
chosen = st.sidebar.multiselect(f"Show these {category} values", choices, default=choices)
df = df[df[category].isin(chosen)].dropna(subset=[value])

if df.empty:
    st.warning("No rows match these filters.")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Rows", len(df))
c2.metric(f"Average {value}", round(df[value].mean(), 2))
c3.metric(f"Highest {value}", df[value].max())

left, right = st.columns(2)
left.subheader(f"Rows per {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(df.groupby(category)[value].mean())

label = text_columns[0]
st.subheader(f"Top 10 {label} by {value}")
st.bar_chart(df.nlargest(10, value).set_index(label)[value], horizontal=True)