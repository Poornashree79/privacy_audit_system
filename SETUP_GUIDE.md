# Data Privacy Audit DBMS - Setup Guide

## 📋 Overview
This system provides a privacy-aware database management system with:
- ✅ Role-based data masking
- ✅ Blockchain-style audit logging (tamper-proof)
- ✅ Anomaly detection (failed logins, unusual access, rapid queries)
- ✅ Hybrid MySQL + MongoDB architecture
- ✅ JWT authentication
- ✅ RESTful API with Flask

---

## 🛠️ Prerequisites

### 1. Install XAMPP (for MySQL)
- Download from: https://www.apachefriends.org/
- Install and start **Apache** and **MySQL** services

### 2. Install MongoDB Community Edition
- Download from: https://www.mongodb.com/try/download/community
- Install with default settings
- MongoDB will run as a Windows service automatically

### 3. Python 3.8+ (Already installed ✅)

---

## 📦 Installation Steps

### Step 1: Install Python Dependencies

```bash
# Navigate to project directory
cd "c:\Users\Dell\OneDrive\Documents\privacy_audit_flask_zip[1]\privacy_audit_flask"

# Install all required packages
python -m pip install -r requirements.txt
```

### Step 2: Setup MySQL Database

1. **Start XAMPP Control Panel**
   - Start MySQL service
   - Click "Admin" next to MySQL (opens phpMyAdmin)

2. **Create Database**
   - In phpMyAdmin, click "New" to create database
   - Name: `privacy_audit`
   - Collation: `utf8mb4_general_ci`
   - Click "Create"

3. **Import Schema**
   - Select `privacy_audit` database
   - Click "SQL" tab
   - Open `schema.sql` file
   - Copy all content and paste in SQL tab
   - Click "Go" to execute

4. **Generate Sample User Passwords**
   ```bash
   python generate_password.py
   ```
   - Copy the generated hash
   - In phpMyAdmin, go to `users` table
   - Update the `password_hash` column for all sample users with this hash

5. **Verify Installation**
   - Check that these tables exist:
     - `roles` (3 rows)
     - `departments` (5 rows)
     - `users` (4 sample users)
     - `audit_logs` (empty initially)
     - `anomaly_detections` (empty initially)

### Step 3: Verify MongoDB

1. **Check if MongoDB is running**
   ```bash
   # Test MongoDB connection
   python mongo_config.py
   ```
   - Should see: "✅ MongoDB connected successfully!"

2. **If MongoDB is NOT running:**
   - Windows: Start `MongoDB` service in Services (services.msc)
   - Or run: `net start MongoDB`

---

## 🚀 Running the Application

### 1. Start the Flask Server

```bash
python app.py
```

You should see:
```
 * Running on http://127.0.0.1:5000
```

### 2. Access the Application

Open your browser and go to: **http://localhost:5000**

### 3. Login Credentials

**Full Admin Account:**
- Username: `admin`
- Password: `admin123`
- Access: View all data unmasked, manage users, view audit logs

**Department Admin Account:**
- Username: `dept_admin`
- Password: `admin123`
- Access: View partially masked data (name & email masked)

**Regular User Account:**
- Username: `john_doe`
- Password: `admin123`
- Access: View heavily masked data (name, email, phone masked)

---

## 🔍 Features Overview

### 1. Role-Based Data Masking
- **Role 1 (Full Admin)**: Sees everything
- **Role 2 (Dept Admin)**: Partial masking
- **Role 3 (Regular User)**: Full masking

Example:
```
Real: john.doe@company.com
Masked: j******e@company.com
```

### 2. Blockchain-Style Audit Logging
- Every action creates a log entry
- Each log contains hash of previous log (chain)
- Tamper-proof: Any modification breaks the chain
- Verify chain integrity via API: `/verify-audit-chain`

### 3. Anomaly Detection
Auto-detects and flags:
- Multiple failed login attempts (≥3)
- Unusual access times (10 PM - 6 AM)
- Rapid queries (≥20 queries in 60 seconds)
- Mass data exports (>100 rows)
- Suspicious access patterns

### 4. Hybrid Database Architecture
- **MySQL**: Structured data (users, roles, audit logs)
- **MongoDB**: Unstructured metadata (query logs, system events, detailed audit data)

---

## 📡 API Endpoints

### Authentication
```
POST /login
Body: {"username": "admin", "password": "admin123"}
```

