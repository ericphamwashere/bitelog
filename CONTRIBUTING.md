# Contributing to BiteLog (CSE 412 Group 7)

Each of us works on our own branch and merges through a pull request (PR). Nobody pushes directly to `main`, and nobody force-pushes.

## 1. Clone the repository (one time)

```powershell
git clone https://github.com/ericphamwashere/bitelog.git
cd bitelog
git config user.name "Your Name"            # the name that should appear on your commits
git config user.email "you@example.com"     # tip: GitHub's no-reply address keeps your email private
```

Then follow **Setup** in [README.md](README.md): create a virtual environment, install requirements, copy `.env.example` to `.env`, and set up your database.

## 2. Set up your own PostgreSQL database

Everyone uses their **own local** database. Don't share passwords or commit `.env`.

- **You don't have a `bitelog` database yet:** run `python scripts/setup_database.py --name bitelog`. It creates the database from `database/phase03/` with the corrected `cuisine_name` column and the 152 sample rows. It refuses to touch a database that already exists.
- **You already have the Phase 02 `bitelog` database:** back it up, then apply migration 001 once.

  ```powershell
  pg_dump -U postgres -d bitelog -Fc -f bitelog_backup.dump
  psql -U postgres -d bitelog -v ON_ERROR_STOP=1 -f database/migrations/001_rename_cuisne_name.sql
  ```

  (On Windows, both tools are in `C:\Program Files\PostgreSQL\17\bin`. You can also run the `.sql` file in pgAdmin's Query Tool.) Keep the `.dump` file **outside** the repository. Running the migration twice is safe.

After either option, http://localhost:5000/health (with `python run.py` running) should show `"schema": "current"`.

**Important:** the cuisines column is now `cuisine_name`. Any SQL you wrote with the old spelling `cuisne_name` must be updated.

## 3. Create your feature branch

Start from the latest `main`, which includes Restaurant Search & View, accounts and login, and Review Management.

```powershell
git fetch origin
git switch -c feature/<your-name>-<feature> origin/main
```

All four assigned features are merged (branches `feature/eric-restaurant-search`, `feature/andy-reviews`, `feature/zoe-restaurant-dish-management` and `feature/adam-saved-follows`).

## 4. Add your feature without overwriting others

- Put your routes in a **new file**, `bitelog/<feature>.py`, as a Flask Blueprint, and register it in `create_app()` in `bitelog/__init__.py` (one line).
- Put your templates in `bitelog/templates/<feature>/`, extend `base.html`, and add your nav link where `base.html` marks the spot.
- For writes, use `current_app.extensions["bitelog_db"].connection()` inside a transaction, with bound parameters only (`%s`, never f-strings). See `README.md` and the existing code in `bitelog/queries.py` and `bitelog/social.py` for examples.
- Use the existing login: protect POST routes with `login_required` and `validate_csrf` from `bitelog/auth.py`, and take the signed-in user from `g.user`. Don't build a second login or user selector.
- Add tests in `tests/test_<feature>.py`. Use the `conn` or `client` fixtures, which run on an isolated test database and never touch your real `bitelog`.
- Keep edits to shared files (`base.html`, `__init__.py`, the CSS) small, and mention them in your PR.
- Don't edit `database/phase02/` (graded Phase 02 artifacts) or another person's feature files without asking them.

## 5. Commit and push

```powershell
python -m pytest                 # all tests should pass before you push
git status                       # check: no .env, no .dump, no .venv
git add <the files you changed>
git commit -m "Add review form on restaurant page"
git push -u origin feature/<your-name>-<feature>
```

Commit small, working steps with clear messages. Only commit your own work under your own name.

## 6. Open a pull request

1. On GitHub, click **Compare & pull request** for your branch (or run `gh pr create --base main`).
2. Describe what you added, which tables you INSERT, UPDATE or DELETE, and how you tested it.
3. Ask at least one teammate to review. Merge only after review and passing tests.

## 7. Stay up to date

```powershell
git fetch origin
git merge origin/main            # bring the latest main into your branch
```

If Git reports a conflict, keep both people's changes where possible, rerun the tests, and ask the other person if you're unsure. **Never** use `git push --force` on a shared branch.
