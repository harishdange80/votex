"""
VoteX Voting Routes
Handles dashboard display, face verification, and vote casting
"""

import json
from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, jsonify, current_app
)
from models.database import query_db, execute_db, log_activity
from face_recognition_module.face_utils import recognize_face, is_available

vote_bp = Blueprint('vote', __name__)


# ── Login Required Decorator ─────────────────────────────────────

def login_required(f):
    """Redirect to login if user is not authenticated"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def not_voted_required(f):
    """Redirect if user has already voted"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('has_voted'):
            flash('You have already cast your vote.', 'info')
            return redirect(url_for('vote.already_voted'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ─────────────────────────────────────────────────────

@vote_bp.route('/dashboard')
@login_required
def dashboard():
    """Show list of candidates and voting status"""
    candidates = query_db('SELECT * FROM candidates ORDER BY id')
    user = query_db('SELECT * FROM users WHERE id = ?',
                    [session['user_id']], one=True)

    # Get total votes cast (for display)
    total_votes = query_db('SELECT COUNT(*) as cnt FROM votes', one=True)['cnt']

    return render_template('dashboard.html',
                           candidates=candidates,
                           user=user,
                           total_votes=total_votes,
                           face_recognition_available=is_available())


# ── Face Verification ─────────────────────────────────────────────

@vote_bp.route('/verify-face', methods=['GET'])
@login_required
@not_voted_required
def verify_face():
    """Face verification page before voting"""
    return render_template('face_verify.html',
                           face_recognition_available=is_available())


@vote_bp.route('/verify-face', methods=['POST'])
@login_required
@not_voted_required
def verify_face_post():
    """AJAX endpoint: compare live capture against stored encoding"""
    data = request.get_json()

    if not data or 'face_data' not in data:
        return jsonify({'verified': False, 'message': 'No image data received'}), 400

    # Fetch stored face encoding
    user = query_db(
        'SELECT face_image, full_name, voter_id FROM users WHERE id = ?',
        [session['user_id']], one=True
    )

    if not user or not user['face_image']:
        # No stored face → allow through (for users registered without face)
        session['face_verified'] = True
        log_activity(session['user_id'], 'FACE_VERIFY_SKIP',
                     'No stored face encoding — skipping verification',
                     request.remote_addr)
        return jsonify({
            'verified': True,
            'confidence': 100,
            'message': 'No face data on file. Proceeding without verification.',
            'user': {'name': user['full_name'], 'voter_id': user['voter_id']}
        })

    stored_encoding = json.loads(user['face_image'])

    tolerance = current_app.config.get('FACE_RECOGNITION_TOLERANCE', 0.5)
    result = recognize_face(data['face_data'], stored_encoding, tolerance)

    if result['matched']:
        session['face_verified'] = True
        log_activity(session['user_id'], 'FACE_VERIFY_SUCCESS',
                     f"Face verified with {result['confidence']}% confidence",
                     request.remote_addr)
        return jsonify({
            'verified':   True,
            'confidence': result['confidence'],
            'message':    result['message'],
            'user': {
                'name':     user['full_name'],
                'voter_id': user['voter_id']
            }
        })
    else:
        log_activity(session['user_id'], 'FACE_VERIFY_FAIL',
                     f"Face verification failed: {result['message']}",
                     request.remote_addr)
        return jsonify({
            'verified':   False,
            'confidence': result['confidence'],
            'message':    result['message']
        })


# ── Vote Selection ────────────────────────────────────────────────

@vote_bp.route('/cast', methods=['GET'])
@login_required
@not_voted_required
def cast_vote_page():
    """Show voting ballot — only accessible after face verification"""
    if not session.get('face_verified'):
        flash('Please complete face verification before voting.', 'warning')
        return redirect(url_for('vote.verify_face'))

    candidates = query_db('SELECT * FROM candidates ORDER BY id')
    return render_template('cast_vote.html', candidates=candidates)


@vote_bp.route('/cast', methods=['POST'])
@login_required
@not_voted_required
def cast_vote():
    """Record the vote"""
    if not session.get('face_verified'):
        return jsonify({'success': False, 'message': 'Face not verified'}), 403

    data = request.get_json()
    candidate_id = data.get('candidate_id') if data else request.form.get('candidate_id')

    if not candidate_id:
        return jsonify({'success': False, 'message': 'No candidate selected'}), 400

    # Verify candidate exists
    candidate = query_db('SELECT * FROM candidates WHERE id = ?',
                         [candidate_id], one=True)
    if not candidate:
        return jsonify({'success': False, 'message': 'Invalid candidate'}), 400

    user_id = session['user_id']

    # Double-check database (prevent race conditions)
    user = query_db('SELECT has_voted FROM users WHERE id = ?',
                    [user_id], one=True)
    if user['has_voted']:
        session['has_voted'] = True
        return jsonify({'success': False, 'message': 'You have already voted'}), 403

    try:
        # Record vote
        execute_db(
            'INSERT INTO votes (user_id, candidate_id) VALUES (?, ?)',
            [user_id, candidate_id]
        )

        # Update candidate vote count
        execute_db(
            'UPDATE candidates SET vote_count = vote_count + 1 WHERE id = ?',
            [candidate_id]
        )

        # Mark user as voted
        execute_db('UPDATE users SET has_voted = 1 WHERE id = ?', [user_id])

        # Update session
        session['has_voted'] = True
        session.pop('face_verified', None)   # Clear face verification

        log_activity(user_id, 'VOTE_CAST',
                     f'Voted for candidate: {candidate["name"]} ({candidate["party"]})',
                     request.remote_addr)

        return jsonify({
            'success': True,
            'message': f'Vote cast successfully for {candidate["name"]}!',
            'candidate_name': candidate['name'],
            'party': candidate['party']
        })

    except Exception as e:
        current_app.logger.error(f'Vote error: {e}')
        return jsonify({'success': False, 'message': 'Server error, please try again'}), 500


# ── Already Voted Page ───────────────────────────────────────────

@vote_bp.route('/already-voted')
@login_required
def already_voted():
    """Show when user has already voted"""
    user = query_db('SELECT * FROM users WHERE id = ?',
                    [session['user_id']], one=True)
    # Find who they voted for
    vote = query_db(
        '''SELECT v.*, c.name as cname, c.party
           FROM votes v JOIN candidates c ON v.candidate_id = c.id
           WHERE v.user_id = ?''',
        [session['user_id']], one=True
    )
    return render_template('already_voted.html', user=user, vote=vote)


# ── Vote Success Page ─────────────────────────────────────────────

@vote_bp.route('/success')
@login_required
def vote_success():
    """Confirmation page after successful vote"""
    return render_template('vote_success.html')
