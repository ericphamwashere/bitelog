# Andy's guide: Review Management

Your feature: **add, edit, and delete restaurant reviews** (INSERT, UPDATE, DELETE on `reviews`). General rules are in [CONTRIBUTING.md](../CONTRIBUTING.md), and database setup details are in the [README](../README.md).

> **Status:** this feature, with accounts and login, was implemented by Andy Le and merged in pull request #4. The follow-ups in [issue #7](https://github.com/ericphamwashere/bitelog/issues/7) are closed: Eric Pham implemented them in [pull request #8](https://github.com/ericphamwashere/bitelog/pull/8), with Andy's permission. Nothing in this guide is still pending. The sections below were written before the feature was built; keep them only as background.

## 1. Get set up

1. Accept the invitation: https://github.com/ericphamwashere/bitelog/invitations (sign in as yourself). You need to accept it before you can push.
2. In GitHub **Settings → Emails**, decide whether to keep your email private. If so, use your GitHub no-reply address below.
3. Clone, and create your branch from `main`:

   ```powershell
   git clone https://github.com/ericphamwashere/bitelog.git
   cd bitelog
   git config user.name "Your Name"
   git config user.email "your-email-or-github-no-reply-address"
   git switch -c feature/andy-review-management origin/main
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
| `database/phase03/schema.sql` | The `reviews` table and its constraints |
| `bitelog/templates/restaurants/detail.html` | "Recent reviews" is where an add-review form fits |
| `bitelog/queries.py` | `get_recent_reviews()` returns at most 5 reviews, without `review_id` or `user_id`. You'll need both for edit and delete. |
| `bitelog/db.py` | `db.connection()` for writes |
| `docs/Eric_Pham_Phase03_Handoff.md` | How to plug a feature into the app |

## 3. Rules the database enforces

| Column or rule | Constraint |
|---|---|
| `rating` | Required, 1 to 5 (CHECK) |
| `user_id`, `restaurant_id` | Required and must exist (foreign keys with ON DELETE CASCADE) |
| (`user_id`, `restaurant_id`) | UNIQUE: one review per user per restaurant |
| `review_text`, `visit_date` | Optional |
| `review_id`, `created_at` | Filled in automatically |

Don't change the schema unless the whole team agrees.

## 4. Build it

- Put your routes in a new file, `bitelog/reviews.py`, as a Blueprint, and register it in `create_app()` in `bitelog/__init__.py`. Put templates in `bitelog/templates/reviews/`.
- Write inside a transaction, with bound parameters only (never f-strings or string concatenation):

  ```python
  db = current_app.extensions["bitelog_db"]
  with db.connection() as conn, conn.transaction():
      conn.execute(
          "INSERT INTO reviews (user_id, restaurant_id, rating, review_text, visit_date) "
          "VALUES (%s, %s, %s, %s, %s)",
          (user_id, restaurant_id, rating, review_text or None, visit_date),
      )
  ```

- **Login exists.** `bitelog/auth.py` provides `g.user`, `login_required`, and `validate_csrf`, and `bitelog/reviews.py` already uses them. There is no "Acting as" selector, and none should be added. The acting user comes from `g.user["user_id"]`, and edit and delete match `review_id`, `restaurant_id`, and `user_id` in the `WHERE` clause.
- **Validate on the server**, not only in HTML: the rating is a whole number from 1 to 5, the user and restaurant exist, and the date is valid.
- **Handle errors** with friendly messages: `psycopg.errors.UniqueViolation` ("You already reviewed this restaurant"), `CheckViolation`, and `ForeignKeyViolation`. Handle database outages too: unlike `fetch_all`, `db.connection()` doesn't turn them into `DatabaseUnavailable`. Never show raw database errors.
- Use POST for add, edit, and delete (never a GET link), redirect after success, and ask for confirmation before deleting. Add CSRF protection to your forms. If you use sessions or flash messages, set your own `FLASK_SECRET_KEY` in `.env`.
- Match the existing design: extend `base.html` and reuse the `.panel`, `.btn`, and `.field` classes. Keep edits to existing files small, and list them in your pull request.

## 5. Test it

Add `tests/test_reviews.py`. Cover a successful add, edit, and delete; ratings 0 and 6; a duplicate review; a missing user or restaurant; and an attempt to edit another user's review.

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
git commit -m "Add review creation, editing, and deletion"
git fetch origin
git merge origin/main            # then run the tests again
git push -u origin feature/andy-review-management
```

Open a pull request into `main`. Describe what you built, which existing files you changed, and how you tested it. Don't push straight to `main`, and don't force-push.
