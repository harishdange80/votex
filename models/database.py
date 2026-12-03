"""
VoteX Database Models
Handles SQLite database initialization and queries
"""

import sqlite3
import os
from flask import current_app, g
from datetime import datetime


def get_db():
    """Get database connection from Flask's application context"""
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row  # Return rows as dict-like objects
    return g.db


def close_db(e=None):
    """Close the database connection"""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    """Initialize the database schema and seed sample candidates"""
    db_path = current_app.config['DATABASE']

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # ── Users Table ───────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name   TEXT    NOT NULL,
            email       TEXT    NOT NULL UNIQUE,
            voter_id    TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            age         INTEGER NOT NULL,
            face_image  TEXT,
            has_voted   INTEGER DEFAULT 0,
            is_verified INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Candidates Table ─────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            party       TEXT    NOT NULL,
            photo       TEXT,
            description TEXT,
            symbol      TEXT,
            vote_count  INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Votes Table ───────────────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            voted_at     TEXT    DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id)      REFERENCES users(id),
            FOREIGN KEY (candidate_id) REFERENCES candidates(id)
        )
    ''')

    # ── Activity Logs Table ───────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER,
            action     TEXT    NOT NULL,
            details    TEXT,
            ip_address TEXT,
            created_at TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Admin Sessions Table ─────────────────────────────────────
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_logs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            action     TEXT    NOT NULL,
            details    TEXT,
            created_at TEXT    DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Seed Candidates (only if table is empty) ─────────────────
    cursor.execute('SELECT COUNT(*) FROM candidates')
    if cursor.fetchone()[0] == 0:
        sample_candidates = [
            ('Arjun Sharma',    'National Progress Party',   'candidate1.png',
             'A visionary leader with 20 years of public service. Committed to economic growth, education reform, and sustainable development for all citizens.',
             '🌟'),
            ('Priya Mehta',     'Democratic Alliance',       'candidate2.png',
             'Champion of social justice and equality. With a background in law, she fights for transparent governance, healthcare access, and women\'s empowerment.',
             '🌺'),
            ('Rahul Verma',     'Citizens First Party',      'candidate3.png',
             'A grassroots leader from rural India. Focused on agricultural reform, rural infrastructure, and creating opportunities for India\'s youth.',
             '⚡'),
            ('Sunita Reddy',    'People\'s Democratic Front','candidate4.png',
             'Former IAS officer turned politician. Advocates for digital India, anti-corruption measures, and strengthening India\'s position on the global stage.',
             '🏛️'),
        ]
        cursor.executemany(
            'INSERT INTO candidates (name, party, photo, description, symbol) VALUES (?,?,?,?,?)',
            sample_candidates
        )

    conn.commit()
    conn.close()


# ── Helper Query Functions ────────────────────────────────────────

def query_db(query, args=(), one=False):
    """Execute a SELECT query and return results"""
    db = get_db()
    cur = db.execute(query, args)
    rv = cur.fetchall()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Execute an INSERT/UPDATE/DELETE query"""
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid


def log_activity(user_id, action, details, ip_address=None):
    """Log user activity for auditing"""
    execute_db(
        'INSERT INTO activity_logs (user_id, action, details, ip_address) VALUES (?,?,?,?)',
        (user_id, action, details, ip_address)
    )
