"""Register / log in with username or email + password, or with Google."""
import hashlib, hmac, os, re, sqlite3, time
from contextlib import closing
from pathlib import Path
import streamlit as st

DB = Path("data/users.db")

def _run(sql, args=()):
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as con, con:
        con.execute("""CREATE TABLE IF NOT EXISTS accounts(
            username TEXT PRIMARY KEY, email TEXT UNIQUE, salt BLOB, hash BLOB,
            fails INTEGER DEFAULT 0, locked_until REAL DEFAULT 0)""")
        return con.execute(sql, args).fetchone()

def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)

def register(username, email, password, confirm):
    """Return an error message, or None on success."""
    username, email = username.strip().lower(), email.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.]{3,30}", username):
        return "Username: 3–30 letters, numbers, dots or underscores."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if password != confirm:
        return "Passwords do not match."
    salt = os.urandom(16)
    try:
        _run("INSERT INTO accounts(username,email,salt,hash) VALUES(?,?,?,?)",
             (username, email, salt, _hash(password, salt)))
    except sqlite3.IntegrityError:
        return "That username or email is already registered."

def check_login(identifier, password):
    """Return the username if correct, else None. Locks for 15 minutes after 5 failures."""
    key = identifier.strip().lower()
    row = _run("SELECT username,salt,hash,fails,locked_until FROM accounts WHERE username=? OR email=?", (key, key))
    if not row or time.time() < row[4]:
        return None
    username, salt, stored, fails, _ = row
    if hmac.compare_digest(stored, _hash(password, salt)):
        _run("UPDATE accounts SET fails=0 WHERE username=?", (username,))
        return username
    fails += 1
    _run("UPDATE accounts SET fails=?, locked_until=? WHERE username=?",
         (fails % 5, time.time() + 900 if fails >= 5 else 0, username))
    return None

def log_out():
    google = st.user.get("is_logged_in")
    st.session_state.clear()
    if google:
        st.logout()

def require_user():
    """Stop the page unless the visitor is signed in."""
    if st.session_state.get("username"):
        return
    if st.user.get("is_logged_in") and st.user.get("email_verified"):
        return
    st.title("EngageMind AI")
    login_tab, register_tab = st.tabs(["Log in", "Register"])
    with login_tab:
        with st.form("login"):
            who = st.text_input("Username or email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in"):
                if user := check_login(who, password):
                    st.session_state["username"] = user
                    st.rerun()
                st.error("Wrong details, or too many attempts. Try again in 15 minutes if locked.")
        st.button("Continue with Google", on_click=st.login)
    with register_tab:
        with st.form("register"):
            username = st.text_input("Username")
            email = st.text_input("Email")
            new = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            if st.form_submit_button("Register"):
                if error := register(username, email, new, confirm):
                    st.error(error)
                else:
                    st.success("Account created. Open the Log in tab to sign in.")
    st.stop()