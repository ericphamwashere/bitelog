"""Read-only SQL for Restaurant Search & View (owner: Eric Pham).

All user-supplied values are passed as bound parameters. The only piece of
SQL text that varies is the ORDER BY clause, chosen from a fixed whitelist.
Requires migration 001 (cuisines.cuisine_name).
"""

from __future__ import annotations

from dataclasses import dataclass

from psycopg import sql

from .db import Database

MAX_QUERY_LENGTH = 100

SORT_OPTIONS = {
    "name": ("Name (A–Z)", sql.SQL("r.name ASC")),
    "rating": ("Highest rated", sql.SQL("rv.avg_rating DESC NULLS LAST, rv.review_count DESC, r.name ASC")),
    "price_low": ("Price (low to high)", sql.SQL("r.price_level ASC NULLS LAST, r.name ASC")),
    "price_high": ("Price (high to low)", sql.SQL("r.price_level DESC NULLS LAST, r.name ASC")),
}
DEFAULT_SORT = "name"


@dataclass(frozen=True)
class SearchFilters:
    q: str = ""
    city: str = ""
    cuisine: str = ""
    sort: str = DEFAULT_SORT

    @classmethod
    def from_args(cls, args) -> "SearchFilters":
        """Normalise query-string input. Anything unexpected falls back to a
        safe default instead of raising."""
        def clean(name: str) -> str:
            value = args.get(name, "") or ""
            return " ".join(value.split())[:MAX_QUERY_LENGTH]

        sort = clean("sort")
        return cls(
            q=clean("q"),
            city=clean("city"),
            cuisine=clean("cuisine"),
            sort=sort if sort in SORT_OPTIONS else DEFAULT_SORT,
        )

    @property
    def active(self) -> bool:
        return bool(self.q or self.city or self.cuisine)


