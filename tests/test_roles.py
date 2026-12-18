"""
tests/test_roles.py - checks for roles and account management (no internet, temporary database).

Run them with the other tests:  python -m pytest -v
"""

import pytest

from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.users import UserManager


def make_users(tmp_path):
    """A UserManager on an empty temporary database."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return UserManager(conn)


def test_new_accounts_start_as_user(tmp_path):
    """WHAT: a new account gets the role 'user'.
    WHY: nobody should get extra rights just by registering.
    FAILS IF: the DEFAULT 'user' in schema.py or the role in add() changes."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    assert users.get("anna")[3] == "user"


def test_role_can_be_changed_and_changed_back(tmp_path):
    """WHAT: an account can be made editor, admin, then user again.
    WHY: this is what the Users page does.
    FAILS IF: update_role stops running the UPDATE or stops returning cur.rowcount."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    for role in ("editor", "admin", "user"):
        assert users.update_role("anna", role) == 1
        assert users.get("anna")[3] == role


def test_unknown_role_is_refused(tmp_path):
    """WHAT (edge case): a role that is not user, editor or admin raises ValueError and changes nothing.
    WHY: a typo like 'admn' would leave an account with a role no page understands.
    FAILS IF: the ROLES check is removed from update_role."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    with pytest.raises(ValueError):
        users.update_role("anna", "superuser")
    assert users.get("anna")[3] == "user"


def test_delete_account(tmp_path):
    """WHAT: delete removes the account (returns 1), and deleting it again returns 0.
    WHY: the Users page uses the 0 to say the account no longer exists.
    FAILS IF: delete stops returning cur.rowcount or loses its WHERE."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    users.register("bob", "Longenough1!")
    assert users.delete("anna") == 1
    assert users.get("anna") is None
    assert users.get("bob") is not None
    assert users.delete("anna") == 0


def test_account_list_has_no_password_hashes(tmp_path):
    """WHAT: the table shown on the Users page has only id, username and role.
    WHY: password hashes must never be shown on a page, even to an admin.
    FAILS IF: list_accounts selects password_hash or uses SELECT *."""
    users = make_users(tmp_path)
    users.register("anna", "Longenough1!")
    table = users.list_accounts()
    assert list(table.columns) == ["id", "username", "role"]
    assert not table.astype(str).apply(lambda col: col.str.startswith("$2b$")).any().any()