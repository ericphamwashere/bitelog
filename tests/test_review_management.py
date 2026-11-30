"""Accounts, review writes, input validation, and outage behavior (issue #7).

Integration tests write only to the isolated test database (``bitelog_test``).
The ``sandbox`` fixture removes every account it created (their reviews are
removed by ON DELETE CASCADE) and checks that users and reviews are back to
exactly what they were.
"""

from __future__ import annotations

import re
import uuid

import bcrypt
import psycopg
import pytest

from bitelog.reviews import MAX_REVIEW_LENGTH
from tests.conftest import FakeDatabase

PASSWORD = "correct-horse-battery"
OVERSIZED = 99999999999  # larger than PostgreSQL's INTEGER type


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def snapshot(conninfo):
    with psycopg.connect(conninfo) as conn:
        return (
            conn.execute("SELECT * FROM users ORDER BY user_id").fetchall(),
            conn.execute("SELECT * FROM reviews ORDER BY review_id").fetchall(),
        )


class Sandbox:
    def __init__(self, conninfo, app):
        self.conninfo = conninfo
        self.app = app
        self.prefix = "t" + uuid.uuid4().hex[:10]
        self.counter = 0

    def query(self, sql, *params):
        with psycopg.connect(self.conninfo) as conn:
            return conn.execute(sql, params).fetchall()

    def name(self):
        self.counter += 1
        return f"{self.prefix}_{self.counter}"

    def form(self, **overrides):
        username = overrides.get("username", self.name())
        data = {"username": username, "email": f"{username}@example.com",
                "display_name": "Test Person", "password": PASSWORD}
        data.update(overrides)
        return data

    def client(self):
        return self.app.test_client()

    def member(self):
        """A new account that is signed up and logged in through the routes."""
        client = self.client()
        form = self.form()
        assert post(client, "/auth/register", form).status_code == 303
        response = post(client, "/auth/login",
                        {"username": form["username"], "password": PASSWORD})
        assert response.status_code == 303
        user_id = self.query("SELECT user_id FROM users WHERE username = %s",
                             form["username"])[0][0]
        return client, user_id

    def reviews_by(self, user_id):
        return self.query(
            "SELECT review_id, restaurant_id, rating, review_text FROM reviews "
            "WHERE user_id = %s ORDER BY review_id", user_id)

    def cleanup(self):
        with psycopg.connect(self.conninfo) as conn:
            conn.execute("DELETE FROM users WHERE username LIKE %s", (self.prefix + "%",))


@pytest.fixture
def sandbox(test_db_conninfo, real_db, make_client):
    before = snapshot(test_db_conninfo)
    box = Sandbox(test_db_conninfo, make_client(real_db).application)
    try:
        yield box
    finally:
        box.cleanup()
    assert snapshot(test_db_conninfo) == before, "test data was not restored"


def csrf(client):
    with client.session_transaction() as session:
        token = session.get("csrf_token")
    if token is None:
        html = client.get("/auth/register").get_data(as_text=True)
        token = re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)
    return token


def post(client, url, data=None):
    return client.post(url, data={"csrf_token": csrf(client), **(data or {})})


def signed_in_as(client):
    with client.session_transaction() as session:
        return session.get("user_id")


def add_review(sandbox, client, user_id, restaurant_id=1, rating="4", text="Original text"):
    response = post(client, f"/restaurants/{restaurant_id}/reviews",
                    {"rating": rating, "description": text})
    assert response.status_code == 303
    return sandbox.reviews_by(user_id)[-1][0]


def flashed(client):
    with client.session_transaction() as session:
        return [message for _category, message in session.get("_flashes", [])]


# --------------------------------------------------------------------------
# Sign up
# --------------------------------------------------------------------------
@pytest.mark.integration
def test_signup_stores_a_bcrypt_hash_and_default_role(sandbox):
    client, form = sandbox.client(), sandbox.form()
    response = post(client, "/auth/register", {**form, "role": "admin"})
    assert response.status_code == 303
    assert "/auth/login" in response.headers["Location"]
    password_hash, role = sandbox.query(
        "SELECT password_hash, role FROM users WHERE username = %s", form["username"])[0]
    assert password_hash != PASSWORD
    assert bcrypt.checkpw(PASSWORD.encode(), password_hash.encode())
    assert role == "user"
    assert signed_in_as(client) is None


