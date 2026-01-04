from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, jsonify, request, send_from_directory
from backend.db_config import get_connection
from backend.utils import mask_name, mask_email, mask_phone
from backend.auth_middleware import verify_token, admin_only
from backend.audit_logger import log_action, verify_audit_chain
from backend.anomaly_detector import AnomalyDetector
from backend.mongo_config import get_recent_query_logs, get_system_events, store_system_event
import os
import jwt
import datetime
from dotenv import load_dotenv

from flask_cors import CORS

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

SECRET_KEY = os.getenv("SECRET_KEY", "my_super_secret_key")

# Helper function to get client info
def get_client_info():
    """Extract client IP and user agent from request"""
    ip_address = request.remote_addr or request.environ.get('HTTP_X_FORWARDED_FOR', 'unknown')
    user_agent = request.headers.get('User-Agent', 'unknown')
    return ip_address, user_agent


# ================== LOGIN ==================
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body provided"}), 400

    username = data.get('username')
    password = data.get('password')
    
    ip_address, user_agent = get_client_info()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        conn.close()
        return jsonify({"error": "Invalid username"}), 401

    user = dict(user)
    user_id = user["user_id"]

    if not check_password_hash(user['password_hash'], password):
        # Increment failed login attempts
        cursor.execute("""
            UPDATE users 
            SET failed_login_attempts = failed_login_attempts + 1,
                last_failed_login = NOW()
            WHERE user_id = %s
        """, (user_id,))
        conn.commit()
        
        # Get updated failed attempts count
        cursor.execute("SELECT failed_login_attempts FROM users WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        failed_attempts = result['failed_login_attempts'] if result else 0
        
        cursor.close()
        conn.close()
        
        # Check for anomaly
        is_anomaly, severity, description = AnomalyDetector.check_failed_logins(user_id, failed_attempts)
        
        if is_anomaly:
            # Log anomaly
            AnomalyDetector.log_anomaly(user_id, 'FAILED_LOGIN', severity, description)
            
            # Log failed login with anomaly flag
            log_action(
                user_id=user_id,
                username=username,
                operation="LOGIN",
                table_name="users",
                row_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                is_anomaly=True,
                anomaly_reason=description
            )
        else:
            # Log regular failed login
            log_action(
                user_id=user_id,
                username=username,
                operation="LOGIN",
                table_name="users",
                row_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent
            )
        
        return jsonify({"error": "Invalid password"}), 401

    # Successful login - reset failed attempts
    cursor.execute("""
        UPDATE users 
        SET failed_login_attempts = 0,
            last_login = NOW()
        WHERE user_id = %s
    """, (user_id,))
    conn.commit()
    
    cursor.close()
    conn.close()
    
    # Check for unusual access time
    is_anomaly, severity, description = AnomalyDetector.check_unusual_access_time()
    
    # Log successful login
    log_action(
        user_id=user_id,
        username=username,
        operation="LOGIN",
        table_name="users",
        row_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        is_anomaly=is_anomaly,
        anomaly_reason=description if is_anomaly else None
    )
    
    if is_anomaly:
        AnomalyDetector.log_anomaly(user_id, 'UNUSUAL_ACCESS_TIME', severity, description)

    # ---------- GENERATE JWT TOKEN ------------
    token = jwt.encode({
        "user_id": user["user_id"],
        "role_id": user["role_id"],
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=12)
    }, SECRET_KEY, algorithm="HS256")

    return jsonify({
        "message": "Login successful",
        "token": token,
        "user_id": user["user_id"],
        "role_id": user["role_id"]
    })
    

# ================== GET ALL USERS ==================
@app.route('/users')
def get_all_users():

    decoded, err, status = verify_token()
    if err:
        return err, status

    user_id = decoded["user_id"]
    role_id = decoded["role_id"]
    
    ip_address, user_agent = get_client_info()
    
    # Check for rapid queries
    is_anomaly, severity, description, query_count = AnomalyDetector.check_rapid_queries(user_id)
    
    if is_anomaly:
        AnomalyDetector.log_anomaly(user_id, 'RAPID_QUERIES', severity, description)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    row_count = len(users)
    cursor.close()
    conn.close()
    
    # Check for mass data export
    is_export_anomaly, export_severity, export_description = AnomalyDetector.detect_mass_data_export(user_id, row_count)
    
    if is_export_anomaly:
        AnomalyDetector.log_anomaly(user_id, 'MASS_DATA_EXPORT', export_severity, export_description)
        is_anomaly = True
        description = export_description

    log_action(
        user_id=user_id,
        username=f"user_{user_id}",
        operation="SELECT",
        table_name="users",
        row_id=None,
        old_data=None,
        new_data={"row_count": row_count},
        ip_address=ip_address,
        user_agent=user_agent,
        is_anomaly=is_anomaly if 'is_anomaly' in locals() else False,
        anomaly_reason=description if is_anomaly and 'description' in locals() else None
    )

    masked_users = []

    for user in users:
        user = dict(user)

        if role_id == 1:
            masked_users.append(user)
            continue

        if role_id == 2:
            user["email"] = mask_email(user["email"])
            user["phone"] = mask_phone(user.get("phone", ""))
            masked_users.append(user)
            continue

        user["email"] = mask_email(user["email"])
        user["phone"] = mask_phone(user.get("phone", ""))
        masked_users.append(user)

    return jsonify({"message": "Users fetched", "users": masked_users})


