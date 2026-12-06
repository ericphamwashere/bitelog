"""The synthetic demo account: where it may be created, and that it works."""

import psycopg
import pytest

from bitelog.demo import (DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD, DEMO_ADMIN_USERNAME,
                          DEMO_EMAIL, DEMO_PASSWORD, DEMO_USERNAME, check_demo_target,
                          ensure_demo_account, ensure_demo_admin)
from tests.test_review_management import post, signed_in_as, snapshot


@pytest.mark.parametrize("conninfo", [
    "host=localhost dbname=bitelog_demo",
    "host=127.0.0.1 dbname=other_demo",
])
def test_local_demo_databases_are_allowed(conninfo):
    check_demo_target(conninfo)


@pytest.mark.parametrize("conninfo", [
    "host=localhost dbname=bitelog",
    "host=localhost dbname=bitelog_dev",
    "host=localhost dbname=bitelog_demo_copy",
    "host=db.example.com dbname=bitelog_demo",
    "host=localhost hostaddr=203.0.113.5 dbname=bitelog_demo",
    "dbname=bitelog_demo",
    "service=anything dbname=bitelog_demo host=localhost",
    "postgresql://user@db.example.com/bitelog_demo",
])
def test_other_databases_and_servers_are_refused(conninfo):
    with pytest.raises(ValueError):
        check_demo_target(conninfo)


@pytest.fixture
def demo_db(test_db_conninfo):
    """The isolated test database; the demo account is removed afterwards."""
    before = snapshot(test_db_conninfo)
    try:
        yield test_db_conninfo
    finally:
        with psycopg.connect(test_db_conninfo) as conn:
            conn.execute("DELETE FROM users WHERE email IN (%s, %s, %s)",
                         (DEMO_EMAIL, DEMO_ADMIN_EMAIL, "someone_else@example.com"))
    assert snapshot(test_db_conninfo) == before, "test data was not restored"


def create(conninfo):
    with psycopg.connect(conninfo) as conn:
        return ensure_demo_account(conn)


@pytest.mark.integration
def test_creation_is_repeatable_and_leaves_other_accounts_alone(demo_db):
    seed_users, _ = snapshot(demo_db)
    assert create(demo_db) == "created"
    users, _ = snapshot(demo_db)
    assert create(demo_db) == "unchanged"
    assert snapshot(demo_db)[0] == users
    assert [row for row in users if row in seed_users] == seed_users
    assert len(users) == len(seed_users) + 1
    with psycopg.connect(demo_db) as conn:
        assert conn.execute("SELECT role FROM users WHERE username = %s",
                            (DEMO_USERNAME,)).fetchone() == ("user",)
        conn.execute("UPDATE users SET password_hash = 'changed' WHERE username = %s",
                     (DEMO_USERNAME,))
    assert create(demo_db) == "password reset"
    assert create(demo_db) == "unchanged"


@pytest.mark.integration
def test_refuses_to_take_over_an_existing_account(demo_db):
    with psycopg.connect(demo_db) as conn:
        conn.execute(
            "INSERT INTO users (username, email, password_hash, display_name) "
            "VALUES (%s, 'someone_else@example.com', 'theirs', 'Someone')", (DEMO_USERNAME,))
    before = snapshot(demo_db)
    with pytest.raises(ValueError):
        create(demo_db)
    assert snapshot(demo_db) == before


