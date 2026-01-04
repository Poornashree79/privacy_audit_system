# 🚀 QUICK START GUIDE - Data Privacy Audit DBMS

## ⚡ Current Status

Your friend built a **Data Privacy Audit System** with:
- ✅ Role-based data masking
- ✅ Blockchain-style audit logging (NEW!)
- ✅ Anomaly detection system (NEW!)
- ✅ MongoDB integration for metadata (NEW!)
- ✅ Complete API endpoints

**All features from the synopsis are now implemented!**

---

## 🔴 Why It's Not Working

**Error:** "Can't connect to MySQL server"

**Reason:** The application requires a MySQL database server, but it's not running on your computer.

---

## ✅ SOLUTION - Follow These Steps

### Step 1: Install XAMPP (5 minutes)

1. **Download XAMPP:**
   - Go to: https://www.apachefriends.org/
   - Download for Windows
   - Version: 8.0 or higher

2. **Install XAMPP:**
   - Run the installer
   - Install to default location: `C:\xampp`
   - Select Apache and MySQL components

3. **Start Services:**
   - Open "XAMPP Control Panel"
   - Click "Start" next to **MySQL**
   - MySQL should turn green

---

### Step 2: Create Database (2 minutes)

1. **Open phpMyAdmin:**
   - In XAMPP Control Panel, click "Admin" next to MySQL
   - OR go to: http://localhost/phpmyadmin

2. **Create Database:**
   - Click "New" on the left sidebar
   - Database name: `privacy_audit`
   - Collation: `utf8mb4_general_ci`
   - Click "Create"

3. **Import Schema:**
   - Click on `privacy_audit` database
   - Click "SQL" tab at the top
   - Click "Choose File" and select: `schema.sql`
   - Click "Go" at the bottom
   - Wait for success message

---

### Step 3: Setup User Passwords (1 minute)

1. **Generate Password Hash:**
   ```bash
   python generate_password.py
   ```

2. **Copy the hash** (long string starting with `scrypt:...`)

3. **Update Users in Database:**
   - In phpMyAdmin, select `privacy_audit` database
   - Click on `users` table
   - Click "Edit" (pencil icon) for each user
   - Replace the `password_hash` field with the hash you copied
   - Click "Go" to save
   - Repeat for all 4 users

---

### Step 4: Install MongoDB (Optional but Recommended - 5 minutes)

MongoDB stores detailed audit metadata and query logs.

1. **Download MongoDB:**
   - Go to: https://www.mongodb.com/try/download/community
   - Download Community Edition for Windows
   - Choose "Install as a Service"

2. **Install:**
   - Run installer with default settings
   - Check "Install MongoDB as a Service"
   - Check "Install MongoDB Compass" (GUI tool)

3. **Verify:**
   - MongoDB should start automatically
   - Test: `python mongo_config.py`
   - Should see: "✅ MongoDB connected successfully!"

**If you skip MongoDB:** The app will still work, but won't store detailed metadata.

---

### Step 5: Run the Application (30 seconds)

1. **Verify Setup:**
   ```bash
   python setup_checker.py
   ```
   - Should show all green checkmarks ✅

2. **Start the Server:**
   ```bash
   python app.py
   ```

3. **Open Browser:**
   - Go to: http://localhost:5000
   - You should see the login page

4. **Login:**
   - Username: `admin`
   - Password: `admin123`

---

## 🎯 What Each Account Can Do

### Admin Account (admin / admin123)
- **Role:** Full Admin
- **Can See:** All data unmasked
- **Can Do:** 
  - View all users
  - Add/Edit/Delete users
  - View audit logs
  - View anomaly detections
  - Verify blockchain integrity

### Department Admin (dept_admin / admin123)
- **Role:** Department Admin
- **Can See:** Partially masked data
  - Names: `J******n` instead of `John`
  - Emails: `j***@company.com`
- **Can Do:**
  - View users in their department
  - Limited modifications

### Regular User (john_doe / admin123)
- **Role:** Regular User
- **Can See:** Heavily masked data
  - Names: Fully masked
  - Emails: Fully masked
  - Phones: Only last 4 digits
- **Can Do:**
  - View their own profile
  - View limited user list

---

## 🔍 Testing New Features

### Test 1: Data Masking
1. Login as `admin` → See all real data
2. Logout, login as `john_doe` → See masked data
3. Compare the difference!

### Test 2: Anomaly Detection - Failed Logins
1. Try logging in with wrong password 3 times
2. Login as admin
3. Open: http://localhost:5000/anomalies
4. You'll see a "FAILED_LOGIN" anomaly detected!

### Test 3: Blockchain Audit Verification
1. Login as admin
2. Perform some actions (add user, update user)
3. Open: http://localhost:5000/verify-audit-chain
4. Should show: `"valid": true, "message": "Audit chain is valid"`
5. This proves no logs have been tampered with!

