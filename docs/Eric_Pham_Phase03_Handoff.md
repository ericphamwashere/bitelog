# Phase 03 Handoff: Restaurant Search & View (Eric Pham)

## Summary

Restaurant Search & View works and is tested. It includes the restaurant list, partial and case-insensitive name search, city and cuisine filters, sorting, a restaurant detail page (menu, rating breakdown, recent reviews), a reset button and filter chips, and empty and error states. It runs on Flask with a pooled PostgreSQL connection that reads its settings from `.env`. All of my queries are **read-only** (SELECT).

From the Phase 02 grader feedback, I also added:
- 21 tests that try invalid INSERTs and check that PostgreSQL rejects each one with the expected constraint
- a migration (plus rollback) that renames `cuisne_name` to `cuisine_name`

Both were tested on throwaway databases first. On **Nov 28, 2026** I applied the migration to **my own local** `bitelog` database. I took a verified backup beforehand, and afterwards all 152 rows were byte-identical and all 25 constraints were present. The app now uses `cuisine_name` only.

**⚠ Action for each teammate:** your local `bitelog` still says `cuisne_name`. Run the migration once (README → Setup → Database), and change any SQL you wrote that uses `cuisne_name` to `cuisine_name`. Until you do, `/health` reports `"schema": "outdated"` and the restaurant pages show the database-error page.

## Where it is

- Repository: https://github.com/ericphamwashere/bitelog, branch **`feature/eric-restaurant-search`**, with a pull request into `main`. `main` holds only the initial `.gitignore` commit until that PR is merged.

| Commit | Description |
|---|---|
| `3d97884` | Initial commit: add .gitignore (main) |
| `1394afd` | Add Phase 02 database scripts and safe database setup helper |
| `1ee637e` | Add Restaurant Search & View: listing, search, filters, detail page |
| `fed5438` | Add migration renaming cuisines.cuisne_name to cuisine_name |
| `d0839be` | Add tests: unit, search integration, constraint rejection, migration |
| `7e8d642` | Add README, screenshots, test results and proposed team roles |
| `4ddc512` | Add public db.connection() helper and teammate handoff document |
| `229a72e` | Apply cuisine_name correction across Phase 03 code, scripts and docs |
| `797a590` | Add CONTRIBUTING guide and team workflow for the public repository |

The full, current list is always available with `git log --oneline` or on GitHub.

## Files

| Path | Purpose |
|---|---|
| `bitelog/__init__.py` | `create_app()`, error pages, `/health` |
| `bitelog/db.py` | Connection pool and `.env` config; `schema_is_current()` check for migration 001 |
| `bitelog/queries.py` | All search/view SQL (parameterized) |
| `bitelog/restaurants.py` | Routes `/`, `/restaurants`, `/restaurants/<id>` |
| `bitelog/filters.py` | Template helpers (price `$$`, money, initials) |
| `bitelog/templates/`, `bitelog/static/` | Layout, pages, CSS theme, small JS |
| `bitelog/dbsetup.py`, `scripts/setup_database.py` | Create a **new** database from the Phase 03 scripts |
| `database/phase02/` | Unchanged copies of the Phase 02 schema and seed scripts (reference) |
| `database/phase03/` | Same scripts with `cuisine_name` (used for new databases) |
| `database/migrations/001_*` | `cuisine_name` migration and rollback |
| `tests/` | 81 pytest tests |
| `docs/screenshots/` | 11 screenshots of the running app |

## How to run and test

See [README.md](../README.md). In short:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (then edit it)
python run.py               -> http://localhost:5000
python -m pytest -v         -> 81 passed (results in docs/test_results.txt)
```

The tests create `bitelog_test` and `bitelog_test_migration` on your local server. They never write to `bitelog`, and they fail if `bitelog`'s row counts change.

## Database dependencies

- Reads: `restaurants`, `cuisines`, `restaurant_cuisine`, `dishes`, `reviews`, `users` (display name and username only), and `saved_restaurant` (count only).
- Writes: none.
- Requires migration 001 (`cuisines.cuisine_name`). On an unmigrated database, `/health` says so instead of failing silently.

## How teammates can plug in their features

1. **Branch from mine:** `git checkout feature/eric-restaurant-search`, then `git checkout -b feature/<you>-<feature>`.
2. **Add a blueprint:** create `bitelog/<feature>.py` with `bp = Blueprint("<feature>", __name__)` and register it in `create_app()` next to `restaurants.bp`.
3. **Use the shared DB:** `current_app.extensions["bitelog_db"]` gives you the pooled `Database`. My helper is read-only (autocommit `fetch_all`/`fetch_one`). For INSERT/UPDATE/DELETE, take a connection from the pool and use a transaction:
   ```python
   db = current_app.extensions["bitelog_db"]
   with db.connection() as conn, conn.transaction():
       conn.execute("INSERT INTO reviews (user_id, restaurant_id, rating, review_text) VALUES (%s, %s, %s, %s)",
                    (user_id, restaurant_id, rating, text))
   ```
   Catch `psycopg.errors.UniqueViolation` or `CheckViolation` to show friendly messages, like "You already reviewed this restaurant."
4. **Templates:** extend `base.html` and add your nav link in the marked spot in its `<nav>`. Reuse the classes `.panel`, `.btn btn-primary`, `.btn btn-ghost`, `.field`, `.chip`, `.empty-state`.
5. **Hook points on my pages:** the detail page (`restaurants/detail.html`) is a good place for an "Add review" form under "Recent reviews", a "Save" button in the "Location & contact" panel, and admin Edit/Delete buttons in the header.
6. **Tests:** add `tests/test_<feature>.py`. Use the `conn` fixture (rolled back automatically) or the `client` fixture (test database), so tests never touch the real data.

## Known limitations

- Search/View only. INSERT, UPDATE, and DELETE belong to teammates' features.
- No login. The detail page shows reviewer names but doesn't identify the current user.
- Shows the 5 most recent reviews per restaurant. There's no pagination, which is fine for 15 restaurants.
- Built-in Flask dev server. That's fine for the demo; see the README for deployment notes.
- Migration 001 is applied only to Eric's local database. Each teammate must apply it to their own copy.

## Remaining steps (team)

1. Review and merge Eric's pull request into `main` (see CONTRIBUTING.md).
2. Each teammate builds their feature on a branch, tests it, and opens a PR. Then we merge and test the combined app together.
3. Everyone applies migration 001 to their local `bitelog` and updates any SQL that uses `cuisne_name`. Make the final dump from a migrated database.
4. Make a final database dump for the ZIP: `pg_dump -U postgres -d bitelog -f database/bitelog_dump.sql`.
5. Record the video (10 min max, all four of us narrating), upload it to YouTube, and add the link to the report.
6. Fill in the manual template, agree on contribution percentages, export to `GroupID.pdf`, and build the ZIP.
7. Everyone checks their own feature and their own section of the report before submitting (due **Dec 6, 2026**).
