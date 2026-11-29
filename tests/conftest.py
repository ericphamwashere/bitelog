"""Shared pytest fixtures.

Unit tests use FakeDatabase (no PostgreSQL needed).

Integration tests build their OWN database (default name ``bitelog_test``)
from the Phase 03 SQL files (database/phase03), so they never write to ``bitelog``. They are
skipped automatically when PostgreSQL is not reachable. A guard records the
row counts of the main database (BITELOG_DB_NAME, default ``bitelog``)
before the test session and fails if they changed afterwards.
"""

from __future__ import annotations

import os

import psycopg
import pytest
from dotenv import load_dotenv

from bitelog import create_app
from bitelog.db import Database, DatabaseUnavailable, conninfo_from_env
from bitelog.dbsetup import build_database, with_dbname

load_dotenv()

TABLES = ["users", "restaurants", "cuisines", "dishes", "reviews",
          "restaurant_cuisine", "saved_restaurant", "follow"]
TEST_DB = os.environ.get("BITELOG_TEST_DB_NAME", "bitelog_test")
MIGRATION_TEST_DB = TEST_DB + "_migration"


# --------------------------------------------------------------------------
# Unit-test double
# --------------------------------------------------------------------------
class FakeDatabase:
    """Records every query + params and returns canned rows."""

    def __init__(self, rows=None, fail=False, schema_current=True):
        self.rows = rows or {}
        self.fail = fail
        self.calls: list[tuple[str, object]] = []
        self.schema_current = schema_current

    def _text(self, query):
        if isinstance(query, str):
            return query
        return query.as_string(None)

    def fetch_all(self, query, params=None):
        text = self._text(query)
        self.calls.append((text, params))
        if self.fail:
            raise DatabaseUnavailable("connection refused (fake)")
        for key, rows in self.rows.items():
            if key in text:
                return rows
        return []

    def fetch_one(self, query, params=None):
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def schema_is_current(self):
        if self.fail:
            raise DatabaseUnavailable("connection refused (fake)")
        return self.schema_current

    def ping(self):
        return self.fetch_one("SELECT 1 AS ok") is not None or not self.fail


@pytest.fixture
def fake_db():
    return FakeDatabase()


@pytest.fixture
def make_client():
    def _make(db):
        app = create_app(db=db, config={"TESTING": True})
        return app.test_client()
    return _make


# --------------------------------------------------------------------------
# Integration fixtures (real PostgreSQL, isolated database)
# --------------------------------------------------------------------------
def _counts(conninfo: str) -> dict[str, int]:
    with psycopg.connect(conninfo) as conn:
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}


@pytest.fixture(scope="session")
def admin_conninfo():
    conninfo = conninfo_from_env()
    try:
        with psycopg.connect(with_dbname(conninfo, "postgres"), connect_timeout=3):
            pass
    except psycopg.Error as exc:
        pytest.skip(f"PostgreSQL not reachable, skipping integration tests: {exc.__class__.__name__}")
    return conninfo


@pytest.fixture(scope="session", autouse=True)
def main_database_unchanged(request):
    """Fail loudly if anything in the session changed the real database."""
    main = conninfo_from_env()
    try:
        before = _counts(main)
    except psycopg.Error:
        yield  # main DB not available (e.g. CI); nothing to protect
        return
    yield
    after = _counts(main)
    assert after == before, f"Main database row counts changed! before={before} after={after}"


@pytest.fixture(scope="session")
def test_db_conninfo(admin_conninfo):
    build_database(admin_conninfo, TEST_DB, recreate=True)
    return with_dbname(admin_conninfo, TEST_DB)


@pytest.fixture(scope="session")
def real_db(test_db_conninfo):
    db = Database(test_db_conninfo)
    db._pool.open(wait=True, timeout=10)
    yield db
    db.close()


@pytest.fixture
def client(real_db, make_client):
    return make_client(real_db)


@pytest.fixture
def conn(test_db_conninfo):
    """A transaction on the test database that is always rolled back."""
    with psycopg.connect(test_db_conninfo) as c:
        yield c
        c.rollback()