@pytest.mark.integration
@pytest.mark.parametrize("field,value", [
    ("username", ""),
    ("username", "has space"),
    ("username", "x" * 31),
    ("email", "not-an-email"),
    ("email", "a" * 95 + "@example.com"),
    ("email", "nul\x00@example.com"),
    ("display_name", "   "),
    ("display_name", "x" * 51),
    ("display_name", "bad\x00name"),
    ("password", "short"),
    ("password", "x" * 73),
])
def test_signup_rejects_invalid_input_without_writing(sandbox, field, value):
    before = snapshot(sandbox.conninfo)
    response = post(sandbox.client(), "/auth/register", sandbox.form(**{field: value}))
    assert response.status_code == 422
    assert 'role="alert"' in response.get_data(as_text=True)
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("duplicate", ["username", "email"])
def test_signup_rejects_duplicates(sandbox, duplicate):
    first = sandbox.form()
    assert post(sandbox.client(), "/auth/register", first).status_code == 303
    before = snapshot(sandbox.conninfo)
    second = sandbox.form(**{duplicate: first[duplicate]})
    response = post(sandbox.client(), "/auth/register", second)
    assert response.status_code == 409
    assert snapshot(sandbox.conninfo) == before


# --------------------------------------------------------------------------
# Log in, log out, and sessions
# --------------------------------------------------------------------------
@pytest.mark.integration
def test_login_starts_a_fresh_session_and_logout_ends_it(sandbox):
    client, form = sandbox.client(), sandbox.form()
    post(client, "/auth/register", form)
    old_token = csrf(client)
    response = post(client, "/auth/login", {**form, "next": "/restaurants/1"})
    assert response.status_code == 303
    assert response.headers["Location"] == "/restaurants/1"
    assert signed_in_as(client) is not None
    assert csrf(client) != old_token
    assert "Log out" in client.get("/restaurants").get_data(as_text=True)

    response = post(client, "/auth/logout")
    assert response.status_code == 303
    assert signed_in_as(client) is None
    assert "Log out" not in client.get("/restaurants").get_data(as_text=True)


@pytest.mark.integration
@pytest.mark.parametrize("override", [
    {"password": "wrong-password"},
    {"password": ""},
    {"password": "x" * 200},
    {"password": PASSWORD + "\x00"},
    {"username": "nobody_here"},
    {"username": "' OR '1'='1"},
    {"username": "bad\x00name"},
])
def test_login_rejects_bad_credentials(sandbox, override):
    client, form = sandbox.client(), sandbox.form()
    post(client, "/auth/register", form)
    response = post(client, "/auth/login", {**form, **override})
    assert response.status_code == 401
    assert "Incorrect username or password." in response.get_data(as_text=True)
    assert signed_in_as(client) is None


@pytest.mark.integration
@pytest.mark.parametrize("target", [
    "https://evil.example.com/", "//evil.example.com", "/\\evil.example.com", "javascript:alert(1)",
])
def test_login_never_redirects_off_site(sandbox, target):
    client, form = sandbox.client(), sandbox.form()
    post(client, "/auth/register", form)
    response = post(client, "/auth/login", {**form, "next": target})
    assert response.headers["Location"] == "/restaurants"


@pytest.mark.integration
@pytest.mark.parametrize("url", ["/auth/register", "/auth/login"])
@pytest.mark.parametrize("token", [None, "wrong"])
def test_account_forms_require_csrf(sandbox, url, token):
    client, form = sandbox.client(), sandbox.form()
    csrf(client)
    if token:
        form["csrf_token"] = token
    before = snapshot(sandbox.conninfo)
    assert client.post(url, data=form).status_code == 400
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
def test_logout_requires_post_and_csrf(sandbox):
    client, user_id = sandbox.member()
    assert client.get("/auth/logout").status_code == 405
    assert client.post("/auth/logout", data={"csrf_token": "wrong"}).status_code == 400
    assert signed_in_as(client) == user_id


@pytest.mark.integration
def test_session_for_a_removed_account_is_cleared(sandbox):
    client, user_id = sandbox.member()
    with psycopg.connect(sandbox.conninfo) as conn:
        conn.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    assert client.get("/restaurants").status_code == 200
    assert signed_in_as(client) is None


@pytest.mark.integration
def test_session_cookie_flags(sandbox):
    response = sandbox.client().get("/auth/login")
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


@pytest.mark.integration
@pytest.mark.parametrize("url", [
    "/restaurants/1/reviews", "/restaurants/1/reviews/1/edit", "/restaurants/1/reviews/1/delete",
])
def test_review_writes_require_login(sandbox, url):
    before = snapshot(sandbox.conninfo)
    response = post(sandbox.client(), url, {"rating": "5", "description": "anonymous"})
    assert response.status_code == 303
    assert "/auth/login" in response.headers["Location"]
    assert snapshot(sandbox.conninfo) == before


