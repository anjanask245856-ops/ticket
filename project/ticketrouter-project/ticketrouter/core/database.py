"""Storage: two small SQLite database files in the data folder.

helpdesk.db   live tickets, user accounts and settings
reviews.db    results of the review study

Both are created automatically the first time they are needed.
"""
import sqlite3

from config import DATA_DIR, DEFAULT_THRESHOLD, HELPDESK_DB, REVIEWS_DB, STAFF
from core.passwords import hash_password

_set_up = set()   # database files whose tables have already been checked since the program started


def _open(path, setup):
    """Open a database file. The table setup runs once per program run, not on every click."""
    needs_setup = path not in _set_up or not path.exists()
    DATA_DIR.mkdir(exist_ok=True)
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row   # lets us read columns by name: row["status"]
    if needs_setup:
        setup(con)
        con.commit()
        _set_up.add(path)
    return con


def _setup_helpdesk(con):
    con.execute("""CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, customer TEXT, text TEXT,
        predicted TEXT, confidence REAL, department TEXT, priority TEXT, status TEXT,
        acknowledgement TEXT, draft TEXT, final_reply TEXT, edit_amount REAL, replied_at TEXT,
        username TEXT, replied_by TEXT, auto_routed INTEGER)""")
    # A helpdesk.db made by an earlier version of the project may lack the newer columns. Add them.
    existing = {row["name"] for row in con.execute("PRAGMA table_info(tickets)")}
    for column, kind in (("username", "TEXT"), ("replied_by", "TEXT"), ("auto_routed", "INTEGER")):
        if column not in existing:
            con.execute(f"ALTER TABLE tickets ADD COLUMN {column} {kind}")
    # Indexes keep "this department's open tickets" and "this customer's tickets" fast as tickets grow.
    con.execute("CREATE INDEX IF NOT EXISTS tickets_by_department ON tickets (department, status)")
    con.execute("CREATE INDEX IF NOT EXISTS tickets_by_customer ON tickets (username)")

    con.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY, name TEXT, role TEXT, department TEXT,
        salt TEXT, password_hash TEXT, default_password INTEGER DEFAULT 0)""")
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")

    if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        # First run: create the staff accounts listed in config.py.
        for username, name, role, department in STAFF:
            salt, password_hash = hash_password(username + "123")
            con.execute(
                "INSERT OR IGNORE INTO users (username, name, role, department, salt, password_hash, default_password) "
                "VALUES (?,?,?,?,?,?,1)", (username, name, role, department, salt, password_hash))


def _setup_reviews(con):
    con.execute("""CREATE TABLE IF NOT EXISTS reviews (
        ticket_id TEXT, reviewer TEXT, system TEXT, predicted TEXT, confidence REAL, manual_triage INTEGER,
        final_queue TEXT, priority TEXT, draft TEXT, final_reply TEXT, edit_amount REAL, reviewed_at TEXT)""")
    con.execute("CREATE INDEX IF NOT EXISTS reviews_by_reviewer ON reviews (reviewer, system)")


def helpdesk_db():
    """Connection to the live helpdesk database."""
    return _open(HELPDESK_DB, _setup_helpdesk)


def reviews_db():
    """Connection to the review study database."""
    return _open(REVIEWS_DB, _setup_reviews)


def get_threshold(con):
    """The confidence threshold the manager has set, or the default from config.py."""
    row = con.execute("SELECT value FROM settings WHERE key='threshold'").fetchone()
    return float(row["value"]) if row else DEFAULT_THRESHOLD


def set_threshold(con, value):
    con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('threshold', ?)", (str(value),))
    con.commit()


def ticket_code(number):
    """Ticket number shown to people, for example TR-0007."""
    return f"TR-{number:04d}"
