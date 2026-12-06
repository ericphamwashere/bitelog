from urllib.parse import urlparse

import psycopg
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from psycopg import errors as pg_errors

from bitelog.auth import login_required, validate_csrf

social_bp = Blueprint("social", __name__)

VALID_LIST_TYPES = {"favorites", "want_to_try"}
MAX_PG_INT = 2_147_483_647


def _db():
    return current_app.extensions["bitelog_db"]


def _int_from_form(name):
    """Read a positive 32-bit integer from request.form or abort."""
    raw = request.form.get(name, "")
    if "\x00" in raw:
        abort(400, f"invalid {name!r} form value")
    try:
        value = int(raw.strip())
        if value <= 0 or value > MAX_PG_INT:
            raise ValueError
        return value
    except (KeyError, ValueError):
        abort(400, f"invalid {name!r} form value")


def _list_type_from_form(name="list_type"):
    list_type = request.form.get(name, "")
    if "\x00" in list_type or list_type not in VALID_LIST_TYPES:
        abort(400)
    return list_type


def _redirect_back(default_endpoint, **values):
    """Redirect to a same-site `next` URL if supplied, else to a default."""
    target = request.form.get("next", "")
    if "\x00" in target:
        return redirect(url_for(default_endpoint, **values))
    parsed = urlparse(target)
    if (target.startswith("/") and not target.startswith("//") and "\\" not in target
            and not parsed.netloc):
        return redirect(target)
    return redirect(url_for(default_endpoint, **values))


def _escape_like(term):
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@social_bp.route("/saved", methods=["GET"])
@login_required
def saved_restaurants():
    """Show the signed-in user's saved restaurants, optionally by list type."""
    list_type = request.args.get("list_type")
    if list_type is not None:
        if "\x00" in list_type or list_type not in VALID_LIST_TYPES:
            abort(400)

    user_id = g.user["user_id"]
    with _db().connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.restaurant_id,
                       r.name,
                       r.address,
                       r.city,
                       r.state,
                       r.zip_code,
                       sr.list_type
                FROM saved_restaurant sr
                JOIN restaurants r ON r.restaurant_id = sr.restaurant_id
                WHERE sr.user_id = %s
                  AND (%s::text IS NULL OR sr.list_type = %s::text)
                ORDER BY r.name
                """,
                (user_id, list_type, list_type),
            )
            items = cur.fetchall()

    return render_template(
        "social/saved.html",
        items=items,
        list_type=list_type,
        list_types=sorted(VALID_LIST_TYPES),
    )


@social_bp.route("/users", methods=["GET"])
@login_required
def users_directory():
    """Browse or search other users, showing who the current user follows."""
    q = request.args.get("q", "").replace("\x00", "").strip()[:50]
    pattern = f"%{_escape_like(q)}%"
    user_id = g.user["user_id"]

    with _db().connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.user_id,
                       u.username,
                       u.display_name,
                       (SELECT COUNT(*) FROM follow fc
                        WHERE fc.following_id = u.user_id) AS follower_count,
                       EXISTS (
                           SELECT 1
                           FROM follow f
                           WHERE f.follower_id = %s
                             AND f.following_id = u.user_id
                       ) AS is_following
                FROM users u
                WHERE u.user_id <> %s
                  AND (%s = '' OR u.username ILIKE %s ESCAPE '\\'
                       OR u.display_name ILIKE %s ESCAPE '\\')
                ORDER BY u.username
                LIMIT 50
                """,
                (user_id, user_id, q, pattern, pattern),
            )
            found = cur.fetchall()

    return render_template("social/users.html", people=found, q=q)


@social_bp.route("/saved/add", methods=["POST"])
@login_required
def save_restaurant():
    validate_csrf()
    user_id = g.user["user_id"]
    restaurant_id = _int_from_form("restaurant_id")
    list_type = _list_type_from_form()

    try:
        with _db().connection() as conn, conn.transaction():
            conn.execute(
                "INSERT INTO saved_restaurant (user_id, restaurant_id, list_type) "
                "VALUES (%s, %s, %s)",
                (user_id, restaurant_id, list_type),
            )
    except pg_errors.UniqueViolation:
        flash("That restaurant is already on this list.", "info")
    except pg_errors.ForeignKeyViolation:
        abort(404)
    except psycopg.Error:
        flash("Could not save restaurant due to a database error.", "error")
    else:
        flash("Restaurant saved.", "success")

    return _redirect_back("social.saved_restaurants", list_type=list_type)


@social_bp.route("/saved/remove", methods=["POST"])
@login_required
def unsave_restaurant():
    validate_csrf()
    user_id = g.user["user_id"]
    restaurant_id = _int_from_form("restaurant_id")
    list_type = _list_type_from_form()

    try:
        with _db().connection() as conn, conn.transaction():
            cur = conn.execute(
                "DELETE FROM saved_restaurant "
                "WHERE user_id = %s AND restaurant_id = %s AND list_type = %s",
                (user_id, restaurant_id, list_type),
            )
            deleted = cur.rowcount > 0
    except psycopg.Error:
        flash("Could not remove saved restaurant due to a database error.", "error")
        return _redirect_back("social.saved_restaurants", list_type=list_type)

    if not deleted:
        abort(404)

    flash("Restaurant removed.", "success")
    return _redirect_back("social.saved_restaurants", list_type=list_type)


@social_bp.route("/follow", methods=["POST"])
@login_required
def follow_user():
    validate_csrf()
    follower_id = g.user["user_id"]
    following_id = _int_from_form("following_id")

    if follower_id == following_id:
        abort(400, description="You cannot follow yourself.")

    try:
        with _db().connection() as conn, conn.transaction():
            conn.execute(
                "INSERT INTO follow (follower_id, following_id) VALUES (%s, %s)",
                (follower_id, following_id),
            )
    except pg_errors.UniqueViolation:
        flash("You already follow this user.", "info")
    except pg_errors.ForeignKeyViolation:
        abort(404)
    except psycopg.Error:
        flash("Could not follow user due to a database error.", "error")
    else:
        flash("You are now following this user.", "success")

    return _redirect_back("social.users_directory")


@social_bp.route("/unfollow", methods=["POST"])
@login_required
def unfollow_user():
    validate_csrf()
    follower_id = g.user["user_id"]
    following_id = _int_from_form("following_id")

    try:
        with _db().connection() as conn, conn.transaction():
            cur = conn.execute(
                "DELETE FROM follow WHERE follower_id = %s AND following_id = %s",
                (follower_id, following_id),
            )
            deleted = cur.rowcount > 0
    except psycopg.Error:
        flash("Could not unfollow user due to a database error.", "error")
        return _redirect_back("social.users_directory")

    if not deleted:
        abort(404)

    flash("You unfollowed this user.", "success")
    return _redirect_back("social.users_directory")