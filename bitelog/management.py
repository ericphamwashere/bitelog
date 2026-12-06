"""Restaurant, dish, and cuisine assignment management."""

from contextlib import contextmanager
from decimal import Decimal
import re

import psycopg
from psycopg_pool import PoolTimeout
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from .auth import login_required, validate_csrf
from .db import DatabaseUnavailable

bp = Blueprint("management", __name__, url_prefix="/manage")


def _db():
    return current_app.extensions["bitelog_db"]


@bp.before_request
@login_required
def require_admin():
    if g.user["role"] != "admin":
        abort(403)
    if request.method == "POST":
        validate_csrf()


@contextmanager
def _write():
    try:
        with _db().connection() as conn, conn.transaction():
            yield conn
    except psycopg.IntegrityError as exc:
        raise ValueError("The record or its associations changed. Please check your selections.") from exc
    except (psycopg.Error, PoolTimeout) as exc:
        current_app.logger.exception("Management database write failed")
        raise DatabaseUnavailable("Unable to save management changes") from exc


def _existing(row):
    if row is None:
        abort(404)
    return row


def _restaurant(restaurant_id):
    return _existing(_db().fetch_one(
        "SELECT * FROM restaurants WHERE restaurant_id = %s", (restaurant_id,),
    ))


def _detail_url(restaurant_id):
    return url_for("management.detail", restaurant_id=restaurant_id)


def _field(values, name, label, limit=None, required=False):
    value= values.get(name, "").strip()
    if (required and not value) or "\x00" in value or (limit and len(value) > limit):
        raise ValueError(f"Enter a valid {label}.")
    return value or None


@bp.get("/")
def index():
    restaurants = _db().fetch_all(
        "SELECT restaurant_id, name, city FROM restaurants ORDER BY name, restaurant_id"
    )
    return render_template("management/index.html", restaurants=restaurants)


@bp.get("/<int:restaurant_id>")
def detail(restaurant_id):
    restaurant = _restaurant(restaurant_id)
    dishes = _db().fetch_all(
        "SELECT * FROM dishes WHERE restaurant_id = %s ORDER BY dish_name, dish_id",
        (restaurant_id,),
    )
    return render_template("management/detail.html", restaurant=restaurant, dishes=dishes)


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:restaurant_id>/edit", methods=["GET", "POST"])
def restaurant_form(restaurant_id=None):
    values = _restaurant(restaurant_id) if restaurant_id is not None else {}
    cuisines = _db().fetch_all("SELECT cuisine_id, cuisine_name FROM cuisines ORDER BY cuisine_name")
    cuisine_options = {str(row["cuisine_id"]): row["cuisine_id"] for row in cuisines}
    selected =set()
    if restaurant_id is not None and request.method == "GET":
        cuisine_links = _db().fetch_all(
            "SELECT cuisine_id FROM restaurant_cuisine WHERE restaurant_id = %s",
            (restaurant_id,),
        )
        selected = {str(link["cuisine_id"]) for link in cuisine_links}

    error = None
    if request.method == "POST":
        values = request.form
        selected = set(values.getlist("cuisines"))
        try:
            fields = _restaurant_fields(values)
            if not selected <= cuisine_options.keys():
                raise ValueError("Select cuisines from the available list.")
            cuisine_ids = sorted(cuisine_options[cuisine] for cuisine in selected)
            saved_restaurant_id = _save_restaurant(restaurant_id, fields, cuisine_ids)
        except ValueError as exc:
            error = str(exc)
        else:
            flash("Restaurant added." if restaurant_id is None else "Restaurant updated.", "management_success")
            return redirect(_detail_url(saved_restaurant_id), code=303)
    return render_template("management/restaurant_form.html", values=values, cuisines=cuisines,
                           selected=selected, restaurant_id=restaurant_id, error=error), 422 if error else 200


def _save_restaurant(restaurant_id, fields, cuisine_ids):
    #save restaurants and their cuisine
    with _write() as conn:
        if restaurant_id is None:
            row = conn.execute(
                "INSERT INTO restaurants (name, address, city, state, zip_code, phone, price_level) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING restaurant_id",
                fields,
            ).fetchone()
        else:
            row = conn.execute(
                "UPDATE restaurants SET name=%s, address=%s, city=%s, state=%s, "
                "zip_code=%s, phone=%s, price_level=%s WHERE restaurant_id=%s RETURNING restaurant_id",
                (*fields, restaurant_id),
            ).fetchone()
        saved_restaurant_id =_existing(row)["restaurant_id"]

        # Remove unchecked cuisines and add checked ones that aren't linked yet.
        conn.execute(
            "DELETE FROM restaurant_cuisine WHERE restaurant_id = %s AND NOT (cuisine_id = ANY(%s))",
            (saved_restaurant_id, cuisine_ids),
            
        )
        for cuisine_id in cuisine_ids:
            conn.execute(
                "INSERT INTO restaurant_cuisine (restaurant_id, cuisine_id) VALUES (%s, %s) "
                "ON CONFLICT DO NOTHING",
                (saved_restaurant_id, cuisine_id),
            )
    return saved_restaurant_id


