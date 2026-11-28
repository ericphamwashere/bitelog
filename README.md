# BiteLog

BiteLog is a restaurant discovery and review web app. CSE 412 (Database Management), Fall 2026, Group 7: Eric Pham, Zoe Miller, Andy Le, Adam Cabezas.

It's built with Python, Flask, and PostgreSQL 17, and it uses the eight-table `bitelog` database from Phase 02.

> **Status:** This repository currently holds the **Restaurant Search & View** feature (Eric Pham) and the shared database setup. The other team features (insert, update, and delete workflows) are still to be added by their owners. See [docs/Eric_Pham_Phase03_Handoff.md](docs/Eric_Pham_Phase03_Handoff.md).

## Features in this branch

| Feature | What it does | SQL |
|---|---|---|
| Restaurant listing | Shows every restaurant with its city, address, phone, price level, cuisines, average rating, and review count | `SELECT` with `LEFT JOIN`s, `GROUP BY`, `array_agg` |
| Name search | Matches part of a name and ignores case (`kiku` finds Kiku Ramen House) | `ILIKE` with escaped wildcards |
| City filter | Tempe, Phoenix, or Mesa (the list comes from the database) | `WHERE city = %s` |
| Cuisine filter | Uses the `restaurant_cuisine` junction table | `EXISTS` subquery |
| Sort | Name, highest rated, or price | Fixed list of `ORDER BY` options |
| Combined filters | Search, city, and cuisine all apply at the same time | `AND`-ed conditions |
| Restaurant details | Menu (dishes), rating breakdown, recent reviews, and how many users saved it | Read-only `SELECT`s |
| Reset / filter chips | "Reset" and "Clear all" clear everything; each chip removes one filter | |
| Empty and error states | A helpful no-results message, and a friendly page when the database is down | |
| `/health` | JSON check that the app can reach PostgreSQL | `SELECT 1` |

Every query is read-only and uses psycopg bound parameters (no string-formatted SQL).

## Setup (Windows 11; macOS and Linux work the same way)

**Prerequisites:** Python 3.11 or newer, PostgreSQL 17 (pgAdmin 4 is optional), and Git.

```powershell
git clone <team-repo-url> bitelog-app
cd bitelog-app
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then edit .env (see below)
```

**Edit `.env`:** set `BITELOG_DB_USER` and `BITELOG_DB_NAME`. You can leave `BITELOG_DB_PASSWORD` empty if pgAdmin or psql already saved your password (in `pgpass.conf`). Otherwise, enter your own local password. **Never commit `.env`.**

### Database

**If you already have the Phase 02 `bitelog` database:** you're done. The app only reads from it.

**If you need a new database:**

```powershell
python scripts/setup_database.py --name bitelog
```

This creates a **new** database and loads [database/phase02/](database/phase02/) (`schema.sql`, `data_population.sql`, and `junction_population.sql`, which are unchanged copies of the Phase 02 scripts). If a database with that name already exists, the script stops and doesn't change it. Expected output: 10 users, 15 restaurants, 9 cuisines, 30 dishes, 30 reviews, 20 restaurant_cuisine rows, 20 saved_restaurant rows, and 18 follow rows.

You can do the same thing in pgAdmin: create the database, then run the three files in order in the Query Tool.

### Run

```powershell
python run.py
```

Then open **http://localhost:5000**. To check the database connection, go to http://localhost:5000/health. It should show `{"database":"connected","status":"ok"}`.

### Tests

```powershell
python -m pytest -v
```

| File | Tests | Needs PostgreSQL? |
|---|---|---|
| `tests/test_unit.py` | Input cleaning, SQL parameterization, routes, error pages (uses a fake database) | No |
| `tests/test_integration_search.py` | Listing, full and partial name search, city and cuisine filters, combined filters, invalid input, SQL injection, detail page, unreachable database | Yes |
| `tests/test_constraints.py` | Invalid INSERTs rejected by CHECK, UNIQUE/PK, FOREIGN KEY, and NOT NULL constraints | Yes |
| `tests/test_migration.py` | The `cuisne_name` → `cuisine_name` migration, re-running it, and rolling it back | Yes |

The integration tests build their **own** databases (`bitelog_test` and `bitelog_test_migration`) from the Phase 02 scripts. They never write to `bitelog`. A session guard compares row counts in `bitelog` before and after the run and fails the run if anything changed. If PostgreSQL isn't reachable, those tests are skipped. The latest run is saved in [docs/test_results.txt](docs/test_results.txt).

## Phase 03 database changes (from the Phase 02 grader feedback)

1. **Constraint tests:** `tests/test_constraints.py` runs 21 invalid INSERTs and checks that each one is rejected by the exact constraint expected. They cover invalid ratings, invalid price levels, negative dish prices, duplicate users, reviews, links, saves, and follows, invalid foreign keys, self-follows, and missing required values.
2. **Column typo fix:** [database/migrations/001_rename_cuisne_name.sql](database/migrations/001_rename_cuisne_name.sql) renames the column, and a rollback script is included. It has been tested only on the isolated test database. **It has not been applied to `bitelog`.** Apply it only after the team agrees, because any SQL that still says `cuisne_name` will stop working. The app itself works with either column name, since it detects which one exists when it starts.

The Phase 02 files in `database/phase02/` are kept byte-for-byte unchanged.

## Project layout

```
bitelog/            Flask app
  __init__.py       create_app(), error handlers, /health
  db.py             connection pool + env config
  queries.py        all Restaurant Search & View SQL
  restaurants.py    routes: /restaurants, /restaurants/<id>
  dbsetup.py        safe "create new database" helper
  templates/ static/
database/phase02/   Phase 02 schema + seed scripts (unchanged copies)
database/migrations Phase 03 migration + rollback
scripts/            setup_database.py, take_screenshots.py
tests/              pytest suite
docs/               handoff, team table, screenshots, test results
```

## Deploying later (optional)

Public hosting isn't required. If the team wants it later, run `gunicorn "bitelog:create_app()"` (or `waitress` on Windows) behind a managed PostgreSQL instance and set `DATABASE_URL`. Don't expose a personal PostgreSQL server to the internet.

## References

- Flask documentation: https://flask.palletsprojects.com/
- psycopg 3 documentation: https://www.psycopg.org/psycopg3/docs/
- PostgreSQL 17 documentation: https://www.postgresql.org/docs/17/
- pytest documentation: https://docs.pytest.org/
