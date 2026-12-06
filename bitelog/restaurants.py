"""Restaurant Search & View routes (owner: Eric Pham). Read-only."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for, g

from . import queries
from .db import Database

bp = Blueprint("restaurants", __name__)


def _db() -> Database:
    return current_app.extensions["bitelog_db"]


@bp.get("/")
def home():
    return redirect(url_for("restaurants.index"))


@bp.get("/restaurants")
def index():
    db = _db()
    filters = queries.SearchFilters.from_args(request.args)
    results = queries.search_restaurants(db, filters)
    return render_template(
        "restaurants/index.html",
        filters=filters,
        results=results,
        cities=queries.list_cities(db),
        cuisines=queries.list_cuisines(db),
        sort_options={k: v[0] for k, v in queries.SORT_OPTIONS.items()},
        default_sort=queries.DEFAULT_SORT,
        search_args=_search_args(),
    )


def _search_args() -> dict:
    return {k: v for k, v in request.args.items() if k in ("q", "city", "cuisine", "sort") and v}


@bp.get("/restaurants/<int:restaurant_id>")
def detail(restaurant_id: int):
    db = _db()
    restaurant = queries.get_restaurant(db, restaurant_id)
    if restaurant is None:
        abort(404)

    saved_lists = []
    if getattr(g, "user", None):
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT list_type
                    FROM saved_restaurant
                    WHERE user_id = %s AND restaurant_id = %s
                    ORDER BY list_type
                    """,
                    (g.user["user_id"], restaurant_id),
                )
                saved_lists = [row["list_type"] for row in cur.fetchall()]

    # Keep the visitor's search so "Back to results" returns to the same list.
    back_args = _search_args()
    return render_template(
        "restaurants/detail.html",
        r=restaurant,
        restaurant=restaurant,
        dishes=queries.get_dishes(db, restaurant_id),
        breakdown=queries.get_rating_breakdown(db, restaurant_id),
        reviews=queries.get_recent_reviews(db, restaurant_id),
        list_types=["favorites", "want_to_try"],
        saved_lists=saved_lists,
        back_url=url_for("restaurants.index", **back_args),
        reviews_url=url_for("reviews.index", restaurant_id=restaurant_id, **back_args),
        add_review_url=url_for("reviews.create", restaurant_id=restaurant_id, **back_args),
        search_args=back_args,
    )