@pytest.mark.integration
def test_demo_account_can_log_in_and_manage_a_review(demo_db, client):
    create(demo_db)
    response = post(client, "/auth/login",
                    {"username": DEMO_USERNAME, "password": DEMO_PASSWORD})
    assert response.status_code == 303
    user_id = signed_in_as(client)

    def mine():
        with psycopg.connect(demo_db) as conn:
            return conn.execute("SELECT review_id, rating, review_text FROM reviews "
                                "WHERE user_id = %s", (user_id,)).fetchall()

    assert mine() == []
    post(client, "/restaurants/1/reviews", {"rating": "4", "description": "Demo review"})
    review_id = mine()[0][0]
    assert mine() == [(review_id, 4, "Demo review")]
    post(client, f"/restaurants/1/reviews/{review_id}/edit",
         {"rating": "5", "description": "Demo review, edited"})
    assert mine() == [(review_id, 5, "Demo review, edited")]
    post(client, f"/restaurants/1/reviews/{review_id}/delete")
    assert mine() == []
    assert post(client, "/auth/logout").status_code == 303
    assert signed_in_as(client) is None


@pytest.mark.integration
def test_demo_admin_is_created_once_and_changes_nothing_else(demo_db):
    seed_users, _ = snapshot(demo_db)
    with psycopg.connect(demo_db) as conn:
        assert ensure_demo_admin(conn) == "created"
        assert ensure_demo_admin(conn) == "unchanged"
        assert conn.execute("SELECT role FROM users WHERE username = %s",
                            (DEMO_ADMIN_USERNAME,)).fetchone() == ("admin",)
        assert conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0] ==             sum(1 for row in seed_users if "admin" in row) + 1
        conn.execute("UPDATE users SET password_hash = 'changed' WHERE username = %s",
                     (DEMO_ADMIN_USERNAME,))
        assert ensure_demo_admin(conn) == "password reset"
    users, _ = snapshot(demo_db)
    assert [row for row in users if row in seed_users] == seed_users
    assert len(users) == len(seed_users) + 1


@pytest.mark.integration
@pytest.mark.parametrize("existing_role", ["user", "admin"])
def test_demo_admin_never_takes_over_or_promotes_an_existing_account(demo_db, existing_role):
    with psycopg.connect(demo_db) as conn:
        conn.execute(
            "INSERT INTO users (username, email, password_hash, display_name, role) "
            "VALUES (%s, 'someone_else@example.com', 'theirs', 'Someone', %s)",
            (DEMO_ADMIN_USERNAME, existing_role))
    before = snapshot(demo_db)
    with pytest.raises(ValueError):
        with psycopg.connect(demo_db) as conn:
            ensure_demo_admin(conn)
    assert snapshot(demo_db) == before


@pytest.mark.integration
def test_demo_admin_manages_restaurants_but_the_demo_user_cannot(demo_db, client):
    create(demo_db)
    with psycopg.connect(demo_db) as conn:
        ensure_demo_admin(conn)
    name = "Demo grading restaurant"
    try:
        # the ordinary demo user is refused on the server
        post(client, "/auth/login", {"username": DEMO_USERNAME, "password": DEMO_PASSWORD})
        assert client.get("/manage/").status_code == 403
        assert post(client, "/auth/logout").status_code == 303
        # the demo administrator can add, edit and delete a restaurant
        response = post(client, "/auth/login",
                        {"username": DEMO_ADMIN_USERNAME, "password": DEMO_ADMIN_PASSWORD})
        assert response.status_code == 303
        assert client.get("/manage/").status_code == 200
        created = post(client, "/manage/new", {"name": name, "address": "1 Demo St",
                                               "city": "Tempe", "state": "AZ", "zip_code": "85281"})
        assert created.status_code == 303

        def rows():
            with psycopg.connect(demo_db) as conn:
                return conn.execute("SELECT address FROM restaurants WHERE name = %s",
                                    (name,)).fetchall()

        assert rows() == [("1 Demo St",)]
        post(client, created.location + "/edit", {"name": name, "address": "2 Demo St",
                                                  "city": "Tempe", "state": "AZ", "zip_code": "85281"})
        assert rows() == [("2 Demo St",)]
        assert post(client, created.location + "/delete").status_code == 303
        assert rows() == []
    finally:
        with psycopg.connect(demo_db) as conn:
            conn.execute("DELETE FROM restaurants WHERE name = %s", (name,))
