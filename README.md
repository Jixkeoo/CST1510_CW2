# COVID Explorer

A Streamlit web app that fetches COVID-19 statistics for every country, stores them in a SQLite database,
and lets logged-in users search, filter, chart and download the data, or ask an AI questions about it.
Admins can also add, edit and delete rows. Made for CST1510 (Coursework 2).

**Data:** COVID-19 totals by country from the disease.sh API, https://disease.sh/v3/covid-19/countries
(about 230 countries; columns: country, continent, cases, deaths, recovered, tests, population, active,
plus two calculated columns: `deaths_per_million` and `fatality_rate` = deaths / cases in %).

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

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in:

- `AI_API_KEY`: your Groq key (free at console.groq.com), for the Ask AI page.
- `ADMIN_USERNAME`: the username that becomes admin the next time it logs in.

`secrets.toml` is in `.gitignore` and is never uploaded. On Streamlit Cloud the same two values go in *Settings > Secrets*.

## Pages

| Page | Who | What it does |
|---|---|---|
| Home | everyone | register and log in |
| Data | logged in | search, filter with a range slider, sort, and download the rows as CSV |
| Dashboard | logged in | group by continent, averages per group, top 10 countries for any number column |
| Manage | admin only | add, edit and delete rows, with input checks |
| Ask AI | logged in | chat with an AI about a summary of the data |

## Project structure

| File | Job |
|---|---|
| `fetch_data.py` | `DataFetcher` class: calls the API, tidies the table, saves `DATA/raw.csv`; `CovidFetcher` inherits from it and adds the two rate columns |
| `load_data.py` | creates the tables and loads the CSV into the database |
| `main.py`, `pages/` | the Streamlit app |
| `app_model/db.py` | connects to the database |
| `app_model/schema.py` | creates the users table |
| `app_model/users.py` | `UserManager` class: bcrypt hashing, register (with input rules), login, roles |
| `app_model/records.py` | `RecordStore` class: read, search, add, edit and delete data (SQL with `?` placeholders) |
| `app_model/session.py` | remembers who is logged in and protects pages |
| `app_model/ai.py` | builds a data summary and asks the AI |
| `tests/test_project.py` | 22 automatic tests |

## Security

- Passwords are hashed with bcrypt (salted); the plain password is never stored.
- All SQL uses `?` placeholders; column names are checked against the real columns, which blocks SQL injection.
- The login message is the same for an unknown user and a wrong password.
- Usernames: 1 to 30 characters, letters, digits and `_` only. Passwords: 8 characters or more.
- Only an admin can change the data; every other page needs a login.
- `DATA/app.db` and `.streamlit/secrets.toml` are in `.gitignore` and never uploaded.

## Limits

On Streamlit Cloud the disk is not permanent: the database is rebuilt from `DATA/raw.csv` when the app restarts,
so accounts created online and changes made on the Manage page are lost. A real product would use a hosted database.

## Tests

Run `python -m pytest -v` from the project folder (22 tests). They use a temporary database and a fake AI client,
so they need no internet and no API key and never touch `DATA/app.db`.

| Area | Test | What it checks |
|---|---|---|
| Users | `test_register_then_login` | a new user can register and log in |
| Users | `test_wrong_password_is_refused` | a wrong password is refused |
| Users | `test_unknown_user_and_wrong_password_give_the_same_message` | no hint about which usernames exist |
| Users | `test_duplicate_username_is_refused` | `ANNA` is refused when `anna` exists |
| Users | `test_empty_username_is_refused` | a name of only spaces is refused (edge case) |
| Users | `test_password_length_boundary` | 7 characters refused, 8 accepted (edge case) |
| Users | `test_password_is_not_stored_as_plain_text` | only a bcrypt hash is stored |
| Users | `test_same_password_gives_different_hashes` | a random salt is used |
| Users | `test_username_rules` | too long names or symbols are refused (edge case) |
| Data | `test_add_update_delete` | the three Manage actions work |
| Data | `test_update_and_delete_unknown_row_return_zero` | a missing row_id changes nothing (edge case) |
| Data | `test_search_finds_a_known_row` | search returns the right rows |
| Data | `test_sql_injection_in_column_name_is_blocked` | SQL in a column name is refused |
| Data | `test_add_with_unknown_column_is_blocked` | an unknown column is refused (edge case) |
| Data | `test_load_csv_and_table_exists` | the database can be built from the CSV |
| Fetch | `test_tidy_drops_rows_with_an_empty_continent` | rows with `""` as continent are removed (edge case) |
| Fetch | `test_covid_fetcher_adds_rates_without_dividing_by_zero` | rates are added, 0 gives an empty value (edge case) |
| AI | `test_summary_mentions_rows_and_columns` | the AI summary has the size and columns |
| AI | `test_summary_counts_the_categories` | the AI summary counts each category |
| AI | `test_ask_ai_sends_history_then_question_and_returns_the_answer` | chat history is sent in the right order (mock) |
| AI | `test_ask_ai_without_a_key_does_not_crash` | no key gives a message, not a crash (edge case) |
| AI | `test_ask_ai_service_error_does_not_crash` | an API error gives a message, not a crash (mock) |