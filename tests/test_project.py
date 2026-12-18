"""
tests/test_project.py - automatic checks that need no internet and no API key.

Run them from the CST1510_CW2 folder:  python -m pytest -v

Every database test uses a fresh temporary database (pytest's tmp_path), so the real
DATA/app.db is never touched. The AI tests use a fake client instead of the real API.
Each test says WHAT it checks, WHY it matters, and what change would make it FAIL.
"""

import pandas as pd
import pytest
from openai import OpenAIError

from app_model.ai import ask_ai, build_data_summary
from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_user_table
from app_model.users import UserManager
from fetch_data import CovidFetcher, DataFetcher


# ---- helpers ---------------------------------------------------------------------

def make_db(tmp_path):
    """A fresh, empty database in a temporary folder for each test."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return conn


def make_users(tmp_path):
    """A UserManager on an empty database."""
    return UserManager(make_db(tmp_path))


def make_records(tmp_path):
    """A RecordStore holding two known rows: name a / score 1.0 and name b / score 2.0."""
    conn = make_db(tmp_path)
    pd.DataFrame({"name": ["a", "b"], "score": [1.0, 2.0]}).to_sql("records", conn, index=False)
    return RecordStore(conn)


# ---- users: register and log in ---------------------------------------------------

def test_register_then_login(tmp_path):
    """WHAT: a new user can register, then log in with the same password.
    WHY: the basic happy path of authentication.
    FAILS IF: register stops saving the user, or login stops using checkpw correctly."""
    users = make_users(tmp_path)
    assert users.register("anna", "Longenough1!")[0] is True
    assert users.login("anna", "Longenough1!")[0] is True


def test_wrong_password_is_refused(tmp_path):
    """WHAT: a wrong password is refused.
    WHY: otherwise anyone could log in as anyone.
    FAILS IF: login stops checking the password (for example only checks the username exists)."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    assert users.login("anna", "not-the-password")[0] is False


def test_unknown_user_and_wrong_password_give_the_same_message(tmp_path):
    """WHAT: 'unknown user' and 'wrong password' return exactly the same message.
    WHY: a different message would tell an attacker which usernames exist (user enumeration).
    FAILS IF: login is changed to say 'user not found' separately."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    assert users.login("nobody", "Longenough1!")[1] == users.login("anna", "wrong-password")[1]


def test_duplicate_username_is_refused(tmp_path):
    """WHAT: 'ANNA' cannot register when 'anna' exists.
    WHY: two accounts differing only by capitals would confuse users and admins.
    FAILS IF: COLLATE NOCASE or UNIQUE is removed from schema.py, or IntegrityError is not caught."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    assert users.register("ANNA", "Longenough1!")[0] is False


def test_empty_username_is_refused(tmp_path):
    """WHAT (edge case): a username of only spaces is refused.
    WHY: strip() turns it into "", which would create an account with no name.
    FAILS IF: the empty-name check or the strip() in register is removed."""
    users = make_users(tmp_path)
    assert users.register("   ", "Longenough1!")[0] is False


def test_password_length_boundary(tmp_path):
    """WHAT (edge case): 7 characters is refused, exactly 8 is accepted (both follow every other rule).
    WHY: testing both sides of the limit catches an off-by-one mistake (< versus <=).
    FAILS IF: MIN_PASSWORD_LENGTH changes or the comparison becomes <=."""
    users = make_users(tmp_path)
    assert users.register("bob", "Abcde1!")[0] is False
    assert users.register("bob", "Abcde12!")[0] is True


