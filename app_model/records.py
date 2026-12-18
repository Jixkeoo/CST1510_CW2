"""
records.py - Week 10: your API data, stored in the 'records' table.

The table is created from raw.csv, so its columns are whatever your data has.
Each row can be found by its row_id (SQLite's built-in rowid).
"""

import pandas as pd


class RecordStore:
    """The API data kept in one SQLite table. One object = one connection + one table."""

    def __init__(self, conn, table="records"):
        self.conn = conn
        self.table = table

    def table_exists(self):
        """True if the table is already in the database."""
        cur = self.conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?", (self.table,))
        return cur.fetchone() is not None

    def load_csv(self, csv_path):
        """Copy a CSV file into the table (replacing what was there). Returns the number of rows."""
        df = pd.read_csv(csv_path)
        df.to_sql(self.table, self.conn, if_exists="replace", index=False)
        return len(df)

    def get_columns(self):
        """The column names of the table."""
        cur = self.conn.cursor()
        cur.execute(f"SELECT * FROM {self.table} LIMIT 0")
        return [column[0] for column in cur.description]

    def get_all(self):
        """Every row, as a table, with a row_id column at the front."""
        return pd.read_sql(f"SELECT rowid AS row_id, * FROM {self.table}", self.conn)

    def count(self):
        cur = self.conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {self.table}")
        return cur.fetchone()[0]

    def _check_column(self, column):
        """A ? can protect a value but not a column NAME, so names are checked against the real list."""
        if column not in self.get_columns():
            raise ValueError(f"Unknown column: {column}")

    def search(self, column, text):
        """Rows where a column contains some text."""
        self._check_column(column)
        sql = f"SELECT rowid AS row_id, * FROM {self.table} WHERE {column} LIKE ?"
        return pd.read_sql(sql, self.conn, params=(f"%{text}%",))

    def add(self, values):
        """INSERT one row. 'values' is a dictionary {column: value}."""
        for column in values:
            self._check_column(column)
        names = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        cur = self.conn.cursor()
        cur.execute(f"INSERT INTO {self.table} ({names}) VALUES ({marks})", tuple(values.values()))
        self.conn.commit()

    def update(self, row_id, column, value):
        """UPDATE one value in one row. Returns how many rows changed (0 if the row_id does not exist)."""
        self._check_column(column)
        cur = self.conn.cursor()
        cur.execute(f"UPDATE {self.table} SET {column} = ? WHERE rowid = ?", (value, row_id))
        self.conn.commit()
        return cur.rowcount

    def delete(self, row_id):
        """DELETE one row. Returns how many rows were deleted."""
        cur = self.conn.cursor()
        cur.execute(f"DELETE FROM {self.table} WHERE rowid = ?", (row_id,))
        self.conn.commit()
        return cur.rowcount