from flask import request, jsonify
import jwt

SECRET_KEY = "my_super_secret_key"   # keep same as in login

def verify_token():
    """Check if JWT token is valid"""
    token = request.headers.get("Authorization")

    if not token:
        return None, jsonify({"error": "Token missing"}), 401

    try:
        token = token.replace("Bearer ", "")
        decoded = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return decoded, None, None
    except jwt.ExpiredSignatureError:
        return None, jsonify({"error": "Token expired"}), 401
    except Exception as e:
        return None, jsonify({"error": "Invalid token"}), 401


def admin_only(decoded):
    """Allow access only to Admin users"""
    role_id = decoded.get("role_id")

    if str(role_id) != "1":
        return jsonify({"error": "Admin access only"}), 403
    
    return None