def _restaurant_fields(values):
    state = _field(values, "state", "state", 2, required=True)
    if not re.fullmatch(r"[A-Za-z]{2}", state):
        raise ValueError("Enter a two-letter state abbreviation.")
    level= values.get("price_level", "")
    if level not in ("", "1", "2", "3", "4"):
        raise ValueError("Select a price level from 1 to 4.")
    return (
        _field(values, "name", "restaurant name", 100, required=True),
        _field(values, "address", "address", 150, required=True),
        _field(values, "city", "city", 50, required=True),
        state.upper(),
        _field(values, "zip_code", "ZIP code", 10, required=True),
        _field(values, "phone", "phone number", 20),
        int(level) if level else None,
    )


def _dish(restaurant_id, dish_id):
    #ensure dish belongs to correct restaurant!
        return _existing(_db().fetch_one(
        "SELECT * FROM dishes WHERE restaurant_id = %s AND dish_id = %s",
        (restaurant_id, dish_id),
    ))


@bp.route("/<int:restaurant_id>/dishes/new", methods=["GET", "POST"])
@bp.route("/<int:restaurant_id>/dishes/<int:dish_id>/edit", methods=["GET", "POST"])
def dish_form(restaurant_id, dish_id=None):
    restaurant = _restaurant(restaurant_id)
    values = _dish(restaurant_id, dish_id) if dish_id is not None else {}
    error = None
    if request.method == "POST":
        values = request.form
        try:
            name = _field(values, "dish_name", "dish name", 100, required=True)
            description = _field(values, "description", "description")
            price = values.get("price", "").strip()
            if price and not re.fullmatch(r"(?:[0-9]{1,4}(?:\.[0-9]{0,2})?|\.[0-9]{1,2})", price):
                raise ValueError("Enter a price from 0 to 9999.99 with at most two decimal places.")
            fields = (name, description, Decimal(price) if price else None)
            with _write() as conn:
                if dish_id is None:
                    conn.execute(
                        "INSERT INTO dishes (dish_name, description, price, restaurant_id) VALUES (%s, %s, %s, %s)",
                        (*fields, restaurant_id),
                    )
                else:
                    _existing(conn.execute(
                        "UPDATE dishes SET dish_name=%s, description=%s, price=%s "
                        "WHERE restaurant_id=%s AND dish_id=%s RETURNING dish_id",
                        (*fields, restaurant_id, dish_id),
                    ).fetchone())
        except ValueError as exc:
            error = str(exc)
        else:
            flash("Dish added." if dish_id is None else "Dish updated.", "management_success")
            return redirect(_detail_url(restaurant_id), code=303)
    return render_template("management/dish_form.html", restaurant=restaurant, dish_id=dish_id,
                           values=values, error=error), 422 if error else 200


@bp.route("/<int:restaurant_id>/delete", methods=["GET", "POST"])
@bp.route("/<int:restaurant_id>/dishes/<int:dish_id>/delete", methods=["GET", "POST"])
def delete(restaurant_id, dish_id=None):
    restaurant = _restaurant(restaurant_id)
    dish = _dish(restaurant_id, dish_id) if dish_id is not None else None
    error = None
    if request.method == "POST":
        try:
            with _write() as conn:
                if dish is None:
                    # PostgreSQL deletes rows that depend on this restaurant too
                    result= conn.execute(
                        "DELETE FROM restaurants WHERE restaurant_id=%s RETURNING restaurant_id",
                        (restaurant_id,),
                    )
                else:
                    result = conn.execute(
                        "DELETE FROM dishes WHERE restaurant_id=%s AND dish_id=%s RETURNING dish_id",
                        (restaurant_id, dish_id),
                    )
                _existing(result.fetchone())
        except ValueError as exc:
            error = str(exc)
        else:
            flash("Restaurant deleted." if dish is None else "Dish deleted.", "management_success")
            destination = url_for("management.index") if dish is None else _detail_url(restaurant_id)
            return redirect(destination, code=303)
    return render_template("management/delete.html", restaurant=restaurant, dish=dish,
                           error=error), 422 if error else 200
