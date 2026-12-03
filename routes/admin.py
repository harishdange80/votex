"""
VoteX Admin Panel Routes
Handles admin authentication, user management, results, and logs
"""

import os
import uuid
from functools import wraps
from werkzeug.utils import secure_filename

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, jsonify, current_app
)
from models.database import query_db, execute_db

admin_bp = Blueprint('admin', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Admin Auth Decorator ─────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            flash('Admin access required.', 'danger')
            return redirect(url_for('admin.admin_login'))
        return f(*args, **kwargs)
    return decorated


# ── Admin Login ──────────────────────────────────────────────────

@admin_bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('is_admin'):
        return redirect(url_for('admin.panel'))

    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        cfg_user = current_app.config['ADMIN_USERNAME']
        cfg_pass = current_app.config['ADMIN_PASSWORD']

        if username == cfg_user and password == cfg_pass:
            session['is_admin'] = True
            session['admin_name'] = 'Administrator'

            execute_db(
                'INSERT INTO admin_logs (action, details) VALUES (?, ?)',
                ('ADMIN_LOGIN', f'Admin logged in from {request.remote_addr}')
            )
            return redirect(url_for('admin.panel'))
        else:
            flash('Invalid admin credentials.', 'danger')

    return render_template('admin/login.html')


@admin_bp.route('/logout')
def admin_logout():
    session.pop('is_admin', None)
    session.pop('admin_name', None)
    flash('Admin logged out.', 'info')
    return redirect(url_for('admin.admin_login'))


# ── Admin Panel ──────────────────────────────────────────────────

@admin_bp.route('/')
@admin_required
def panel():
    """Admin dashboard with stats"""
    total_users = query_db('SELECT COUNT(*) as cnt FROM users', one=True)['cnt']
    total_votes = query_db('SELECT COUNT(*) as cnt FROM votes', one=True)['cnt']
    total_candidates = query_db('SELECT COUNT(*) as cnt FROM candidates', one=True)['cnt']
    turnout = round((total_votes / total_users * 100), 1) if total_users > 0 else 0

    recent_logs = query_db(
        '''SELECT al.*, u.full_name FROM activity_logs al
           LEFT JOIN users u ON al.user_id = u.id
           ORDER BY al.created_at DESC LIMIT 20'''
    )

    return render_template(
        'admin/panel.html',
        total_users=total_users,
        total_votes=total_votes,
        total_candidates=total_candidates,
        turnout=turnout,
        recent_logs=recent_logs
    )


# ── Users Management ──────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def users():
    """View all registered users"""
    all_users = query_db(
        'SELECT id, full_name, email, voter_id, age, has_voted, is_verified, created_at FROM users ORDER BY created_at DESC'
    )
    return render_template('admin/users.html', users=all_users)


# ── Voting Results ────────────────────────────────────────────────

@admin_bp.route('/results')
@admin_required
def results():
    """View voting results with charts"""
    candidates = query_db('SELECT * FROM candidates ORDER BY vote_count DESC')
    total_votes = query_db('SELECT COUNT(*) as cnt FROM votes', one=True)['cnt']

    results_data = []
    for c in candidates:
        pct = round((c['vote_count'] / total_votes * 100), 1) if total_votes > 0 else 0
        results_data.append({
            'id': c['id'],
            'name': c['name'],
            'party': c['party'],
            'photo': c['photo'],
            'symbol': c['symbol'],
            'vote_count': c['vote_count'],
            'percentage': pct
        })

    return render_template(
        'admin/results.html',
        results=results_data,
        total_votes=total_votes
    )


# ── Activity Logs ─────────────────────────────────────────────────

@admin_bp.route('/logs')
@admin_required
def logs():
    """View all activity logs"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page

    all_logs = query_db(
        '''SELECT al.*, u.full_name, u.voter_id
           FROM activity_logs al
           LEFT JOIN users u ON al.user_id = u.id
           ORDER BY al.created_at DESC LIMIT ? OFFSET ?''',
        [per_page, offset]
    )
    total_logs = query_db('SELECT COUNT(*) as cnt FROM activity_logs', one=True)['cnt']
    total_pages = (total_logs + per_page - 1) // per_page

    return render_template(
        'admin/logs.html',
        logs=all_logs,
        page=page,
        total_pages=total_pages
    )


# ── API: Results JSON ─────────────────────────────────────────────

@admin_bp.route('/api/results')
@admin_required
def api_results():
    """JSON endpoint for results chart"""
    candidates = query_db(
        'SELECT name, party, vote_count FROM candidates ORDER BY vote_count DESC'
    )
    return jsonify([dict(c) for c in candidates])


# ── Reset Results ────────────────────────────────────────────────

@admin_bp.route('/reset_results', methods=['POST'])
@admin_required
def reset_results():
    execute_db("DELETE FROM votes")
    execute_db("UPDATE candidates SET vote_count = 0")
    execute_db("DELETE FROM users")
    execute_db("DELETE FROM activity_logs")

    dataset_folder = os.path.join(current_app.root_path, 'dataset')
    if os.path.exists(dataset_folder):
        for file_name in os.listdir(dataset_folder):
            file_path = os.path.join(dataset_folder, file_name)
            if os.path.isfile(file_path):
                try:
                    os.remove(file_path)
                except Exception:
                    pass

    flash("All results, voters, logs, and face data reset successfully!", "success")
    return redirect(url_for('admin.results'))

# ── Candidates Management ────────────────────────────────────────

@admin_bp.route('/candidates')
@admin_required
def candidates():
    all_candidates = query_db('SELECT * FROM candidates ORDER BY id ASC')
    return render_template('admin/candidates.html', candidates=all_candidates)


@admin_bp.route('/candidates/add', methods=['POST'])
@admin_required
def add_candidate():
    name = request.form.get('name', '').strip()
    party = request.form.get('party', '').strip()
    symbol = request.form.get('symbol', '').strip()
    description = request.form.get('description', '').strip()

    if not name or not party:
        flash('Name and party are required.', 'danger')
        return redirect(url_for('admin.candidates'))

    photo_filename = ''
    photo_file = request.files.get('photo_file')

    if photo_file and photo_file.filename:
        if not allowed_file(photo_file.filename):
            flash('Only PNG, JPG, JPEG, and WEBP files are allowed.', 'danger')
            return redirect(url_for('admin.candidates'))

        original_name = secure_filename(photo_file.filename)
        ext = original_name.rsplit('.', 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"

        upload_folder = os.path.join(current_app.root_path, 'static', 'images', 'candidates')
        os.makedirs(upload_folder, exist_ok=True)

        photo_path = os.path.join(upload_folder, unique_name)
        photo_file.save(photo_path)
        photo_filename = unique_name

    execute_db(
        '''
        INSERT INTO candidates (name, party, photo, description, symbol, vote_count)
        VALUES (?, ?, ?, ?, ?, 0)
        ''',
        (name, party, photo_filename, description, symbol)
    )

    flash('Candidate added successfully.', 'success')
    return redirect(url_for('admin.candidates'))


@admin_bp.route('/candidates/edit/<int:candidate_id>', methods=['POST'])
@admin_required
def edit_candidate(candidate_id):
    name = request.form.get('name', '').strip()
    party = request.form.get('party', '').strip()
    symbol = request.form.get('symbol', '').strip()
    description = request.form.get('description', '').strip()

    if not name or not party:
        flash('Name and party are required.', 'danger')
        return redirect(url_for('admin.candidates'))

    candidate = query_db(
        'SELECT * FROM candidates WHERE id = ?',
        [candidate_id],
        one=True
    )

    photo_filename = candidate['photo'] if candidate else ''
    photo_file = request.files.get('photo_file')

    if photo_file and photo_file.filename:
        if not allowed_file(photo_file.filename):
            flash('Only PNG, JPG, JPEG, and WEBP files are allowed.', 'danger')
            return redirect(url_for('admin.candidates'))

        original_name = secure_filename(photo_file.filename)
        ext = original_name.rsplit('.', 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"

        upload_folder = os.path.join(current_app.root_path, 'static', 'images', 'candidates')
        os.makedirs(upload_folder, exist_ok=True)

        if candidate and candidate['photo']:
            old_path = os.path.join(upload_folder, candidate['photo'])
            if os.path.exists(old_path):
                try:
                    os.remove(old_path)
                except Exception:
                    pass

        photo_path = os.path.join(upload_folder, unique_name)
        photo_file.save(photo_path)
        photo_filename = unique_name

    execute_db(
        '''
        UPDATE candidates
        SET name = ?, party = ?, photo = ?, description = ?, symbol = ?
        WHERE id = ?
        ''',
        (name, party, photo_filename, description, symbol, candidate_id)
    )

    flash('Candidate updated successfully.', 'success')
    return redirect(url_for('admin.candidates'))


@admin_bp.route('/candidates/delete/<int:candidate_id>', methods=['POST'])
@admin_required
def delete_candidate(candidate_id):
    votes = query_db(
        'SELECT COUNT(*) as cnt FROM votes WHERE candidate_id = ?',
        [candidate_id],
        one=True
    )

    if votes and votes['cnt'] > 0:
        flash('Cannot delete candidate because votes already exist for this candidate.', 'danger')
        return redirect(url_for('admin.candidates'))

    candidate = query_db(
        'SELECT * FROM candidates WHERE id = ?',
        [candidate_id],
        one=True
    )

    if candidate and candidate['photo']:
        upload_folder = os.path.join(current_app.root_path, 'static', 'images', 'candidates')
        old_path = os.path.join(upload_folder, candidate['photo'])
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass

    execute_db('DELETE FROM candidates WHERE id = ?', [candidate_id])

    flash('Candidate deleted successfully.', 'success')
    return redirect(url_for('admin.candidates'))