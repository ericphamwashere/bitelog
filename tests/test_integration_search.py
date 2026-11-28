"""Integration tests for Restaurant Search & View against a real, isolated
PostgreSQL database (bitelog_test) built from the Phase 03 SQL files."""

import re

import psycopg
import pytest

from bitelog import create_app, queries
from bitelog.db import Database

pytestmark = pytest.mark.integration


def names(html: str) -> list[str]:
    return [n.replace("&amp;", "&") for n in re.findall(r'class="card-title">([^<]*)<', html)]


def get_names(client, url):
    resp = client.get(url)
    assert resp.status_code == 200
    return names(resp.get_data(as_text=True))


# ---- connection ---------------------------------------------------------
def test_database_connection(real_db):
    assert real_db.ping()


def test_health_endpoint(client):
    assert client.get("/health").get_json() == {"status": "ok", "database": "connected", "schema": "current"}


# ---- listing ------------------------------------------------------------
def test_listing_shows_all_15_restaurants_sorted_by_name(client):
    result = get_names(client, "/restaurants")
    assert len(result) == 15
    assert result == sorted(result)


def test_listing_includes_cuisines_from_junction_table(real_db):
    rows = {r["name"]: r for r in queries.search_restaurants(real_db, queries.SearchFilters())}
    assert rows["Saguaro Slice Pizzeria"]["cuisines"] == ["Italian", "Pizza"]
    assert rows["Jade Garden Noodle Bar"]["review_count"] == 0
    assert rows["Jade Garden Noodle Bar"]["avg_rating"] is None


# ---- name search --------------------------------------------------------
@pytest.mark.parametrize("term, expected", [
    ("Kiku Ramen House", ["Kiku Ramen House"]),
    ("Pho Camelback", ["Pho Camelback"]),
    ("Sonoran Sun Taqueria", ["Sonoran Sun Taqueria"]),
])
def test_search_full_name(client, term, expected):
    assert get_names(client, f"/restaurants?q={term}") == expected


@pytest.mark.parametrize("term", ["kiku", "RAMEN", "  kIkU  ", "amen hou"])
def test_search_partial_and_case_insensitive(client, term):
    assert get_names(client, f"/restaurants?q={term}") == ["Kiku Ramen House"]


def test_search_partial_matches_many(client):
    assert set(get_names(client, "/restaurants?q=kitchen")) == {"Bangkok Basil Kitchen", "Ember & Oak Kitchen"}


def test_search_no_matches_shows_empty_state(client):
    html = client.get("/restaurants?q=Burger Palace").get_data(as_text=True)
    assert names(html) == []
    assert "No restaurants match your search" in html


# ---- filters ------------------------------------------------------------
@pytest.mark.parametrize("city, count", [("Tempe", 6), ("Phoenix", 8), ("Mesa", 1), ("tempe", 6)])
def test_city_filter(client, city, count):
    assert len(get_names(client, f"/restaurants?city={city}")) == count


@pytest.mark.parametrize("cuisine, expected", [
    ("Thai", {"Bangkok Basil Kitchen", "Lotus & Lime"}),
    ("Japanese", {"Kiku Ramen House", "Sakura Roll Bar"}),
    ("Chinese", {"Golden Lantern Dumpling Co.", "Jade Garden Noodle Bar"}),
])
def test_cuisine_filter(client, cuisine, expected):
    assert set(get_names(client, f"/restaurants?cuisine={cuisine}")) == expected


def test_city_and_cuisine_combined(client):
    assert get_names(client, "/restaurants?city=Tempe&cuisine=Japanese") == ["Kiku Ramen House"]
    assert get_names(client, "/restaurants?city=Mesa&cuisine=Thai") == []


def test_search_city_and_cuisine_combined(client):
    assert get_names(client, "/restaurants?q=lime&city=Phoenix&cuisine=Vietnamese") == ["Lotus & Lime"]
    assert get_names(client, "/restaurants?q=lime&city=Tempe") == []


def test_dropdowns_list_real_cities_and_cuisines(real_db):
    assert queries.list_cities(real_db) == ["Mesa", "Phoenix", "Tempe"]
    assert len(queries.list_cuisines(real_db)) == 9


def test_sort_by_rating_puts_unreviewed_last(client):
    result = get_names(client, "/restaurants?sort=rating")
    assert result[0] == "Sonoran Sun Taqueria"
    assert result[-1] == "Jade Garden Noodle Bar"


# ---- invalid input & injection -------------------------------------------
@pytest.mark.parametrize("url", [
    "/restaurants?city=Atlantis",
    "/restaurants?cuisine=Martian",
    "/restaurants?q=%25",            # a literal % sign
    "/restaurants?q=_",              # a literal underscore
    "/restaurants?q=' OR '1'='1",
])
def test_invalid_or_tricky_inputs_return_no_rows_not_errors(client, url):
    assert get_names(client, url) == []


def test_unknown_sort_falls_back_to_name(client):
    assert len(get_names(client, "/restaurants?sort=bogus")) == 15


def test_sql_injection_attempt_is_harmless(client, test_db_conninfo):
    evil = "x'; DROP TABLE restaurants; --"
    resp = client.get("/restaurants", query_string={"q": evil, "city": evil, "cuisine": evil})
    assert resp.status_code == 200
    with psycopg.connect(test_db_conninfo) as conn:
        assert conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] == 15


# ---- detail page --------------------------------------------------------
def _id_of(conn_info, name):
    with psycopg.connect(conn_info) as conn:
        return conn.execute("SELECT restaurant_id FROM restaurants WHERE name = %s", (name,)).fetchone()[0]


def test_detail_page_shows_dishes_and_reviews(client, test_db_conninfo):
    rid = _id_of(test_db_conninfo, "Kiku Ramen House")
    html = client.get(f"/restaurants/{rid}?q=kiku").get_data(as_text=True)
    assert "Kiku Ramen House" in html and "Menu highlights" in html
    assert "Recent reviews" in html and "Rating breakdown" in html
    assert 'href="/restaurants?q=kiku"' in html          # back link keeps the search


def test_detail_page_with_no_reviews(client, test_db_conninfo):
    rid = _id_of(test_db_conninfo, "Jade Garden Noodle Bar")
    html = client.get(f"/restaurants/{rid}").get_data(as_text=True)
    assert "Nobody has reviewed Jade Garden Noodle Bar yet." in html


def test_missing_restaurant_404(client):
    assert client.get("/restaurants/999999").status_code == 404


# ---- connection failure --------------------------------------------------
def test_unreachable_database_shows_friendly_error():
    db = Database("host=127.0.0.1 port=1 dbname=nope user=nobody connect_timeout=1", timeout=1.5)
    db.open()
    try:
        client = create_app(db=db, config={"TESTING": True}).test_client()
        resp = client.get("/restaurants")
        assert resp.status_code == 503
        body = resp.get_data(as_text=True)
        assert "We can't load restaurants right now" in body
        assert "port=1" not in body and "nobody" not in body
    finally:
        db.close()
