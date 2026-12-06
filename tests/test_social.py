"""Tests for bitelog.social (saved restaurants and follows).

The `client` fixture commits writes to the bitelog_test database instead of
rolling back, so the `data` fixture below deletes every row these tests could
have created, whether the test passed or failed.

ADAPT-ME markers flag assumptions about your schema and helpers.
"""

import uuid
from types import SimpleNamespace

import pytest

from bitelog.queries import get_restaurant

# ADAPT-ME: change if the blueprint is registered with a url_prefix.
SAVE_URL = "/saved/add"
UNSAVE_URL = "/saved/remove"
FOLLOW_URL = "/follow"
UNFOLLOW_URL = "/unfollow"
SAVED_PAGE_URL = "/saved"
USERS_PAGE_URL = "/users"

CSRF_TOKEN = "test-csrf-token"
MISSING_ID = 999_999_999  # valid int4, but never a real row


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------
def _db(real_db):
    return real_db.extensions["bitelog_db"]

def _scalar(row):
    """First column of a row, whether the cursor returns tuples or dicts."""
    if isinstance(row, dict):
        return next(iter(row.values()))
    return row[0]


def _count(db, sql, params=()):
    with db.connection() as conn:
        row = conn.execute(sql, params).fetchone()
        return _scalar(row)


def _saved_rows(real_db, user_id, restaurant_id):
    return _count(
        real_db,
        "SELECT COUNT(*) FROM saved_restaurant "
        "WHERE user_id = %s AND restaurant_id = %s",
        (user_id, restaurant_id),
    )


def _saved_rows_for_list(real_db, user_id, restaurant_id, list_type):
    return _count(
        real_db,
        "SELECT COUNT(*) FROM saved_restaurant "
        "WHERE user_id = %s AND restaurant_id = %s AND list_type = %s",
        (user_id, restaurant_id, list_type),
    )


def _follow_rows(real_db, follower_id, following_id):
    return _count(
        real_db,
        "SELECT COUNT(*) FROM follow "
        "WHERE follower_id = %s AND following_id = %s",
        (follower_id, following_id),
    )


def _saved_count(db, restaurant_id):
    return _count(
        db,
        "SELECT COUNT(DISTINCT user_id) FROM saved_restaurant WHERE restaurant_id = %s",
        (restaurant_id,),
    )

def _insert_returning_id(cur, sql, params):
    cur.execute(sql, params)
    return _scalar(cur.fetchone())


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

@pytest.fixture
def data(real_db):
    """Create three users and two restaurants; remove everything afterwards."""
    tag = uuid.uuid4().hex[:8]
    ns = SimpleNamespace(user_ids=[], restaurant_ids=[])

    try:
        with real_db.connection() as conn, conn.transaction():
            with conn.cursor() as cur:
                for label in ("me", "other", "third"):
                    uid = _insert_returning_id(
                        cur,
                        "INSERT INTO users (username, email, password_hash, display_name) "
                        "VALUES (%s, %s, %s, %s) RETURNING user_id",
                        (
                            f"t_{label}_{tag}",
                            f"t_{label}_{tag}@example.com",
                            "x",
                            f"Test {label.title()} {tag}",
                        ),
                    )
                    ns.user_ids.append(uid)

                for label in ("a", "b"):
                    rid = _insert_returning_id(
                        cur,
                        "INSERT INTO restaurants (name, address, city, state, zip_code) "
                        "VALUES (%s, %s, %s, %s, %s) RETURNING restaurant_id",
                        (
                            f"Test Restaurant {label} {tag}",
                            "123 E University Dr",
                            "Tempe",
                            "AZ",
                            "85281",
                        ),
                    )
                    ns.restaurant_ids.append(rid)

        ns.me, ns.other, ns.third = ns.user_ids
        ns.rest_a, ns.rest_b = ns.restaurant_ids
        yield ns
    finally:
        with real_db.connection() as conn, conn.transaction():
            with conn.cursor() as cur:
                if ns.user_ids:
                    cur.execute(
                        "DELETE FROM saved_restaurant WHERE user_id = ANY(%s)",
                        (ns.user_ids,),
                    )
                    cur.execute(
                        "DELETE FROM follow "
                        "WHERE follower_id = ANY(%s) OR following_id = ANY(%s)",
                        (ns.user_ids, ns.user_ids),
                    )
                if ns.restaurant_ids:
                    cur.execute(
                        "DELETE FROM saved_restaurant WHERE restaurant_id = ANY(%s)",
                        (ns.restaurant_ids,),
                    )
                    cur.execute(
                        "DELETE FROM restaurants WHERE restaurant_id = ANY(%s)",
                        (ns.restaurant_ids,),
                    )
                if ns.user_ids:
                    cur.execute(
                        "DELETE FROM users WHERE user_id = ANY(%s)",
                        (ns.user_ids,),
                    )


