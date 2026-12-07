# BiteLog

BiteLog is a restaurant discovery and review web app. CSE 412 (Database Management), Fall 2026, Group 7: Eric Pham, Zoe Miller, Andy Le, Adam Cabezas.

It's built with Python, Flask, and PostgreSQL 17, and it uses the eight-table `bitelog` database from Phase 02, with the `cuisines.cuisine_name` correction from Phase 03 (migration 001).

> **Status:** All four features are complete, merged and integrated: Restaurant Search & View (Eric Pham), Authentication & Review Management (Andy Le), Restaurant & Dish Management (Zoe Miller, [pull request #12](https://github.com/ericphamwashere/bitelog/pull/12)) and Saved Restaurants & User Follows (Adam Cabezas, [pull request #11](https://github.com/ericphamwashere/bitelog/pull/11)). Eric Pham also added follow-up review tests, validation and error handling ([pull request #8](https://github.com/ericphamwashere/bitelog/pull/8), with Andy's permission) and fixed integration problems in Adam's branch ([pull request #13](https://github.com/ericphamwashere/bitelog/pull/13)). The final PostgreSQL dump is in `database/dump/`, and the 258 automated tests pass.

## Current features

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
| `/health` | JSON check that the app can reach PostgreSQL and the schema is up to date | `SELECT 1` |
| Manage restaurants (admins) | Add, edit and delete restaurants; assign cuisines with checkboxes; confirmation page before deleting | `INSERT`, `UPDATE`, `DELETE` on `restaurants` and `restaurant_cuisine` |
| Manage dishes (admins) | Add, edit and delete the dishes on a restaurant's menu; prices from 0 to 9999.99 | `INSERT`, `UPDATE`, `DELETE` on `dishes` |
| Saved restaurants | Signed-in users save a restaurant to Favorites or Want to try, remove it, and see their lists on **Saved** | `INSERT`, `DELETE`, `SELECT` on `saved_restaurant` |
| Follow users | Search other users, follow and unfollow them, see follower counts | `INSERT`, `DELETE`, `SELECT` on `follow` |

Restaurant search and listing queries are read-only. Registration and review management use parameterized INSERT, UPDATE, and DELETE statements inside transactions.

### Restaurant and dish management (admins only)

Only accounts whose `role` is `admin` see **Manage restaurants** in the navigation, and the server returns 403 to everyone else, whatever the page shows. Signing up creates an ordinary user. To try these pages, use the **`demo_admin`** account from the [demo accounts](#demo-accounts) below. You can also promote your own account in a **local, disposable** database:

```powershell
psql -d bitelog_demo -c "UPDATE users SET role = 'admin' WHERE username = 'your_username';"
```

Deleting a restaurant also deletes its dishes, cuisine assignments, reviews and saved entries (the schema uses `ON DELETE CASCADE`), so the confirmation page says so. Users and cuisines are never deleted by it.

### Saved restaurants and follows

Signed-in users get **Saved** and **Users** in the navigation. On a restaurant page, choose a list and **Save restaurant**; the same page shows a button to remove it from each list it is on. A restaurant's "Saved by" number counts each user once, even if they use both lists. Following yourself, following someone twice, or acting on a missing record is rejected with a clear message.

### Accounts and reviews

Visitors can browse restaurants and all reviews without an account. Choose **Sign up** to create an account, then log in. The review popup automatically uses the signed-in account; each account can review a restaurant once. Your own reviews show **Edit** and **Delete** controls on the restaurant and all-reviews pages. Editing opens a prefilled popup; deleting asks for confirmation. Ownership is checked by the server for both actions. **Log out** ends the session.

Passwords are stored as bcrypt hashes, matching the existing seeded accounts. The seed users' passwords are not documented; sign up for your own account, or add the [demo account](#demo-accounts). Review descriptions are limited to 5,000 characters, checked by the server. Registration uses the existing `users` table and requires no migration.

Set a private, random `FLASK_SECRET_KEY` in `.env` so sessions remain valid across server restarts. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`. If it is missing or still a placeholder, the app generates a temporary key at startup. For hosting over HTTPS, also set `BITELOG_HTTPS=1` to enable secure session cookies.

## Setup (Windows 11; macOS and Linux work the same way)

**Prerequisites:** Python 3.11 or newer, PostgreSQL 17 (pgAdmin 4 is optional), and Git.

```powershell
git clone https://github.com/ericphamwashere/bitelog.git
cd bitelog
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then edit .env (see below)
```

**Edit `.env`:** set `BITELOG_DB_USER`, `BITELOG_DB_NAME`, and `BITELOG_DB_PASSWORD` to your own local PostgreSQL login. (The password can be left blank only if you have a libpq password file, `%APPDATA%\postgresql\pgpass.conf` on Windows. A password saved inside pgAdmin does **not** count.) **Never commit `.env`.**

### Database

**If you already have the Phase 02 `bitelog` database:** apply migration 001 once (it renames `cuisines.cuisne_name` to `cuisine_name`; no data changes). Back up first if you like:

```powershell
pg_dump -U postgres -d bitelog -Fc -f bitelog_backup.dump
psql -U postgres -d bitelog -v ON_ERROR_STOP=1 -f database/migrations/001_rename_cuisne_name.sql
```

It prints `NOTICE: Renamed cuisines.cuisne_name to cuisine_name` (or `already exists; nothing to do` if it was applied before). On Windows, `pg_dump` and `psql` live in `C:\Program Files\PostgreSQL\17\bin`. You can also open the file in pgAdmin's Query Tool and press F5.

**If you need a new database:**

```powershell
python scripts/setup_database.py --name bitelog
```

This creates a **new** database and loads [database/phase03/](database/phase03/) (`schema.sql`, `data_population.sql`, `junction_population.sql`). These are the Phase 02 scripts with only `cuisne_name` changed to `cuisine_name`, so no migration is needed afterwards. If a database with that name already exists, the script stops and doesn't change it. Expected output: 10 users, 15 restaurants, 9 cuisines, 30 dishes, 30 reviews, 20 restaurant_cuisine rows, 20 saved_restaurant rows, and 18 follow rows (152 total).

You can do the same thing in pgAdmin: create the database, then run the three `database/phase03` files in order in the Query Tool.

### Restore from the SQL dump (alternative to the setup script)

[database/dump/bitelog_phase03_dump.sql](database/dump/bitelog_phase03_dump.sql) is a plain-SQL `pg_dump` of the final schema (with `cuisine_name`) and the 152 sample rows. It contains no demo or admin accounts, no passwords and no private data. It restores into an **empty** database:

```powershell
createdb -U postgres bitelog_restored
psql -U postgres -d bitelog_restored -v ON_ERROR_STOP=1 -f database/dump/bitelog_phase03_dump.sql
```

Then set `BITELOG_DB_NAME=bitelog_restored` and run `python run.py`. To use the demo accounts, restore into a database whose name ends in `_demo` (for example `bitelog_demo`) and run `python scripts/create_demo_account.py --name bitelog_demo`.

### Demo accounts

For grading and demonstrations, you can add two synthetic accounts to a separate **local demo database**:

| Account | Username | Password | Can do |
|---|---|---|---|
| Ordinary user | `demo_reviewer` | `BiteLog-Demo-Only-2026` | Browse, reviews, saved restaurants, follows. Gets 403 on `/manage`. |
| Administrator | `demo_admin` | `BiteLog-Admin-Demo-2026` | Everything above, plus **Manage restaurants** (restaurants, dishes, cuisines). |

These passwords are public on purpose and protect nothing real. The script creates the accounts only in a database on your own computer whose name ends in `_demo`; it refuses any other database name and any remote host. It never changes the sample users, and it never promotes an existing account (if `demo_admin` already exists with another role, it stops). Don't use these passwords anywhere else, and don't host a database that contains these accounts. Your real `bitelog` database is never touched.

From the `bitelog` folder, with the virtual environment active and `.env` set up:

```powershell
python scripts/setup_database.py --name bitelog_demo      # once: new database with the sample data
python scripts/create_demo_account.py --name bitelog_demo
$env:BITELOG_DB_NAME = "bitelog_demo"     # macOS/Linux: export BITELOG_DB_NAME=bitelog_demo
python run.py
```

Log in at http://localhost:5000/auth/login. The demo user starts with no reviews, so you can add, edit, and delete one on any restaurant. Log in as `demo_admin` to add, edit, and delete restaurants and dishes. Running the second command again restores the documented passwords; it keeps anything the accounts have written. If your `.env` sets `DATABASE_URL`, remove that line first, because it overrides `BITELOG_DB_NAME`. In a new terminal, set `BITELOG_DB_NAME` again.

### Run

```powershell
python run.py
```

Then open **http://localhost:5000**. To check the database connection, go to http://localhost:5000/health. It should show `{"database":"connected","schema":"current","status":"ok"}`. If it says `"schema":"outdated..."`, apply migration 001 (above).

### Tests

```powershell
python -m pytest -v
```

| File | Tests | Needs PostgreSQL? |
|---|---|---|
| `tests/test_unit.py` | Input cleaning, SQL parameterization, routes, error pages (uses a fake database) | No |
| `tests/test_integration_search.py` | Listing, full and partial name search, city and cuisine filters, combined filters, invalid input, SQL injection, detail page, unreachable database | Yes |
| `tests/test_constraints.py` | Invalid INSERTs rejected by CHECK, UNIQUE/PK, FOREIGN KEY, and NOT NULL constraints | Yes |
| `tests/test_migration.py` | Migration 001 on a Phase 02 copy: data preserved, re-runnable, matches the Phase 03 scripts, rollback works | Yes |
| `tests/test_reviews.py` | Review listing and navigation | One test |
| `tests/test_review_management.py` | Sign-up, login, logout, adding, editing and deleting reviews, ownership, CSRF, input validation, database outages | Most tests |
| `tests/test_review_layout.py` | Long review text never causes sideways scrolling at 320, 390, 820, and 1440 px (real browser; skipped without Microsoft Edge or Playwright's Chromium) | No |
| `tests/test_demo_account.py` | Where the demo accounts may be created, that the user can manage a review, that the admin can manage restaurants and the user cannot, and that no existing account is promoted | Some tests |

The integration tests build their **own** databases (`bitelog_test` from the Phase 03 scripts, `bitelog_test_migration` from the original Phase 02 scripts). They never write to `bitelog`. A session guard compares row counts in `bitelog` before and after the run and fails the run if anything changed. If PostgreSQL isn't reachable, those tests are skipped. The latest run is saved in [docs/test_results.txt](docs/test_results.txt).

## Phase 03 database changes (from the Phase 02 grader feedback)

1. **Constraint tests:** `tests/test_constraints.py` runs 21 invalid INSERTs and checks that each one is rejected by the exact constraint expected. They cover invalid ratings, invalid price levels, negative dish prices, duplicate users, reviews, links, saves, and follows, invalid foreign keys, self-follows, and missing required values.
2. **Column typo fix:** [database/migrations/001_rename_cuisne_name.sql](database/migrations/001_rename_cuisne_name.sql) renames `cuisines.cuisne_name` to `cuisine_name` and its UNIQUE constraint to `cuisines_cuisine_name_key`. A rollback script is included. It was tested on an isolated copy first, then **applied to Eric's local `bitelog` database on Nov 28, 2026**. A verified `pg_dump` backup was taken before applying it, and afterwards all 152 rows were byte-identical and all 25 constraints were present. The app now uses `cuisine_name` everywhere. **Teammates:** run the migration on your own local `bitelog` (see Setup), and change any SQL you wrote that says `cuisne_name`.

The Phase 02 files in `database/phase02/` are kept byte-for-byte unchanged for reference. New databases are built from `database/phase03/`.

## Working as a team

Read [CONTRIBUTING.md](CONTRIBUTING.md). In short:
- Clone the repo.
- Create your own `feature/<name>-<feature>` branch.
- Commit only your own work.
- Push your branch and open a pull request into `main`.
- Never force-push.

Each person uses their own local PostgreSQL database and `.env`.

## Project layout

```
bitelog/            Flask app
  auth.py           sign-up, login, logout, CSRF
  reviews.py        review pages and add/edit/delete
  management.py     admin-only restaurant, dish and cuisine management (/manage)
  social.py         saved restaurants and follows (/saved, /users, /follow)
  demo.py           synthetic demo account rules
  __init__.py       create_app(), error handlers, /health
  db.py             connection pool + env config
  queries.py        all Restaurant Search & View SQL
  restaurants.py    routes: /restaurants, /restaurants/<id>
  dbsetup.py        safe "create new database" helper
  templates/ static/
database/phase02/   Phase 02 schema + seed scripts (unchanged copies, for reference)
database/phase03/   Same scripts with cuisine_name (used for new databases)
database/migrations Phase 03 migration + rollback
scripts/            setup_database.py, create_demo_account.py
tests/              pytest suite
docs/               teammate guides and handoff notes, team table, screenshots, test results
```

## Deploying later (optional)

Public hosting isn't required. If the team wants it later, run `gunicorn "bitelog:create_app()"` (or `waitress` on Windows) behind a managed PostgreSQL instance and set `DATABASE_URL`. Don't expose a personal PostgreSQL server to the internet.

## References

- Flask documentation: https://flask.palletsprojects.com/
- psycopg 3 documentation: https://www.psycopg.org/psycopg3/docs/
- PostgreSQL 17 documentation: https://www.postgresql.org/docs/17/
- pytest documentation: https://docs.pytest.org/
