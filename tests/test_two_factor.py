"""
tests/test_two_factor.py - checks for the emailed login code (no internet: a fake SMTP server is used).

Run them with the other tests:  python -m pytest -v
"""

import sqlite3

import pytest

from app_model.db import connect_database
from app_model.mailer import EmailSender
from app_model.schema import create_user_table
from app_model.two_factor import OneTimeCode
from app_model.users import UserManager


def make_users(tmp_path):
    """A UserManager on an empty temporary database."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return UserManager(conn)


# ---- the code (pyotp) ----------------------------------------------------------------

def test_right_code_is_accepted_and_wrong_code_refused():
    """WHAT: the code made from a secret is accepted; another 6-digit code is refused.
    WHY: this is the whole second step of the login.
    FAILS IF: verify stops comparing with the TOTP code, or always returns True."""
    otp = OneTimeCode(OneTimeCode.new_secret())
    code = otp.current()
    assert otp.verify(code)
    assert not otp.verify("000000" if code != "000000" else "111111")


def test_code_expires():
    """WHAT (edge case): a code is still valid 4 minutes later, but not 15 minutes later.
    WHY: a stolen old email must not let anyone log in.
    FAILS IF: VALID_MINUTES or valid_window are made much larger."""
    otp = OneTimeCode(OneTimeCode.new_secret())
    sent_at = 1_800_000_000                         # a fixed time, so the test always gives the same result
    code = otp.current(for_time=sent_at)
    assert otp.verify(code, for_time=sent_at + 4 * 60)
    assert not otp.verify(code, for_time=sent_at + 15 * 60)


def test_badly_formed_codes_are_refused():
    """WHAT (edge case): empty text, letters or the wrong length are refused straight away.
    WHY: only a 6-digit number can be a real code.
    FAILS IF: the length / isdigit check is removed from verify."""
    otp = OneTimeCode(OneTimeCode.new_secret())
    for typed in ["", "12345", "1234567", "abcdef"]:
        assert not otp.verify(typed)


def test_each_login_gets_a_different_secret():
    """WHAT: two calls to new_secret give two different secrets.
    WHY: if the secret were reused, an old code could work for a new login.
    FAILS IF: new_secret returns a fixed value."""
    assert OneTimeCode.new_secret() != OneTimeCode.new_secret()


# ---- the email (Gmail SMTP, faked) ---------------------------------------------------

class FakeSMTP:
    """Stands in for smtplib.SMTP_SSL: same 'with' use, login and send_message, but sends nothing."""
    last = None

    def __init__(self, host, port, timeout):
        self.host, self.port = host, port
        FakeSMTP.last = self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, address, password):
        self.logged_in_as = (address, password)

    def send_message(self, message):
        self.message = message


def test_code_email_is_sent_to_the_user_through_gmail():
    """WHAT: send_code logs in to smtp.gmail.com:465 and sends one email to the user with the code in it.
    WHY: checks the email part without the internet and without a real Gmail account (mocking).
    FAILS IF: the host, port, recipient or message text is changed by mistake."""
    sender = EmailSender("app@gmail.com", "app-password", smtp_class=FakeSMTP)
    sender.send_code("anna@example.com", "123456", 5)
    smtp = FakeSMTP.last
    assert (smtp.host, smtp.port) == ("smtp.gmail.com", 465)
    assert smtp.logged_in_as == ("app@gmail.com", "app-password")
    assert smtp.message["To"] == "anna@example.com"
    assert "123456" in smtp.message.get_content()


def test_email_is_masked_on_screen():
    """WHAT: the address shown on the page hides most of the name.
    WHY: someone looking at the screen should not learn the full address.
    FAILS IF: mask returns the address unchanged."""
    assert EmailSender.mask("gaston@gmail.com") == "g*****@gmail.com"


# ---- the email column ------------------------------------------------------------------

def test_register_with_email_and_bad_email_refused(tmp_path):
    """WHAT: a valid email is saved (in lower case); an invalid one is refused.
    WHY: the login code must go to a real-looking address.
    FAILS IF: the EMAIL_PATTERN check is removed from register."""
    users = make_users(tmp_path)
    assert users.register("anna", "Longenough1!", "Anna@Example.com")[0] is True
    assert users.get("anna")[4] == "anna@example.com"
    assert users.register("bob", "Longenough1!", "not-an-email")[0] is False


def test_set_email_checks_the_address(tmp_path):
    """WHAT: set_email saves a valid address and raises ValueError for an invalid one.
    WHY: older accounts add their email this way after the code check.
    FAILS IF: set_email stops validating or stops running the UPDATE."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    assert users.set_email("anna", "anna@example.com") == 1
    assert users.get("anna")[4] == "anna@example.com"
    with pytest.raises(ValueError):
        users.set_email("anna", "anna@")


def test_old_database_gets_the_email_column(tmp_path):
    """WHAT (edge case): a users table made before the email column gets it added, and its accounts are kept.
    WHY: your existing app.db was made without it; nobody should lose their account.
    FAILS IF: the PRAGMA / ALTER TABLE part of create_user_table is removed."""
    conn = sqlite3.connect(tmp_path / "old.db")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "username TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT DEFAULT 'user')")
    conn.execute("INSERT INTO users (username, password_hash) VALUES ('old', 'hash')")
    conn.commit()
    create_user_table(conn)
    users = UserManager(conn)
    assert users.get("old")[1] == "old"
    assert users.get("old")[4] is None