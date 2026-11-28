# Phase 03 Handoff: Restaurant Search & View (Eric Pham)

## Summary

Restaurant Search & View works and is tested. It includes the restaurant list, partial and case-insensitive name search, city and cuisine filters, sorting, a restaurant detail page (menu, rating breakdown, recent reviews), a reset button and filter chips, and empty and error states. It runs on Flask with a pooled PostgreSQL connection that reads its settings from `.env`. All of my queries are **read-only** (SELECT).

From the Phase 02 grader feedback, I also added:
- 21 tests that try invalid INSERTs and check that PostgreSQL rejects each one with the expected constraint
- a migration (plus rollback) that renames `cuisne_name` to `cuisine_name`

Both were tested **only** on throwaway test databases. The migration has **not** been applied to anyone's `bitelog` database.

## Where it is

- Local repo: `Phase 03/bitelog-app`, branch **`feature/eric-restaurant-search`**. `main` holds only the initial `.gitignore` commit.
- Not pushed yet. We still need to agree on the official team GitHub repo (see "Remaining steps").

| Commit | Description |
|---|---|
| `3044258` | Initial commit: add .gitignore (main) |
| `10a2bfe` | Add Phase 02 database scripts and safe database setup helper |
| `cbad9c4` | Add Restaurant Search & View: listing, search, filters, detail page |
| `b148cea` | Add migration renaming cuisines.cuisne_name to cuisine_name |
| `852081c` | Add tests: unit, search integration, constraint rejection, migration |
| `f81b179` | Add README, screenshots, test results and proposed team roles |

## Files

| Path | Purpose |
|---|---|
| `bitelog/__init__.py` | `create_app()`, error pages, `/health` |
| `bitelog/db.py` | Connection pool and `.env` config; detects `cuisne_name` vs `cuisine_name` |
| `bitelog/queries.py` | All search/view SQL (parameterized) |
| `bitelog/restaurants.py` | Routes `/`, `/restaurants`, `/restaurants/<id>` |
| `bitelog/filters.py` | Template helpers (price `$$`, money, initials) |
| `bitelog/templates/`, `bitelog/static/` | Layout, pages, CSS theme, small JS |
| `bitelog/dbsetup.py`, `scripts/setup_database.py` | Create a **new** database from the Phase 02 scripts |
| `database/phase02/` | Unchanged copies of the Phase 02 schema and seed scripts |
| `database/migrations/001_*` | `cuisine_name` migration and rollback |
| `tests/` | 79 pytest tests |
| `docs/screenshots/` | 11 screenshots of the running app |

## How to run and test

See [README.md](../README.md). In short:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (then edit it)
python run.py               -> http://localhost:5000
python -m pytest -v         -> 79 passed (results in docs/test_results.txt)
```

The tests create `bitelog_test` and `bitelog_test_migration` on your local server. They never write to `bitelog`, and they fail if `bitelog`'s row counts change.

## Database dependencies

- Reads: `restaurants`, `cuisines`, `restaurant_cuisine`, `dishes`, `reviews`, `users` (display name and username only), and `saved_restaurant` (count only).
- Writes: none.
- Works with either cuisines column spelling, so applying the migration won't break this feature.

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
- The migration is ready but not applied. Applying it needs team agreement, and anyone's SQL that says `cuisne_name` must be updated at the same time.

## Remaining steps (team)

1. Agree on the official public GitHub repo. Then I'll push this branch and open a pull request into `main`.
2. Each teammate builds their feature on a branch, tests it, and opens a PR. Then we merge and test the combined app together.
3. Decide whether to apply the `cuisine_name` migration to the final database and dump.
4. Make a final database dump for the ZIP: `pg_dump -U postgres -d bitelog -f database/bitelog_dump.sql`.
5. Record the video (10 min max, all four of us narrating), upload it to YouTube, and add the link to the report.
6. Fill in the manual template, agree on contribution percentages, export to `GroupID.pdf`, and build the ZIP.
7. Everyone checks their own feature and their own section of the report before submitting (due **Dec 6, 2026**).
