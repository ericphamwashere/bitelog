"""Unit tests: no database needed (uses FakeDatabase)."""

from werkzeug.datastructures import MultiDict

from bitelog import queries
from bitelog.db import conninfo_from_env
from bitelog.filters import initials, money, price_symbols
from tests.conftest import FakeDatabase

SAMPLE = {
    "restaurant_id": 7, "name": "Kiku Ramen House", "address": "1 Mill Ave",
    "city": "Tempe", "state": "AZ", "zip_code": "85281", "phone": "480-555-0103",
    "price_level": 2, "cuisines": ["Japanese"], "avg_rating": 4.5,
    "review_count": 2, "dish_count": 2,
}


# ---- input handling ------------------------------------------------------
def test_filters_trim_and_collapse_whitespace():
    f = queries.SearchFilters.from_args(MultiDict({"q": "  kiku   ramen ", "city": " Tempe "}))
    assert f.q == "kiku ramen" and f.city == "Tempe"
    assert f.active


def test_filters_unknown_sort_falls_back_to_default():
    f = queries.SearchFilters.from_args(MultiDict({"sort": "name; DROP TABLE users"}))
    assert f.sort == queries.DEFAULT_SORT


def test_filters_length_is_capped():
    f = queries.SearchFilters.from_args(MultiDict({"q": "x" * 5000}))
    assert len(f.q) == queries.MAX_QUERY_LENGTH


def test_empty_filters_are_inactive():
    assert not queries.SearchFilters.from_args(MultiDict()).active


def test_like_pattern_escapes_wildcards():
    assert queries.like_pattern("50%_off\\") == "%50\\%\\_off\\\\%"


# ---- SQL parameterization -----------------------------------------------
def test_search_values_are_bound_parameters_not_sql_text():
    db = FakeDatabase()
    evil = "'; DROP TABLE restaurants; --"
    queries.search_restaurants(db, queries.SearchFilters(q=evil, city=evil, cuisine=evil))
    text, params = db.calls[-1]
    assert evil not in text                       # never formatted into SQL
    assert "DROP TABLE" not in text
    assert params["q"] == evil and params["city"] == evil and params["cuisine"] == evil
    assert "%(q)s" in text and "%(city)s" in text and "%(cuisine)s" in text


def test_queries_use_corrected_cuisine_column():
    db = FakeDatabase()
    queries.search_restaurants(db, queries.SearchFilters(cuisine="Thai"))
    queries.list_cuisines(db)
    queries.get_restaurant(db, 1)
    for text, _ in db.calls:
        assert "cuisne_name" not in text
    assert all("cuisine_name" in text for text, _ in db.calls)


def test_detail_queries_bind_restaurant_id():
    db = FakeDatabase()
    queries.get_restaurant(db, 42)
    queries.get_dishes(db, 42)
    queries.get_recent_reviews(db, 42)
    assert all(params["id"] == 42 for _, params in db.calls)


# ---- configuration ------------------------------------------------------
def test_conninfo_reads_environment_and_allows_empty_password():
    info = conninfo_from_env({"BITELOG_DB_NAME": "bitelog_dev", "BITELOG_DB_USER": "alice"})
    assert "dbname=bitelog_dev" in info and "user=alice" in info
    assert "password" not in info


def test_database_url_takes_priority():
    assert conninfo_from_env({"DATABASE_URL": "postgresql://u@h/db", "BITELOG_DB_NAME": "x"}) == "postgresql://u@h/db"


def test_connection_helper_borrows_from_pool():
    from bitelog.db import Database
    db = Database("dbname=unused")
    sentinel = object()
    db._pool.connection = lambda timeout: sentinel
    assert db.connection() is sentinel


# ---- template helpers ---------------------------------------------------
def test_template_helpers():
    assert price_symbols(3) == "$$$" and price_symbols(None) == ""
    assert money(9) == "$9.00"
    assert initials("Ember & Oak Kitchen") == "EO"


# ---- routes with a fake database ---------------------------------------
def test_listing_renders_restaurant_cards(make_client):
    client = make_client(FakeDatabase(rows={"FROM restaurants r": [SAMPLE]}))
    html = client.get("/restaurants").get_data(as_text=True)
    assert "Kiku Ramen House" in html and "1 Mill Ave" in html and "Japanese" in html


def test_home_redirects_to_restaurants(make_client):
    resp = make_client(FakeDatabase()).get("/")
    assert resp.status_code == 302 and resp.headers["Location"].endswith("/restaurants")


def test_empty_state_message(make_client):
    html = make_client(FakeDatabase()).get("/restaurants?q=nothing").get_data(as_text=True)
    assert "No restaurants match your search" in html
    assert "Show all restaurants" in html


def test_database_error_shows_friendly_page_without_internals(make_client):
    resp = make_client(FakeDatabase(fail=True)).get("/restaurants")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 503
    assert "We can't load restaurants right now" in html
    assert "connection refused" not in html and "Traceback" not in html


def test_health_reports_database_down(make_client):
    resp = make_client(FakeDatabase(fail=True)).get("/health")
    assert resp.status_code == 503 and resp.get_json()["database"] == "unavailable"


def test_health_reports_outdated_schema(make_client):
    resp = make_client(FakeDatabase(schema_current=False)).get("/health")
    assert resp.status_code == 503 and "outdated" in resp.get_json()["schema"]


def test_unknown_restaurant_is_404(make_client):
    assert make_client(FakeDatabase()).get("/restaurants/999").status_code == 404


def test_non_numeric_restaurant_id_is_404(make_client):
    assert make_client(FakeDatabase()).get("/restaurants/abc").status_code == 404


def test_header_keeps_restaurants_link(make_client):
    html = make_client(FakeDatabase()).get("/restaurants").get_data(as_text=True)
    nav = html.split('<nav class="site-nav"')[1].split("</nav>")[0]
    assert 'href="/restaurants"' in nav and 'aria-current="page"' in nav