@pytest.fixture
def login(client):
    """Return a function that logs the test client in as a given user."""

    def _login(user_id):
        with client.session_transaction() as sess:
            sess["user_id"] = user_id
            sess["csrf_token"] = CSRF_TOKEN

    return _login


@pytest.fixture
def logged_in(client, data, login):
    login(data.me)
    return client


def _post(client, url, **fields):
    # ADAPT-ME: change the field name if validate_csrf() reads another one.
    fields.setdefault("csrf_token", CSRF_TOKEN)
    return client.post(url, data=fields)


def _flashed_messages(client):
    with client.session_transaction() as sess:
        return [msg for _category, msg in sess.get("_flashes", [])]


# --------------------------------------------------------------------------
# Save / unsave
# --------------------------------------------------------------------------

def test_save_restaurant_inserts_row(logged_in, real_db, data):
    resp = _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert resp.status_code == 302
    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "favorites") == 1


def test_save_uses_session_user_not_form_input(logged_in, real_db, data):
    resp = _post(
        logged_in,
        SAVE_URL,
        restaurant_id=data.rest_a,
        list_type="favorites",
        user_id=data.other,
    )

    assert resp.status_code == 302
    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "favorites") == 1
    assert _saved_rows_for_list(real_db, data.other, data.rest_a, "favorites") == 0