# ================== ADD USER ==================
@app.route('/adduser', methods=['POST'])
def add_user():

    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    actor_user_id = decoded["user_id"]

    data = request.get_json()
    username = data.get('username')
    plain_password = data.get('password')
    email = data.get('email')
    phone = data.get('phone')
    role_id = data.get('role_id')
    dept_id = data.get('dept_id')

    if not username or not plain_password:
        return jsonify({"error": "Username and password are required"}), 400

    password_hash = generate_password_hash(plain_password)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO users(username, email, phone, password_hash, role_id, dept_id) VALUES (%s, %s, %s, %s, %s, %s)",
            (username, email, phone, password_hash, role_id, dept_id)
        )
        conn.commit()

        inserted_id = cursor.lastrowid
        
        log_action(
            user_id=actor_user_id,
            username=f"user_{actor_user_id}",
            operation="INSERT",
            table_name="users",
            row_id=inserted_id,
            old_data=None,
            new_data=data
        )

        cursor.close()
        conn.close()

        return jsonify({"message": "User added successfully!"})
    
    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        
        error_msg = str(e)
        if "Duplicate entry" in error_msg and "username" in error_msg:
            return jsonify({"error": f"Username '{username}' already exists. Please choose a different username."}), 409
        else:
            return jsonify({"error": "Failed to add user. Please try again."}), 500


# ================== GET USER BY ID ==================
@app.route('/users/<int:user_id>')
def fetch_user_by_id(user_id):

    decoded, err, status = verify_token()
    if err:
        return err, status

    role_id = decoded["role_id"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if not user:
        return jsonify({"error": "User not found"}), 404

    user = dict(user)

    if role_id == 1:
        return jsonify(user)

    elif role_id == 2:
        user["email"] = mask_email(user["email"])
        user["phone"] = mask_phone(user.get("phone", ""))
        return jsonify(user)

    else:
        user["email"] = mask_email(user["email"])
        user["phone"] = mask_phone(user.get("phone", ""))
        return jsonify(user)


# ================== UPDATE USER ==================
@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):

    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    data = request.get_json()
    
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    old_data = cursor.fetchone()
    
    if not old_data:
        cursor.close()
        conn.close()
        return jsonify({"error": "User not found"}), 404

    try:
        # Build update query dynamically based on provided fields
        update_fields = []
        update_values = []
        
        if 'username' in data and data['username']:
            update_fields.append("username=%s")
            update_values.append(data['username'])
        
        if 'email' in data:
            update_fields.append("email=%s")
            update_values.append(data['email'])
        
        if 'phone' in data:
            update_fields.append("phone=%s")
            update_values.append(data['phone'])
        
        if 'role_id' in data:
            update_fields.append("role_id=%s")
            update_values.append(data['role_id'])
        
        if 'dept_id' in data:
            update_fields.append("dept_id=%s")
            update_values.append(data['dept_id'])
        
        # Only update password if provided
        if 'password' in data and data['password']:
            update_fields.append("password_hash=%s")
            update_values.append(generate_password_hash(data['password']))
        
        if not update_fields:
            cursor.close()
            conn.close()
            return jsonify({"error": "No fields to update"}), 400
        
        update_values.append(user_id)
        update_query = f"UPDATE users SET {', '.join(update_fields)} WHERE user_id=%s"
        
        cursor.execute(update_query, tuple(update_values))
        conn.commit()

        log_action(
            user_id=decoded["user_id"],
            username=f"user_{decoded['user_id']}",
            operation="UPDATE",
            table_name="users",
            row_id=user_id,
            old_data=dict(old_data) if old_data else None,
            new_data=data
        )

        cursor.close()
        conn.close()

        return jsonify({"message": "User updated successfully"})
    
    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"error": f"Failed to update user: {str(e)}"}), 500


