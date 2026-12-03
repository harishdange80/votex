"""
VoteX Authentication Routes
Handles user registration, login, and logout
"""

import json
import uuid
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, jsonify, current_app
)
from werkzeug.security import generate_password_hash, check_password_hash
from models.database import query_db, execute_db, log_activity
from face_recognition_module.face_utils import (
    save_face_image, validate_face_in_image, is_available
)

auth_bp = Blueprint('auth', __name__)


# ── Registration ─────────────────────────────────────────────────

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration with face capture"""
    if 'user_id' in session:
        return redirect(url_for('vote.dashboard'))

    if request.method == 'GET':
        return render_template('register.html',
                               face_recognition_available=is_available())

    # ── POST: Process registration form ──────────────────────────
    full_name  = request.form.get('full_name', '').strip()
    email      = request.form.get('email', '').strip().lower()
    password   = request.form.get('password', '')
    confirm_pw = request.form.get('confirm_password', '')
    age        = request.form.get('age', 0, type=int)
    face_data  = request.form.get('face_data', '')

    # ── Input Validation ─────────────────────────────────────────
    errors = []

    if not full_name or len(full_name) < 2:
        errors.append('Full name must be at least 2 characters.')

    if not email or '@' not in email:
        errors.append('Please enter a valid email address.')

    if not password or len(password) < 8:
        errors.append('Password must be at least 8 characters.')

    if password != confirm_pw:
        errors.append('Passwords do not match.')

    if age < 18:
        errors.append('You must be 18 years or older to register.')

    if not face_data:
        errors.append('Face image is required. Please capture your photo.')

    if errors:
        for err in errors:
            flash(err, 'danger')
        return render_template('register.html',
                               face_recognition_available=is_available())

    # ── Check for duplicate email ────────────────────────────────
    existing = query_db('SELECT id FROM users WHERE email = ?', [email], one=True)
    if existing:
        flash('An account with this email already exists.', 'danger')
        return render_template('register.html',
                               face_recognition_available=is_available())

    # ── Validate face in image ───────────────────────────────────
    face_validation = validate_face_in_image(face_data)
    if not face_validation['valid']:
        flash(f"Face validation failed: {face_validation['message']}", 'danger')
        return render_template('register.html',
                               face_recognition_available=is_available())

    # ── Generate unique Voter ID ─────────────────────────────────
    voter_id = f"VTX{str(uuid.uuid4().int)[:8].upper()}"

    # Ensure voter_id is unique
    while query_db('SELECT id FROM users WHERE voter_id = ?', [voter_id], one=True):
        voter_id = f"VTX{str(uuid.uuid4().int)[:8].upper()}"

    # ── Save face image & extract encoding ───────────────────────
    dataset_folder = current_app.config['DATASET_FOLDER']
    face_path, face_encoding = save_face_image(face_data, voter_id, dataset_folder)

    if face_path is None:
        flash('Failed to save face image. Please try again.', 'danger')
        return render_template('register.html',
                               face_recognition_available=is_available())

    # ── Hash password (werkzeug uses pbkdf2:sha256) ──────────────
    hashed_pw = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

    # ── Save to database ─────────────────────────────────────────
    # Store face encoding as JSON string for portability
    face_encoding_json = json.dumps(face_encoding) if face_encoding else None

    try:
        user_id = execute_db(
            '''INSERT INTO users
               (full_name, email, voter_id, password, age, face_image, is_verified)
               VALUES (?, ?, ?, ?, ?, ?, 1)''',
            (full_name, email, voter_id, hashed_pw, age,
             face_encoding_json)
        )

        log_activity(user_id, 'REGISTER',
                     f'New user registered: {email}',
                     request.remote_addr)

        flash(f'Registration successful! Your Voter ID is: <strong>{voter_id}</strong>. Please login.', 'success')
        return redirect(url_for('auth.login'))

    except Exception as e:
        flash('Registration failed due to a server error. Please try again.', 'danger')
        current_app.logger.error(f'Registration error: {e}')
        return render_template('register.html',
                               face_recognition_available=is_available())


# ── Login ─────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login with email + password"""
    if 'user_id' in session:
        return redirect(url_for('vote.dashboard'))

    if request.method == 'GET':
        return render_template('login.html')

    email    = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')

    if not email or not password:
        flash('Email and password are required.', 'danger')
        return render_template('login.html')

    # Fetch user
    user = query_db('SELECT * FROM users WHERE email = ?', [email], one=True)

    if not user:
        flash('Invalid email or password.', 'danger')
        return render_template('login.html')

    # Verify password
    if not check_password_hash(user['password'], password):
        log_activity(user['id'], 'LOGIN_FAIL',
                     f'Failed login attempt for {email}',
                     request.remote_addr)
        flash('Invalid email or password.', 'danger')
        return render_template('login.html')

    # ── Set session ──────────────────────────────────────────────
    session.permanent = False
    session['user_id']   = user['id']
    session['user_name'] = user['full_name']
    session['voter_id']  = user['voter_id']
    session['has_voted'] = bool(user['has_voted'])

    log_activity(user['id'], 'LOGIN',
                 f'Successful login: {email}',
                 request.remote_addr)

    flash(f'Welcome back, {user["full_name"]}!', 'success')
    return redirect(url_for('vote.dashboard'))


# ── Logout ───────────────────────────────────────────────────────

@auth_bp.route('/logout')
def logout():
    """Clear session and redirect to landing page"""
    user_id = session.get('user_id')
    if user_id:
        log_activity(user_id, 'LOGOUT', 'User logged out', request.remote_addr)

    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


# ── AJAX: Validate face during registration ───────────────────────

@auth_bp.route('/validate-face', methods=['POST'])
def validate_face():
    """AJAX endpoint to validate face before form submission"""
    data = request.get_json()
    if not data or 'face_data' not in data:
        return jsonify({'valid': False, 'message': 'No image data received'}), 400

    result = validate_face_in_image(data['face_data'])
    return jsonify(result)
