"""
schema.py - Week 10: create the tables.
"""


def create_user_table(conn):
    """Create the users table if it is not there yet, and add any column an older database is missing."""
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user',
            email         TEXT
        )
    """)
    # a database made before the email column existed: add it without losing the accounts
    columns = [row[1] for row in cur.execute("PRAGMA table_info(users)")]
    if "email" not in columns:
        cur.execute("ALTER TABLE users ADD COLUMN email TEXT")
    conn.commit()