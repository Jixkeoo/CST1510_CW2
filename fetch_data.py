"""
fetch_data.py - Week 8: get data from an API and save it as DATA/raw.csv.

Run it:  python fetch_data.py
"""

from pathlib import Path

import pandas as pd
import requests

# ---- Settings: the only part you change for your own data ------------------

URL = "https://disease.sh/v3/covid-19/countries"
PARAMS = {}
RECORDS_KEY = None

RENAME = {}
KEEP = ["country", "continent", "cases", "deaths", "recovered", "tests", "population", "active",
        "deaths_per_million", "fatality_rate"]
MUST_HAVE = ["cases","continent"]

RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"

# ---- The class ----------------------------------------------------------------


class DataFetcher:
    """Gets records from one API, tidies them and saves them as a CSV file."""

    def __init__(self, url, params, records_key, rename, keep, must_have):
        self.url = url
        self.params = params
        self.records_key = records_key
        self.rename = rename
        self.keep = keep
        self.must_have = must_have

    def get_data(self):
        """Ask the API for data. Returns the JSON reply, or None if something went wrong."""
        try:
            response = requests.get(self.url, params=self.params, timeout=15)
            response.raise_for_status()          # turns 404, 500 ... into an error
            return response.json()
        except requests.RequestException as error:
            print("Could not get the data:", error)
            return None

    def make_table(self, data):
        """Turn the JSON reply into a pandas table."""
        records = data[self.records_key] if self.records_key else data
        return pd.json_normalize(records, sep="_")      # nested {"a": {"b": 1}} becomes column a_b

    def tidy_data(self, df):
        """Rename, keep and clean the columns."""
        df = df.rename(columns=self.rename)
        df = df.replace("", pd.NA)                       # the API sends "" for a missing continent
        df = df[self.keep]
        df = df.dropna(subset=self.must_have)
        return df

    @staticmethod
    def save_data(df, path):
        """Save the table as a CSV file."""
        path.parent.mkdir(exist_ok=True)
        df.to_csv(path, index=False)
        print(f"Saved {len(df)} rows to {path}")

    def run(self, path):
        """All the steps in order. Returns the table, or None if the API failed."""
        data = self.get_data()
        if data is None:
            return None
        table = self.tidy_data(self.make_table(data))
        self.save_data(table, path)
        return table


class CovidFetcher(DataFetcher):
    """A DataFetcher for the COVID API: same steps, plus two columns that make countries comparable."""

    def tidy_data(self, df):
        # raw totals favour big countries, so add rates before the parent class keeps the columns
        population = df["population"].where(df["population"] > 0)    # 0 becomes empty: no division by zero
        cases = df["cases"].where(df["cases"] > 0)
        df["deaths_per_million"] = (df["deaths"] / population * 1_000_000).round(1)
        df["fatality_rate"] = (df["deaths"] / cases * 100).round(2)  # % of known cases that died
        return super().tidy_data(df)


if __name__ == "__main__":
    fetcher = CovidFetcher(URL, PARAMS, RECORDS_KEY, RENAME, KEEP, MUST_HAVE)
    table = fetcher.run(RAW_FILE)
    if table is not None:
        print(table.head())