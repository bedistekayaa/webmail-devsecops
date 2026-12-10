"""SQLite data access. Every query is parameterized (no string building)."""
import os
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT NOT NULL REFERENCES users(username),
    recipient TEXT NOT NULL REFERENCES users(username),
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Mailbox listings filter on one user and sort by id: index both folders.
CREATE INDEX IF NOT EXISTS idx_messages_recipient ON messages(recipient, id);
CREATE INDEX IF NOT EXISTS idx_messages_sender ON messages(sender, id);
"""

# A mailbox page shows the latest PAGE_SIZE messages, so the cost of a page
# does not grow with the size of the mailbox.
PAGE_SIZE = 50

DEMO_USERS = ("alice", "bob", "carol")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    password = current_app.config["DEMO_PASSWORD"]
    if password:
        for name in DEMO_USERS:
            conn.execute(
                "INSERT OR IGNORE INTO users (username, password_hash) VALUES (?, ?)",
                (name, generate_password_hash(password)),
            )
        if conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
                ("bob", "alice", "Welcome", "Welcome to Secure Webmail, Alice!"),
            )
            conn.execute(
                "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
                ("carol", "alice", "Quarterly report", "The report is ready for review."),
            )
    conn.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    db_dir = os.path.dirname(app.config["DATABASE"])
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    with app.app_context():
        init_db()


def get_user(username):
    return get_db().execute(
        "SELECT username, password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()


def search_inbox(username, query=""):
    conn = get_db()
    if query:
        # Parameterized query; % and _ typed by the user are matched literally.
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        return conn.execute(
            "SELECT id, sender, recipient, subject, created_at FROM messages "
            "WHERE recipient = ? AND (subject LIKE ? ESCAPE '\\' OR body LIKE ? ESCAPE '\\') "
            "ORDER BY id DESC LIMIT ?",
            (username, like, like, PAGE_SIZE),
        ).fetchall()
    return conn.execute(
        "SELECT id, sender, recipient, subject, created_at FROM messages "
        "WHERE recipient = ? ORDER BY id DESC LIMIT ?",
        (username, PAGE_SIZE),
    ).fetchall()


def list_sent(username):
    return get_db().execute(
        "SELECT id, sender, recipient, subject, created_at FROM messages "
        "WHERE sender = ? ORDER BY id DESC LIMIT ?",
        (username, PAGE_SIZE),
    ).fetchall()


def get_message(message_id):
    return get_db().execute(
        "SELECT id, sender, recipient, subject, body, created_at FROM messages WHERE id = ?",
        (message_id,),
    ).fetchone()


def send_message(sender, recipient, subject, body):
    conn = get_db()
    conn.execute(
        "INSERT INTO messages (sender, recipient, subject, body) VALUES (?, ?, ?, ?)",
        (sender, recipient, subject, body),
    )
    conn.commit()
