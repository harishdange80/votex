# VoteX – AI Powered Voting System with Face Recognition

```
 __   __    _       _    __  __
 \ \ / /__ | |_ ___\ \  / / 
  \ V / _ \| __/ _ \\ \/ /  
   | | (_) | ||  __/ \  /   
   |_|\___/ \__\___| \/    
                             
  AI Powered Voting System
```

A secure, full-stack digital voting system built with Flask, SQLite, and AI face
recognition (OpenCV + face_recognition library). Ensures each voter can vote only
once through biometric identity verification.

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🔐 Secure Auth | Bcrypt password hashing, session management |
| 📸 Face Registration | Webcam capture during sign-up |
| 🤖 AI Verification | Real-time face recognition before voting |
| 🗳️ One-Vote Enforcement | Database flag + session guard |
| 📊 Admin Panel | Live results charts, voter management, audit logs |
| 📱 Responsive UI | Mobile-first Bootstrap 5 design |
| 🌐 Demo Mode | Runs without face_recognition installed |

---

## 📁 Project Structure

```
votex/
├── app.py                          # Flask app factory & entry point
├── config.py                       # Configuration settings
├── requirements.txt                # Python dependencies
├── votex.db                        # SQLite database (auto-created)
│
├── models/
│   ├── __init__.py
│   └── database.py                 # DB init, helpers, query functions
│
├── routes/
│   ├── __init__.py
│   ├── auth.py                     # Register, Login, Logout
│   ├── vote.py                     # Dashboard, Face Verify, Cast Vote
│   └── admin.py                    # Admin panel routes
│
├── face_recognition_module/
│   ├── __init__.py
│   └── face_utils.py               # Face encode, save, recognize
│
├── dataset/                        # Stored face images (auto-created)
│
├── templates/
│   ├── base.html                   # Base layout with navbar
│   ├── index.html                  # Landing page
│   ├── register.html               # Voter registration + webcam
│   ├── login.html                  # Login form
│   ├── dashboard.html              # Candidate listing
│   ├── face_verify.html            # Face verification step
│   ├── cast_vote.html              # Ballot selection
│   ├── vote_success.html           # Confirmation page
│   ├── already_voted.html          # Vote receipt
│   ├── admin/
│   │   ├── base_admin.html         # Admin layout with sidebar
│   │   ├── login.html              # Admin login
│   │   ├── panel.html              # Admin dashboard
│   │   ├── users.html              # Voter management
│   │   ├── results.html            # Election results & charts
│   │   └── logs.html               # Activity audit logs
│   └── errors/
│       ├── 404.html
│       └── 500.html
│
└── static/
    ├── css/
    │   ├── style.css               # Main stylesheet
    │   └── admin.css               # Admin panel styles
    ├── js/
    │   ├── main.js                 # Global utilities
    │   └── webcam.js               # Webcam capture class
    └── images/
        └── candidates/             # Candidate photos (add your own)
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.9+
- pip
- A modern browser with webcam support

### 2. Clone & Setup Virtual Environment

```bash
# Clone the repository
git clone https://github.com/yourname/votex.git
cd votex

# Create and activate virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

**Basic install (Demo Mode — no real face recognition):**
```bash
pip install Flask bcrypt python-dotenv Pillow
```

**Full install (Real AI Face Recognition):**
```bash
# Linux/macOS:
sudo apt-get install cmake libopenblas-dev liblapack-dev
pip install -r requirements.txt
pip install face_recognition opencv-python

# Windows (requires Visual Studio Build Tools):
pip install cmake
pip install face_recognition opencv-python
```

> ⚠️ **Note:** Installing `dlib` (required by `face_recognition`) can be
> challenging on some systems. See the Troubleshooting section below.

### 4. Configure the Application

Copy and edit the environment file:
```bash
cp .env.example .env  # Edit the values inside
```

Or set environment variables directly:
```bash
export SECRET_KEY="your-super-secret-key-here"
export ADMIN_USERNAME="admin"
export ADMIN_PASSWORD="YourSecurePassword123!"
```

### 5. Run the Application

```bash
python app.py
```

The app will start at: **http://localhost:5000**

---

## 🔑 Default Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `Admin@VoteX2024` |

> ⚠️ **Change these in production!** Edit `config.py` or set environment variables.

---

## 🗳️ How to Use

### For Voters:

1. **Register** at `/auth/register`
   - Fill in your details
   - Click "Start Camera" and capture your face photo
   - Submit the form — you'll receive a unique Voter ID

2. **Login** at `/auth/login`
   - Enter your email and password

3. **View Dashboard** — browse candidates

