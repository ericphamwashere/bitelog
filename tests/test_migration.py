"""Phase 02 grader recommendation #2: the cuisne_name -> cuisine_name fix.

Runs the migration on its own throwaway database (bitelog_test_migration),
never on bitelog, and checks that data is preserved, the migration is
re-runnable, the app works on both spellings, and the rollback restores the
original schema."""

import psycopg
import pytest

from bitelog import queries
from bitelog.db import Database
from bitelog.dbsetup import MIGRATIONS_DIR, build_database, run_sql_file, with_dbname
from tests.conftest import MIGRATION_TEST_DB, TABLES

pytestmark = pytest.mark.integration

MIGRATION = MIGRATIONS_DIR / "001_rename_cuisne_name.sql"
ROLLBACK = MIGRATIONS_DIR / "001_rename_cuisne_name_rollback.sql"


@pytest.fixture(scope="module")
def mig_conninfo(admin_conninfo):
    build_database(admin_conninfo, MIGRATION_TEST_DB, recreate=True)
    return with_dbname(admin_conninfo, MIGRATION_TEST_DB)


def snapshot(conninfo):
    with psycopg.connect(conninfo) as conn:
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
        cols = [r[0] for r in conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'cuisines' ORDER BY ordinal_position")]
        cons = sorted(r[0] for r in conn.execute(
            "SELECT conname FROM pg_constraint WHERE conrelid = 'cuisines'::regclass"))
        name_col = cols[1]
        names = [r[0] for r in conn.execute(f'SELECT "{name_col}" FROM cuisines ORDER BY cuisine_id')]
    return counts, cols, cons, names


def search_names(conninfo, **filters):
    db = Database(conninfo)
    db._pool.open(wait=True, timeout=10)
    try:
        return db.cuisine_name_column(), sorted(
            r["name"] for r in queries.search_restaurants(db, queries.SearchFilters(**filters)))
    finally:
        db.close()


def test_migration_full_cycle(mig_conninfo):
    counts0, cols0, cons0, names0 = snapshot(mig_conninfo)
    assert cols0 == ["cuisine_id", "cuisne_name"]
    assert "cuisines_cuisne_name_key" in cons0
    assert search_names(mig_conninfo, cuisine="Thai") == ("cuisne_name", ["Bangkok Basil Kitchen", "Lotus & Lime"])

    # apply
    notices = run_sql_file(mig_conninfo, MIGRATION)
    assert any("Renamed" in n for n in notices)
    counts1, cols1, cons1, names1 = snapshot(mig_conninfo)
    assert cols1 == ["cuisine_id", "cuisine_name"]
    assert "cuisines_cuisine_name_key" in cons1 and "cuisines_cuisne_name_key" not in cons1
    assert counts1 == counts0 and names1 == names0          # no data lost or changed
    assert search_names(mig_conninfo, cuisine="Thai") == ("cuisine_name", ["Bangkok Basil Kitchen", "Lotus & Lime"])

    # the UNIQUE rule still works under its new name
    with psycopg.connect(mig_conninfo) as conn:
        with pytest.raises(psycopg.errors.UniqueViolation) as e:
            conn.execute("INSERT INTO cuisines (cuisine_name) VALUES ('Thai')")
        assert e.value.diag.constraint_name == "cuisines_cuisine_name_key"

    # re-running is harmless
    notices = run_sql_file(mig_conninfo, MIGRATION)
    assert any("already exists" in n for n in notices)
    assert snapshot(mig_conninfo) == (counts1, cols1, cons1, names1)

    # rollback restores the Phase 02 schema exactly
    run_sql_file(mig_conninfo, ROLLBACK)
    assert snapshot(mig_conninfo) == (counts0, cols0, cons0, names0)


def test_migration_has_no_destructive_statements():
    text = MIGRATION.read_text()
    assert "DROP" not in text.upper().replace("DROPS NOTHING", "")
    assert "DELETE" not in text.upper() and "TRUNCATE" not in text.upper()