def test_unsave_restaurant_deletes_row(logged_in, real_db, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    assert _saved_rows(real_db, data.me, data.rest_a) == 1

    resp = _post(logged_in, UNSAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert resp.status_code == 302
    assert _saved_rows(real_db, data.me, data.rest_a) == 0


def test_unsave_only_removes_the_given_list(logged_in, real_db, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="want_to_try")

    _post(logged_in, UNSAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "favorites") == 0
    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "want_to_try") == 1


def test_saved_page_lists_saved_restaurant(logged_in, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    resp = logged_in.get(SAVED_PAGE_URL)

    assert resp.status_code == 200
    assert b"Test Restaurant a" in resp.data


def test_users_page_renders_and_excludes_self(logged_in, data):
    resp = logged_in.get(USERS_PAGE_URL)

    assert resp.status_code == 200
    assert b"t_other_" in resp.data
    assert b"t_me_" not in resp.data


# --------------------------------------------------------------------------
# saved_count uses COUNT(DISTINCT user_id)
# --------------------------------------------------------------------------

def test_saving_to_two_lists_raises_saved_count_by_one(logged_in, real_db, data):
    before = _saved_count(real_db, data.rest_a)

    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="want_to_try")

    assert _saved_rows(real_db, data.me, data.rest_a) == 2  # two rows...
    assert _saved_count(real_db, data.rest_a) == before + 1  # ...but one user


def test_saved_count_counts_each_user_once(logged_in, client, real_db, data, login):
    before = _saved_count(real_db, data.rest_a)

    _post(client, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    _post(client, SAVE_URL, restaurant_id=data.rest_a, list_type="want_to_try")

    login(data.other)
    _post(client, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert _saved_count(real_db, data.rest_a) == before + 2


# --------------------------------------------------------------------------
# Follow / unfollow
# --------------------------------------------------------------------------

def test_follow_user_inserts_row(logged_in, real_db, data):
    resp = _post(logged_in, FOLLOW_URL, following_id=data.other)

    assert resp.status_code == 302
    assert _follow_rows(real_db, data.me, data.other) == 1
    assert _follow_rows(real_db, data.other, data.me) == 0


def test_follow_uses_session_user_not_form_input(logged_in, real_db, data):
    """A follower_id smuggled into the form must be ignored."""
    _post(logged_in, FOLLOW_URL, following_id=data.other, follower_id=data.third)

    assert _follow_rows(real_db, data.me, data.other) == 1
    assert _follow_rows(real_db, data.third, data.other) == 0


def test_unfollow_user_deletes_row(logged_in, real_db, data):
    _post(logged_in, FOLLOW_URL, following_id=data.other)
    assert _follow_rows(real_db, data.me, data.other) == 1

    resp = _post(logged_in, UNFOLLOW_URL, following_id=data.other)

    assert resp.status_code == 302
    assert _follow_rows(real_db, data.me, data.other) == 0


# --------------------------------------------------------------------------
# Duplicates
# --------------------------------------------------------------------------

def test_duplicate_save_is_handled_gracefully(logged_in, real_db, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    resp = _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert resp.status_code == 302  # redirect, not a 500
    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "favorites") == 1
    assert any("already" in m.lower() for m in _flashed_messages(logged_in))


def test_duplicate_follow_is_handled_gracefully(logged_in, real_db, data):
    _post(logged_in, FOLLOW_URL, following_id=data.other)
    resp = _post(logged_in, FOLLOW_URL, following_id=data.other)

    assert resp.status_code == 302  # redirect, not a 500
    assert _follow_rows(real_db, data.me, data.other) == 1
    assert any("already" in m.lower() for m in _flashed_messages(logged_in))


def test_connection_still_usable_after_duplicate(logged_in, real_db, data):
    """The rollback after an IntegrityError must leave the real_db working."""
    _post(logged_in, FOLLOW_URL, following_id=data.other)
    _post(logged_in, FOLLOW_URL, following_id=data.other)

    resp = _post(logged_in, FOLLOW_URL, following_id=data.third)

    assert resp.status_code == 302
    assert _follow_rows(real_db, data.me, data.third) == 1


# --------------------------------------------------------------------------
# Following yourself
# --------------------------------------------------------------------------

def test_cannot_follow_yourself(logged_in, real_db, data):
    resp = _post(logged_in, FOLLOW_URL, following_id=data.me)

    assert resp.status_code == 400
    assert _follow_rows(real_db, data.me, data.me) == 0


# --------------------------------------------------------------------------
# Nonexistent restaurant / user
# --------------------------------------------------------------------------

def test_save_nonexistent_restaurant_is_rejected(logged_in, real_db, data):
    resp = _post(logged_in, SAVE_URL, restaurant_id=MISSING_ID, list_type="favorites")

    assert resp.status_code == 404
    assert _saved_rows(real_db, data.me, MISSING_ID) == 0


def test_follow_nonexistent_user_is_rejected(logged_in, real_db, data):
    resp = _post(logged_in, FOLLOW_URL, following_id=MISSING_ID)

    assert resp.status_code == 404
    assert _follow_rows(real_db, data.me, MISSING_ID) == 0


@pytest.mark.parametrize("bad_value", ["", "abc", "-5", "0", "1.5"])
def test_invalid_ids_are_rejected(logged_in, data, bad_value):
    assert _post(logged_in, SAVE_URL, restaurant_id=bad_value, list_type="favorites").status_code == 400
    assert _post(logged_in, FOLLOW_URL, following_id=bad_value).status_code == 400


def test_invalid_list_type_is_rejected(logged_in, real_db, data):
    resp = _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="nope")

    assert resp.status_code == 400
    assert _saved_rows(real_db, data.me, data.rest_a) == 0


# --------------------------------------------------------------------------
# Unsaving / unfollowing something that doesn't exist
# --------------------------------------------------------------------------

def test_unsave_nonexistent_record_is_clean_404(logged_in, data):
    resp = _post(logged_in, UNSAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert resp.status_code == 404


def test_unsave_wrong_list_is_clean_404(logged_in, real_db, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    resp = _post(logged_in, UNSAVE_URL, restaurant_id=data.rest_a, list_type="want_to_try")

    assert resp.status_code == 404
    assert _saved_rows_for_list(real_db, data.me, data.rest_a, "favorites") == 1


def test_unfollow_nonexistent_record_is_clean_404(logged_in, data):
    resp = _post(logged_in, UNFOLLOW_URL, following_id=data.other)

    assert resp.status_code == 404


def test_cannot_unsave_another_users_row(logged_in, client, real_db, data, login):
    login(data.other)
    _post(client, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    login(data.me)
    resp = _post(client, UNSAVE_URL, restaurant_id=data.rest_a, list_type="favorites")

    assert resp.status_code == 404
    assert _saved_rows(real_db, data.other, data.rest_a) == 1


# --------------------------------------------------------------------------
# Guards: CSRF and login
# --------------------------------------------------------------------------

def test_missing_csrf_token_is_rejected(logged_in, real_db, data):
    resp = logged_in.post(
        SAVE_URL, data={"restaurant_id": data.rest_a, "list_type": "favorites"}
    )

    assert resp.status_code in (400, 403)
    assert _saved_rows(real_db, data.me, data.rest_a) == 0


def test_wrong_csrf_token_is_rejected(logged_in, real_db, data):
    resp = _post(
        logged_in, FOLLOW_URL, following_id=data.other, csrf_token="wrong-token"
    )

    assert resp.status_code in (400, 403)
    assert _follow_rows(real_db, data.me, data.other) == 0


def test_anonymous_user_cannot_modify(client, real_db, data):
    with client.session_transaction() as sess:
        sess["csrf_token"] = CSRF_TOKEN  # token but no user_id

    resp = _post(client, FOLLOW_URL, following_id=data.other)

    assert resp.status_code in (302, 303, 401, 403)  # redirect to login or denied
    assert _follow_rows(real_db, data.me, data.other) == 0
    assert _follow_rows(real_db, data.third, data.other) == 0