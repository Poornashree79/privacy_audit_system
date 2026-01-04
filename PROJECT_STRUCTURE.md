# Project Structure

This document describes the organization of the Data Privacy Audit DBMS project.

## Directory Layout

```
privacy-audit-flask/
├── backend/                    # Backend Python modules
│   ├── __init__.py            # Package initializer
│   ├── anomaly_detector.py    # Anomaly detection system
│   ├── audit_logger.py        # Blockchain-style audit logging
│   ├── auth_middleware.py     # JWT authentication & authorization
│   ├── db_config.py           # MySQL database configuration
│   ├── mongo_config.py        # MongoDB configuration
│   └── utils.py               # Utility functions (data masking)
│
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css          # Application styles
│   └── js/
│       └── scripts.js         # Frontend JavaScript
│
├── templates/                  # HTML templates
│   ├── index.html             # Login page
│   ├── dashboard.html         # Main dashboard
│   ├── full_admin_dashboard.html  # Admin dashboard
│   ├── users.html             # User management
│   ├── adduser.html           # Add user form
│   ├── edituser.html          # Edit user form
│   ├── roles.html             # Role management
│   ├── departments.html       # Department management
│   ├── logs.html              # Audit logs view
│   ├── anomalies.html         # Anomaly detection view
│   ├── profile.html           # User profile
│   └── change_password.html   # Password change form
│
├── tests/                      # Test files
│   ├── testing.py             # General testing
│   ├── test_users.py          # User tests
│   ├── test_blockchain_verification.py  # Blockchain tests
│   └── test_tamper_detection.py  # Tamper detection tests
│
├── app.py                      # Main Flask application
├── generate_password.py        # Password hash generator
├── setup_checker.py           # Setup verification script
├── schema.sql                 # Database schema
├── requirements.txt           # Python dependencies
├── .gitignore                 # Git ignore rules
├── README.md                  # Main documentation
├── SETUP_GUIDE.md            # Setup instructions
├── QUICK_START.md            # Quick start guide
└── PROJECT_STRUCTURE.md      # This file
```

## Component Description

### Backend Module (`backend/`)
Contains all Python business logic:
- **Database Layer**: MySQL and MongoDB connections
- **Security Layer**: Authentication, authorization, data masking
- **Audit Layer**: Blockchain-style logging and verification
- **Detection Layer**: Anomaly detection algorithms

### Static Assets (`static/`)
Frontend resources served by Flask:
- **CSS**: Application styling
- **JS**: Client-side functionality

### Templates (`templates/`)
HTML files served by the Flask application. All templates use inline styles/scripts for simplicity.

### Tests (`tests/`)
Test scripts to verify system functionality:
- Database connectivity tests
- Blockchain integrity verification
- Tamper detection demonstrations
- User authentication tests

## Import Paths

Since modules are now in the `backend/` directory, import them as:

```python
from backend.db_config import get_connection
from backend.utils import mask_name, mask_email
from backend.auth_middleware import verify_token
from backend.audit_logger import log_action
from backend.anomaly_detector import AnomalyDetector
from backend.mongo_config import get_mongo_connection
```

## Running the Application

1. **Setup virtual environment** (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize databases**:
   - Import `schema.sql` into MySQL
   - Ensure MongoDB is running

4. **Verify setup**:
   ```bash
   python setup_checker.py
   ```

5. **Run the application**:
   ```bash
   python app.py
   ```

## Git Ignore

The `.gitignore` file excludes:
- Virtual environments (`venv/`, `.venv/`)
- Python cache files (`__pycache__/`, `*.pyc`)
- Environment variables (`.env`)
- Database files (`*.db`, `*.sqlite`)
- IDE settings (`.vscode/`, `.idea/`)
- Log files (`*.log`)

## Notes

- HTML templates use **inline styles and scripts** for portability
- The project follows a **standard Flask application structure**
- All sensitive configuration should be moved to environment variables in production
- Tests should be run from the project root directory
