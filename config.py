"""
VoteX Configuration Settings
"""

import os
from datetime import timedelta


class Config:
    # These values must be supplied by the environment. Never use public defaults
    # for the Flask signing key or administrator credentials.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # ── Database ─────────────────────────────────────────────────
    DATABASE = os.path.join(os.path.dirname(__file__), "votex.db")

    # ── File Storage ─────────────────────────────────────────────
    DATASET_FOLDER = os.path.join(os.path.dirname(__file__), "dataset")
    CANDIDATE_IMAGES_FOLDER = os.path.join(
        os.path.dirname(__file__), "static", "images", "candidates"
    )
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload

    # ── Face Recognition ─────────────────────────────────────────
    FACE_RECOGNITION_TOLERANCE = 0.5
    FACE_DETECTION_MODEL = "hog"

    # Debug stays off unless explicitly enabled for local development.
    DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    # ── App Settings ─────────────────────────────────────────────
    ELECTION_NAME = "General Election 2024"
    ELECTION_DATE = "December 15, 2024"
