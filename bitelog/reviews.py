"""Restaurant review listing."""

from flask import Blueprint, abort, current_app, render_template, url_for

from . import queries
from .restaurants import _search_args

bp = Blueprint("reviews", __name__)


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