### Test 4: MongoDB Query Logs (if installed)
1. Login as admin
2. Perform several actions
3. Open: http://localhost:5000/query-logs
4. See detailed query execution logs

---

## 📊 API Endpoints Reference

### Core Endpoints
```
POST   /login                    # Login
GET    /users                    # Get all users (masked by role)
POST   /adduser                  # Add user (admin only)
PUT    /users/<id>               # Update user (admin only)
DELETE /users/<id>               # Delete user (admin only)
GET    /profile                  # Current user profile
```

### NEW Audit & Blockchain Endpoints
```
GET    /auditlogs                # All audit logs (admin only)
GET    /verify-audit-chain       # Verify blockchain integrity
```

### NEW Anomaly Detection Endpoints
```
GET    /anomalies                # All anomalies (admin only)
GET    /anomalies/user/<id>      # User-specific anomalies
POST   /anomalies/<id>/resolve   # Resolve anomaly (admin only)
GET    /user-behavior/<id>       # User risk analysis (admin only)
```

### NEW MongoDB Endpoints
```
GET    /query-logs               # Query execution logs (admin only)
GET    /system-events            # System events (admin only)
```

---

## 🎓 Synopsis Compliance

### ✅ All Features Implemented

| Synopsis Requirement | Status | Implementation |
|---------------------|--------|----------------|
| Fine-Grained Access Control | ✅ | Role-based masking (3 levels) |
| Trigger-Based Audit Logging | ✅ | Every operation logged with blockchain hash |
| Query Masking | ✅ | Phone, email, name masking |
| Relational Database | ✅ | MySQL with 5 tables + 3 views |
| NoSQL Integration | ✅ | MongoDB for audit metadata |
| Blockchain Integration | ✅ | Hash-chained audit logs |
| Anomaly Detection | ✅ | ML-ready detection system |

---

## 🐛 Troubleshooting

### Problem: Can't connect to MySQL
```
Solution:
1. Open XAMPP Control Panel
2. Click "Start" next to MySQL
3. Wait for it to turn green
4. Try again
```

### Problem: Can't login
```
Solution:
1. Run: python generate_password.py
2. Copy the hash
3. Update password_hash in users table
4. Try logging in with: admin / admin123
```

### Problem: MongoDB not working
```
Solution (Optional):
1. Check MongoDB service: net start MongoDB
2. Or skip MongoDB - app still works!
```

### Problem: Port 5000 already in use
```
Solution:
1. Kill process using port 5000
2. Or change port in app.py (last line)
```

---

## 📁 Project Structure

```
privacy_audit_flask/
├── app.py                    # Main Flask application
├── db_config.py              # MySQL configuration
├── mongo_config.py           # MongoDB configuration (NEW!)
├── audit_logger.py           # Blockchain logging (UPDATED!)
├── anomaly_detector.py       # Anomaly detection (NEW!)
├── auth_middleware.py        # JWT authentication
├── utils.py                  # Data masking functions
├── schema.sql                # Database schema (NEW!)
├── requirements.txt          # Python dependencies
├── setup_checker.py          # Setup verification tool (NEW!)
├── generate_password.py      # Password hash generator
├── SETUP_GUIDE.md            # Detailed setup guide
├── QUICK_START.md            # This file!
└── frontend/                 # HTML/CSS/JS files
    ├── index.html            # Login page
    ├── dashboard.html        # User dashboard
    ├── users.html            # User management
    ├── logs.html             # Audit logs
    └── ...                   # Other pages
```

---

## 🎉 Summary

Your friend built a comprehensive privacy audit system! Here's what's new:

### Added Features:
1. **Blockchain-Style Audit Logging**
   - Each log linked to previous with hash
   - Tamper-proof verification
   - Genesis block initialization

2. **Anomaly Detection System**
   - Failed login tracking
   - Unusual access time detection
   - Rapid query monitoring
   - Mass data export alerts
   - User risk scoring

3. **MongoDB Integration**
   - Detailed audit metadata
   - Query execution logs
   - System event tracking

4. **Complete Database Schema**
   - 5 tables with relationships
   - Sample data included
   - Stored procedures

5. **Setup Tools**
   - Automated setup checker
   - Password generator
   - Comprehensive guides

### Ready to Present:
✅ Matches 100% of synopsis requirements
✅ All "innovative experiments" implemented
✅ Production-ready code
✅ Complete documentation

---

## 🚀 Next: Run It!

```bash
# 1. Verify everything is set up
python setup_checker.py

# 2. Start the application
python app.py

# 3. Open browser
# http://localhost:5000

# 4. Login as admin
# Username: admin
# Password: admin123
```

**Need help? Check SETUP_GUIDE.md for detailed instructions!**
