"""Navigation and restaurant-specific review listing."""

import psycopg
import pytest
from flask import url_for

from tests.conftest import FakeDatabase
from tests.test_unit import SAMPLE


def test_detail_links_to_all_reviews_and_preserves_search(make_client):
    client = make_client(FakeDatabase(rows={"FROM restaurants r": [SAMPLE]}))
    with client:
        response = client.get("/restaurants/7?q=kiku&city=Tempe&cuisine=Japanese&sort=rating")
        target = url_for("reviews.index", restaurant_id=7, q="kiku", city="Tempe",
                         cuisine="Japanese", sort="rating")
        html = response.get_data(as_text=True)
        assert 'href="' + target.replace("&", "&amp;") + '"' in html
        assert "View all reviews (2)" in html


def test_all_reviews_renders_content_safely_and_keeps_back_link(make_client):
    review = {"rating": 4, "review_text": "<script>alert(1)</script>",
              "visit_date": None, "display_name": "Andy", "username": "andy"}
    client = make_client(FakeDatabase(rows={
        "FROM restaurants r": [SAMPLE], "FROM reviews rv": [review],
    }))
    response = client.get("/restaurants/7/reviews?q=kiku&city=Tempe&sort=rating")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "All reviews for Kiku Ramen House" in html
    assert "@andy" in html and 'aria-label="4 out of 5 stars"' in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
    assert 'href="/restaurants/7?q=kiku&amp;city=Tempe&amp;sort=rating"' in html


def test_empty_reviews_page_and_button(make_client):
    restaurant = {**SAMPLE, "review_count": 0, "avg_rating": None}
    client = make_client(FakeDatabase(rows={"FROM restaurants r": [restaurant]}))
    assert "View all reviews (0)" in client.get("/restaurants/7").get_data(as_text=True)
    response = client.get("/restaurants/7/reviews")
    assert response.status_code == 200
    assert "Nobody has reviewed Kiku Ramen House yet." in response.get_data(as_text=True)


def test_missing_restaurant_reviews_return_404(make_client):
    assert make_client(FakeDatabase()).get("/restaurants/999/reviews").status_code == 404


def test_reviews_database_outage_returns_friendly_error(make_client):
    response = make_client(FakeDatabase(fail=True)).get("/restaurants/7/reviews")
    assert response.status_code == 503
    assert "Traceback" not in response.get_data(as_text=True)


@pytest.mark.integration
def test_all_reviews_exceed_preview_and_exclude_other_restaurants(client, test_db_conninfo):
    review_ids = []
    with psycopg.connect(test_db_conninfo) as conn:
        rid = conn.execute(
            "SELECT restaurant_id FROM restaurants WHERE name = %s",
            ("Jade Garden Noodle Bar",),
        ).fetchone()[0]
        users = conn.execute("SELECT user_id FROM users ORDER BY user_id LIMIT 6").fetchall()
        for i, (uid,) in enumerate(users):
            review_ids.append(conn.execute(
                "INSERT INTO reviews (user_id, restaurant_id, rating, review_text, created_at) "
                "VALUES (%s, %s, 4, %s, %s) RETURNING review_id",
                (uid, rid, f"Review listing marker {i}", "2026-01-01 12:00:00"),
            ).fetchone()[0])
    try:
        detail = client.get(f"/restaurants/{rid}").get_data(as_text=True)
        response = client.get(f"/restaurants/{rid}/reviews")
        html = response.get_data(as_text=True)
        assert response.status_code == 200
        assert detail.count('class="review"') == 5
        assert "Review listing marker 0" not in detail
        assert html.count('class="review"') == 6
        positions = [html.index(f"Review listing marker {i}") for i in reversed(range(6))]
        assert positions == sorted(positions)
        other_id = client.get("/restaurants/1/reviews").get_data(as_text=True)
        assert "Review listing marker" not in other_id
    finally:
        with psycopg.connect(test_db_conninfo) as conn:
            conn.execute("DELETE FROM reviews WHERE review_id = ANY(%s)", (review_ids,))