def test_password_is_not_stored_as_plain_text(tmp_path):
    """WHAT: the stored value is a bcrypt hash, not the password.
    WHY: if the database leaks, the passwords must not be readable.
    FAILS IF: register stores the password instead of generate_hash(password)."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    stored = users.get("anna")[2]
    assert "Longenough1!" not in stored
    assert stored.startswith("$2b$")


def test_same_password_gives_different_hashes():
    """WHAT: hashing the same password twice gives two different hashes.
    WHY: this proves a random salt is used, so two users with the same password look different
    and precomputed (rainbow) tables are useless.
    FAILS IF: gensalt() is replaced by a fixed salt."""
    first = UserManager.generate_hash("Longenough1!")
    second = UserManager.generate_hash("Longenough1!")
    assert first != second
    assert UserManager.is_valid_hash("Longenough1!", first)
    assert UserManager.is_valid_hash("Longenough1!", second)


# ---- data: the records table ------------------------------------------------------

def test_add_update_delete(tmp_path):
    """WHAT: a row can be added, changed and deleted.
    WHY: these are the three actions of the Manage page.
    FAILS IF: any of the three SQL statements or the commit() is broken."""
    store = make_records(tmp_path)
    store.add({"name": "c", "score": 3.0})
    assert store.count() == 3
    store.update(1, "score", 9.0)
    assert store.get_all().iloc[0]["score"] == 9.0
    store.delete(1)
    assert store.count() == 2


def test_update_and_delete_unknown_row_return_zero(tmp_path):
    """WHAT (edge case): changing or deleting a row_id that does not exist changes nothing and returns 0.
    WHY: the Manage page uses this 0 to show 'No row has that id' instead of a false 'Updated'.
    FAILS IF: update or delete stop returning cur.rowcount."""
    store = make_records(tmp_path)
    assert store.update(999, "score", 5.0) == 0
    assert store.delete(999) == 0
    assert store.count() == 2


def test_search_finds_a_known_row(tmp_path):
    """WHAT: searching 'a' in the name column finds exactly the one matching row.
    WHY: the Data page search must return the right rows.
    FAILS IF: the LIKE pattern or the ? value is built wrongly."""
    store = make_records(tmp_path)
    assert len(store.search("name", "a")) == 1


def test_sql_injection_in_column_name_is_blocked(tmp_path):
    """WHAT: a column name containing SQL is refused with ValueError, and the table survives.
    WHY: a ? protects values but not column names, so names are checked against the real list.
    FAILS IF: _check_column is removed from search."""
    store = make_records(tmp_path)
    with pytest.raises(ValueError):
        store.search("score; DROP TABLE records", "x")
    assert store.count() == 2


def test_add_with_unknown_column_is_blocked(tmp_path):
    """WHAT (edge case): adding a row with a column that does not exist raises ValueError.
    WHY: column names are put straight into the SQL text, so they must be checked first.
    FAILS IF: the _check_column loop is removed from add."""
    store = make_records(tmp_path)
    with pytest.raises(ValueError):
        store.add({"not_a_column": 1})


def test_load_csv_and_table_exists(tmp_path):
    """WHAT: table_exists is False before loading, load_csv returns the row count, then it is True.
    WHY: main.py relies on this to build the database on Streamlit Cloud, where app.db is missing.
    FAILS IF: table_exists looks for the wrong name, or load_csv stops returning len(df)."""
    store = RecordStore(make_db(tmp_path))
    assert store.table_exists() is False
    csv_file = tmp_path / "raw.csv"
    pd.DataFrame({"country": ["X", "Y", "Z"], "cases": [1, 2, 3]}).to_csv(csv_file, index=False)
    assert store.load_csv(csv_file) == 3
    assert store.table_exists() is True


# ---- fetch_data: tidying the API reply (no network) -------------------------------

def test_tidy_drops_rows_with_an_empty_continent():
    """WHAT (edge case): a record whose continent is "" is dropped, and only KEEP columns remain.
    WHY: the COVID API sends "" (not null) for places like cruise ships; dropna alone misses them.
    FAILS IF: the replace("", pd.NA) line is removed from tidy_data."""
    fetcher = DataFetcher("url", {}, None, {}, ["country", "continent", "cases"], ["cases", "continent"])
    raw = [
        {"country": "France", "continent": "Europe", "cases": 10, "extra": 1},
        {"country": "Ship", "continent": "", "cases": 5, "extra": 1},
    ]
    table = fetcher.tidy_data(fetcher.make_table(raw))
    assert list(table["country"]) == ["France"]
    assert list(table.columns) == ["country", "continent", "cases"]


# ---- AI (no network: a fake client stands in = mocking) ---------------------------

class FakeClient:
    """Pretends to be the AI client: same shape (client.chat.completions.create),
    returns a fixed answer and remembers what it was sent so a test can inspect it."""

    def __init__(self, fail=False):
        self.sent = None
        self.fail = fail
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        if self.fail:
            raise OpenAIError("service down")
        self.sent = kwargs["messages"]
        message = type("Message", (), {"content": "fake answer"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def test_summary_mentions_rows_and_columns():
    """WHAT: the data summary states the number of rows and the column names.
    WHY: the AI only sees this summary, so without it the AI cannot answer basic questions.
    FAILS IF: the first line of build_data_summary is changed or removed."""
    text = build_data_summary(pd.DataFrame({"x": [1, 2, 3]}))
    assert "3 rows" in text and "x" in text


def test_summary_counts_the_categories():
    """WHAT: the summary counts the rows in each category of a text column.
    WHY: questions like 'which continent has the most countries?' depend on these counts.
    FAILS IF: the value_counts part of build_data_summary is removed."""
    text = build_data_summary(pd.DataFrame({"kind": ["cat", "cat", "dog"]}))
    assert "cat: 2" in text and "dog: 1" in text


def test_ask_ai_sends_history_then_question_and_returns_the_answer():
    """WHAT: the earlier chat is sent before the new question, which comes last, and the answer is returned.
    WHY: without the history the AI forgets the conversation; the order of messages matters.
    FAILS IF: history is not added to messages, or the question is not the last message."""
    client = FakeClient()
    history = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]
    answer = ask_ai("How many rows?", pd.DataFrame({"x": [1, 2]}), history=history, client=client)
    assert answer == "fake answer"
    assert client.sent[-3:-1] == history
    assert client.sent[-1] == {"role": "user", "content": "How many rows?"}


def test_ask_ai_without_a_key_does_not_crash():
    """WHAT (edge case): with no API key, ask_ai returns a message instead of raising.
    WHY: anyone who downloads the project without a key must still be able to run the app.
    FAILS IF: the 'if not api_key' check is removed."""
    assert "No API key" in ask_ai("hi", pd.DataFrame({"x": [1]}))


def test_ask_ai_service_error_does_not_crash():
    """WHAT (edge case): if the AI service fails, ask_ai returns an error message instead of crashing.
    WHY: a free API can be down or rate-limited; the page must stay usable.
    FAILS IF: the try / except OpenAIError in ask_ai is removed."""
    answer = ask_ai("hi", pd.DataFrame({"x": [1]}), client=FakeClient(fail=True))
    assert "error" in answer.lower()


def test_username_rules(tmp_path):
    """WHAT (edge case): usernames that are too long or contain spaces or symbols are refused.
    WHY: odd characters make names hard to read and could be used to trick other users
    (for example 'admin ' with a space looking like 'admin').
    FAILS IF: the MAX_USERNAME_LENGTH or USERNAME_PATTERN check is removed from register."""
    users = make_users(tmp_path)
    assert users.register("a" * 31, "Longenough1!")[0] is False
    assert users.register("anna smith", "Longenough1!")[0] is False
    assert users.register("anna<script>", "Longenough1!")[0] is False
    assert users.register("anna_smith2", "Longenough1!")[0] is True


def test_covid_fetcher_adds_rates_without_dividing_by_zero():
    """WHAT: CovidFetcher adds deaths_per_million and fatality_rate; a population or cases of 0 gives an empty value.
    WHY: rates make big and small countries comparable; dividing by 0 would give 'inf' and break the charts.
    FAILS IF: the where(... > 0) guards are removed, or the child class stops calling super().tidy_data."""
    keep = ["country", "continent", "deaths_per_million", "fatality_rate"]
    fetcher = CovidFetcher("url", {}, None, {}, keep, ["continent"])
    raw = [
        {"country": "A", "continent": "Asia", "cases": 1000, "deaths": 10, "population": 2_000_000},
        {"country": "B", "continent": "Asia", "cases": 0, "deaths": 0, "population": 0},
    ]
    table = fetcher.tidy_data(fetcher.make_table(raw))
    assert table.loc[0, "deaths_per_million"] == 5.0
    assert table.loc[0, "fatality_rate"] == 1.0
    assert pd.isna(table.loc[1, "deaths_per_million"]) and pd.isna(table.loc[1, "fatality_rate"])
    assert list(table.columns) == keep


def test_password_rules(tmp_path):
    """WHAT (edge case): a password missing an uppercase, a lowercase, a number or a special character is refused,
    and the message names what is missing; a password with all of them is accepted.
    WHY: short or simple passwords are guessed quickly by brute force.
    FAILS IF: one of the checks in password_problems is removed."""
    users = make_users(tmp_path)
    for weak, missing in [("longenough1!", "uppercase"), ("LONGENOUGH1!", "lowercase"),
                          ("Longenough!!", "number"), ("Longenough11", "special")]:
        ok, message = users.register("anna", weak)
        assert ok is False and missing in message
    assert users.register("anna", "Longenough1!")[0] is True