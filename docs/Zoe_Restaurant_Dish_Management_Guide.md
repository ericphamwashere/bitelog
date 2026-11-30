# Zoe's guide: Restaurant & Dish Management

Your feature: **add, edit, and delete restaurants and dishes, and manage cuisine assignments** (INSERT, UPDATE, DELETE on `restaurants`, `dishes`, `restaurant_cuisine`). General rules are in [CONTRIBUTING.md](../CONTRIBUTING.md), and database setup details are in the [README](../README.md).

> **Update:** pull request #4 added accounts and login to `main`. If you cloned before that, pull `main` and run `pip install -r requirements.txt` again (it adds `bcrypt`).

## 1. Get set up

1. Accept the invitation: https://github.com/ericphamwashere/bitelog/invitations (sign in as yourself). You need to accept it before you can push.
2. In GitHub **Settings → Emails**, decide whether to keep your email private. If so, use your GitHub no-reply address below.
3. Clone, and create your branch from `main`:

   ```powershell
   git clone https://github.com/ericphamwashere/bitelog.git
   cd bitelog
   git config user.name "Your Name"
   git config user.email "your-email-or-github-no-reply-address"
   git switch -c feature/zoe-restaurant-dish-management origin/main
   python -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env          # macOS/Linux: cp .env.example .env
   ```

4. Use a **disposable development database** while building, so mistakes can't damage data you care about. In `.env`, add your own PostgreSQL login and set `BITELOG_DB_NAME=bitelog_dev`. Then:

   ```powershell
   python scripts/setup_database.py --name bitelog_dev
   python -m pytest                 # all tests should pass before you change anything
   python run.py                    # http://localhost:5000
   ```

   The setup script only creates a new database. It stops if the name already exists.

## 2. Read these first

| File | Why |
|---|---|
| `database/phase03/schema.sql` | The `restaurants`, `dishes`, `cuisines`, and `restaurant_cuisine` tables |
| `bitelog/templates/restaurants/index.html` and `detail.html` | Where add, edit, and delete controls fit |
| `bitelog/queries.py` | `get_restaurant()` and `get_dishes()` load current values. `list_cuisines()` returns only names already linked to a restaurant, without IDs, so write your own query on `cuisines` for your form. |
| `bitelog/db.py` | `db.connection()` for writes |
| `docs/Eric_Pham_Phase03_Handoff.md` | How to plug a feature into the app |

## 3. Rules the database enforces

| Table | Constraints |
|---|---|
| `restaurants` | `name`, `address`, `city`, `state` (2 characters), and `zip_code` are required. `phone` and `price_level` are optional; `price_level` is 1 to 4 (CHECK). Names don't have to be unique. |
| `dishes` | `restaurant_id` (must exist) and `dish_name` are required. `description` and `price` are optional; `price` is NUMERIC(6,2), from 0 to 9999.99. |
| `restaurant_cuisine` | The primary key (`restaurant_id`, `cuisine_id`) blocks duplicate links. Both IDs must exist. |

**Deleting a restaurant cascades.** PostgreSQL also deletes its dishes, cuisine links, reviews, and saved entries, which includes data that Andy's and Adam's features manage. Say so on the confirmation page, ideally with the counts.

Don't change the schema unless the whole team agrees.

## 4. Build it

- Put your routes in a new file, such as `bitelog/management.py`, as a Blueprint, and register it in `create_app()` in `bitelog/__init__.py`. Put templates in `bitelog/templates/management/`. Add your nav link where `base.html` marks the spot.
- Write inside a transaction, with bound parameters only (never f-strings or string concatenation):

  ```python
  db = current_app.extensions["bitelog_db"]
  with db.connection() as conn, conn.transaction():
      row = conn.execute(
          "INSERT INTO restaurants (name, address, city, state, zip_code, phone, price_level) "
          "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING restaurant_id",
          (name, address, city, state, zip_code, phone or None, price_level),
      ).fetchone()
      for cuisine_id in cuisine_ids:
          conn.execute(
              "INSERT INTO restaurant_cuisine (restaurant_id, cuisine_id) VALUES (%s, %s)",
              (row["restaurant_id"], cuisine_id),
          )
  ```

- To change a restaurant's cuisines, add and remove `restaurant_cuisine` rows in one transaction. Choose from the existing `cuisines` rows. Your assignment covers the links, so check with the team before adding screens that create or delete cuisines. The name column is `cuisines.cuisine_name`.
- For edit and delete, check that a row was affected, and show a 404 if not.
- **Require login** for your add, edit, and delete routes: import `login_required` and `validate_csrf` from `bitelog/auth.py`, and see `bitelog/reviews.py` for an example. Any registered account passes that check, and there is no admin check. Ask the team whether that's acceptable, or whether to limit these pages using `users.role`.
- **Validate on the server**, not only in HTML: required text isn't blank and fits the column length, the state is exactly 2 letters, the price level is 1 to 4 or empty, and each ID exists. For dish prices, accept only ordinary numbers from 0 to 9999.99. Reject `NaN` and infinity: PostgreSQL's `price >= 0` check lets `NaN` through.
- **Handle errors** with friendly messages: `psycopg.errors.UniqueViolation`, `CheckViolation`, `ForeignKeyViolation`, `NotNullViolation`, `StringDataRightTruncation`, and `NumericValueOutOfRange`.
- **Handle database outages** too: unlike `fetch_all`, `db.connection()` doesn't turn them into `DatabaseUnavailable`. Never show raw database errors.
- Use POST for every change (never a GET link) and redirect after success. Ask for confirmation before deleting. Use the existing CSRF protection: put `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` in each form and call `validate_csrf()` in each POST route. Set your own random `FLASK_SECRET_KEY` in `.env` so logins survive restarts.
- Match the existing design: extend `base.html` and reuse the `.panel`, `.btn`, and `.field` classes. Keep edits to existing files small, and list them in your pull request.

## 5. Test it

Add `tests/test_management.py`. Cover adding, editing, and deleting a restaurant and a dish; adding and removing a cuisine link; a duplicate link; an invalid price level; a negative or `NaN` dish price; a missing required value; a missing ID; and the cascade when a restaurant is deleted. Run delete tests on rows your test created, not on sample data.

- The `conn` fixture rolls back changes made through that connection.
- **The `client` fixture does not roll back.** Anything your routes write is committed to `bitelog_test` and stays for the rest of the test run, which can break tests that expect the original sample data. Delete or restore every row your test changes, even if the test fails (for example, with cleanup after `yield` in a fixture).
- Don't point the tests at a database you care about.

```powershell
python -m pytest -v
```

All tests should pass. Check that the PostgreSQL tests were **not skipped**.

## 6. Submit it

```powershell
git status                       # no .env, database dumps, or .venv
git add <the files you changed>
git commit -m "Add restaurant, dish, and cuisine management"
git fetch origin
git merge origin/main            # then run the tests again
git push -u origin feature/zoe-restaurant-dish-management
```

Open a pull request into `main`. Describe what you built, which existing files you changed, and how you tested it. Don't push straight to `main`, and don't force-push.
