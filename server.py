
"""COMS W4111 Project 1 Part 3 - Fantasy Football Database Application.

Flask application using PostgreSQL and direct SQL queries.
Cloud Run uses Gunicorn through the Procfile.
"""

import os
from functools import lru_cache

from flask import Flask, abort, g, jsonify, redirect, render_template, request
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from fantasy_routes import fantasy_bp
from player_routes import player_bp


app = Flask(__name__)

# Register both teammates' routes.
app.register_blueprint(fantasy_bp)
app.register_blueprint(player_bp)


@lru_cache(maxsize=1)
def get_engine():
    """Configure the PostgreSQL connection pool."""
    database_url = URL.create(
        "postgresql+psycopg2",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "5454")),
        database=os.environ.get("DB_NAME", "proj1part2"),
    )

    return create_engine(
        database_url,
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=True,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 5,
            "options": "-c statement_timeout=5000",
        },
    )


@app.before_request
def before_request():
    """Provide a database connection for database-backed routes."""
    g.conn = None
    g.database_error = None

    g.database_configured = bool(
        os.environ.get("DB_USER") and os.environ.get("DB_PASSWORD")
    )

    # The homepage only redirects and does not need a connection.
    if request.endpoint == "index":
        return

    # Connect for both teammates' blueprints and the DB check.
    if request.blueprint not in {"fantasy", "player"} and request.endpoint != "database_check":
        return

    if not g.database_configured:
        g.database_error = "Database credentials are not configured."
        return

    try:
        g.conn = get_engine().connect()

        schema = os.environ.get("DB_SCHEMA")

        if schema:
            g.conn.execute(
                text(
                    "SELECT set_config("
                    "'search_path', quote_ident(:schema), false)"
                ),
                {"schema": schema},
            )
            g.conn.commit()

    except (SQLAlchemyError, ValueError, KeyError) as exc:
        app.logger.warning(
            "Database connection failed (%s)",
            type(exc).__name__,
        )

        if g.conn is not None:
            g.conn.close()
            g.conn = None

        g.database_error = "The database is unavailable."


@app.teardown_request
def teardown_request(exception):
    """Close the database connection after each request."""
    conn = g.pop("conn", None)

    if conn is not None:
        conn.close()


def require_connection():
    """Return the active connection or respond with HTTP 503."""
    if g.get("conn") is None:
        abort(503)

    return g.conn


@app.errorhandler(SQLAlchemyError)
def database_error(error):
    """Handle database query errors without exposing credentials."""
    conn = g.get("conn")

    if conn is not None:
        conn.rollback()

    app.logger.warning(
        "Database operation failed (%s)",
        type(error).__name__,
    )

    if request.endpoint == "database_check":
        return jsonify(database="unavailable"), 503

    return error_page(
        503, "Something went wrong",
        "A database operation failed. Please try again.",
    )


@app.errorhandler(503)
def unavailable(error):
    """Handle unavailable database connections."""
    if request.endpoint == "database_check":
        return jsonify(database="unavailable"), 503

    return error_page(
        503, "Database unavailable",
        g.get("database_error") or "The database is unavailable.",
    )


def error_page(code, heading, message):
    """Render an error in the site's layout instead of a bare page."""
    return render_template("error.html", heading=heading, message=message), code


# Friendly wording when a route did not give its own description.
CLIENT_ERRORS = {
    400: ("Invalid request", "Some of the information sent was missing or invalid."),
    404: ("Page not found", "We could not find that page."),
    405: ("Not allowed", "That page cannot be opened this way."),
    409: ("Could not save", "That change conflicts with existing data."),
}


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(409)
def client_error(error):
    """Show client errors, such as the fantasy pages' 409s, in the site layout."""
    heading, default_message = CLIENT_ERRORS[error.code]
    custom = error.description != type(error).description
    return error_page(
        error.code, heading, error.description if custom else default_message
    )


@app.route("/")
def index():
    """Redirect visitors to the fantasy football rosters page."""
    return redirect("/rosters")


@app.route("/db-check")
def database_check():
    """Verify that the application can connect to PostgreSQL."""
    conn = require_connection()

    value = conn.execute(
        text("SELECT :value"),
        {"value": 1},
    ).scalar_one()

    schema_accessible = conn.execute(
        text("""
            SELECT current_schema() IS NOT NULL
                AND has_schema_privilege(current_schema(), 'USAGE')
        """)
    ).scalar_one()

    return jsonify(
        database="ok",
        select_1=value,
        current_schema_accessible=bool(schema_accessible),
        revision=os.environ.get("K_REVISION", "local"),
    )


if __name__ == "__main__":
    # Local development only. Cloud Run uses Gunicorn.
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "8111")),
    )
