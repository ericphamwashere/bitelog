"""The synthetic classroom demo accounts.

The passwords below are intentionally public. They protect nothing real, so the
accounts may only be created in a local database whose name ends in ``_demo``.
Never use these passwords anywhere else, and never host a database that
contains these accounts. ``demo_admin`` is the only account the project ever
creates with the ``admin`` role, and only through this module.
"""

from __future__ import annotations

import bcrypt
import psycopg

DEMO_USERNAME = "demo_reviewer"
DEMO_PASSWORD = "BiteLog-Demo-Only-2026"
DEMO_EMAIL = "demo_reviewer@example.com"  # example.com is reserved for examples
DEMO_DISPLAY_NAME = "Demo Only"

DEMO_ADMIN_USERNAME = "demo_admin"
DEMO_ADMIN_PASSWORD = "BiteLog-Admin-Demo-2026"
DEMO_ADMIN_EMAIL = "demo_admin@example.com"
DEMO_ADMIN_DISPLAY_NAME = "Demo Admin"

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


def _ensure_account(conn: psycopg.Connection, username: str, email: str, password: str,
                    display_name: str, role: str) -> str:
    """Create one demo account, or restore its documented password.

    Returns "created", "password reset", or "unchanged". Touches no other
    account, never changes a role, and raises ValueError if the name or email
    belongs to a different account.
    """
    with conn.transaction():
        rows = conn.execute(
            "SELECT user_id, username, email, password_hash, role FROM users "
            "WHERE username = %s OR email = %s",
            (username, email),
        ).fetchall()
        secret = password.encode()
        if not rows:
            password_hash = bcrypt.hashpw(secret, bcrypt.gensalt()).decode()
            conn.execute(
                "INSERT INTO users (username, email, password_hash, display_name, role) "
                "VALUES (%s, %s, %s, %s, %s)",
                (username, email, password_hash, display_name, role),
            )
            return "created"
        user_id, found_name, found_email, stored_hash, found_role = rows[0]
        if len(rows) != 1 or (found_name, found_email, found_role) != (username, email, role):
            raise ValueError("another account already uses the demo username or email")
        try:
            if bcrypt.checkpw(secret, stored_hash.encode()):
                return "unchanged"
        except ValueError:
            pass
        password_hash = bcrypt.hashpw(secret, bcrypt.gensalt()).decode()
        conn.execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                     (password_hash, user_id))
        return "password reset"


def ensure_demo_account(conn: psycopg.Connection) -> str:
    """Create the ordinary demo user, or restore its documented password."""
    return _ensure_account(conn, DEMO_USERNAME, DEMO_EMAIL, DEMO_PASSWORD,
                           DEMO_DISPLAY_NAME, "user")


def ensure_demo_admin(conn: psycopg.Connection) -> str:
    """Create the demo administrator, or restore its documented password.

    An existing account with the same username or email is never promoted:
    it raises ValueError instead.
    """
    return _ensure_account(conn, DEMO_ADMIN_USERNAME, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD,
                           DEMO_ADMIN_DISPLAY_NAME, "admin")
