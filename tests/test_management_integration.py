"""What restaurant and dish management really does to the database.

Uses the disposable test database and the fixtures from tests/test_management.py.
"""

import re
import uuid

import pytest

from tests.test_management import manager, post, restaurant  # noqa: F401

TABLES = ("restaurants", "dishes", "restaurant_cuisine", "reviews", "saved_restaurant", "cuisines", "users")


def counts(db):
    return {t: db.fetch_one(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in TABLES}


def csrf_post(client, url, data=None):
    """POST with a token read from any admin page (works for 403 tests too)."""
    with client.session_transaction() as session:
        session.setdefault("csrf_token", "test-token")
        token = session["csrf_token"]
    return client.post(url, data={"csrf_token": token, **(data or {})})


@pytest.fixture
def two_restaurants(manager, real_db):  # noqa: F811
    tag = uuid.uuid4().hex[:8]
    ids = []
    with real_db.connection() as conn:
        for label in ("keep", "drop"):
            ids.append(conn.execute(
                "INSERT INTO restaurants (name, address, city, state, zip_code) "
                "VALUES (%s, '1 Main St', 'Tempe', 'AZ', '85281') RETURNING restaurant_id",
                (f"Mgmt {label} {tag}",)).fetchone()["restaurant_id"])
    try:
        yield ids
    finally:
        with real_db.connection() as conn:
            conn.execute("DELETE FROM restaurants WHERE restaurant_id = ANY(%s)", (ids,))


def test_success_messages_follow_every_change(manager, real_db, restaurant):  # noqa: F811
    created = post(manager, "/manage/new", restaurant)
    page = manager.get(created.location).get_data(as_text=True)
    assert "Restaurant added." in page
    edited = post(manager, created.location + "/edit", {**restaurant, "city": "Mesa"})
    assert "Restaurant updated." in manager.get(edited.location).get_data(as_text=True)
    assert "Restaurant updated." not in manager.get(edited.location).get_data(as_text=True)  # shown once
    dish = post(manager, created.location + "/dishes/new", {"dish_name": "Feedback dish", "price": "4"})
    assert "Dish added." in manager.get(dish.location).get_data(as_text=True)
    rid = int(created.location.rsplit("/", 1)[1])
    did = real_db.fetch_one("SELECT dish_id FROM dishes WHERE restaurant_id = %s", (rid,))["dish_id"]
    gone = post(manager, f"{created.location}/dishes/{did}/delete", {})
    assert "Dish deleted." in manager.get(gone.location).get_data(as_text=True)
    removed = post(manager, created.location + "/delete", {})
    assert "Restaurant deleted." in manager.get(removed.location).get_data(as_text=True)


def test_rejected_input_changes_nothing(manager, real_db, restaurant):  # noqa: F811
    before = counts(real_db)
    bad_restaurants = [{"name": ""}, {"state": "Arizona"}, {"price_level": "9"}, {"zip_code": "1" * 11},
                       {"name": "x" * 101}, {"phone": "5" * 21}, {"name": "a\x00b"}, {"cuisines": "999999"}]
    for change in bad_restaurants:
        assert post(manager, "/manage/new", {**restaurant, **change}).status_code == 422, change
    rid = real_db.fetch_one("SELECT restaurant_id FROM restaurants ORDER BY restaurant_id LIMIT 1")["restaurant_id"]
    for price in ("-1", "-0.01", "NaN", "nan", "Infinity", "-Infinity", "1e3", "10000", "1.234", "abc", "$5"):
        assert post(manager, f"/manage/{rid}/dishes/new", {"dish_name": "Bad", "price": price}).status_code == 422, price
    for name in ("", "  ", "x" * 101, "a\x00b"):
        assert post(manager, f"/manage/{rid}/dishes/new", {"dish_name": name}).status_code == 422, name
    assert counts(real_db) == before


def test_edit_rolls_back_when_cuisines_are_invalid(manager, real_db, two_restaurants):  # noqa: F811
    keep = two_restaurants[0]
    before = real_db.fetch_one("SELECT name, address FROM restaurants WHERE restaurant_id = %s", (keep,))
    data = {"name": "Changed", "address": "9 New St", "city": "Tempe", "state": "AZ",
            "zip_code": "85281", "cuisines": "999999"}
    assert post(manager, f"/manage/{keep}/edit", data).status_code == 422
    assert real_db.fetch_one("SELECT name, address FROM restaurants WHERE restaurant_id = %s", (keep,)) == before


def test_normal_users_and_visitors_cannot_use_any_management_route(client, real_db, two_restaurants):  # noqa: F811
    keep = two_restaurants[0]
    dish = real_db.fetch_one("INSERT INTO dishes (restaurant_id, dish_name) VALUES (%s, 'Guarded') "
                             "RETURNING dish_id", (keep,))["dish_id"]
    with client.session_transaction() as session:
        session.clear()  # the fixture signed this client in as an admin
    base = f"/manage/{keep}"
    urls = ["/manage/", "/manage/new", base, base + "/edit", base + "/delete",
            base + "/dishes/new", f"{base}/dishes/{dish}/edit", f"{base}/dishes/{dish}/delete"]
    before = counts(real_db)
    for url in urls:
        assert client.get(url).status_code == 303 and "/auth/login" in client.get(url).location, url
        assert csrf_post(client, url).status_code in (303, 403, 405), url  # 405: read-only page
    member = real_db.fetch_one("SELECT user_id FROM users WHERE role = 'user' ORDER BY user_id LIMIT 1")["user_id"]
    with client.session_transaction() as session:
        session["user_id"] = member
    for url in urls:
        assert client.get(url).status_code == 403, url
        assert csrf_post(client, url, {"name": "Hijack", "dish_name": "Hijack"}).status_code in (403, 405), url
    assert counts(real_db) == before
    assert client.get("/restaurants").status_code == 200  # ordinary browsing still works
    assert client.get(f"/restaurants/{keep}").status_code == 200
    assert b"Manage restaurants" not in client.get("/restaurants").data


def test_admin_sees_the_management_link(manager):  # noqa: F811
    assert b"Manage restaurants" in manager.get("/restaurants").data


def test_deleting_a_restaurant_only_removes_what_depends_on_it(manager, real_db, two_restaurants):  # noqa: F811
    keep, drop = two_restaurants
    user = real_db.fetch_one("SELECT user_id FROM users WHERE role = 'user' ORDER BY user_id LIMIT 1")["user_id"]
    cuisine = real_db.fetch_one("SELECT cuisine_id FROM cuisines ORDER BY cuisine_id LIMIT 1")["cuisine_id"]
    with real_db.connection() as conn:
        for rid in (keep, drop):
            conn.execute("INSERT INTO dishes (restaurant_id, dish_name) VALUES (%s, 'Dependent dish')", (rid,))
            conn.execute("INSERT INTO restaurant_cuisine VALUES (%s, %s)", (rid, cuisine))
            conn.execute("INSERT INTO reviews (user_id, restaurant_id, rating) VALUES (%s, %s, 4)", (user, rid))
            conn.execute("INSERT INTO saved_restaurant (user_id, restaurant_id) VALUES (%s, %s)", (user, rid))
    try:
        before = counts(real_db)
        assert manager.get(f"/manage/{drop}/delete").status_code == 200  # confirmation only
        assert counts(real_db) == before
        assert post(manager, f"/manage/{drop}/delete", {}).status_code == 303
        after = counts(real_db)
        assert {t: before[t] - after[t] for t in TABLES} == {
            "restaurants": 1, "dishes": 1, "restaurant_cuisine": 1, "reviews": 1,
            "saved_restaurant": 1, "cuisines": 0, "users": 0}
        for table in ("dishes", "restaurant_cuisine", "reviews", "saved_restaurant"):
            assert real_db.fetch_one(f"SELECT COUNT(*) AS n FROM {table} WHERE restaurant_id = %s", (keep,))["n"] == 1
        assert csrf_post(manager, f"/manage/{drop}/delete").status_code == 404  # already gone
    finally:
        with real_db.connection() as conn:
            conn.execute("DELETE FROM reviews WHERE restaurant_id = %s", (keep,))


def test_dishes_are_only_reachable_through_their_own_restaurant(manager, real_db, two_restaurants):  # noqa: F811
    keep, drop = two_restaurants
    with real_db.connection() as conn:
        dish = conn.execute("INSERT INTO dishes (restaurant_id, dish_name) VALUES (%s, 'Mine') RETURNING dish_id",
                            (keep,)).fetchone()["dish_id"]
    wrong = f"/manage/{drop}/dishes/{dish}"
    assert manager.get(wrong + "/edit").status_code == 404
    assert manager.get(wrong + "/delete").status_code == 404
    assert post(manager, f"/manage/{keep}/dishes/{dish}/edit", {"dish_name": "Renamed", "price": ""}).status_code == 303
    assert real_db.fetch_one("SELECT dish_name, price FROM dishes WHERE dish_id = %s", (dish,)) == \
        {"dish_name": "Renamed", "price": None}
    assert csrf_post(manager, wrong + "/delete").status_code == 404
    assert real_db.fetch_one("SELECT 1 AS n FROM dishes WHERE dish_id = %s", (dish,)) is not None


def test_cuisine_assignments_can_be_changed_and_cleared(manager, real_db, restaurant):  # noqa: F811
    ids = [str(r["cuisine_id"]) for r in real_db.fetch_all("SELECT cuisine_id FROM cuisines ORDER BY cuisine_id LIMIT 3")]
    created = post(manager, "/manage/new", {**restaurant, "cuisines": ids[:2]})
    rid = int(created.location.rsplit("/", 1)[1])
    links = lambda: sorted(str(r["cuisine_id"]) for r in real_db.fetch_all(  # noqa: E731
        "SELECT cuisine_id FROM restaurant_cuisine WHERE restaurant_id = %s", (rid,)))
    assert links() == sorted(ids[:2])
    post(manager, created.location + "/edit", {**restaurant, "cuisines": ids[1:]})
    assert links() == sorted(ids[1:])
    page = manager.get(created.location + "/edit").get_data(as_text=True)
    assert len(re.findall(r"type=\"checkbox\"[^>]*checked", page)) == 2
    post(manager, created.location + "/edit", restaurant)
    assert links() == []