4. **Verify Face** — click "Proceed to Vote" / "Start Verification"
   - Allow camera access
   - Click "Scan My Face" — AI matches your face

5. **Cast Vote** — select a candidate and confirm

6. **View Receipt** — see your vote confirmation

### For Admins:

1. Navigate to `/admin/login`
2. Enter admin credentials
3. Access:
   - **Dashboard** — stats overview & live activity feed
   - **Results** — bar chart + candidate vote breakdown
   - **Voters** — registered voter list with search
   - **Logs** — complete audit trail

---

## 🛡️ Security Features

- ✅ **Bcrypt password hashing** — industry-standard salted hashing
- ✅ **One-vote enforcement** — `has_voted` flag in DB + session check
- ✅ **Face verification gate** — voting page only accessible post-verification
- ✅ **Session management** — server-side sessions with CSRF protection
- ✅ **Input validation** — server-side age, email, and password validation
- ✅ **Activity logging** — every login, vote, and face scan is logged with IP
- ✅ **Admin authentication** — separate admin login with credential protection
- ✅ **Race condition protection** — double-check voted status in DB before recording

---

## 🤖 Face Recognition Details

The system uses the **face_recognition** library (built on dlib) which provides
128-dimensional face embeddings. The matching algorithm:

1. During **registration**: captures face → extracts 128-d encoding → stores as JSON in DB
2. During **verification**: captures live frame → computes new encoding → calculates
   Euclidean distance against stored encoding
3. Match if distance ≤ `FACE_RECOGNITION_TOLERANCE` (default: 0.5)

**Demo Mode:** If face_recognition is not installed, the system runs in demo mode
where face verification always succeeds. This allows full testing of the UI flow.

---

## ⚙️ Configuration Reference

Edit `config.py`:

```python
SECRET_KEY = "change-this-in-production"

# Face recognition
FACE_RECOGNITION_TOLERANCE = 0.5   # 0.4 = strict, 0.6 = lenient

# Admin credentials
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@VoteX2024"

# Election info
ELECTION_NAME = "General Election 2024"
```

---

## 🖼️ Adding Candidate Photos

Place candidate photos in `static/images/candidates/`:

```
static/images/candidates/
├── candidate1.png    # Arjun Sharma
├── candidate2.png    # Priya Mehta
├── candidate3.png    # Rahul Verma
└── candidate4.png    # Sunita Reddy
```

Photos should be square (1:1 ratio), minimum 200×200px.
If a photo is missing, the system uses `default.png`.

---

## 🔧 Troubleshooting

### face_recognition / dlib won't install
```bash
# Try the pre-built wheel for your platform:
pip install dlib --find-links https://github.com/jloh02/dlib/releases/

# Or use conda:
conda install -c conda-forge dlib
pip install face_recognition
```

### Camera not working
- Ensure the browser has camera permissions (click the lock icon in the address bar)
- HTTPS is required for camera access on some browsers in production
- Test in Chrome or Firefox; Safari may require additional permissions

### Database errors
```bash
# Reset the database:
rm votex.db
python -c "from app import create_app; app = create_app()"
```

### Port already in use
```bash
# Run on a different port:
python app.py --port 5001
# Or set in app.py: app.run(port=5001)
```

---

## 🌐 Production Deployment

For production use:

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn (4 workers)
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

Set environment variables for security:
```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export FLASK_DEBUG="False"
export ADMIN_PASSWORD="$(openssl rand -base64 32)"
```

For HTTPS (required for webcam in production), use nginx as a reverse proxy
with Let's Encrypt SSL certificates.

---

## 📝 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Landing page |
| GET/POST | `/auth/register` | Voter registration |
| GET/POST | `/auth/login` | Voter login |
| GET | `/auth/logout` | Logout |
| POST | `/auth/validate-face` | AJAX: validate face image |
| GET | `/vote/dashboard` | Candidate dashboard |
| GET | `/vote/verify-face` | Face verification page |
| POST | `/vote/verify-face` | AJAX: verify face |
| GET/POST | `/vote/cast` | Ballot & vote submission |
| GET | `/vote/success` | Vote confirmation |
| GET | `/vote/already-voted` | Vote receipt |
| GET/POST | `/admin/login` | Admin login |
| GET | `/admin/` | Admin dashboard |
| GET | `/admin/users` | Voter list |
| GET | `/admin/results` | Election results |
| GET | `/admin/logs` | Activity logs |
| GET | `/admin/api/results` | Results JSON (for charts) |

---

## 📄 License

MIT License — free for personal, educational, and commercial use.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

Built with ❤️ using Flask, Bootstrap 5, and face_recognition
