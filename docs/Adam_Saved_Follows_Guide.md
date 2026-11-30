# Adam's guide: Saved Restaurants & User Follows

Your feature: **save and unsave restaurants, and follow and unfollow users** (INSERT, DELETE on `saved_restaurant`, `follow`). General rules are in [CONTRIBUTING.md](../CONTRIBUTING.md), and database setup details are in the [README](../README.md).

> **Update:** pull request #4 added accounts and login to `main`. If you cloned before that, pull `main` and run `pip install -r requirements.txt` again (it adds `bcrypt`).

## 1. Get set up

1. Send Eric your GitHub username so you can be invited. Then accept the invitation: https://github.com/ericphamwashere/bitelog/invitations (sign in as yourself). You need to accept it before you can push.
2. In GitHub **Settings → Emails**, decide whether to keep your email private. If so, use your GitHub no-reply address below.
3. Clone, and create your branch from `main`:

   ```powershell
   git clone https://github.com/ericphamwashere/bitelog.git
   cd bitelog
   git config user.name "Your Name"
   git config user.email "your-email-or-github-no-reply-address"
   git switch -c feature/adam-saved-follows origin/main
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
| `database/phase03/schema.sql` | The `saved_restaurant` and `follow` tables |
| `database/phase03/junction_population.sql` | Sample saves and follows. The sample lists are `favorites` and `want_to_try`. |
| `bitelog/templates/restaurants/detail.html` | Where a save or unsave button fits. The "Saved by" line is here too. |
| `bitelog/queries.py` | `get_restaurant()` returns `saved_count`. There are no user pages yet, so you'll add your own user queries. |
| `bitelog/db.py` | `db.connection()` for writes |
| `docs/Eric_Pham_Phase03_Handoff.md` | How to plug a feature into the app |

## 3. Rules the database enforces

| Table | Constraints |
|---|---|
| `saved_restaurant` | The primary key is (`user_id`, `restaurant_id`, `list_type`), so a restaurant can be in several of a user's lists, once in each. `list_type` is up to 50 characters and defaults to `favorites`. `saved_at` is filled in automatically. Both IDs must exist. |
| `follow` | The primary key is (`follower_id`, `following_id`). A CHECK blocks following yourself. Both IDs must be existing users. `followed_at` is filled in automatically. |

Deleting a restaurant or user also deletes the related saves and follows (ON DELETE CASCADE).

Don't change the schema unless the whole team agrees.

## 4. Build it

- Put your routes in a new file, such as `bitelog/social.py`, as a Blueprint, and register it in `create_app()` in `bitelog/__init__.py`. Put templates in `bitelog/templates/social/`. You'll need a way to view a user's saved restaurants and to pick users to follow. Add your nav link where `base.html` marks the spot.
- Write inside a transaction, with bound parameters only (never f-strings or string concatenation):

  ```python
  db = current_app.extensions["bitelog_db"]
  with db.connection() as conn, conn.transaction():
      conn.execute(
          "INSERT INTO saved_restaurant (user_id, restaurant_id, list_type) VALUES (%s, %s, %s)",
          (user_id, restaurant_id, list_type),
      )
  ```

- To unsave, DELETE using all three key columns. To unfollow, DELETE using both `follower_id` and `following_id`. Check that a row was affected.
- **Use the existing login.** Don't build an "Acting as" selector. Protect your POST routes with `login_required` and `validate_csrf` from `bitelog/auth.py` (see `bitelog/reviews.py`). Take the saving or following user from `g.user["user_id"]`, never from the form. In tests, log a test client in with `client.session_transaction()` by setting `user_id` and `csrf_token`.
- **Validate on the server**: the target user and restaurant exist, `list_type` is one of the values your form offers, and a user isn't following themselves.
- **"Saved by" count:** `get_restaurant()` counts saved rows, not distinct users. That matches the sample data, but a user who saves a restaurant to two lists would be counted twice. If your feature allows that, change the query to `COUNT(DISTINCT user_id)`, add a test, tell Eric, and mention it in your pull request.
- **Handle errors** with friendly messages: `psycopg.errors.UniqueViolation` ("Already saved" or "Already following"), `CheckViolation`, and `ForeignKeyViolation`.
- **Handle database outages** too: unlike `fetch_all`, `db.connection()` doesn't turn them into `DatabaseUnavailable`. Never show raw database errors.
- Use POST for every change (never a GET link) and redirect after success. Make it clear what unsave and unfollow will remove. Use the existing CSRF protection: put `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` in each form and call `validate_csrf()` in each POST route. Set your own random `FLASK_SECRET_KEY` in `.env` so logins survive restarts.
- Match the existing design: extend `base.html` and reuse the `.panel`, `.btn`, and `.field` classes. Keep edits to existing files small, and list them in your pull request.

## 5. Test it

Add `tests/test_social.py`. Cover save, unsave, follow, and unfollow; saving to two lists; a duplicate save and a duplicate follow; following yourself; a missing user or restaurant; and unsaving or unfollowing something that doesn't exist.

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
git commit -m "Add saved restaurants and user follows"
git fetch origin
git merge origin/main            # then run the tests again
git push -u origin feature/adam-saved-follows
```

Open a pull request into `main`. Describe what you built, which existing files you changed, and how you tested it. Don't push straight to `main`, and don't force-push.
