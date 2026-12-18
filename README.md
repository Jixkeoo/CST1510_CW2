<div align="center">

# COVID Explorer

**A secure Streamlit web app to explore, chart and question COVID-19 statistics for every country.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/tests-37%20passed-brightgreen.svg)](#testing)

[Live App](https://cst1510cw2-wxgtdoxt6ideth5wzruxf7.streamlit.app/)

</div>

---

## About

COVID Explorer fetches COVID-19 totals for about 230 countries from the [disease.sh API](https://disease.sh/v3/covid-19/countries),
stores them in a SQLite database and lets logged-in users search, filter, chart and download the data, or ask an AI questions about it.
It is built for anyone who wants to easily compare countries and continents fairly, thanks to two calculated rates (deaths_per_million and fatality_rate) that make big and small countries comparable.

## Features

- **Secure login**: registration and sign-in with bcrypt-hashed, salted passwords and a strong password policy.
- **Two-step login**: a 6-digit one-time code send by mail with Gmail SMTP after the password.
- **Roles**: user (read), editor (can change the data) and admin (can also manage accounts). The menu only shows the pages each role may use
- **SQLite database**: full CRUD using parameterised queries and checked column names.
- **Data page**: search, range slider, sorting and CSV download.
- **Dashboard**: metrics, averages per continent and a top 10 for any number column.
- **Manage page**: add, edit and delete rows.
- **Users page**: admins change roles or delete accounts.
- **AI chat page**: ask questions about the data using Groq.
- **37 automated tests**, including edge cases and mocking.

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.11+ |
| Web app | Streamlit (st.navigation, session state, custom theme) |
| Database | SQLite |
| Security | bcrypt, pyotp, gmailsmtp |
| Data | pandas, requests |
| AI | Groq API (through the openai library) |
| Testing | pytest |

## Getting Started

**Prerequisites:** Python 3.11+ and Git.

```bash
git clone https://github.com/jixkeoo/CST1510_CW2.git
cd CST1510_CW2
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python fetch_data.py
python load_data.py
streamlit run main.py
```

### Configuration

Secrets are stored in .streamlit/secrets.toml. Never commit this file (it is listed in .gitignore).
Copy .streamlit/secrets.toml.example and fill in your values:

```toml
AI_API_KEY = "ai-key"
ADMIN_USERNAME = "username"
GMAIL_ADDRESS = "addressemail@gmail.com"
GMAIL_APP_PASSWORD = "app-password"
```

The gmail app password is created at https://myaccount.google.com/apppasswords. Without the two Gmail values, the app still works with password-only login.

The look of the app is set in .streamlit/config.toml (this file is committed).

## Usage

1. Register with a username, an email and a strong password, then log in and type the code sent by email.
2. Open the Data page to search, filter, sort and download the data.
3. Open the Dashboard to compare continents and see the top 10 countries.
4. As an editor or admin, add, edit or delete rows on the Manage page.
5. As an admin, change roles or delete accounts on the Users page.
6. Open the Ask AI page to ask questions about the data.


## Project Structure

```text
CST1510_CW2/
├── main.py                  # entry point
├── home.py                  # home page: register, log in, emailed code
├── pages/
│   ├── 1_Data.py            # search, slider, sort, CSV download
│   ├── 2_Dashboard.py       # metrics and charts
│   ├── 3_Manage.py          # add, edit, delete rows
│   ├── 4_Ask_AI.py          # aI chat
│   └── 5_Users.py           # roles and accounts
├── app_model/
│   ├── db.py                # database connection
│   ├── schema.py            # users table
│   ├── users.py             # userManager class: hashing, password rules, register, login, roles
│   ├── records.py           # recordStore class: CRUD for the data, column checks
│   ├── session.py           # session state, role refresh, page protection
│   ├── two_factor.py        # oneTimeCode class with pyotp login codes
│   ├── mailer.py            # emailSender class with Gmail SMTP
│   └── ai.py                # data summary and AI requests
├── tests/
│   ├── test_project.py      # users, data, fetching, AI
│   ├── test_roles.py        # roles and accounts
│   └── test_two_factor.py   # login codes, email, email column
├── DATA/
│   ├── raw.csv              # data from the API
│   └── app.db               # sQLite database (not committed)
├── fetch_data.py            # dataFetcher and CovidFetcher classes: download and clean the data
├── load_data.py             # loads the CSV into SQLite
├── .streamlit/
│   ├── config.toml          # theme
│   ├── secrets.toml         # keys and passwords (not committed)
│   └── secrets.toml.example # template for secrets.toml
├── requirements.txt
├── .gitignore
└── README.md
```

## Security

- Passwords are hashed and salted with bcrypt.
- Password policy: at least 8 characters with an uppercase letter, a lowercase letter, a number and a special character.
- Two-step login: after the password, a one-time code (valid 5 minutes, 5 tries) is emailed.
- All SQL uses parameterised queries, column names are checked against the real columns, which blocks SQL injection.
- The login message is the same for an unknown user and a wrong password.
- Password hashes are never shown, even on the admin Users page.
- Secrets are kept in .streamlit/secrets.toml or Streamlit Cloud Secrets, never in the code or on GitHub.

## Testing

```bash
python -m pytest -v
```

37 tests run without internet or API keys: each one uses a temporary database, and the AI client and Gmail server
are replaced by fakes. Every test has a docstring explaining what it checks, why, and what would make it fail.

## Deployment

The app is deployed on Streamlit Community Cloud: https://cst1510cw2-wxgtdoxt6ideth5wzruxf7.streamlit.app/.

1. Push the repository to GitHub (DATA/raw.csv is committed; app.db and secrets.toml are not).
2. Create a new app at https://share.streamlit.io and select main.py on the main branch.
3. Paste the four values of secrets.toml under *Settings → Secrets*.


## Author

**Leon Beaupere** - M01148407 - [GitHub](https://github.com/jixkeoo)
Built for **CST1510**, Middlesex University.

## Acknowledgements

- **Data:** [disease.sh – Open Disease Data API](https://disease.sh/) (COVID-19 totals by country)
- **Libraries:** [requests](https://docs.python-requests.org/en/latest/index.html), [Streamlit](https://docs.streamlit.io/), [bcrypt](https://pypi.org/project/bcrypt/), [pandas](https://pandas.pydata.org/), [pyotp](https://pyauth.github.io/pyotp/), [openai](https://github.com/openai/openai-python), [pytest](https://docs.pytest.org/)
- **AI service:** [Groq](https://console.groq.com/)
- **Generative AI:** Claude was used for translation, to help restructure the code into classes and explain how to write tests and features (role, code by mail, password rules). All code was write, run and tested by Leon Beaupere.