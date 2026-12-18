# COVID Explorer

A Streamlit web app that fetches COVID-19 statistics for every country, stores them in a SQLite database,
and lets logged-in users search, chart and edit the data, or ask an AI questions about it.
Made for CST1510 (Coursework 2).

**Data:** COVID-19 totals by country from the disease.sh API, https://disease.sh/v3/covid-19/countries
(about 230 countries; columns: country, continent, cases, deaths, recovered, tests, population, active).

**Live app:** https://cst1510cw2-wxgtdoxt6ideth5wzruxf7.streamlit.app/

## Run it locally

```
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python fetch_data.py              # get the data from the API -> DATA/raw.csv
python load_data.py               # copy it into the database -> DATA/app.db
streamlit run main.py             # start the app, then register and log in
```

For the Ask AI page, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your Groq key in it
(free at console.groq.com). This file is in `.gitignore` and is never uploaded.

## Pages

| Page | What it does |
|---|---|
| Home | register and log in |
| Data | search, filter (slider on cases) and sort the table |
| Dashboard | charts by continent: cases, deaths, deaths per million |
| Manage | add, edit and delete rows |
| Ask AI | chat with an AI about a summary of the data |

## Project structure

| File | Job |
|---|---|
| `fetch_data.py` | calls the API, tidies the table, saves `DATA/raw.csv` |
| `load_data.py` | creates the tables and loads the CSV into the database |
| `main.py`, `pages/` | the Streamlit app |
| `app_model/db.py` | connects to the database |
| `app_model/schema.py` | creates the users table |
| `app_model/users.py` | bcrypt hashing, register, login |
| `app_model/records.py` | read, search, add, edit and delete data (SQL with `?` placeholders) |
| `app_model/session.py` | remembers who is logged in and protects pages |
| `app_model/ai.py` | builds a data summary and asks the AI |
| `tests/test_project.py` | automatic tests |

## Security

- Passwords are hashed with bcrypt (salted); the plain password is never stored.
- All SQL uses `?` placeholders; column names are checked against the real columns, which blocks SQL injection.
- The login message is the same for an unknown user and a wrong password.
- `DATA/app.db` and `.streamlit/secrets.toml` are in `.gitignore` and never uploaded.

## Tests

Run `python -m pytest` from the project folder. The tests use a temporary database and a fake AI client, so they need no internet and no API key.