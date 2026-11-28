"""PostgreSQL connection management for BiteLog.

Connection settings come from environment variables (see .env.example).
A small psycopg connection pool is shared by all requests. Every query in
this module is read-only and runs with parameters bound by psycopg, so user
input is never formatted into SQL text.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Sequence

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

log = logging.getLogger(__name__)


class DatabaseUnavailable(Exception):
    """Raised when the database cannot be reached or a query fails.

    The message is safe to log but is never shown to visitors.
    """


def conninfo_from_env(env: dict[str, str] | None = None) -> str:
    """Build a libpq connection string from BITELOG_DB_* / PG* variables.

    A full DATABASE_URL wins if it is set. The password is optional: when it
    is empty, libpq falls back to the user's pgpass file, so it never has to
    be written into the project.
    """
    env = dict(os.environ if env is None else env)
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]

    def pick(name: str, pg_name: str, default: str = "") -> str:
        return env.get(f"BITELOG_DB_{name}") or env.get(pg_name) or default

    params = {
        "host": pick("HOST", "PGHOST", "localhost"),
        "port": pick("PORT", "PGPORT", "5432"),
        "dbname": pick("NAME", "PGDATABASE", "bitelog"),
        "user": pick("USER", "PGUSER", "postgres"),
        "password": pick("PASSWORD", "PGPASSWORD"),
        "connect_timeout": pick("CONNECT_TIMEOUT", "PGCONNECT_TIMEOUT", "3"),
        "application_name": "bitelog",
    }
    return psycopg.conninfo.make_conninfo(**{k: v for k, v in params.items() if v})


class Database:
    """Thin wrapper around a psycopg connection pool."""

    def __init__(self, conninfo: str, min_size: int = 1, max_size: int = 5,
                 timeout: float = 5.0) -> None:
        self._timeout = timeout
        self._pool = ConnectionPool(
            conninfo,
            min_size=min_size,
            max_size=max_size,
            open=False,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
        self._cuisine_column: str | None = None

    def open(self) -> None:
        # wait=False: the app still starts (and shows a friendly error page)
        # when PostgreSQL is down; the pool keeps retrying in the background.
        self._pool.open(wait=False)

    def close(self) -> None:
        self._pool.close()

    def connection(self):
        """Borrow a pooled connection (for teammates' write operations):

            with db.connection() as conn, conn.transaction():
                conn.execute("INSERT ...", params)
        """
        return self._pool.connection(timeout=self._timeout)

    def fetch_all(self, query: Any, params: Sequence | dict | None = None) -> list[dict]:
        try:
            with self._pool.connection(timeout=self._timeout) as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    return cur.fetchall()
        except (psycopg.Error, PoolTimeout) as exc:
            log.exception("Database query failed")
            raise DatabaseUnavailable(str(exc)) from exc

    def fetch_one(self, query: Any, params: Sequence | dict | None = None) -> dict | None:
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def cuisine_name_column(self) -> str:
        """Return the cuisines name column: 'cuisne_name' (Phase 02 spelling)
        or 'cuisine_name' (after the Phase 03 migration).

        The result is one of two fixed strings, so it is safe to use with
        psycopg.sql.Identifier when building queries.
        """
        if self._cuisine_column is None:
            row = self.fetch_one(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'cuisines'
                  AND column_name IN ('cuisine_name', 'cuisne_name')
                ORDER BY column_name = 'cuisine_name' DESC
                LIMIT 1
                """
            )
            if row is None:
                raise DatabaseUnavailable("cuisines name column not found")
            self._cuisine_column = row["column_name"]
        return self._cuisine_column

    def ping(self) -> bool:
        return self.fetch_one("SELECT 1 AS ok") == {"ok": 1}
