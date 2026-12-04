"""
VoteX - Educational voting app prototype
Main Application Entry Point
"""

import os

from dotenv import load_dotenv
from flask import Flask, render_template, session, redirect, url_for
from config import Config
from models.database import init_db
from routes.auth import auth_bp
from routes.vote import vote_bp
from routes.admin import admin_bp

load_dotenv()


def create_app():
    """Application factory."""
    app = Flask(__name__)
    app.config.from_object(Config)

    missing = [
        key for key in ("SECRET_KEY", "ADMIN_USERNAME", "ADMIN_PASSWORD")
        if not app.config.get(key)
    ]
    if missing:
        raise RuntimeError(
            "Missing required environment settings: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and set unique values."
        )

    # Ensure required directories exist
    os.makedirs(app.config["DATASET_FOLDER"], exist_ok=True)
    os.makedirs(app.config["CANDIDATE_IMAGES_FOLDER"], exist_ok=True)
    os.makedirs("static/uploads", exist_ok=True)

    # Initialize database
    with app.app_context():
        init_db()

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(vote_bp, url_prefix="/vote")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.route("/")
    def index():
        """Landing page."""
        if "user_id" in session:
            return redirect(url_for("vote.dashboard"))
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        debug=app.config["DEBUG"],
        host="127.0.0.1" if app.config["DEBUG"] else "0.0.0.0",
        port=5000,
    )
