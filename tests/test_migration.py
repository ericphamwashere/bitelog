"""Phase 02 grader recommendation #2: the cuisne_name -> cuisine_name fix.

Builds a throwaway database from the ORIGINAL Phase 02 scripts
(bitelog_test_migration), never bitelog, then checks that migration 001
preserves every row, is re-runnable, produces the same schema and data as the
Phase 03 init scripts, and that the rollback restores the Phase 02 schema."""

import psycopg
import pytest

from bitelog import create_app
from bitelog.db import Database
from bitelog.dbsetup import (MIGRATIONS_DIR, PHASE02_DIR, PHASE03_DIR, build_database,
                             run_sql_file, with_dbname)
from tests.conftest import MIGRATION_TEST_DB, TABLES

pytestmark = pytest.mark.integration

MIGRATION = MIGRATIONS_DIR / "001_rename_cuisne_name.sql"
ROLLBACK = MIGRATIONS_DIR / "001_rename_cuisne_name_rollback.sql"


@pytest.fixture(scope="module")
def mig_conninfo(admin_conninfo):
    build_database(admin_conninfo, MIGRATION_TEST_DB, recreate=True, source=PHASE02_DIR)
    return with_dbname(admin_conninfo, MIGRATION_TEST_DB)


def snapshot(conninfo):
    """Row counts, full-content hashes, cuisines columns and constraints."""
    with psycopg.connect(conninfo) as conn:
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
        hashes = {t: conn.execute(
            f"SELECT md5(string_agg(x::text, '|' ORDER BY x::text)) FROM {t} x").fetchone()[0]
            for t in TABLES}
        cols = [r[0] for r in conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'cuisines' ORDER BY ordinal_position")]
        # PostgreSQL 18 also lists NOT NULL rules (contype 'n') here; skip them so
        # the same 25 constraints are compared on every supported version.
        cons = sorted(r[0] for r in conn.execute(
            "SELECT conname FROM pg_constraint "
            "WHERE connamespace = 'public'::regnamespace AND contype <> 'n'"))
    return counts, hashes, cols, cons


def app_client(conninfo):
    db = Database(conninfo)
    db._pool.open(wait=True, timeout=10)
    return db, create_app(db=db, config={"TESTING": True}).test_client()


def test_migration_full_cycle(mig_conninfo, test_db_conninfo):
    counts0, hashes0, cols0, cons0 = snapshot(mig_conninfo)
    assert cols0 == ["cuisine_id", "cuisne_name"]
    assert "cuisines_cuisne_name_key" in cons0
    assert sum(counts0.values()) == 152

    # Before the migration the app reports the outdated schema instead of crashing.
    db, client = app_client(mig_conninfo)
    try:
        assert client.get("/health").status_code == 503
        assert client.get("/restaurants").status_code == 503
    finally:
        db.close()

    # Apply.
    notices = run_sql_file(mig_conninfo, MIGRATION)
    assert any("Renamed" in n for n in notices)
    counts1, hashes1, cols1, cons1 = snapshot(mig_conninfo)
    assert cols1 == ["cuisine_id", "cuisine_name"]
    assert "cuisines_cuisine_name_key" in cons1 and "cuisines_cuisne_name_key" not in cons1
    assert counts1 == counts0 and hashes1 == hashes0          # no data lost or changed
    assert len(cons1) == len(cons0) == 25

    # Migrated database == fresh database built from the Phase 03 init scripts.
    assert snapshot(test_db_conninfo)[2:] == (cols1, cons1)
    assert snapshot(test_db_conninfo)[0] == counts1

    # The app works after the migration.
    db, client = app_client(mig_conninfo)
    try:
        assert client.get("/health").get_json()["schema"] == "current"
        html = client.get("/restaurants?cuisine=Thai").get_data(as_text=True)
        assert "Bangkok Basil Kitchen" in html and "Lotus &amp; Lime" in html
    finally:
        db.close()

    # The UNIQUE rule still works under its new name.
    with psycopg.connect(mig_conninfo) as conn:
        with pytest.raises(psycopg.errors.UniqueViolation) as e:
            conn.execute("INSERT INTO cuisines (cuisine_name) VALUES ('Thai')")
        assert e.value.diag.constraint_name == "cuisines_cuisine_name_key"

    # Re-running is harmless.
    notices = run_sql_file(mig_conninfo, MIGRATION)
    assert any("already exists" in n for n in notices)
    assert snapshot(mig_conninfo) == (counts1, hashes1, cols1, cons1)

    # Rollback restores the Phase 02 schema exactly.
    run_sql_file(mig_conninfo, ROLLBACK)
    assert snapshot(mig_conninfo) == (counts0, hashes0, cols0, cons0)


def test_phase03_scripts_only_differ_by_the_rename():
    for name in ["schema.sql", "data_population.sql", "junction_population.sql"]:
        original = (PHASE02_DIR / name).read_text(encoding="utf-8")
        updated = (PHASE03_DIR / name).read_text(encoding="utf-8").split("\n", 3)[3]
        assert updated == original.replace("cuisne_name", "cuisine_name")


def test_migration_has_no_destructive_statements():
    text = MIGRATION.read_text()
    assert "DROP" not in text.upper().replace("DROPS NOTHING", "")
    assert "DELETE" not in text.upper() and "TRUNCATE" not in text.upper()
