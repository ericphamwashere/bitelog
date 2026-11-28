"""Phase 02 grader recommendation #1: show that PostgreSQL itself rejects
invalid INSERTs. Every statement runs inside a transaction on the isolated
test database and is rolled back, and each failure is checked against the
exact constraint that should fire."""

import psycopg
import pytest
from psycopg import errors

pytestmark = pytest.mark.integration

MISSING_USER = "(SELECT MAX(user_id) + 1000 FROM users)"
MISSING_RESTAURANT = "(SELECT MAX(restaurant_id) + 1000 FROM restaurants)"
A_USER = "(SELECT user_id FROM users WHERE username = 'maya.eats')"
A_RESTAURANT = "(SELECT restaurant_id FROM restaurants WHERE name = 'Jade Garden Noodle Bar')"

CASES = [
    # --- CHECK constraints: invalid values ---
    ("rating 0", errors.CheckViolation, "reviews_rating_check",
     f"INSERT INTO reviews (user_id, restaurant_id, rating) VALUES ({A_USER}, {A_RESTAURANT}, 0)"),
    ("rating 6", errors.CheckViolation, "reviews_rating_check",
     f"INSERT INTO reviews (user_id, restaurant_id, rating) VALUES ({A_USER}, {A_RESTAURANT}, 6)"),
    ("price level 5", errors.CheckViolation, "restaurants_price_level_check",
     "INSERT INTO restaurants (name, address, city, state, zip_code, price_level) "
     "VALUES ('Bad Price', '1 Test St', 'Tempe', 'AZ', '85281', 5)"),
    ("price level 0", errors.CheckViolation, "restaurants_price_level_check",
     "INSERT INTO restaurants (name, address, city, state, zip_code, price_level) "
     "VALUES ('Bad Price', '1 Test St', 'Tempe', 'AZ', '85281', 0)"),
    ("negative dish price", errors.CheckViolation, "dishes_price_check",
     f"INSERT INTO dishes (restaurant_id, dish_name, price) VALUES ({A_RESTAURANT}, 'Free Money', -1.00)"),
    ("self-follow", errors.CheckViolation, "chk_no_self_follow",
     f"INSERT INTO follow (follower_id, following_id) VALUES ({A_USER}, {A_USER})"),

    # --- UNIQUE / PRIMARY KEY: duplicate records ---
    ("duplicate username", errors.UniqueViolation, "users_username_key",
     "INSERT INTO users (username, email, password_hash, display_name) "
     "VALUES ('maya.eats', 'new.person@example.com', 'x', 'Copycat')"),
    ("duplicate email", errors.UniqueViolation, "users_email_key",
     "INSERT INTO users (username, email, password_hash, display_name) "
     "SELECT 'brand_new_user', email, 'x', 'Copycat' FROM users WHERE username = 'maya.eats'"),
    ("second review of same restaurant", errors.UniqueViolation, "reviews_user_id_restaurant_id_key",
     "INSERT INTO reviews (user_id, restaurant_id, rating) "
     "SELECT user_id, restaurant_id, 3 FROM reviews ORDER BY review_id LIMIT 1"),
    ("duplicate cuisine name", errors.UniqueViolation, None,  # name differs before/after migration
     "INSERT INTO cuisines SELECT nextval('cuisines_cuisine_id_seq'), 'Thai'"),
    ("duplicate restaurant-cuisine link", errors.UniqueViolation, "restaurant_cuisine_pkey",
     "INSERT INTO restaurant_cuisine (restaurant_id, cuisine_id) "
     "SELECT restaurant_id, cuisine_id FROM restaurant_cuisine LIMIT 1"),
    ("duplicate saved restaurant", errors.UniqueViolation, "saved_restaurant_pkey",
     "INSERT INTO saved_restaurant (user_id, restaurant_id, list_type) "
     "SELECT user_id, restaurant_id, list_type FROM saved_restaurant LIMIT 1"),
    ("duplicate follow", errors.UniqueViolation, "follow_pkey",
     "INSERT INTO follow (follower_id, following_id) SELECT follower_id, following_id FROM follow LIMIT 1"),

    # --- FOREIGN KEY: references to rows that do not exist ---
    ("review by missing user", errors.ForeignKeyViolation, "reviews_user_id_fkey",
     f"INSERT INTO reviews (user_id, restaurant_id, rating) VALUES ({MISSING_USER}, {A_RESTAURANT}, 4)"),
    ("review of missing restaurant", errors.ForeignKeyViolation, "reviews_restaurant_id_fkey",
     f"INSERT INTO reviews (user_id, restaurant_id, rating) VALUES ({A_USER}, {MISSING_RESTAURANT}, 4)"),
    ("dish for missing restaurant", errors.ForeignKeyViolation, "dishes_restaurant_id_fkey",
     f"INSERT INTO dishes (restaurant_id, dish_name, price) VALUES ({MISSING_RESTAURANT}, 'Ghost Taco', 3)"),
    ("link to missing cuisine", errors.ForeignKeyViolation, "fk_cuisine",
     f"INSERT INTO restaurant_cuisine (restaurant_id, cuisine_id) "
     f"VALUES ({A_RESTAURANT}, (SELECT MAX(cuisine_id) + 1000 FROM cuisines))"),
    ("save for missing user", errors.ForeignKeyViolation, "fk_saved_user",
     f"INSERT INTO saved_restaurant (user_id, restaurant_id) VALUES ({MISSING_USER}, {A_RESTAURANT})"),
    ("follow missing user", errors.ForeignKeyViolation, "fk_follow_following",
     f"INSERT INTO follow (follower_id, following_id) VALUES ({A_USER}, {MISSING_USER})"),

    # --- NOT NULL ---
    ("restaurant without name", errors.NotNullViolation, None,
     "INSERT INTO restaurants (name, address, city, state, zip_code) VALUES (NULL, '1 Test St', 'Tempe', 'AZ', '85281')"),
    ("review without rating", errors.NotNullViolation, None,
     f"INSERT INTO reviews (user_id, restaurant_id, rating) VALUES ({A_USER}, {A_RESTAURANT}, NULL)"),
]


@pytest.mark.parametrize("label, error, constraint, statement", CASES, ids=[c[0] for c in CASES])
def test_invalid_insert_is_rejected(conn, label, error, constraint, statement):
    with pytest.raises(error) as exc_info:
        conn.execute(statement)
    if constraint:
        assert exc_info.value.diag.constraint_name == constraint


def test_valid_insert_succeeds_then_is_rolled_back(conn):
    """Control case: a correct review for a pair with no review yet is accepted."""
    conn.execute(
        "INSERT INTO reviews (user_id, restaurant_id, rating, review_text) "
        "VALUES ((SELECT user_id FROM users WHERE username = 'lena_tries_it'), "
        f"{A_RESTAURANT}, 5, 'Constraint test - rolled back')"
    )
    assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 31


def test_rejected_inserts_left_test_data_unchanged(test_db_conninfo):
    with psycopg.connect(test_db_conninfo) as c:
        counts = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ["users", "restaurants", "cuisines", "dishes", "reviews",
                            "restaurant_cuisine", "saved_restaurant", "follow"]}
    assert counts == {"users": 10, "restaurants": 15, "cuisines": 9, "dishes": 30, "reviews": 30,
                      "restaurant_cuisine": 20, "saved_restaurant": 20, "follow": 18}