def like_pattern(text: str) -> str:
    """Turn user text into a 'contains' pattern for ILIKE, escaping the LIKE
    wildcards so a search for '50%' or 'a_b' matches literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_cities(db: Database) -> list[str]:
    rows = db.fetch_all("SELECT DISTINCT city FROM restaurants ORDER BY city")
    return [r["city"] for r in rows]


def list_cuisines(db: Database) -> list[str]:
    """Cuisines that are linked to at least one restaurant."""
    query = """
        SELECT DISTINCT c.cuisine_name AS cuisine
        FROM cuisines c
        JOIN restaurant_cuisine rc ON rc.cuisine_id = c.cuisine_id
        ORDER BY 1
    """
    return [r["cuisine"] for r in db.fetch_all(query)]


def search_restaurants(db: Database, filters: SearchFilters) -> list[dict]:
    """Restaurants matching every active filter, with their cuisines and a
    rating summary. Filters are combined with AND."""
    order_by = SORT_OPTIONS.get(filters.sort, SORT_OPTIONS[DEFAULT_SORT])[1]
    query = sql.SQL(
        """
        SELECT r.restaurant_id, r.name, r.address, r.city, r.state, r.zip_code,
               r.phone, r.price_level,
               COALESCE(cu.cuisines, ARRAY[]::varchar[]) AS cuisines,
               rv.avg_rating, COALESCE(rv.review_count, 0) AS review_count,
               COALESCE(dc.dish_count, 0) AS dish_count
        FROM restaurants r
        LEFT JOIN LATERAL (
            SELECT array_agg(c.cuisine_name ORDER BY c.cuisine_name) AS cuisines
            FROM restaurant_cuisine rc
            JOIN cuisines c ON c.cuisine_id = rc.cuisine_id
            WHERE rc.restaurant_id = r.restaurant_id
        ) cu ON TRUE
        LEFT JOIN (
            SELECT restaurant_id, ROUND(AVG(rating), 1) AS avg_rating,
                   COUNT(*) AS review_count
            FROM reviews GROUP BY restaurant_id
        ) rv ON rv.restaurant_id = r.restaurant_id
        LEFT JOIN (
            SELECT restaurant_id, COUNT(*) AS dish_count
            FROM dishes GROUP BY restaurant_id
        ) dc ON dc.restaurant_id = r.restaurant_id
        WHERE (%(q)s = '' OR r.name ILIKE %(pattern)s ESCAPE '\\')
          AND (%(city)s = '' OR LOWER(r.city) = LOWER(%(city)s))
          AND (%(cuisine)s = '' OR EXISTS (
                SELECT 1
                FROM restaurant_cuisine rc2
                JOIN cuisines c2 ON c2.cuisine_id = rc2.cuisine_id
                WHERE rc2.restaurant_id = r.restaurant_id
                  AND LOWER(c2.cuisine_name) = LOWER(%(cuisine)s)))
        ORDER BY {order_by}
        """
    ).format(order_by=order_by)
    params = {
        "q": filters.q,
        "pattern": like_pattern(filters.q),
        "city": filters.city,
        "cuisine": filters.cuisine,
    }
    return db.fetch_all(query, params)


def get_restaurant(db: Database, restaurant_id: int) -> dict | None:
    query = """
        SELECT r.restaurant_id, r.name, r.address, r.city, r.state, r.zip_code,
               r.phone, r.price_level,
               COALESCE((
                   SELECT array_agg(c.cuisine_name ORDER BY c.cuisine_name)
                   FROM restaurant_cuisine rc
                   JOIN cuisines c ON c.cuisine_id = rc.cuisine_id
                   WHERE rc.restaurant_id = r.restaurant_id
               ), ARRAY[]::varchar[]) AS cuisines,
               (SELECT ROUND(AVG(rating), 1) FROM reviews WHERE restaurant_id = r.restaurant_id) AS avg_rating,
               (SELECT COUNT(*) FROM reviews WHERE restaurant_id = r.restaurant_id) AS review_count,
               (SELECT COUNT(*) FROM saved_restaurant WHERE restaurant_id = r.restaurant_id) AS saved_count
        FROM restaurants r
        WHERE r.restaurant_id = %(id)s
    """
    return db.fetch_one(query, {"id": restaurant_id})


def get_dishes(db: Database, restaurant_id: int) -> list[dict]:
    return db.fetch_all(
        """
        SELECT dish_id, dish_name, description, price
        FROM dishes
        WHERE restaurant_id = %(id)s
        ORDER BY price NULLS LAST, dish_name
        """,
        {"id": restaurant_id},
    )


def get_rating_breakdown(db: Database, restaurant_id: int) -> dict[int, int]:
    """Number of reviews for each star value 1-5 (zeros included)."""
    rows = db.fetch_all(
        """
        SELECT s.stars, COUNT(rv.review_id) AS total
        FROM generate_series(1, 5) AS s(stars)
        LEFT JOIN reviews rv
               ON rv.rating = s.stars AND rv.restaurant_id = %(id)s
        GROUP BY s.stars
        ORDER BY s.stars DESC
        """,
        {"id": restaurant_id},
    )
    return {r["stars"]: r["total"] for r in rows}


def get_recent_reviews(db: Database, restaurant_id: int, limit: int = 5) -> list[dict]:
    return db.fetch_all(
        """
        SELECT rv.review_id, rv.user_id, rv.rating, rv.review_text, rv.visit_date, rv.created_at,
               u.display_name, u.username
        FROM reviews rv
        JOIN users u ON u.user_id = rv.user_id
        WHERE rv.restaurant_id = %(id)s
        ORDER BY rv.created_at DESC, rv.review_id DESC
        LIMIT %(limit)s
        """,
        {"id": restaurant_id, "limit": limit},
    )


def get_all_reviews(db: Database, restaurant_id: int) -> list[dict]:
    """Return every review for one restaurant, newest first."""
    return db.fetch_all(
        """
        SELECT rv.review_id, rv.user_id, rv.rating, rv.review_text, rv.visit_date, rv.created_at,
               u.display_name, u.username
        FROM reviews rv
        JOIN users u ON u.user_id = rv.user_id
        WHERE rv.restaurant_id = %(id)s
        ORDER BY rv.created_at DESC, rv.review_id DESC
        """,
        {"id": restaurant_id},
    )
