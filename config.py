"""
VoteX Configuration Settings
"""

import os
from datetime import timedelta

class Config:
    # ── Security ────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY', 'votex-super-secret-key-change-in-production-2024')
    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # ── Database ─────────────────────────────────────────────────
    DATABASE = os.path.join(os.path.dirname(__file__), 'votex.db')

    # ── File Storage ─────────────────────────────────────────────
    DATASET_FOLDER = os.path.join(os.path.dirname(__file__), 'dataset')
    CANDIDATE_IMAGES_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'images', 'candidates')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload

    # ── Face Recognition ─────────────────────────────────────────
    FACE_RECOGNITION_TOLERANCE = 0.5   # Lower = stricter matching
    FACE_DETECTION_MODEL = 'hog'       # 'hog' (fast) or 'cnn' (accurate)

    # ── Admin Credentials (change in production!) ─────────────────
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'Admin@VoteX2024')

    # ── App Settings ─────────────────────────────────────────────
    DEBUG = os.environ.get('FLASK_DEBUG', 'True') == 'True'
    ELECTION_NAME = "General Election 2024"
    ELECTION_DATE = "December 15, 2024"
