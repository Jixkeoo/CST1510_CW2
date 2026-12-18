"""
home.py - the home page: register and log in here. main.py shows it first.

Logging in has two steps when Gmail is set up in the secrets:
  1. username + password (checked with bcrypt)
  2. a 6-digit code (made with pyotp) sent to the user's email
An account with no email yet is asked for one; the code is sent there, which proves the address is theirs.
"""

import smtplib

import streamlit as st

from app_model.db import connect_database
from app_model.mailer import EmailSender
from app_model.session import log_in, log_out
from app_model.two_factor import OneTimeCode
from app_model.users import UserManager


def read_secret(name):
    """One value from the secrets ("" if it is missing or there is no secrets file)."""
    try:
        return st.secrets.get(name, "")
    except Exception:          # no secrets file
        return ""


def make_sender():
    """The Gmail sender, or None if GMAIL_ADDRESS / GMAIL_APP_PASSWORD are not in the secrets."""
    address, app_password = read_secret("GMAIL_ADDRESS"), read_secret("GMAIL_APP_PASSWORD")
    return EmailSender(address, app_password) if address and app_password else None


def reset_login():
    """Forget a half-finished login and go back to the password step."""
    st.session_state["login_step"] = "password"
    st.session_state["pending"] = {}


def send_code(username, email):
    """Make a new secret, email its code, remember the attempt. Returns True if the email was sent."""
    secret = OneTimeCode.new_secret()
    code = OneTimeCode(secret).current()
    try:
        sender.send_code(email, code, OneTimeCode.VALID_MINUTES)
    except (smtplib.SMTPException, OSError) as error:
        st.error(f"Could not send the email: {error}")
        return False
    # the secret stays on the server, in this user's session only; the browser never sees it
    st.session_state["pending"] = {"username": username, "email": email, "secret": secret, "tries": 0}
    st.session_state["login_step"] = "code"
    return True


def finish_login(username):
    """Both steps passed: make the ADMIN_USERNAME account admin if needed, then log in."""
    user = users.get(username)
    admin = read_secret("ADMIN_USERNAME")
    if admin and user[1].lower() == admin.lower() and user[3] != "admin":
        users.update_role(user[1], "admin")
        user = users.get(user[1])
    log_in(user[1], user[3])
    reset_login()
    st.rerun()                         # main.py runs again and shows the pages of this role


st.title("CST1510 Data App")
conn = connect_database()
users = UserManager(conn)
sender = make_sender()

if "login_step" not in st.session_state:
    reset_login()
if "login_message" in st.session_state:          # a message kept across st.rerun()
    st.warning(st.session_state.pop("login_message"))

if st.session_state["logged_in"]:
    st.success(f"You are logged in as {st.session_state['username']} ({st.session_state['role']}).")
    st.write("Use the menu on the left.")
    if st.button("Log out"):
        log_out()
        st.rerun()                     # main.py runs again and rebuilds the menu

elif st.session_state["login_step"] == "email":
    # step 2a: an older account with no email yet
    st.subheader("Add your email")
    st.write("Your account has no email yet. We will send a code to it, to check that it is yours.")
    with st.form("email_form"):
        email = st.text_input("Email")
        if st.form_submit_button("Send the code"):
            email = email.strip().lower()
            if not UserManager.is_valid_email(email):
                st.error("Please enter a valid email address.")
            elif send_code(st.session_state["pending"]["username"], email):
                st.rerun()
    if st.button("Cancel"):
        reset_login()
        st.rerun()

elif st.session_state["login_step"] == "code":
    # step 2b: check the emailed code
    pending = st.session_state["pending"]
    st.subheader("Check your email")
    st.write(f"We sent a 6-digit code to **{EmailSender.mask(pending['email'])}**. "
             f"It is valid for {OneTimeCode.VALID_MINUTES} minutes.")
    with st.form("code_form"):
        typed = st.text_input("Code", max_chars=6)
        if st.form_submit_button("Log in"):
            if OneTimeCode(pending["secret"]).verify(typed):
                if users.get(pending["username"])[4] != pending["email"]:
                    users.set_email(pending["username"], pending["email"])   # the new address is now proven
                finish_login(pending["username"])
            else:
                pending["tries"] += 1
                left = OneTimeCode.MAX_TRIES - pending["tries"]
                if left <= 0:
                    st.session_state["login_message"] = "Too many wrong codes. Please log in again."
                    reset_login()
                    st.rerun()
                st.error(f"Wrong or expired code. {left} tries left.")
    left_col, right_col = st.columns(2)
    if left_col.button("Send a new code"):
        if send_code(pending["username"], pending["email"]):
            st.rerun()
    if right_col.button("Cancel"):
        reset_login()
        st.rerun()

else:
    # step 1: username + password (and registration)
    if sender is None:
        st.caption("Two-step login is off: GMAIL_ADDRESS and GMAIL_APP_PASSWORD are not in the secrets.")
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Next")
        if submitted:
            ok, message = users.login(username, password)
            if not ok:
                st.error(message)
            else:
                user = users.get(username.strip())
                if sender is None:
                    finish_login(user[1])                    # no Gmail set up: password only
                elif user[4]:
                    if send_code(user[1], user[4]):
                        st.rerun()
                else:
                    st.session_state["pending"] = {"username": user[1]}
                    st.session_state["login_step"] = "email"
                    st.rerun()

    with register_tab:
        with st.form("register_form"):
            new_name = st.text_input("Choose a username")
            new_email = st.text_input("Email (login codes are sent here)")
            new_password = st.text_input(
                "Choose a password", type="password",
                help="At least 8 characters, with an uppercase letter, a lowercase letter, a number and a special character.",
            )
            st.caption("8+ characters · uppercase · lowercase · number · special character (! ? @ # …)")
            confirm = st.text_input("Confirm password", type="password")
            registered = st.form_submit_button("Register")
        if registered:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                ok, message = users.register(new_name, new_password, new_email)
                if ok:
                    st.success(message)
                else:
                    st.error(message)

conn.close()