# ================== DELETE USER ==================
@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):

    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    actor_user_id = decoded["user_id"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    old_data = cursor.fetchone()

    cursor.execute("DELETE FROM users WHERE user_id=%s", (user_id,))
    conn.commit()

    deleted = cursor.rowcount > 0

    log_action(
        user_id=actor_user_id,
        username=f"user_{actor_user_id}",
        operation="DELETE",
        table_name="users",
        row_id=user_id,
        old_data=old_data,
        new_data=None
    )

    cursor.close()
    conn.close()

    if not deleted:
        return jsonify({"message": "No user found"}), 404

    return jsonify({"message": "User deleted"})


# ================== PROFILE ==================
@app.route('/profile')
def profile():

    decoded, err, status = verify_token()
    if err:
        return err, status

    user_id = decoded["user_id"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify(dict(user))

@app.route('/profile/<int:user_id>')
def get_profile_by_id(user_id):
    """Get profile by user ID - used by dashboard"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT user_id, username, email, role_id, dept_id, is_active, last_login FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify(dict(user))


# ================== AUDIT LOGS (ADMIN ONLY) ==================
@app.route('/auditlogs')
def get_audit_logs():

    decoded, err, status = verify_token()
    if err:
        return err, status

    role_id = decoded.get("role_id")
    # Only Full Admin (1) and Dept Admin (2) can view audit logs
    if role_id not in [1, 2]:
        return jsonify({"error": "Admin access required to view audit logs"}), 403

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY log_id DESC")
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    logs = [dict(r) for r in logs]

    return jsonify({"logs": logs})


# ================== ANOMALY DETECTION ENDPOINTS ==================

@app.route('/anomalies')
def get_anomalies():
    """Get all anomalies (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    resolved = request.args.get('resolved', 'false').lower() == 'true'
    limit = int(request.args.get('limit', 100))

    anomalies = AnomalyDetector.get_all_anomalies(resolved=resolved, limit=limit)

    return jsonify({"anomalies": anomalies, "count": len(anomalies)})


@app.route('/anomalies/user/<int:user_id>')
def get_user_anomalies(user_id):
    """Get anomalies for a specific user"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    # Users can view their own anomalies, admins can view anyone's
    if decoded["user_id"] != user_id and decoded["role_id"] != 1:
        return jsonify({"error": "Unauthorized"}), 403

    resolved = request.args.get('resolved', 'false').lower() == 'true'
    anomalies = AnomalyDetector.get_user_anomalies(user_id, resolved=resolved)

    return jsonify({"anomalies": anomalies, "count": len(anomalies)})


@app.route('/anomalies/<int:anomaly_id>/resolve', methods=['POST'])
def resolve_anomaly(anomaly_id):
    """Resolve an anomaly (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    success = AnomalyDetector.resolve_anomaly(anomaly_id, decoded["user_id"])

    if success:
        return jsonify({"message": "Anomaly resolved successfully"})
    else:
        return jsonify({"error": "Failed to resolve anomaly"}), 500


@app.route('/user-behavior/<int:user_id>')
def analyze_user_behavior(user_id):
    """Comprehensive user behavior analysis (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    analysis = AnomalyDetector.analyze_user_behavior(user_id)

    return jsonify(analysis)


# ================== DEPARTMENTS ENDPOINTS ==================

@app.route('/departments')
def get_departments():
    """Get all departments - accessible by all authenticated users"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM departments ORDER BY dept_id")
    departments = cursor.fetchall()
    
    cursor.close()
    conn.close()

    departments = [dict(r) for r in departments]
    return jsonify({"departments": departments})


@app.route('/departments/<int:dept_id>')
def get_department(dept_id):
    """Get single department by ID"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM departments WHERE dept_id=%s", (dept_id,))
    department = cursor.fetchone()
    
    cursor.close()
    conn.close()

    if not department:
        return jsonify({"error": "Department not found"}), 404

    return jsonify(dict(department))


@app.route('/departments', methods=['POST'])
def add_department():
    """Add new department (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    data = request.get_json()
    dept_name = data.get('dept_name')
    dept_code = data.get('dept_code')

    if not dept_name or not dept_code:
        return jsonify({"error": "Department name and code are required"}), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO departments(dept_name, dept_code) VALUES (%s, %s)",
            (dept_name, dept_code)
        )
        conn.commit()
        dept_id = cursor.lastrowid

        log_action(
            user_id=decoded["user_id"],
            username=decoded.get("username", "admin"),
            operation="INSERT",
            table_name="departments",
            row_id=dept_id,
            old_data=None,
            new_data={"dept_name": dept_name, "dept_code": dept_code}
        )

        cursor.close()
        conn.close()

        return jsonify({"message": "Department added successfully", "dept_id": dept_id})

    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"error": f"Failed to add department: {str(e)}"}), 500


@app.route('/departments/<int:dept_id>', methods=['PUT'])
def update_department(dept_id):
    """Update department (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    data = request.get_json()
    dept_name = data.get('dept_name')
    dept_code = data.get('dept_code')

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM departments WHERE dept_id=%s", (dept_id,))
    old_data = cursor.fetchone()

    if not old_data:
        cursor.close()
        conn.close()
        return jsonify({"error": "Department not found"}), 404

    try:
        cursor.execute(
            "UPDATE departments SET dept_name=%s, dept_code=%s WHERE dept_id=%s",
            (dept_name, dept_code, dept_id)
        )
        conn.commit()

        log_action(
            user_id=decoded["user_id"],
            username=decoded.get("username", "admin"),
            operation="UPDATE",
            table_name="departments",
            row_id=dept_id,
            old_data=old_data,
            new_data={"dept_name": dept_name, "dept_code": dept_code}
        )

        cursor.close()
        conn.close()

        return jsonify({"message": "Department updated successfully"})

    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"error": f"Failed to update department: {str(e)}"}), 500


@app.route('/departments/<int:dept_id>', methods=['DELETE'])
def delete_department(dept_id):
    """Delete department (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM departments WHERE dept_id=%s", (dept_id,))
    old_data = cursor.fetchone()

    if not old_data:
        cursor.close()
        conn.close()
        return jsonify({"error": "Department not found"}), 404

    try:
        cursor.execute("DELETE FROM departments WHERE dept_id=%s", (dept_id,))
        conn.commit()

        log_action(
            user_id=decoded["user_id"],
            username=decoded.get("username", "admin"),
            operation="DELETE",
            table_name="departments",
            row_id=dept_id,
            old_data=old_data,
            new_data=None
        )

        cursor.close()
        conn.close()

        return jsonify({"message": "Department deleted successfully"})

    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"error": f"Failed to delete department: {str(e)}"}), 500


