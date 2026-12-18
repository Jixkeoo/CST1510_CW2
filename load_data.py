"""
load_data.py - Week 10: fill the database. Safe to run again.

Run it:  python load_data.py
"""

from pathlib import Path

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_user_table
from app_model.users import UserManager

DATA_FOLDER = Path(__file__).parent / "DATA"


if __name__ == "__main__":
    conn = connect_database()
    create_user_table(conn)
    store = RecordStore(conn)
    users = UserManager(conn)

    csv_file = DATA_FOLDER / "raw.csv"
    if csv_file.exists():
        store.load_csv(csv_file)
        print(f"Loaded {store.count()} rows into the records table.")
    else:
        print("DATA/raw.csv not found - run fetch_data.py first.")

    moved = users.migrate_users_file(DATA_FOLDER / "users.txt")
    print(f"Moved {moved} user(s) from users.txt into the users table.")
    conn.close()