# --------------------------------------------------------------------------
# Add, edit, delete
# --------------------------------------------------------------------------
@pytest.mark.integration
def test_add_review_uses_the_signed_in_account(sandbox):
    client, user_id = sandbox.member()
    before_users, before_reviews = snapshot(sandbox.conninfo)
    response = post(client, "/restaurants/1/reviews",
                    {"rating": "5", "description": "  Great noodles  ", "user_id": "1"})
    assert response.status_code == 303
    assert flashed(client) == ["Your review has been added."]
    assert [row[1:] for row in sandbox.reviews_by(user_id)] == [(1, 5, "Great noodles")]
    after_users, after_reviews = snapshot(sandbox.conninfo)
    assert after_users == before_users
    assert len(after_reviews) == len(before_reviews) + 1
    assert all(row in after_reviews for row in before_reviews)


@pytest.mark.integration
def test_blank_description_is_stored_as_null(sandbox):
    client, user_id = sandbox.member()
    add_review(sandbox, client, user_id, text="   ")
    assert sandbox.reviews_by(user_id)[0][3] is None


@pytest.mark.integration
def test_review_text_is_escaped_when_shown(sandbox):
    client, user_id = sandbox.member()
    add_review(sandbox, client, user_id, text="<script>alert(1)</script>")
    html = client.get("/restaurants/1/reviews").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


@pytest.mark.integration
def test_duplicate_review_is_rejected(sandbox):
    client, user_id = sandbox.member()
    add_review(sandbox, client, user_id)
    flashed(client)
    client.get("/restaurants/1")  # consume the first message
    before = snapshot(sandbox.conninfo)
    post(client, "/restaurants/1/reviews", {"rating": "1", "description": "again"})
    assert "You have already reviewed this restaurant." in flashed(client)
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
def test_edit_changes_only_that_review(sandbox):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    add_review(sandbox, client, user_id, restaurant_id=2, text="Keep me")
    _, before = snapshot(sandbox.conninfo)
    response = post(client, f"/restaurants/1/reviews/{review_id}/edit",
                    {"rating": "2", "description": "Changed"})
    assert response.status_code == 303
    assert [row[1:] for row in sandbox.reviews_by(user_id)] == [
        (1, 2, "Changed"), (2, 4, "Keep me")]
    _, after = snapshot(sandbox.conninfo)
    assert [r for r in after if r[0] != review_id] == [r for r in before if r[0] != review_id]


@pytest.mark.integration
def test_delete_removes_only_that_review(sandbox):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    add_review(sandbox, client, user_id, restaurant_id=2, text="Keep me")
    _, before = snapshot(sandbox.conninfo)
    response = post(client, f"/restaurants/1/reviews/{review_id}/delete")
    assert response.status_code == 303
    _, after = snapshot(sandbox.conninfo)
    assert after == [row for row in before if row[0] != review_id]


@pytest.mark.integration
@pytest.mark.parametrize("rating", ["0", "6", "-1", "abc", "3.5", "", "9" * 40, None])
def test_invalid_rating_changes_nothing(sandbox, rating):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    data = {"description": "new text"}
    if rating is not None:
        data["rating"] = rating
    before = snapshot(sandbox.conninfo)
    for url in ("/restaurants/2/reviews", f"/restaurants/1/reviews/{review_id}/edit"):
        client.get("/restaurants/1")  # consume earlier messages
        assert post(client, url, data).status_code == 303
        assert flashed(client) == ["Choose a rating from 1 to 5 stars."]
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("action", ["edit", "delete"])
def test_other_users_cannot_change_a_review(sandbox, action):
    owner, owner_id = sandbox.member()
    review_id = add_review(sandbox, owner, owner_id)
    intruder, _ = sandbox.member()
    before = snapshot(sandbox.conninfo)
    response = post(intruder, f"/restaurants/1/reviews/{review_id}/{action}",
                    {"rating": "1", "description": "hijacked", "user_id": str(owner_id)})
    assert response.status_code == 404
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("action", ["edit", "delete"])
@pytest.mark.parametrize("path", ["/restaurants/2/reviews/{own}", "/restaurants/1/reviews/999999"])
def test_mismatched_or_missing_review_is_404(sandbox, action, path):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    before = snapshot(sandbox.conninfo)
    response = post(client, f"{path.format(own=review_id)}/{action}",
                    {"rating": "1", "description": "x"})
    assert response.status_code == 404
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("suffix", ["", "/{own}/edit", "/{own}/delete"])
@pytest.mark.parametrize("token", [None, "wrong"])
def test_review_writes_require_csrf(sandbox, suffix, token):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    restaurant = 2 if not suffix else 1
    data = {"rating": "1", "description": "forged"}
    if token:
        data["csrf_token"] = token
    before = snapshot(sandbox.conninfo)
    url = f"/restaurants/{restaurant}/reviews" + suffix.format(own=review_id)
    assert client.post(url, data=data).status_code == 400
    assert snapshot(sandbox.conninfo) == before


