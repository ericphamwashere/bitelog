"""The synthetic classroom demo account.

The password below is intentionally public. It protects nothing real, so it
may only be created in a local database whose name ends in ``_demo``. Never
use it anywhere else, and never host a database that contains this account.
"""

from __future__ import annotations

import bcrypt
import psycopg

DEMO_USERNAME = "demo_reviewer"
DEMO_PASSWORD = "BiteLog-Demo-Only-2026"
DEMO_EMAIL = "demo_reviewer@example.com"  # example.com is reserved for examples
DEMO_DISPLAY_NAME = "Demo Only"

DATABASE_SUFFIX = "_demo"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def check_demo_target(conninfo: str) -> None:
    """Raise ValueError unless ``conninfo`` is a local ``*_demo`` database."""
    params = psycopg.conninfo.conninfo_to_dict(conninfo)
    name = params.get("dbname") or ""
    if not name.endswith(DATABASE_SUFFIX):
        raise ValueError(f"database {name!r} must have a name ending in {DATABASE_SUFFIX!r}")
    if params.get("service"):
        raise ValueError("connection service files aren't allowed for the demo account")
    host = params.get("host")
    address = params.get("hostaddr")
    if host not in LOCAL_HOSTS or (address and address not in LOCAL_HOSTS):
        raise ValueError("the demo account can only be created on this computer (localhost)")


def ensure_demo_account(conn: psycopg.Connection) -> str:
    """Create the demo account, or restore its documented password.

    Returns "created", "password reset", or "unchanged". Touches no other
    account, and raises ValueError if the name or email belongs to one.
    """
    with conn.transaction():
        rows = conn.execute(
            "SELECT user_id, username, email, password_hash, role FROM users "
            "WHERE username = %s OR email = %s",
            (DEMO_USERNAME, DEMO_EMAIL),
        ).fetchall()
        password = DEMO_PASSWORD.encode()
        if not rows:
            password_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode()
            conn.execute(
                "INSERT INTO users (username, email, password_hash, display_name, role) "
                "VALUES (%s, %s, %s, %s, 'user')",
                (DEMO_USERNAME, DEMO_EMAIL, password_hash, DEMO_DISPLAY_NAME),
            )
            return "created"
        user_id, username, email, stored_hash, role = rows[0]
        if len(rows) != 1 or (username, email, role) != (DEMO_USERNAME, DEMO_EMAIL, "user"):
            raise ValueError("another account already uses the demo username or email")
        try:
            if bcrypt.checkpw(password, stored_hash.encode()):
                return "unchanged"
        except ValueError:
            pass
        password_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode()
        conn.execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                     (password_hash, user_id))
        return "password reset"
