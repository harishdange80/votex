# VoteX — Educational Voting App Prototype

A Flask + SQLite student project exploring voter registration, authentication, webcam face capture, and an admin dashboard.

> **Security notice:** This is an educational prototype only. It is not suitable for real elections or sensitive personal data. Voter registration and voting are denied when face verification is unavailable. Biometric matching in this project is not liveness detection.

## Stack
- Python, Flask, SQLite
- HTML, CSS, JavaScript, Bootstrap
- OpenCV and face_recognition for face verification

## Run locally
1. Install Python 3.9+ and create a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install face_recognition opencv-python
   ```
3. Copy `.env.example` to `.env`, then set a unique signing key and administrator credentials.
4. Start the app:
   ```bash
   python app.py
   ```
5. Open http://127.0.0.1:5000.

The app refuses to start without a Flask signing key and administrator username/password. Do not commit your real `.env` file or reuse passwords. The face-recognition packages are required for registration and verification; without them those checks fail closed.

## Current limitations
- Face recognition must be installed for voter registration and verification; the app denies face checks when the dependency is unavailable or no face encoding is stored.
- This project has not been security-audited and must not be deployed as a real voting service.
- Face matching does not provide liveness detection or election-grade integrity guarantees.

## Project structure
- `routes/auth.py` — voter registration, login, logout
- `routes/vote.py` — dashboard, face-verification flow, vote casting
- `routes/admin.py` — admin login, results, and management
- `models/database.py` — SQLite access and schema
- `face_recognition_module/face_utils.py` — image handling and optional face matching