# --------------------------------------------------------------------------
# Review length and malformed input
# --------------------------------------------------------------------------
@pytest.mark.integration
@pytest.mark.parametrize("text", [
    "x" * MAX_REVIEW_LENGTH,
    # A browser counts a line break as one character but submits it as CR LF.
    "ab\r\n" * 100 + "x" * (MAX_REVIEW_LENGTH - 300),
])
def test_description_at_the_limit_is_accepted(sandbox, text):
    client, user_id = sandbox.member()
    add_review(sandbox, client, user_id, text=text)
    assert sandbox.reviews_by(user_id)[0][3] == text


@pytest.mark.integration
@pytest.mark.parametrize("text,message", [
    ("x" * (MAX_REVIEW_LENGTH + 1), "Descriptions can be at most 5,000 characters."),
    ("x" * 50_000, "Descriptions can be at most 5,000 characters."),
    ("bad\x00text", "Your description contains a character that can't be saved."),
])
def test_unsaveable_description_changes_nothing(sandbox, text, message):
    client, user_id = sandbox.member()
    review_id = add_review(sandbox, client, user_id, restaurant_id=1)
    before = snapshot(sandbox.conninfo)
    for url, page in (("/restaurants/2/reviews", "/restaurants/2"),
                      (f"/restaurants/1/reviews/{review_id}/edit", "/restaurants/1")):
        client.get("/restaurants/1")  # consume earlier messages
        response = post(client, url, {"rating": "5", "description": text})
        assert response.status_code == 303
        assert flashed(client) == [message]
        shown = client.get(page).get_data(as_text=True)
        assert message.replace("'", "&#39;") in shown and 'role="alert"' in shown
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("url", [
    f"/restaurants/{OVERSIZED}/reviews",
    f"/restaurants/{'9' * 40}/reviews",
    f"/restaurants/{OVERSIZED}/reviews/1/edit",
    f"/restaurants/1/reviews/{OVERSIZED}/edit",
    f"/restaurants/1/reviews/{OVERSIZED}/delete",
    "/restaurants/-1/reviews",
    "/restaurants/abc/reviews",
    "/restaurants/1/reviews/abc/delete",
])
def test_out_of_range_ids_are_404_on_writes(sandbox, url):
    client, _ = sandbox.member()
    before = snapshot(sandbox.conninfo)
    assert post(client, url, {"rating": "4"}).status_code == 404
    assert snapshot(sandbox.conninfo) == before


@pytest.mark.integration
@pytest.mark.parametrize("url", [
    f"/restaurants/{OVERSIZED}", f"/restaurants/{OVERSIZED}/reviews",
    "/restaurants/2147483647", "/restaurants/0",
])
def test_unknown_ids_are_404_on_pages(sandbox, url):
    assert sandbox.client().get(url).status_code == 404


@pytest.mark.integration
@pytest.mark.parametrize("query", ["q=%00", "q=ki%00ku", "city=%00", "cuisine=%00", "sort=%00"])
def test_null_character_in_search_is_not_a_database_error(sandbox, query):
    assert sandbox.client().get("/restaurants?" + query).status_code == 200


# --------------------------------------------------------------------------
# Database outage (fake database that always fails)
# --------------------------------------------------------------------------
def outage_client(make_client, logged_in):
    database = FakeDatabase(fail=True)
    client = make_client(database)
    if logged_in:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["csrf_token"] = "token"
    return client, database


@pytest.mark.parametrize("logged_in", [False, True])
def test_outage_page_is_styled_and_hides_details(make_client, logged_in):
    client, _ = outage_client(make_client, logged_in)
    response = client.get("/restaurants")
    html = response.get_data(as_text=True)
    assert response.status_code == 503
    assert "css/bitelog.css" in html and "error-state" in html
    assert "connection refused" not in html and "Traceback" not in html
    stylesheet = client.get("/static/css/bitelog.css")
    assert stylesheet.status_code == 200 and stylesheet.mimetype == "text/css"
    stylesheet.close()


@pytest.mark.parametrize("logged_in", [False, True])
def test_health_returns_json_during_outage(make_client, logged_in):
    client, _ = outage_client(make_client, logged_in)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.get_json() == {"status": "error", "database": "unavailable"}


def test_static_files_and_health_skip_the_account_lookup(make_client):
    client, database = outage_client(make_client, logged_in=True)
    client.get("/static/css/bitelog.css").close()
    assert database.calls == []
    client.get("/health")
    assert not any("FROM users" in sql for sql, _params in database.calls)


def test_outage_does_not_sign_the_user_out(make_client):
    client, _ = outage_client(make_client, logged_in=True)
    client.get("/restaurants")
    assert signed_in_as(client) == 1
