import secrets
import sqlite3
import string
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, current_app, jsonify, redirect, render_template, request


PROJECT_DIRECTORY = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_DIRECTORY / "urls.db"
SHORT_CODE_LENGTH = 7
SHORT_CODE_CHARACTERS = string.ascii_letters + string.digits


def initialize_database(database_path):
    """Create the URL table if it does not already exist."""
    with closing(sqlite3.connect(database_path)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL
            )
            """
        )


def is_valid_url(value):
    """Accept absolute HTTP and HTTPS URLs with a hostname."""
    if not isinstance(value, str) or not value:
        return False
    if any(character.isspace() for character in value):
        return False

    try:
        parsed_url = urlsplit(value)
        hostname = parsed_url.hostname
        parsed_url.port
    except ValueError:
        return False

    return parsed_url.scheme.lower() in ("http", "https") and bool(hostname)


def create_app(database_path=None):
    """Build the Flask application and initialize its SQLite database."""
    app = Flask(__name__)
    app.config["DATABASE"] = str(database_path or DATABASE_PATH)
    initialize_database(app.config["DATABASE"])

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/shorten")
    def shorten_url():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Send a valid JSON object containing a 'url' field."), 400

        original_url = payload.get("url", payload.get("original_url"))
        if not isinstance(original_url, str) or not original_url.strip():
            return jsonify(error="Please enter a URL to shorten."), 400

        original_url = original_url.strip()
        if not is_valid_url(original_url):
            return jsonify(
                error="Enter a valid URL that starts with http:// or https://."
            ), 400

        try:
            with closing(
                sqlite3.connect(app.config["DATABASE"], timeout=5)
            ) as connection, connection:
                # Serialize the lookup and insert so concurrent duplicate requests reuse one code.
                connection.execute("BEGIN IMMEDIATE")
                existing = connection.execute(
                    "SELECT short_code FROM urls WHERE original_url = ?",
                    (original_url,),
                ).fetchone()

                if existing:
                    short_code = existing[0]
                else:
                    for _ in range(10):
                        short_code = "".join(
                            secrets.choice(SHORT_CODE_CHARACTERS)
                            for _ in range(SHORT_CODE_LENGTH)
                        )
                        try:
                            connection.execute(
                                "INSERT INTO urls (short_code, original_url) VALUES (?, ?)",
                                (short_code, original_url),
                            )
                            break
                        except sqlite3.IntegrityError:
                            continue
                    else:
                        current_app.logger.error("Could not generate a unique short code.")
                        return jsonify(error="Could not create a short URL. Please try again."), 500
        except sqlite3.Error:
            current_app.logger.exception("Unable to save the shortened URL.")
            return jsonify(error="Unable to save the URL right now. Please try again."), 500

        shortened_url = request.url_root.rstrip("/") + "/" + short_code
        return jsonify(
            original_url=original_url,
            short_code=short_code,
            shortened_url=shortened_url,
        ), 201

    @app.get("/<short_code>")
    def follow_short_url(short_code):
        if len(short_code) != SHORT_CODE_LENGTH or any(
            character not in SHORT_CODE_CHARACTERS for character in short_code
        ):
            abort(404)

        try:
            with closing(
                sqlite3.connect(app.config["DATABASE"], timeout=5)
            ) as connection:
                result = connection.execute(
                    "SELECT original_url FROM urls WHERE short_code = ?",
                    (short_code,),
                ).fetchone()
        except sqlite3.Error:
            current_app.logger.exception("Unable to look up the short URL.")
            abort(500)

        if result is None:
            abort(404)
        return redirect(result[0])

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
