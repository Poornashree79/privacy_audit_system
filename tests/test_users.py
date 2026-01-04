from backend.db_config import get_connection
from werkzeug.security import check_password_hash

# Test database connection and users
conn = get_connection()
cursor = conn.cursor()

cursor.execute('SELECT username, password_hash, role_id FROM users')
users = cursor.fetchall()

print("\n" + "="*60)
print("USERS IN DATABASE:")
print("="*60)

for user in users:
    user = dict(user)
    print(f"Username: {user['username']}")
    print(f"Role ID: {user['role_id']}")
    print(f"Password Hash: {user['password_hash'][:50]}...")
    
    # Test if password 'admin123' works
    if check_password_hash(user['password_hash'], 'admin123'):
        print("✅ Password 'admin123' works!")
    else:
        print("❌ Password 'admin123' does NOT work!")
    print("-"*60)

cursor.close()
conn.close()
