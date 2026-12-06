from functools import wraps
import re
import secrets

import bcrypt
import psycopg
from psycopg_pool import PoolTimeout
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from .db import DatabaseUnavailable

bp = Blueprint("auth", __name__, url_prefix="/auth")


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def validate_csrf():
    expected = session.get("csrf_token", "")
    submitted = request.form.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected.encode(), submitted.encode()):
        abort(400)


def safe_next(target):
    """Allow return links within this application only."""
    if (target.startswith("/") and not target.startswith("//") and "\\" not in target
            and all(ord(char) >= 32 and ord(char) != 127 for char in target)):
        return target
    return url_for("restaurants.index")


@bp.before_app_request
def load_user():
    g.user = None
    # These never need the account, and must keep working when the database is
    # down: the error page needs its stylesheet, and /health must answer JSON.
    if request.endpoint in ("static", "health"):
        return
    if session.get("user_id") is not None:
        g.user = current_app.extensions["bitelog_db"].fetch_one(
            "SELECT user_id, display_name, role FROM users WHERE user_id = %s",
            (session["user_id"],),
        )
        if g.user is None:
            session.clear()


@bp.app_context_processor
def template_helpers():
    return {"csrf_token": csrf_token}


def login_required(view):
    @wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")), code=303)
        return view(**kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    destination = safe_next(request.values.get("next", ""))
    error = None
    if request.method == "POST":
        validate_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").encode()
        user = None
        if "\x00" not in username:  # PostgreSQL text cannot hold it
            user = current_app.extensions["bitelog_db"].fetch_one(
                "SELECT user_id, password_hash FROM users WHERE username = %s", (username,),
            )
        matches = False
        if user and len(password) <= 72:
            try:
                matches = bcrypt.checkpw(password, user["password_hash"].encode())
            except ValueError:
                pass
        if matches:
            session.clear()
            session["user_id"] = user["user_id"]
            return redirect(destination, code=303)
        error = "Incorrect username or password."
    return render_template("auth/login.html", error=error, next_path=destination), 401 if error else 200


@bp.route("/register", methods=["GET", "POST"])
def register():
    destination = safe_next(request.values.get("next", ""))
    error = None
    status = 200
    if request.method == "POST":
        validate_csrf()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        display_name = request.form.get("display_name", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,30}", username):
            error = "Use 1–30 letters, numbers, dots, underscores, or hyphens for your username."
        elif len(email) > 100 or not re.fullmatch(r"[^\s@\x00]+@[^\s@\x00]+\.[^\s@\x00]+", email):
            error = "Enter a valid email address."
        elif not 1 <= len(display_name) <= 50 or "\x00" in display_name:
            error = "Enter a display name of 1–50 characters."
        elif len(password) < 8:
            error = "Use a password with at least 8 characters."
        elif len(password.encode()) > 72:
            error = "Your password is too long. Please use a shorter password."
        if error:
            status = 422
        else:
            password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
            db = current_app.extensions["bitelog_db"]
            try:
                with db.connection() as conn, conn.transaction():
                    conn.execute(
                        "INSERT INTO users (username, email, password_hash, display_name) VALUES (%s, %s, %s, %s)",
                        (username, email, password_hash, display_name),
                    )
            except psycopg.errors.UniqueViolation:
                error = "That username or email is already registered."
                status = 409
            except (psycopg.Error, PoolTimeout) as exc:
                raise DatabaseUnavailable("Unable to create account") from exc
            else:
                flash("Account created. Log in to continue.", "auth_success")
                return redirect(url_for("auth.login", next=destination), code=303)
    return render_template("auth/register.html", error=error, next_path=destination), status


@bp.post("/logout")
def logout():
    validate_csrf()
    session.clear()
    return redirect(url_for("restaurants.index"), code=303)
