"""
users.py - Week 10: everything about users, now stored in the database.

register and login keep the Week 9 shape: they return (True or False, message).
"""

import re
import sqlite3

import bcrypt
import pandas as pd


class UserManager:
    """Registers, finds and logs in the users stored in the 'users' table."""

    ROLES = ("user", "editor", "admin")       # user: look only; editor: change the data; admin: data + accounts
    MIN_PASSWORD_LENGTH = 8
    MAX_USERNAME_LENGTH = 30
    USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]+")      # letters, digits and _ only

    def __init__(self, conn):
        self.conn = conn

    # ---- passwords (Week 9) ---------------------------------------------------
    # static: they need no connection and no object data, only the password

    @staticmethod
    def generate_hash(password):
        """Turn a password into a bcrypt hash (returned as text)."""
        byte_password = password.encode("utf-8")
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(byte_password, salt)
        return hashed.decode("utf-8")

    @staticmethod
    def is_valid_hash(password, hashed):
        """True if the password matches the stored hash."""
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

    # ---- SQL: create, read, update, delete ---------------------------------

    def add(self, username, password_hash, role="user"):
        """INSERT one user. Raises sqlite3.IntegrityError if the username is taken."""
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role),
        )
        self.conn.commit()

    def get(self, username):
        """SELECT one user: (id, username, password_hash, role), or None."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        return cur.fetchone()

    def get_all(self):
        """SELECT every user."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM users")
        return cur.fetchall()

    def list_accounts(self):
        """Every account as a table WITHOUT the password hashes (safe to show on a page)."""
        cur = self.conn.cursor()
        cur.execute("SELECT id, username, role FROM users ORDER BY username")
        return pd.DataFrame(cur.fetchall(), columns=["id", "username", "role"])

    def update_role(self, username, new_role):
        """UPDATE one user's role. Returns how many users changed (0 if the username does not exist)."""
        if new_role not in self.ROLES:
            raise ValueError(f"Unknown role: {new_role}")
        cur = self.conn.cursor()
        cur.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
        self.conn.commit()
        return cur.rowcount

    def delete(self, username):
        """DELETE one user. Returns how many users were deleted. (Without the WHERE it would delete everybody!)"""
        cur = self.conn.cursor()
        cur.execute("DELETE FROM users WHERE username = ?", (username,))
        self.conn.commit()
        return cur.rowcount

    # ---- register and log in ----------------------------------------------------

    def register(self, username, password):
        """Add a new user. Returns (True or False, a message)."""
        username = username.strip()
        if username == "":
            return False, "Username cannot be empty."
        if len(username) > self.MAX_USERNAME_LENGTH:
            return False, f"Username must be at most {self.MAX_USERNAME_LENGTH} characters."
        if not self.USERNAME_PATTERN.fullmatch(username):
            return False, "Username can only contain letters, digits and _."
        if len(password) < self.MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {self.MIN_PASSWORD_LENGTH} characters."
        try:
            self.add(username, self.generate_hash(password))
        except sqlite3.IntegrityError:          # the UNIQUE rule on username
            return False, "That username is already taken."
        return True, "Registered. You can log in now."

    def login(self, username, password):
        """Check a username and password. Returns (True or False, a message)."""
        user = self.get(username.strip())
        if user is not None and self.is_valid_hash(password, user[2]):
            return True, "Welcome back!"
        return False, "Wrong username or password."      # same message for both problems

    def migrate_users_file(self, path):
        """Copy the users from the Week 9 users.txt into the database. Returns how many were added."""
        if not path.exists():
            return 0
        added = 0
        with open(path, "r") as file:
            for line in file:
                name, password_hash = line.strip().split(",", 1)
                if self.get(name) is None:
                    self.add(name, password_hash)
                    added += 1
        return added