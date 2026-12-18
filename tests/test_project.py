"""
tests/test_project.py - Week 12 (optional): automatic checks that need no internet and no API key.

Run them from the CST1510_CW2 folder:  python -m pytest
"""

import pandas as pd

from app_model.ai import ask_ai, build_data_summary
from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_user_table
from app_model.users import UserManager


def make_db(tmp_path):
    """A fresh, empty database in a temporary folder for each test."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return conn


def make_users(tmp_path):
    return UserManager(make_db(tmp_path))


def make_records(tmp_path):
    conn = make_db(tmp_path)
    pd.DataFrame({"name": ["a", "b"], "score": [1.0, 2.0]}).to_sql("records", conn, index=False)
    return RecordStore(conn)


# ---- users ---------------------------------------------------------------------

def test_register_then_login(tmp_path):
    users = make_users(tmp_path)
    assert users.register("anna", "longenough1")[0] is True
    assert users.login("anna", "longenough1")[0] is True


def test_wrong_password_is_refused(tmp_path):
    users = make_users(tmp_path)
    users.register("anna", "longenough1")
    assert users.login("anna", "not-the-password")[0] is False


def test_duplicate_username_is_refused(tmp_path):
    users = make_users(tmp_path)
    users.register("anna", "longenough1")
    assert users.register("ANNA", "longenough1")[0] is False


def test_password_is_not_stored_as_plain_text(tmp_path):
    users = make_users(tmp_path)
    users.register("anna", "longenough1")
    assert "longenough1" not in users.get("anna")[2]


# ---- data ----------------------------------------------------------------------

def test_add_update_delete(tmp_path):
    store = make_records(tmp_path)
    store.add({"name": "c", "score": 3.0})
    assert store.count() == 3
    store.update(1, "score", 9.0)
    assert store.get_all().iloc[0]["score"] == 9.0
    store.delete(1)
    assert store.count() == 2


def test_search_finds_a_known_row(tmp_path):
    store = make_records(tmp_path)
    assert len(store.search("name", "a")) == 1


def test_unknown_column_is_blocked(tmp_path):
    store = make_records(tmp_path)
    try:
        store.search("score; DROP TABLE records", "x")
        assert False, "should have raised an error"
    except ValueError:
        pass


# ---- AI (no network: a fake client stands in) -----------------------------------

class FakeClient:
    """Pretends to be the AI client and remembers what it was sent."""

    def __init__(self):
        self.sent = None
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.sent = kwargs["messages"]
        message = type("Message", (), {"content": "fake answer"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def test_summary_mentions_rows_and_columns():
    text = build_data_summary(pd.DataFrame({"x": [1, 2, 3]}))
    assert "3 rows" in text and "x" in text


def test_summary_counts_the_categories():
    text = build_data_summary(pd.DataFrame({"kind": ["cat", "cat", "dog"]}))
    assert "cat: 2" in text and "dog: 1" in text


def test_ask_ai_sends_the_question_and_returns_the_answer():
    client = FakeClient()
    answer = ask_ai("How many rows?", pd.DataFrame({"x": [1, 2]}), client=client)
    assert answer == "fake answer"
    assert client.sent[-1] == {"role": "user", "content": "How many rows?"}


def test_ask_ai_without_a_key_does_not_crash():
    assert "No API key" in ask_ai("hi", pd.DataFrame({"x": [1]}))