"""User accounts: sign in, create a customer account, change a password."""
import re

import pandas as pd

from config import MIN_PASSWORD_LENGTH
from core.passwords import check_password, hash_password

_USERNAME = re.compile(r"[a-z0-9_]{3,20}")


def sign_in(con, username, password):
    """Return the user's details when the username and password match, otherwise None."""
    row = con.execute("SELECT * FROM users WHERE username=?", (username.strip().lower(),)).fetchone()
    if row and check_password(password, row["salt"], row["password_hash"]):
        return {key: row[key] for key in ("username", "name", "role", "department", "default_password")}
    return None


def register_customer(con, username, name, password):
    """Create a customer account. Returns an error message, or None when it worked."""
    username = username.strip().lower()
    if not _USERNAME.fullmatch(username):
        return "Username must be 3 to 20 letters, numbers or underscores."
    if not name.strip():
        return "Please enter your name."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if con.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
        return "That username is already taken."
    salt, password_hash = hash_password(password)
    con.execute(
        "INSERT INTO users (username, name, role, department, salt, password_hash, default_password) "
        "VALUES (?,?,'customer',NULL,?,?,0)", (username, name.strip(), salt, password_hash))
    con.commit()
    return None


def change_password(con, user, old, new, repeat):
    """Change the signed-in user's password. Returns an error message, or None when it worked."""
    row = con.execute("SELECT salt, password_hash FROM users WHERE username=?", (user["username"],)).fetchone()
    if not check_password(old, row["salt"], row["password_hash"]):
        return "Current password is not correct."
    if len(new) < MIN_PASSWORD_LENGTH:
        return f"New password must be at least {MIN_PASSWORD_LENGTH} characters."
    if new != repeat:
        return "The two new passwords do not match."
    salt, password_hash = hash_password(new)
    con.execute("UPDATE users SET salt=?, password_hash=?, default_password=0 WHERE username=?",
                (salt, password_hash, user["username"]))
    con.commit()
    user["default_password"] = 0
    return None


def list_accounts(con):
    """All accounts as a table, without any password data."""
    return pd.read_sql("SELECT username, name, role, department FROM users ORDER BY role, username", con)