### User Management
```
GET    /users              # Get all users (with role-based masking)
GET    /users/<id>         # Get specific user
POST   /adduser            # Add new user (admin only)
PUT    /users/<id>         # Update user (admin only)
DELETE /users/<id>         # Delete user (admin only)
GET    /profile            # Get current user's profile
```

### Audit Logs
```
GET /auditlogs              # Get all audit logs (admin only)
GET /verify-audit-chain     # Verify blockchain integrity (admin only)
```

### Anomaly Detection
```
GET  /anomalies             # Get all anomalies (admin only)
GET  /anomalies/user/<id>   # Get user-specific anomalies
POST /anomalies/<id>/resolve # Resolve anomaly (admin only)
GET  /user-behavior/<id>    # Comprehensive user analysis (admin only)
```

### MongoDB Logs
```
GET /query-logs             # Get query execution logs (admin only)
GET /system-events          # Get system events (admin only)
```

---

## 🧪 Testing the System

### Test 1: Data Masking
1. Login as `john_doe` (regular user)
2. View users list
3. Verify all emails and phones are masked

### Test 2: Failed Login Detection
1. Try logging in with wrong password 3+ times
2. Login as admin
3. Go to `/anomalies` endpoint
4. See "FAILED_LOGIN" anomaly

### Test 3: Blockchain Verification
1. Perform some actions (add user, update user)
2. Access: `GET /verify-audit-chain`
3. Should return: `"valid": true`

### Test 4: Unusual Access Time
1. Change system time to 11 PM
2. Login
3. Check anomalies - should flag unusual access

---

## 🔧 Troubleshooting

### Problem: "Can't connect to MySQL server"
**Solution:**
- Open XAMPP Control Panel
- Start MySQL service
- Check port 3306 is not used by another program

### Problem: "MongoDB connection failed"
**Solution:**
- Check if MongoDB service is running
- Run: `net start MongoDB` in admin PowerShell
- Check port 27017 is available

### Problem: "Invalid token" on API calls
**Solution:**
- Login again to get fresh token
- Token expires after 12 hours
- Include token in headers: `Authorization: Bearer <token>`

### Problem: Sample users can't login
**Solution:**
- Run `python generate_password.py`
- Copy the hash
- Update password_hash in MySQL users table

---

## 📊 Database Schema

### Tables
1. **roles** - User roles (Full Admin, Dept Admin, Regular User)
2. **departments** - Organization departments
3. **users** - User accounts with credentials
4. **audit_logs** - Blockchain-style audit trail
5. **anomaly_detections** - Detected security anomalies

### MongoDB Collections
1. **audit_metadata** - Detailed audit information
2. **query_logs** - Query execution logs
3. **system_events** - System-level events

---

## 🔒 Security Features

1. **Password Hashing**: bcrypt/scrypt via werkzeug
2. **JWT Tokens**: Secure session management
3. **CORS Protection**: Controlled cross-origin requests
4. **SQL Injection Prevention**: Parameterized queries
5. **Blockchain Audit**: Tamper-evident logging
6. **Anomaly Detection**: Real-time threat detection
7. **Role-Based Access**: Granular permissions

---

## 📈 Future Enhancements (Optional)

- [ ] Email alerts for critical anomalies
- [ ] Machine learning for advanced anomaly detection
- [ ] GDPR compliance reports
- [ ] Data retention policies
- [ ] Two-factor authentication
- [ ] API rate limiting
- [ ] Advanced blockchain consensus

---

## 🎓 Project Synopsis Alignment

### ✅ Implemented Features (from synopsis):

1. **Fine-Grained Access Control** ✅
   - Column-level masking based on roles
   - Row-level filtering (via role permissions)

2. **Trigger-Based Audit Logging** ✅
   - Every operation logged automatically
   - Blockchain-style hash chaining

3. **Query Masking** ✅
   - Phone, email, name masking
   - Role-based visibility

4. **Relational Database Structure** ✅
   - Users, Roles, Departments, Audit Logs tables
   - Proper foreign key relationships

5. **RDBMS/NoSQL Integration** ✅
   - MySQL for structured data
   - MongoDB for unstructured metadata

6. **Blockchain Integration** ✅
   - Hash-chained audit logs
   - Tamper-proof verification

7. **Anomaly Detection** ✅
   - Failed login detection
   - Unusual access patterns
   - Rapid query detection
   - Mass data export alerts

---

## 📞 Support

For issues or questions:
1. Check troubleshooting section
2. Verify all services are running
3. Check console logs for detailed errors

---

**🎉 System is ready to use! Login at http://localhost:5000**
