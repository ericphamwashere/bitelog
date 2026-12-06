"""Exercise management through the Flask app against disposable PostgreSQL."""

import re

import pytest


@pytest.fixture
def manager(client, real_db):
    admin = real_db.fetch_one("SELECT user_id FROM users WHERE role = 'admin'")
    with client.session_transaction() as session:
        session["user_id"] = admin["user_id"]
    return client


@pytest.fixture
def restaurant(manager, real_db):
    data = {"name": "Management test restaurant", "address": "123 Test Street",
            "city": "Tempe", "state": "az", "zip_code": "85281", "price_level": "2"}
    try:
        yield data
    finally:
        with real_db.connection() as conn:
            conn.execute("DELETE FROM restaurants WHERE name = %s", (data["name"],))


def post(client, url, data):
    page = client.get(url)
    assert page.status_code == 200
    match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
    assert match
    return client.post(url, data={"csrf_token": match[1].decode(), **data})


def test_manage_restaurant_cuisines_and_dishes(manager, real_db, restaurant):
    cuisines = real_db.fetch_all("SELECT cuisine_id, cuisine_name FROM cuisines ORDER BY cuisine_id LIMIT 2")
    first, second = (str(row["cuisine_id"]) for row in cuisines)
    created = post(manager, "/manage/new", {**restaurant, "cuisines": [first, first]})
    assert created.status_code == 303
    path = created.location
    restaurant_id = int(path.rsplit("/", 1)[1])
    public = f"/restaurants/{restaurant_id}"
    assert cuisines[0]["cuisine_name"].encode() in manager.get(public).data
    edited = post(manager, path + "/edit", {
        **restaurant, "address": "456 Test Street", "cuisines": [second],
    })
    assert edited.status_code == 303
    public_page = manager.get(public).data
    assert b"456 Test Street" in public_page
    assert cuisines[1]["cuisine_name"].encode() in public_page
    assert cuisines[0]["cuisine_name"].encode() not in public_page

    dish_created = post(manager, path + "/dishes/new", {"dish_name": "Test dish", "price": "0"})
    assert dish_created.status_code == 303
    dish = real_db.fetch_one("SELECT dish_id FROM dishes WHERE restaurant_id = %s", (restaurant_id,))
    dish_path = path + f"/dishes/{dish['dish_id']}"
    assert post(manager, dish_path + "/edit", {"dish_name": "Updated dish", "price": "8.50"}).status_code == 303
    assert b"Updated dish" in manager.get(public).data
    assert post(manager, dish_path + "/delete", {}).status_code == 303
    assert b"Updated dish" not in manager.get(public).data

    assert post(manager, path + "/dishes/new", {"dish_name": "Cascade dish"}).status_code == 303
    assert b"reviews, and saved entries" in manager.get(path + "/delete").data
    assert post(manager, path + "/delete", {}).status_code == 303
    assert manager.get(public).status_code == 404
    assert real_db.fetch_one("SELECT dish_id FROM dishes WHERE restaurant_id = %s", (restaurant_id,)) is None
    assert real_db.fetch_one("SELECT cuisine_id FROM restaurant_cuisine WHERE restaurant_id = %s",
                            (restaurant_id,)) is None


@pytest.mark.parametrize("field, value", [("price_level", "5"), ("name", " "), ("cuisines", "0")])
def test_invalid_restaurant(manager, restaurant, field, value):
    assert post(manager, "/manage/new", {**restaurant, field: value}).status_code == 422


@pytest.mark.parametrize("price", ["-1", "NaN", "Infinity", "10000", "1.001"])
def test_invalid_dish_price(manager, real_db, price):
    row = real_db.fetch_one("SELECT restaurant_id FROM restaurants ORDER BY restaurant_id LIMIT 1")
    path = f"/manage/{row['restaurant_id']}/dishes/new"
    assert post(manager, path, {"dish_name": "Invalid price test", "price": price}).status_code == 422


def test_management_login_role_and_csrf(client, real_db):
    assert client.get("/manage/").status_code == 303
    member = real_db.fetch_one("SELECT user_id FROM users WHERE role = 'user'")
    with client.session_transaction() as session:
        session["user_id"] = member["user_id"]
    assert client.get("/manage/").status_code == 403
    assert client.post("/manage/new").status_code == 403
    admin = real_db.fetch_one("SELECT user_id FROM users WHERE role = 'admin'")
    with client.session_transaction() as session:
        session["user_id"] = admin["user_id"]
    assert client.post("/manage/new").status_code == 400
    assert client.get("/manage/0/edit").status_code == 404
