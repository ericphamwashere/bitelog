"""BiteLog Flask application factory."""

from __future__ import annotations

import atexit
import logging
import os
import secrets

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request

from .db import Database, DatabaseUnavailable, conninfo_from_env

from .social import social_bp

MAX_DB_ID = 2_147_483_647  # largest value of a PostgreSQL INTEGER (SERIAL) key


def create_app(db: Database | None = None, config: dict | None = None) -> Flask:
    """Create the app. Tests pass in their own ``db`` object; normal runs
    build one from environment variables (.env is loaded if present)."""
    load_dotenv()
    app = Flask(__name__)
    secret_key = os.environ.get("FLASK_SECRET_KEY")
    if secret_key in (None, "", "change-me", "dev-only-not-secret"):
        secret_key = secrets.token_hex(32)
    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("BITELOG_HTTPS") == "1",
        JSON_SORT_KEYS=False,
    )
    if config:
        app.config.update(config)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if db is None:
        db = Database(conninfo_from_env())
        db.open()
        atexit.register(db.close)
    app.extensions["bitelog_db"] = db

    from . import auth, filters, management, restaurants, reviews
    filters.register(app)
    app.register_blueprint(restaurants.bp)
    app.register_blueprint(reviews.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(management.bp)

    @app.before_request
    def reject_oversized_ids():
        # An ID too large for a PostgreSQL INTEGER can't match any row. Answer
        # 404 here, before it reaches a query and looks like a database failure.
        if any(isinstance(value, int) and value > MAX_DB_ID
               for value in (request.view_args or {}).values()):
            abort(404)

    @app.get("/health")
    def health():
        try:
            db.ping()
            if not db.schema_is_current():
                return jsonify(status="error", database="connected",
                               schema="outdated: run database/migrations/001_rename_cuisne_name.sql"), 503
            return jsonify(status="ok", database="connected", schema="current")
        except DatabaseUnavailable:
            return jsonify(status="error", database="unavailable"), 503

    @app.errorhandler(DatabaseUnavailable)
    def database_unavailable(_exc):
        # Details are already logged in db.py; visitors only see a friendly page.
        return render_template("errors/database.html"), 503

    @app.errorhandler(404)
    def not_found(_exc):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_exc):
        return render_template("errors/500.html"), 500

    app.register_blueprint(social_bp)

    return app
