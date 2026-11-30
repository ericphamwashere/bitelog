import psycopg
from psycopg_pool import PoolTimeout
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from . import queries
from .auth import login_required, validate_csrf
from .db import DatabaseUnavailable
from .restaurants import _search_args

bp = Blueprint("reviews", __name__)

# Matches the textarea's maxlength in the review forms.
MAX_REVIEW_LENGTH = 5000


def _read_description():
    """Return (description or None, error message or None)."""
    text = request.form.get("description", "")
    if "\x00" in text:  # PostgreSQL text cannot hold it
        return None, "Your description contains a character that can't be saved."
    text = text.strip()
    # Browsers count a line break as one character but submit it as CR LF.
    if len(text.replace("\r\n", "\n")) > MAX_REVIEW_LENGTH:
        return None, f"Descriptions can be at most {MAX_REVIEW_LENGTH:,} characters."
    return text or None, None


def _destination(restaurant_id):
    endpoint = "reviews.index" if request.form.get("view") == "all" else "restaurants.detail"
    return url_for(endpoint, restaurant_id=restaurant_id, _anchor="reviews-h", **_search_args())


@bp.get("/restaurants/<int:restaurant_id>/reviews")
def index(restaurant_id: int):
    db = current_app.extensions["bitelog_db"]
    restaurant = queries.get_restaurant(db, restaurant_id)
    if restaurant is None:
        abort(404)
    search_args = _search_args()
    return render_template(
        "reviews/index.html",
        r=restaurant,
        reviews=queries.get_all_reviews(db, restaurant_id),
        back_url=url_for("restaurants.detail", restaurant_id=restaurant_id, **search_args),
        search_args=search_args,
    )


@bp.post("/restaurants/<int:restaurant_id>/reviews")
@login_required
def create(restaurant_id: int):
    validate_csrf()

    rating = request.form.get("rating", type=int)
    description, description_error = _read_description()
    destination = _destination(restaurant_id)
    if rating not in range(1, 6):
        flash("Choose a rating from 1 to 5 stars.", "review_error")
        return redirect(destination, code=303)
    if description_error:
        flash(description_error, "review_error")
        return redirect(destination, code=303)

    db = current_app.extensions["bitelog_db"]
    try:
        with db.connection() as conn, conn.transaction():
            conn.execute(
                "INSERT INTO reviews (user_id, restaurant_id, rating, review_text) "
                "VALUES (%s, %s, %s, %s)",
                (g.user["user_id"], restaurant_id, rating, description),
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
    description, description_error = _read_description()
    if description_error:
        flash(description_error, "review_error")
        return redirect(_destination(restaurant_id), code=303)
    db = current_app.extensions["bitelog_db"]
    try:
        with db.connection() as conn, conn.transaction():
            result = conn.execute(
                "UPDATE reviews SET rating = %s, review_text = %s "
                "WHERE review_id = %s AND restaurant_id = %s AND user_id = %s",
                (rating, description, review_id, restaurant_id, g.user["user_id"]),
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
