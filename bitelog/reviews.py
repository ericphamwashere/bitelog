"""Restaurant review listing and owner-only review management."""

import psycopg
from psycopg_pool import PoolTimeout
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from . import queries
from .auth import login_required, validate_csrf
from .db import DatabaseUnavailable
from .restaurants import _search_args

bp = Blueprint("reviews", __name__)


def _destination(restaurant_id):
    endpoint = "reviews.index" if request.form.get("view") == "all" else "restaurants.detail"
    return url_for(endpoint, restaurant_id=restaurant_id, _anchor="reviews-h", **_search_args())


@bp.get("/restaurants/<int:restaurant_id>/reviews")
def index(restaurant_id: int):
    db = current_app.extensions["bitelog_db"]
    restaurant = queries.get_restaurant(db, restaurant_id)
    if restaurant is None:
        abort(404)
    return render_template(
        "reviews/index.html",
        r=restaurant,
        reviews=queries.get_all_reviews(db, restaurant_id),
        back_url=url_for("restaurants.detail", restaurant_id=restaurant_id, **_search_args()),
        search_args=_search_args(),
    )


@bp.post("/restaurants/<int:restaurant_id>/reviews")
@login_required
def create(restaurant_id: int):
    validate_csrf()

    rating = request.form.get("rating", type=int)
    user_id = g.user["user_id"]
    description = request.form.get("description", "").strip()
    destination = _destination(restaurant_id)
    if rating not in range(1, 6):
        flash("Choose a rating from 1 to 5 stars.", "review_error")
        return redirect(destination, code=303)

    db = current_app.extensions["bitelog_db"]
    try:
        with db.connection() as conn, conn.transaction():
            conn.execute(
                "INSERT INTO reviews (user_id, restaurant_id, rating, review_text) "
                "VALUES (%s, %s, %s, %s)",
                (user_id, restaurant_id, rating, description or None),
            )
    except psycopg.errors.UniqueViolation:
        flash("You have already reviewed this restaurant.", "review_error")
    except psycopg.errors.ForeignKeyViolation:
        flash("This restaurant is no longer available.", "review_error")
    except (psycopg.Error, PoolTimeout) as exc:
        raise DatabaseUnavailable("Unable to save review") from exc
    else:
        flash("Your review has been added.", "review_success")
    return redirect(destination, code=303)


@bp.post("/restaurants/<int:restaurant_id>/reviews/<int:review_id>/edit")
@login_required
def edit(restaurant_id: int, review_id: int):
    validate_csrf()
    rating = request.form.get("rating", type=int)
    if rating not in range(1, 6):
        flash("Choose a rating from 1 to 5 stars.", "review_error")
        return redirect(_destination(restaurant_id), code=303)
    description = request.form.get("description", "").strip()
    db = current_app.extensions["bitelog_db"]
    try:
        with db.connection() as conn, conn.transaction():
            result = conn.execute(
                "UPDATE reviews SET rating = %s, review_text = %s "
                "WHERE review_id = %s AND restaurant_id = %s AND user_id = %s",
                (rating, description or None, review_id, restaurant_id, g.user["user_id"]),
            )
            if result.rowcount != 1:
                abort(404)
    except (psycopg.Error, PoolTimeout) as exc:
        raise DatabaseUnavailable("Unable to update review") from exc
    flash("Your review has been updated.", "review_success")
    return redirect(_destination(restaurant_id), code=303)


@bp.post("/restaurants/<int:restaurant_id>/reviews/<int:review_id>/delete")
@login_required
def delete(restaurant_id: int, review_id: int):
    validate_csrf()
    db = current_app.extensions["bitelog_db"]
    try:
        with db.connection() as conn, conn.transaction():
            result = conn.execute(
                "DELETE FROM reviews WHERE review_id = %s AND restaurant_id = %s AND user_id = %s",
                (review_id, restaurant_id, g.user["user_id"]),
            )
            if result.rowcount != 1:
                abort(404)
    except (psycopg.Error, PoolTimeout) as exc:
        raise DatabaseUnavailable("Unable to delete review") from exc
    flash("Your review has been deleted.", "review_success")
    return redirect(_destination(restaurant_id), code=303)
