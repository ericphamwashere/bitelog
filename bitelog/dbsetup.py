"""Create a fresh BiteLog database from the project SQL files.

Used by ``scripts/setup_database.py`` (for teammates) and by the integration
tests (to build an isolated ``bitelog_test`` database).

Safety rules:
  * It only ever CREATEs a database that does not exist yet.
  * It will DROP a database only when ``recreate=True`` AND the name contains
    "test" - so it can never drop ``bitelog`` or a teammate's database.
  * The SQL files are read, never modified.
"""

from __future__ import annotations

import re
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
PHASE02_DIR = ROOT / "database" / "phase02"   # original Phase 02 scripts (cuisne_name)
PHASE03_DIR = ROOT / "database" / "phase03"   # same scripts with cuisine_name
MIGRATIONS_DIR = ROOT / "database" / "migrations"
SEED_FILES = ["schema.sql", "data_population.sql", "junction_population.sql"]
VALID_NAME = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
PROTECTED = {"bitelog", "postgres", "template0", "template1"}


def with_dbname(conninfo: str, dbname: str) -> str:
    params = psycopg.conninfo.conninfo_to_dict(conninfo)
    params["dbname"] = dbname
    return psycopg.conninfo.make_conninfo(**params)


def database_exists(admin_conninfo: str, name: str) -> bool:
    with psycopg.connect(with_dbname(admin_conninfo, "postgres"), autocommit=True) as conn:
        return conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone() is not None


def create_database(admin_conninfo: str, name: str, recreate: bool = False) -> None:
    if not VALID_NAME.match(name):
        raise ValueError(f"Invalid database name: {name!r}")
    if recreate and ("test" not in name or name in PROTECTED):
        raise ValueError(f"Refusing to drop {name!r}: only databases with 'test' in the name can be recreated")
    with psycopg.connect(with_dbname(admin_conninfo, "postgres"), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
        if exists and not recreate:
            raise FileExistsError(f"Database {name!r} already exists; not touching it")
        if exists:
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


def run_sql_file(conninfo: str, path: Path) -> list[str]:
    """Execute a whole .sql file (it manages its own BEGIN/COMMIT).
    Returns the NOTICE messages PostgreSQL sent back."""
    notices: list[str] = []
    with psycopg.connect(conninfo, autocommit=True) as conn:
        conn.add_notice_handler(lambda d: notices.append(d.message_primary))
        conn.execute(path.read_text(encoding="utf-8"))
    return notices


def build_database(admin_conninfo: str, name: str, recreate: bool = False,
                   source: Path = PHASE03_DIR) -> list[str]:
    """Create ``name`` and load schema + seed data. ``source`` defaults to the
    Phase 03 scripts; pass PHASE02_DIR to get the original Phase 02 schema."""
    create_database(admin_conninfo, name, recreate=recreate)
    target = with_dbname(admin_conninfo, name)
    notices: list[str] = []
    for filename in SEED_FILES:
        notices += run_sql_file(target, source / filename)
    return notices