# ================== ROLES ENDPOINTS ==================

@app.route('/roles')
def get_roles():
    """Get all roles - accessible by admins and dept admins"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    role_id = decoded.get("role_id")
    if role_id not in [1, 2]:
        return jsonify({"error": "Access denied"}), 403

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM roles ORDER BY role_id")
    roles = cursor.fetchall()
    
    cursor.close()
    conn.close()

    roles = [dict(r) for r in roles]
    return jsonify({"roles": roles})


@app.route('/roles/<int:role_id>')
def get_role(role_id):
    """Get single role by ID"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    if decoded.get("role_id") not in [1, 2]:
        return jsonify({"error": "Access denied"}), 403

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM roles WHERE role_id=%s", (role_id,))
    role = cursor.fetchone()
    
    cursor.close()
    conn.close()

    if not role:
        return jsonify({"error": "Role not found"}), 404

    return jsonify(dict(role))


# ================== BLOCKCHAIN VERIFICATION ENDPOINTS ==================

@app.route('/verify-audit-chain')
def verify_chain():
    """Verify the integrity of the audit log blockchain (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    start_log_id = request.args.get('start_log_id', type=int)
    end_log_id = request.args.get('end_log_id', type=int)

    verification_result = verify_audit_chain(start_log_id, end_log_id)

    return jsonify(verification_result)


# ================== MONGODB QUERY LOGS ENDPOINTS ==================

@app.route('/query-logs')
def get_query_logs():
    """Get query logs from MongoDB (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    user_id = request.args.get('user_id', type=int)
    limit = int(request.args.get('limit', 100))

    query_logs = get_recent_query_logs(user_id=user_id, limit=limit)

    return jsonify({"query_logs": query_logs, "count": len(query_logs)})


@app.route('/system-events')
def get_events():
    """Get system events from MongoDB (admin only)"""
    decoded, err, status = verify_token()
    if err:
        return err, status

    admin_check = admin_only(decoded)
    if admin_check:
        return admin_check

    severity = request.args.get('severity')
    limit = int(request.args.get('limit', 100))

    events = get_system_events(severity=severity, limit=limit)

    return jsonify({"events": events, "count": len(events)})


# ================== FRONTEND serve ==================
@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    # Serve static files (CSS, JS) from static folder
    if path.startswith('css/') or path.startswith('js/'):
        return send_from_directory('static', path)
    # Serve HTML templates
    return send_from_directory('templates', path)


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)
