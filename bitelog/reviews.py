"""Restaurant review listing and creation."""

import secrets

import psycopg
from psycopg_pool import PoolTimeout
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for

from . import queries
from .db import DatabaseUnavailable
from .restaurants import _search_args

bp = Blueprint("reviews", __name__)


def review_form_context(db):
    """Provide the review form's users and session-bound CSRF token."""
    if "review_csrf_token" not in session:
        session["review_csrf_token"] = secrets.token_urlsafe(32)
    return {
        "review_users": db.fetch_all(
            "SELECT user_id, display_name, username FROM users ORDER BY display_name, username"
        ),
        "review_csrf_token": session["review_csrf_token"],
        "selected_review_user": session.get("review_user_id"),
    }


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
    )


@bp.post("/restaurants/<int:restaurant_id>/reviews")
def create(restaurant_id: int):
    token = request.form.get("csrf_token", "")
    expected = session.get("review_csrf_token", "")
    if not expected or not secrets.compare_digest(expected.encode(), token.encode()):
        abort(400)

    rating = request.form.get("rating", type=int)
    user_id = request.form.get("user_id", type=int)
    description = request.form.get("description", "").strip()
    destination = url_for("restaurants.detail", restaurant_id=restaurant_id,
                          _anchor="reviews-h", **_search_args())
    if not user_id or not 0 < user_id <= 2147483647 or rating not in range(1, 6):
        flash("Choose a user and a rating from 1 to 5 stars.", "review_error")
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
        flash("This user has already reviewed this restaurant.", "review_error")
    except psycopg.errors.ForeignKeyViolation:
        flash("The selected user or restaurant is no longer available.", "review_error")
    except (psycopg.Error, PoolTimeout) as exc:
        raise DatabaseUnavailable("Unable to save review") from exc
    else:
        session["review_user_id"] = user_id
        flash("Your review has been added.", "review_success")
    return redirect(destination, code=303)
